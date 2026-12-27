"""m001: Maze solver on an existing codebase, with gates, keys, doors and bombs.

Each function below answers one part of the round. Mazes are lists of equal-length strings,
and a cell is a (row, column) pair counted from 0.
"""
from __future__ import annotations

import heapq
from collections import deque
from typing import Optional, Sequence

Cell = tuple[int, int]

START = "S"
END = "E"
WALL = "#"
OPEN = "."
PATH_MARK = "*"
GATE_RIGHT = ">"
GATE_LEFT = "<"
KEYS = "abcdef"
DOORS = "ABCDF"  # "E" is the exit, so key "e" has no door.
BOMB = "@"

_PLAIN = START + END + WALL + OPEN
_WITH_GATES = _PLAIN + GATE_RIGHT + GATE_LEFT
_WITH_KEYS = _WITH_GATES + KEYS + DOORS
_WITH_BOMBS = _WITH_KEYS + BOMB

_MOVES = ((-1, 0), (1, 0), (0, -1), (0, 1))  # up, down, left, right
_GATE_MOVE = {GATE_RIGHT: (0, 1), GATE_LEFT: (0, -1)}


# ---------------------------------------------------------------- validation helpers

def _check_rectangle(rows: Sequence[Sequence[object]]) -> tuple[int, int]:
    if not rows or not rows[0]:
        raise ValueError("the maze must have at least one row and one column")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("every row must have the same length")
    return len(rows), width


def _check_symbols(grid: Sequence[str], allowed: str) -> None:
    unknown = set().union(*grid) - set(allowed)
    if unknown:
        raise ValueError(f"unknown symbols: {sorted(unknown)}")


def _check_cell(cell: Cell, height: int, width: int) -> None:
    # A negative index would silently read from the end of a Python list.
    row, col = cell
    if not (0 <= row < height and 0 <= col < width):
        raise ValueError(f"cell {cell} is outside the maze")


def _locate(grid: Sequence[str], symbol: str) -> Cell:
    found = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == symbol]
    if len(found) != 1:
        raise ValueError(f"expected exactly one {symbol!r}, found {len(found)}")
    return found[0]


# ---------------------------------------------------------------- part 1: printing

def render_path(grid: Sequence[str], path: Sequence[Cell]) -> list[str]:
    """Return the rows of the maze with the path drawn on them.

    Every path cell shows PATH_MARK, but START and END keep their own symbols. An empty path
    returns the rows unchanged, and the input is not modified. Raise ValueError for a path cell outside the maze.
    """
    height, width = _check_rectangle(grid)
    canvas = [list(row) for row in grid]
    for cell in path:
        _check_cell(cell, height, width)
        row, col = cell
        if grid[row][col] not in (START, END):
            canvas[row][col] = PATH_MARK
    return ["".join(row) for row in canvas]


# ---------------------------------------------------------------- part 2: plain maze

def _plain_steps(rows: Sequence[str], wall: str, start: Cell, target: Cell) -> int:
    """Breadth-first search, level by level, on a flat grid with a blocked border."""
    height, width = len(rows), len(rows[0])
    stride = width + 2
    # 1 means "do not enter": a wall, the border, or a cell that was already queued.
    blocked = bytearray(b"\x01" * stride)
    for row in rows:
        blocked.append(1)
        blocked.extend(1 if ch == wall else 0 for ch in row)
        blocked.append(1)
    blocked.extend(b"\x01" * stride)

    source = (start[0] + 1) * stride + start[1] + 1
    goal = (target[0] + 1) * stride + target[1] + 1
    if source == goal:
        return 0
    blocked[source] = 1
    frontier, steps = [source], 0
    while frontier:
        steps += 1
        next_frontier = []
        for here in frontier:
            for there in (here - stride, here + stride, here - 1, here + 1):
                if not blocked[there]:
                    if there == goal:
                        return steps
                    blocked[there] = 1  # Mark when queued, so no cell is queued twice.
                    next_frontier.append(there)
        frontier = next_frontier
    return -1


def min_steps(grid: Sequence[str], target: str = END) -> int:
    """Return the fewest moves from START to the target symbol, or -1 if there is no route.

    The maze holds one START, one target, WALL and OPEN. Raise ValueError for an empty or
    ragged maze, an unknown symbol, or a missing or repeated START or target.
    """
    _check_rectangle(grid)
    if len(target) != 1 or target in (START, WALL, OPEN):
        raise ValueError("the target must be one symbol with no other meaning")
    _check_symbols(grid, START + WALL + OPEN + target)
    return _plain_steps(grid, WALL, _locate(grid, START), _locate(grid, target))


