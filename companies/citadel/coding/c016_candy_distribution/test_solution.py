"""Tests for c016. Every expected value comes from the question or a brute force."""

import random
import tracemalloc
import unittest
from itertools import product

from solution import (
    candy_assignment,
    min_candies,
    min_candies_circle,
    min_candies_equal_match,
    min_candies_from_text,
    min_candies_stream,
)

EXAMPLES = [
    ([1, 0, 2], 5, [2, 1, 2]),
    ([1, 2, 2], 4, [1, 2, 1]),
    ([7], 1, [1]),
    ([4, 4, 4, 4], 4, [1, 1, 1, 1]),
    ([1, 3, 4, 5, 2], 11, [1, 2, 3, 4, 1]),
    ([1, 2, 5, 4, 3, 2, 1], 18, [1, 2, 5, 4, 3, 2, 1]),
]


def row_pairs(n):
    return [(i, i + 1) for i in range(n - 1)]


def circle_pairs(n):
    return row_pairs(n) + ([(n - 1, 0)] if n > 1 else [])


def is_valid(ratings, candies, pairs, equal_match=False):
    if any(c < 1 for c in candies):
        return False
    for a, b in pairs:
        if ratings[a] > ratings[b] and candies[a] <= candies[b]:
            return False
        if ratings[a] < ratings[b] and candies[a] >= candies[b]:
            return False
        if equal_match and ratings[a] == ratings[b] and candies[a] != candies[b]:
            return False
    return True


def brute_force(ratings, pairs, equal_match=False):
    """Try every assignment with 1 to n candies. Return the best total and all winners.

    Replacing amounts by their ranks 1, 2, 3, ... keeps every rule and never adds
    candies, so amounts above n are not needed.
    """
    n = len(ratings)
    best, winners = None, []
    for candies in product(range(1, n + 1), repeat=n):
        total = sum(candies)
        if best is not None and total > best:
            continue
        if is_valid(ratings, candies, pairs, equal_match):
            if best is None or total < best:
                best, winners = total, []
            winners.append(list(candies))
    return best, winners


def slow_repair(ratings, pairs, equal_match=False):
    """Start at 1 each and raise any child that breaks a rule until none does."""
    candies = [1] * len(ratings)
    changed = True
    while changed:
        changed = False
        for a, b in pairs + [(b, a) for a, b in pairs]:
            need = 1
            if ratings[a] > ratings[b]:
                need = candies[b] + 1
            elif equal_match and ratings[a] == ratings[b]:
                need = candies[b]
            if candies[a] < need:
                candies[a] = need
                changed = True
    return sum(candies)


class ExampleTests(unittest.TestCase):
    def test_totals(self):
        for ratings, total, _ in EXAMPLES:
            with self.subTest(ratings=ratings):
                self.assertEqual(min_candies(ratings), total)
                self.assertEqual(min_candies_stream(ratings), total)

    def test_assignments(self):
        for ratings, _, candies in EXAMPLES:
            with self.subTest(ratings=ratings):
                self.assertEqual(candy_assignment(ratings), candies)

    def test_text(self):
        for ratings, total, _ in EXAMPLES:
            text = f"{len(ratings)}\n{' '.join(map(str, ratings))}\n"
            with self.subTest(text=text):
                self.assertEqual(min_candies_from_text(text), total)


