"""i018: Robot vacuum on an eight-direction grid."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Iterator, Sequence

Cell = tuple[int, int]

# The eight moves as (row change, column change), clockwise from "up".
DIRECTIONS: tuple[Cell, ...] = (
    (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1),
)

# The largest number of cells that coverage_plan accepts.
MAX_PLAN_CELLS = 10


def reachable_cells(
    rows: int,
    cols: int,
    start: Cell,
    blocked: Iterable[Cell] = (),
    allow_squeeze: bool = True,
) -> list[Cell]:
    """Return every cell that a vacuum at start can visit, in row-major order.

    The start itself is included. With allow_squeeze=False, a diagonal move is
    refused when both cells beside that diagonal are blocked. Raise ValueError
    for a bad size, a cell outside the grid, or a blocked start.
    """
    return union_reachable_cells(rows, cols, [start], blocked, allow_squeeze)


def union_reachable_cells(
    rows: int,
    cols: int,
    starts: Sequence[Cell],
    blocked: Iterable[Cell] = (),
    allow_squeeze: bool = True,
) -> list[Cell]:
    """Return every cell that at least one vacuum can visit, in row-major order.

    Each vacuum is judged alone, so two of them may share a start. Each cell is
    listed once. Raise ValueError when starts is empty, and in the cases that
    reachable_cells lists.
    """
    walls = _checked_walls(rows, cols, blocked)
    if not starts:
        raise ValueError("at least one start is needed")
    for start in starts:
        _check_open(rows, cols, start, walls)

    # Multi-source BFS. A cell is marked when it enters the queue, so it enters
    # at most once even when several neighbors or several vacuums reach it.
    seen = [[False] * cols for _ in range(rows)]
    queue: deque[Cell] = deque()
    for row, col in starts:
        if not seen[row][col]:
            seen[row][col] = True
            queue.append((row, col))
    while queue:
        for row, col in _neighbors(rows, cols, queue.popleft(), walls, allow_squeeze):
            if not seen[row][col]:
                seen[row][col] = True
                queue.append((row, col))
    return [(r, c) for r in range(rows) for c in range(cols) if seen[r][c]]


def coverage_plan(
    rows: int,
    cols: int,
    first: Cell,
    second: Cell,
    blocked: Iterable[Cell] = (),
) -> list[tuple[Cell, Cell]]:
    """Return the pair of positions after every tick of a plan with the fewest ticks.

    Together the two vacuums visit every cell that either can reach.

    Item t is the pair (cell of the first vacuum, cell of the second vacuum)
    after t ticks, and item 0 is the pair of starts. In one tick each vacuum
    moves to a neighbor or waits. The two may never share a cell, swap cells,
    or cross on the two diagonals of one 2x2 square. Any shortest schedule is
    accepted. Raise ValueError for bad input, for equal starts, or when more
    than MAX_PLAN_CELLS cells must be visited.
    """
    walls = _checked_walls(rows, cols, blocked)
    _check_open(rows, cols, first, walls)
    _check_open(rows, cols, second, walls)
    if first == second:
        raise ValueError("the two vacuums need different starts")
    cells = union_reachable_cells(rows, cols, [first, second], walls)
    if len(cells) > MAX_PLAN_CELLS:
        raise ValueError(f"at most {MAX_PLAN_CELLS} cells can be planned")

    # Number the cells, so that a set of visited cells is a bit mask.
    number = {cell: i for i, cell in enumerate(cells)}
    options = [
        [i] + [number[n] for n in _neighbors(rows, cols, cell, walls, True)]
        for i, cell in enumerate(cells)
    ]
    everything = (1 << len(cells)) - 1

    # BFS over joint states (first, second, visited). Every edge is one tick.
    State = tuple[int, int, int]
    a, b = number[first], number[second]
    state: State = (a, b, 1 << a | 1 << b)
    parent: dict[State, State | None] = {state: None}
    queue: deque[State] = deque([state])
    while queue:
        state = queue.popleft()
        a, b, mask = state
        if mask == everything:
            break
        for next_a in options[a]:
            for next_b in options[b]:
                if _collide(cells[a], cells[next_a], cells[b], cells[next_b]):
                    continue
                child = (next_a, next_b, mask | 1 << next_a | 1 << next_b)
                if child not in parent:
                    parent[child] = state
                    queue.append(child)
    # The loop ends through the break: solution.md proves that a plan exists.
    plan: list[tuple[Cell, Cell]] = []
    step: State | None = state
    while step is not None:
        plan.append((cells[step[0]], cells[step[1]]))
        step = parent[step]
    plan.reverse()
    return plan


def final_matrix(
    grid: Sequence[str],
    start: Cell,
    stop_everything: bool = True,
    order: Sequence[Cell] = DIRECTIONS,
) -> list[str]:
    """Return the grid with 'V' on every visited cell after the walk ends.

    The grid uses '.' for an open cell and '#' for a blocker. From its cell the
    vacuum tries the directions in the given order. It ignores cells that are
    outside the grid or already visited, and it moves to the first open cell.
    When no direction is left, it goes back the way it came and goes on from
    there. When it tries a blocker, the whole walk ends if stop_everything is
    true. Otherwise it only skips that direction. Blockers stay '#'. Raise
    ValueError for a malformed grid, a bad or blocked start, or an order that
    does not hold each of the eight directions once.
    """
    if not grid or not grid[0]:
        raise ValueError("the grid needs at least one cell")
    rows, cols = len(grid), len(grid[0])
    if any(len(line) != cols for line in grid):
        raise ValueError("all rows need the same length")
    if any(mark not in ".#" for line in grid for mark in line):
        raise ValueError("a cell must be '.' or '#'")
    if len(order) != len(DIRECTIONS) or any(d not in order for d in DIRECTIONS):
        raise ValueError("order must hold each of the eight directions once")
    _check_cell(rows, cols, start)
    if grid[start[0]][start[1]] == "#":
        raise ValueError("the start is blocked")

    matrix = [list(line) for line in grid]
    matrix[start[0]][start[1]] = "V"
    # The stack is the path back to the start. Each entry remembers which
    # directions it still has to try, so no recursion is needed.
    stack: list[tuple[Cell, Iterator[Cell]]] = [(start, iter(order))]
    while stack:
        (row, col), untried = stack[-1]
        for d_row, d_col in untried:
            r, c = row + d_row, col + d_col
            if not (0 <= r < rows and 0 <= c < cols) or matrix[r][c] == "V":
                continue
            if matrix[r][c] == "#":
                if stop_everything:
                    return ["".join(line) for line in matrix]
                continue
            matrix[r][c] = "V"
            stack.append(((r, c), iter(order)))
            break
        else:
            stack.pop()
    return ["".join(line) for line in matrix]


def _neighbors(
    rows: int, cols: int, cell: Cell, walls: set[Cell], allow_squeeze: bool
) -> Iterator[Cell]:
    """Yield the open cells that one move from cell can reach."""
    row, col = cell
    for d_row, d_col in DIRECTIONS:
        r, c = row + d_row, col + d_col
        if not (0 <= r < rows and 0 <= c < cols) or (r, c) in walls:
            continue
        # For a straight move one of these two cells is the open cell itself,
        # so the test can only refuse a diagonal move.
        if not allow_squeeze and (r, col) in walls and (row, c) in walls:
            continue
        yield r, c


def _collide(a: Cell, next_a: Cell, b: Cell, next_b: Cell) -> bool:
    """Say whether two simultaneous moves break a collision rule."""
    if next_a == next_b:
        return True
    # Two moves meet halfway exactly when their midpoints are equal. For two
    # moving vacuums that is a swap or a crossing of diagonals. Two vacuums
    # that both wait on different cells have different midpoints.
    return a[0] + next_a[0] == b[0] + next_b[0] and a[1] + next_a[1] == b[1] + next_b[1]


def _check_cell(rows: int, cols: int, cell: Cell) -> None:
    """Raise ValueError unless cell is a pair of plain ints inside the grid."""
    if not isinstance(cell, tuple) or len(cell) != 2 or any(type(x) is not int for x in cell):
        raise ValueError("a cell must be a (row, column) tuple of ints")
    if not (0 <= cell[0] < rows and 0 <= cell[1] < cols):
        raise ValueError(f"cell {cell} is outside the grid")


def _checked_walls(rows: int, cols: int, blocked: Iterable[Cell]) -> set[Cell]:
    """Validate the size and the blocked cells, and return them as a set."""
    if type(rows) is not int or type(cols) is not int or rows < 1 or cols < 1:
        raise ValueError("rows and cols must be positive ints")
    walls = set()
    for cell in blocked:
        _check_cell(rows, cols, cell)
        walls.add(cell)
    return walls


def _check_open(rows: int, cols: int, start: Cell, walls: set[Cell]) -> None:
    """Raise ValueError unless start is an open cell of the grid."""
    _check_cell(rows, cols, start)
    if start in walls:
        raise ValueError("the start is blocked")
