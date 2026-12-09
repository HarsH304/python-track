"""Fetch variant C's 50 quotes from the mock broker and print what happened.

Start the mock broker first (in the training starter: make mock-broker), then run:
    uv run python -m fanout ~/training-tracks-starter/data/trading/instruments.csv
"""

import asyncio
import csv
import sys
import time

import httpx

from fanout import fetch_quotes

# Variant C: request every instrument except these three NSE ones, which leaves 50 pairs.
EXCLUDE = {("MPLR", "NSE"), ("PINEHF", "NSE"), ("UMBR", "NSE")}


def load_pairs(path: str) -> list[tuple[str, str]]:
    """Read (symbol, exchange) pairs from instruments.csv, minus the excluded ones."""
    with open(path, newline="") as file:
        pairs = [(row["symbol"], row["exchange"]) for row in csv.DictReader(file)]
    return [pair for pair in pairs if pair not in EXCLUDE]


async def main(path: str) -> None:
    pairs = load_pairs(path)
    start = time.perf_counter()
    async with httpx.AsyncClient(base_url="http://localhost:38100") as client:
        # Variant C's settings: 10 in flight, 2.5s per call, 3 retries, first backoff 0.25s.
        results = await fetch_quotes(client, pairs, max_in_flight=10, timeout=2.5, retries=3, backoff=0.25)
    elapsed = time.perf_counter() - start

    # Expected: 50 requests, 47 quotes, about 3s, and only KSTR, TIDL and ZPHR timing out.
    quotes = sum(not isinstance(result, Exception) for result in results.values())
    print(f"{len(results)} requests, {quotes} quotes, {elapsed:.1f}s")
    for (symbol, exchange), result in results.items():
        if isinstance(result, Exception):
            print(f"  {symbol} {exchange}: {type(result).__name__} {result}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
