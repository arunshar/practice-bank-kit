"""Maze solver with gates, keys, doors and bombs.

Every search is a breadth-first search over the smallest state that decides future moves. The
plain maze needs only the cell. Keys and bombs add a bitmask, so the walls and doors that are
open can be read from the state and the maze itself is never modified. The energy variant uses
Dijkstra's algorithm.
"""
from __future__ import annotations

import heapq
from collections import deque
from typing import Iterable, Optional, Sequence

Cell = tuple[int, int]
State = tuple[int, int, int]

START = "S"
END = "E"
WALL = "#"
OPEN = "."
PATH_MARK = "*"
BOMB = "@"
KEYS = "abcdef"
DOORS = "ABCDF"
GATES = {">": (0, 1), "<": (0, -1)}

UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)

GATE_SYMBOLS = {START, END, WALL, OPEN, *GATES}
KEY_SYMBOLS = GATE_SYMBOLS | set(KEYS) | set(DOORS)
ALL_SYMBOLS = KEY_SYMBOLS | {BOMB}


# Validation

def _dimensions(rows: Sequence[Sequence[object]]) -> tuple[int, int]:
    """Return (height, width), or raise ValueError for an empty or ragged maze."""
    if not rows or not rows[0]:
        raise ValueError("maze must not be empty")
    height, width = len(rows), len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("maze rows must have equal length")
    return height, width


def _require_symbols(grid: Sequence[str], allowed: Iterable[str]) -> None:
    unexpected = {ch for row in grid for ch in row} - set(allowed)
    if unexpected:
        raise ValueError(f"unexpected symbols in maze: {sorted(unexpected)}")


def _require_inside(cell: Cell, height: int, width: int) -> None:
    row, col = cell
    if not (0 <= row < height and 0 <= col < width):
        raise ValueError(f"cell {cell} is outside the maze")


def _find_unique(grid: Sequence[str], symbol: str) -> Cell:
    positions = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == symbol]
    if len(positions) != 1:
        raise ValueError(f"maze must contain exactly one {symbol!r}")
    return positions[0]


# Part 1: printing

def render_path(grid: Sequence[str], path: Sequence[Cell]) -> list[str]:
    """Return the maze rows with the path drawn on top, keeping START and END visible."""
    height, width = _dimensions(grid)
    canvas = [list(row) for row in grid]
    for cell in path:
        _require_inside(cell, height, width)
    for row, col in path[1:-1]:
        canvas[row][col] = PATH_MARK
    return ["".join(row) for row in canvas]


# Part 2: plain maze

def _shortest_plain(rows: Sequence[str], wall: str, start: Cell, target: Cell) -> int:
    """Breadth-first search that expands one distance level at a time."""
    height, width = len(rows), len(rows[0])
    visited = [bytearray(width) for _ in range(height)]
    visited[start[0]][start[1]] = 1
    level = [start]
    steps = 0
    while level:
        next_level: list[Cell] = []
        for cell in level:
            if cell == target:
                return steps
            row, col = cell
            for dr, dc in DIRECTIONS:
                r, c = row + dr, col + dc
                if 0 <= r < height and 0 <= c < width and not visited[r][c] and rows[r][c] != wall:
                    visited[r][c] = 1
                    next_level.append((r, c))
        level = next_level
        steps += 1
    return -1


def min_steps(grid: Sequence[str], target: str = END) -> int:
    """Return the fewest moves from START to the target symbol, or -1 if unreachable."""
    _dimensions(grid)
    if len(target) != 1 or target in (START, WALL, OPEN):
        raise ValueError(f"invalid target symbol: {target!r}")
    _require_symbols(grid, (START, WALL, OPEN, target))
    return _shortest_plain(grid, WALL, _find_unique(grid, START), _find_unique(grid, target))


