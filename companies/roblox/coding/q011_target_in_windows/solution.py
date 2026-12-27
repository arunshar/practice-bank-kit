"""Fixed-size windows and a target value: reference solution for q011."""

from collections import Counter, deque
from typing import Deque, Dict, Iterable, Iterator, List, Optional, Tuple


def _window_counts(nums: List[int], k: int, target: int) -> Iterator[int]:
    """Yield the number of targets in each length-k window, by start."""
    n = len(nums)
    if k <= 0 or k > n:
        return  # No window fits, so there is nothing to yield.

    # Count the first window by index. A slice would copy k elements.
    count = 0
    for i in range(k):
        if nums[i] == target:
            count += 1
    yield count

    # Moving from start - 1 to start changes exactly two positions.
    for start in range(1, n - k + 1):
        if nums[start - 1] == target:  # This element leaves.
            count -= 1
        if nums[start + k - 1] == target:  # This element enters.
            count += 1
        yield count


def windows_containing_target(nums: List[int], k: int, target: int) -> List[int]:
    """Return, in increasing order, the start of every length-k window that
    holds target at least once.

    Return [] when k <= 0 or k > len(nums).
    """
    return [
        start
        for start, count in enumerate(_window_counts(nums, k, target))
        if count > 0
    ]


def best_window_start(nums: List[int], k: int, target: int) -> int:
    """Return the start of the length-k window with the most copies of target.

    Ties go to the smallest start. Return -1 when k <= 0 or k > len(nums).
    """
    best_start = -1
    best_count = -1  # Any real count beats this, so start 0 is accepted.
    for start, count in enumerate(_window_counts(nums, k, target)):
        if count > best_count:  # A strict test keeps the earliest tie.
            best_start, best_count = start, count
    return best_start


def window_contents_with_target(
    nums: List[int], k: int, target: int
) -> List[List[int]]:
    """Return the elements of every length-k window that holds target, in
    order of start.

    Return [] when k <= 0 or k > len(nums).
    """
    return [
        nums[start : start + k]
        for start in windows_containing_target(nums, k, target)
    ]


def best_window_starts(
    nums: List[int], k: int, targets: Iterable[int]
) -> Dict[int, int]:
    """Return a dictionary from each target to the start of the length-k
    window with the most copies of that target.

    Ties go to the smallest start. Every target maps to -1 when k <= 0 or
    k > len(nums).
    """
    wanted = set(targets)
    n = len(nums)
    if k <= 0 or k > n:
        return {target: -1 for target in wanted}

    counts = {target: 0 for target in wanted}
    for i in range(k):
        if nums[i] in counts:
            counts[nums[i]] += 1
    best_counts = dict(counts)
    best_starts = {target: 0 for target in wanted}

    for start in range(1, n - k + 1):
        leaving, entering = nums[start - 1], nums[start + k - 1]
        if leaving in counts:
            counts[leaving] -= 1
        if entering in counts:
            counts[entering] += 1
            # Only the entering value can have a higher count than before.
            if counts[entering] > best_counts[entering]:
                best_counts[entering] = counts[entering]
                best_starts[entering] = start
    return best_starts


def most_repeated_window(nums: List[int], k: int) -> Optional[Tuple[int, int]]:
    """Return (start, value) for the length-k window in which one value
    appears the most times.

    Ties go to the smallest start, then to the smallest value. Return None
    when k <= 0 or k > len(nums).
    """
    n = len(nums)
    if k <= 0 or k > n:
        return None

    counts: Counter = Counter()
    for i in range(k):
        counts[nums[i]] += 1
    best_count = max(counts.values())
    best_value = min(v for v, c in counts.items() if c == best_count)
    best_start = 0

    for start in range(1, n - k + 1):
        leaving, entering = nums[start - 1], nums[start + k - 1]
        counts[leaving] -= 1
        if counts[leaving] == 0:
            del counts[leaving]  # Keep at most k keys.
        counts[entering] += 1
        # Only the entering value can set a new record.
        if counts[entering] > best_count:
            best_count = counts[entering]
            best_start, best_value = start, entering
    return best_start, best_value


def best_window_start_from_stream(
    values: Iterable[int], k: int, target: int
) -> int:
    """Return the start of the length-k window with the most copies of target,
    reading values once from left to right.

    Ties go to the smallest start. Return -1 when k <= 0 or when fewer than k
    values arrive.
    """
    if k <= 0:
        return -1
    hits: Deque[int] = deque()  # Positions of targets in the current window.
    best_start = -1
    best_count = -1
    for end, value in enumerate(values):
        start = end - k + 1
        if value == target:
            hits.append(end)
        if hits and hits[0] < start:  # At most one position expires per step.
            hits.popleft()
        if start >= 0 and len(hits) > best_count:
            best_start, best_count = start, len(hits)
    return best_start
