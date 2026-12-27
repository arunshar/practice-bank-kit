import itertools
import random
import unittest

from solution import (
    cheapest_build_total,
    min_cost_any_order,
    min_cost_plan,
    min_cost_with_origin,
    min_cost_with_transit,
    min_total_cost,
)

EXAMPLE_1 = [
    [(0, 5), (10, 1)],
    [(1, 4), (20, 3)],
    [(11, 5), (2, 6)],
]
EXAMPLE_2 = [[(0, 1)], [(9, 1)], [(1, 1)]]
EXAMPLE_3 = [[(7, 4), (100, 2)]]


def all_plans(grid):
    """Yield every index list in lexicographic order."""
    return itertools.product(*(range(len(row)) for row in grid))


def build_of(grid, plan):
    return sum(row[j][1] for row, j in zip(grid, plan))


def stops_of(grid, plan):
    return [row[j][0] for row, j in zip(grid, plan)]


def travel(stops):
    return sum(abs(a - b) for a, b in zip(stops, stops[1:]))


def random_grid(rng, max_rows=5, max_columns=4, top=12):
    return [
        [(rng.randint(0, top), rng.randint(0, top)) for _ in range(rng.randint(1, max_columns))]
        for _ in range(rng.randint(1, max_rows))
    ]


class ExampleTests(unittest.TestCase):
    def test_part_1(self):
        self.assertEqual(cheapest_build_total(EXAMPLE_1), 9)
        self.assertEqual(cheapest_build_total(EXAMPLE_2), 3)
        self.assertEqual(cheapest_build_total(EXAMPLE_3), 2)

    def test_part_2(self):
        self.assertEqual(min_total_cost(EXAMPLE_1), 17)
        self.assertEqual(min_total_cost(EXAMPLE_2), 20)
        self.assertEqual(min_total_cost(EXAMPLE_3), 2)

    def test_variants(self):
        self.assertEqual(cheapest_build_total(EXAMPLE_1, count_distance=True), 5 + 5 + 8)
        self.assertEqual(min_cost_plan(EXAMPLE_1), (17, [0, 0, 1]))
        self.assertEqual(min_cost_with_origin(EXAMPLE_1), 17)
        self.assertEqual(min_cost_with_origin(EXAMPLE_1, return_to_origin=True), 19)
        self.assertEqual(min_cost_any_order(EXAMPLE_2), 12)


