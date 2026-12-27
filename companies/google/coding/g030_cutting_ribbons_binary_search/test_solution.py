"""Tests for g030. Run: practicebank test g030 --target solution"""

import random
import unittest
from fractions import Fraction

from solution import (
    count_pieces,
    max_piece_length,
    max_piece_length_exact,
    max_piece_length_real,
    max_piece_length_real_eps,
)


def brute_int(boards, k):
    """Try every integer length from the largest down."""
    for length in range(max(boards, default=0), 0, -1):
        if sum(w // length for w in boards) >= k:
            return length
    return 0


def brute_exact(boards, k):
    """Enumerate every candidate w / j and keep the largest feasible one."""
    best = Fraction(0)
    for w in boards:
        for j in range(1, k + 1):
            cand = Fraction(w, j)
            if cand > best and sum(int(x // cand) for x in boards) >= k:
                best = cand
    return best


class TestExamples(unittest.TestCase):
    def test_table(self):
        cases = [
            ([9, 7, 5], 3, 5),
            ([9, 7, 5], 4, 4),
            ([7, 5, 9], 22, 0),
            ([5, 7, 9], 21, 1),
            ([100], 1, 100),
            ([1, 2, 3, 4, 9], 5, 3),
        ]
        for boards, k, want in cases:
            with self.subTest(boards=boards, k=k):
                self.assertEqual(max_piece_length(boards, k), want)

    def test_count_pieces(self):
        self.assertEqual(count_pieces([9, 7, 5], 4), 4)


class TestEdges(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(max_piece_length([], 1), 0)
        self.assertEqual(max_piece_length_real([], 1), 0.0)
        self.assertEqual(max_piece_length_exact([], 1), 0)

    def test_single_board(self):
        self.assertEqual(max_piece_length([10], 3), 3)
        self.assertEqual(max_piece_length([1], 2), 0)

    def test_zero_length_boards(self):
        self.assertEqual(max_piece_length([0, 0, 6], 2), 3)
        self.assertEqual(max_piece_length_real([0, 0], 1), 0.0)

    def test_ties_equal_boards(self):
        self.assertEqual(max_piece_length([4, 4, 4, 4], 4), 4)
        self.assertEqual(max_piece_length([4, 4, 4, 4], 5), 2)

    def test_bad_k(self):
        for fn in (max_piece_length, max_piece_length_real,
                   max_piece_length_real_eps, max_piece_length_exact):
            with self.assertRaises(ValueError):
                fn([3, 4], 0)

    def test_bad_eps(self):
        with self.assertRaises(ValueError):
            max_piece_length_real_eps([3], 1, eps=0)

    def test_large_values(self):
        boards = [10**9] * 100_000
        self.assertEqual(max_piece_length(boards, 100_000), 10**9)
        self.assertEqual(max_piece_length(boards, 10**12), 100)
        self.assertEqual(max_piece_length(boards, 10**14 + 1), 0)
        self.assertEqual(max_piece_length([10**18], 3), 333333333333333333)


class TestReal(unittest.TestCase):
    def test_example_real(self):
        self.assertAlmostEqual(max_piece_length_real([9, 7, 5], 4), 4.5, places=9)
        self.assertAlmostEqual(max_piece_length_real_eps([9, 7, 5], 4), 4.5, places=7)
        self.assertEqual(max_piece_length_exact([9, 7, 5], 4), Fraction(9, 2))

    def test_real_beats_integer(self):
        # One board of 7 cut into 2 gives 3.5, but integers stop at 3.
        self.assertEqual(max_piece_length([7], 2), 3)
        self.assertAlmostEqual(max_piece_length_real([7], 2), 3.5, places=9)

    def test_real_never_overshoots(self):
        rng = random.Random(7)
        for _ in range(200):
            boards = [rng.uniform(0.5, 50.0) for _ in range(rng.randint(1, 8))]
            k = rng.randint(1, 30)
            got = max_piece_length_real(boards, k)
            self.assertGreaterEqual(sum(int(w // got) for w in boards), k)

    def test_differential_eps_tiny_answer_is_positive(self):
        # Found by the seeded differential test: one board of length 1 with k = 2 * 10**9 has the exact answer 1 / (2 * 10**9), so the result must be a float in (0, 1 / (2 * 10**9)].
        got = max_piece_length_real_eps([1], 2 * 10**9)
        self.assertGreater(got, 0.0)
        self.assertLessEqual(Fraction(got), Fraction(1, 2 * 10**9))


class TestRandomized(unittest.TestCase):
    def test_int_vs_brute(self):
        rng = random.Random(2026)
        for _ in range(500):
            boards = [rng.randint(0, 60) for _ in range(rng.randint(0, 8))]
            k = rng.randint(1, 40)
            self.assertEqual(max_piece_length(boards, k), brute_int(boards, k),
                             msg=f"{boards} k={k}")

    def test_exact_and_real_vs_brute(self):
        rng = random.Random(1891)
        for _ in range(300):
            boards = [rng.randint(1, 40) for _ in range(rng.randint(1, 6))]
            k = rng.randint(1, 25)
            want = brute_exact(boards, k)
            self.assertEqual(max_piece_length_exact(boards, k), want,
                             msg=f"{boards} k={k}")
            self.assertAlmostEqual(max_piece_length_real(boards, k), float(want),
                                   delta=1e-9)
            self.assertAlmostEqual(max_piece_length_real_eps(boards, k, 1e-7),
                                   float(want), delta=1e-6)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review pass."""

    def test_integer_answer_is_floor_of_exact_real_answer(self):
        import math
        import random as _r
        rng = _r.Random(30)
        for _ in range(300):
            boards = [rng.randint(0, 40) for _ in range(rng.randint(1, 6))]
            if sum(boards) == 0:
                continue
            k = rng.randint(1, sum(boards) + 3)
            exact = max_piece_length_exact(boards, k)
            want = math.floor(exact) if exact >= 1 else 0
            self.assertEqual(max_piece_length(boards, k), want)
            approx = max_piece_length_real(boards, k)
            self.assertLessEqual(approx, float(exact) + 1e-9)
            self.assertGreaterEqual(approx, float(exact) - 1e-9)

    def test_huge_k_and_large_input(self):
        boards = [10 ** 9] * 100_000
        self.assertEqual(max_piece_length(boards, 10 ** 14), 1)
        self.assertEqual(max_piece_length(boards, 10 ** 14 + 1), 0)
        self.assertEqual(max_piece_length(boards, 100_000), 10 ** 9)
        self.assertEqual(max_piece_length(boards, 100_001), 5 * 10 ** 8)
        self.assertEqual(max_piece_length([0, 0], 1), 0)
        self.assertEqual(max_piece_length_real([0.0], 3), 0.0)


if __name__ == "__main__":
    unittest.main()
