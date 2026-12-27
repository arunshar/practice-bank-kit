"""Reference solution for m065: merge sorted arrays and keep each value once."""
from __future__ import annotations

import heapq
import re
from bisect import bisect_right
from typing import Iterable, Iterator, List, Sequence, Tuple

_INTEGER = re.compile(r"[+-]?[0-9]+")  # ASCII digits only, unlike int()


def _require_nondecreasing(values: Sequence[int]) -> None:
    for index in range(1, len(values)):
        if values[index] < values[index - 1]:
            raise ValueError("every input array must be in nondecreasing order")


def merge_three_unique(a: Sequence[int], b: Sequence[int], c: Sequence[int]) -> List[int]:
    """Return every value of a, b and c once, in increasing order.

    Raise ValueError when an input is not in nondecreasing order.
    The inputs are not changed.
    """
    for values in (a, b, c):
        _require_nondecreasing(values)

    merged: List[int] = []
    i = j = k = 0
    # Invariant: merged holds each value smaller than every unread value, once.
    while i < len(a) or j < len(b) or k < len(c):
        heads = []  # at most three values, so this is constant space
        if i < len(a):
            heads.append(a[i])
        if j < len(b):
            heads.append(b[j])
        if k < len(c):
            heads.append(c[k])
        smallest = min(heads)
        merged.append(smallest)
        # Step past every copy, so this value cannot be the minimum again.
        while i < len(a) and a[i] == smallest:
            i += 1
        while j < len(b) and b[j] == smallest:
            j += 1
        while k < len(c) and c[k] == smallest:
            k += 1
    return merged


def merge_many_unique(arrays: Sequence[Sequence[int]]) -> List[int]:
    """Return every value of the sorted arrays once, in increasing order.

    Raise ValueError when an input is not in nondecreasing order.
    """
    return list(merge_unique_streams(arrays))


def merge_unique_streams(streams: Iterable[Iterable[int]]) -> Iterator[int]:
    """Yield every value of the sorted streams once, in increasing order.

    The streams may be endless. The first result needs one value from each
    stream. Raise ValueError on reading a value smaller than the previous
    value of the same stream.
    """
    iterators = [iter(stream) for stream in streams]
    heap: List[Tuple[int, int]] = []  # (current value, stream number)
    for number, iterator in enumerate(iterators):
        for value in iterator:
            heap.append((value, number))
            break  # take only the first value
    heapq.heapify(heap)

    has_last = False
    last = 0
    while heap:
        value, number = heap[0]
        if not has_last or value != last:
            yield value
            has_last, last = True, value
        # Refill from the same stream only after the value was delivered.
        for following in iterators[number]:
            if following < value:
                raise ValueError("every stream must be in nondecreasing order")
            heapq.heapreplace(heap, (following, number))
            break
        else:
            heapq.heappop(heap)  # this stream has ended


def _after_run(values: Sequence[int], start: int) -> int:
    """Return the first index after the run of equal values that begins at start."""
    target = values[start]
    size = len(values)
    # Double the step until it leaves the run, then search the last gap.
    inside, step = start, 1
    while start + step < size and values[start + step] == target:
        inside = start + step
        step *= 2
    return bisect_right(values, target, inside + 1, min(start + step, size))


def merge_three_unique_long_runs(
    a: Sequence[int], b: Sequence[int], c: Sequence[int]
) -> List[int]:
    """Return every value of a, b and c once, in increasing order.

    The inputs must be in nondecreasing order, and this is not checked.
    Read few elements when the inputs hold few distinct values.
    """
    arrays = (a, b, c)
    positions = [0, 0, 0]
    # Remember each list's current value, so finding the minimum reads nothing.
    heads = {n: values[0] for n, values in enumerate(arrays) if len(values) > 0}
    merged: List[int] = []
    while heads:
        smallest = min(heads.values())
        merged.append(smallest)
        for number in [n for n, head in heads.items() if head == smallest]:
            values = arrays[number]
            positions[number] = _after_run(values, positions[number])
            if positions[number] < len(values):
                heads[number] = values[positions[number]]
            else:
                del heads[number]
    return merged


def _parse_line(line: str) -> List[int]:
    tokens = line.split()
    if not all(_INTEGER.fullmatch(token) for token in tokens):
        raise ValueError("every token must be an integer")
    count, *values = [int(token) for token in tokens]
    if count != len(values):
        raise ValueError("the stated length must match the number of values")
    return values


def solve(text: str) -> str:
    """Return the merged values separated by spaces.

    The text has three lines, each with a length and then that many values.
    Blank lines are ignored. Raise ValueError when the text is malformed.
    """
    lines = [line for line in text.split("\n") if line.strip()]
    if len(lines) != 3:
        raise ValueError("expected exactly three arrays")
    a, b, c = (_parse_line(line) for line in lines)
    return " ".join(str(value) for value in merge_three_unique(a, b, c))
