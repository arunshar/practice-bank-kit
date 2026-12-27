"""Tests for g050. Run with: practicebank test g050 --target solution"""

import random
import unittest

from solution import (
    StreamingBestPair,
    best_endpoint_pair,
    best_endpoint_value,
    best_pair_min_gap,
    best_sightseeing_pair,
    solve,
    top_k_pairs,
)


# ---------- brute-force references written independently of solution.py ----------

def brute_literal(arr):
    """Use the literal definition total - middle, scanning pairs in lexicographic order."""
    best = None
    n = len(arr)
    for i in range(n):
        for j in range(i + 1, n):
            total = sum(arr[i:j + 1])
            middle = sum(arr[i + 1:j])
            v = total - middle
            if best is None or v > best[2]:   # strict ">" keeps the first (smallest) pair
                best = (i, j, v)
    return best


def brute_gap(arr, d):
    best = None
    for i in range(len(arr)):
        for j in range(i + d, len(arr)):
            v = arr[i] + arr[j]
            if best is None or v > best[2]:
                best = (i, j, v)
    return best


def brute_sightseeing(arr):
    best = None
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            v = arr[i] + arr[j] - (j - i)
            if best is None or v > best[2]:
                best = (i, j, v)
    return best


def brute_top_k(arr, k):
    pairs = [(i, j, arr[i] + arr[j]) for i in range(len(arr)) for j in range(i + 1, len(arr))]
    pairs.sort(key=lambda p: (-p[2], p[0], p[1]))
    return pairs[:k]


class TestBase(unittest.TestCase):
    def test_reported_example(self):
        self.assertEqual(solve("5\n3 -2 7 1 5\n"), "2 4 12")
        self.assertEqual(best_endpoint_pair([3, -2, 7, 1, 5]), (2, 4, 12))

    def test_two_elements(self):
        self.assertEqual(best_endpoint_pair([4, -9]), (0, 1, -5))

    def test_all_negative(self):
        self.assertEqual(best_endpoint_pair([-5, -1, -3, -2]), (1, 3, -3))

    def test_ties_pick_smallest_pair(self):
        self.assertEqual(best_endpoint_pair([1, 1, 1, 1]), (0, 1, 2))
        self.assertEqual(best_endpoint_pair([5, 2, 5, 5]), (0, 2, 10))
        # Repeated maxima: 4 + 4 = 8 at (1, 3) beats every 3 + 4 = 7 pair.
        self.assertEqual(best_endpoint_pair([3, 4, 3, 4]), (1, 3, 8))
        self.assertEqual(best_endpoint_pair([2, 5, 2, 5, 0]), (1, 3, 10))
        self.assertEqual(best_endpoint_pair([6, 0, 1, 1]), (0, 2, 7))

    def test_max_at_end(self):
        self.assertEqual(best_endpoint_pair([1, 2, 3, 100]), (2, 3, 103))

    def test_large_values(self):
        big = 10 ** 9
        self.assertEqual(best_endpoint_pair([big, -big, big]), (0, 2, 2 * big))
        self.assertEqual(best_endpoint_pair([-big, -big]), (0, 1, -2 * big))

    def test_too_short_and_empty(self):
        with self.assertRaises(ValueError):
            best_endpoint_pair([])
        with self.assertRaises(ValueError):
            best_endpoint_pair([7])
        with self.assertRaises(ValueError):
            solve("")
        with self.assertRaises(ValueError):
            solve("3 1 2")

    def test_value_only(self):
        self.assertEqual(best_endpoint_value([3, -2, 7, 1, 5]), 12)

    def test_large_input_runs(self):
        arr = [(-1) ** k * k for k in range(200000)]
        i, j, v = best_endpoint_pair(arr)
        self.assertEqual(v, 199998 + 199996)
        self.assertEqual((i, j), (199996, 199998))

    def test_random_vs_literal_brute(self):
        rng = random.Random(50)
        for _ in range(400):
            n = rng.randint(2, 12)
            arr = [rng.randint(-6, 6) for _ in range(n)]
            self.assertEqual(best_endpoint_pair(arr), brute_literal(arr), arr)


class TestVariants(unittest.TestCase):
    def test_min_gap_examples(self):
        self.assertEqual(best_pair_min_gap([3, -2, 7, 1, 5], 1), (2, 4, 12))
        self.assertEqual(best_pair_min_gap([3, -2, 7, 1, 5], 3), (0, 4, 8))
        self.assertIsNone(best_pair_min_gap([1, 2], 2))
        with self.assertRaises(ValueError):
            best_pair_min_gap([1, 2, 3], 0)

    def test_min_gap_random(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(2, 10)
            arr = [rng.randint(-5, 5) for _ in range(n)]
            d = rng.randint(1, n)
            self.assertEqual(best_pair_min_gap(arr, d), brute_gap(arr, d), (arr, d))

    def test_sightseeing_examples(self):
        self.assertEqual(best_sightseeing_pair([8, 1, 5, 2, 6]), (0, 2, 11))
        self.assertEqual(best_sightseeing_pair([1, 2]), (0, 1, 2))

    def test_sightseeing_random(self):
        rng = random.Random(11)
        for _ in range(300):
            n = rng.randint(2, 10)
            arr = [rng.randint(-5, 5) for _ in range(n)]
            self.assertEqual(best_sightseeing_pair(arr), brute_sightseeing(arr), arr)

    def test_streaming_matches_batch(self):
        rng = random.Random(3)
        s = StreamingBestPair()
        self.assertIsNone(s.best())
        s.add(4)
        self.assertIsNone(s.best())
        arr = [4]
        for _ in range(60):
            x = rng.randint(-4, 4)
            s.add(x)
            arr.append(x)
            self.assertEqual(s.best(), best_endpoint_pair(arr))

    def test_top_k(self):
        self.assertEqual(top_k_pairs([3, -2, 7, 1, 5], 2), [(2, 4, 12), (0, 2, 10)])
        self.assertEqual(top_k_pairs([1], 3), [])
        self.assertEqual(top_k_pairs([1, 2], 0), [])
        self.assertEqual(top_k_pairs([1, 2], 5), [(0, 1, 3)])

    def test_top_k_random(self):
        rng = random.Random(99)
        for _ in range(300):
            n = rng.randint(2, 9)
            arr = [rng.randint(-3, 3) for _ in range(n)]
            k = rng.randint(1, 12)
            self.assertEqual(top_k_pairs(arr, k), brute_top_k(arr, k), (arr, k))


class TestAdversarial(unittest.TestCase):
    def test_extreme_negative_pair_and_ties(self):
        big = 10 ** 9
        self.assertEqual(best_endpoint_pair([-big] * 5), (0, 1, -2 * big))
        self.assertEqual(solve("4\n-1 -1 -1 -1"), "0 1 -2")

    def test_max_first_partner_later(self):
        # The maximum sits at index 0, and the best partner is the last element.
        self.assertEqual(best_endpoint_pair([9, -5, -5, 1]), (0, 3, 10))

    def test_values_spread_over_lines(self):
        self.assertEqual(solve("5\n3\n-2\n7\n1\n5\n"), "2 4 12")

    def test_large_random_vs_quadratic_on_prefix(self):
        rng = random.Random(500)
        arr = [rng.randint(-10 ** 9, 10 ** 9) for _ in range(200000)]
        i, j, v = best_endpoint_pair(arr)
        self.assertLess(i, j)
        self.assertEqual(arr[i] + arr[j], v)
        top_two = sorted(arr, reverse=True)[:2]
        self.assertEqual(v, sum(top_two))


if __name__ == "__main__":
    unittest.main()
