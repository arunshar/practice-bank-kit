"""Count contiguous subarrays in which neighbors differ in parity (b130)."""

from typing import Iterable, List, Sequence, Tuple


def _parity(value: int) -> int:
    """Return 0 for an even int and 1 for an odd int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"not an integer: {value!r}")
    # Python's % is non-negative for a positive divisor, so -3 gives 1.
    return value % 2


def _run_lengths(nums: Iterable[int]) -> List[int]:
    """For each index, the length of the longest valid block ending there."""
    lengths: List[int] = []
    previous = None
    for value in nums:
        parity = _parity(value)
        if previous is not None and parity != previous:
            lengths.append(lengths[-1] + 1)
        else:
            lengths.append(1)
        previous = parity
    return lengths


class AlternatingCounter:
    """Accept integers one at a time and report the count so far."""

    def __init__(self) -> None:
        """Start with no values."""
        self._previous = None
        self._length = 0  # length of the valid block ending at the last value
        self._longest = 0
        self._total = 0

    def add(self, value: int) -> int:
        """Append value and return the number of alternating subarrays so far."""
        parity = _parity(value)  # validate before any state changes
        if self._previous is not None and parity != self._previous:
            self._length += 1
        else:
            self._length = 1
        self._previous = parity
        self._longest = max(self._longest, self._length)
        # Exactly self._length valid subarrays end at this value.
        self._total += self._length
        return self._total


def count_alternating_subarrays(nums: Sequence[int]) -> int:
    """Return how many contiguous subarrays alternate between even and odd."""
    counter = AlternatingCounter()
    total = 0
    for value in nums:
        total = counter.add(value)
    return total


def longest_alternating_length(nums: Sequence[int]) -> int:
    """Return the length of the longest alternating subarray, or 0 if empty."""
    return max(_run_lengths(nums), default=0)


def count_alternating_at_least(nums: Sequence[int], k: int) -> int:
    """Return how many alternating subarrays have length k or more."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer of at least 1")
    # A block of length L ending here holds L - k + 1 long enough suffixes.
    return sum(max(0, length - k + 1) for length in _run_lengths(nums))


def count_alternating_in_ranges(
    nums: Sequence[int], queries: Sequence[Tuple[int, int]]
) -> List[int]:
    """Return the count for nums[left..right] (inclusive) for each query."""
    lengths = _run_lengths(nums)
    n = len(lengths)

    prefix = [0]  # prefix[i] is the sum of lengths[0:i]
    for length in lengths:
        prefix.append(prefix[-1] + length)

    run_end = [0] * n  # last index of the maximal block that holds index i
    for i in range(n - 1, -1, -1):
        continues = i + 1 < n and lengths[i + 1] > 1
        run_end[i] = run_end[i + 1] if continues else i

    answers: List[int] = []
    for left, right in queries:
        for index in (left, right):
            if isinstance(index, bool) or not isinstance(index, int):
                raise ValueError(f"not an index: {index!r}")
        if not 0 <= left <= right < n:
            raise ValueError(f"bad range: ({left}, {right})")
        # The first block is cut at left, so its lengths restart at 1.
        end = min(run_end[left], right)
        size = end - left + 1
        # Later blocks start inside the range, so their lengths are unchanged.
        answers.append(size * (size + 1) // 2 + prefix[right + 1] - prefix[end + 1])
    return answers
