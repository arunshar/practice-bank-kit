import random
import time
import unittest
from itertools import combinations

from solution import (
    choose_servers,
    min_largest_for_every_k,
    min_largest_value,
    min_largest_value_on_ring,
    min_largest_value_with_gap,
)


def valid_sets(n, k, gap=2, ring=False):
    """Yield every valid index tuple of size k, in dictionary order."""
    for combo in combinations(range(n), k):
        if any(b - a < gap for a, b in zip(combo, combo[1:])):
            continue
        if ring and n > 1 and combo[0] == 0 and combo[-1] == n - 1:
            continue
        yield combo


def brute(values, k, gap=2, ring=False):
    """Return (score, first best index list), or None when nothing fits."""
    best = None
    for combo in valid_sets(len(values), k, gap, ring):
        score = max(values[i] for i in combo)
        if best is None or score < best[0]:
            best = (score, list(combo))
    return best


def random_values(rng, longest):
    n = rng.randint(1, longest)
    top = rng.choice([2, 6, 50])
    low = rng.choice([1, 1, -top])
    return [rng.randint(low, top) for _ in range(n)]


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_largest_value([2, 3, 5, 9], 2), 5)

    def test_bank_examples(self):
        self.assertEqual(min_largest_value([6, 1, 4, 8, 2], 2), 2)
        self.assertEqual(min_largest_value([6, 1, 4, 8, 2], 3), 6)
        self.assertEqual(min_largest_value([4, 4, 4, 4], 2), 4)
        self.assertEqual(min_largest_value([5], 1), 5)

    def test_k_one_is_the_minimum(self):
        self.assertEqual(min_largest_value([9, 4, 7], 1), 4)

    def test_cheapest_two_are_neighbors(self):
        self.assertEqual(min_largest_value([8, 1, 2, 9], 2), 8)

    def test_largest_k(self):
        self.assertEqual(min_largest_value([3, 100, 4, 100, 5], 3), 5)
        self.assertEqual(min_largest_value([100, 3, 100, 4, 100], 3), 100)

    def test_zero_and_negative_values(self):
        self.assertEqual(min_largest_value([-5, -9, 0, -2], 2), -2)

    def test_values_that_are_far_apart(self):
        self.assertEqual(min_largest_value([1, 10**18, 10**18 - 1], 2), 10**18 - 1)

    def test_input_is_not_changed(self):
        values = [6, 1, 4, 8, 2]
        min_largest_value(values, 2)
        choose_servers(values, 2)
        min_largest_for_every_k(values)
        self.assertEqual(values, [6, 1, 4, 8, 2])

    def test_invalid_input(self):
        bad = [
            ([], 1), ([], 0), ([1, 2, 3], 0), ([1, 2, 3], -1), ([1, 2, 3], 3),
            ([1, 2], 2), ([1, 2, 3], True), ([1, 2, 3], 1.0),
            ([1, 2.5, 3], 1), ([1, True, 3], 1), ([1, "2", 3], 1),
        ]
        for values, k in bad:
            for function in (min_largest_value, choose_servers):
                with self.subTest(values=values, k=k, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(values, k)

    def test_random_exactly_k_and_at_least_k(self):
        rng = random.Random(9)
        for _ in range(500):
            values = random_values(rng, 9)
            most = (len(values) + 1) // 2
            exact = [brute(values, k)[0] for k in range(1, most + 1)]
            for k in range(1, most + 1):
                with self.subTest(values=values, k=k):
                    self.assertEqual(min_largest_value(values, k), exact[k - 1])
                    # Allowing extra servers gives the same answer.
                    self.assertEqual(min(exact[k - 1:]), exact[k - 1])

    def test_large_input_is_fast(self):
        rng = random.Random(10)
        values = [rng.randint(1, 10**9) for _ in range(100_000)]
        start = time.perf_counter()
        answer = min_largest_value(values, 40_000)
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(min_largest_for_every_k(values)[39_999], answer)


class ChooseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(choose_servers([6, 1, 4, 8, 2], 2), [1, 4])
        self.assertEqual(choose_servers([2, 3, 5, 9], 2), [0, 2])
        self.assertEqual(choose_servers([5], 1), [0])

    def test_tie_rule(self):
        self.assertEqual(choose_servers([4, 4, 4, 4], 2), [0, 2])

    def test_random(self):
        rng = random.Random(11)
        for _ in range(400):
            values = random_values(rng, 9)
            for k in range(1, (len(values) + 1) // 2 + 1):
                with self.subTest(values=values, k=k):
                    self.assertEqual(choose_servers(values, k), brute(values, k)[1])


class GapTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(min_largest_value_with_gap([2, 3, 5, 9], 2, 3), 9)

    def test_gap_one_is_the_kth_smallest(self):
        self.assertEqual(min_largest_value_with_gap([7, 3, 5], 2, 1), 5)
        self.assertEqual(min_largest_value_with_gap([7, 3, 5], 3, 1), 7)

    def test_gap_longer_than_the_row(self):
        self.assertEqual(min_largest_value_with_gap([7, 3, 5], 1, 50), 3)
        with self.assertRaises(ValueError):
            min_largest_value_with_gap([7, 3, 5], 2, 50)

    def test_invalid_input(self):
        for values, k, gap in [
            ([1, 2], 1, 0), ([1, 2], 1, -1), ([1, 2], 1, True), ([1, 2], 1, 1.5),
            ([], 1, 3), ([1, 2, 3], 2, 3), ([1, 2, 3], 4, 1),
        ]:
            with self.subTest(values=values, k=k, gap=gap):
                with self.assertRaises(ValueError):
                    min_largest_value_with_gap(values, k, gap)

    def test_random(self):
        rng = random.Random(12)
        for _ in range(400):
            values = random_values(rng, 8)
            gap = rng.randint(1, 5)
            for k in range(1, len(values) + 1):
                expected = brute(values, k, gap)
                with self.subTest(values=values, k=k, gap=gap):
                    if expected is None:
                        with self.assertRaises(ValueError):
                            min_largest_value_with_gap(values, k, gap)
                    else:
                        self.assertEqual(
                            min_largest_value_with_gap(values, k, gap), expected[0]
                        )


class RingTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(min_largest_value_on_ring([1, 7, 3, 9, 2], 2), 3)
        self.assertEqual(min_largest_value([1, 7, 3, 9, 2], 2), 2)

    def test_small_rings(self):
        self.assertEqual(min_largest_value_on_ring([5], 1), 5)
        self.assertEqual(min_largest_value_on_ring([5, 4], 1), 4)
        self.assertEqual(min_largest_value_on_ring([5, 4, 3], 1), 3)

    def test_invalid_input(self):
        for values, k in [([], 1), ([5], 2), ([5, 4], 2), ([1, 2, 3], 2), ([1], 0)]:
            with self.subTest(values=values, k=k):
                with self.assertRaises(ValueError):
                    min_largest_value_on_ring(values, k)

    def test_random(self):
        rng = random.Random(13)
        for _ in range(400):
            values = random_values(rng, 9)
            for k in range(1, len(values) + 1):
                expected = brute(values, k, ring=True)
                with self.subTest(values=values, k=k):
                    if expected is None:
                        with self.assertRaises(ValueError):
                            min_largest_value_on_ring(values, k)
                    else:
                        self.assertEqual(
                            min_largest_value_on_ring(values, k), expected[0]
                        )


class EveryKTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_largest_for_every_k([6, 1, 4, 8, 2]), [1, 2, 6])
        self.assertEqual(min_largest_for_every_k([2, 3, 5, 9]), [2, 5])
        self.assertEqual(min_largest_for_every_k([5]), [5])

    def test_invalid_input(self):
        for values in ([], [1, 2.5], [False]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    min_largest_for_every_k(values)

    def test_random(self):
        rng = random.Random(14)
        for _ in range(500):
            values = random_values(rng, 10)
            most = (len(values) + 1) // 2
            expected = [brute(values, k)[0] for k in range(1, most + 1)]
            with self.subTest(values=values):
                self.assertEqual(min_largest_for_every_k(values), expected)


class AdversarialTests(unittest.TestCase):
    def test_values_around_zero(self):
        self.assertEqual(min_largest_value([0, 0, 0], 2), 0)
        self.assertEqual(min_largest_value([-1, 0], 1), -1)
        self.assertEqual(min_largest_value([-4, -1, -3, -2], 2), -3)
        self.assertEqual(min_largest_for_every_k([-4, -1, -3, -2]), [-4, -3])

    def test_ring_needs_each_of_the_two_rows(self):
        # Only servers 0 and 2 are cheap, then only servers 1 and 3.
        self.assertEqual(min_largest_value_on_ring([1, 9, 1, 9], 2), 1)
        self.assertEqual(min_largest_value_on_ring([9, 1, 9, 1], 2), 1)
        # Both ends are cheap, but they touch on the ring.
        self.assertEqual(min_largest_value_on_ring([1, 8, 9, 7, 1], 2), 7)

    def test_long_rows_agree_for_every_k(self):
        rng = random.Random(15)
        for size in (60, 61):
            values = [rng.randint(-9, 9) for _ in range(size)]
            answers = min_largest_for_every_k(values)
            self.assertEqual(len(answers), (size + 1) // 2)
            for k, answer in enumerate(answers, 1):
                self.assertEqual(min_largest_value(values, k), answer)


if __name__ == "__main__":
    unittest.main()
