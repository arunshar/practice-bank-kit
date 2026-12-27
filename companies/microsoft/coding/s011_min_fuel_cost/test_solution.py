"""Tests for s011. Every import from the answer goes through `solution`."""

import random
import tracemalloc
import unittest
from itertools import permutations

from solution import (
    UNREACHABLE,
    get_min_cost,
    get_min_cost_lean,
    get_min_cost_limited_tank,
    get_trip_plan,
    solve_text,
)

INF = float("inf")

# The example from the source: n, from, to, weight, prices, A, B.
SOURCE = (
    5,
    [4, 5, 5, 1, 3, 4, 4],
    [1, 3, 4, 5, 1, 2, 3],
    [1, 1, 8, 1, 3, 9, 5],
    [9, 11, 3, 2, 10],
    3,
    2,
)
# The dearer way into city 2 brings a lower price, and it wins later.
TWO_WAYS_IN = (4, [1, 1, 3, 2], [2, 3, 2, 4], [1, 1, 1, 10], [5, 5, 1, 5], 1, 4)
# The best route drives to city 2, back through city 1, and on to city 3.
THERE_AND_BACK = (3, [1, 1], [2, 3], [1, 10], [5, 1, 9], 1, 3)

SAME_CONTRACT = (get_min_cost, get_min_cost_lean)


def brute_force(n, g_from, g_to, g_weight, arr, a, b):
    """Try every order of purchase cities, with shortest fuel between them."""
    dist = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for u, v, w in zip(g_from, g_to, g_weight):
        dist[u - 1][v - 1] = min(dist[u - 1][v - 1], w)
        dist[v - 1][u - 1] = min(dist[v - 1][u - 1], w)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
    if dist[a - 1][b - 1] == INF:
        return -1
    others = [c for c in range(n) if c != a - 1]
    best = INF
    for size in range(n):
        for middle in permutations(others, size):
            stops = (a - 1, *middle, b - 1)
            if any(dist[p][q] == INF for p, q in zip(stops, stops[1:])):
                continue
            total = sum(arr[p] * dist[p][q] for p, q in zip(stops, stops[1:]))
            best = min(best, total)
    return best


def brute_force_tank(n, g_from, g_to, g_weight, arr, a, b, capacity):
    """Repeat every buy and drive move until no (city, fuel) value improves."""
    cost = {(c, f): INF for c in range(1, n + 1) for f in range(capacity + 1)}
    cost[a, 0] = 0
    roads = list(zip(g_from, g_to, g_weight)) + list(zip(g_to, g_from, g_weight))
    changed = True
    while changed:
        changed = False
        for c in range(1, n + 1):
            for f in range(capacity):
                if cost[c, f] + arr[c - 1] < cost[c, f + 1]:
                    cost[c, f + 1] = cost[c, f] + arr[c - 1]
                    changed = True
        for u, v, w in roads:
            for f in range(w, capacity + 1):
                if cost[u, f] < cost[v, f - w]:
                    cost[v, f - w] = cost[u, f]
                    changed = True
    best = min(cost[b, f] for f in range(capacity + 1))
    return -1 if best == INF else best


def random_case(rng, max_n=5, max_weight=6, max_price=8):
    n = rng.randint(1, max_n)
    m = rng.randint(0, 2 * n)
    return (
        n,
        [rng.randint(1, n) for _ in range(m)],
        [rng.randint(1, n) for _ in range(m)],
        [rng.randint(0, max_weight) for _ in range(m)],
        [rng.randint(0, max_price) for _ in range(n)],
        rng.randint(1, n),
        rng.randint(1, n),
    )


