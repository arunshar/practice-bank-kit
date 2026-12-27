"""l008: sum of an array whose number of dimensions is known only at run time."""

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


def arraySum(m: MultiDimArray) -> int:
    """Return the sum of all elements of `m`.

    An array with a dimension of size 0 has the sum 0. Raise ValueError if a
    size is negative or is not an integer.
    """
    return sum_kd_array(m, m.getDims())


def sum_kd_array(array: IndexedArray, dimensions: Sequence[int]) -> int:
    """Return the sum of all elements of `array`, whose sizes are `dimensions`.

    An array with a dimension of size 0 has the sum 0. An empty `dimensions`
    means one element, read with an empty index list. Raise ValueError if a size
    is negative or is not an integer.
    """
    sizes = _checked_sizes(dimensions)
    if 0 in sizes:
        return 0

    # The indices work like the wheels of an odometer. A wheel of size 1 never
    # moves, so leaving it out keeps the total carry work below 2N steps.
    moving_axes = [axis for axis, size in enumerate(sizes) if size > 1]
    moving_axes.reverse()  # The last axis turns fastest.

    indices = [0] * len(sizes)
    total = 0
    while True:
        total += array.get(indices)
        for axis in moving_axes:
            indices[axis] += 1
            if indices[axis] < sizes[axis]:
                break  # No carry is needed, so this is the next element.
            indices[axis] = 0  # Reset this wheel and carry to the next one.
        else:
            return total  # Every wheel wrapped around, so all elements are read.


def sum_kd_array_alternative(array: IndexedArray, dimensions: Sequence[int]) -> int:
    """Return the same value as `sum_kd_array`.

    The call depth grows with the number of dimensions, so use it for at most
    500 of them. Raise ValueError if a size is negative or is not an integer.
    """
    sizes = _checked_sizes(dimensions)
    if 0 in sizes:
        return 0
    indices = [0] * len(sizes)

    def sum_from(axis: int) -> int:
        """Sum all elements that share the indices chosen before `axis`."""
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

    Row-major order means that the last index changes fastest. The answer is 0
    when `start` equals `stop`. Raise ValueError for an invalid size, or unless
    0 <= start <= stop <= the number of elements.
    """
    sizes = _checked_sizes(dimensions)
    if not (_is_int(start) and _is_int(stop) and 0 <= start <= stop <= prod(sizes)):
        raise ValueError(f"invalid position range: {start!r} to {stop!r}")
    if start == stop:
        return 0

    moving_axes = [axis for axis, size in enumerate(sizes) if size > 1]
    moving_axes.reverse()

    # Turn the first position into indices. Each size acts as a number base.
    indices = [0] * len(sizes)
    rest = start
    for axis in moving_axes:
        rest, indices[axis] = divmod(rest, sizes[axis])

    total = array.get(indices)
    for _ in range(stop - start - 1):
        for axis in moving_axes:
            indices[axis] += 1
            if indices[axis] < sizes[axis]:
                break
            indices[axis] = 0
        total += array.get(indices)
    return total


def sum_with_workers(
    array: IndexedArray, dimensions: Sequence[int], workers: int
) -> int:
    """Return the sum of all elements, with up to `workers` reads at one time.

    `array.get` must be safe to call from several threads. Raise ValueError for
    an invalid size, or if `workers` is not an integer of at least 1.
    """
    sizes = _checked_sizes(dimensions)
    if not _is_int(workers) or workers < 1:
        raise ValueError(f"workers must be an integer of at least 1, got {workers!r}")
    count = prod(sizes)
    if count == 0:
        return 0

    parts = min(workers, count)
    cuts = [count * part // parts for part in range(parts + 1)]
    with ThreadPoolExecutor(max_workers=parts) as pool:
        # Each call to sum_positions owns its index list, so threads share none.
        return sum(
            pool.map(
                lambda part: sum_positions(array, sizes, cuts[part], cuts[part + 1]),
                range(parts),
            )
        )
