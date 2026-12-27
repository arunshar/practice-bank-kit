import random
import unittest
from itertools import product

from solution import (
    AdditionCostTracker,
    addition_plan,
    fewest_operations,
    lowest_final_plan,
    min_total_addition,
    min_total_addition_fixed_step,
    min_total_addition_strict,
    min_total_lift,
    min_total_subtraction,
    min_total_to_build,
)

EXAMPLES = [
    # From the source (the last two answers are ours).
    ([3, 1, 2, 1], 3),
    ([1, 2, 3, 2, 1], 2),
    ([5, 4, 3, 2, 1], 4),
    # Written for this bank.
    ([3, 1, 2], 2),
    ([5, 3, 4, 1], 5),
    ([1, 2, 2, 7], 0),
    ([4, 3, 2, 1], 3),
    ([-1, -4], 3),
    ([], 0),
    ([9], 0),
]


def is_sorted(array, strict=False):
    gap = 1 if strict else 0
    return all(b - a >= gap for a, b in zip(array, array[1:]))


def search(start, strict=False, steps=(1,)):
    """Fewest moves to a sorted array, by exhaustive breadth-first search.

    With steps=(1,) the number of moves equals the smallest sum of x, because
    an operation of size x is x operations of size 1 on the same block.
    """
    start = tuple(start)
    n = len(start)
    if is_sorted(start, strict):
        return 0
    seen, frontier, depth = {start}, [start], 0
    while True:
        depth += 1
        following = []
        for state in frontier:
            for left in range(n):
                for right in range(left, n):
                    for step in steps:
                        new = (
                            state[:left]
                            + tuple(v + step for v in state[left:right + 1])
                            + state[right + 1:]
                        )
                        if new in seen:
                            continue
                        if is_sorted(new, strict):
                            return depth
                        seen.add(new)
                        following.append(new)
        frontier = following


def lowest_by_enumeration(values):
    """Position-wise minimum over every sorted array that is >= values."""
    options = [
        c
        for c in product(range(min(values), max(values) + 1), repeat=len(values))
        if is_sorted(c) and all(x >= v for x, v in zip(c, values))
    ]
    return [min(column) for column in zip(*options)]


def cheapest_lift_by_enumeration(values):
    return min(
        sum(c) - sum(values)
        for c in product(range(min(values), max(values) + 1), repeat=len(values))
        if is_sorted(c) and all(x >= v for x, v in zip(c, values))
    )


class PlanMixin:
    def apply(self, values, plan):
        result = list(values)
        for left, right, x in plan:
            self.assertTrue(0 <= left <= right < len(values), (left, right))
            self.assertGreaterEqual(x, 1)
            for i in range(left, right + 1):
                result[i] += x
        return result


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for values, expected in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(min_total_addition(values), expected)

    def test_examples_agree_with_search(self):
        # The longer source inputs are left out to keep the search fast.
        for values, expected in (e for e in EXAMPLES if len(e[0]) < 5):
            with self.subTest(values=values):
                self.assertEqual(search(values), expected)

    def test_equal_neighbors_cost_nothing(self):
        self.assertEqual(min_total_addition([2, 2, 2]), 0)

    def test_partial_recovery_still_pays_for_each_drop(self):
        self.assertEqual(min_total_addition([10, 0, 5, 0]), 15)

    def test_random_against_search(self):
        rng = random.Random(113)
        for _ in range(250):
            values = [rng.randint(-1, 2) for _ in range(rng.randint(0, 4))]
            with self.subTest(values=values):
                self.assertEqual(min_total_addition(values), search(values))

    def test_signed_operations_do_not_help(self):
        rng = random.Random(7)
        for _ in range(100):
            values = [rng.randint(0, 2) for _ in range(rng.randint(0, 4))]
            with self.subTest(values=values):
                self.assertEqual(
                    min_total_addition(values), search(values, steps=(1, -1))
                )

    def test_large_input(self):
        values = [10**9, -(10**9)] * 50_000
        self.assertEqual(min_total_addition(values), 50_000 * 2 * 10**9)

    def test_input_is_not_changed(self):
        values = [3, 1, 2]
        for function in (
            min_total_addition,
            addition_plan,
            fewest_operations,
            lowest_final_plan,
            min_total_addition_strict,
            min_total_lift,
            min_total_subtraction,
            min_total_to_build,
            lambda v: min_total_addition_fixed_step(v, 2),
        ):
            function(values)
            self.assertEqual(values, [3, 1, 2])

    def test_bad_values(self):
        for bad in ([1, 2.5], [True, 2], ["1"], [None]):
            for function in (
                min_total_addition,
                addition_plan,
                fewest_operations,
                lowest_final_plan,
                min_total_addition_strict,
                min_total_lift,
                min_total_subtraction,
                min_total_to_build,
                lambda v: min_total_addition_fixed_step(v, 2),
                AdditionCostTracker,
            ):
                with self.subTest(bad=bad, function=function):
                    with self.assertRaises(ValueError):
                        function(bad)


