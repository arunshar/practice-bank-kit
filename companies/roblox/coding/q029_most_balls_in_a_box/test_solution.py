"""Tests for q029. Run with: practicebank test q029 --target solution"""

import random
import unittest
from collections import Counter

from solution import (
    count_balls,
    count_balls_in_base,
    count_balls_wide_range,
    fullest_box,
)

# (low, high, box number, ball count), as in question.md
EXAMPLES = [
    (1, 9, 1, 1),
    (1, 10, 1, 2),
    (8, 21, 2, 2),
    (0, 0, 0, 1),
    (777, 777, 21, 1),
    (99, 100, 1, 1),
    (1, 100, 9, 10),
    (95, 114, 2, 2),
    (1, 100000, 22, 6000),
]


def slow_counts(low, high, base=10):
    """Count every ball by splitting its number into digits."""
    counts = Counter()
    for ball in range(low, high + 1):
        total, rest = 0, ball
        while rest > 0:
            total += rest % base
            rest //= base
        counts[total] += 1
    return counts


def slow_best(low, high):
    counts = slow_counts(low, high)
    most = max(counts.values())
    return min(box for box in counts if counts[box] == most), most


class ExampleTests(unittest.TestCase):
    def test_count_balls(self):
        for low, high, _, count in EXAMPLES:
            with self.subTest(low=low, high=high):
                self.assertEqual(count_balls(low, high), count)

    def test_wide_range(self):
        for low, high, _, count in EXAMPLES:
            with self.subTest(low=low, high=high):
                self.assertEqual(count_balls_wide_range(low, high), count)

    def test_fullest_box_with_ties(self):
        for low, high, box, count in EXAMPLES:
            with self.subTest(low=low, high=high):
                self.assertEqual(fullest_box(low, high), (box, count))

    def test_base_examples(self):
        self.assertEqual(count_balls_in_base(1, 7, 2), 3)
        self.assertEqual(count_balls_in_base(1, 16, 16), 2)
        self.assertEqual(count_balls_in_base(1, 100, 10), 10)


class EdgeTests(unittest.TestCase):
    def test_every_small_range(self):
        for low in range(0, 125):
            for high in range(low, 125):
                box, most = slow_best(low, high)
                self.assertEqual(count_balls(low, high), most)
                self.assertEqual(fullest_box(low, high), (box, most))
                self.assertEqual(count_balls_wide_range(low, high), most)

    def test_ranges_around_powers_of_ten(self):
        for power in (100, 1000, 10000, 10**9):
            for low in range(power - 12, power + 2):
                for high in range(power - 2, power + 13):
                    if low <= high:
                        box, most = slow_best(low, high)
                        self.assertEqual(count_balls(low, high), most)
                        self.assertEqual(fullest_box(low, high), (box, most))
                        self.assertEqual(count_balls_wide_range(low, high), most)

    def test_bad_input(self):
        bad = [(-1, 5), (-5, -1), (6, 5), (1.0, 5), (1, "5"), (None, 5), (True, 5), (0, False)]
        for function in (count_balls, fullest_box, count_balls_wide_range):
            for low, high in bad:
                with self.subTest(function=function.__name__, low=low, high=high):
                    with self.assertRaises(ValueError):
                        function(low, high)

    def test_non_ascii_digits_are_rejected(self):
        for function in (count_balls, fullest_box, count_balls_wide_range):
            with self.assertRaises(ValueError):
                function("\u0661", "\u0669")

    def test_base_larger_than_every_ball(self):
        # Every ball is then one digit, so no two balls share a box.
        self.assertEqual(count_balls_in_base(0, 99, 100), 1)
        self.assertEqual(count_balls_in_base(0, 100, 100), 2)

    def test_bad_base(self):
        for base in (1, 0, -10, 2.0, "10", True, None):
            with self.subTest(base=base):
                with self.assertRaises(ValueError):
                    count_balls_in_base(1, 5, base)
        with self.assertRaises(ValueError):
            count_balls_in_base(6, 5, 10)
        with self.assertRaises(ValueError):
            count_balls_in_base(-1, 5, 2)


class RandomTests(unittest.TestCase):
    def test_against_slow_count(self):
        rng = random.Random(1742)
        for _ in range(300):
            low = rng.randrange(0, 10 ** rng.randint(1, 12))
            high = low + rng.randrange(0, 1500)
            box, most = slow_best(low, high)
            self.assertEqual(count_balls(low, high), most)
            self.assertEqual(fullest_box(low, high), (box, most))
            self.assertEqual(count_balls_wide_range(low, high), most)

    def test_bases_against_slow_count(self):
        rng = random.Random(29)
        for _ in range(300):
            base = rng.randint(2, 20)
            low = rng.randrange(0, 5000)
            high = low + rng.randrange(0, 800)
            expected = max(slow_counts(low, high, base).values())
            self.assertEqual(count_balls_in_base(low, high, base), expected)


class LargeTests(unittest.TestCase):
    def test_full_blocks_of_digits(self):
        # Balls 0 to 10**k - 1 are all strings of k digits, so repeated
        # addition of one free digit gives the expected box sizes.
        sizes = {0: 1}
        for digits in range(1, 41):
            grown = Counter()
            for total, ways in sizes.items():
                for digit in range(10):
                    grown[total + digit] += ways
            sizes = grown
            self.assertEqual(
                count_balls_wide_range(0, 10**digits - 1), max(sizes.values())
            )

    def test_wide_range_that_starts_near_a_power_of_ten(self):
        # The start is not 0, so the lower count must really be subtracted.
        for low in (99_999, 100_000, 100_001):
            for high in (199_999, 200_000):
                self.assertEqual(
                    count_balls_wide_range(low, high), slow_best(low, high)[1]
                )

    def test_huge_numbers_in_a_short_range(self):
        # Both ends lie far above 10**18, and only 41 balls exist.
        start = 987654321 * 10**30 + 999985
        self.assertEqual(
            count_balls_wide_range(start, start + 40), slow_best(start, start + 40)[1]
        )

    def test_number_past_the_text_limit(self):
        # Python refuses to turn an integer of this size into text by default.
        ball = 10**5000
        self.assertEqual(count_balls(ball, ball + 10), 2)
        self.assertEqual(fullest_box(ball, ball + 10), (2, 2))


if __name__ == "__main__":
    unittest.main()
