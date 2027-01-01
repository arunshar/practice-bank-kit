import itertools
import random
import unittest

from solution import (
    cheapest_build_total,
    cost_per_skip,
    find_minimum_cost,
    find_minimum_cost_skip_one,
    min_cost_any_order,
    min_cost_plan,
    min_cost_with_origin,
    min_cost_with_transit,
)

# Each factory is [build_cost, position].
PART_1 = [[[10, 0], [20, 0], [35, 0]], [[35, 0], [50, 0], [25, 0]], [[30, 0], [5, 0], [40, 0]]]
PART_2 = [[[100, 2], [50, 0], [30, 1]], [[100, 1], [20, 2], [10, 5]], [[10, 1], [12, 1], [5, 3]]]
PART_4 = [[[10, 0], [20, 2]], [[100, 5]], [[15, 1], [25, 3]], [[5, 2], [15, 0]]]

MINE_1 = [[(5, 0), (1, 10)], [(4, 1), (3, 20)], [(5, 11), (6, 2)]]
MINE_2 = [[(1, 0)], [(1, 9)], [(1, 1)]]
MINE_3 = [[(4, 7), (2, 100)]]


def all_plans(stages):
    """Yield every index list in lexicographic order."""
    return itertools.product(*(range(len(stage)) for stage in stages))


def build_of(stages, plan):
    return sum(stage[j][0] for stage, j in zip(stages, plan))


def stops_of(stages, plan):
    return [stage[j][1] for stage, j in zip(stages, plan)]


def travel(stops):
    return sum(abs(a - b) for a, b in zip(stops, stops[1:]))


def brute_total(stages):
    """The lowest total over every plan."""
    return min(build_of(stages, p) + travel(stops_of(stages, p)) for p in all_plans(stages))


def pruned_search(stages):
    """Try the plans one stage at a time, and stop when a part costs too much."""
    best = [None]

    def visit(t, cost, here):
        if best[0] is not None and cost >= best[0]:
            return
        if t == len(stages):
            best[0] = cost
            return
        for build_cost, position in stages[t]:
            step = 0 if here is None else abs(position - here)
            visit(t + 1, cost + build_cost + step, position)

    visit(0, 0, None)
    return best[0]


def random_stages(rng, max_stages=5, max_factories=4, low=-6, high=6, fewest=1):
    return [
        [
            [rng.randint(0, 12), rng.randint(low, high)]
            for _ in range(rng.randint(1, max_factories))
        ]
        for _ in range(rng.randint(fewest, max_stages))
    ]


class SourceExampleTests(unittest.TestCase):
    def test_part_1(self):
        self.assertEqual(cheapest_build_total(PART_1), 40)
        self.assertEqual(find_minimum_cost(PART_1), 40)  # every position is 0

    def test_part_2(self):
        self.assertEqual(find_minimum_cost(PART_2), 51)
        self.assertEqual(min_cost_plan(PART_2), (51, [2, 2, 2]))

    def test_part_4(self):
        self.assertEqual(find_minimum_cost_skip_one(PART_4), 32)
        self.assertEqual(cost_per_skip(PART_4).index(32), 1)


class ExampleTests(unittest.TestCase):
    def test_parts_1_and_3(self):
        for stages, build, total in ((MINE_1, 9, 17), (MINE_2, 3, 20), (MINE_3, 2, 2)):
            with self.subTest(stages=stages):
                self.assertEqual(cheapest_build_total(stages), build)
                self.assertEqual(find_minimum_cost(stages), total)

    def test_variants(self):
        self.assertEqual(cost_per_skip(PART_4), [125, 32, 123, 134])
        self.assertEqual(find_minimum_cost(PART_2, transit_rate=0), 45)
        self.assertEqual(min_cost_plan(MINE_1), (17, [0, 0, 1]))
        self.assertEqual(min_cost_with_origin(MINE_1), 17)
        self.assertEqual(min_cost_with_origin(MINE_1, return_to_origin=True), 19)
        self.assertEqual(min_cost_any_order(MINE_2), 12)


