"""Tests for the visible people in a queue problem."""

import itertools
import random
import unittest

from solution import (
    GrowingQueue,
    can_see_pairs,
    visible_counts,
    visible_counts_both_sides,
    visible_counts_with_ties,
)

SOURCE_1 = [10, 6, 8, 5, 11, 9]
SOURCE_2 = [5, 1, 2, 3, 10]


def brute_sees(heights, i, j):
    """Apply the visibility rule word for word."""
    low, high = min(i, j), max(i, j)
    return all(
        heights[k] < heights[low] and heights[k] < heights[high]
        for k in range(low + 1, high)
    )


def brute_behind(heights):
    n = len(heights)
    return [sum(brute_sees(heights, i, j) for j in range(i + 1, n)) for i in range(n)]


def brute_both(heights):
    n = len(heights)
    return [
        sum(brute_sees(heights, i, j) for j in range(n) if j != i) for i in range(n)
    ]


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(visible_counts(SOURCE_1), [3, 1, 2, 1, 1, 0])
        self.assertEqual(visible_counts(SOURCE_2), [4, 1, 1, 1, 0])

    def test_bank_examples(self):
        self.assertEqual(visible_counts([1, 2, 3, 4]), [1, 1, 1, 0])
        self.assertEqual(visible_counts([4, 3, 2, 1]), [1, 1, 1, 0])
        self.assertEqual(visible_counts([2, 5, 1, 6, 3, 4]), [1, 2, 1, 2, 1, 0])
        self.assertEqual(visible_counts([7]), [0])

    def test_empty_and_two_people(self):
        self.assertEqual(visible_counts([]), [])
        self.assertEqual(visible_counts([1, 2]), [1, 0])
        self.assertEqual(visible_counts([2, 1]), [1, 0])

    def test_repeated_height_is_rejected(self):
        for heights in ([4, 4], [4, 1, 4]):
            with self.assertRaises(ValueError):
                visible_counts(heights)

    def test_input_is_not_changed(self):
        heights = list(SOURCE_1)
        visible_counts(heights)
        self.assertEqual(heights, SOURCE_1)

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(600):
            heights = rng.sample(range(1, 40), rng.randint(0, 12))
            self.assertEqual(visible_counts(heights), brute_behind(heights), heights)

    def test_sum_bound(self):
        rng = random.Random(1944)
        for _ in range(300):
            n = rng.randint(2, 12)
            heights = rng.sample(range(1, 40), n)
            self.assertLessEqual(sum(visible_counts(heights)), 2 * n - 3)
        # A tall person at each end reaches the bound.
        self.assertEqual(sum(visible_counts([5, 1, 2, 3, 6])), 2 * 5 - 3)

    def test_large_lines(self):
        n = 200_000
        flat = [1] * (n - 1) + [0]
        self.assertEqual(visible_counts(list(range(1, n + 1))), flat)
        self.assertEqual(visible_counts(list(range(n, 0, -1))), flat)
        tall_first = visible_counts([n + 1] + list(range(1, n)))
        self.assertEqual(tall_first[0], n - 1)


class InvalidHeightTests(unittest.TestCase):
    def test_invalid_heights(self):
        for bad in (0, -3, 2.0, "4", None, True):
            for function in (
                visible_counts,
                visible_counts_with_ties,
                visible_counts_both_sides,
            ):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([5, bad, 6])
            with self.assertRaises(ValueError):
                can_see_pairs([5, bad, 6], [])


class TieTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(visible_counts_with_ties([3, 1, 1, 5]), [2, 1, 1, 0])
        self.assertEqual(visible_counts_with_ties([5, 5, 5]), [1, 1, 0])

    def test_equal_people_around_a_shorter_one(self):
        self.assertEqual(visible_counts_with_ties([4, 2, 4, 6]), [2, 1, 1, 0])

    def test_distinct_heights_match_the_base_task(self):
        self.assertEqual(visible_counts_with_ties(SOURCE_1), [3, 1, 2, 1, 1, 0])
        self.assertEqual(visible_counts_with_ties([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(800):
            heights = [rng.randint(1, 5) for _ in range(rng.randint(0, 11))]
            self.assertEqual(
                visible_counts_with_ties(heights), brute_behind(heights), heights
            )


class BothSidesTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(visible_counts_both_sides(SOURCE_1), [3, 2, 4, 2, 4, 1])
        self.assertEqual(visible_counts_both_sides([5, 5, 5]), [1, 2, 1])
        self.assertEqual(visible_counts_both_sides([7]), [0])
        self.assertEqual(visible_counts_both_sides([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(500):
            heights = [rng.randint(1, 6) for _ in range(rng.randint(0, 10))]
            self.assertEqual(
                visible_counts_both_sides(heights), brute_both(heights), heights
            )


class GrowingQueueTests(unittest.TestCase):
    def test_source_example_step_by_step(self):
        line = GrowingQueue()
        self.assertEqual(line.counts(), [])
        self.assertEqual([line.join(h) for h in SOURCE_1], [0, 1, 2, 1, 3, 1])
        self.assertEqual(line.counts(), [3, 1, 2, 1, 1, 0])

    def test_invalid_join_changes_nothing(self):
        line = GrowingQueue()
        line.join(2)
        for bad in (0, -1, 1.5, "3", None, True):
            with self.assertRaises(ValueError):
                line.join(bad)
        self.assertEqual(line.counts(), [0])
        self.assertEqual(line.join(1), 1)
        self.assertEqual(line.counts(), [1, 0])

    def test_returned_list_is_separate(self):
        line = GrowingQueue()
        line.join(3)
        line.counts().append(99)
        line.counts()[0] = 99
        self.assertEqual(line.counts(), [0])

    def test_two_lines_are_independent(self):
        first, second = GrowingQueue(), GrowingQueue()
        first.join(3)
        self.assertEqual(second.join(4), 0)
        self.assertEqual(second.counts(), [0])

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(200):
            line = GrowingQueue()
            heights = []
            for _ in range(rng.randint(1, 10)):
                heights.append(rng.randint(1, 5))
                last = len(heights) - 1
                viewers = sum(brute_sees(heights, i, last) for i in range(last))
                self.assertEqual(line.join(heights[-1]), viewers, heights)
                self.assertEqual(line.counts(), brute_behind(heights), heights)


class ExhaustiveTests(unittest.TestCase):
    """Cover every order of short lines, so no blocking pattern is missed."""

    def test_every_order_of_distinct_heights(self):
        for n in range(8):
            for heights in itertools.permutations(range(1, n + 1)):
                self.assertEqual(visible_counts(heights), brute_behind(heights), heights)

    def test_every_short_line_with_repeats(self):
        for n in range(1, 7):
            pairs = [(i, j) for i in range(n) for j in range(n) if i != j]
            for heights in itertools.product((1, 2, 3), repeat=n):
                expected = brute_behind(heights)
                self.assertEqual(visible_counts_with_ties(heights), expected, heights)
                self.assertEqual(
                    visible_counts_both_sides(heights), brute_both(heights), heights
                )
                line = GrowingQueue()
                for height in heights:
                    line.join(height)
                self.assertEqual(line.counts(), expected, heights)
                self.assertEqual(
                    can_see_pairs(heights, pairs),
                    [brute_sees(heights, i, j) for i, j in pairs],
                    heights,
                )

    def test_long_alternating_line(self):
        # Low heights fall from the front and high heights rise from the front.
        half = 50_000
        heights = []
        for k in range(half):
            heights += [half - k, half + 1 + k]
        # Each low person sees one neighbor. Each high person sees two people.
        expected = [1, 2] * (half - 1) + [1, 0]
        self.assertEqual(visible_counts(heights), expected)


class PairTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            can_see_pairs(SOURCE_1, [(0, 2), (0, 3), (4, 0)]), [True, False, True]
        )
        self.assertEqual(can_see_pairs(SOURCE_1, []), [])
        self.assertEqual(can_see_pairs([], []), [])

    def test_invalid_pairs(self):
        for pair in ((-1, 0), (0, -1), (0, 3), (3, 0), (1, 1), (0, 1.0), (True, 0)):
            with self.subTest(pair=pair):
                with self.assertRaises(ValueError):
                    can_see_pairs([1, 2, 3], [pair])
        with self.assertRaises(ValueError):
            can_see_pairs([], [(0, 1)])

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(300):
            n = rng.randint(2, 10)
            heights = [rng.randint(1, 5) for _ in range(n)]
            pairs = [(i, j) for i in range(n) for j in range(n) if i != j]
            expected = [brute_sees(heights, i, j) for i, j in pairs]
            self.assertEqual(can_see_pairs(heights, pairs), expected, heights)


if __name__ == "__main__":
    unittest.main()
