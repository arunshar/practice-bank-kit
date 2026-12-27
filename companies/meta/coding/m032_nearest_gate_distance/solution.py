"""m032: distance from every room to its nearest gate."""

from collections import deque
from heapq import heappop, heappush
from typing import Iterator, List, Optional, Tuple

WALL = -1
GATE = 0
EMPTY = 2**31 - 1

Grid = List[List[int]]
Cell = Tuple[int, int]


def _check_shape(grid: Grid) -> None:
    """Raise ValueError unless all rows have the same length."""
    if any(len(row) != len(grid[0]) for row in grid):
        raise ValueError("all rows must have the same length")


def _check_rooms(rooms: Grid) -> None:
    """Raise ValueError unless rooms is a valid unfilled floor."""
    _check_shape(rooms)
    for row in rooms:
        for value in row:
            # type() is used because False == 0 would pass as a gate.
            if type(value) is not int or value not in (WALL, GATE, EMPTY):
                raise ValueError(f"unexpected cell value: {value!r}")


def _neighbors(grid: Grid, row: int, col: int) -> Iterator[Cell]:
    """Yield the side neighbors that lie inside the grid."""
    if row > 0:
        yield row - 1, col
    if row + 1 < len(grid):
        yield row + 1, col
    if col > 0:
        yield row, col - 1
    if col + 1 < len(grid[0]):
        yield row, col + 1


def _gates(grid: Grid) -> List[Cell]:
    """Return the gates from top to bottom, and left to right in a row."""
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == GATE
    ]


def fill_gate_distances(rooms: Grid) -> None:
    """Replace each EMPTY cell with its number of steps to the nearest gate.

    Rooms that cannot reach a gate stay EMPTY. The grid changes in place.
    Raise ValueError, and change nothing, when the grid is not valid.
    """
    _check_rooms(rooms)
    queue = deque(_gates(rooms))
    while queue:
        row, col = queue.popleft()
        for r, c in _neighbors(rooms, row, col):
            # EMPTY also means "not visited yet", so no extra set is needed.
            if rooms[r][c] == EMPTY:
                rooms[r][c] = rooms[row][col] + 1
                queue.append((r, c))


def nearest_gates(rooms: Grid) -> List[List[Optional[Cell]]]:
    """Return a new grid with the (row, col) of the nearest gate per cell.

    A gate names itself. Walls and rooms that cannot reach a gate hold None.
    On a tie, the gate with the smaller row, then smaller column, is chosen.
    Raise ValueError when the grid is not valid. The input does not change.
    """
    _check_rooms(rooms)
    owner: List[List[Optional[Cell]]] = [[None] * len(row) for row in rooms]
    # The gates enter in (row, col) order, and this order settles the ties.
    queue = deque(_gates(rooms))
    for row, col in queue:
        owner[row][col] = (row, col)
    while queue:
        row, col = queue.popleft()
        for r, c in _neighbors(rooms, row, col):
            if rooms[r][c] == EMPTY and owner[r][c] is None:
                owner[r][c] = owner[row][col]
                queue.append((r, c))
    return owner


def open_gate(rooms: Grid, row: int, col: int) -> int:
    """Turn a room of a filled grid into a gate and correct the distances.

    The grid changes in place. Return the number of cells whose value changed,
    including the new gate. Return 0 when the cell is already a gate.
    Raise ValueError when the cell is a wall or lies outside the grid.
    """
    if not (0 <= row < len(rooms) and 0 <= col < len(rooms[row])):
        raise ValueError("the cell lies outside the grid")
    if rooms[row][col] == WALL:
        raise ValueError("a wall cannot become a gate")
    if rooms[row][col] == GATE:
        return 0
    rooms[row][col] = GATE
    changed = 1
    queue = deque([(row, col)])
    while queue:
        at_row, at_col = queue.popleft()
        distance = rooms[at_row][at_col] + 1
        for r, c in _neighbors(rooms, at_row, at_col):
            # A wall is -1, so it is never larger than the new distance.
            if rooms[r][c] > distance:
                rooms[r][c] = distance
                changed += 1
                queue.append((r, c))
    return changed


def cheapest_gate_costs(costs: Grid) -> List[List[Optional[int]]]:
    """Return a new grid with the smallest cost from each room to a gate.

    A trip pays the value of its starting room and of every room it passes.
    Walls stay WALL, gates stay GATE, and rooms that cannot reach a gate hold
    None. Raise ValueError when the grid is not valid. The input does not
    change.
    """
    _check_shape(costs)
    for line in costs:
        for value in line:
            if type(value) is not int or value < WALL:
                raise ValueError(f"unexpected cell value: {value!r}")
    best: List[List[Optional[int]]] = [
        [value if value in (WALL, GATE) else None for value in line]
        for line in costs
    ]
    heap = [(0, r, c) for r, c in _gates(costs)]  # equal keys form a heap
    while heap:
        total, row, col = heappop(heap)
        for r, c in _neighbors(costs, row, col):
            # The cost to leave (r, c) is the same towards every neighbor, so
            # the first neighbor to leave the heap already gives the minimum.
            if best[r][c] is None:
                best[r][c] = total + costs[r][c]
                heappush(heap, (total + costs[r][c], r, c))
    return best