def min_steps_binary(maze: Sequence[str], start: Cell, target: Cell) -> int:
    """Return the fewest moves between two cells of a 0/1 maze, or -1 if unreachable."""
    height, width = _dimensions(maze)
    _require_symbols(maze, "01")
    for cell in (start, target):
        _require_inside(cell, height, width)
        if maze[cell[0]][cell[1]] == "1":
            raise ValueError(f"cell {cell} is a wall")
    return _shortest_plain(maze, "1", start, target)


# Part 3: gates

def _exits(symbol: str, forced: bool = True) -> tuple[Cell, ...]:
    """Return the directions in which a walker may leave a cell with this symbol."""
    if symbol not in GATES:
        return DIRECTIONS
    dr, dc = GATES[symbol]
    if forced:
        return ((dr, dc),)
    return tuple(move for move in DIRECTIONS if move != (-dr, -dc))


def _neighbors(grid: Sequence[str], cell: Cell, forced: bool) -> list[Cell]:
    height, width = len(grid), len(grid[0])
    row, col = cell
    result = []
    for dr, dc in _exits(grid[row][col], forced):
        r, c = row + dr, col + dc
        if 0 <= r < height and 0 <= c < width and grid[r][c] != WALL:
            result.append((r, c))
    return result


def get_neighbors(grid: Sequence[str], cell: Cell, forced: bool = True) -> list[Cell]:
    """Return the cells reachable in one move, ordered up, down, left, right.

    With forced=True a gate dictates the next move. With forced=False it only forbids the
    opposite move.
    """
    height, width = _dimensions(grid)
    _require_inside(cell, height, width)
    if grid[cell[0]][cell[1]] == WALL:
        raise ValueError(f"cell {cell} is a wall")
    return _neighbors(grid, cell, forced)


def min_steps_with_gates(grid: Sequence[str], forced: bool = True) -> int:
    """Return the fewest moves from START to END in a maze with gates, or -1."""
    _dimensions(grid)
    _require_symbols(grid, GATE_SYMBOLS)
    start, end = _find_unique(grid, START), _find_unique(grid, END)
    distance = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == end:
            return distance[cell]
        for neighbor in _neighbors(grid, cell, forced):
            if neighbor not in distance:
                distance[neighbor] = distance[cell] + 1
                queue.append(neighbor)
    return -1


# Parts 4 and 5: keys, doors and bombs

def get_affected_area(
    height: int, width: int, cell: Cell, radius: int = 2, shape: str = "square"
) -> list[Cell]:
    """Return the cells reached by a bomb, top row first and left to right.

    The square shape reaches radius cells in every direction, diagonals included. The plus shape
    reaches radius cells along the bomb's row and column. Cells outside the maze are left out.
    """
    if height < 1 or width < 1:
        raise ValueError("maze must not be empty")
    _require_inside(cell, height, width)
    if radius < 0:
        raise ValueError("radius must not be negative")
    if shape not in ("square", "plus"):
        raise ValueError(f"unknown blast shape: {shape!r}")
    row, col = cell
    area = []
    for r in range(max(0, row - radius), min(height, row + radius + 1)):
        for c in range(max(0, col - radius), min(width, col + radius + 1)):
            if shape == "square" or r == row or c == col:
                area.append((r, c))
    return area


def _assign_bits(
    grid: Sequence[str], radius: int, shape: str
) -> tuple[dict[Cell, int], dict[Cell, int]]:
    """Return (granted, required) bitmasks per cell.

    Entering a cell adds its granted bits to the state. A cell with required bits can be entered
    once the state holds at least one of them. Keys that open no door and bombs that clear no
    wall get no bit, and bombs that clear the same walls share one.
    """
    height, width = len(grid), len(grid[0])
    present = {ch for row in grid for ch in row}
    key_bits = {
        door.lower(): 1 << KEYS.index(door.lower())
        for door in DOORS
        if door in present and door.lower() in present
    }

    granted: dict[Cell, int] = {}
    required: dict[Cell, int] = {}
    bombs: list[Cell] = []
    for r, row in enumerate(grid):
        for c, symbol in enumerate(row):
            if symbol == WALL:
                required[(r, c)] = 0
            elif symbol in DOORS:
                required[(r, c)] = key_bits.get(symbol.lower(), 0)
            elif symbol in key_bits:
                granted[(r, c)] = key_bits[symbol]
            elif symbol == BOMB:
                bombs.append((r, c))

    blast_bits: dict[tuple[Cell, ...], int] = {}
    for bomb in bombs:
        area = get_affected_area(height, width, bomb, radius, shape)
        walls = tuple((r, c) for r, c in area if grid[r][c] == WALL)
        if not walls:
            continue
        if walls not in blast_bits:
            blast_bits[walls] = 1 << (len(key_bits) + len(blast_bits))
            for wall in walls:
                required[wall] |= blast_bits[walls]
        granted[bomb] = blast_bits[walls]
    return granted, required


