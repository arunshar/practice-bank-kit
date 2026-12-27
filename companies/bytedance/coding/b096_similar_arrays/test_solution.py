"""Tests for b096. The oracles below use breadth-first search over states."""

import random
import unittest
from typing import List, Optional, Sequence, Tuple

from solution import (
    can_be_similar,
    min_operations,
    min_operations_counting,
    min_operations_fixed_positions,
    min_operations_or_minus_one,
    min_operations_with_step,
    min_single_moves,
    operation_plan,
)

EXAMPLES = [
    ([3, 10, 7, 4], [8, 5, 6, 5], 2),
    ([1, 4, 6], [2, 3, 6], 1),
    ([1, 1, 9, 20], [20, 5, 1, 5], 2),
    ([1, 4], [3, 2], 1),
    ([5, 5, 8], [8, 5, 5], 0),
    ([7], [7], 0),
]


def brute_force(nums: Sequence[int], target: Sequence[int], step: int,
                ordered: bool = False, single: bool = False) -> Optional[int]:
    """Shortest path over whole lists, or None when target is unreachable.

    Values stay inside a window padded by two steps on both sides, which keeps
    the search finite. ordered=True needs equal positions. single=True changes
    one element per operation.
    """
    def canon(state: Sequence[int]) -> Tuple[int, ...]:
        return tuple(state) if ordered else tuple(sorted(state))

    start, goal = canon(nums), canon(target)
    if start == goal:
        return 0
    if len(start) != len(goal) or not start:
        return None
    low = min(start + goal) - 2 * step
    high = max(start + goal) + 2 * step
    n = len(start)
    if single:
        changes = [((i, delta),) for i in range(n) for delta in (step, -step)]
    else:
        changes = [((i, step), (j, -step)) for i in range(n) for j in range(n) if i != j]
    seen, frontier, depth = {start}, [start], 0
    while frontier:
        depth += 1
        following = []
        for state in frontier:
            for change in changes:
                values = list(state)
                for index, delta in change:
                    values[index] += delta
                if min(values) < low or max(values) > high:
                    continue
                key = canon(values)
                if key == goal:
                    return depth
                if key not in seen:
                    seen.add(key)
                    following.append(key)
        frontier = following
    return None


def scramble(rng: random.Random, nums: List[int], step: int, operations: int) -> List[int]:
    """Build a reachable target with random operations and a shuffle."""
    result = list(nums)
    if len(result) >= 2:
        for _ in range(operations):
            i, j = rng.sample(range(len(result)), 2)
            result[i] += step
            result[j] -= step
    rng.shuffle(result)
    return result


class PlanChecks(unittest.TestCase):
    def assert_plan_works(self, nums, target, step, expected):
        plan = operation_plan(nums, target, step)
        values = list(nums)
        low, high = min(nums + target, default=0), max(nums + target, default=0)
        for up, down, times in plan:
            self.assertIn(up, range(len(nums)))
            self.assertIn(down, range(len(nums)))
            self.assertNotEqual(up, down)
            self.assertGreaterEqual(times, 1)
            values[up] += times * step
            values[down] -= times * step
            self.assertLessEqual(values[up], high)
            self.assertGreaterEqual(values[down], low)
        self.assertEqual(sorted(values), sorted(target))
        self.assertEqual(sum(times for _, _, times in plan), expected)
        self.assertLessEqual(len(plan), max(0, len(nums) - 1))