class RowTests(unittest.TestCase):
    def test_rising_and_falling(self):
        self.assertEqual(candy_assignment([1, 2, 3, 4]), [1, 2, 3, 4])
        self.assertEqual(candy_assignment([4, 3, 2, 1]), [4, 3, 2, 1])

    def test_peak_with_longer_left_equal_and_longer_right_side(self):
        self.assertEqual(candy_assignment([1, 2, 3, 0]), [1, 2, 3, 1])
        self.assertEqual(candy_assignment([1, 2, 3, 2, 1]), [1, 2, 3, 2, 1])
        self.assertEqual(candy_assignment([2, 3, 2, 1, 0]), [1, 4, 3, 2, 1])

    def test_valley(self):
        self.assertEqual(candy_assignment([3, 2, 1, 2, 3]), [3, 2, 1, 2, 3])

    def test_equal_ratings_cut_the_row(self):
        self.assertEqual(candy_assignment([1, 2, 3, 3, 2, 1]), [1, 2, 3, 3, 2, 1])
        self.assertEqual(candy_assignment([1, 2, 2, 3]), [1, 2, 1, 2])
        self.assertEqual(candy_assignment([3, 2, 2, 1]), [2, 1, 2, 1])

    def test_negative_and_huge_ratings(self):
        self.assertEqual(candy_assignment([-1, -5, 10**30]), [2, 1, 2])

    def test_tuple_input_and_unchanged_list(self):
        self.assertEqual(min_candies((1, 0, 2)), 5)
        ratings = [3, 1, 2, 2, 0]
        for function in (
            min_candies,
            candy_assignment,
            min_candies_stream,
            min_candies_circle,
            min_candies_equal_match,
        ):
            function(ratings)
            self.assertEqual(ratings, [3, 1, 2, 2, 0])

    def test_every_short_row_and_the_winner_is_unique(self):
        for n in range(1, 5):
            for ratings in product(range(n), repeat=n):
                ratings = list(ratings)
                best, winners = brute_force(ratings, row_pairs(n))
                with self.subTest(ratings=ratings):
                    self.assertEqual(min_candies(ratings), best)
                    self.assertEqual(min_candies_stream(ratings), best)
                    self.assertEqual(winners, [candy_assignment(ratings)])

    def test_random_rows(self):
        rng = random.Random(16)
        for _ in range(1500):
            n = rng.randint(1, 30)
            ratings = [rng.randint(0, rng.choice([2, 6, 50])) for _ in range(n)]
            expected = slow_repair(ratings, row_pairs(n))
            with self.subTest(ratings=ratings):
                self.assertEqual(min_candies(ratings), expected)
                self.assertEqual(min_candies_stream(ratings), expected)
                candies = candy_assignment(ratings)
                self.assertTrue(is_valid(ratings, candies, row_pairs(n)))
                self.assertEqual(sum(candies), expected)

    def test_large_rows(self):
        n = 100_000
        rising = list(range(n))
        self.assertEqual(min_candies(rising), n * (n + 1) // 2)
        self.assertEqual(min_candies(rising[::-1]), n * (n + 1) // 2)
        self.assertEqual(min_candies([5] * n), n)
        self.assertEqual(min_candies([0, 20_000] * (n // 2)), 3 * n // 2)


class TextTests(unittest.TestCase):
    def test_spacing_and_minus_sign(self):
        self.assertEqual(min_candies_from_text("3 1 0\n\n 2"), 5)
        self.assertEqual(min_candies_from_text("2\n-1 -2\n"), 3)

    def test_bad_text(self):
        bad = [
            "", "  \n", "0", "0\n", "-1\n5", "2\n1", "2\n1 2 3", "1\nx", "1\n1.0",
            "1\n+5", "1\n-", "1\n--5", "1\n1_0", "1\n\u0663", "\u0661\n5", "1\n\u00b2",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                min_candies_from_text(text)


class ValidationTests(unittest.TestCase):
    def test_empty_and_wrong_types(self):
        for function in (
            min_candies,
            candy_assignment,
            min_candies_stream,
            min_candies_circle,
            min_candies_equal_match,
        ):
            for bad in ([], [True], [1, False], [1.0], [1, 2.5], ["1"], [1, None]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)


class StreamTests(unittest.TestCase):
    def test_reads_a_generator(self):
        self.assertEqual(min_candies_stream(r for r in [1, 0, 2]), 5)
        with self.assertRaises(ValueError):
            min_candies_stream(iter(()))

    def test_every_prefix_of_a_mixed_row(self):
        # Plateaus, a long fall after a short rise, and a fall right after a tie.
        ratings = [1, 2, 2, 1, 0, 5, 6, 4, 3, 2, 1, 1, 0, -1, -1, 7, 7, 8, 2]
        for end in range(1, len(ratings) + 1):
            prefix = ratings[:end]
            with self.subTest(prefix=prefix):
                self.assertEqual(
                    min_candies_stream(iter(prefix)), slow_repair(prefix, row_pairs(end))
                )

    def test_memory_does_not_grow(self):
        n = 100_000
        tracemalloc.start()
        try:
            total = min_candies_stream(i % 1000 for i in range(n))
            _, peak_bytes = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(total, (n // 1000) * (1000 * 1001 // 2))
        self.assertLess(peak_bytes, 100_000)  # A list of n items needs 800,000.


class CircleTests(unittest.TestCase):
    def test_small_circles(self):
        self.assertEqual(min_candies_circle([9]), 1)
        self.assertEqual(min_candies_circle([1, 2]), 3)
        self.assertEqual(min_candies_circle([2, 2]), 2)

    def test_the_closing_pair_matters(self):
        # The row 1 2 2 costs 4. In the circle the last 2 also beats the first 1.
        self.assertEqual(min_candies_circle([1, 2, 2]), 5)
        self.assertEqual(min_candies_circle([5, 5, 5]), 3)
        self.assertEqual(min_candies_circle([3, 1, 2]), 6)

    def test_the_starting_child_does_not_matter(self):
        # Several lowest children, negative ratings and a tie across the seam.
        ratings = [-1, -3, 0, 4, 2, 2, -3, -3, 5, 4, 3, -1]
        expected = slow_repair(ratings, circle_pairs(len(ratings)))
        for shift in range(len(ratings)):
            turned = ratings[shift:] + ratings[:shift]
            with self.subTest(shift=shift):
                self.assertEqual(min_candies_circle(turned), expected)
                self.assertEqual(min_candies_circle(turned[::-1]), expected)

    def test_every_short_circle(self):
        for n in range(1, 5):
            for ratings in product(range(n), repeat=n):
                best, _ = brute_force(ratings, circle_pairs(n))
                with self.subTest(ratings=ratings):
                    self.assertEqual(min_candies_circle(list(ratings)), best)

    def test_random_circles(self):
        rng = random.Random(161)
        for _ in range(800):
            n = rng.randint(1, 25)
            ratings = [rng.randint(0, rng.choice([2, 6, 50])) for _ in range(n)]
            with self.subTest(ratings=ratings):
                self.assertEqual(
                    min_candies_circle(ratings), slow_repair(ratings, circle_pairs(n))
                )


class EqualMatchTests(unittest.TestCase):
    def test_small_rows(self):
        self.assertEqual(min_candies_equal_match([1, 2, 2]), 5)
        self.assertEqual(min_candies_equal_match([4, 4, 4]), 3)
        self.assertEqual(min_candies_equal_match([1, 2, 2, 3]), 8)
        self.assertEqual(min_candies_equal_match([2, 1, 2]), 5)

    def test_every_short_row(self):
        for n in range(1, 5):
            for ratings in product(range(n), repeat=n):
                best, _ = brute_force(ratings, row_pairs(n), equal_match=True)
                with self.subTest(ratings=ratings):
                    self.assertEqual(min_candies_equal_match(list(ratings)), best)

    def test_random_rows(self):
        rng = random.Random(162)
        for _ in range(800):
            n = rng.randint(1, 25)
            ratings = [rng.randint(0, rng.choice([2, 6])) for _ in range(n)]
            with self.subTest(ratings=ratings):
                self.assertEqual(
                    min_candies_equal_match(ratings),
                    slow_repair(ratings, row_pairs(n), equal_match=True),
                )


if __name__ == "__main__":
    unittest.main()