class SkipTests(unittest.TestCase):
    def test_few_stages(self):
        for function in (find_minimum_cost_skip_one, lambda s: min(cost_per_skip(s), default=0)):
            self.assertEqual(function([]), 0)
            self.assertEqual(function([[[7, 3], [9, 1]]]), 0)
            # One stage is left, so there is no transit.
            self.assertEqual(function([[[7, 3]], [[4, 100], [9, 1]]]), 4)
        self.assertEqual(cost_per_skip([]), [])
        self.assertEqual(cost_per_skip([[[7, 3]]]), [0])
        self.assertEqual(cost_per_skip([[[7, 3]], [[4, 100], [9, 1]]]), [4, 7])

    def test_first_and_last_stage_may_be_skipped(self):
        cheap = [[1, 0]]
        self.assertEqual(find_minimum_cost_skip_one([[[50, 0]], cheap, cheap]), 2)
        self.assertEqual(find_minimum_cost_skip_one([cheap, cheap, [[50, 0]]]), 2)
        self.assertEqual(find_minimum_cost_skip_one([cheap, [[50, 0]], cheap]), 2)

    def test_transit_is_measured_across_the_gap(self):
        self.assertEqual(find_minimum_cost_skip_one([[[0, 0]], [[90, 4]], [[0, 9]], [[90, 9]]]), 99)
        self.assertEqual(cost_per_skip([[[0, 0]], [[9, 50]], [[0, 7]]]), [9 + 43, 7, 9 + 50])

    def test_exactly_one_stage_is_skipped(self):
        # Skipping two stages would cost 2, and skipping none would cost 104.
        stages = [[[1, 0]], [[51, 0]], [[51, 0]], [[1, 0]]]
        self.assertEqual(find_minimum_cost_skip_one(stages), 53)


    def test_gap_link_prefers_a_factory_that_the_full_plan_avoids(self):
        # Without a gap, stage 0 uses position 0. Across the gap, position 9 is better.
        stages = [[[0, 0], [1, 9]], [[0, 0]], [[0, 9]], [[90, 9]]]
        self.assertEqual(min_cost_plan(stages[:2]), (0, [0, 0]))
        self.assertEqual(cost_per_skip(stages), [99, 91, 99, 9])
        self.assertEqual(find_minimum_cost_skip_one(stages), 9)
        self.assertEqual(find_minimum_cost_skip_one(stages[:3] + [[[0, 9]]]), 1)

    def test_skipped_stage_may_hold_the_only_shared_position(self):
        # Every link touches negative and positive positions, and stages differ in width.
        stages = [[[0, -5]], [[3, 0], [3, -5], [3, 5]], [[0, 5]]]
        self.assertEqual(find_minimum_cost(stages), 13)
        self.assertEqual(cost_per_skip(stages), [3, 10, 3])