class MinCostTests(unittest.TestCase):
    def check(self, case, expected):
        for func in SAME_CONTRACT:
            with self.subTest(func=func.__name__):
                self.assertEqual(func(*case), expected)

    def test_source_example(self):
        self.check(SOURCE, 27)

    def test_dearer_arrival_with_lower_price_wins(self):
        self.check(TWO_WAYS_IN, 16)

    def test_route_may_visit_a_city_twice(self):
        self.check(THERE_AND_BACK, 16)

    def test_start_equals_goal(self):
        self.check((1, [], [], [], [7], 1, 1), 0)
        self.check((2, [1], [2], [4], [7, 1], 2, 2), 0)

    def test_unreachable(self):
        self.check((2, [], [], [], [1, 1], 1, 2), UNREACHABLE)
        self.check((4, [1, 3], [2, 4], [1, 1], [1, 1, 1, 1], 1, 4), UNREACHABLE)
        self.assertEqual(UNREACHABLE, -1)

    def test_single_road_works_both_ways_with_the_price_at_the_start(self):
        self.check((2, [1], [2], [4], [3, 5], 1, 2), 12)
        self.check((2, [1], [2], [4], [3, 5], 2, 1), 20)

    def test_goal_price_does_not_matter(self):
        self.check((2, [1], [2], [4], [3, 0], 1, 2), 12)

    def test_parallel_roads_and_self_loops(self):
        self.check((2, [1, 1, 2, 1], [2, 1, 1, 2], [9, 0, 4, 6], [3, 5], 1, 2), 12)

    def test_zero_weights_and_zero_prices(self):
        self.check((3, [1, 2], [2, 3], [0, 5], [4, 0, 9], 1, 3), 0)
        self.check((3, [1, 2], [2, 3], [0, 5], [4, 4, 9], 1, 3), 20)
        self.check((3, [1, 2], [2, 3], [5, 5], [0, 4, 9], 1, 3), 0)

    def test_equal_prices_reduce_to_least_fuel(self):
        self.check((3, [1, 2, 1], [2, 3, 3], [2, 2, 5], [6, 6, 6], 1, 3), 24)

    def test_answer_above_32_bits(self):
        self.check((2, [1], [2], [10**9], [10**9, 1], 1, 2), 10**18)

    def test_input_is_not_changed(self):
        lists = [list(SOURCE[i]) for i in range(1, 5)]
        for func in SAME_CONTRACT:
            func(5, *lists, 3, 2)
        self.assertEqual(lists, [list(SOURCE[i]) for i in range(1, 5)])

    def test_long_chain(self):
        n = 20_000
        case = (n, list(range(1, n)), list(range(2, n + 1)), [1] * (n - 1), [2] * n)
        self.check((*case, 1, n), 2 * (n - 1))

    def test_many_prices(self):
        # A chain with falling prices: each road is paid at its own left end.
        n = 1_000
        prices = list(range(n, 0, -1))
        case = (n, list(range(1, n)), list(range(2, n + 1)), [1] * (n - 1), prices)
        self.check((*case, 1, n), sum(prices[:-1]))

    def test_lean_memory_when_many_labels_improve_many_times(self):
        # Every shop lowers the label of every target, and all meet at one hub.
        m = 300
        hub, goal = m + 1, 2 * m + 2
        g_from = [*range(1, m + 1), *[hub] * (m + 1)]
        g_to = [*[hub] * m, *range(hub + 1, goal + 1)]
        g_weight = [1] * m + [1_000] * m + [10**7]
        arr = [*range(2 * m, m, -1), 10**6, *[1] * m, 0]
        case = (goal, g_from, g_to, g_weight, arr, 1, goal)
        expected = get_min_cost(*case)
        tracemalloc.start()
        try:
            self.assertEqual(get_min_cost_lean(*case), expected)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 1_000_000)

    def test_free_loop_to_a_cheaper_city_and_back(self):
        # Roads of weight 0 reach the cheap city, so the dear price is never paid.
        case = (4, [1, 2, 2, 1], [2, 1, 3, 4], [0, 0, 0, 7], [9, 9, 2, 0], 1, 4)
        self.check(case, 14)

    def test_bad_input(self):
        good = (2, [1], [2], [4], [3, 5], 1, 2)
        changes = [
            (0, 0),
            (1, [0]),
            (1, [-1]),
            (1, [3]),
            (2, [0]),
            (2, [3]),
            (2, []),
            (3, [-1]),
            (3, [1, 1]),
            (4, [3]),
            (4, [3, -1]),
            (4, [3, 5, 1]),
            (5, 0),
            (5, 3),
            (6, -1),
            (6, 3),
        ]
        for func in (*SAME_CONTRACT, get_trip_plan):
            for position, value in changes:
                case = list(good)
                case[position] = value
                with self.subTest(func=func.__name__, position=position, value=value):
                    with self.assertRaises(ValueError):
                        func(*case)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(2_500):
            case = random_case(rng)
            expected = brute_force(*case)
            for func in SAME_CONTRACT:
                self.assertEqual(func(*case), expected, (func.__name__, case))

    def test_two_answers_agree_on_larger_graphs(self):
        rng = random.Random(12)
        for _ in range(60):
            case = random_case(rng, max_n=60, max_weight=50, max_price=100)
            self.assertEqual(get_min_cost(*case), get_min_cost_lean(*case), case)