class PlanTests(PlanMixin, unittest.TestCase):
    def test_no_work_gives_empty_plans(self):
        for values in ([], [9], [1, 2, 2, 7]):
            self.assertEqual(addition_plan(values), [])
            self.assertEqual(lowest_final_plan(values), [])

    def test_plan_is_valid_cheapest_and_short(self):
        rng = random.Random(1)
        for _ in range(500):
            values = [rng.randint(-9, 9) for _ in range(rng.randint(0, 10))]
            with self.subTest(values=values):
                plan = addition_plan(values)
                self.assertTrue(is_sorted(self.apply(values, plan)))
                self.assertEqual(
                    sum(x for _, _, x in plan), min_total_addition(values)
                )
                self.assertEqual(len(plan), fewest_operations(values))

    def test_fewest_operations_examples(self):
        for values, expected in (
            ([], 0), ([4], 0), ([2, 2], 0), ([3, 1, 2], 1),
            ([5, 3, 4, 1], 2), ([4, 3, 2, 1], 3),
        ):
            with self.subTest(values=values):
                self.assertEqual(fewest_operations(values), expected)

    def test_fewest_operations_against_search(self):
        for values in product(range(3), repeat=4):
            with self.subTest(values=values):
                self.assertEqual(
                    fewest_operations(values), search(values, steps=(1, 2, 3, 4))
                )

    def test_lowest_final_example(self):
        plan = lowest_final_plan([5, 3, 4, 1])
        self.assertEqual(self.apply([5, 3, 4, 1], plan), [5, 5, 5, 5])
        self.assertEqual(sum(x for _, _, x in plan), 5)

    def test_lowest_final_against_enumeration(self):
        rng = random.Random(2)
        for _ in range(300):
            values = [rng.randint(-1, 3) for _ in range(rng.randint(1, 5))]
            with self.subTest(values=values):
                plan = lowest_final_plan(values)
                self.assertEqual(
                    self.apply(values, plan), lowest_by_enumeration(values)
                )
                self.assertEqual(
                    sum(x for _, _, x in plan), min_total_addition(values)
                )

    def test_one_rise_cancels_several_drops_exactly(self):
        values = [9, 6, 4, 9, 0, 12]
        plan = lowest_final_plan(values)
        self.assertEqual(self.apply(values, plan), [9, 9, 9, 9, 9, 12])
        self.assertEqual(sum(x for _, _, x in plan), 14)
        # The rise to 9 undoes both earlier lifts, so none reaches position 3.
        self.assertEqual(sorted(plan), [(1, 2, 3), (2, 2, 2), (4, 4, 9)])

    def test_lowest_final_plan_stays_short(self):
        rng = random.Random(3)
        for _ in range(300):
            values = [rng.randint(-50, 50) for _ in range(rng.randint(1, 40))]
            plan = lowest_final_plan(values)
            self.assertLessEqual(len(plan), len(values) - 1)


