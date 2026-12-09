"""Fetch many quotes at once, safely.

Go mapping: Semaphore = a buffered channel used as a limiter, asyncio.timeout = context.WithTimeout,
TaskGroup = errgroup, task.cancel() = cancelling the context.
"""

import asyncio
from collections.abc import Iterable
from typing import Any

import httpx

# A quote is the JSON the mock broker sends back, e.g. {"symbol": "HRBK", "ltp": "62.55", ...}
Quote = dict[str, Any]


async def fetch_quotes(
    client: httpx.AsyncClient,
    requests: Iterable[tuple[str, str]],
    max_in_flight: int,
    timeout: float,
    retries: int,
    backoff: float,
) -> dict[tuple[str, str], Quote | Exception]:
    """Fetch every (symbol, exchange) quote, with at most max_in_flight calls at once.

    Returns {(symbol, exchange): quote dict, or the exception that ended its attempts}.
    """
    # The "gate": only max_in_flight requests can be inside it at the same time. The rest wait in line.
    gate = asyncio.Semaphore(max_in_flight)

    # TaskGroup starts one task per pair and waits for all of them before leaving the block.
    # If this coroutine is cancelled, TaskGroup cancels every task inside it, so none are left running.
    async with asyncio.TaskGroup() as group:
        tasks = {
            (symbol, exchange): group.create_task(fetch_one(client, gate, symbol, exchange, timeout, retries, backoff))
            for symbol, exchange in requests
        }

    # Every task is finished here. fetch_one never raises, so each result is a quote or an error.
    return {pair: task.result() for pair, task in tasks.items()}


async def fetch_one(
    client: httpx.AsyncClient,
    gate: asyncio.Semaphore,
    symbol: str,
    exchange: str,
    timeout: float,
    retries: int,
    backoff: float,
) -> Quote | Exception:
    """One quote: a timeout per call, and retries with doubling backoff. Returns the quote or the last error."""
    attempt = 0  # 0 is the first try; 1..retries are the extra tries
    while True:
        try:
            # Wait for a free slot at the gate, then start this call's stopwatch.
            # The stopwatch starts only after we get a slot, so waiting in line doesn't count.
            async with gate, asyncio.timeout(timeout):
                response = await client.get(f"/market/quotes/{symbol}", params={"exchange": exchange})
                response.raise_for_status()  # turns a 503 into an httpx.HTTPStatusError
                quote: Quote = response.json()
                return quote
        except TimeoutError as error:
            # Too slow (KSTR, TIDL, ZPHR). A slow call won't get faster, so give up now instead of retrying,
            # which means a slow symbol never holds up the batch past its own timeout.
            return error
        except httpx.HTTPError as error:
            # A 503 (FERN, SABL) or a network error: worth another try, unless we're out of tries.
            if attempt == retries:
                return error  # keep the error that ended it, instead of crashing the batch
        # Note: CancelledError is not an Exception subclass, so none of the excepts above catch it.
        # It passes straight through, which is what makes cancelling the batch work.

        # Backoff: wait longer after each failure (0.25s, 0.5s, 1.0s for variant C).
        # We sleep outside the gate, so a request waiting to retry doesn't block one of the slots.
        await asyncio.sleep(backoff * 2**attempt)
        attempt += 1
