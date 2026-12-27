"""s037: Maximum subarray sum, then over K concatenations."""

from __future__ import annotations

from typing import Iterable, Iterator, Optional, Sequence

DEFAULT_MODULUS = 1_000_000_007


def _check_int(value: object, what: str) -> None:
    """Reject anything that is not a plain integer. A bool is a subclass of int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer, got {value!r}")


def _check_positive(value: object, what: str) -> None:
    _check_int(value, what)
    if value < 1:  # type: ignore[operator]
        raise ValueError(f"{what} must be at least 1, got {value}")


def _checked(nums: Iterable[int]) -> Iterator[int]:
    """Yield each number after checking it, and reject an empty input."""
    empty = True
    for value in nums:
        _check_int(value, "every entry")
        empty = False
        yield value
    if empty:
        raise ValueError("nums must not be empty")


def max_subarray_sum(nums: Iterable[int]) -> int:
    """Return the largest sum of a nonempty block of neighboring entries.

    Raise ValueError for an empty input or an entry that is not an integer.
    """
    best: Optional[int] = None
    current = 0  # best sum of a block that ends at the previous entry
    for value in _checked(nums):
        # The first entry starts a block. Later entries extend or restart.
        current = value if best is None else max(value, current + value)
        best = current if best is None else max(best, current)
    assert best is not None  # _checked raised if there was no entry
    return best


def max_repeated_subarray_sum(
    nums: Sequence[int], k: int, allow_empty: bool = False
) -> int:
    """Return the largest block sum in k copies of nums joined end to end.

    The block is nonempty unless allow_empty is true, and an empty block has
    sum 0. Raise ValueError for an empty nums, an entry that is not an
    integer, or a k that is not an integer of at least 1.
    """
    _check_positive(k, "k")
    total = sum(_checked(nums))
    n = len(nums)
    # Two copies are enough to see every block that crosses one join.
    copies = min(k, 2)
    best = max_subarray_sum(nums[i % n] for i in range(copies * n))
    if k > 2 and total > 0:
        # The best block crosses the join, so the other copies fit inside it.
        best += (k - 2) * total
    return max(best, 0) if allow_empty else best


def max_repeated_subarray_sum_mod(
    nums: Sequence[int], k: int, modulus: int = DEFAULT_MODULUS
) -> int:
    """Return the largest block sum in k copies of nums, modulo modulus.

    The empty block counts, with sum 0. The largest true sum is chosen, and
    that value is reduced into 0..modulus-1. Raise ValueError for a bad nums,
    a bad k, or a modulus that is not an integer of at least 1.
    """
    _check_positive(modulus, "modulus")
    return max_repeated_subarray_sum(nums, k, allow_empty=True) % modulus


def max_repeated_subarray_sum_stream(nums: Iterable[int], k: int) -> int:
    """Return the largest nonempty block sum in k copies of nums.

    nums may be an iterator that can be read only once. Raise ValueError for
    an empty nums, an entry that is not an integer, or a k that is not an
    integer of at least 1.
    """
    _check_positive(k, "k")
    total = 0
    current = 0  # best sum of a block that ends at the current entry
    best: Optional[int] = None  # best block inside one copy
    best_prefix = 0  # best sum of a nonempty block that starts the copy
    lowest_before = 0  # smallest sum of the entries before some position
    for value in _checked(nums):
        # total still excludes value, so this covers every proper prefix.
        lowest_before = min(lowest_before, total)
        total += value
        if best is None:
            current = best = best_prefix = value
        else:
            current = max(value, current + value)
            best = max(best, current)
            best_prefix = max(best_prefix, total)
    assert best is not None
    if k == 1:
        return best
    # A nonempty suffix is the whole copy without a proper prefix.
    best_suffix = total - lowest_before
    # Full copies go in the middle only when they add something.
    crossing = best_suffix + max(0, (k - 2) * total) + best_prefix
    return max(best, crossing)
