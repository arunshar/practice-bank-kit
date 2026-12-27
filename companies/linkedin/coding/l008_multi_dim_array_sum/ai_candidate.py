"""l008: sum the elements of a k-dimensional array that is read one element at a time.

The traversal counts through the index tuples in row-major order, so it needs no
recursion and no fixed number of loops. Position ranges and a threaded sum build
on the same counter.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from math import prod
from typing import Protocol, Sequence


class IndexedArray(Protocol):
    """An array object that can only be read one element at a time."""

    def get(self, indices: Sequence[int]) -> int:
        """Return the element at `indices`, which holds one index per dimension."""
        ...


class MultiDimArray(IndexedArray, Protocol):
    """An array object that also reports its own sizes."""

    def getDims(self) -> Sequence[int]:
        """Return the size of each dimension."""
        ...


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _checked_sizes(dimensions: Sequence[int]) -> list[int]:
    """Copy the sizes, and reject any size that is not a non-negative integer."""
    sizes = list(dimensions)
    for size in sizes:
        if not _is_int(size) or size < 0:
            raise ValueError(f"each size must be a non-negative integer, got {size!r}")
    return sizes


def _moving_axes(sizes: Sequence[int]) -> list[int]:
    """Return the axes with more than one index, fastest-changing axis first."""
    return [axis for axis in range(len(sizes) - 1, -1, -1) if sizes[axis] > 1]


def _advance(indices: list[int], sizes: Sequence[int], axes: Sequence[int]) -> bool:
    """Move `indices` to the next element, or return False after the last one."""
    for axis in axes:
        indices[axis] += 1
        if indices[axis] < sizes[axis]:
            return True
        indices[axis] = 0
    return False


def _indices_at(position: int, sizes: Sequence[int]) -> list[int]:
    """Convert a row-major position into one index per dimension."""
    strides = [1] * len(sizes)
    for axis in range(len(sizes) - 2, -1, -1):
        strides[axis] = strides[axis + 1] * sizes[axis]
    return [position // stride % size for stride, size in zip(strides, sizes)]


def arraySum(m: MultiDimArray) -> int:
    """Return the sum of all elements of `m`, using the sizes that it reports."""
    return sum_kd_array(m, m.getDims())


def sum_kd_array(array: IndexedArray, dimensions: Sequence[int]) -> int:
    """Return the sum of all elements of `array`, whose sizes are `dimensions`.

    The traversal is iterative and uses O(k) extra space. Raise ValueError if a
    size is negative or is not an integer.
    """
    sizes = _checked_sizes(dimensions)
    if not sizes or 0 in sizes:
        return 0

    axes = _moving_axes(sizes)
    indices = [0] * len(sizes)
    total = array.get(indices)
    while _advance(indices, sizes, axes):
        total += array.get(indices)
    return total


def sum_kd_array_alternative(array: IndexedArray, dimensions: Sequence[int]) -> int:
    """Return the same value as `sum_kd_array`, using depth-first recursion.

    The call depth is the number of dimensions plus one.
    """
    sizes = _checked_sizes(dimensions)
    if 0 in sizes:
        return 0
    indices = [0] * len(sizes)

    def sum_from(axis: int) -> int:
        if axis == len(sizes):
            return array.get(indices)
        subtotal = 0
        for index in range(sizes[axis]):
            indices[axis] = index
            subtotal += sum_from(axis + 1)
        return subtotal

    return sum_from(0)


def sum_positions(
    array: IndexedArray, dimensions: Sequence[int], start: int, stop: int
) -> int:
    """Return the sum of the elements at row-major positions start to stop - 1.

    Raise ValueError for an invalid size, or unless
    0 <= start <= stop <= the number of elements.
    """
    sizes = _checked_sizes(dimensions)
    if not (_is_int(start) and _is_int(stop) and 0 <= start <= stop <= prod(sizes)):
        raise ValueError(f"invalid position range: {start!r} to {stop!r}")
    if start == stop:
        return 0

    axes = _moving_axes(sizes)
    indices = _indices_at(start, sizes)
    total = array.get(indices)
    for _ in range(stop - start - 1):
        _advance(indices, sizes, axes)
        total += array.get(indices)
    return total


def sum_with_workers(
    array: IndexedArray, dimensions: Sequence[int], workers: int
) -> int:
    """Return the sum of all elements, reading separate position ranges in threads.

    `array.get` must be safe to call from several threads. Raise ValueError for
    an invalid size, or if `workers` is not an integer of at least 1.
    """
    sizes = _checked_sizes(dimensions)
    if not _is_int(workers) or workers < 1:
        raise ValueError(f"workers must be an integer of at least 1, got {workers!r}")
    count = prod(sizes)
    if count == 0:
        return 0

    chunk = max(1, count // workers)
    ranges = [(low, min(low + chunk, count)) for low in range(0, count, chunk)]
    with ThreadPoolExecutor(max_workers=len(ranges)) as pool:
        futures = [
            pool.submit(sum_positions, array, sizes, low, high) for low, high in ranges
        ]
        return sum(future.result() for future in futures)
