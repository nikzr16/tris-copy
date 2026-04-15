"""Shared utilities for managing async concurrency."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def run_with_concurrency(
    items: list[T],
    limit: int,
    worker: Callable[[T], Awaitable[R]],
) -> list[R]:
    """Run async worker over items concurrently with a maximum limit, preserving input order."""
    concurrency_limit = max(limit, 1)
    if len(items) <= 1 or concurrency_limit == 1:
        return [await worker(item) for item in items]

    semaphore = asyncio.Semaphore(concurrency_limit)

    async def _bounded(item: T) -> R:
        async with semaphore:
            return await worker(item)

    tasks = [asyncio.create_task(_bounded(item)) for item in items]
    return list(await asyncio.gather(*tasks))
