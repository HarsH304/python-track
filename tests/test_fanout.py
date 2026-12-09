"""Tests for fetch_quotes, one per acceptance criterion.

They use httpx.MockTransport as a fake server: our own function answers each request,
so we can count calls, be slow, or fail on purpose. No network and no mock broker needed.
"""

import asyncio
import itertools
import time
from collections.abc import Callable, Coroutine
from typing import Any

import httpx
import pytest

from fanout import fetch_quotes

# A fake-server function: takes the request, returns the response.
Handler = Callable[[httpx.Request], Coroutine[Any, Any, httpx.Response]]

# 50 made-up (symbol, exchange) pairs: S0..S49 on NSE.
PAIRS = [(f"S{i}", "NSE") for i in range(50)]


def quote(request: httpx.Request) -> httpx.Response:
    """A successful quote response for whichever symbol was asked for."""
    return httpx.Response(200, json={"symbol": request.url.path.split("/")[-1], "ltp": "62.55"})


def run(
    handler: Handler,
    pairs: list[tuple[str, str]] = PAIRS,
    timeout: float = 1.0,
    retries: int = 3,
    backoff: float = 0.01,
) -> dict[tuple[str, str], dict[str, Any] | Exception]:
    """Run fetch_quotes against a fake server (no network), always with max 10 in flight."""

    async def go() -> dict[tuple[str, str], dict[str, Any] | Exception]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://test") as client:
            return await fetch_quotes(client, pairs, 10, timeout, retries, backoff)

    return asyncio.run(go())


def test_all_finish_and_never_more_than_10_in_flight() -> None:
    """All 50 requests finish, and the fake server never sees more than 10 at once."""
    in_flight = 0  # requests inside the fake server right now
    peak = 0  # the most we ever saw at once

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.01)  # stay "busy" briefly, so requests overlap
        in_flight -= 1
        return quote(request)

    results = run(handler)
    assert len(results) == 50
    assert all(isinstance(result, dict) for result in results.values())
    assert peak == 10  # never more than 10, and the limit was actually used


def test_slow_symbol_times_out_without_holding_up_the_batch() -> None:
    """A slow symbol ends with TimeoutError on its own timeout, and the other 49 are not delayed."""

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/SLOW"):
            await asyncio.sleep(10)  # far longer than the 0.2s timeout, like KSTR on the mock broker
        return quote(request)

    start = time.perf_counter()
    results = run(handler, pairs=[("SLOW", "NSE"), *PAIRS[:49]], timeout=0.2)
    elapsed = time.perf_counter() - start

    assert isinstance(results[("SLOW", "NSE")], TimeoutError)
    assert sum(isinstance(result, dict) for result in results.values()) == 49
    assert elapsed < 1.0  # the batch finished soon after the 0.2s timeout, not after 10s


def test_retries_stop_at_variant_limit_with_doubling_backoff() -> None:
    """A server that always says 503: exactly 1 try + 3 retries, waiting 0.25s, 0.5s, then 1.0s."""
    times: list[float] = []  # when each attempt reached the server

    async def handler(request: httpx.Request) -> httpx.Response:
        times.append(time.perf_counter())
        return httpx.Response(503)

    results = run(handler, pairs=[("DOWN", "NSE")], retries=3, backoff=0.25)  # variant C

    assert isinstance(results[("DOWN", "NSE")], httpx.HTTPStatusError)  # the error that ended it
    assert len(times) == 4  # 1 try + 3 retries, then it stopped
    gaps = [later - earlier for earlier, later in itertools.pairwise(times)]
    assert all(gap >= wait - 0.01 for gap, wait in zip(gaps, [0.25, 0.5, 1.0], strict=True))  # doubling


def test_cancel_stops_in_flight_requests_and_leaves_no_tasks() -> None:
    """Cancelling the batch stops the requests in flight and leaves no tasks behind."""
    in_flight = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal in_flight
        in_flight += 1
        try:
            await asyncio.sleep(10)  # hang, so requests are still in flight when we cancel
        finally:
            in_flight -= 1  # runs when the request is cancelled too
        return quote(request)

    async def go() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://test") as client:
            batch = asyncio.create_task(fetch_quotes(client, PAIRS, 10, 5.0, 3, 0.01))
            await asyncio.sleep(0.1)  # let the first 10 requests start
            assert in_flight == 10

            batch.cancel()
            with pytest.raises(asyncio.CancelledError):
                await batch

            assert in_flight == 0  # every in-flight request was cancelled
            assert asyncio.all_tasks() == {asyncio.current_task()}  # only this test's own task is left

    asyncio.run(go())