def min_steps_binary(maze: Sequence[str], start: Cell, target: Cell) -> int:
    """Return the fewest moves from start to target, or -1 if there is no route.

    Each row is a string in which "0" is open and "1" is a wall. Equal cells give 0. Raise
    ValueError for a malformed maze, or for a start or target that is outside it or a wall.
    """
    height, width = _check_rectangle(maze)
    _check_symbols(maze, "01")
    for cell in (start, target):
        _check_cell(cell, height, width)
        if maze[cell[0]][cell[1]] == "1":
            raise ValueError(f"cell {cell} is a wall")
    return _plain_steps(maze, "1", start, target)


# ---------------------------------------------------------------- part 3: gates

def get_neighbors(grid: Sequence[str], cell: Cell, forced: bool = True) -> list[Cell]:
    """Return the cells that one move can reach, listed as up, down, left, right.

    Walls and cells outside the maze are left out. With forced=True, GATE_RIGHT allows only a
    move right and GATE_LEFT only a move left. With forced=False, a gate forbids only the
    opposite move. Every other symbol allows all four moves. Raise ValueError if the cell is
    outside the maze or is a wall.
    """
    height, width = _check_rectangle(grid)
    _check_cell(cell, height, width)
    if grid[cell[0]][cell[1]] == WALL:
        raise ValueError(f"cell {cell} is a wall")
    return _open_neighbors(grid, cell, forced)


def _open_neighbors(grid: Sequence[str], cell: Cell, forced: bool) -> list[Cell]:
    """The unchecked core of get_neighbors, so a search validates the maze only once."""
    height, width = len(grid), len(grid[0])
    row, col = cell
    return [
        (row + dr, col + dc)
        for dr, dc in _allowed_moves(grid[row][col], forced)
        if 0 <= row + dr < height and 0 <= col + dc < width and grid[row + dr][col + dc] != WALL
    ]


def _allowed_moves(symbol: str, forced: bool) -> tuple[tuple[int, int], ...]:
    """Look at the cell being left, because a gate limits the exit and not the entry."""
    gate = _GATE_MOVE.get(symbol)
    if gate is None:
        return _MOVES
    if forced:
        return (gate,)
    opposite = (-gate[0], -gate[1])
    return tuple(move for move in _MOVES if move != opposite)


def min_steps_with_gates(grid: Sequence[str], forced: bool = True) -> int:
    """Return the fewest moves from START to END in a maze with gates, or -1.

    The forced flag has the same meaning as in get_neighbors. Raise ValueError for a malformed
    maze or an unknown symbol.
    """
    _check_rectangle(grid)
    _check_symbols(grid, _WITH_GATES)
    start, end = _locate(grid, START), _locate(grid, END)
    steps = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == end:
            return steps[cell]
        for neighbor in _open_neighbors(grid, cell, forced):
            if neighbor not in steps:
                steps[neighbor] = steps[cell] + 1
                queue.append(neighbor)
    return -1


# ---------------------------------------------------------------- parts 4 and 5: keys, bombs

def min_steps_with_keys(grid: Sequence[str]) -> int:
    """Return the fewest moves from START to END with gates, keys and doors, or -1.

    Entering a key cell picks up the key, and a door can be entered only while its key is held.
    Keys are never used up. Raise ValueError for a malformed maze or an unknown symbol, and
    BOMB counts as unknown here.
    """
    _check_rectangle(grid)
    _check_symbols(grid, _WITH_KEYS)
    route = find_route(grid)
    return -1 if route is None else len(route) - 1


def find_route(grid: Sequence[str], radius: int = 2, shape: str = "square") -> Optional[list[Cell]]:
    """Return the cells of one shortest route from START to END, both included, or None.

    All the rules apply: forced gates, keys, doors and bombs. A route may visit a cell more
    than once. Any shortest route is accepted. Raise ValueError for a malformed maze, an
    unknown symbol, a negative radius or an unknown shape.
    """
    height, width = _check_rectangle(grid)
    _check_symbols(grid, _WITH_BOMBS)
    start, end = _locate(grid, START), _locate(grid, END)
    get_affected_area(height, width, start, radius, shape)  # Validates radius and shape.
    gives, needs = _build_bits(grid, radius, shape)

    # A state is (cell, mask). previous doubles as the visited set.
    first = (start, 0)
    previous: dict[tuple[Cell, int], Optional[tuple[Cell, int]]] = {first: None}
    queue = deque([first])
    while queue:
        state = queue.popleft()
        cell, mask = state
        if cell == end:
            route = []
            step: Optional[tuple[Cell, int]] = state
            while step is not None:
                route.append(step[0])
                step = previous[step]
            return route[::-1]
        row, col = cell
        for dr, dc in _allowed_moves(grid[row][col], True):
            there = (row + dr, col + dc)
            if not (0 <= there[0] < height and 0 <= there[1] < width):
                continue
            if there in needs and not needs[there] & mask:
                continue  # A closed door, or a wall that still stands.
            following = (there, mask | gives.get(there, 0))
            if following not in previous:
                previous[following] = state
                queue.append(following)
    return None


