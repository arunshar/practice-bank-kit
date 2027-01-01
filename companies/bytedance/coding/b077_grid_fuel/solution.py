"""b077: cheapest grid path with fuel and recharge cells.

Every function walks from the top-left cell to the bottom-right cell in four directions. The
result is -1 (or an empty route) when the goal cannot be reached. Invalid input raises ValueError.

Rules of the reported question (minCost, min_cost_route and the follow-up functions):
  * grid_cost[r][c] is paid on every entry to a cell, and the start cell is paid once up front.
  * A step into a cell without recharge uses one unit of fuel, so it needs at least one unit.
  * A step into a recharge cell uses nothing and sets the fuel to K, even with 0 units left.

Rules of the bank's own practice variants (min_cost_with_fuel and the top-up functions):
  * The start cell is free at departure, and its price is paid only when the route comes back.
  * Every move burns one unit, also a move into a station, so it needs at least one unit.
"""
from collections import deque
from collections.abc import Iterable, Iterator, Mapping, Sequence
from heapq import heappop, heappush
from math import inf

Cell = tuple[int, int]
PriceGrid = Sequence[Sequence[int]]
FlagGrid = Sequence[Sequence[bool]]
CostGrid = Sequence[Sequence[int | None]]  # one grid that stores None for a blocked cell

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


def _check_fuel(fuel: int) -> None:
    if fuel < 0:
        raise ValueError("fuel must not be negative")


def _read_input(
    grid_cost: PriceGrid, blocked: FlagGrid, recharge: FlagGrid, K: int
) -> tuple[CostGrid, set[Cell]]:
    """Validate the input, then return one grid with None for walls and the open recharge cells."""
    _check_fuel(K)
    for name, flags in (("blocked", blocked), ("recharge", recharge)):
        if [len(row) for row in flags] != [len(row) for row in grid_cost]:
            raise ValueError(f"{name} must have the same shape as grid_cost")
    costs = [[None if wall else price for price, wall in zip(prices, walls)]
             for prices, walls in zip(grid_cost, blocked)]
    _check_grid(costs)
    refill = {(r, c) for r, flags in enumerate(recharge) for c, flag in enumerate(flags)
              if flag and costs[r][c] is not None}
    return costs, refill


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


def _check_top_up(refills: Mapping[Cell, int], start_fuel: int, capacity: int | None) -> None:
    _check_fuel(start_fuel)
    if any(amount < 0 for amount in refills.values()):
        raise ValueError("a refill amount must not be negative")
    if capacity is not None and capacity < start_fuel:
        raise ValueError("the start fuel must fit in the tank")


def _open_neighbors(costs: CostGrid, cell: Cell) -> Iterator[tuple[Cell, int]]:
    """Yield each open neighbor of cell together with the price of entering it."""
    row, col = cell
    for d_row, d_col in _MOVES:
        r, c = row + d_row, col + d_col
        if 0 <= r < len(costs) and 0 <= c < len(costs[0]):
            cost = costs[r][c]
            if cost is not None:
                yield (r, c), cost


def minCost(grid_cost: PriceGrid, blocked: FlagGrid, recharge: FlagGrid, K: int) -> int:
    """Base problem: return the smallest total price of a trip, or -1 when no trip exists."""
    # Dijkstra over states (cell, fuel left). States leave the heap in order of cost, so a later
    # state at the same cell is useful only if it has more fuel than every earlier one.
    # Time O(R*C*L*log(R*C*L)) and space O(R*C*L), where L = min(K, R*C - 1) + 1.
    costs, refill = _read_input(grid_cost, blocked, recharge, K)
    if costs[0][0] is None:
        return -1

    rows, cols = len(costs), len(costs[0])
    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]  # best fuel among expanded states of a cell
    heap = [(costs[0][0], -K, (0, 0))]  # equal costs: the fuller tank comes out first
    while heap:
        cost, negative_left, cell = heappop(heap)
        if cell == goal:
            return cost
        left = -negative_left
        row, col = cell
        if left <= most_fuel[row][col]:
            continue  # an earlier state was no more expensive and had at least this much fuel
        most_fuel[row][col] = left
        for (r, c), price in _open_neighbors(costs, cell):
            new_left = K if (r, c) in refill else left - 1
            # most_fuel is at least -1, so this test also rejects a step without fuel.
            if new_left > most_fuel[r][c]:
                heappush(heap, (cost + price, -new_left, (r, c)))
    return -1


