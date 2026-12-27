"""b090: majority element in linear time without sorting.

majority_element       a majority is promised, O(n) time, O(1) extra space
majority_or_none       no promise, returns None when there is no majority
frequent_elements      every value with a count above n / k, O(k) extra space
majority_fixed_width   counts the ones in each bit position, O(bits * n) time
majority_from_chunks   the data is split, and small summaries are combined

A majority fills strictly more than half of the positions, so exactly half is not enough.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

# (candidate, lead): the items read so far split into pairs of two different values,
# plus `lead` copies of the candidate. The candidate has no meaning when lead is 0.
_Summary = tuple[int, int]


def _vote(nums: Iterable[int]) -> _Summary:
    """Summarize the items with one pass of Boyer-Moore voting."""
    candidate, lead = 0, 0
    for value in nums:
        if lead == 0:
            candidate, lead = value, 1  # nothing is unpaired, so start a new candidate
        elif value == candidate:
            lead += 1
        else:
            lead -= 1  # pair this item with one copy of the candidate
    return candidate, lead


def _is_majority(nums: Sequence[int], value: int) -> bool:
    """Count the value, and compare in integers so that no rounding is involved."""
    count = sum(1 for item in nums if item == value)
    return 2 * count > len(nums)


def majority_or_none(nums: Sequence[int]) -> int | None:
    """Variant 1: Return the majority element, or None when there is none."""
    candidate, lead = _vote(nums)
    # With lead 0 every item is paired with a different one, so nothing exceeds half.
    if lead > 0 and _is_majority(nums, candidate):
        return candidate
    return None


def majority_element(nums: Sequence[int]) -> int:
    """Base problem: Return the majority element, or raise ValueError if there is none.

    The promise makes the counting pass optional. It stays because it turns a broken
    promise into an error, and a silent wrong value would be harder to find.
    """
    answer = majority_or_none(nums)
    if answer is None:
        raise ValueError("no value fills more than half of the positions")
    return answer


def frequent_elements(nums: Sequence[int], k: int) -> list[int]:
    """Variant 2: Return every value that occurs more than n / k times.

    This is the Misra-Gries method. It keeps at most k - 1 counters. When an item finds
    no free counter, it leaves together with one copy of each of the k - 1 kept values,
    so every removal takes k different values.
    """
    if k < 2:
        raise ValueError(f"k must be at least 2, got {k}")
    leads: dict[int, int] = {}
    for value in nums:
        if value in leads:
            leads[value] += 1
        elif len(leads) < k - 1:
            leads[value] = 1
        else:
            leads = {kept: lead - 1 for kept, lead in leads.items() if lead > 1}

    # Second pass: the survivors are only candidates, so count them exactly.
    # A dict keeps insertion order, which here is the order of first appearance.
    counts: dict[int, int] = {}
    for value in nums:
        if value in leads:
            counts[value] = counts.get(value, 0) + 1
    return [value for value, count in counts.items() if count * k > len(nums)]


def majority_fixed_width(nums: Sequence[int], bits: int = 32) -> int:
    """Variant 3: Return the majority element of signed integers with `bits` bits."""
    if bits < 1:
        raise ValueError(f"bits must be at least 1, got {bits}")
    low, high = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    for value in nums:
        if not low <= value <= high:
            raise ValueError(f"{value} does not fit in {bits} signed bits")

    pattern = 0
    for position in range(bits):
        # Python shifts keep the sign, so a negative value shows its two's complement bits.
        ones = sum((value >> position) & 1 for value in nums)
        if 2 * ones > len(nums):
            pattern |= 1 << position
    # The top bit carries the sign, so patterns above `high` stand for negative values.
    answer = pattern - (1 << bits) if pattern > high else pattern
    if not _is_majority(nums, answer):
        raise ValueError("no value fills more than half of the positions")
    return answer


def _join(first: _Summary, second: _Summary) -> _Summary:
    """Combine the summaries of two separate pieces of data."""
    if first[0] == second[0]:
        return first[0], first[1] + second[1]
    # Pair copies of one candidate with copies of the other until one runs out.
    larger, smaller = (first, second) if first[1] >= second[1] else (second, first)
    return larger[0], larger[1] - smaller[1]


def majority_from_chunks(chunks: Sequence[Sequence[int]]) -> int | None:
    """Variant 4: Return the majority of all chunks together, or None.

    Round 1: each machine sends its summary, and the summaries are joined.
    Round 2: each machine sends its length and its exact count of the one candidate.
    """
    total: _Summary = (0, 0)
    for chunk in chunks:
        total = _join(total, _vote(chunk))
    candidate, lead = total
    if lead == 0:
        return None
    size = sum(len(chunk) for chunk in chunks)
    count = sum(1 for chunk in chunks for item in chunk if item == candidate)
    return candidate if 2 * count > size else None


if __name__ == "__main__":
    print(majority_element([2, 2, 1, 1, 1, 2, 2]))  # 2
    print(frequent_elements([1, 2, 3, 1, 2, 1, 2, 4], 4))  # [1, 2]
