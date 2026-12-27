import heapq
import random
import time
import unittest

from solution import (
    get_min_amount, get_min_weighted_amount, replacement_plan, running_min_amounts,
)

SOURCE = [7, 7, 5, 7, 3, 5, 3]


def acceptable(row):
    """True when no value returns after its run has ended."""
    done = set()
    for i, value in enumerate(row):
        if i and value == row[i - 1]:
            continue
        if value in done:
            return False
        done.add(value)
    return True


def brute(quality, weights=None):
    """Cheapest path over real rows, using the operation exactly as stated.

    One value from outside the row is also allowed as a target.
    """
    weights = weights or [1] * len(quality)
    start = tuple(quality)
    targets = set(start) | {max(start, default=0) + 1}
    heap, settled = [(0, start)], set()
    while heap:
        cost, row = heapq.heappop(heap)
        if row in settled:
            continue
        if acceptable(row):
            return cost
        settled.add(row)
        for x in set(row):
            step = sum(w for v, w in zip(row, weights) if v == x)
            for y in targets - {x}:
                heapq.heappush(heap, (cost + step, tuple(y if v == x else v for v in row)))
    raise AssertionError("no acceptable row was found")


def apply_plan(quality, plan):
    """Run the edits and return (final row, cost)."""
    row, cost = list(quality), 0
    for x, y in plan:
        cost += sum(1 for v in row if v == x and x != y)
        row = [y if v == x else v for v in row]
    return row, cost


CASES = [
    ([], 0),
    ([5], 0),
    ([4, 4, 4], 0),                   # all equal
    ([3, 1, 2], 0),                   # all distinct
    ([1, 1, 2, 2], 0),                # touching runs
    ([1, 2, 1, 3, 4, 3], 2),          # two groups that touch
    ([1, 2, 2, 2, 1], 2),             # nested, inner value wins
    ([1, 2, 3, 2, 1], 3),             # nested twice
    ([1, 2, 1, 3, 2, 3], 4),          # chain, first and last do not overlap
    ([1, 2, 3, 1, 2, 2, 2], 3),       # winner is in the middle of the group
    ([-1, 0, -1, 9, 9], 1),           # negative and zero values
    ([10**9, -10**9, 10**9], 1),
]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(get_min_amount(SOURCE), 4)
        self.assertEqual(replacement_plan(SOURCE), [(5, 7), (3, 7)])

    def test_source_follow_up_other_survivors_cost_more(self):
        self.assertEqual(apply_plan(SOURCE, [(7, 5), (3, 5)]), ([5] * 7, 5))
        self.assertEqual(apply_plan(SOURCE, [(7, 3), (5, 3)]), ([3] * 7, 5))

    def test_cases(self):
        for quality, want in CASES:
            with self.subTest(quality=quality):
                self.assertEqual(brute(quality), want)
                self.assertEqual(get_min_amount(quality), want)

    def test_input_is_not_modified(self):
        row = list(SOURCE)
        get_min_amount(row)
        get_min_weighted_amount(row, [1] * 7)
        replacement_plan(row)
        running_min_amounts(row)
        self.assertEqual(row, SOURCE)


class PlanTests(unittest.TestCase):
    def test_no_edits_needed(self):
        for quality in ([], [5], [1, 1, 2, 2], [3, 1, 2]):
            self.assertEqual(replacement_plan(quality), [])

    def test_tie_keeps_the_value_that_appears_first(self):
        self.assertEqual(replacement_plan([2, 1, 2, 1]), [(1, 2)])
        self.assertEqual(replacement_plan([1, 2, 1, 3, 2, 3]), [(2, 1), (3, 1)])

    def test_edits_follow_first_positions(self):
        self.assertEqual(replacement_plan([9, 1, 5, 5, 5, 1, 9]), [(9, 5), (1, 5)])


