"""Mark every pair of movies joined by a chain of pairs with a full closure matrix, then sort the joined movies by rating."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle_reach(n, pairs):
    """Return reach[i][j], which is true when i == j or a chain of pairs joins i and j."""
    reach = [[i == j for j in range(n)] for i in range(n)]
    for a, b in pairs:
        reach[a][b] = True
        reach[b][a] = True
    for mid in range(n):
        for i in range(n):
            if reach[i][mid]:
                for j in range(n):
                    if reach[mid][j]:
                        reach[i][j] = True
    return reach


def oracle_rank(ratings, movies):
    """Order movies best first: higher rating first, and the smaller id first on a tie."""
    by_id = sorted(movies)
    # Python's sort is stable even with reverse=True, so tied ratings keep the id order.
    return sorted(by_id, key=lambda m: ratings[m], reverse=True)


def oracle_similar_ranked(ratings, pairs, query):
    reach = oracle_reach(len(ratings), pairs)
    others = [m for m in range(len(ratings)) if m != query and reach[query][m]]
    return oracle_rank(ratings, others)


def oracle_best(ratings, pairs, query):
    ranked = oracle_similar_ranked(ratings, pairs, query)
    return ranked[0] if ranked else None


def oracle_top_k(ratings, pairs, query, k_top):
    if k_top <= 0:
        return []
    return oracle_similar_ranked(ratings, pairs, query)[:k_top]


def oracle_direct(ratings, pairs, query):
    neighbors = set()
    for a, b in pairs:
        if a != b and a == query:
            neighbors.add(b)
        elif a != b and b == query:
            neighbors.add(a)
    ranked = oracle_rank(ratings, neighbors)
    return ranked[0] if ranked else None


class OracleIndex:
    """A list of every pair seen so far, with the answer recomputed from scratch on each query."""

    def __init__(self, ratings, pairs=()):
        self.ratings = list(ratings)
        self.pairs = list(pairs)

    def add_similarity(self, a, b):
        self.pairs.append((a, b))

    def query(self, movie):
        return oracle_best(self.ratings, self.pairs, movie)


def edges_arg(pairs, mode):
    """Hand the pairs over as a list, a tuple, or a one-shot generator, all allowed by Iterable."""
    if mode == 0:
        return list(pairs)
    if mode == 1:
        return tuple(pairs)
    return (p for p in pairs)


class SimilarMovieDifferential(unittest.TestCase):
    def _check(self, got, want, label, case):
        if got != want:
            self.fail(f"{label} seed {SEED} {case!r} got {got!r} want {want!r}")
        return 1

    def _check_graph(self, solution, ratings, pairs, mode, extra_pairs):
        """Compare every public function on one graph. Return the number of comparisons."""
        n = len(ratings)
        checked = 0
        case = (ratings, pairs)
        checked += self._check(
            solution.best_per_movie(ratings, edges_arg(pairs, mode)),
            {m: oracle_best(ratings, pairs, m) for m in range(n)},
            "best_per_movie",
            case,
        )
        static = solution.StaticComponentIndex(ratings, edges_arg(pairs, mode))
        uf = solution.SimilarMovieIndex(ratings, edges_arg(pairs, mode))
        for q in range(n):
            qcase = (ratings, pairs, q)
            want = oracle_best(ratings, pairs, q)
            checked += self._check(
                solution.highest_rated_similar(ratings, edges_arg(pairs, mode), q),
                want,
                "highest_rated_similar",
                qcase,
            )
            checked += self._check(static.query(q), want, "StaticComponentIndex.query", qcase)
            checked += self._check(uf.query(q), want, "SimilarMovieIndex.query", qcase)
            checked += self._check(
                solution.highest_rated_direct_neighbor(ratings, edges_arg(pairs, mode), q),
                oracle_direct(ratings, pairs, q),
                "highest_rated_direct_neighbor",
                qcase,
            )
            for k_top in range(0, n + 2):
                checked += self._check(
                    solution.top_k_similar(ratings, edges_arg(pairs, mode), q, k_top),
                    oracle_top_k(ratings, pairs, q, k_top),
                    "top_k_similar",
                    (ratings, pairs, q, k_top),
                )
        # Online additions: the index built above keeps growing, and the model keeps a pair list.
        model = OracleIndex(ratings, pairs)
        added = []
        for a, b in extra_pairs:
            uf.add_similarity(a, b)
            model.add_similarity(a, b)
            added.append((a, b))
            for q in range(n):
                checked += self._check(
                    uf.query(q),
                    model.query(q),
                    "SimilarMovieIndex online",
                    (ratings, pairs, added, q),
                )
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # Edge cases first. An empty catalog has no valid query, so only the batch call runs.
        checked += self._check(solution.best_per_movie([], []), {}, "best_per_movie", ([], []))
        big = 10**18
        samples = [
            ([2.0, 3.5, 4.0, 1.0, 5.0], [(0, 1), (1, 2), (3, 4)], [(2, 3)]),
            ([7.0], [], [(0, 0)]),
            ([5, 9, 9, 9], [(0, 3), (3, 2), (2, 1)], []),
            ([1, 2], [(0, 0), (0, 1), (1, 0), (0, 1)], [(1, 1), (1, 0)]),
            ([1, 2], [(0, 0)], [(0, 0), (1, 0)]),
            ([3, 1, 4, 1, 5, 9], [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)], [(2, 4)]),
            ([-1.0, -5.0, -3.0], [(0, 1), (1, 2)], []),
            ([big, big + 1, -big, big + 1], [(0, 1), (1, 2), (2, 3)], [(3, 0)]),
            ([4] * 6, [(0, i) for i in range(1, 6)], [(5, 4)]),
            ([10, 4, 4, 1], [(0, 2), (2, 1), (1, 3)], []),
            ([9, 1, 8, 2], [(1, 3)], [(0, 2), (2, 1)]),
            ([1, 1.0, 2.5, -0.0, 0], [(0, 1), (3, 4), (2, 2)], [(1, 4), (2, 3)]),
            ([1, 8, 8, 9, 8, 8], [(0, 5), (5, 4), (4, 3), (3, 2), (2, 1)], []),
            ([0, 0, 0], [], [(0, 1), (1, 2), (2, 0)]),
        ]
        for i, (ratings, pairs, extra) in enumerate(samples):
            checked += self._check_graph(solution, ratings, pairs, i % 3, extra)

        def random_ratings(n):
            style = rng.randrange(4)
            if style == 0:
                return [rng.randint(0, 3) for _ in range(n)]
            if style == 1:
                return [rng.randint(-4, 4) / 2 for _ in range(n)]
            if style == 2:
                return [big + rng.randint(-2, 2) for _ in range(n)]
            return [-rng.randint(1, 5) for _ in range(n)]

        def random_pairs(n, count):
            return [(rng.randrange(n), rng.randrange(n)) for _ in range(count)]

        graphs = 0
        while checked < 500 or graphs < 300:
            n = rng.randint(1, 8)
            ratings = random_ratings(n)
            pairs = random_pairs(n, rng.randint(0, 2 * n))
            extra = random_pairs(n, rng.randint(0, n))
            checked += self._check_graph(solution, ratings, pairs, rng.randrange(3), extra)
            graphs += 1


if __name__ == "__main__":
    unittest.main()