def min_cost_route(
    grid_cost: PriceGrid, blocked: FlagGrid, recharge: FlagGrid, K: int
) -> tuple[int, list[Cell]]:
    """Variant 1: return (cost, route) for one cheapest trip, or (-1, [])."""
    # A route can visit a cell twice, so one parent per cell is not enough. Each expanded state
    # gets its own number and remembers the number of the state before it.
    costs, refill = _read_input(grid_cost, blocked, recharge, K)
    if costs[0][0] is None:
        return -1, []

    rows, cols = len(costs), len(costs[0])
    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]
    expanded: list[tuple[Cell, int]] = []  # (cell, number of the previous state or -1)
    heap = [(costs[0][0], -K, (0, 0), -1)]
    while heap:
        cost, negative_left, cell, previous = heappop(heap)
        if cell == goal:
            route = [cell]
            while previous != -1:
                cell, previous = expanded[previous]
                route.append(cell)
            return cost, route[::-1]
        left = -negative_left
        row, col = cell
        if left <= most_fuel[row][col]:
            continue
        most_fuel[row][col] = left
        expanded.append((cell, previous))
        number = len(expanded) - 1
        for (r, c), price in _open_neighbors(costs, cell):
            new_left = K if (r, c) in refill else left - 1
            if new_left > most_fuel[r][c]:
                heappush(heap, (cost + price, -new_left, (r, c), number))
    return -1, []


def _cheapest_legs(
    costs: CostGrid, refill: set[Cell], goal: Cell, key: Cell, K: int
) -> dict[Cell, int]:
    """Return the cheapest price from key to each recharge cell, and to the goal, on one tank.

    A leg enters no recharge cell before its last cell. Layer i holds the cells whose price got
    better with exactly i units used. A cell that improves never repeats a cell of its own walk,
    because prices are not negative. So at most R*C layers exist, even for a huge K.
    """
    price_to = {key: 0}
    legs: dict[Cell, int] = {}
    layer = {key: 0}
    left = K
    while layer:
        next_layer: dict[Cell, int] = {}
        for cell, cost in layer.items():
            for nxt, price in _open_neighbors(costs, cell):
                total = cost + price
                if nxt in refill:
                    legs[nxt] = min(total, legs.get(nxt, total))
                elif left > 0 and total < price_to.get(nxt, inf):
                    price_to[nxt] = next_layer[nxt] = total
        layer = next_layer
        left -= 1
    if goal in price_to:
        legs[goal] = price_to[goal]
    return legs


def min_cost_large_capacity(
    grid_cost: PriceGrid, blocked: FlagGrid, recharge: FlagGrid, K: int
) -> int:
    """Follow-up 1: return the same result as minCost."""
    # Dijkstra over a small graph: the nodes are the start, the recharge cells and the goal.
    # Every node is left with a full tank, so the state needs no fuel value. The edges of a
    # node are computed only when the node leaves the heap.
    costs, refill = _read_input(grid_cost, blocked, recharge, K)
    if costs[0][0] is None:
        return -1
    start, goal = (0, 0), (len(costs) - 1, len(costs[0]) - 1)
    best = {start: costs[0][0]}
    done: set[Cell] = set()
    heap = [(costs[0][0], start)]
    while heap:
        cost, key = heappop(heap)
        if key == goal:
            return cost
        if key in done:
            continue
        done.add(key)
        for target, price in _cheapest_legs(costs, refill, goal, key, K).items():
            if cost + price < best.get(target, inf):
                best[target] = cost + price
                heappush(heap, (cost + price, target))
    return -1


def fewest_moves(blocked: FlagGrid, recharge: FlagGrid, K: int) -> int:
    """Follow-up 2: return the smallest number of moves of a trip, or -1 when no trip exists."""
    # Breadth-first search over (cell, fuel left). A state is kept only if its fuel is above the
    # best fuel seen at that cell, so the time is O(R*C*L) with L = min(K, R*C - 1) + 1.
    costs, refill = _read_input([[0] * len(row) for row in blocked], blocked, recharge, K)
    if costs[0][0] is None:
        return -1
    rows, cols = len(costs), len(costs[0])
    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]
    most_fuel[0][0] = K
    queue = deque([((0, 0), K, 0)])
    while queue:
        cell, left, moves = queue.popleft()
        if cell == goal:
            return moves
        for (r, c), _ in _open_neighbors(costs, cell):
            new_left = K if (r, c) in refill else left - 1
            if new_left > most_fuel[r][c]:
                most_fuel[r][c] = new_left
                queue.append(((r, c), new_left, moves + 1))
    return -1