class EdgeTests(unittest.TestCase):
    def test_empty_grid(self):
        self.assertEqual(cheapest_build_total([]), 0)
        self.assertEqual(min_total_cost([]), 0)
        self.assertEqual(min_cost_plan([]), (0, []))
        self.assertEqual(min_cost_with_origin([]), 0)
        self.assertEqual(min_cost_with_origin([], return_to_origin=True), 0)
        self.assertEqual(min_cost_with_transit([], lambda t, i, j: 1), 0)
        self.assertEqual(min_cost_any_order([]), 0)

    def test_same_distance_costs_no_transit(self):
        grid = [[(5, 2)], [(5, 1)], [(5, 0)]]
        self.assertEqual(min_total_cost(grid), 3)
        self.assertEqual(min_cost_any_order(grid), 3)

    def test_nearest_next_site_is_not_enough(self):
        # The cheapest next step goes to distance 2 (total 4). Staying at 0 costs 3.
        grid = [[(0, 0)], [(2, 0), (0, 3)], [(0, 0)]]
        self.assertEqual(min_total_cost(grid), 3)
        self.assertEqual(min_cost_plan(grid), (3, [0, 1, 0]))

    def test_cheapest_state_is_not_enough(self):
        grid = [[(0, 0), (50, 1)], [(50, 0)]]
        self.assertEqual(min_total_cost(grid), 1)
        self.assertEqual(min_cost_plan(grid), (1, [1, 0]))

    def test_plan_ties_take_smallest_indices(self):
        self.assertEqual(min_cost_plan([[(5, 2), (5, 2)], [(5, 1), (5, 1)]]), (3, [0, 0]))
        # Equal totals through different sites: [0, 1] comes before [1, 0].
        self.assertEqual(min_cost_plan([[(0, 0), (9, 0)], [(9, 0), (0, 0)]]), (0, [0, 1]))

    def test_very_large_values_stay_exact(self):
        far = 10**400
        grid = [[(far, 1), (0, 2)], [(far + 1, 1), (3, far)]]
        self.assertEqual(min_total_cost(grid), 3)
        self.assertEqual(min_cost_plan(grid), (3, [0, 0]))
        self.assertEqual(min_cost_with_origin(grid), far + 3)
        self.assertEqual(min_cost_any_order(grid), 3)
        self.assertEqual(min_total_cost([[(far, 0)], [(0, 0)]], transit_rate=2), 2 * far)

    def test_all_sources_on_one_side(self):
        self.assertEqual(min_total_cost([[(9, 1), (8, 3)], [(2, 0), (0, 1)]]), 8)
        self.assertEqual(min_total_cost([[(2, 0), (0, 1)], [(9, 1), (8, 3)]]), 8)

    def test_transit_rate(self):
        self.assertEqual(min_total_cost(EXAMPLE_1, transit_rate=0), 9)
        self.assertEqual(min_total_cost(EXAMPLE_2, transit_rate=3), 3 + 3 * 17)
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                min_total_cost(EXAMPLE_1, transit_rate=bad)

    def test_bad_grids(self):
        functions = [
            cheapest_build_total,
            min_total_cost,
            min_cost_plan,
            min_cost_with_origin,
            min_cost_any_order,
            lambda grid: min_cost_with_transit(grid, lambda t, i, j: 0),
        ]
        bad_grids = [
            [[]],
            [[(1, 1)], []],
            [[(-1, 1)]],
            [[(1, -1)]],
            [[(1.5, 1)]],
            [[(1, "2")]],
            [[(True, 1)]],
            [[(1, 2, 3)]],
            [[7]],
        ]
        for function in functions:
            for grid in bad_grids:
                with self.subTest(grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_input_is_not_changed(self):
        grid = [[(9, 1), (2, 3)], [(8, 1), (1, 1)]]
        min_total_cost(grid)
        min_cost_plan(grid)
        min_cost_any_order(grid)
        self.assertEqual(grid, [[(9, 1), (2, 3)], [(8, 1), (1, 1)]])


class RandomTests(unittest.TestCase):
    def test_fixed_order_against_all_plans(self):
        rng = random.Random(40)
        for _ in range(600):
            grid = random_grid(rng)
            rate = rng.randint(0, 3)
            plans = [list(plan) for plan in all_plans(grid)]
            costs = [build_of(grid, p) + travel(stops_of(grid, p)) for p in plans]
            best = min(costs)
            self.assertEqual(min_total_cost(grid), best)
            # Plans come in lexicographic order, so the first optimum is the answer.
            self.assertEqual(min_cost_plan(grid), (best, plans[costs.index(best)]))
            self.assertEqual(
                min_total_cost(grid, transit_rate=rate),
                min(build_of(grid, p) + rate * travel(stops_of(grid, p)) for p in plans),
            )
            self.assertEqual(cheapest_build_total(grid), min(build_of(grid, p) for p in plans))
            self.assertEqual(
                cheapest_build_total(grid, count_distance=True),
                min(build_of(grid, p) + sum(stops_of(grid, p)) for p in plans),
            )
            self.assertEqual(
                min_cost_with_origin(grid),
                min(build_of(grid, p) + travel([0] + stops_of(grid, p)) for p in plans),
            )
            self.assertEqual(
                min_cost_with_origin(grid, return_to_origin=True),
                min(build_of(grid, p) + travel([0] + stops_of(grid, p) + [0]) for p in plans),
            )

    def test_any_order_against_all_orders(self):
        rng = random.Random(41)
        for _ in range(250):
            grid = random_grid(rng, max_rows=4, max_columns=3)
            expected = min(
                build_of(grid, plan) + travel(order)
                for plan in all_plans(grid)
                for order in itertools.permutations(stops_of(grid, plan))
            )
            self.assertEqual(min_cost_any_order(grid), expected)

    def test_transit_function_against_all_plans(self):
        rng = random.Random(42)
        for _ in range(250):
            grid = random_grid(rng, max_rows=4)
            table = {
                (t, i, j): rng.randint(0, 15)
                for t in range(len(grid) - 1)
                for i in range(len(grid[t]))
                for j in range(len(grid[t + 1]))
            }
            expected = min(
                build_of(grid, p) + sum(table[t, p[t], p[t + 1]] for t in range(len(p) - 1))
                for p in all_plans(grid)
            )
            actual = min_cost_with_transit(grid, lambda t, i, j: table[t, i, j])
            self.assertEqual(actual, expected)


class SizeTests(unittest.TestCase):
    def test_wide_rows(self):
        # Site j of each row lies at distance j. Only one shared site is free to build.
        width = 50_000
        row = [(j, 0 if j == 31_234 else 10) for j in range(width)]
        grid = [row, row[::-1]]
        self.assertEqual(min_total_cost(grid), 0)
        self.assertEqual(min_cost_plan(grid), (0, [31_234, width - 1 - 31_234]))

    def test_many_rows(self):
        grid = [[(t % 2, 1), (5, 1)] for t in range(5_000)]
        self.assertEqual(min_total_cost(grid), 5_000)
        self.assertEqual(min_cost_plan(grid), (5_000, [1] * 5_000))


if __name__ == "__main__":
    unittest.main()