class TripPlanTests(unittest.TestCase):
    def check_plan(self, case, expected):
        n, g_from, g_to, g_weight, arr, a, b = case
        plan = get_trip_plan(*case)
        if expected == UNREACHABLE:
            self.assertIsNone(plan)
            return
        self.assertEqual(plan.cost, expected)
        self.assertEqual((plan.route[0], plan.route[-1]), (a, b))
        self.assertTrue(all(units > 0 for _, units in plan.purchases))
        shops = [city for city, _ in plan.purchases]
        self.assertTrue(all(x != y for x, y in zip(shops, shops[1:])))
        self.assertEqual(sum(arr[c - 1] * units for c, units in plan.purchases), expected)
        # Drive the route and buy each purchase at the first visit in order.
        road = {}
        for u, v, w in zip(g_from, g_to, g_weight):
            for pair in ((u, v), (v, u)):
                road[pair] = min(road.get(pair, INF), w)
        waiting, tank = list(plan.purchases), 0
        for index, city in enumerate(plan.route):
            if index:
                step = (plan.route[index - 1], city)
                self.assertIn(step, road)
                tank -= road[step]
                self.assertGreaterEqual(tank, 0)
            if waiting and waiting[0][0] == city:
                tank += waiting.pop(0)[1]
        self.assertEqual(waiting, [])
        self.assertEqual(tank, 0)

    def test_source_example(self):
        self.check_plan(SOURCE, 27)
        plan = get_trip_plan(*SOURCE)
        self.assertEqual(plan.route, [3, 5, 1, 4, 2])
        self.assertEqual(plan.purchases, [(3, 3), (4, 9)])

    def test_there_and_back(self):
        plan = get_trip_plan(*THERE_AND_BACK)
        self.assertEqual(plan, (16, [1, 2, 1, 3], [(1, 1), (2, 11)]))

    def test_start_equals_goal_and_unreachable(self):
        self.assertEqual(get_trip_plan(1, [], [], [], [7], 1, 1), (0, [1], []))
        self.assertIsNone(get_trip_plan(2, [], [], [], [1, 1], 1, 2))

    def test_random_plans_are_valid(self):
        rng = random.Random(13)
        for _ in range(1_500):
            case = random_case(rng)
            self.check_plan(case, brute_force(*case))


class TextFormatTests(unittest.TestCase):
    TEXT = "5 7\n4 1 1\n5 3 1\n5 4 8\n1 5 1\n3 1 3\n4 2 9\n4 3 5\n9 11 3 2 10\n3 2\n"

    def test_source_example(self):
        self.assertEqual(solve_text(self.TEXT), 27)

    def test_no_roads(self):
        self.assertEqual(solve_text("1 0\n7\n1 1"), 0)
        self.assertEqual(solve_text("2 0\n7 7\n1 2"), -1)

    def test_bad_text(self):
        for text in (
            "",
            "5",
            self.TEXT + "1",
            self.TEXT.rstrip()[:-1],
            "2 1\n1 2 x\n1 1\n1 2",
            "2 1\n1 2 -4\n1 1\n1 2",
            "2 1\n1 2 \u0664\n1 1\n1 2",  # An Arabic-Indic digit four.
            "2 1\n1 2 \u00b2\n1 1\n1 2",  # A superscript two.
            "2 1\n1 2 1_0\n1 1\n1 2",
            "2 1\n1 3 4\n1 1\n1 2",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class LimitedTankTests(unittest.TestCase):
    def test_capacity_exactly_fits_the_road(self):
        road = (2, [1], [2], [4], [3, 5], 1, 2)
        self.assertEqual(get_min_cost_limited_tank(*road, 4), 12)
        self.assertEqual(get_min_cost_limited_tank(*road, 3), -1)

    def test_source_graph(self):
        self.assertEqual(get_min_cost_limited_tank(*SOURCE, 9), 27)
        self.assertEqual(get_min_cost_limited_tank(*SOURCE, 8), -1)

    def test_small_tank_forces_a_dear_purchase(self):
        chain = (3, [1, 2], [2, 3], [3, 3], [1, 10, 1], 1, 3)
        self.assertEqual(get_min_cost_limited_tank(*chain, 6), 6)
        self.assertEqual(get_min_cost_limited_tank(*chain, 4), 24)

    def test_zero_and_negative_capacity(self):
        free = (2, [1], [2], [0], [3, 5], 1, 2)
        self.assertEqual(get_min_cost_limited_tank(*free, 0), 0)
        with self.assertRaises(ValueError):
            get_min_cost_limited_tank(*free, -1)
        with self.assertRaises(ValueError):
            get_min_cost_limited_tank(2, [1], [0], [0], [3, 5], 1, 2, 1)

    def test_random(self):
        rng = random.Random(14)
        for _ in range(400):
            case = random_case(rng, max_n=4, max_weight=4)
            capacity = rng.randint(0, 6)
            got = get_min_cost_limited_tank(*case, capacity)
            self.assertEqual(got, brute_force_tank(*case, capacity), (case, capacity))
            # Fuel from one purchase is used on a shortest leg, and such a leg
            # needs each road at most once. This tank is therefore never too small.
            big = sum(case[3])
            self.assertEqual(
                get_min_cost_limited_tank(*case, big), get_min_cost(*case), case
            )


if __name__ == "__main__":
    unittest.main()