class EdgeTests(unittest.TestCase):
    def test_no_stages(self):
        self.assertEqual(cheapest_build_total([]), 0)
        self.assertEqual(find_minimum_cost([]), 0)
        self.assertEqual(min_cost_plan([]), (0, []))
        self.assertEqual(min_cost_with_origin([]), 0)
        self.assertEqual(min_cost_with_origin([], return_to_origin=True), 0)
        self.assertEqual(min_cost_with_transit([], lambda t, i, j: 1), 0)
        self.assertEqual(min_cost_any_order([]), 0)

    def test_same_position_costs_no_transit(self):
        stages = [[(2, 5)], [(1, 5)], [(0, 5)]]
        self.assertEqual(find_minimum_cost(stages), 3)
        self.assertEqual(min_cost_any_order(stages), 3)

    def test_negative_positions(self):
        stages = [[(0, -4)], [(1, 3), (0, -9)]]
        self.assertEqual(find_minimum_cost(stages), 5)
        self.assertEqual(min_cost_with_origin(stages, return_to_origin=True), 4 + 7 + 1 + 3)

    def test_nearest_next_factory_is_not_enough(self):
        # The cheapest next step goes to position 2 (total 4). Staying at 0 costs 3.
        stages = [[(0, 0)], [(0, 2), (3, 0)], [(0, 0)]]
        self.assertEqual(find_minimum_cost(stages), 3)
        self.assertEqual(min_cost_plan(stages), (3, [0, 1, 0]))

    def test_cheapest_total_so_far_is_not_enough(self):
        stages = [[(0, 0), (1, 50)], [(0, 50)]]
        self.assertEqual(find_minimum_cost(stages), 1)
        self.assertEqual(min_cost_plan(stages), (1, [1, 0]))

    def test_plan_ties_take_smallest_indices(self):
        self.assertEqual(min_cost_plan([[(2, 5), (2, 5)], [(1, 5), (1, 5)]]), (3, [0, 0]))
        # Equal totals through different sites: [0, 1] comes before [1, 0].
        self.assertEqual(min_cost_plan([[(0, 0), (0, 9)], [(0, 9), (0, 0)]]), (0, [0, 1]))

    def test_very_large_values_stay_exact(self):
        far = 10**400
        stages = [[(1, far), (2, 0)], [(1, far + 1), (far, 3)]]
        self.assertEqual(find_minimum_cost(stages), 3)
        self.assertEqual(min_cost_plan(stages), (3, [0, 0]))
        self.assertEqual(min_cost_with_origin(stages), far + 3)
        self.assertEqual(min_cost_any_order(stages), 3)
        self.assertEqual(find_minimum_cost([[(0, far)], [(0, 0)]], transit_rate=2), 2 * far)

    def test_all_sources_on_one_side(self):
        self.assertEqual(find_minimum_cost([[(1, 9), (3, 8)], [(0, 2), (1, 0)]]), 8)
        self.assertEqual(find_minimum_cost([[(0, 2), (1, 0)], [(1, 9), (3, 8)]]), 8)

    def test_transit_rate(self):
        self.assertEqual(find_minimum_cost(MINE_2, transit_rate=3), 3 + 3 * 17)
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                find_minimum_cost(MINE_1, transit_rate=bad)

    def test_bad_stages(self):
        functions = [
            cheapest_build_total,
            find_minimum_cost,
            find_minimum_cost_skip_one,
            cost_per_skip,
            min_cost_plan,
            min_cost_with_origin,
            min_cost_any_order,
            lambda stages: min_cost_with_transit(stages, lambda t, i, j: 0),
        ]
        bad_inputs = [
            [[]], [[(1, 1)], []], [[(-1, 1)]], [[(1.5, 1)]], [[(1, 1.5)]], [[("2", 1)]],
            [[(1, "2")]], [[(True, 1)]], [[(1, True)]], [[(1, 2, 3)]], [[7]],
        ]
        for function in functions:
            for stages in bad_inputs:
                with self.subTest(stages=stages), self.assertRaises(ValueError):
                    function(stages)

    def test_input_is_not_changed(self):
        stages = [[[1, 9], [3, 2]], [[1, 8], [1, 1]], [[2, 2]]]
        for function in (find_minimum_cost, find_minimum_cost_skip_one, cost_per_skip,
                         min_cost_plan, min_cost_any_order):
            function(stages)
        self.assertEqual(stages, [[[1, 9], [3, 2]], [[1, 8], [1, 1]], [[2, 2]]])


