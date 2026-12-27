"""Tests for a053: Largest k with at least k instances rated k or higher."""
import itertools
import random
import unittest

from solution import (
    LiveThreshold,
    largest_threshold,
    largest_threshold_fast,
    largest_threshold_sorted,
)

EXAMPLES = [
    ([4, 2, 7, 1, 4], 3),
    ([3, 3, 3, 3, 1], 3),
    ([9, 8, 10], 3),
    ([0, 0, 0], 0),
    ([5], 1),
]

EDGE_CASES = [
    ([], 0),
    ([0], 0),
    ([1], 1),
    ([1, 1], 1),
    ([2, 2], 2),               # both comparisons hold with equality
    ([2, 1], 1),
    ([2, 2, 2, 2], 2),         # more instances than needed at the threshold
    ([3, 3, 2], 2),            # one instance short of 3
    ([3, 3, 3], 3),
    ([0, 0, 9], 1),
    ([10**9] * 6, 6),          # every rating is above n
    ([10**9, 0, 10**9, 0], 2),
    ([1, 2, 3, 4, 5, 6], 3),
]

INVALID = [-1, -5, 1.5, 2.0, "3", None, True, False]


def brute_force(ratings):
    """Try every k from the number of instances down to 0."""
    for k in range(len(ratings), -1, -1):
        if sum(1 for r in ratings if r >= k) >= k:
            return k


def random_ratings(rng, max_n=12):
    top = rng.choice([1, 3, 6, 12, 40])
    return [rng.randint(0, top) for _ in range(rng.randint(0, max_n))]


class CountingList(list):
    """A list that counts how many elements are read by index."""

    reads = 0

    def __getitem__(self, index):
        self.reads += len(range(*index.indices(len(self)))) if isinstance(index, slice) else 1
        return super().__getitem__(index)

    def __iter__(self):
        self.reads += len(self)
        return super().__iter__()


class BatchTests(unittest.TestCase):
    functions = (largest_threshold, largest_threshold_fast)

    def test_examples(self):
        for function in self.functions:
            for ratings, expected in EXAMPLES:
                with self.subTest(function=function.__name__, ratings=ratings):
                    self.assertEqual(function(list(ratings)), expected)

    def test_edge_cases(self):
        for function in self.functions:
            for ratings, expected in EDGE_CASES:
                with self.subTest(function=function.__name__, ratings=ratings):
                    self.assertEqual(function(list(ratings)), expected)

    def test_invalid_ratings(self):
        for function in self.functions:
            for bad in INVALID:
                for ratings in ([bad], [3, bad, 3], [3, 3, bad]):
                    with self.subTest(function=function.__name__, ratings=ratings):
                        with self.assertRaises(ValueError):
                            function(ratings)

    def test_input_is_not_changed(self):
        for function in self.functions:
            ratings = [4, 2, 7, 1, 4]
            function(ratings)
            self.assertEqual(ratings, [4, 2, 7, 1, 4])

    def test_random_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(3000):
            ratings = random_ratings(rng)
            expected = brute_force(ratings)
            for function in self.functions:
                self.assertEqual(function(ratings), expected, (function.__name__, ratings))

    def test_every_small_array(self):
        for n in range(5):
            for ratings in itertools.product(range(n + 2), repeat=n):
                expected = brute_force(ratings)
                for function in self.functions:
                    self.assertEqual(function(ratings), expected, (function.__name__, ratings))
                self.assertEqual(largest_threshold_sorted(sorted(ratings)), expected, ratings)

    def test_large_input(self):
        n = 100_000
        for function in self.functions:
            self.assertEqual(function([10**9] * n), n)
            self.assertEqual(function(list(range(n))), n // 2)
            self.assertEqual(function([0] * n), 0)


class SortedTests(unittest.TestCase):
    def test_examples_and_edge_cases(self):
        for ratings, expected in EXAMPLES + EDGE_CASES:
            with self.subTest(ratings=ratings):
                self.assertEqual(largest_threshold_sorted(sorted(ratings)), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(530)
        for _ in range(3000):
            ratings = sorted(random_ratings(rng))
            self.assertEqual(largest_threshold_sorted(ratings), brute_force(ratings), ratings)

    def test_reads_few_ratings(self):
        n = 100_000
        for ratings, expected in ((range(n), n // 2), ([0] * n, 0), ([n] * n, n)):
            counted = CountingList(ratings)
            self.assertEqual(largest_threshold_sorted(counted), expected)
            self.assertLessEqual(counted.reads, 60)

    def test_invalid_rating_that_is_not_read(self):
        # Only the last rating decides here, so the bad first one stays unread.
        self.assertEqual(largest_threshold_sorted([-1, 0, 0, 0, 0]), 0)

    def test_invalid_rating_that_must_be_read(self):
        for bad in INVALID:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    largest_threshold_sorted([bad])


class LiveTests(unittest.TestCase):
    def test_starts_at_zero(self):
        self.assertEqual(LiveThreshold().threshold(), 0)

    def test_add_then_remove(self):
        live = LiveThreshold()
        seen = []
        for rating in [4, 2, 7, 1, 4]:
            live.add(rating)
            seen.append(live.threshold())
        self.assertEqual(seen, [1, 2, 2, 2, 3])
        seen = []
        for rating in [1, 7, 4, 4, 2]:
            live.remove(rating)
            seen.append(live.threshold())
        self.assertEqual(seen, [3, 2, 2, 1, 0])

    def test_zero_ratings(self):
        live = LiveThreshold()
        live.add(0)
        live.add(0)
        self.assertEqual(live.threshold(), 0)
        live.add(1)
        self.assertEqual(live.threshold(), 1)
        live.remove(1)
        self.assertEqual(live.threshold(), 0)

    def test_failed_calls_change_nothing(self):
        live = LiveThreshold()
        live.add(2)
        live.add(2)
        for bad in INVALID:
            with self.assertRaises(ValueError):
                live.add(bad)
            with self.assertRaises(ValueError):
                live.remove(bad)
        for absent in (0, 1, 3):
            with self.assertRaises(ValueError):
                live.remove(absent)
        self.assertEqual(live.threshold(), 2)
        live.add(3)
        live.add(3)
        self.assertEqual(live.threshold(), 2)
        live.add(3)
        self.assertEqual(live.threshold(), 3)

    def test_replace_a_rating_at_the_threshold(self):
        live = LiveThreshold()
        for rating in (3, 3, 3):
            live.add(rating)
        self.assertEqual(live.threshold(), 3)
        live.remove(3)
        live.add(2)  # one short of 3
        self.assertEqual(live.threshold(), 2)
        live.remove(2)
        live.add(10**9)
        self.assertEqual(live.threshold(), 3)

    def test_remove_each_copy_once(self):
        live = LiveThreshold()
        live.add(1)
        live.remove(1)
        with self.assertRaises(ValueError):
            live.remove(1)
        self.assertEqual(live.threshold(), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(5300)
        for _ in range(150):
            live, current = LiveThreshold(), []
            top = rng.choice([1, 3, 8, 30])
            for _ in range(60):
                if current and rng.random() < 0.45:
                    rating = current.pop(rng.randrange(len(current)))
                    live.remove(rating)
                else:
                    rating = rng.randint(0, top)
                    current.append(rating)
                    live.add(rating)
                self.assertEqual(live.threshold(), brute_force(current), current)


if __name__ == "__main__":
    unittest.main()
