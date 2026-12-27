"""Best robot route on a grid with a battery and charging cells.

The route is split at the charging cells. A breadth-first search finds the shortest leg
between two stops, the stops are grouped by how many charges they need, and a dynamic
program over those groups picks the best chain of legs.
"""
from collections import deque
from collections.abc import Sequence
from heapq import heappop, heappush

Grid = Sequence[str]
Cell = tuple[int, int]
Metrics = tuple[int, int, int]
Legs = dict[Cell, dict[Cell, int]]

_DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))
_MARKS = frozenset("SD.C#")


def _locate(rows: tuple[str, ...]) -> tuple[Cell, Cell]:
    """Validate the grid and return the positions of S and D."""
    if not rows or not rows[0]:
        raise ValueError("grid must not be empty")
    width = len(rows[0])
    starts: list[Cell] = []
    goals: list[Cell] = []
    for r, row in enumerate(rows):
        if len(row) != width:
            raise ValueError("grid rows must have equal lengths")
        for c, mark in enumerate(row):
            if mark not in _MARKS:
                raise ValueError(f"unexpected mark {mark!r} at {(r, c)}")
            if mark == "S":
                starts.append((r, c))
            elif mark == "D":
                goals.append((r, c))
    if len(starts) != 1 or len(goals) != 1:
        raise ValueError("grid must contain exactly one S and one D")
    return starts[0], goals[0]


def _explore(rows: tuple[str, ...], source: Cell) -> tuple[dict[Cell, int], dict[Cell, Cell]]:
    """Return the leg lengths from source to each reachable C or D, and the BFS parents."""
    height, width = len(rows), len(rows[0])
    distance = {source: 0}
    parent: dict[Cell, Cell] = {}
    legs: dict[Cell, int] = {}
    queue = deque([source])
    while queue:
        r, c = cell = queue.popleft()
        for dr, dc in _DIRECTIONS:
            nxt = (r + dr, c + dc)
            if not (0 <= nxt[0] < height and 0 <= nxt[1] < width) or nxt in distance:
                continue
            mark = rows[nxt[0]][nxt[1]]
            if mark == "#":
                continue
            distance[nxt] = distance[cell] + 1
            parent[nxt] = cell
            if mark in "CD":
                legs[nxt] = distance[nxt]
            else:
                queue.append(nxt)
    return legs, parent


def _build_layers(
    rows: tuple[str, ...], start: Cell, goal: Cell
) -> tuple[list[list[Cell]], Legs] | None:
    """Group stops by their minimum number of charges, up to the first layer that sees D."""
    layer = [start]
    layers: list[list[Cell]] = []
    legs: Legs = {}
    seen = {start}
    while layer:
        layers.append(layer)
        for stop in layer:
            legs[stop] = _explore(rows, stop)[0]
        if any(goal in legs[stop] for stop in layer):
            layers.append([goal])
            return layers, legs
        following: list[Cell] = []
        for stop in layer:
            for end in legs[stop]:
                if end not in seen:
                    seen.add(end)
                    following.append(end)
        layer = following
    return None


def _best_chain(
    layers: list[list[Cell]], legs: Legs
) -> tuple[dict[Cell, tuple[int, int]], dict[Cell, Cell]]:
    """Return the best (capacity, moves) label of each stop and the stop before it."""
    best = {layers[0][0]: (0, 0)}
    previous: dict[Cell, Cell] = {}
    for layer, following in zip(layers, layers[1:]):
        allowed = set(following)
        for stop in layer:
            capacity, moves = best[stop]
            for end, length in legs[stop].items():
                if end not in allowed:
                    continue
                label = (max(capacity, length), moves + length)
                if end not in best or label < best[end]:
                    best[end] = label
                    previous[end] = stop
    return best, previous


def _expand(rows: tuple[str, ...], previous: dict[Cell, Cell], start: Cell, goal: Cell) -> list[Cell]:
    """Rebuild every cell of the route from the chain of stops."""
    backwards = [goal]
    end = goal
    while end != start:
        source = previous[end]
        parent = _explore(rows, source)[1]
        while end != source:
            end = parent[end]
            backwards.append(end)
    return backwards[::-1]


def _solve(rows: tuple[str, ...]) -> tuple[Metrics, list[Cell]] | None:
    """Return the best metrics and one matching route."""
    start, goal = _locate(rows)
    built = _build_layers(rows, start, goal)
    if built is None:
        return None
    layers, legs = built
    best, previous = _best_chain(layers, legs)
    capacity, moves = best[goal]
    return (len(layers) - 2, capacity, moves), _expand(rows, previous, start, goal)


def best_route_metrics(grid: Grid) -> Metrics | None:
    """Return (charges, capacity, moves) of the best route, or None if D is unreachable.

    Routes are compared by fewest charges, then smallest capacity, then fewest moves.
    """
    solved = _solve(tuple(grid))
    return None if solved is None else solved[0]


def best_route(grid: Grid) -> list[Cell] | None:
    """Return the cells of one best route from S to D, or None if D is unreachable."""
    solved = _solve(tuple(grid))
    return None if solved is None else solved[1]


def best_metrics_moves_before_capacity(grid: Grid) -> Metrics | None:
    """Return (charges, capacity, moves) when fewer moves matter more than capacity."""
    rows = tuple(grid)
    start, goal = _locate(rows)
    built = _build_layers(rows, start, goal)
    if built is None:
        return None
    layers, legs = built
    fewest = {start: 0}
    longest = {start: 0}
    for layer, following in zip(layers, layers[1:]):
        allowed = set(following)
        for stop in layer:
            for end, length in legs[stop].items():
                if end not in allowed:
                    continue
                total = fewest[stop] + length
                if end not in fewest or total < fewest[end]:
                    fewest[end] = total
                    longest[end] = max(longest[stop], length)
    return len(layers) - 2, longest[goal], fewest[goal]


def fewest_moves_with_capacity(grid: Grid, capacity: int) -> int | None:
    """Return the fewest moves from S to D with a fixed battery, or None if impossible.

    Charges are free, so this is Dijkstra's algorithm over the stops.
    """
    rows = tuple(grid)
    start, goal = _locate(rows)
    if capacity < 0:
        raise ValueError("capacity must not be negative")
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        moves, stop = heappop(heap)
        if stop == goal:
            return moves
        if moves > best[stop]:
            continue
        for end, length in _explore(rows, stop)[0].items():
            if length >= capacity:
                continue
            total = moves + length
            if end not in best or total < best[end]:
                best[end] = total
                heappush(heap, (total, end))
    return None
