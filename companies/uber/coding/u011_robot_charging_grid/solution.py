"""u011: robot route on a grid with a battery and charging cells.

Shared rules:
  * A grid is a list of equal-length strings. "S" is the start, "D" is the destination,
    "." is open, "C" is a charging cell and "#" is blocked. There is one S and one D.
  * A move goes up, down, left or right and uses one unit of battery.
  * The robot leaves S with a full battery. Entering C fills the battery again.
  * Arriving at C or D with exactly 0 units is fine.
  * The trip ends when the robot first enters D.
  * Invalid input raises ValueError.
"""
from collections import deque
from collections.abc import Sequence
from heapq import heappop, heappush

Grid = Sequence[str]
Cell = tuple[int, int]
Metrics = tuple[int, int, int]

_MOVES = ((-1, 0), (0, -1), (0, 1), (1, 0))
_ALLOWED = frozenset("SD.C#")


def _find_ends(grid: Grid) -> tuple[Cell, Cell]:
    """Validate the grid and return the cells of S and D."""
    if not grid or not grid[0]:
        raise ValueError("the grid must have at least one cell")
    found: dict[str, list[Cell]] = {"S": [], "D": []}
    for r, row in enumerate(grid):
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for c, mark in enumerate(row):
            if mark not in _ALLOWED:
                raise ValueError(f"unknown cell {mark!r} at {(r, c)}")
            if mark in found:
                found[mark].append((r, c))
    if len(found["S"]) != 1 or len(found["D"]) != 1:
        raise ValueError("the grid must have exactly one S and one D")
    return found["S"][0], found["D"][0]


def _search_leg(grid: Grid, source: Cell) -> tuple[dict[Cell, int], dict[Cell, Cell]]:
    """Run a BFS from source that enters C and D cells but does not walk through them.

    Return (legs, parent). legs maps each C or D that ends a leg to its distance.
    parent maps each cell that was reached to the cell before it.
    """
    rows, cols = len(grid), len(grid[0])
    distance = {source: 0}
    parent: dict[Cell, Cell] = {}
    legs: dict[Cell, int] = {}
    queue = deque([source])
    while queue:
        cell = queue.popleft()
        for dr, dc in _MOVES:
            r, c = cell[0] + dr, cell[1] + dc
            if not (0 <= r < rows and 0 <= c < cols):
                continue
            if grid[r][c] == "#" or (r, c) in distance:
                continue
            distance[(r, c)] = distance[cell] + 1
            parent[(r, c)] = cell
            if grid[r][c] in "CD":
                legs[(r, c)] = distance[(r, c)]  # The leg ends here.
            else:
                queue.append((r, c))
    return legs, parent


def _charge_layers(
    grid: Grid, start: Cell, goal: Cell
) -> tuple[list[list[Cell]], dict[Cell, dict[Cell, int]]] | None:
    """Group the stops (S and the chargers) by the fewest charges needed to reach them.

    Stop at the first layer that has a leg to the goal. That layer number is the fewest
    charges of any route. Return None when no layer reaches the goal.
    """
    layers = [[start]]
    legs: dict[Cell, dict[Cell, int]] = {}
    seen = {start}
    while layers[-1]:
        next_layer: list[Cell] = []
        for stop in layers[-1]:
            legs[stop] = _search_leg(grid, stop)[0]
            for end in legs[stop]:
                if end != goal and end not in seen:
                    seen.add(end)
                    next_layer.append(end)
        if any(goal in legs[stop] for stop in layers[-1]):
            return layers, legs
        layers.append(next_layer)
    return None


