"""s069: longest identical arrays after merging contiguous blocks into sums."""

from collections import Counter
from itertools import accumulate
from typing import List, Optional, Sequence


def _check(values: Sequence[int], minimum: Optional[int]) -> None:
    """Raise ValueError for an empty array or a value that is not allowed."""
    if len(values) == 0:
        raise ValueError("each array needs at least one element")
    for value in values:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("every value must be an integer")
        if minimum is not None and value < minimum:
            raise ValueError(f"every value must be at least {minimum}")


def max_equal_length(a: Sequence[int], b: Sequence[int]) -> int:
    """Return the greatest length at which a and b can become identical.

    Both arrays hold positive integers. Return -1 when they cannot match.
    Raise ValueError for an empty array or a value that is not a positive int.
    """
    _check(a, 1)
    _check(b, 1)
    if sum(a) != sum(b):
        return -1

    i = j = 0            # elements consumed from a and from b
    sum_a = sum_b = 0    # sums of the open segments
    segments = 0
    while i < len(a):
        # Both segments are empty here, so each one takes its first element.
        sum_a, sum_b = a[i], b[j]
        i += 1
        j += 1
        # Only the smaller side can catch up. Equal totals keep the index
        # valid: the smaller side must still have elements left.
        while sum_a != sum_b:
            if sum_a < sum_b:
                sum_a += a[i]
                i += 1
            else:
                sum_b += b[j]
                j += 1
        segments += 1
    return segments


def longest_common_merge(a: Sequence[int], b: Sequence[int]) -> Optional[List[int]]:
    """Return the longest array that both a and b can become, or None.

    Both arrays hold positive integers.
    Raise ValueError for an empty array or a value that is not a positive int.
    """
    _check(a, 1)
    _check(b, 1)
    if sum(a) != sum(b):
        return None
    merged: List[int] = []
    last_cut = 0
    prefix_b = accumulate(b)
    current_b = next(prefix_b)
    for current_a in accumulate(a):
        while current_b < current_a:
            current_b = next(prefix_b)
        if current_a == current_b:           # a cut that both arrays allow
            merged.append(current_a - last_cut)
            last_cut = current_a
    return merged


def max_equal_length_nonnegative(a: Sequence[int], b: Sequence[int]) -> int:
    """Return the greatest identical length when values may also be zero.

    Return -1 when the arrays cannot match.
    Raise ValueError for an empty array or a value that is not an int >= 0.
    """
    _check(a, 0)
    _check(b, 0)
    if sum(a) != sum(b):
        return -1
    # A zero repeats a prefix sum, so count copies. The starting 0 is included.
    count_a = Counter(accumulate(a, initial=0))
    count_b = Counter(accumulate(b, initial=0))
    shared = sum(min(copies, count_b[value]) for value, copies in count_a.items())
    return shared - 1    # k + 1 shared cut points make k segments


def max_equal_length_signed(a: Sequence[int], b: Sequence[int]) -> int:
    """Return the greatest identical length when values may be any integers.

    Return -1 when the arrays cannot match.
    Raise ValueError for an empty array or a value that is not an int.
    """
    _check(a, None)
    _check(b, None)
    if sum(a) != sum(b):
        return -1
    # Longest common subsequence of the two prefix-sum lists. Only one row is kept.
    prefix_b = list(accumulate(b, initial=0))
    row = [0] * (len(prefix_b) + 1)
    for x in accumulate(a, initial=0):
        diagonal = 0     # value of row[j] in the previous row
        for j, y in enumerate(prefix_b):
            above = row[j + 1]
            if x == y:
                row[j + 1] = diagonal + 1
            elif row[j] > above:
                row[j + 1] = row[j]
            diagonal = above
    return row[-1] - 1


def max_equal_length_many(arrays: Sequence[Sequence[int]]) -> int:
    """Return the greatest length at which all the arrays can become identical.

    Every array holds positive integers. Return -1 when they cannot all match.
    Raise ValueError for an empty list, an empty array or a value that is not
    a positive int.
    """
    if len(arrays) == 0:
        raise ValueError("at least one array is needed")
    for values in arrays:
        _check(values, 1)
    total = sum(arrays[0])
    if any(sum(values) != total for values in arrays):
        return -1
    shared = set(accumulate(arrays[0]))
    for values in arrays[1:]:
        shared.intersection_update(accumulate(values))
    return len(shared)


def solve(text: str) -> str:
    """Return the answer for the program form of the task, as a string.

    The text holds n and m, then n values, then m values.
    Raise ValueError when the text does not have that form.
    """
    tokens = text.split()
    if any(ch not in "0123456789" for token in tokens for ch in token):
        raise ValueError("every token must be a non-negative decimal integer")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2 or len(numbers) != 2 + numbers[0] + numbers[1]:
        raise ValueError("the count of numbers does not match n and m")
    split = 2 + numbers[0]
    return str(max_equal_length(numbers[2:split], numbers[split:]))


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
