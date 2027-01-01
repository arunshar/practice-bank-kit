"""u127: which value groups 1..k fill a contiguous block of an array."""

from typing import List, Optional, Sequence, Tuple


def _require_int(value: object) -> None:
    """Raise ValueError unless value is a real int (bool does not count)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"entry {value!r} is not an integer")


def _positions(p: Sequence[int]) -> List[int]:
    """Return where[v - 1] = index of value v, after validating p."""
    n = len(p)
    where = [-1] * n
    for index, value in enumerate(p):
        _require_int(value)
        # The range check comes first: a zero or negative value would
        # otherwise index silently from the end of the list.
        if not 1 <= value <= n:
            raise ValueError(f"value {value} is outside 1..{n}")
        if where[value - 1] != -1:
            raise ValueError(f"value {value} appears more than once")
        where[value - 1] = index
    return where


def balanced_prefix_string(p: Sequence[int]) -> str:
    """Return a string of n characters for the permutation p of 1..n.

    Character k (counting from 1) is '1' when some contiguous subarray of p
    holds exactly the values 1..k, and '0' otherwise. An empty p gives ''.
    Raise ValueError when p is not a permutation of 1..n.
    """
    return "".join("0" if w is None else "1" for w in balanced_prefix_windows(p))


def balanced_prefix_windows(p: Sequence[int]) -> List[Optional[Tuple[int, int]]]:
    """Return one entry per k from 1 to n for the permutation p.

    Entry k - 1 is the (left, right) pair of 0-based inclusive indices of the
    contiguous subarray that holds exactly the values 1..k, or None when there
    is no such subarray. Raise ValueError when p is not a permutation of 1..n.
    """
    windows: List[Optional[Tuple[int, int]]] = []
    left, right = len(p), -1
    for k, index in enumerate(_positions(p), start=1):
        left = min(left, index)
        right = max(right, index)
        # [left, right] is the shortest span covering 1..k. It holds k wanted
        # values, so it has no intruder exactly when its length is k.
        windows.append((left, right) if right - left + 1 == k else None)
    return windows


def balanced_prefix_string_low_memory(p: Sequence[int]) -> str:
    """Return the same string as balanced_prefix_string.

    Extra memory, apart from the output, must stay constant. The caller
    promises distinct values. Raise ValueError for an entry that is not an
    int, a value outside 1..n, or a non-empty p without the value 1.
    """
    n = len(p)
    start = -1
    for index, value in enumerate(p):
        _require_int(value)
        if not 1 <= value <= n:
            raise ValueError(f"value {value} is outside 1..{n}")
        if value == 1:
            start = index
    if n == 0:
        return ""
    if start == -1:
        raise ValueError("value 1 is missing")

    answer = ["1"]  # The value 1 on its own is a valid block.
    left = right = start
    largest = 1
    for size in range(2, n + 1):
        # Grow toward the smaller neighbor. n + 1 stands for "off the edge".
        before = p[left - 1] if left > 0 else n + 1
        after = p[right + 1] if right + 1 < n else n + 1
        if before < after:
            left -= 1
            largest = max(largest, before)
        else:
            right += 1
            largest = max(largest, after)
        # `size` distinct positive values with maximum `size` are 1..size.
        answer.append("1" if largest == size else "0")
    return "".join(answer)


def _mark_max_on_right(a: Sequence[int], found: List[bool]) -> None:
    """Set found[k - 1] for blocks whose maximum is at or right of their 1."""
    n = len(a)
    prefix_sum = [0] * (n + 1)
    last_seen = {}
    distinct_from = 0  # Smallest left end such that a[left..right] is distinct.
    largest = 0        # Maximum since the latest 1, or 0 before the first 1.
    for right, value in enumerate(a):
        prefix_sum[right + 1] = prefix_sum[right] + value
        distinct_from = max(distinct_from, last_seen.get(value, -1) + 1)
        last_seen[value] = right
        if value == 1:
            largest = 1
        elif largest:
            largest = max(largest, value)
        if not largest:
            continue
        # If the block ends here with its maximum in this stretch, then its
        # length must be `largest`, which fixes the left end.
        left = right - largest + 1
        if left < distinct_from:
            continue
        # `largest` distinct positive integers have this sum only if they are
        # 1..largest, because that is the smallest possible sum.
        total = prefix_sum[right + 1] - prefix_sum[left]
        if total == largest * (largest + 1) // 2:
            found[largest - 1] = True


def balanced_prefix_string_with_repeats(a: Sequence[int]) -> str:
    """Return a string of len(a) characters for a list of positive integers.

    Values may repeat and may exceed len(a). Character k (counting from 1) is
    '1' when some contiguous subarray of length k holds each of 1..k once,
    and '0' otherwise. Raise ValueError for an entry that is not a positive
    int.
    """
    for value in a:
        _require_int(value)
        if value < 1:
            raise ValueError(f"value {value} is not positive")
    found = [False] * len(a)
    _mark_max_on_right(a, found)
    _mark_max_on_right(a[::-1], found)  # Mirror: maximum left of the 1.
    return "".join("1" if ok else "0" for ok in found)


def count_aligned_steps(order: Sequence[int]) -> int:
    """Return how many steps t leave exactly the lights 1..t switched on.

    order[t - 1] is the light that is switched on at step t, and every light
    starts off. An empty order gives 0. Raise ValueError when order is not a
    permutation of 1..n.
    """
    _positions(order)  # Only the validation is needed here.
    largest = 0
    count = 0
    for step, light in enumerate(order, start=1):
        largest = max(largest, light)
        # `step` distinct lights are on. They are 1..step if none is larger.
        if largest == step:
            count += 1
    return count
