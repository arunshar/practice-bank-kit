"""Tests for b077. The brute forces do not use the solution module."""
import heapq
import random
import unittest

from solution import (
    min_cost_route,
    min_cost_top_up,
    min_cost_top_up_once,
    min_cost_with_fuel,
    min_fuel_needed,
)

X = None  # a blocked cell

TWO_WALLS = [
    [0, 9, 1, 1, 1],
    [1, 9, 1, 9, 1],
    [1, 1, 1, 9, 1],
]
SIDE_STATION = [
    [0, X, 2, X],
    [1, 1, 1, 1],
    [X, X, X, 1],
]


def around(costs, cell):
    r, c = cell
    for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
        if 0 <= nr < len(costs) and 0 <= nc < len(costs[0]) and costs[nr][nc] is not None:
            yield nr, nc


def brute_cost(costs, start_state, next_states):
    """Relax every reachable state again and again until no cost changes (no heap, no pruning).

    A state is a tuple whose first item is the cell. next_states(state, cell) lists the states
    after a legal move into cell.
    """
    if costs[0][0] is None:
        return -1
    best = {start_state: 0}
    changed = True
    while changed:
        changed = False
        for state, cost in list(best.items()):
            for cell in around(costs, state[0]):
                for new_state in next_states(state, cell):
                    new_cost = cost + costs[cell[0]][cell[1]]
                    if new_cost < best.get(new_state, float("inf")):
                        best[new_state] = new_cost
                        changed = True
    goal = (len(costs) - 1, len(costs[0]) - 1)
    return min((cost for state, cost in best.items() if state[0] == goal), default=-1)


def brute_base(costs, stations, fuel):
    def step(state, cell):
        if state[1] >= 1:
            yield cell, fuel if cell in stations else state[1] - 1
    return brute_cost(costs, ((0, 0), fuel), step)


def brute_top_up(costs, refills, start_fuel, capacity):
    def step(state, cell):
        if state[1] >= 1:
            yield cell, min(capacity, state[1] - 1 + refills.get(cell, 0))
    return brute_cost(costs, ((0, 0), start_fuel), step)


def brute_top_up_once(costs, refills, start_fuel, capacity):
    def step(state, cell):
        _, left, unused = state
        if left >= 1:
            yield cell, left - 1, unused
            if cell in unused:
                yield cell, min(capacity, left - 1 + refills[cell]), unused - {cell}
    return brute_cost(costs, ((0, 0), start_fuel, frozenset(refills)), step)


def plain_dijkstra(costs):
    """Cheapest cost with no fuel rule at all."""
    goal = (len(costs) - 1, len(costs[0]) - 1)
    heap, done = [(0, (0, 0))], set()
    while heap:
        cost, cell = heapq.heappop(heap)
        if cell == goal:
            return cost
        if cell in done:
            continue
        done.add(cell)
        for r, c in around(costs, cell):
            heapq.heappush(heap, (cost + costs[r][c], (r, c)))
    return -1


class CountingRow(list):
    """A grid row that counts how often its cells are read by index."""
    reads = 0

    def __getitem__(self, index):
        CountingRow.reads += 1
        return super().__getitem__(index)


def random_case(rng, max_rows=4, max_cols=4, max_stations=4, block=0.2):
    rows, cols = rng.randint(1, max_rows), rng.randint(1, max_cols)
    costs = [[None if rng.random() < block else rng.randint(0, 6) for _ in range(cols)]
             for _ in range(rows)]
    if rng.random() < 0.9:  # most cases keep both ends open
        costs[0][0] = rng.randint(0, 6)
        costs[-1][-1] = rng.randint(0, 6)
    open_cells = [(r, c) for r in range(rows) for c in range(cols) if costs[r][c] is not None]
    count = min(len(open_cells), rng.randint(0, max_stations))
    return costs, set(rng.sample(open_cells, count)), rng.randint(0, 7)


