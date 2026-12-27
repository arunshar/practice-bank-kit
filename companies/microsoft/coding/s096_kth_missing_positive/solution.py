"""Kth missing positive number, with three variants."""

from __future__ import annotations

from collections.abc import Iterable, Sequence


def kth_missing_positive(numbers: Sequence[int], k: int) -> int:
    """Return the k-th positive integer that is absent from numbers.

    numbers is strictly increasing and holds positive integers. k counts from 1.
    An empty list gives k. Raise ValueError when k is below 1 or when the first
    element is below 1. The ordering itself is the caller's promise.
    """
    _check_k(k)
    if len(numbers) > 0 and numbers[0] < 1:
        raise ValueError("numbers must be positive")
    return _kth_missing_above(numbers, k, floor=0)


def kth_missing_after_first(numbers: Sequence[int], k: int) -> int:
    """Return the k-th integer larger than numbers[0] that is absent from numbers.

    numbers is strictly increasing and may hold zero or negative values.
    k counts from 1. Raise ValueError when k is below 1 or numbers is empty.
    """
    _check_k(k)
    if len(numbers) == 0:
        raise ValueError("numbers must not be empty")
    # With the floor one below the first element, that element fills the first
    # slot, so the gaps that remain are exactly the ones after it.
    return _kth_missing_above(numbers, k, floor=numbers[0] - 1)


def kth_missing_unsorted(values: Iterable[int], k: int) -> int:
    """Return the k-th positive integer that is absent from values.

    values may be in any order and may hold duplicates, zeros and negatives.
    Values below 1 are ignored. k counts from 1. Raise ValueError when k is
    below 1.
    """
    _check_k(k)
    present = {value for value in values if value >= 1}
    # The answer is at least k. Start there and step past each present value.
    candidate = k
    present_so_far = sum(1 for value in present if value <= k)
    # candidate - present_so_far is the number of missing integers <= candidate.
    while candidate - present_so_far < k:
        candidate += 1
        if candidate in present:
            present_so_far += 1
    return candidate


def kth_missing_many(numbers: Sequence[int], queries: Iterable[int]) -> list[int]:
    """Return the k-th missing positive integer for each k in queries, in order.

    numbers must be strictly increasing and positive, and each k counts from 1.
    Raise ValueError when numbers breaks that rule or when any k is below 1.
    """
    previous = 0
    for number in numbers:
        if number <= previous:
            raise ValueError("numbers must be positive and strictly increasing")
        previous = number
    return [kth_missing_positive(numbers, k) for k in queries]


def _check_k(k: int) -> None:
    if k < 1:
        raise ValueError("k must be at least 1")


def _kth_missing_above(numbers: Sequence[int], k: int, floor: int) -> int:
    """Return the k-th integer above floor that is absent from numbers.

    Every element must be larger than floor. If no integer were missing,
    numbers[i] would equal floor + i + 1, so the surplus counts the missing ones.
    """
    low, high = 0, len(numbers)
    # Find the first index with at least k missing integers before its element.
    while low < high:
        middle = (low + high) // 2
        missing_before = numbers[middle] - floor - (middle + 1)
        if missing_before < k:
            low = middle + 1
        else:
            high = middle
    # Exactly low elements are smaller than the answer.
    return floor + k + low