def _solve(grid: Grid) -> tuple[Metrics, list[Cell]] | None:
    """Return the best metrics and the stops of one best route, from S to D."""
    start, goal = _find_ends(grid)
    layered = _charge_layers(grid, start, goal)
    if layered is None:
        return None
    layers, legs = layered
    charges = len(layers) - 1
    # targets[i] holds the ends that a leg from layer i may use.
    targets = [set(layer) for layer in layers[1:]] + [{goal}]

    # Pass 1: the smallest possible longest leg.
    longest = {start: 0}
    for layer, allowed in zip(layers, targets):
        for stop in layer:
            for end, length in legs[stop].items():
                if end in allowed:
                    need = max(longest[stop], length)
                    if end not in longest or need < longest[end]:
                        longest[end] = need
    capacity = longest[goal]

    # Pass 2: the fewest moves when no leg is longer than that capacity.
    moves = {start: 0}
    previous: dict[Cell, Cell] = {}
    for layer, allowed in zip(layers, targets):
        for stop in layer:
            if stop not in moves:
                continue  # This charger cannot be reached with the capacity.
            for end, length in legs[stop].items():
                if end in allowed and length <= capacity:
                    total = moves[stop] + length
                    if end not in moves or total < moves[end]:
                        moves[end] = total
                        previous[end] = stop

    stops = [goal]
    while stops[-1] != start:
        stops.append(previous[stops[-1]])
    stops.reverse()
    return (charges, capacity, moves[goal]), stops


def best_route_metrics(grid: Grid) -> Metrics | None:
    """Return (charges, capacity, moves) for the best route from S to D.

    charges counts the entries into C cells. capacity is the smallest full battery that
    completes the route. moves is the length of the route. The best route has the fewest
    charges, then the smallest capacity, then the fewest moves.
    Return None when D cannot be reached.
    """
    solved = _solve(grid)
    return None if solved is None else solved[0]


def best_route(grid: Grid) -> list[Cell] | None:
    """Return the cells of one best route, from S to D with both ends included.

    "Best" has the same meaning as in best_route_metrics. Any best route is accepted.
    Return None when D cannot be reached.
    """
    solved = _solve(grid)
    if solved is None:
        return None
    stops = solved[1]
    route = [stops[0]]
    for source, end in zip(stops, stops[1:]):
        parent = _search_leg(grid, source)[1]
        leg = [end]
        while parent[leg[-1]] != source:
            leg.append(parent[leg[-1]])
        route.extend(reversed(leg))
    return route


def best_metrics_moves_before_capacity(grid: Grid) -> Metrics | None:
    """Return (charges, capacity, moves) when moves matter more than capacity.

    The best route has the fewest charges, then the fewest moves, then the smallest
    capacity. The tuple keeps the order (charges, capacity, moves).
    Return None when D cannot be reached.
    """
    start, goal = _find_ends(grid)
    layered = _charge_layers(grid, start, goal)
    if layered is None:
        return None
    layers, legs = layered
    targets = [set(layer) for layer in layers[1:]] + [{goal}]
    best = {start: (0, 0)}  # stop -> (moves, longest leg)
    for layer, allowed in zip(layers, targets):
        for stop in layer:
            moves, longest = best[stop]
            for end, length in legs[stop].items():
                if end in allowed:
                    offer = (moves + length, max(longest, length))
                    if end not in best or offer < best[end]:
                        best[end] = offer
    moves, capacity = best[goal]
    return len(layers) - 1, capacity, moves


def fewest_moves_with_capacity(grid: Grid, capacity: int) -> int | None:
    """Return the fewest moves from S to D with a battery of the given capacity.

    The number of charges does not matter, and the robot may enter a cell many times.
    Return None when the robot cannot reach D with this battery.
    A negative capacity raises ValueError.
    """
    start, goal = _find_ends(grid)
    if capacity < 0:
        raise ValueError("the capacity must not be negative")
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        moves, stop = heappop(heap)
        if stop == goal:
            return moves
        if moves > best[stop]:
            continue
        for end, length in _search_leg(grid, stop)[0].items():
            total = moves + length
            if length <= capacity and (end not in best or total < best[end]):
                best[end] = total
                heappush(heap, (total, end))
    return None