class BaseTests(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            (TWO_WALLS, [], 10, 10),
            (TWO_WALLS, [], 9, 14),
            (TWO_WALLS, [], 6, 14),
            (TWO_WALLS, [], 5, -1),
            (TWO_WALLS, [(2, 2)], 6, 10),
            (TWO_WALLS, [(2, 2)], 4, 14),
            (TWO_WALLS, [(2, 2)], 3, -1),
            (SIDE_STATION, [(0, 2)], 5, 5),
            (SIDE_STATION, [(0, 2)], 4, 8),
            (SIDE_STATION, [(0, 2)], 3, -1),
        ]
        for costs, stations, fuel, expected in cases:
            with self.subTest(stations=stations, fuel=fuel, expected=expected):
                self.assertEqual(min_cost_with_fuel(costs, stations, fuel), expected)

    def test_single_cell_costs_nothing(self):
        self.assertEqual(min_cost_with_fuel([[7]], [], 0), 0)
        self.assertEqual(min_cost_with_fuel([[7]], [(0, 0)], 3), 0)
        self.assertEqual(min_cost_with_fuel([[X]], [], 3), -1)

    def test_start_price_is_not_paid_at_departure(self):
        self.assertEqual(min_cost_with_fuel([[100, 2]], [], 1), 2)

    def test_exact_fuel_boundary(self):
        row = [[0, 1, 1, 1]]
        self.assertEqual(min_cost_with_fuel(row, [], 3), 3)
        self.assertEqual(min_cost_with_fuel(row, [], 2), -1)
        # The tank reaches the station with exactly 0 units.
        self.assertEqual(min_cost_with_fuel(row, [(0, 2)], 2), 3)
        self.assertEqual(min_cost_with_fuel(row, [(0, 1)], 2), 3)

    def test_zero_fuel(self):
        self.assertEqual(min_cost_with_fuel([[0, 0]], [], 0), -1)
        self.assertEqual(min_cost_with_fuel([[0, 0]], [(0, 0), (0, 1)], 0), -1)

    def test_blocked_ends_and_walls(self):
        self.assertEqual(min_cost_with_fuel([[X, 1], [1, 1]], [], 9), -1)
        self.assertEqual(min_cost_with_fuel([[1, 1], [1, X]], [], 9), -1)
        self.assertEqual(min_cost_with_fuel([[1, X], [X, 1]], [], 9), -1)

    def test_chain_of_stations(self):
        self.assertEqual(min_cost_with_fuel([[0, 1, 1, 1, 1]], [(0, 1), (0, 2), (0, 3)], 1), 4)
        self.assertEqual(min_cost_with_fuel([[0, 1, 1, 1, 1]], [(0, 1), (0, 3)], 1), -1)

    def test_negative_index_never_wraps_around(self):
        # Row -1 would be the bottom row, so a wrapping move from (0, 0) would reach the goal.
        self.assertEqual(min_cost_with_fuel([[0], [X], [1]], [], 5), -1)
        self.assertEqual(min_cost_with_fuel([[0, X, 1]], [], 5), -1)

    def test_dominance_keeps_the_fuller_but_pricier_state(self):
        # The cheap way to (2, 1) is too long. The pricey short way must survive.
        costs = [[0, 1, 1],
                 [5, X, 1],
                 [5, 1, 1],
                 [X, 1, X],
                 [X, 1, 1]]
        self.assertEqual(min_cost_with_fuel(costs, [], 8), 8)
        self.assertEqual(min_cost_with_fuel(costs, [], 7), 14)
        self.assertEqual(min_cost_with_fuel(costs, [], 6), 14)
        self.assertEqual(min_cost_with_fuel(costs, [], 5), -1)

    def test_zero_cost_cells(self):
        self.assertEqual(min_cost_with_fuel([[0] * 4 for _ in range(4)], [(1, 1)], 4), 0)

    def test_duplicate_stations_and_any_iterable(self):
        stations = iter([(2, 2), (2, 2)])
        self.assertEqual(min_cost_with_fuel(TWO_WALLS, stations, 6), 10)

    def test_huge_budget(self):
        self.assertEqual(min_cost_with_fuel(TWO_WALLS, [(2, 2)], 10**12), 10)

    def test_station_loop_ends_when_goal_is_walled_off(self):
        # Moving between the two stations restores the same state again and again.
        costs = [[0, 0, X, 0]]
        for fuel in (1, 10**12):
            self.assertEqual(min_cost_with_fuel(costs, [(0, 0), (0, 1)], fuel), -1)
            self.assertEqual(min_cost_route(costs, [(0, 0), (0, 1)], fuel), (-1, []))
        self.assertEqual(min_fuel_needed(costs, [(0, 0), (0, 1)]), -1)

    def test_start_works_once_unless_it_is_a_station(self):
        # The station (0, 0) refills the tank only when the route comes back to it.
        costs = [[5, 1, 1],
                 [X, X, 1]]
        self.assertEqual(min_cost_with_fuel(costs, [(0, 0)], 3), 3)
        self.assertEqual(min_cost_with_fuel(costs, [(0, 0)], 2), -1)
        self.assertEqual(min_fuel_needed(costs, [(0, 0)]), 3)

    def test_input_is_not_changed(self):
        costs = [row[:] for row in TWO_WALLS]
        stations = {(2, 2)}
        min_cost_with_fuel(costs, stations, 6)
        min_fuel_needed(costs, stations)
        self.assertEqual(costs, TWO_WALLS)
        self.assertEqual(stations, {(2, 2)})

    def test_larger_grid_with_loose_fuel_matches_plain_dijkstra(self):
        rng = random.Random(5)
        costs = [[rng.randint(1, 9) for _ in range(40)] for _ in range(40)]
        self.assertEqual(min_cost_with_fuel(costs, [], 1599), plain_dijkstra(costs))

    def test_equal_states_are_expanded_once(self):
        # Every shortest route has the same price here, and there are C(18, 9) = 48620 of them.
        # Expanding equal states again would give right answers in exponential time.
        for solve in (min_cost_with_fuel, min_cost_route):
            costs = [CountingRow([1] * 10) for _ in range(10)]
            CountingRow.reads = 0
            answer = solve(costs, [], 18)
            self.assertEqual(answer if isinstance(answer, int) else answer[0], 18)
            self.assertLess(CountingRow.reads, 20 * 100 * 19)  # 20 reads per state is generous

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        answers = []
        for _ in range(1500):
            costs, stations, fuel = random_case(rng)
            expected = brute_base(costs, stations, fuel)
            self.assertEqual(min_cost_with_fuel(costs, stations, fuel), expected,
                             (costs, stations, fuel))
            answers.append(expected)
        # Both outcomes must be common, or the comparison would show little.
        self.assertGreater(sum(a >= 0 for a in answers), 300)
        self.assertGreater(sum(a < 0 for a in answers), 300)