class OtherCostTests(unittest.TestCase):
    def test_strict_examples(self):
        for values, expected in (
            ([], 0), ([5], 0), ([1, 2, 3], 0), ([2, 2, 2], 2), ([3, 1, 2], 3),
        ):
            with self.subTest(values=values):
                self.assertEqual(min_total_addition_strict(values), expected)

    def test_strict_against_search(self):
        for n in range(4):
            for values in product(range(3), repeat=n):
                with self.subTest(values=values):
                    self.assertEqual(
                        min_total_addition_strict(values),
                        search(values, strict=True),
                    )

    def test_equal_and_barely_rising_neighbors(self):
        self.assertEqual(min_total_addition_strict([0, 0]), 1)
        self.assertEqual(min_total_addition_strict([-2, -1, 0, 0, 1]), 1)
        self.assertEqual(min_total_addition([-2, -1, 0, 0, 1]), 0)

    def test_lift_examples(self):
        for values, expected in (
            ([], 0), ([-5], 0), ([3, 1, 2], 3), ([5, 3, 4, 1], 7), ([-1, -4], 3),
        ):
            with self.subTest(values=values):
                self.assertEqual(min_total_lift(values), expected)

    def test_lift_against_enumeration(self):
        rng = random.Random(4)
        for _ in range(200):
            values = [rng.randint(-2, 2) for _ in range(rng.randint(1, 5))]
            with self.subTest(values=values):
                self.assertEqual(
                    min_total_lift(values), cheapest_lift_by_enumeration(values)
                )


def unit_search(start, done, change, limit=None):
    """Fewest unit changes on blocks until done(state) holds, by breadth-first search."""
    start = tuple(start)
    seen, frontier, depth = {start}, [start], 0
    while not any(done(state) for state in frontier):
        depth += 1
        following = []
        for state in frontier:
            for left in range(len(state)):
                for right in range(left, len(state)):
                    new = list(state)
                    for i in range(left, right + 1):
                        new[i] += change
                    new = tuple(new)
                    if limit and any(v > top for v, top in zip(new, limit)):
                        continue
                    if new not in seen:
                        seen.add(new)
                        following.append(new)
        frontier = following
    return depth


class SourceVariantTests(unittest.TestCase):
    def test_subtraction_examples(self):
        for values, expected in (
            ([], 0), ([7], 0), ([2, 2], 0), ([3, 1, 2, 1], 1),
            ([1, 2, 3, 2, 1], 2), ([5, 4, 3, 2, 1], 0), ([-4, -1], 3),
        ):
            with self.subTest(values=values):
                self.assertEqual(min_total_subtraction(values), expected)

    def test_subtraction_against_search(self):
        def falling(state):
            return all(a >= b for a, b in zip(state, state[1:]))

        for n in range(5):
            for values in product(range(3), repeat=n):
                with self.subTest(values=values):
                    self.assertEqual(
                        min_total_subtraction(values),
                        unit_search(values, falling, -1),
                    )

    def test_build_examples(self):
        for target, expected in (
            ([], 0), ([0], 0), ([4], 4), ([0, 0], 0), ([2, 2, 2], 2),
            ([1, 2, 3, 2, 1], 3), ([5, 4, 3, 2, 1], 5), ([3, 0, 3], 6),
        ):
            with self.subTest(target=target):
                self.assertEqual(min_total_to_build(target), expected)

    def test_build_against_search(self):
        for n in range(5):
            for target in product(range(3), repeat=n):
                with self.subTest(target=target):
                    expected = unit_search(
                        [0] * n, lambda s: s == target, 1, limit=target
                    )
                    self.assertEqual(min_total_to_build(target), expected)

    def test_build_rejects_negative_values(self):
        for target in ([-1], [2, -1], [0, 3, -5]):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    min_total_to_build(target)

    def test_fixed_step_examples(self):
        for values, step, expected in (
            ([], 3, 0), ([8], 3, 0), ([2, 2], 5, 0), ([3, 1, 2, 1], 1, 3),
            ([3, 1, 2, 1], 2, 4), ([3, 1, 2, 1], 3, 6),
            ([6, 0], 3, 6), ([7, 0], 3, 9), ([5, 4, 3, 2, 1], 10, 40),
        ):
            with self.subTest(values=values, step=step):
                self.assertEqual(
                    min_total_addition_fixed_step(values, step), expected
                )

    def test_fixed_step_against_search(self):
        rng = random.Random(6)
        for _ in range(250):
            values = [rng.randint(-2, 3) for _ in range(rng.randint(0, 4))]
            step = rng.randint(1, 3)
            with self.subTest(values=values, step=step):
                self.assertEqual(
                    min_total_addition_fixed_step(values, step),
                    step * search(values, steps=(step,)),
                )

    def test_fixed_step_is_exact_for_huge_values(self):
        self.assertEqual(
            min_total_addition_fixed_step([10**18 + 1, 0], 2), 10**18 + 2
        )

    def test_bad_step(self):
        for step in (0, -1, 1.5, 2.0, True, "2", None):
            for values in ([], [3, 1]):
                with self.subTest(step=step, values=values):
                    with self.assertRaises(ValueError):
                        min_total_addition_fixed_step(values, step)


