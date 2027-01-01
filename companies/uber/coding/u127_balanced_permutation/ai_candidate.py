"""Prefix blocks of a permutation.

For every k, decide whether the values 1..k occupy one contiguous block. The
main solution tracks the span of positions covered by 1..k. The variants
report the blocks, use constant extra memory, or accept repeated values. All
of them run in linear time.
"""

from typing import Dict, List, Optional, Sequence, Tuple

Window = Optional[Tuple[int, int]]


def _check_int(value: object) -> None:
    """Raise ValueError unless value is an int. A bool is rejected."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"expected an integer, got {value!r}")


def _index_by_value(p: Sequence[int]) -> List[int]:
    """Validate p and return a table whose entry v - 1 is the index of v."""
    n = len(p)
    index_of: List[int] = [-1] * n
    for i, value in enumerate(p):
        _check_int(value)
        if value > n:
            raise ValueError(f"value {value} is out of range for length {n}")
        if index_of[value - 1] != -1:
            raise ValueError(f"duplicate value {value}")
        index_of[value - 1] = i
    return index_of


def balanced_prefix_windows(p: Sequence[int]) -> List[Window]:
    """Return the (left, right) block that holds exactly 1..k, for each k.

    Indices are 0-based and inclusive. The entry is None when the values 1..k
    are not contiguous. Raise ValueError when p is not a permutation of 1..n.
    """
    index_of = _index_by_value(p)
    windows: List[Window] = []
    lo, hi = len(p), -1
    for k, i in enumerate(index_of, start=1):
        lo = min(lo, i)
        hi = max(hi, i)
        windows.append((lo, hi) if hi - lo + 1 == k else None)
    return windows


def balanced_prefix_string(p: Sequence[int]) -> str:
    """Return the n-character answer string for the permutation p."""
    return "".join("1" if w is not None else "0" for w in balanced_prefix_windows(p))


def balanced_prefix_string_low_memory(p: Sequence[int]) -> str:
    """Return the same string with constant extra memory besides the output.

    Start from the value 1 and repeatedly absorb the smaller neighbor. The
    caller promises that the values are distinct.
    """
    n = len(p)
    start = None
    for i, value in enumerate(p):
        _check_int(value)
        if value < 1 or value > n:
            raise ValueError(f"value {value} is out of range for length {n}")
        if value == 1:
            start = i
    if n == 0:
        return ""
    if start is None:
        raise ValueError("the value 1 is missing")

    beyond = n + 1  # Larger than every value, used past either end.
    left = right = start
    bits = ["1"]
    for k in range(2, n + 1):
        left_value = p[left - 1] if left > 0 else beyond
        right_value = p[right + 1] if right < n - 1 else beyond
        if left_value < right_value:
            left -= 1
            absorbed = left_value
        else:
            right += 1
            absorbed = right_value
        bits.append("1" if absorbed == k else "0")
    return "".join(bits)


def _scan(a: Sequence[int], found: List[bool]) -> None:
    """Record every block whose maximum is not to the left of its 1."""
    prefix = [0]
    for value in a:
        prefix.append(prefix[-1] + value)

    last_index: Dict[int, int] = {}
    unique_from = 0  # Left end of the duplicate-free window.
    peak = 0         # Maximum since the most recent 1, 0 before any 1.
    for right, value in enumerate(a):
        if value in last_index:
            unique_from = last_index[value] + 1
        last_index[value] = right

        if value == 1:
            peak = 1
        elif peak:
            peak = max(peak, value)
        if not peak:
            continue

        left = right - peak + 1
        if left < unique_from:
            continue
        if prefix[right + 1] - prefix[left] == peak * (peak + 1) // 2:
            found[peak - 1] = True


def balanced_prefix_string_with_repeats(a: Sequence[int]) -> str:
    """Return the answer string for any list of positive integers.

    Character k is '1' when some subarray of length k holds each of 1..k
    exactly once. Values may repeat and may exceed len(a).
    """
    for value in a:
        _check_int(value)
        if value < 1:
            raise ValueError(f"value {value} is not positive")
    found = [False] * len(a)
    _scan(a, found)
    _scan(a[::-1], found)
    return "".join("1" if hit else "0" for hit in found)


def count_aligned_steps(order: Sequence[int]) -> int:
    """Return how many steps t leave exactly the lights 1..t switched on."""
    _index_by_value(order)
    highest = 0
    aligned = 0
    for step, light in enumerate(order, start=1):
        highest = max(highest, light)
        aligned += highest == step
    return aligned