class ValidationTests(unittest.TestCase):
    def all_calls(self, costs, stations, fuel):
        return [
            lambda: min_cost_with_fuel(costs, stations, fuel),
            lambda: min_cost_route(costs, stations, fuel),
            lambda: min_cost_top_up(costs, {cell: 1 for cell in stations}, fuel),
            lambda: min_cost_top_up_once(costs, {cell: 1 for cell in stations}, fuel),
            lambda: min_fuel_needed(costs, stations),
        ]

    def test_bad_grids(self):
        for costs in ([], [[]], [[0, 1], [1]], [[0], [1, 1]], [[0, -1]]):
            for i, call in enumerate(self.all_calls(costs, [], 3)):
                with self.subTest(costs=costs, function=i), self.assertRaises(ValueError):
                    call()

    def test_bad_stations(self):
        costs = [[0, 1], [X, 1]]
        for station in ((-1, 1), (-2, 0), (0, -1), (0, -2), (2, 0), (0, 2), (1, 0)):
            for i, call in enumerate(self.all_calls(costs, [station], 3)):
                with self.subTest(station=station, function=i), self.assertRaises(ValueError):
                    call()

    def test_bad_fuel(self):
        for i, call in enumerate(self.all_calls([[0]], [], -1)[:4]):
            with self.subTest(function=i), self.assertRaises(ValueError):
                call()

    def test_bad_top_up_values(self):
        with self.assertRaises(ValueError):
            min_cost_top_up([[0, 1]], {(0, 1): -1}, 1)
        with self.assertRaises(ValueError):
            min_cost_top_up([[0, 1]], {}, 3, 2)


