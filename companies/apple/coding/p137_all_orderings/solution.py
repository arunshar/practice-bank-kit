"""p137: list every ordering of distinct integers, with variants for repeats."""

from collections import Counter
from math import factorial
from typing import Iterator, List, Optional, Sequence


def _check_nums(nums: Sequence[int]) -> None:
    """Raise ValueError unless every element is an int (bool is refused)."""
    for value in nums:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"every element must be an integer, got {value!r}")


def _check_int_in_range(value: object, low: int, high: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if not low <= value <= high:
        raise ValueError(f"{name} is outside its allowed range")


def _search(nums: Sequence[int], length: int) -> List[List[int]]:
    """Backtrack over distinct values, with an explicit stack.

    Invariant: remaining[i] plus the uses of i in path equals the number of
    copies of values[i] in the input.
    """
    counts = Counter(nums)
    values = sorted(counts)
    remaining = [counts[value] for value in values]
    results: List[List[int]] = []
    path: List[int] = []  # indices into values, one per filled position
    i = 0  # next value index to try at the current position
    while True:
        if len(path) == length:
            results.append([values[j] for j in path])  # a fresh list
            i = len(values)  # nothing more to try here, so go back
        while i < len(values) and remaining[i] == 0:
            i += 1
        if i < len(values):
            # Choose this value and move to the next position.
            remaining[i] -= 1
            path.append(i)
            i = 0
        elif path:
            # Undo the last choice and try the value after it.
            i = path.pop()
            remaining[i] += 1
            i += 1
        else:
            return results


def permute(nums: Sequence[int]) -> List[List[int]]:
    """Return every ordering of distinct integers, in any order.

    An empty input has one ordering, the empty list. Raise ValueError if an
    element is not an integer or if a value repeats.
    """
    _check_nums(nums)
    if len(set(nums)) != len(nums):
        raise ValueError("nums must not repeat a value")
    results: List[List[int]] = []
    path: List[int] = []
    used = [False] * len(nums)  # used[i] is True while nums[i] is in path

    def extend() -> None:
        if len(path) == len(nums):
            results.append(path[:])  # a copy, because path keeps changing
            return
        for i, value in enumerate(nums):
            if used[i]:
                continue
            used[i] = True
            path.append(value)
            extend()
            path.pop()
            used[i] = False

    extend()
    return results


def unique_permutations(nums: Sequence[int]) -> List[List[int]]:
    """Return every distinct ordering of all the elements, in any order.

    An empty input has one ordering, the empty list. Raise ValueError if an
    element is not an integer.
    """
    _check_nums(nums)
    return _search(nums, len(nums))


def _advance(items: List[int]) -> bool:
    """Change items to its successor in place, or return False if it is last."""
    # Find the rightmost position whose value is smaller than its neighbor.
    pivot = len(items) - 2
    while pivot >= 0 and items[pivot] >= items[pivot + 1]:
        pivot -= 1
    if pivot < 0:
        return False
    # The suffix never rises, so the first larger value from the right is the
    # smallest value in the suffix that is larger than the pivot.
    swap = len(items) - 1
    while items[swap] <= items[pivot]:
        swap -= 1
    items[pivot], items[swap] = items[swap], items[pivot]
    # The suffix still never rises, so reversing it sorts it.
    left, right = pivot + 1, len(items) - 1
    while left < right:
        items[left], items[right] = items[right], items[left]
        left += 1
        right -= 1
    return True


def iter_unique_permutations(nums: Sequence[int]) -> Iterator[List[int]]:
    """Return an iterator over the distinct orderings in lexicographic order.

    Each ordering is a new list, and the iterator does not keep earlier ones.
    Raise ValueError at the call if an element is not an integer.
    """
    _check_nums(nums)
    items = sorted(nums)

    # The inner generator lets the check above run at the call.
    def generate() -> Iterator[List[int]]:
        yield items[:]
        while _advance(items):
            yield items[:]

    return generate()


def unique_arrangements(nums: Sequence[int], length: int) -> List[List[int]]:
    """Return every distinct ordering of exactly length elements, in any order.

    Raise ValueError if an element is not an integer, or if length is not an
    integer from 0 to len(nums).
    """
    _check_nums(nums)
    _check_int_in_range(length, 0, len(nums), "length")
    return _search(nums, length)


def _count_from_multiplicities(counts: Counter) -> int:
    total = factorial(sum(counts.values()))
    for copies in counts.values():
        total //= factorial(copies)
    return total


def count_unique_permutations(nums: Sequence[int]) -> int:
    """Return the number of distinct orderings of all the elements.

    Raise ValueError if an element is not an integer.
    """
    _check_nums(nums)
    return _count_from_multiplicities(Counter(nums))


def next_permutation(nums: Sequence[int]) -> Optional[List[int]]:
    """Return the ordering right after nums in lexicographic order.

    Return None if nums is already the last ordering. The input is not
    modified. Raise ValueError if an element is not an integer.
    """
    _check_nums(nums)
    items = list(nums)
    return items if _advance(items) else None


def kth_unique_permutation(nums: Sequence[int], k: int) -> List[int]:
    """Return the ordering at place k in lexicographic order, counting from 1.

    Raise ValueError if an element is not an integer, or if k is not an
    integer from 1 to the number of distinct orderings.
    """
    _check_nums(nums)
    counts = Counter(nums)
    total = _count_from_multiplicities(counts)
    _check_int_in_range(k, 1, total, "k")
    values = sorted(counts)
    skip = k - 1  # orderings that come before the answer
    result: List[int] = []
    for left in range(len(nums), 0, -1):
        # total is the number of orderings of the elements that are left.
        for value in values:
            # A share counts[value] / left of them starts with this value.
            block = total * counts[value] // left
            if skip < block:
                result.append(value)
                counts[value] -= 1
                total = block
                break
            skip -= block
    return result
