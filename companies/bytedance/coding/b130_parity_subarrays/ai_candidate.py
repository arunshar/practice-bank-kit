"""Count alternating-parity subarrays by tracking the run that ends at each index."""

from typing import Iterable, List, Sequence, Tuple


def _parity(value: int) -> int:
    """Return value's parity (0 even, 1 odd), rejecting non-integers."""
    if not isinstance(value, int):
        raise ValueError(f"expected an integer, got {value!r}")
    return value % 2


def _run_lengths(parities: Sequence[int]) -> List[int]:
    """Return, for each index, the length of the alternating run ending there."""
    lengths: List[int] = []
    for i, parity in enumerate(parities):
        if i > 0 and parity != parities[i - 1]:
            lengths.append(lengths[-1] + 1)
        else:
            lengths.append(1)
    return lengths


class AlternatingCounter:
    """Maintain the number of alternating subarrays of a growing stream."""

    def __init__(self) -> None:
        """Create an empty counter."""
        self._last_parity = None
        self._run = 0
        self._total = 0

    def add(self, value: int) -> int:
        """Add one value and return the updated count."""
        parity = _parity(value)
        self._run = self._run + 1 if parity != self._last_parity and self._run else 1
        self._last_parity = parity
        self._total += self._run
        return self._total


def count_alternating_subarrays(nums: Iterable[int]) -> int:
    """Return the number of contiguous subarrays whose parity alternates."""
    counter = AlternatingCounter()
    total = 0
    for value in nums:
        total = counter.add(value)
    return total


def longest_alternating_length(nums: Sequence[int]) -> int:
    """Return the length of the longest alternating contiguous subarray."""
    parities = [_parity(value) for value in nums]
    best = current = 1
    for previous, parity in zip(parities, parities[1:]):
        current = current + 1 if parity != previous else 1
        best = max(best, current)
    return best


def count_alternating_at_least(nums: Sequence[int], k: int) -> int:
    """Return the number of alternating subarrays of length at least k."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")
    lengths = _run_lengths([_parity(value) for value in nums])
    return sum(length - k + 1 for length in lengths if length >= k)


def count_alternating_in_ranges(
    nums: Sequence[int], queries: Sequence[Tuple[int, int]]
) -> List[int]:
    """Answer inclusive (left, right) range queries using precomputed runs."""
    lengths = _run_lengths([_parity(value) for value in nums])
    results: List[int] = []
    for left, right in queries:
        for index in (left, right):
            if isinstance(index, bool) or not isinstance(index, int):
                raise ValueError(f"index must be an integer: {index!r}")
        if not 0 <= left <= right < len(lengths):
            raise ValueError(f"invalid range: ({left}, {right})")
        # A run cannot extend past the left edge of the query.
        results.append(
            sum(min(lengths[i], i - left + 1) for i in range(left, right + 1))
        )
    return results
