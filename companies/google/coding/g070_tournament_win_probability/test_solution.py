"""Tests for g070. Run: practicebank test g070 --target solution"""

import itertools
import random
import unittest

from solution import (
    all_win_probabilities,
    pad_with_byes,
    parse_input,
    round_survival,
    simulate_win_probability,
    solve,
    survival_table,
    tournament_win_probability,
    win_probability_with_byes,
)

EX1 = [
    [0, 0.6, 0.5, 0.4],
    [0.4, 0, 0.7, 0.8],
    [0.5, 0.3, 0, 0.55],
    [0.6, 0.2, 0.45, 0],
]


def random_matrix(n, rng):
    P = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            p = rng.random()
            P[i][j], P[j][i] = p, 1 - p
    return P


def brute_force(P, t):
    """Enumerate every outcome of every match (2^(N-1) leaf paths)."""
    n = len(P)
    total = 0.0
    for bits in itertools.product((0, 1), repeat=n - 1):
        alive = list(range(n))
        prob = 1.0
        k = 0
        while len(alive) > 1:
            nxt = []
            for m in range(0, len(alive), 2):
                a, b = alive[m], alive[m + 1]
                if bits[k] == 0:
                    prob *= P[a][b]
                    nxt.append(a)
                else:
                    prob *= P[b][a]
                    nxt.append(b)
                k += 1
            alive = nxt
        if alive[0] == t:
            total += prob
    return total


class TestBase(unittest.TestCase):
    def test_example_1(self):
        self.assertAlmostEqual(tournament_win_probability(EX1, 0), 0.273, places=12)

    def test_example_1_io(self):
        text = "4 0\n" + "\n".join(" ".join(str(x) for x in r) for r in EX1)
        self.assertEqual(solve(text), "0.2730000000")
        P, t = parse_input(text)
        self.assertEqual(t, 0)
        self.assertEqual(len(P), 4)

    def test_single_team(self):
        self.assertEqual(tournament_win_probability([[0.0]], 0), 1.0)

    def test_two_teams(self):
        P = [[0, 0.7], [0.3, 0]]
        self.assertAlmostEqual(tournament_win_probability(P, 1), 0.3)
        self.assertAlmostEqual(tournament_win_probability(P, 0), 0.7)

    def test_all_equal_ties(self):
        n = 16
        P = [[0.0 if i == j else 0.5 for j in range(n)] for i in range(n)]
        for p in all_win_probabilities(P):
            self.assertAlmostEqual(p, 1 / n, places=12)

    def test_certain_winner(self):
        n = 8
        P = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j:
                    P[i][j] = 1.0 if i < j else 0.0
        probs = all_win_probabilities(P)
        self.assertEqual(probs[0], 1.0)
        self.assertTrue(all(p == 0.0 for p in probs[1:]))

    def test_invalid_n(self):
        with self.assertRaises(ValueError):
            tournament_win_probability([[0, 1, 1], [0, 0, 1], [0, 0, 0]], 0)
        with self.assertRaises(ValueError):
            survival_table([])

    def test_invalid_t(self):
        with self.assertRaises(ValueError):
            tournament_win_probability(EX1, 4)

    def test_large_sums_to_one(self):
        rng = random.Random(7)
        P = random_matrix(256, rng)
        probs = all_win_probabilities(P)
        self.assertAlmostEqual(sum(probs), 1.0, places=9)
        self.assertTrue(all(0 <= p <= 1 for p in probs))

    def test_randomized_vs_brute(self):
        rng = random.Random(2026)
        for _ in range(60):
            n = rng.choice([1, 2, 4, 8])
            P = random_matrix(n, rng)
            t = rng.randrange(n)
            self.assertAlmostEqual(
                tournament_win_probability(P, t), brute_force(P, t), places=10
            )


class TestVariants(unittest.TestCase):
    def test_round_survival_example(self):
        rs = round_survival(EX1, 0)
        self.assertEqual(len(rs), 2)
        self.assertAlmostEqual(rs[0], 0.6)
        self.assertAlmostEqual(rs[1], 0.273)

    def test_round_survival_monotone(self):
        rng = random.Random(3)
        P = random_matrix(32, rng)
        rs = round_survival(P, 5)
        self.assertEqual(len(rs), 5)
        self.assertTrue(all(a >= b for a, b in zip(rs, rs[1:])))

    def test_round_sums_per_block(self):
        # After r rounds, each block of size 2^r has exactly one survivor.
        rng = random.Random(11)
        P = random_matrix(16, rng)
        table = survival_table(P)
        for r in range(len(table)):
            size = 1 << r
            for s in range(0, 16, size):
                self.assertAlmostEqual(sum(table[r][s : s + size]), 1.0, places=12)

    def test_byes_three_teams(self):
        P = [[0, 0.6, 0.5], [0.4, 0, 0.7], [0.5, 0.3, 0]]
        # Team 2 gets a bye in round 1, then meets the 0-vs-1 winner.
        self.assertAlmostEqual(win_probability_with_byes(P, 2), 0.6 * 0.5 + 0.4 * 0.3)
        self.assertAlmostEqual(win_probability_with_byes(P, 0), 0.6 * 0.5)
        total = sum(win_probability_with_byes(P, t) for t in range(3))
        self.assertAlmostEqual(total, 1.0)

    def test_byes_power_of_two_unchanged(self):
        self.assertAlmostEqual(win_probability_with_byes(EX1, 0), 0.273)
        self.assertEqual(len(pad_with_byes(EX1)), 4)

    def test_byes_single(self):
        self.assertEqual(win_probability_with_byes([[0.0]], 0), 1.0)

    def test_byes_randomized_sum(self):
        rng = random.Random(5)
        for n in range(1, 12):
            P = random_matrix(n, rng)
            total = sum(win_probability_with_byes(P, t) for t in range(n))
            self.assertAlmostEqual(total, 1.0, places=10)

    def test_simulation_close(self):
        est = simulate_win_probability(EX1, 0, trials=40_000, seed=1)
        self.assertLess(abs(est - 0.273), 0.015)


class TestAdversarial(unittest.TestCase):
    """Added in adversarial review."""

    def test_full_table_matches_brute_for_16(self):
        rng = random.Random(1616)
        P = random_matrix(16, rng)
        probs = all_win_probabilities(P)
        for t in (0, 5, 15):
            self.assertAlmostEqual(probs[t], brute_force(P, t), places=10)

    def test_zero_probability_team_and_byes(self):
        n = 4
        P = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j:
                    P[i][j] = 0.0 if i == 3 else (1.0 if j == 3 else 0.5)
        self.assertEqual(tournament_win_probability(P, 3), 0.0)
        self.assertAlmostEqual(tournament_win_probability(P, 2), 0.5)
        Q = [row[:3] for row in P[:3]]
        self.assertAlmostEqual(sum(win_probability_with_byes(Q, t) for t in range(3)), 1.0)

    def test_large_bracket_sums_and_no_underflow(self):
        n = 1024
        P = [[0.0 if i == j else (0.999 if i < j else 0.001) for j in range(n)] for i in range(n)]
        probs = all_win_probabilities(P)
        self.assertAlmostEqual(sum(probs), 1.0, places=9)
        self.assertGreater(probs[n - 1], 0.0)


if __name__ == "__main__":
    unittest.main()
