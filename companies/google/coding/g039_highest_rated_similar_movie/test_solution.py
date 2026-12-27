import random
import unittest

from solution import (
    SimilarMovieIndex,
    StaticComponentIndex,
    best_per_movie,
    highest_rated_direct_neighbor,
    highest_rated_similar,
    top_k_similar,
)


def brute_component(ratings, edges, q):
    """Repeat edge relaxation until no new movie joins the reached set."""
    reached = {q}
    changed = True
    while changed:
        changed = False
        for a, b in edges:
            if (a in reached) != (b in reached):
                reached |= {a, b}
                changed = True
    return sorted(reached - {q}, key=lambda m: (-ratings[m], m))


def brute_best(ratings, edges, q):
    c = brute_component(ratings, edges, q)
    return c[0] if c else None


class TestExamples(unittest.TestCase):
    # The source record gave no concrete data, so these examples are illustrative.
    R = [2.0, 3.5, 4.0, 1.0, 5.0]
    E = [(0, 1), (1, 2), (3, 4)]

    def test_base_example(self):
        self.assertEqual(highest_rated_similar(self.R, self.E, 0), 2)
        self.assertEqual(highest_rated_similar(self.R, self.E, 2), 1)
        self.assertEqual(highest_rated_similar(self.R, self.E, 3), 4)
        self.assertEqual(highest_rated_similar(self.R, self.E, 4), 3)

    def test_top_k_example(self):
        self.assertEqual(top_k_similar(self.R, self.E, 0, 2), [2, 1])
        self.assertEqual(top_k_similar(self.R, self.E, 0, 5), [2, 1])

    def test_direct_example(self):
        self.assertEqual(highest_rated_direct_neighbor(self.R, self.E, 0), 1)
        self.assertEqual(highest_rated_direct_neighbor(self.R, self.E, 1), 2)

    def test_indexes_example(self):
        for cls in (SimilarMovieIndex, StaticComponentIndex):
            idx = cls(self.R, self.E)
            self.assertEqual([idx.query(m) for m in range(5)], [2, 2, 1, 4, 3])

    def test_online_union(self):
        idx = SimilarMovieIndex(self.R, self.E)
        self.assertEqual(idx.query(0), 2)
        idx.add_similarity(2, 3)
        self.assertEqual(idx.query(0), 4)
        self.assertEqual(idx.query(4), 2)