def find_route(grid: Sequence[str], radius: int = 2, shape: str = "square") -> Optional[list[Cell]]:
    """Return one shortest route from START to END under every rule, or None.

    The search state is (row, column, bitmask), so a route may cross the same cell again after
    it picks up a key or sets off a bomb.
    """
    height, width = _dimensions(grid)
    _require_symbols(grid, ALL_SYMBOLS)
    start, end = _find_unique(grid, START), _find_unique(grid, END)
    get_affected_area(height, width, start, radius, shape)
    granted, required = _assign_bits(grid, radius, shape)

    origin: State = (start[0], start[1], 0)
    parent: dict[State, Optional[State]] = {origin: None}
    queue = deque([origin])
    while queue:
        state = queue.popleft()
        row, col, mask = state
        if (row, col) == end:
            return _trace_back(parent, state)
        for dr, dc in _exits(grid[row][col]):
            r, c = row + dr, col + dc
            if not (0 <= r < height and 0 <= c < width):
                continue
            if (r, c) in required and not required[(r, c)] & mask:
                continue
            successor = (r, c, mask | granted.get((r, c), 0))
            if successor not in parent:
                parent[successor] = state
                queue.append(successor)
    return None


def _trace_back(parent: dict[State, Optional[State]], state: State) -> list[Cell]:
    route: list[Cell] = []
    current: Optional[State] = state
    while current is not None:
        route.append((current[0], current[1]))
        current = parent[current]
    route.reverse()
    return route


def min_steps_with_keys(grid: Sequence[str]) -> int:
    """Return the fewest moves from START to END with gates, keys and doors, or -1."""
    _dimensions(grid)
    _require_symbols(grid, KEY_SYMBOLS)
    route = find_route(grid)
    return -1 if route is None else len(route) - 1


def min_steps_with_bombs(grid: Sequence[str], radius: int = 2, shape: str = "square") -> int:
    """Return the fewest moves from START to END with every rule active, or -1."""
    route = find_route(grid, radius, shape)
    return -1 if route is None else len(route) - 1


# Energy variant

def min_energy(costs: Sequence[Sequence[Optional[int]]], start: Cell, target: Cell) -> int:
    """Return the least total energy from start to target, or -1 if unreachable.

    The cost of a cell is paid each time it is entered, and None is a wall. The start cell is
    free at the beginning.
    """
    height, width = _dimensions(costs)
    if any(cost is not None and cost < 0 for row in costs for cost in row):
        raise ValueError("energy costs must not be negative")
    for cell in (start, target):
        _require_inside(cell, height, width)
        if costs[cell[0]][cell[1]] is None:
            raise ValueError(f"cell {cell} is a wall")

    best = {start: 0}
    heap = [(0, start)]
    while heap:
        spent, cell = heapq.heappop(heap)
        if cell == target:
            return spent
        if spent > best[cell]:
            continue
        for dr, dc in DIRECTIONS:
            r, c = cell[0] + dr, cell[1] + dc
            if not (0 <= r < height and 0 <= c < width) or not costs[r][c]:
                continue
            total = spent + costs[r][c]
            if total < best.get((r, c), float("inf")):
                best[(r, c)] = total
                heapq.heappush(heap, (total, (r, c)))
    return -1
