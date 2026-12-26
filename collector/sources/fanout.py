"""Bounded, ordered fan-out for independent stack probes."""

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor


def map_stacks[Stack, Result](
    probe: Callable[[Stack], Result], stacks: Iterable[Stack], *, concurrency: int
) -> list[Result]:
    """Run probes in workers and return inventory order; callers own filtering and failure policy."""
    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        return list(pool.map(probe, stacks))