class TestEdges(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(best_per_movie([], []), {})

    def test_single_isolated(self):
        self.assertIsNone(highest_rated_similar([7.0], [], 0))
        self.assertEqual(top_k_similar([7.0], [], 0, 3), [])
        self.assertIsNone(SimilarMovieIndex([7.0]).query(0))
        self.assertIsNone(StaticComponentIndex([7.0], []).query(0))

    def test_self_loop_and_duplicates(self):
        r = [1, 2]
        e = [(0, 0), (0, 1), (1, 0), (0, 1)]
        self.assertEqual(highest_rated_similar(r, e, 0), 1)
        self.assertIsNone(highest_rated_similar(r, [(0, 0)], 0))
        self.assertIsNone(highest_rated_direct_neighbor(r, [(0, 0)], 0))

    def test_ties_choose_smaller_id(self):
        r = [5, 9, 9, 9]
        e = [(0, 3), (3, 2), (2, 1)]
        self.assertEqual(highest_rated_similar(r, e, 0), 1)
        self.assertEqual(highest_rated_similar(r, e, 1), 2)
        self.assertEqual(top_k_similar(r, e, 0, 3), [1, 2, 3])
        self.assertEqual(SimilarMovieIndex(r, e).query(1), 2)

    def test_large_values_and_long_chain(self):
        n = 50_000
        r = [10**18 + i for i in range(n)]
        e = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(highest_rated_similar(r, e, 0), n - 1)
        self.assertEqual(highest_rated_similar(r, e, n - 1), n - 2)
        self.assertEqual(SimilarMovieIndex(r, e).query(n - 1), n - 2)
        self.assertEqual(StaticComponentIndex(r, e).query(5), n - 1)

    def test_k_zero(self):
        self.assertEqual(top_k_similar([1, 2], [(0, 1)], 0, 0), [])

    def test_negative_ratings(self):
        r = [-1.0, -5.0, -3.0]
        self.assertEqual(highest_rated_similar(r, [(0, 1), (1, 2)], 0), 2)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(300):
            n = rng.randint(1, 12)
            ratings = [rng.randint(0, 5) for _ in range(n)]
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 2 * n))]
            uf = SimilarMovieIndex(ratings, edges)
            st = StaticComponentIndex(ratings, edges)
            for q in range(n):
                exp = brute_best(ratings, edges, q)
                self.assertEqual(highest_rated_similar(ratings, edges, q), exp)
                self.assertEqual(uf.query(q), exp)
                self.assertEqual(st.query(q), exp)
                kk = rng.randint(0, n)
                self.assertEqual(
                    top_k_similar(ratings, edges, q, kk),
                    brute_component(ratings, edges, q)[:kk],
                )
                nbrs = {b if a == q else a for a, b in edges if q in (a, b) and a != b}
                exp_d = min(nbrs, key=lambda m: (-ratings[m], m)) if nbrs else None
                self.assertEqual(highest_rated_direct_neighbor(ratings, edges, q), exp_d)

    def test_online_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(100):
            n = rng.randint(1, 10)
            ratings = [rng.randint(0, 4) for _ in range(n)]
            idx = SimilarMovieIndex(ratings)
            edges = []
            for _ in range(2 * n):
                a, b = rng.randrange(n), rng.randrange(n)
                idx.add_similarity(a, b)
                edges.append((a, b))
                q = rng.randrange(n)
                self.assertEqual(idx.query(q), brute_best(ratings, edges, q))



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_top_k_tie_at_cutoff(self):
        # Four movies tie at 8 behind a 9. With k = 3 the smallest tied ids must win.
        ratings = [1, 8, 8, 9, 8, 8]
        edges = [(0, 5), (5, 4), (4, 3), (3, 2), (2, 1)]
        self.assertEqual(top_k_similar(ratings, edges, 0, 3), [3, 1, 2])
        self.assertEqual(top_k_similar(ratings, edges, 0, 10), [3, 1, 2, 4, 5])

    def test_query_is_best_and_second_tie(self):
        ratings = [10, 4, 4, 1]
        edges = [(0, 2), (2, 1), (1, 3)]
        self.assertEqual(highest_rated_similar(ratings, edges, 0), 1)
        self.assertEqual(SimilarMovieIndex(ratings, edges).query(0), 1)
        self.assertEqual(StaticComponentIndex(ratings, edges).query(0), 1)
        self.assertEqual(SimilarMovieIndex(ratings, edges).query(1), 0)

    def test_large_star_and_union_order(self):
        n = 100_000
        ratings = [i % 997 for i in range(n)]
        edges = [(0, i) for i in range(1, n)]
        expected = max(range(1, n), key=lambda m: (ratings[m], -m))
        self.assertEqual(highest_rated_similar(ratings, edges, 0), expected)
        idx = SimilarMovieIndex(ratings, reversed(edges))
        self.assertEqual(idx.query(0), expected)
        self.assertEqual(idx.query(expected), 0 if ratings[0] > 996 else max(
            (m for m in range(n) if m != expected), key=lambda m: (ratings[m], -m)))

    def test_top_k_random_against_brute(self):
        rng = random.Random(5)
        for _ in range(200):
            k = rng.randint(1, 9)
            ratings = [rng.randint(0, 3) for _ in range(k)]
            edges = [(rng.randrange(k), rng.randrange(k)) for _ in range(rng.randint(0, 12))]
            q = rng.randrange(k)
            t = rng.randint(1, 5)
            self.assertEqual(top_k_similar(ratings, edges, q, t), brute_component(ratings, edges, q)[:t])

if __name__ == "__main__":
    unittest.main()
