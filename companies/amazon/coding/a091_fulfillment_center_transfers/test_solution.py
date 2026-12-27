import itertools
import random
import unittest

from solution import (
    eligible_centers,
    eligible_centers_by_distance,
    eligible_centers_one_way,
    eligible_centers_within_cost,
    transfer_plan,
)

EX1_ROUTES = [(0, 1), (1, 2), (2, 3), (0, 4)]
EX1_STOCK = [5, 0, 7, 3, 4, 9]


def brute_costs(n, arcs, destination):
    """Cheapest cost from every center to the destination, by Floyd-Warshall."""
    inf = float("inf")
    dist = [[0 if i == j else inf for j in range(n)] for i in range(n)]
    for a, b, cost in arcs:
        dist[a][b] = min(dist[a][b], cost)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
    return [dist[i][destination] for i in range(n)]


def both_ways(routes):
    return [(a, b, 1) for a, b in routes] + [(b, a, 1) for a, b in routes]


def brute_filter(costs, limit, destination, stock):
    return [
        c
        for c in range(len(stock))
        if c != destination and stock[c] > 0 and costs[c] <= limit
    ]


class EligibleCentersTest(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(eligible_centers(EX1_ROUTES, 0, 2, EX1_STOCK), [2, 4])

    def test_example_2_shorter_path_found_after_longer_one(self):
        routes = [(0, 1), (1, 2), (0, 2), (2, 3)]
        for order in itertools.permutations(routes):
            self.assertEqual(
                eligible_centers(list(order), 0, 2, [1, 1, 1, 1]), [1, 2, 3]
            )

    def test_example_3_zero_hops(self):
        self.assertEqual(eligible_centers([(0, 1)], 0, 0, [8, 8]), [])

    def test_limit_is_inclusive(self):
        self.assertEqual(eligible_centers(EX1_ROUTES, 0, 1, EX1_STOCK), [4])
        self.assertEqual(eligible_centers(EX1_ROUTES, 0, 3, EX1_STOCK), [2, 3, 4])

    def test_routes_work_in_both_directions(self):
        self.assertEqual(eligible_centers([(0, 1), (2, 1)], 1, 1, [1, 1, 1]), [0, 2])

    def test_single_center_and_no_routes(self):
        self.assertEqual(eligible_centers([], 0, 5, [3]), [])
        self.assertEqual(eligible_centers([], 1, 5, [3, 3, 3]), [])

    def test_zero_and_negative_stock_only_relay(self):
        chain = [(0, 1), (1, 2), (2, 3)]
        self.assertEqual(eligible_centers(chain, 0, 3, [0, 0, -4, 1]), [3])

    def test_repeated_routes_and_self_routes(self):
        routes = [(0, 0), (0, 1), (1, 0), (1, 1), (1, 2)]
        self.assertEqual(eligible_centers(routes, 0, 1, [1, 1, 1]), [1])

    def test_cycle_does_not_return_destination(self):
        ring = [(0, 1), (1, 2), (2, 0)]
        self.assertEqual(eligible_centers(ring, 1, 10, [2, 2, 2]), [0, 2])

    def test_ascending_order(self):
        routes = [(0, 5), (5, 1), (0, 3)]
        self.assertEqual(eligible_centers(routes, 0, 2, [1] * 6), [1, 3, 5])

    def test_long_chain_and_huge_limit(self):
        n = 100_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(
            eligible_centers(chain, 0, 10**18, [1] * n), list(range(1, n))
        )
        self.assertEqual(
            eligible_centers(chain, 0, 50_000, [1] * n), list(range(1, 50_001))
        )

    def test_bad_input(self):
        bad_calls = [
            ([], 0, 1, []),
            ([], -1, 1, [1, 1]),
            ([], 2, 1, [1, 1]),
            ([(0, -1)], 0, 1, [1, 1]),
            ([(-1, 0)], 0, 1, [1, 1]),
            ([(0, 2)], 0, 1, [1, 1]),
            ([(2, 0)], 0, 1, [1, 1]),
            ([(0, 1)], 0, -1, [1, 1]),
        ]
        functions = (
            eligible_centers,
            eligible_centers_by_distance,
            eligible_centers_one_way,
        )
        for function in functions:
            for call in bad_calls:
                with self.subTest(function=function.__name__, call=call):
                    with self.assertRaises(ValueError):
                        function(*call)

    def test_labels_and_limits_must_be_integers(self):
        for call in (
            ([], True, 1, [1, 1]),
            ([], 0.0, 1, [1, 1]),
            ([("0", 1)], 0, 1, [1, 1]),
            ([(0, None)], 0, 1, [1, 1]),
            ([(0, 1)], 0, 1.0, [1, 1]),
            ([(0, 1)], 0, True, [1, 1]),
        ):
            with self.subTest(call=call), self.assertRaises(ValueError):
                eligible_centers(*call)

    def test_bad_route_is_found_even_when_it_is_out_of_range(self):
        # The search never reaches center 2, but the bad label must still fail.
        with self.assertRaises(ValueError):
            eligible_centers([(0, 1), (2, 3)], 0, 0, [1, 1, 1])

    def test_hub_with_mixed_stock_at_the_limit(self):
        # Centers 1 to 4 tie at 1 hop. Center 5 is one hop past the limit.
        routes = [(4, 0), (0, 2), (3, 0), (0, 1), (5, 4)]
        self.assertEqual(eligible_centers(routes, 0, 1, [9, 1, 0, -1, 2, 9]), [1, 4])

    def test_inputs_are_not_changed(self):
        routes, stock = list(EX1_ROUTES), list(EX1_STOCK)
        eligible_centers(routes, 0, 2, stock)
        transfer_plan(routes, 0, 2, stock, 6)
        self.assertEqual((routes, stock), (EX1_ROUTES, EX1_STOCK))


class VariantTest(unittest.TestCase):
    def test_by_distance(self):
        self.assertEqual(
            eligible_centers_by_distance(EX1_ROUTES, 0, 2, EX1_STOCK),
            [(4, 1), (2, 2)],
        )

    def test_by_distance_ties(self):
        self.assertEqual(
            eligible_centers_by_distance([(0, 3), (0, 1), (3, 2)], 0, 2, [1] * 4),
            [(1, 1), (3, 1), (2, 2)],
        )

    def test_one_way(self):
        routes = [(1, 0), (0, 2), (3, 1)]
        self.assertEqual(eligible_centers_one_way(routes, 0, 2, [0, 1, 1, 1]), [1, 3])
        self.assertEqual(eligible_centers_one_way(routes, 0, 1, [0, 1, 1, 1]), [1])
        self.assertEqual(eligible_centers_one_way(routes, 2, 1, [1, 1, 1, 1]), [0])

    def test_cost_example_and_touching_limit(self):
        routes = [(0, 1, 10), (0, 2, 3), (2, 1, 4)]
        self.assertEqual(eligible_centers_within_cost(routes, 0, 7, [0, 1, 1]), [1, 2])
        self.assertEqual(eligible_centers_within_cost(routes, 0, 6, [0, 1, 1]), [2])

    def test_zero_cost_routes(self):
        routes = [(0, 1, 0), (1, 2, 0), (2, 3, 1)]
        self.assertEqual(eligible_centers_within_cost(routes, 0, 0, [1] * 4), [1, 2])

    def test_cost_bad_input(self):
        bad_calls = [
            ([(0, 1, -1)], 0, 5, [1, 1]),
            ([(0, 1, 1)], 0, -1, [1, 1]),
            ([(0, -1, 1)], 0, 5, [1, 1]),
            ([(2, 0, 1)], 0, 5, [1, 1]),
            ([], -1, 5, [1, 1]),
            ([], 2, 5, [1, 1]),
        ]
        for call in bad_calls:
            with self.subTest(call=call), self.assertRaises(ValueError):
                eligible_centers_within_cost(*call)

    def test_cheaper_path_with_more_routes_wins(self):
        # Center 3 costs 100 directly and 3 through centers 1 and 2.
        routes = [(0, 3, 100), (0, 1, 1), (1, 2, 1), (2, 3, 1), (0, 1, 50)]
        self.assertEqual(eligible_centers_within_cost(routes, 0, 3, [1] * 4), [1, 2, 3])
        self.assertEqual(eligible_centers_within_cost(routes, 0, 2, [1] * 4), [1, 2])

    def test_plan_ignores_destination_stock_and_splits_ties(self):
        routes = [(0, 2), (0, 1)]
        self.assertEqual(transfer_plan(routes, 0, 1, [99, 2, 2], 3), [(1, 2), (2, 1)])
        self.assertIsNone(transfer_plan(routes, 0, 1, [99, 2, 2], 5))
        self.assertEqual(transfer_plan([], 0, 0, [0], 0), [])

    def test_plan(self):
        def plan(needed):
            return transfer_plan(EX1_ROUTES, 0, 2, EX1_STOCK, needed)

        self.assertEqual(plan(6), [(4, 4), (2, 2)])
        self.assertEqual(plan(4), [(4, 4)])
        self.assertEqual(plan(11), [(4, 4), (2, 7)])
        self.assertIsNone(plan(12))
        self.assertEqual(plan(0), [])
        with self.assertRaises(ValueError):
            plan(-1)


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(91)
        for _ in range(1500):
            n = rng.randint(1, 8)
            count = rng.randint(0, 12)
            routes = [(rng.randrange(n), rng.randrange(n)) for _ in range(count)]
            stock = [rng.randint(-1, 3) for _ in range(n)]
            dest = rng.randrange(n)
            limit = rng.randint(0, 6)

            hops = brute_costs(n, both_ways(routes), dest)
            expected = brute_filter(hops, limit, dest, stock)
            self.assertEqual(eligible_centers(routes, dest, limit, stock), expected)
            self.assertEqual(
                eligible_centers_by_distance(routes, dest, limit, stock),
                sorted(((c, hops[c]) for c in expected), key=lambda p: (p[1], p[0])),
            )

            one_way = brute_costs(n, [(a, b, 1) for a, b in routes], dest)
            self.assertEqual(
                eligible_centers_one_way(routes, dest, limit, stock),
                brute_filter(one_way, limit, dest, stock),
            )

            priced = [(a, b, rng.randint(0, 4)) for a, b in routes]
            arcs = priced + [(b, a, cost) for a, b, cost in priced]
            self.assertEqual(
                eligible_centers_within_cost(priced, dest, limit, stock),
                brute_filter(brute_costs(n, arcs, dest), limit, dest, stock),
            )

    def test_plan_against_every_split(self):
        rng = random.Random(910)
        for _ in range(400):
            n = rng.randint(1, 6)
            count = rng.randint(0, 8)
            routes = [(rng.randrange(n), rng.randrange(n)) for _ in range(count)]
            stock = [rng.randint(-1, 3) for _ in range(n)]
            dest = rng.randrange(n)
            limit = rng.randint(0, 4)
            needed = rng.randint(0, 8)

            hops = brute_costs(n, both_ways(routes), dest)
            centers = brute_filter(hops, limit, dest, stock)
            totals = [
                sum(u * hops[c] for c, u in zip(centers, split))
                for split in itertools.product(*(range(stock[c] + 1) for c in centers))
                if sum(split) == needed
            ]
            plan = transfer_plan(routes, dest, limit, stock, needed)
            if not totals:
                self.assertIsNone(plan)
                continue
            self.assertIsNotNone(plan)
            self.assertEqual(sum(units for _, units in plan), needed)
            self.assertEqual(len({c for c, _ in plan}), len(plan))
            for center, units in plan:
                self.assertIn(center, centers)
                self.assertTrue(1 <= units <= stock[center])
            self.assertEqual(sum(u * hops[c] for c, u in plan), min(totals))


if __name__ == "__main__":
    unittest.main()