class RouteTests(unittest.TestCase):
    def check_route(self, costs, stations, fuel, cost, route):
        """Drive the route step by step under the rules and add up its price."""
        self.assertEqual(route[0], (0, 0))
        self.assertEqual(route[-1], (len(costs) - 1, len(costs[0]) - 1))
        left, total = fuel, 0
        for here, there in zip(route, route[1:]):
            self.assertIn(there, list(around(costs, here)))
            self.assertGreaterEqual(left, 1)
            left = fuel if there in stations else left - 1
            total += costs[there[0]][there[1]]
        self.assertEqual(total, cost)

    def test_route_that_visits_a_cell_twice(self):
        self.assertEqual(
            min_cost_route(SIDE_STATION, [(0, 2)], 4),
            (8, [(0, 0), (1, 0), (1, 1), (1, 2), (0, 2), (1, 2), (1, 3), (2, 3)]))

    def test_no_route_and_single_cell(self):
        self.assertEqual(min_cost_route(SIDE_STATION, [(0, 2)], 3), (-1, []))
        self.assertEqual(min_cost_route([[X, 1]], [], 3), (-1, []))
        self.assertEqual(min_cost_route([[4]], [], 0), (0, [(0, 0)]))

    def test_random_routes(self):
        rng = random.Random(78)
        for _ in range(800):
            costs, stations, fuel = random_case(rng)
            cost, route = min_cost_route(costs, stations, fuel)
            self.assertEqual(cost, brute_base(costs, stations, fuel))
            if cost == -1:
                self.assertEqual(route, [])
            else:
                self.check_route(costs, stations, fuel, cost, route)


class TopUpTests(unittest.TestCase):
    def test_amount_and_capacity(self):
        row = [[0, 1, 1, 1, 1]]
        self.assertEqual(min_cost_top_up(row, {(0, 1): 2}, 2), 4)
        self.assertEqual(min_cost_top_up(row, {(0, 1): 1}, 2), -1)
        self.assertEqual(min_cost_top_up(row, {(0, 1): 2}, 2, 2), -1)
        self.assertEqual(min_cost_top_up(row, {(0, 1): 2}, 2, 3), 4)

    def test_start_station_does_not_work_before_the_first_move(self):
        self.assertEqual(min_cost_top_up([[0, 1]], {(0, 0): 5}, 0), -1)

    def test_start_price_is_paid_on_return(self):
        # The station (1, 0) is a dead end, so the route comes back through the start cell.
        costs = [[5, 1, 1, 1],
                 [1, X, X, 1]]
        self.assertEqual(min_cost_top_up(costs, {(1, 0): 5}, 1), 1 + 5 + 4)

    def test_free_refill_loop_ends_when_goal_is_walled_off(self):
        costs = [[0, 0, X, 0]]
        self.assertEqual(min_cost_top_up(costs, {(0, 0): 5, (0, 1): 5}, 1), -1)

    def test_filling_up_over_several_visits(self):
        # Each round trip between the first two cells gains one unit.
        self.assertEqual(min_cost_top_up([[1, 1, 1, 1, 1]], {(0, 1): 3}, 1), 4)
        self.assertEqual(min_cost_top_up([[1, 1, 1, 1, 1]], {(0, 1): 3}, 1, 3), 4)
        self.assertEqual(min_cost_top_up([[1, 1, 1, 1, 1, 1]], {(0, 1): 3}, 1), 7)
        self.assertEqual(min_cost_top_up([[1, 1, 1, 1, 1, 1]], {(0, 1): 3}, 1, 3), -1)

    def test_full_refill_is_the_base_problem(self):
        rng = random.Random(79)
        for _ in range(400):
            costs, stations, fuel = random_case(rng)
            refills = {cell: fuel for cell in stations}
            self.assertEqual(min_cost_top_up(costs, refills, fuel, fuel),
                             brute_base(costs, stations, fuel))

    def test_random_against_brute_force(self):
        rng = random.Random(80)
        for _ in range(800):
            costs, stations, start_fuel = random_case(rng, 3, 4)
            refills = {cell: rng.randint(0, 4) for cell in stations}
            capacity = start_fuel + rng.randint(0, 5)
            self.assertEqual(min_cost_top_up(costs, refills, start_fuel, capacity),
                             brute_top_up(costs, refills, start_fuel, capacity),
                             (costs, refills, start_fuel, capacity))
            # A tank of 40 units never fills up in a way that matters on 12 cells.
            self.assertEqual(min_cost_top_up(costs, refills, start_fuel),
                             brute_top_up(costs, refills, start_fuel, 40),
                             (costs, refills, start_fuel))