def _distances(costs: CostGrid, sources: Iterable[Cell]) -> dict[Cell, tuple[Cell, int]]:
    """Map every reachable cell to (nearest source, number of moves between the two)."""
    nearest = {cell: (cell, 0) for cell in sources}
    queue = deque(nearest)
    while queue:
        cell = queue.popleft()
        source, distance = nearest[cell]
        for nxt, _ in _open_neighbors(costs, cell):
            if nxt not in nearest:
                nearest[nxt] = (source, distance + 1)
                queue.append(nxt)
    return nearest


def min_fuel_needed(blocked: FlagGrid, recharge: FlagGrid) -> int:
    """Follow-up 3: return the smallest K for which a trip exists, or -1 when none does."""
    # A trip is a chain of legs between the start, the recharge cells and the goal. A leg of w
    # moves into a recharge cell needs w - 1 units, and a leg into a plain goal needs w units.
    # Time O(R*C*log(R*C)) and space O(R*C).
    costs, refill = _read_input([[0] * len(row) for row in blocked], blocked, recharge, 0)
    start, goal = (0, 0), (len(costs) - 1, len(costs[0]) - 1)
    if costs[0][0] is None or costs[-1][-1] is None:
        return -1
    if start == goal:
        return 0

    # Two touching cells with different nearest key cells give one link between those key cells.
    # Its path has d(u) + 1 + d(v) moves, so it needs d(u) + d(v) units.
    keys = refill | {start}
    links: dict[Cell, list[tuple[int, Cell]]] = {key: [] for key in keys}
    nearest = _distances(costs, keys)
    for cell, (key, distance) in nearest.items():
        for nxt, _ in _open_neighbors(costs, cell):
            other_key, other_distance = nearest[nxt]
            if other_key != key:
                links[key].append((distance + other_distance, other_key))

    # Visit key cells in order of the tank that they need. The best chain has the smallest
    # possible longest leg, so a path is rated by its largest link.
    to_goal = _distances(costs, [goal])
    answer = inf
    done: set[Cell] = set()
    heap = [(0, start)]
    while heap:
        tank, key = heappop(heap)
        if key in done:
            continue
        done.add(key)
        if key == goal:  # the goal is a recharge cell here
            return tank
        if goal not in refill and key in to_goal:
            answer = min(answer, max(tank, to_goal[key][1]))
        for need, other_key in links[key]:
            if other_key not in done:
                heappush(heap, (max(tank, need), other_key))
    return -1 if answer == inf else int(answer)


def min_cost_with_fuel(costs: CostGrid, stations: Iterable[Cell], fuel: int) -> int:
    """Variant 2: return the smallest total price under the bank's own rules, or -1.

    The tank starts full with `fuel` units, and a station fills it back to `fuel`.
    """
    # The same search as minCost, with a free start and one unit burned by every move.
    rows, cols = _check_grid(costs)
    refill = _check_stations(costs, stations)
    _check_fuel(fuel)
    if costs[0][0] is None:
        return -1

    goal = (rows - 1, cols - 1)
    most_fuel = [[-1] * cols for _ in range(rows)]
    heap = [(0, -fuel, (0, 0))]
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
        for (r, c), price in _open_neighbors(costs, cell):
            new_left = fuel if (r, c) in refill else left - 1
            if new_left > most_fuel[r][c]:
                heappush(heap, (cost + price, -new_left, (r, c)))
    return -1


def min_cost_top_up(
    costs: CostGrid,
    refills: Mapping[Cell, int],
    start_fuel: int,
    capacity: int | None = None,
) -> int:
    """Variant 3: a station adds refills[cell] units on every arrival, up to `capacity`.

    capacity=None means that the tank has no limit. A station on the start cell adds nothing
    before the first move, because the route has not arrived there yet.
    """
    # Never store more than R*C - 1 units. That much fuel already allows the cheapest remaining
    # route, which needs no cell twice. Without this cap, a loop through a station could add fuel
    # forever, and the search would not end when the goal is walled off.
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
        for (r, c), step_cost in _open_neighbors(costs, cell):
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
    """Variant 4: like min_cost_top_up, but each station works once and the route may skip it."""
    # The state also needs the set of used stations, stored as a bit mask. The time grows with
    # 2^S for S stations, so this is only for a small number of stations.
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
        for nxt, step_cost in _open_neighbors(costs, cell):
            choices = [(left - 1, used)]  # pass through and save the station for later
            bit = bit_of.get(nxt, 0)
            if bit and not used & bit:
                choices.append((min(tank, left - 1 + refills[nxt]), used | bit))
            for new_left, new_used in choices:
                if new_left > most_fuel.get((nxt, new_used), -1):
                    heappush(heap, (cost + step_cost, -new_left, nxt, new_used))
    return -1
