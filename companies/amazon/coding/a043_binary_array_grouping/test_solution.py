"""Tests for a043. Brute-force searches live in this file."""

import random
import unittest
from itertools import combinations, product

from solution import (
    min_any_distance_swaps,
    min_moves,
    min_moves_fixed_order,
    min_moves_to_gather_ones,
    move_plan,
    running_min_moves,
)

ALL_FUNCTIONS = (
    min_moves,
    lambda arr: min_moves_fixed_order(arr, 0),
    lambda arr: min_moves_fixed_order(arr, 1),
    move_plan,
    min_moves_to_gather_ones,
    running_min_moves,
    min_any_distance_swaps,
)


def changes(state):
    """Count the neighboring positions that hold different values."""
    return sum(a != b for a, b in zip(state, state[1:]))


def zeros_lead(state):
    return list(state) == sorted(state)


def ones_lead(state):
    return list(state) == sorted(state, reverse=True)


def is_grouped(state):
    return changes(state) <= 1


def ones_are_one_block(state):
    return changes((0,) + tuple(state) + (0,)) <= 2


def search(arr, is_goal, any_distance=False):
    """Breadth-first search over real arrays, one swap per step."""
    n = len(arr)
    if any_distance:
        pairs = list(combinations(range(n), 2))
    else:
        pairs = [(i, i + 1) for i in range(n - 1)]
    frontier = [tuple(arr)]
    seen = set(frontier)
    steps = 0
    while frontier:
        if any(is_goal(state) for state in frontier):
            return steps
        following = []
        for state in frontier:
            for i, j in pairs:
                changed = list(state)
                changed[i], changed[j] = changed[j], changed[i]
                changed = tuple(changed)
                if changed not in seen:
                    seen.add(changed)
                    following.append(changed)
        frontier = following
        steps += 1
    raise AssertionError("no goal state was reached")


def apply_plan(arr, plan):
    result = list(arr)
    for i in plan:
        if not 0 <= i < len(result) - 1:
            raise AssertionError(f"move {i} is outside the array")
        result[i], result[i + 1] = result[i + 1], result[i]
    return result


class TestExamples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_moves([0, 1, 0, 1]), 1)
        self.assertEqual(move_plan([0, 1, 0, 1]), [1])
        self.assertEqual(apply_plan([0, 1, 0, 1], [1]), [0, 0, 1, 1])

    def test_own_examples(self):
        cases = [
            ([0, 1, 0, 0], 1),
            ([1, 1, 0], 0),
            ([1, 0, 0, 1], 2),
            ([1, 0, 1, 0, 1], 3),
            ([1, 1, 1], 0),
        ]
        for arr, expected in cases:
            with self.subTest(arr=arr):
                self.assertEqual(min_moves(arr), expected)

    def test_variant_examples(self):
        self.assertEqual(min_moves_fixed_order([0, 1, 0, 0], 0), 2)
        self.assertEqual(min_moves_fixed_order([0, 1, 0, 0], 1), 1)
        self.assertEqual(min_moves_to_gather_ones([1, 0, 1, 0, 1]), 2)
        self.assertEqual(min_moves_to_gather_ones([0, 1, 1, 0]), 0)
        self.assertEqual(running_min_moves([0, 1, 0, 1]), [0, 0, 1, 1])
        self.assertEqual(min_any_distance_swaps([1, 0, 1, 0, 1]), 1)


class TestEdges(unittest.TestCase):
    def test_empty_single_and_uniform(self):
        for arr in ([], [0], [1], [0] * 6, [1] * 6):
            with self.subTest(arr=arr):
                self.assertEqual(min_moves(arr), 0)
                self.assertEqual(min_moves_fixed_order(arr, 0), 0)
                self.assertEqual(min_moves_fixed_order(arr, 1), 0)
                self.assertEqual(move_plan(arr), [])
                self.assertEqual(min_moves_to_gather_ones(arr), 0)
                self.assertEqual(running_min_moves(arr), [0] * len(arr))
                self.assertEqual(min_any_distance_swaps(arr), 0)

    def test_already_grouped(self):
        for zeros, ones in product(range(1, 6), repeat=2):
            for arr in ([0] * zeros + [1] * ones, [1] * ones + [0] * zeros):
                with self.subTest(arr=arr):
                    self.assertEqual(min_moves(arr), 0)
                    self.assertEqual(move_plan(arr), [])

    def test_plan_puts_zeros_first_on_a_tie(self):
        for arr in ([1, 0, 0, 1], [0, 1, 1, 0], [1, 0, 1, 0, 1]):
            with self.subTest(arr=arr):
                self.assertEqual(apply_plan(arr, move_plan(arr)), sorted(arr))

    def test_bad_values_raise(self):
        for function in ALL_FUNCTIONS:
            for arr in ([0, 2], [-1, 1], [0, 1, None], ["0", "1"], "01", [0.5]):
                with self.subTest(arr=arr):
                    with self.assertRaises(ValueError):
                        function(arr)

    def test_bad_first_raises(self):
        for first in (-1, 2, None, "0"):
            for arr in ([], [0, 1]):
                with self.subTest(first=first, arr=arr):
                    with self.assertRaises(ValueError):
                        min_moves_fixed_order(arr, first)

    def test_booleans_count_as_bits(self):
        self.assertEqual(min_moves([False, True, False, True]), 1)

    def test_input_is_not_changed(self):
        for function in ALL_FUNCTIONS:
            arr = [1, 0, 1, 1, 0]
            function(arr)
            self.assertEqual(arr, [1, 0, 1, 1, 0])