def get_affected_area(
    height: int, width: int, cell: Cell, radius: int = 2, shape: str = "square"
) -> list[Cell]:
    """Return the cells that a bomb at the given cell reaches, top row first, left to right.

    The "square" shape holds every cell at most radius rows and at most radius columns away.
    The "plus" shape holds the cells of the same row or the same column at most radius away.
    The bomb's own cell is included, and cells outside the maze are left out. Raise ValueError
    for an empty maze, a cell outside it, a negative radius or an unknown shape.
    """
    if height < 1 or width < 1:
        raise ValueError("the maze must have at least one row and one column")
    _check_cell(cell, height, width)
    if radius < 0:
        raise ValueError("the radius must not be negative")
    if shape not in ("square", "plus"):
        raise ValueError(f"unknown shape: {shape!r}")
    row, col = cell
    return [
        (r, c)
        for r in range(max(0, row - radius), min(height, row + radius + 1))
        for c in range(max(0, col - radius), min(width, col + radius + 1))
        if shape == "square" or r == row or c == col
    ]


def _build_bits(
    grid: Sequence[str], radius: int, shape: str
) -> tuple[dict[Cell, int], dict[Cell, int]]:
    """Turn keys and bombs into bits of one mask.

    gives[cell] is the bit that is gained by entering the cell. needs[cell] is a set of bits,
    and the cell can be entered when the mask holds at least one of them. A door needs its key
    bit. A wall needs the bit of any bomb that reaches it. Cells not in needs are free.
    """
    height, width = len(grid), len(grid[0])
    symbols = set().union(*grid)
    gives: dict[Cell, int] = {}
    needs: dict[Cell, int] = {}
    # A key without a door in this maze gets no bit, because it cannot change the answer.
    useful = [key for key in KEYS if key in symbols and key.upper() in DOORS and key.upper() in symbols]
    key_bit = {key: 1 << i for i, key in enumerate(useful)}
    next_bit = 1 << len(useful)
    blast_bit: dict[tuple[Cell, ...], int] = {}
    bombs = []
    for r, row in enumerate(grid):
        for c, symbol in enumerate(row):
            if symbol == WALL:
                needs[(r, c)] = 0
            elif symbol in DOORS:
                needs[(r, c)] = key_bit.get(symbol.lower(), 0)
            elif symbol in key_bit:
                gives[(r, c)] = key_bit[symbol]
            elif symbol == BOMB:
                bombs.append((r, c))
    for bomb in bombs:
        walls = tuple((r, c) for r, c in get_affected_area(height, width, bomb, radius, shape)
                      if grid[r][c] == WALL)
        if not walls:
            continue  # A bomb that clears no wall gets no bit either.
        if walls not in blast_bit:
            blast_bit[walls] = next_bit
            for wall in walls:
                needs[wall] |= next_bit
            next_bit <<= 1
        gives[bomb] = blast_bit[walls]  # Bombs that clear the same walls share one bit.
    return gives, needs


def min_steps_with_bombs(grid: Sequence[str], radius: int = 2, shape: str = "square") -> int:
    """Return the fewest moves from START to END with every rule and with bombs, or -1.

    Entering a BOMB cell turns every WALL in get_affected_area into open floor for the rest of
    the walk. Doors, keys, gates and other bombs are not changed. Raise ValueError in the same
    cases as find_route.
    """
    route = find_route(grid, radius, shape)
    return -1 if route is None else len(route) - 1


# ---------------------------------------------------------------- energy variant

def min_energy(costs: Sequence[Sequence[Optional[int]]], start: Cell, target: Cell) -> int:
    """Return the least total energy needed to get from start to target, or -1.

    costs[r][c] is the energy paid each time that cell is entered, and None is a wall. The
    start cell is not paid for at the beginning, so equal cells give 0. Raise ValueError for a
    malformed grid, a negative cost, or a start or target that is outside the grid or a wall.
    """
    height, width = _check_rectangle(costs)
    if any(cost is not None and cost < 0 for row in costs for cost in row):
        raise ValueError("energy costs must not be negative")
    for cell in (start, target):
        _check_cell(cell, height, width)
        if costs[cell[0]][cell[1]] is None:
            raise ValueError(f"cell {cell} is a wall")
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        total, cell = heapq.heappop(heap)
        if cell == target:
            return total
        if total > best[cell]:
            continue  # A cheaper way to this cell was already processed.
        row, col = cell
        for dr, dc in _MOVES:
            r, c = row + dr, col + dc
            if 0 <= r < height and 0 <= c < width and costs[r][c] is not None:
                candidate = total + costs[r][c]
                if (r, c) not in best or candidate < best[(r, c)]:
                    best[(r, c)] = candidate
                    heapq.heappush(heap, (candidate, (r, c)))
    return -1
