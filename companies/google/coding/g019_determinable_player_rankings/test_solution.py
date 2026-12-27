import random
import time
import unittest

from solution import (
    ContradictionError,
    IncrementalRanking,
    closure,
    determinable_floyd_bitset,
    determinable_players,
    determinable_ranks,
    full_ranking,
    has_contradiction,
    solve,
)


def brute_force(n, results):
    """Boolean-matrix Floyd-Warshall, the plainest possible reference."""
    reach = [[False] * (n + 1) for _ in range(n + 1)]
    for w, l in results:
        reach[w][l] = True
    for k in range(1, n + 1):
        for i in range(1, n + 1):
            if reach[i][k]:
                for j in range(1, n + 1):
                    if reach[k][j]:
                        reach[i][j] = True
    out = []
    for p in range(1, n + 1):
        if all(reach[p][q] or reach[q][p] for q in range(1, n + 1) if q != p):
            out.append(p)
    return out, reach


def random_dag(rng, n, m):
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    chosen = rng.sample(pairs, min(m, len(pairs)))
    return [(perm[i], perm[j]) for i, j in chosen]


class TestExamples(unittest.TestCase):
    def test_example_chain(self):
        res = [(1, 2), (2, 3), (3, 4), (4, 5), (1, 3)]
        self.assertEqual(determinable_players(5, res), [1, 2, 3, 4, 5])
        self.assertEqual(solve("5 5\n1 2\n2 3\n3 4\n4 5\n1 3\n"), "5\n1 2 3 4 5")

    def test_example_partial(self):
        res = [(4, 3), (4, 2), (3, 2), (1, 2), (2, 5)]
        self.assertEqual(determinable_players(5, res), [2, 5])

    def test_no_results(self):
        self.assertEqual(determinable_players(3, []), [])
        self.assertEqual(solve("3 0"), "0\n")

    def test_single_player(self):
        self.assertEqual(determinable_players(1, []), [1])
        self.assertEqual(solve("1 0\n"), "1\n1")


class TestEdgeCases(unittest.TestCase):
    def test_two_players(self):
        self.assertEqual(determinable_players(2, [(2, 1)]), [1, 2])
        self.assertEqual(determinable_players(2, []), [])

    def test_duplicates(self):
        self.assertEqual(determinable_players(3, [(1, 2), (1, 2), (2, 3)]), [1, 2, 3])

    def test_tie_like_star(self):
        # 1 beats everyone, others never compared: only 1 is determinable.
        res = [(1, j) for j in range(2, 6)]
        self.assertEqual(determinable_players(5, res), [1])

    def test_large_chain(self):
        n = 500
        res = [(i, i + 1) for i in range(1, n)]
        start = time.time()
        self.assertEqual(determinable_players(n, res), list(range(1, n + 1)))
        self.assertEqual(full_ranking(n, res), list(range(1, n + 1)))
        self.assertLess(time.time() - start, 2.0)

    def test_large_complete(self):
        n = 300
        res = [(i, j) for i in range(1, n + 1) for j in range(i + 1, n + 1)]
        self.assertEqual(len(determinable_players(n, res)), n)

    def test_bad_input(self):
        with self.assertRaises(ContradictionError):
            determinable_players(3, [(1, 2), (2, 3), (3, 1)])
        with self.assertRaises(ContradictionError):
            determinable_players(2, [(1, 1)])
        with self.assertRaises(ValueError):
            determinable_players(2, [(1, 3)])