class TestBase(PlanChecks):
    def test_examples(self):
        for nums, target, expected in EXAMPLES:
            with self.subTest(nums=nums, target=target):
                self.assertEqual(min_operations(nums, target), expected)
                self.assertEqual(min_operations_counting(nums, target), expected)
                self.assertEqual(min_operations_or_minus_one(nums, target), expected)
                self.assertEqual(brute_force(nums, target, 2), expected)
                self.assert_plan_works(nums, target, 2, expected)

    def test_empty_lists(self):
        self.assertEqual(min_operations([], []), 0)
        self.assertEqual(min_operations_counting([], []), 0)
        self.assertEqual(operation_plan([], []), [])
        self.assertEqual(min_operations_fixed_positions([], []), 0)
        self.assertEqual(min_single_moves([], []), 0)
        self.assertTrue(can_be_similar([], []))

    def test_equal_values_are_matched_in_index_order(self):
        # Index 0 keeps the value 1, so index 1 is the one that goes up.
        self.assertEqual(operation_plan([1, 1, 9, 20], [20, 5, 1, 5]), [(1, 2, 2)])

    def test_zero_and_negative_values(self):
        self.assertEqual(min_operations([-3, 3], [-1, 1]), 1)
        self.assertEqual(min_operations_counting([-3, 3], [-1, 1]), 1)
        self.assertEqual(min_operations([-2, 0, 2], [0, 0, 0]), 1)

    def test_inputs_are_not_modified(self):
        nums, target = [3, 10, 7, 4], [8, 5, 6, 5]
        min_operations(nums, target)
        operation_plan(nums, target)
        min_operations_counting(nums, target)
        min_single_moves(nums, target)
        self.assertEqual((nums, target), ([3, 10, 7, 4], [8, 5, 6, 5]))

    def test_large_input_and_large_answer(self):
        half = 50_000
        nums = [2] * half + [1_000_000] * half
        target = [500_000] * half + [500_002] * half
        expected = half * (500_000 - 2) // 2
        self.assertGreater(expected, 2 ** 31)
        self.assertEqual(min_operations(nums, target), expected)
        self.assertEqual(min_operations_counting(nums, target), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(96)
        for _ in range(250):
            nums = [rng.randint(1, 9) for _ in range(rng.randint(1, 4))]
            target = scramble(rng, nums, 2, rng.randint(0, 4))
            expected = brute_force(nums, target, 2)
            with self.subTest(nums=nums, target=target):
                self.assertEqual(min_operations(nums, target), expected)
                self.assertEqual(min_operations_counting(nums, target), expected)
                self.assert_plan_works(nums, target, 2, expected)

    def test_adversarial_balance_across_parities(self):
        # All increases are even values and all decreases are odd values.
        nums, target = [0, 0, 0, 9, 9], [2, 2, 2, 5, 7]
        self.assertEqual(min_operations(nums, target), 3)
        self.assertEqual(min_operations_counting(nums, target), 3)
        self.assertEqual(brute_force(nums, target, 2), 3)
        self.assert_plan_works(nums, target, 2, 3)

    def test_adversarial_plan_of_full_length(self):
        # One index must feed all the others, so the plan needs n - 1 entries.
        nums, target = [0, 0, 0, 0], [2, 2, 2, -6]
        self.assert_plan_works(nums, target, 2, 3)
        self.assertEqual(len(operation_plan(nums, target)), 3)

    def test_adversarial_values_beyond_64_bits(self):
        big = 2 ** 80
        self.assertEqual(min_operations([-big, big], [0, 0]), big // 2)
        self.assertEqual(operation_plan([-big, big], [0, 0]), [(0, 1, big // 2)])


class TestStep(PlanChecks):
    def test_examples(self):
        self.assertEqual(min_operations_with_step([1, 7, 5], [4, 4, 5], 3), 1)
        self.assertEqual(min_operations_with_step([1, 5], [3, 3], 1), 2)
        # The step is larger than the whole value range.
        self.assertEqual(min_operations_counting([1, 2], [2, 1], 10), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(961)
        for _ in range(250):
            step = rng.randint(1, 4)
            nums = [rng.randint(-4, 6) for _ in range(rng.randint(1, 4))]
            target = scramble(rng, nums, step, rng.randint(0, 4))
            expected = brute_force(nums, target, step)
            with self.subTest(nums=nums, target=target, step=step):
                self.assertEqual(min_operations_with_step(nums, target, step), expected)
                self.assertEqual(min_operations_counting(nums, target, step), expected)
                self.assert_plan_works(nums, target, step, expected)

    def test_sorting_and_counting_agree_on_larger_lists(self):
        rng = random.Random(962)
        for _ in range(60):
            step = rng.randint(1, 7)
            nums = [rng.randint(-200, 200) for _ in range(rng.randint(2, 80))]
            target = scramble(rng, nums, step, 300)
            expected = min_operations_with_step(nums, target, step)
            self.assertEqual(min_operations_counting(nums, target, step), expected)
            self.assert_plan_works(nums, target, step, expected)


class TestNoSolution(unittest.TestCase):
    CASES = [
        ([1, 3], [2, 2]),        # equal sums, different parities
        ([1, 3], [1, 5]),        # equal parities, different sums
        ([1, 1], [2]),           # different lengths, equal sums
        ([4], [6]),              # one element has no partner
        ([], [0]),               # different lengths, equal sums
    ]

    def test_every_function_reports_it(self):
        for nums, target in self.CASES:
            with self.subTest(nums=nums, target=target):
                self.assertFalse(can_be_similar(nums, target))
                self.assertEqual(min_operations_or_minus_one(nums, target), -1)
                for function in (min_operations, operation_plan, min_operations_counting,
                                 min_operations_fixed_positions):
                    with self.assertRaises(ValueError):
                        function(nums, target)

    def test_random_feasibility_against_brute_force(self):
        rng = random.Random(963)
        seen = set()
        for _ in range(250):
            step = rng.randint(1, 3)
            n = rng.randint(1, 3)
            nums = [rng.randint(1, 5) for _ in range(n)]
            target = [rng.randint(1, 5) for _ in range(n)]
            expected = brute_force(nums, target, step)
            seen.add(expected is None)
            with self.subTest(nums=nums, target=target, step=step):
                self.assertEqual(can_be_similar(nums, target, step), expected is not None)
                self.assertEqual(min_operations_or_minus_one(nums, target, step),
                                 -1 if expected is None else expected)
        self.assertEqual(seen, {True, False})


class TestInvalidInput(unittest.TestCase):
    def test_bad_step(self):
        functions = (can_be_similar, min_operations_with_step, min_operations_or_minus_one,
                     operation_plan, min_operations_counting,
                     min_operations_fixed_positions, min_single_moves)
        for function in functions:
            for step in (0, -2, 1.5, True):
                with self.subTest(function=function.__name__, step=step):
                    with self.assertRaises(ValueError):
                        function([1, 3], [3, 1], step)

    def test_values_that_are_not_integers(self):
        # The last string is a digit that is not ASCII.
        for bad in (1.0, "1", None, True, "\u0663"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations([bad, 3], [3, 1])
                with self.assertRaises(ValueError):
                    min_operations_or_minus_one([1, 3], [3, bad])
                with self.assertRaises(ValueError):
                    min_single_moves([bad, 3], [3, 1])
                with self.assertRaises(ValueError):
                    min_operations_fixed_positions([bad, 3], [3, 1])


class TestFixedPositions(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_operations_fixed_positions([1, 5], [5, 1]), 2)
        self.assertEqual(min_operations([1, 5], [5, 1]), 0)

    def test_same_values_at_unreachable_positions(self):
        with self.assertRaises(ValueError):
            min_operations_fixed_positions([1, 2], [2, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(964)
        for _ in range(150):
            step = rng.randint(1, 3)
            nums = [rng.randint(1, 6) for _ in range(rng.randint(1, 3))]
            target = scramble(rng, nums, step, rng.randint(0, 3))
            expected = brute_force(nums, target, step, ordered=True)
            with self.subTest(nums=nums, target=target, step=step):
                if expected is None:
                    with self.assertRaises(ValueError):
                        min_operations_fixed_positions(nums, target, step)
                else:
                    self.assertEqual(min_operations_fixed_positions(nums, target, step), expected)


class TestSingleMoves(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_single_moves([1, 2], [5, 2]), 2)
        self.assertEqual(min_single_moves([4], [6]), 1)
        self.assertEqual(min_single_moves([1, 4, 6], [2, 3, 6]), 2)

    def test_no_solution(self):
        for nums, target in (([1], [2]), ([1, 3], [1]), ([], [1])):
            with self.assertRaises(ValueError):
                min_single_moves(nums, target)

    def test_random_against_brute_force(self):
        rng = random.Random(965)
        for _ in range(150):
            step = rng.randint(1, 3)
            n = rng.randint(1, 3)
            nums = [rng.randint(1, 6) for _ in range(n)]
            target = [rng.randint(1, 6) for _ in range(n)]
            expected = brute_force(nums, target, step, single=True)
            with self.subTest(nums=nums, target=target, step=step):
                if expected is None:
                    with self.assertRaises(ValueError):
                        min_single_moves(nums, target, step)
                else:
                    self.assertEqual(min_single_moves(nums, target, step), expected)


if __name__ == "__main__":
    unittest.main()
