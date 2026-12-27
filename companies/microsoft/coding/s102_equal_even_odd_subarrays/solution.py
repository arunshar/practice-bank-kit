"""s102: count subarrays with equally many even and odd numbers, plus variants.

A subarray is a non-empty run of neighboring elements. Zero is even, and a
negative number has the parity of its absolute value.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence


def _step(value: int) -> int:
    """Return +1 for an odd integer and -1 for an even one."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("every value must be an integer")
    # Python's % gives 0 or 1 here, even when value is negative.
    return 1 if value % 2 else -1


def count_balanced_subarrays(nums: Sequence[int]) -> int:
    """Return how many subarrays hold as many even as odd elements.

    Raise TypeError if any value is not an integer.
    """
    n = len(nums)
    # balance = odd minus even over the prefix. It stays in [-n, n], so a list
    # indexed by balance + n holds every possible count.
    seen = [0] * (2 * n + 1)
    seen[n] = 1  # The empty prefix has balance 0.
    position = n
    total = 0
    for value in nums:
        position += _step(value)
        # Every earlier prefix with this balance starts one balanced subarray.
        total += seen[position]
        seen[position] += 1
    return total


def longest_balanced_subarray(nums: Sequence[int]) -> int:
    """Return the length of the longest balanced subarray, or 0 if none exists."""
    first = {0: 0}  # balance -> shortest prefix length that has it
    balance = 0
    best = 0
    for length, value in enumerate(nums, start=1):
        balance += _step(value)
        # setdefault keeps the earliest position, which gives the longest run.
        best = max(best, length - first.setdefault(balance, length))
    return best


def list_balanced_subarrays(nums: Sequence[int]) -> list[tuple[int, int]]:
    """Return the (start, end) indices of every balanced subarray.

    Both ends are included. Pairs are ordered by end and then by start.
    """
    starts: dict[int, list[int]] = {0: [0]}
    balance = 0
    found: list[tuple[int, int]] = []
    for end, value in enumerate(nums):
        balance += _step(value)
        group = starts.setdefault(balance, [])
        found.extend((start, end) for start in group)
        group.append(end + 1)
    return found


def count_with_difference(nums: Sequence[int], difference: int) -> int:
    """Return how many subarrays have (odd elements - even elements) == difference.

    Raise TypeError if difference or any value is not an integer.
    """
    if isinstance(difference, bool) or not isinstance(difference, int):
        raise TypeError("difference must be an integer")
    seen = {0: 1}
    balance = 0
    total = 0
    for value in nums:
        balance += _step(value)
        # Look up before recording, so that difference 0 never counts an empty run.
        total += seen.get(balance - difference, 0)
        seen[balance] = seen.get(balance, 0) + 1
    return total


def count_more_odd_than_even(nums: Sequence[int]) -> int:
    """Return how many subarrays hold strictly more odd than even elements."""
    n = len(nums)
    seen = [0] * (2 * n + 1)
    seen[n] = 1
    position = n
    lower = 0  # number of earlier prefixes with a balance below the current one
    total = 0
    for value in nums:
        if _step(value) == 1:
            # Prefixes that were level with the old balance are now below it.
            lower += seen[position]
            position += 1
        else:
            position -= 1
            # Prefixes level with the new balance are no longer below it.
            lower -= seen[position]
        total += lower
        seen[position] += 1
    return total


def count_balanced_distinct(nums: Sequence[int]) -> int:
    """Return how many subarrays hold as many different even values as different odd values."""
    steps = [_step(value) for value in nums]
    total = 0
    for start in range(len(nums)):
        used: set[int] = set()
        balance = 0
        for index in range(start, len(nums)):
            if nums[index] not in used:
                used.add(nums[index])
                balance += steps[index]
            if balance == 0:
                total += 1
    return total


class BalancedCounter:
    """Count balanced subarrays while values arrive one at a time.

    The attribute total is the number of balanced subarrays so far.
    """

    def __init__(self) -> None:
        self.total = 0
        self._balance = 0
        self._seen = {0: 1}

    def add(self, value: int) -> int:
        """Add one value and return how many balanced subarrays end at it."""
        self._balance += _step(value)
        ending_here = self._seen.get(self._balance, 0)
        self._seen[self._balance] = ending_here + 1
        self.total += ending_here
        return ending_here


def _summarize(chunk: Sequence[int]) -> tuple[int, dict[int, int]]:
    """Return a chunk's final balance and how often each prefix balance occurs."""
    counts: dict[int, int] = {}
    balance = 0
    for value in chunk:
        balance += _step(value)
        counts[balance] = counts.get(balance, 0) + 1
    return balance, counts


def count_from_chunks(chunks: Iterable[Sequence[int]]) -> int:
    """Return the number of balanced subarrays of the chunks joined in order."""
    merged = {0: 1}
    offset = 0
    for chunk in chunks:
        # _summarize sees one chunk only, so it can run on that chunk's machine.
        final, counts = _summarize(chunk)
        for balance, times in counts.items():
            merged[offset + balance] = merged.get(offset + balance, 0) + times
        offset += final
    # Any two prefixes with the same balance enclose one balanced subarray.
    return sum(times * (times - 1) // 2 for times in merged.values())