class TestVariants(unittest.TestCase):
    def test_ranks(self):
        res = [(4, 3), (4, 2), (3, 2), (1, 2), (2, 5)]
        self.assertEqual(determinable_ranks(5, res), [(2, 4), (5, 5)])

    def test_full_ranking(self):
        self.assertEqual(full_ranking(3, [(3, 1), (1, 2)]), [3, 1, 2])
        self.assertIsNone(full_ranking(3, [(3, 1), (3, 2)]))
        self.assertEqual(full_ranking(1, []), [1])

    def test_contradiction(self):
        self.assertTrue(has_contradiction(3, [(1, 2), (2, 3), (3, 1)]))
        self.assertTrue(has_contradiction(2, [(2, 2)]))
        self.assertFalse(has_contradiction(3, [(1, 2), (2, 3)]))

    def test_incremental(self):
        inc = IncrementalRanking(4)
        self.assertEqual(inc.determinable(), [])
        inc.add(1, 2)
        inc.add(3, 4)
        self.assertEqual(inc.determinable(), [])
        inc.add(2, 3)
        self.assertEqual(inc.determinable(), [1, 2, 3, 4])
        with self.assertRaises(ContradictionError):
            inc.add(4, 1)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(300):
            n = rng.randint(1, 12)
            m = rng.randint(0, n * (n - 1) // 2)
            res = random_dag(rng, n, m)
            expected, reach = brute_force(n, res)
            self.assertEqual(determinable_players(n, res), expected)
            self.assertEqual(determinable_floyd_bitset(n, res), expected)
            beats, beaten_by = closure(n, res)
            for i in range(1, n + 1):
                for j in range(1, n + 1):
                    self.assertEqual(bool(beats[i - 1] >> (j - 1) & 1), reach[i][j])
                    self.assertEqual(bool(beaten_by[j - 1] >> (i - 1) & 1), reach[i][j])
            inc = IncrementalRanking(n)
            for w, l in res:
                inc.add(w, l)
            self.assertEqual(inc.determinable(), expected)
            ranks = determinable_ranks(n, res)
            for p, r in ranks:
                above = sum(1 for q in range(1, n + 1) if reach[q][p])
                self.assertEqual(r, above + 1)

    def test_random_cycles_detected(self):
        rng = random.Random(7)
        for _ in range(100):
            n = rng.randint(2, 8)
            res = random_dag(rng, n, rng.randint(1, n * (n - 1) // 2))
            w, l = rng.choice(res)
            self.assertTrue(has_contradiction(n, res + [(l, w)]))
            self.assertFalse(has_contradiction(n, res))


class TestAdversarial(unittest.TestCase):
    def test_diamond_tie(self):
        # 1 > {2, 3} > 4. Players 2 and 3 are never compared, so only 1 and 4 pass.
        res = [(1, 2), (1, 3), (2, 4), (3, 4)]
        self.assertEqual(determinable_players(4, res), [1, 4])
        self.assertEqual(determinable_floyd_bitset(4, res), [1, 4])
        self.assertIsNone(full_ranking(4, res))

    def test_two_disjoint_chains(self):
        res = [(1, 2), (2, 3), (4, 5), (5, 6)]
        self.assertEqual(determinable_players(6, res), [])
        self.assertEqual(solve("6 4\n1 2\n2 3\n4 5\n5 6\n"), "0\n")

    def test_reverse_id_chain_and_duplicate_incremental(self):
        # Strongest player has the largest ID, and repeated results are harmless.
        res = [(i + 1, i) for i in range(1, 8)] + [(8, 7), (8, 7)]
        self.assertEqual(full_ranking(8, res), list(range(8, 0, -1)))
        inc = IncrementalRanking(8)
        for w, l in res:
            inc.add(w, l)
        self.assertEqual(inc.determinable(), list(range(1, 9)))

    def test_large_dense_n500_is_fast(self):
        n = 500
        rng = random.Random(500)
        perm = list(range(1, n + 1))
        rng.shuffle(perm)
        res = [(perm[i], perm[j]) for i in range(n) for j in range(i + 1, n)]
        start = time.time()
        self.assertEqual(determinable_players(n, res), list(range(1, n + 1)))
        self.assertEqual(full_ranking(n, res), perm)
        self.assertLess(time.time() - start, 5.0)


if __name__ == "__main__":
    unittest.main()
