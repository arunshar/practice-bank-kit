"""q009: obstacle checks for centered blocks on an endless integer line."""

from __future__ import annotations

from bisect import bisect_left, bisect_right, insort
from collections.abc import Iterable, Sequence

FREE = "1"

_FIELD_COUNT = {1: 2, 2: 3, 3: 2}


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own check.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_operation(operation: Sequence[int], allowed: tuple[int, ...]) -> None:
    """Raise ValueError unless the operation is well formed."""
    if not isinstance(operation, (list, tuple)):
        raise ValueError(f"operation must be a list or a tuple: {operation!r}")
    if not operation or not all(_is_int(field) for field in operation):
        raise ValueError(f"operation needs integer fields: {operation!r}")
    kind = operation[0]
    if kind not in allowed:
        raise ValueError(f"unknown operation type: {kind}")
    if len(operation) != _FIELD_COUNT[kind]:
        raise ValueError(f"wrong number of fields: {operation!r}")
    if kind == 2 and operation[2] < 1:
        raise ValueError(f"size must be at least 1: {operation[2]}")


def _is_clear(cells: list[int], low: int, high: int) -> bool:
    """Tell whether the sorted list has no value in the inclusive range."""
    index = bisect_left(cells, low)  # first obstacle at or after low
    return index == len(cells) or cells[index] > high


def _run(operations: Iterable[Sequence[int]], blocked: str, allowed: tuple[int, ...]) -> list[str]:
    cells: list[int] = []  # sorted obstacle coordinates
    occupied: set[int] = set()  # the same coordinates, for quick membership
    results: list[str] = []
    for operation in operations:
        _check_operation(operation, allowed)
        kind, x = operation[0], operation[1]
        if kind == 1:
            if x in occupied:
                raise ValueError(f"cell {x} already holds an obstacle")
            occupied.add(x)
            insort(cells, x)
        elif kind == 2:
            reach = operation[2] - 1
            results.append(FREE if _is_clear(cells, x - reach, x + reach) else blocked)
        else:
            if x not in occupied:
                raise ValueError(f"cell {x} holds no obstacle")
            occupied.remove(x)
            del cells[bisect_left(cells, x)]
    return results


def process_operations(operations: Iterable[Sequence[int]], blocked: str = "0") -> list[str]:
    """Return one string per [2, x, size] operation, in order.

    The string is "1" when no obstacle lies on the cells x - (size - 1) to
    x + (size - 1), both included, and `blocked` otherwise. [1, x] puts an
    obstacle on x. Raise ValueError for a malformed operation, a size below 1,
    or an obstacle on a cell that already holds one.
    """
    return _run(operations, blocked, (1, 2))


def process_operations_joined(operations: Iterable[Sequence[int]], blocked: str = "0") -> str:
    """Return the results of process_operations as one joined string."""
    return "".join(process_operations(operations, blocked))


def process_operations_batch(operations: Iterable[Sequence[int]], blocked: str = "0") -> list[str]:
    """Return the same results, and raise the same errors, as process_operations.

    The full list is available up front, and it can be very long.
    """
    if not isinstance(operations, (list, tuple)):
        operations = list(operations)  # two passes would exhaust an iterator

    # Pass 1: validate, and collect every coordinate that ever gets an obstacle.
    seen: set[int] = set()
    for operation in operations:
        _check_operation(operation, (1, 2))
        if operation[0] == 1:
            if operation[1] in seen:
                raise ValueError(f"cell {operation[1]} already holds an obstacle")
            seen.add(operation[1])
    coordinates = sorted(seen)
    rank = {x: position for position, x in enumerate(coordinates, start=1)}

    # Pass 2: a Fenwick tree counts the obstacles placed so far, by rank.
    tree = [0] * (len(coordinates) + 1)

    def count_first(position: int) -> int:
        """Count placed obstacles among the first `position` coordinates."""
        total = 0
        while position > 0:
            total += tree[position]
            position -= position & -position
        return total

    results: list[str] = []
    for operation in operations:
        if operation[0] == 1:
            position = rank[operation[1]]
            while position < len(tree):
                tree[position] += 1
                position += position & -position
        else:
            _, x, size = operation
            before = bisect_left(coordinates, x - (size - 1))
            through = bisect_right(coordinates, x + (size - 1))
            clear = count_first(before) == count_first(through)
            results.append(FREE if clear else blocked)
    return results


def process_operations_with_removal(
    operations: Iterable[Sequence[int]], blocked: str = "0"
) -> list[str]:
    """Return the type 2 results when [3, x] may also clear an obstacle.

    Everything else follows process_operations. Raise ValueError when [3, x]
    names a cell that holds no obstacle.
    """
    return _run(operations, blocked, (1, 2, 3))


def process_operations_building(
    operations: Iterable[Sequence[int]], blocked: str = "0"
) -> list[str]:
    """Return the type 2 results when a block that fits is also built.

    The cells of a built block stop being free for every later operation. A
    blocked question changes nothing. Raise ValueError for the same inputs as
    process_operations, and when [1, x] names a cell of a built block.
    """
    # Taken cells are disjoint inclusive intervals [starts[i], ends[i]].
    # Disjoint intervals have the same order by start and by end.
    starts: list[int] = []
    ends: list[int] = []

    def take(low: int, high: int) -> bool:
        """Claim the range when all of it is free, and report success."""
        index = bisect_left(ends, low)  # first interval that ends at or after low
        if index < len(starts) and starts[index] <= high:
            return False
        starts.insert(index, low)
        ends.insert(index, high)
        return True

    results: list[str] = []
    for operation in operations:
        _check_operation(operation, (1, 2))
        if operation[0] == 1:
            if not take(operation[1], operation[1]):
                raise ValueError(f"cell {operation[1]} is not free")
        else:
            _, x, size = operation
            results.append(FREE if take(x - (size - 1), x + (size - 1)) else blocked)
    return results


def largest_block_size(obstacles: Iterable[int], x: int) -> int | None:
    """Return the largest size that fits with its middle on x.

    Return 0 when x holds an obstacle, and None when there are no obstacles.
    Raise ValueError when x or an obstacle is not an integer.
    """
    cells = list(obstacles)
    if not _is_int(x) or not all(_is_int(cell) for cell in cells):
        raise ValueError("coordinates must be integers")
    # A block fits exactly when size - 1 < distance to the nearest obstacle.
    return min((abs(cell - x) for cell in cells), default=None)