class TrackerTests(unittest.TestCase):
    def test_small_story(self):
        tracker = AdditionCostTracker([3, 1, 2])
        self.assertEqual(tracker.cost(), 2)
        tracker.add(1, 2, 2)
        self.assertEqual(tracker.cost(), 0)
        tracker.add(0, 0, 4)  # [7, 3, 4]
        self.assertEqual(tracker.cost(), 4)
        tracker.add(0, 2, -100)
        self.assertEqual(tracker.cost(), 4)
        tracker.add(2, 2, -3)  # the last gap becomes -2
        self.assertEqual(tracker.cost(), 6)
        tracker.add(1, 1, 0)
        self.assertEqual(tracker.cost(), 6)

    def test_random_against_recomputation(self):
        rng = random.Random(5)
        for _ in range(60):
            n = rng.randint(1, 8)
            shadow = [rng.randint(-5, 5) for _ in range(n)]
            tracker = AdditionCostTracker(shadow)
            for _ in range(40):
                left = rng.randrange(n)
                right = rng.randrange(left, n)
                delta = rng.randint(-6, 6)
                tracker.add(left, right, delta)
                for i in range(left, right + 1):
                    shadow[i] += delta
                drops = sum(max(0, a - b) for a, b in zip(shadow, shadow[1:]))
                self.assertEqual(tracker.cost(), drops)

    def test_keeps_its_own_copy(self):
        values = [3, 1]
        tracker = AdditionCostTracker(values)
        values[1] = 100
        tracker.add(0, 0, 1)
        self.assertEqual(tracker.cost(), 3)

    def test_bad_updates_change_nothing(self):
        tracker = AdditionCostTracker([3, 1, 2])
        for update in (
            (-1, 1, 1), (0, 3, 1), (2, 1, 1), (3, 3, 1), (-2, -1, 1),
            (0.0, 1, 1), (0, True, 1), (0, 1, 1.5),
        ):
            with self.subTest(update=update):
                with self.assertRaises(ValueError):
                    tracker.add(*update)
                self.assertEqual(tracker.cost(), 2)

    def test_empty_array(self):
        tracker = AdditionCostTracker([])
        self.assertEqual(tracker.cost(), 0)
        with self.assertRaises(ValueError):
            tracker.add(0, 0, 1)


class ReviewTests(PlanMixin, unittest.TestCase):
    def test_each_drop_is_rounded_up_on_its_own(self):
        # Rounding the summed drops would give 5.
        self.assertEqual(min_total_addition_fixed_step([1, 0, 1, 0], 5), 10)

    def test_new_maximum_between_two_drops(self):
        values = [5, 0, 9, 3]
        plan = lowest_final_plan(values)
        self.assertEqual(self.apply(values, plan), [5, 5, 9, 9])
        self.assertEqual(sum(x for _, _, x in plan), 11)


if __name__ == "__main__":
    unittest.main()
