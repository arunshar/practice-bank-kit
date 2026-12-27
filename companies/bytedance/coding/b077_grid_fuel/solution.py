"""b077: cheapest grid path with fuel and recharge cells.

Every function walks from the top-left cell to the bottom-right cell in four directions.

Shared rules:
  * costs[r][c] is the price of entering that cell, or None when the cell is blocked.
    The start cell is not entered at departure, so its price is paid only if the route
    comes back to it.
  * Each move burns one unit of fuel, so a move needs at least one unit in the tank.
  * A station works on arrival, even when the tank reaches it with exactly 0 units.
  * Reaching the goal with 0 units is fine.
  * The result is -1 (or an empty route) when the goal cannot be reached.
  * Invalid input raises ValueError.
"""
from collections import deque
from collections.abc import Iterable, Iterator, Mapping, Sequence
from heapq import heappop, heappush

Cell = tuple[int, int]
CostGrid = Sequence[Sequence[int | None]]

_MOVES = ((0, 1), (1, 0), (0, -1), (-1, 0))


def _check_grid(costs: CostGrid) -> tuple[int, int]:
    """Validate the grid and return its number of rows and columns."""
    if not costs or not costs[0]:
        raise ValueError("the grid must have at least one cell")
    rows, cols = len(costs), len(costs[0])
    for row in costs:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        if any(cost is not None and cost < 0 for cost in row):
            raise ValueError("costs must not be negative")
    return rows, cols


def _check_stations(costs: CostGrid, stations: Iterable[Cell]) -> set[Cell]:
    """Validate the station cells. A negative index would silently read the wrong cell."""
    rows, cols = len(costs), len(costs[0])
    checked = set(stations)
    for row, col in checked:
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"station {(row, col)} is outside the grid")
        if costs[row][col] is None:
            raise ValueError(f"station {(row, col)} is on a blocked cell")
    return checked


def _check_fuel(fuel: int) -> None:
    if fuel < 0:
        raise ValueError("fuel must not be negative")


def _check_top_up(refills: Mapping[Cell, int], start_fuel: int, capacity: int | None) -> None:
    _check_fuel(start_fuel)
    if any(amount < 0 for amount in refills.values()):
        raise ValueError("a refill amount must not be negative")
    if capacity is not None and capacity < start_fuel:
        raise ValueError("the start fuel must fit in the tank")


def _open_neighbours(costs: CostGrid, cell: Cell) -> Iterator[tuple[Cell, int]]:
    """Yield each open neighbour of cell together with the price of entering it."""
    row, col = cell
    for d_row, d_col in _MOVES:
        r, c = row + d_row, col + d_col
        if 0 <= r < len(costs) and 0 <= c < len(costs[0]):
            cost = costs[r][c]
            if cost is not None:
                yield (r, c), cost


def min_cost_with_fuel(costs: CostGrid, stations: Iterable[Cell], fuel: int) -> int:
    """Return the smallest total cost, or -1 when the goal cannot be reached.

    The tank starts full with `fuel` units, and a station fills it back to `fuel`.

    This is Dijkstra over states (cell, fuel left). States leave the heap in order of cost, so a
    later state at the same cell is useful only if it has more fuel than every earlier one.

    Time O(R*C*K*log(R*C*K)) and space O(R*C*K), where K = min(fuel, R*C - 1) + 1.
    """
    rows, cols = _check_grid(costs)
    refill = _check_stations(costs, stations)
    _check_fuel(fuel)
    if costs[0][0] is None:
        return -1

    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]  # best fuel among expanded states of a cell
    heap = [(0, -fuel, (0, 0))]  # equal costs: the fuller tank comes out first
    while heap:
        cost, negative_left, cell = heappop(heap)
        left = -negative_left
        if cell == goal:
            return cost
        row, col = cell
        if left <= most_fuel[row][col]:
            continue  # an earlier state was no more expensive and had at least this much fuel
        most_fuel[row][col] = left
        if left == 0:
            continue
        for (r, c), step_cost in _open_neighbours(costs, cell):
            new_left = fuel if (r, c) in refill else left - 1
            if new_left > most_fuel[r][c]:
                heappush(heap, (cost + step_cost, -new_left, (r, c)))
    return -1


def min_cost_route(
    costs: CostGrid, stations: Iterable[Cell], fuel: int
) -> tuple[int, list[Cell]]:
    """Variant 1: return (cost, route) for one cheapest route, or (-1, []).

    A route can visit a cell twice, so one parent per cell is not enough. Each expanded state
    gets its own number and remembers the number of the state before it.
    """
    rows, cols = _check_grid(costs)
    refill = _check_stations(costs, stations)
    _check_fuel(fuel)
    if costs[0][0] is None:
        return -1, []

    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]
    expanded: list[tuple[Cell, int]] = []  # (cell, number of the previous state or -1)
    heap = [(0, -fuel, (0, 0), -1)]
    while heap:
        cost, negative_left, cell, previous = heappop(heap)
        left = -negative_left
        if cell == goal:
            route = [cell]
            while previous != -1:
                cell, previous = expanded[previous]
                route.append(cell)
            return cost, route[::-1]
        row, col = cell
        if left <= most_fuel[row][col]:
            continue
        most_fuel[row][col] = left
        if left == 0:
            continue
        expanded.append((cell, previous))
        number = len(expanded) - 1
        for (r, c), step_cost in _open_neighbours(costs, cell):
            new_left = fuel if (r, c) in refill else left - 1
            if new_left > most_fuel[r][c]:
                heappush(heap, (cost + step_cost, -new_left, (r, c), number))
    return -1, []


