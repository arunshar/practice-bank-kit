"""g143: First bad version, with one check at a time and with many checks at the same time.

Versions are numbered 1 to n. is_bad_version(v) returns True from the first bad
version on. Every function returns None when no version is bad.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

Check = Callable[[int], bool]


def _validate(n: int, workers: int = 1) -> None:
    if n < 1:
        raise ValueError("there must be at least one version")
    if workers < 1:
        raise ValueError("there must be at least one worker")


def _first_bad_in(low: int, high: int, is_bad_version: Check) -> int:
    """Return the first bad version in low..high, or high + 1 when there is none."""
    answer_at_most = high + 1
    while low < answer_at_most:
        # Python integers cannot overflow. In Java or C++ this form also keeps mid in range.
        mid = low + (answer_at_most - low) // 2
        if is_bad_version(mid):
            answer_at_most = mid
        else:
            low = mid + 1
    return low


def first_bad_version(n: int, is_bad_version: Check) -> int | None:
    """Return the first bad version, or None when every version is good.

    Raise ValueError when n is below 1.
    """
    _validate(n)
    found = _first_bad_in(1, n, is_bad_version)
    return found if found <= n else None


def _bucket_ends(n: int, workers: int) -> list[int]:
    """Return the last version of each bucket. Bucket i is ends[i-1] + 1 to ends[i]."""
    buckets = min(workers, n)
    return [i * n // buckets for i in range(1, buckets + 1)]


def first_bad_version_buckets(n: int, is_bad_version: Check, workers: int) -> int | None:
    """Return the first bad version, with one round of checks made at the same time.

    The first round checks the last version of every bucket together. The rest
    of the work is one check at a time inside one bucket. Raise ValueError when
    n or workers is below 1. An error from is_bad_version reaches the caller.
    """
    _validate(n, workers)
    ends = _bucket_ends(n, workers)
    with ThreadPoolExecutor(max_workers=len(ends)) as pool:
        # map returns the results in the order of ends, whatever order they finish in.
        bad = list(pool.map(is_bad_version, ends))
    i = next((i for i, is_bad in enumerate(bad) if is_bad), None)
    if i is None:
        return None
    low = ends[i - 1] + 1 if i > 0 else 1
    # ends[i] is known to be bad, so only the versions before it are open.
    return _first_bad_in(low, ends[i] - 1, is_bad_version)


def first_bad_version_all_buckets(n: int, is_bad_version: Check, workers: int) -> int | None:
    """Return the first bad version, with one full search running in every bucket.

    Raise ValueError when n or workers is below 1. An error from
    is_bad_version reaches the caller.
    """
    _validate(n, workers)
    ends = _bucket_ends(n, workers)
    starts = [1] + [end + 1 for end in ends[:-1]]

    def search(low: int, high: int) -> int:
        return _first_bad_in(low, high, is_bad_version)

    with ThreadPoolExecutor(max_workers=len(ends)) as pool:
        for found, end in zip(pool.map(search, starts, ends), ends):
            if found <= end:
                return found
    return None


def first_bad_version_rounds(n: int, is_bad_version: Check, workers: int) -> int | None:
    """Return the first bad version, with up to workers checks together in every round.

    Raise ValueError when n or workers is below 1. An error from
    is_bad_version reaches the caller.
    """
    _validate(n, workers)
    low, high = 1, n + 1  # The answer is in low..high, and n + 1 stands for "none".
    with ThreadPoolExecutor(max_workers=min(workers, n)) as pool:
        while low < high:
            candidates = high - low + 1
            checks = min(workers, candidates - 1)
            # Cut the candidates into checks + 1 parts and check the end of each part but the last.
            points = [low + i * candidates // (checks + 1) - 1 for i in range(1, checks + 1)]
            for point, bad in zip(points, list(pool.map(is_bad_version, points))):
                if bad:
                    high = point
                    break
                low = point + 1
    return low if low <= n else None