class TopUpOnceTests(unittest.TestCase):
    def test_second_visit_adds_nothing(self):
        row = [[1, 1, 1, 1, 1, 1]]
        self.assertEqual(min_cost_top_up(row, {(0, 1): 3}, 1), 7)
        self.assertEqual(min_cost_top_up_once(row, {(0, 1): 3}, 1), -1)
        self.assertEqual(min_cost_top_up_once(row, {(0, 1): 4}, 1), 5)

    def test_saving_a_station_for_later(self):
        # Using (0, 1) at once gives 3, then (1, 1) fills to 4, and 3 are left back at (0, 1).
        # Skipping it first gives 1, then 3 at (1, 1), then 4 back at (0, 1), which is enough.
        costs = [[0, 1, 1, 1, 1],
                 [X, 1, X, X, 1]]
        self.assertEqual(min_cost_top_up_once(costs, {(0, 1): 2, (1, 1): 3}, 2, 4), 7)

    def test_blocked_start_and_single_cell(self):
        self.assertEqual(min_cost_top_up_once([[X, 1]], {}, 2), -1)
        self.assertEqual(min_cost_top_up_once([[3]], {(0, 0): 1}, 0), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(81)
        differs = 0
        for _ in range(1000):
            costs, stations, start_fuel = random_case(rng, 3, 4, 3)
            start_fuel = min(start_fuel, 4)
            refills = {cell: rng.randint(0, 4) for cell in stations}
            capacity = start_fuel + rng.randint(0, 4)
            once = min_cost_top_up_once(costs, refills, start_fuel, capacity)
            self.assertEqual(once, brute_top_up_once(costs, refills, start_fuel, capacity),
                             (costs, refills, start_fuel, capacity))
            differs += once != min_cost_top_up(costs, refills, start_fuel, capacity)
        self.assertGreater(differs, 0)  # the single-use rule must matter in some cases

    def test_random_without_tank_limit(self):
        rng = random.Random(83)
        for _ in range(300):
            costs, stations, start_fuel = random_case(rng, 3, 3, 3)
            refills = {cell: rng.randint(0, 4) for cell in stations}
            self.assertEqual(min_cost_top_up_once(costs, refills, start_fuel),
                             brute_top_up_once(costs, refills, start_fuel, 99))

    def test_single_use_does_not_change_the_base_problem(self):
        rng = random.Random(84)
        for _ in range(500):
            costs, stations, fuel = random_case(rng, 3, 4, 3)
            refills = {cell: fuel for cell in stations}
            self.assertEqual(min_cost_top_up_once(costs, refills, fuel, fuel),
                             min_cost_with_fuel(costs, stations, fuel))


class MinFuelTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_fuel_needed(TWO_WALLS, []), 6)
        self.assertEqual(min_fuel_needed(TWO_WALLS, [(2, 2)]), 4)
        self.assertEqual(min_fuel_needed(SIDE_STATION, [(0, 2)]), 4)
        self.assertEqual(min_fuel_needed([[5]], []), 0)
        self.assertEqual(min_fuel_needed([[0, 1]], [(0, 0), (0, 1)]), 1)
        self.assertEqual(min_fuel_needed([[0, X, 1]], []), -1)
        self.assertEqual(min_fuel_needed([[X, 1]], []), -1)
        self.assertEqual(min_fuel_needed([[1, X]], []), -1)
        self.assertEqual(min_fuel_needed([[X]], []), -1)

    def test_random_against_linear_search(self):
        rng = random.Random(82)
        for _ in range(600):
            costs, stations, _ = random_case(rng, 4, 5)
            limit = len(costs) * len(costs[0])
            expected = next((fuel for fuel in range(limit)
                             if brute_base(costs, stations, fuel) >= 0), -1)
            self.assertEqual(min_fuel_needed(costs, stations), expected, (costs, stations))


if __name__ == "__main__":
    unittest.main()