class TestAgainstSearch(unittest.TestCase):
    def check(self, arr):
        best = search(arr, is_grouped)
        self.assertEqual(min_moves(arr), best)
        self.assertEqual(min_moves_fixed_order(arr, 0), search(arr, zeros_lead))
        self.assertEqual(min_moves_fixed_order(arr, 1), search(arr, ones_lead))
        self.assertEqual(
            min_moves_to_gather_ones(arr), search(arr, ones_are_one_block)
        )
        plan = move_plan(arr)
        self.assertEqual(len(plan), best)
        self.assertTrue(is_grouped(apply_plan(arr, plan)))

    def test_every_array_up_to_length_eight(self):
        for n in range(9):
            for arr in product((0, 1), repeat=n):
                with self.subTest(arr=arr):
                    self.check(arr)

    def test_random_longer_arrays(self):
        rng = random.Random(43)
        for _ in range(60):
            arr = [rng.randint(0, 1) for _ in range(rng.randint(9, 11))]
            with self.subTest(arr=arr):
                self.check(arr)

    def test_any_distance_swaps(self):
        for n in range(8):
            for arr in product((0, 1), repeat=n):
                with self.subTest(arr=arr):
                    self.assertEqual(
                        min_any_distance_swaps(arr),
                        search(arr, is_grouped, any_distance=True),
                    )

    def test_running_answers_match_each_prefix(self):
        rng = random.Random(430)
        for _ in range(60):
            arr = [rng.randint(0, 1) for _ in range(rng.randint(1, 9))]
            with self.subTest(arr=arr):
                expected = [
                    search(arr[: i + 1], is_grouped) for i in range(len(arr))
                ]
                self.assertEqual(running_min_moves(arr), expected)


class TestLargeInputs(unittest.TestCase):
    def test_largest_answer_at_the_stated_length(self):
        arr = [0] * 25_000 + [1] * 50_000 + [0] * 25_000
        self.assertEqual(min_moves(arr), 1_250_000_000)
        self.assertEqual(running_min_moves(arr)[-1], 1_250_000_000)
        self.assertEqual(min_moves_to_gather_ones(arr), 0)
        self.assertEqual(min_any_distance_swaps(arr), 25_000)

    def test_reversed_halves(self):
        arr = [1] * 50_000 + [0] * 50_000
        self.assertEqual(min_moves(arr), 0)
        self.assertEqual(min_moves_fixed_order(arr, 0), 2_500_000_000)

    def test_alternating(self):
        # With 50,000 copies of (0, 1), copy j has j ones before its 0.
        arr = [0, 1] * 50_000
        self.assertEqual(min_moves(arr), 50_000 * 49_999 // 2)


class TestAdversarial(unittest.TestCase):
    def test_gathering_matches_the_median_distance_sum(self):
        # An independent formula: move each 1 toward the middle 1.
        rng = random.Random(4300)
        for _ in range(200):
            arr = [int(rng.random() < 0.3) for _ in range(rng.randint(0, 80))]
            spots = [i for i, value in enumerate(arr) if value]
            shifted = [spot - rank for rank, spot in enumerate(spots)]
            middle = shifted[len(shifted) // 2] if shifted else 0
            expected = sum(abs(spot - middle) for spot in shifted)
            self.assertEqual(min_moves_to_gather_ones(arr), expected, arr)

    def test_reversing_or_flipping_keeps_the_answer(self):
        rng = random.Random(4301)
        for _ in range(200):
            arr = [rng.randint(0, 1) for _ in range(rng.randint(1, 60))]
            flipped = [1 - value for value in arr]
            for function in (min_moves, min_any_distance_swaps):
                self.assertEqual(function(arr[::-1]), function(arr))
                self.assertEqual(function(flipped), function(arr))
            for first in (0, 1):
                self.assertEqual(
                    min_moves_fixed_order(flipped, 1 - first),
                    min_moves_fixed_order(arr, first),
                )

    def test_one_stray_value_at_the_last_position(self):
        self.assertEqual(min_moves([0] * 9 + [1, 0]), 1)
        self.assertEqual(min_moves([1] * 9 + [0, 1]), 1)
        self.assertEqual(min_any_distance_swaps([0, 0, 1, 1, 0]), 1)
        self.assertEqual(min_any_distance_swaps([1, 1, 0, 0, 1]), 1)
        self.assertEqual(move_plan([1, 1, 1, 0, 1]), [3])

    def test_bad_value_at_the_very_end_and_text_digits(self):
        for function in ALL_FUNCTIONS:
            for bad in (-1, 2, "\u0661", float("nan")):
                with self.assertRaises(ValueError):
                    function([0, 1, 0, bad])


if __name__ == "__main__":
    unittest.main()