class WeightTests(unittest.TestCase):
    def test_heavy_single_product_survives(self):
        self.assertEqual(get_min_weighted_amount([1, 2, 1], [1, 5, 1]), 2)
        self.assertEqual(get_min_weighted_amount([1, 2, 1], [1, 1, 1]), 1)

    def test_zero_weights(self):
        self.assertEqual(get_min_weighted_amount([1, 2, 1], [0, 0, 0]), 0)
        self.assertEqual(get_min_weighted_amount([1, 2, 1], [4, 0, 4]), 0)

    def test_empty(self):
        self.assertEqual(get_min_weighted_amount([], []), 0)

    def test_bad_weights(self):
        for quality, weights in (([1, 2], [1]), ([1], [1, 1]), ([], [1]), ([1, 2], [1, -1])):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                get_min_weighted_amount(quality, weights)


class RunningTests(unittest.TestCase):
    def test_source_row(self):
        self.assertEqual(running_min_amounts(SOURCE), [0, 0, 0, 1, 1, 3, 4])

    def test_empty(self):
        self.assertEqual(running_min_amounts([]), [])

    def test_one_product_joins_many_groups(self):
        self.assertEqual(running_min_amounts([1, 2, 2, 3, 3, 3, 1]), [0, 0, 0, 0, 0, 0, 4])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(500):
            n = rng.randint(1, 8)
            quality = [rng.randint(-2, 1) for _ in range(n)]
            weights = [rng.randint(0, 4) for _ in range(n)]
            with self.subTest(quality=quality, weights=weights):
                want = brute(quality)
                self.assertEqual(get_min_amount(quality), want)
                self.assertEqual(get_min_weighted_amount(quality, weights), brute(quality, weights))
                row, cost = apply_plan(quality, replacement_plan(quality))
                self.assertTrue(acceptable(row))
                self.assertEqual(cost, want)

    def test_running_answers_match_each_prefix(self):
        rng = random.Random(81)
        for _ in range(300):
            quality = [rng.randint(0, 9) + i // 6 for i in range(rng.randint(1, 40))]
            want = [get_min_amount(quality[:i + 1]) for i in range(len(quality))]
            self.assertEqual(running_min_amounts(quality), want)


class SizeTests(unittest.TestCase):
    def test_largest_inputs(self):
        n = 200_000
        half = n // 2
        rows = [
            (list(range(n)), 0),
            (list(range(half)) + list(range(half - 1, -1, -1)), n - 2),   # deep nesting
            ([i % 2 for i in range(n)], half),
        ]
        start = time.perf_counter()
        for quality, want in rows:
            self.assertEqual(get_min_amount(quality), want)
            self.assertEqual(running_min_amounts(quality)[-1], want)
        self.assertLess(time.perf_counter() - start, 8)


class AdversarialTests(unittest.TestCase):
    def test_long_span_covers_several_short_ones(self):
        # The 1s cover the closed spans of 2 and 3, so 4 is also in their group.
        row = [1, 2, 2, 3, 3, 4, 1, 4, 4, 5]
        self.assertEqual(get_min_amount(row), 6)
        self.assertEqual(brute(row[:8]), get_min_amount(row[:8]))
        self.assertEqual(replacement_plan(row), [(1, 4), (2, 4), (3, 4)])

    def test_each_group_keeps_its_own_winner(self):
        row = [0, -1, 0, -1, -1, 5, 6, 5, 6, 6, 6]
        self.assertEqual(get_min_amount(row), 2 + 2)
        self.assertEqual(replacement_plan(row), [(0, -1), (5, 6)])

    def test_tie_follows_position_and_not_value(self):
        self.assertEqual(replacement_plan([0, -5, 0, -5]), [(-5, 0)])
        self.assertEqual(replacement_plan([-5, 0, -5, 0]), [(0, -5)])

    def test_running_join_keeps_an_inner_winner(self):
        # The last 1 joins three groups whose winner is the group in the middle.
        row = [1, 2, 3, 3, 3, 4, 4, 1, 1, 1]
        self.assertEqual(running_min_amounts(row), [0, 0, 0, 0, 0, 0, 0, 5, 6, 6])
        self.assertEqual(running_min_amounts(row)[-1], get_min_amount(row))


if __name__ == "__main__":
    unittest.main()