class RandomTests(unittest.TestCase):
    def test_fixed_order_against_all_plans(self):
        rng = random.Random(40)
        for _ in range(600):
            stages = random_stages(rng)
            rate = rng.randint(0, 3)
            plans = [list(plan) for plan in all_plans(stages)]
            costs = [build_of(stages, p) + travel(stops_of(stages, p)) for p in plans]
            best = min(costs)
            self.assertEqual(find_minimum_cost(stages), best)
            self.assertEqual(pruned_search(stages), best)
            # Plans come in lexicographic order, so the first optimum is the answer.
            self.assertEqual(min_cost_plan(stages), (best, plans[costs.index(best)]))
            self.assertEqual(
                find_minimum_cost(stages, transit_rate=rate),
                min(build_of(stages, p) + rate * travel(stops_of(stages, p)) for p in plans),
            )
            self.assertEqual(cheapest_build_total(stages), min(build_of(stages, p) for p in plans))
            self.assertEqual(
                min_cost_with_origin(stages),
                min(build_of(stages, p) + travel([0] + stops_of(stages, p)) for p in plans),
            )
            self.assertEqual(
                min_cost_with_origin(stages, return_to_origin=True),
                min(build_of(stages, p) + travel([0] + stops_of(stages, p) + [0]) for p in plans),
            )

    def test_skip_one_against_every_shorter_list(self):
        rng = random.Random(43)
        for _ in range(600):
            stages = random_stages(rng, max_stages=6, max_factories=3, fewest=2)
            expected = [brute_total(stages[:s] + stages[s + 1:]) for s in range(len(stages))]
            with self.subTest(stages=stages):
                self.assertEqual(cost_per_skip(stages), expected)
                self.assertEqual(find_minimum_cost_skip_one(stages), min(expected))

    def test_pruned_search_on_longer_lists(self):
        rng = random.Random(44)
        for _ in range(20):
            stages = random_stages(rng, max_stages=9, max_factories=5, low=0, high=20, fewest=7)
            self.assertEqual(find_minimum_cost(stages), pruned_search(stages))

    def test_any_order_against_all_orders(self):
        rng = random.Random(41)
        for _ in range(250):
            stages = random_stages(rng, max_stages=4, max_factories=3)
            expected = min(
                build_of(stages, plan) + travel(order)
                for plan in all_plans(stages)
                for order in itertools.permutations(stops_of(stages, plan))
            )
            self.assertEqual(min_cost_any_order(stages), expected)

    def test_transit_function_against_all_plans(self):
        rng = random.Random(42)
        for _ in range(250):
            stages = random_stages(rng, max_stages=4)
            table = {
                (t, i, j): rng.randint(0, 15)
                for t in range(len(stages) - 1)
                for i in range(len(stages[t]))
                for j in range(len(stages[t + 1]))
            }
            expected = min(
                build_of(stages, p) + sum(table[t, p[t], p[t + 1]] for t in range(len(p) - 1))
                for p in all_plans(stages)
            )
            actual = min_cost_with_transit(stages, lambda t, i, j: table[t, i, j])
            self.assertEqual(actual, expected)


class SizeTests(unittest.TestCase):
    def test_wide_stages(self):
        # Factory j of each stage lies at position j. Only one shared place is free.
        width = 50_000
        stage = [(0 if j == 31_234 else 10, j) for j in range(width)]
        stages = [stage, stage[::-1]]
        self.assertEqual(find_minimum_cost(stages), 0)
        self.assertEqual(min_cost_plan(stages), (0, [31_234, width - 1 - 31_234]))
        self.assertEqual(find_minimum_cost_skip_one([stage, [(7, 0)], stage[::-1]]), 0)

    def test_many_stages(self):
        stages = [[(1, t % 2), (1, 5)] for t in range(5_000)]
        self.assertEqual(find_minimum_cost(stages), 5_000)
        self.assertEqual(min_cost_plan(stages), (5_000, [1] * 5_000))
        self.assertEqual(find_minimum_cost_skip_one(stages), 4_999)
        self.assertEqual(cost_per_skip(stages), [4_999] * 5_000)


if __name__ == "__main__":
    unittest.main()