def min_cost_top_up(
    costs: CostGrid,
    refills: Mapping[Cell, int],
    start_fuel: int,
    capacity: int | None = None,
) -> int:
    """Variant 2: a station adds refills[cell] units on every arrival, up to `capacity`.

    capacity=None means that the tank has no limit. A station on the start cell adds nothing
    before the first move, because the route has not arrived there yet.

    The code never stores more than R*C - 1 units. That much fuel already allows the cheapest
    remaining route, which needs no cell twice. Without this cap, a loop through a station could
    add fuel forever, and the search would not end when the goal is walled off.
    """
    rows, cols = _check_grid(costs)
    _check_stations(costs, refills)
    _check_top_up(refills, start_fuel, capacity)
    if costs[0][0] is None:
        return -1

    enough = rows * cols - 1
    tank = enough if capacity is None else min(capacity, enough)
    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]
    heap = [(0, -min(start_fuel, tank), (0, 0))]
    while heap:
        cost, negative_left, cell = heappop(heap)
        left = -negative_left
        if cell == goal:
            return cost
        row, col = cell
        if left <= most_fuel[row][col]:
            continue
        most_fuel[row][col] = left
        if left == 0:
            continue
        for (r, c), step_cost in _open_neighbours(costs, cell):
            new_left = min(tank, left - 1 + refills.get((r, c), 0))
            if new_left > most_fuel[r][c]:
                heappush(heap, (cost + step_cost, -new_left, (r, c)))
    return -1


def min_cost_top_up_once(
    costs: CostGrid,
    refills: Mapping[Cell, int],
    start_fuel: int,
    capacity: int | None = None,
) -> int:
    """Variant 3: like min_cost_top_up, but each station works once and the route may skip it.

    The state also needs the set of used stations, stored as a bit mask. The time grows with
    2^S for S stations, so this is only for a small number of stations.
    """
    rows, cols = _check_grid(costs)
    _check_stations(costs, refills)
    _check_top_up(refills, start_fuel, capacity)
    if costs[0][0] is None:
        return -1

    enough = rows * cols - 1
    tank = enough if capacity is None else min(capacity, enough)
    bit_of = {cell: 1 << i for i, cell in enumerate(refills)}
    goal = (rows - 1, cols - 1)
    most_fuel: dict[tuple[Cell, int], int] = {}  # (cell, used stations) -> best expanded fuel
    heap = [(0, -min(start_fuel, tank), (0, 0), 0)]
    while heap:
        cost, negative_left, cell, used = heappop(heap)
        left = -negative_left
        if cell == goal:
            return cost
        if left <= most_fuel.get((cell, used), -1):
            continue
        most_fuel[cell, used] = left
        if left == 0:
            continue
        for nxt, step_cost in _open_neighbours(costs, cell):
            choices = [(left - 1, used)]  # pass through and save the station for later
            bit = bit_of.get(nxt, 0)
            if bit and not used & bit:
                choices.append((min(tank, left - 1 + refills[nxt]), used | bit))
            for new_left, new_used in choices:
                if new_left > most_fuel.get((nxt, new_used), -1):
                    heappush(heap, (cost + step_cost, -new_left, nxt, new_used))
    return -1


def min_fuel_needed(costs: CostGrid, stations: Iterable[Cell]) -> int:
    """Follow-up 1: the smallest tank that lets the base problem reach the goal, or -1.

    Prices do not matter here. The route is a chain start -> station -> ... -> goal, and the
    tank must cover its longest leg. One breadth-first search from all of these key cells gives
    each cell its nearest key cell and the distance to it. Two touching cells with different
    nearest key cells then give a link of length d(u) + 1 + d(v) between those key cells. Adding
    links from short to long (Kruskal) until start and goal are joined gives the answer.

    Time O(R*C*log(R*C)) and space O(R*C).
    """
    rows, cols = _check_grid(costs)
    keys = _check_stations(costs, stations)
    start, goal = (0, 0), (rows - 1, cols - 1)
    if costs[0][0] is None or costs[-1][-1] is None:
        return -1
    if start == goal:
        return 0

    keys |= {start, goal}
    nearest = {cell: (cell, 0) for cell in keys}  # cell -> (nearest key cell, distance)
    queue = deque(keys)
    while queue:
        cell = queue.popleft()
        key, distance = nearest[cell]
        for nxt, _ in _open_neighbours(costs, cell):
            if nxt not in nearest:
                nearest[nxt] = (key, distance + 1)
                queue.append(nxt)

    links = []
    for cell, (key, distance) in nearest.items():
        for nxt, _ in _open_neighbours(costs, cell):
            other_key, other_distance = nearest[nxt]
            if key < other_key:  # keep each link once
                links.append((distance + 1 + other_distance, key, other_key))
    links.sort()

    parent = {key: key for key in keys}

    def find(key: Cell) -> Cell:
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    for length, key, other_key in links:
        parent[find(key)] = find(other_key)
        if find(start) == find(goal):
            return length
    return -1
