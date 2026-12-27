"""Score every pair by summing the slice and its middle, then pick the best pair by a full scan."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
BIG = 10 ** 9


def literal_score(arr, i, j):
    total = sum(arr[i:j + 1])
    middle = sum(arr[i + 1:j])
    return total - middle


def all_pairs(arr, min_gap=1):
    """Every pair (i, j, score) with j - i >= min_gap, listed in lexicographic order of (i, j)."""
    n = len(arr)
    return [(i, j, literal_score(arr, i, j)) for i in range(n) for j in range(i + min_gap, n)]


def oracle_pair(arr):
    pairs = all_pairs(arr)
    if not pairs:
        return None
    return min(pairs, key=lambda p: (-p[2], p[0], p[1]))


def oracle_gap(arr, d):
    pairs = all_pairs(arr, d)
    if not pairs:
        return None
    return min(pairs, key=lambda p: (-p[2], p[0], p[1]))


def oracle_sightseeing(arr):
    n = len(arr)
    pairs = [(i, j, arr[i] + arr[j] - (j - i)) for i in range(n) for j in range(i + 1, n)]
    return min(pairs, key=lambda p: (-p[2], p[0], p[1]))


def oracle_top_k(arr, k):
    if k <= 0:
        return []
    return sorted(all_pairs(arr), key=lambda p: (-p[2], p[0], p[1]))[:k]


def render(arr, rng):
    """Write 'n a0 a1 ...' with a random mix of spaces and newlines between tokens."""
    tokens = [str(len(arr))] + [str(x) for x in arr]
    out = []
    for t in tokens:
        out.append(t)
        out.append(rng.choice([" ", "\n", "  ", " \n"]))
    return "".join(out)


class EndpointPairDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # best_pair_min_gap is not called on fewer than two values. question.md says n >= 2
        # always holds and that the code raises ValueError below two values, but it also says
        # the gap variant returns None when no pair fits, so either answer meets the contract.
        for bad in ([], [7], [-BIG]):
            with self.assertRaises(ValueError, msg=f"best_endpoint_pair seed {SEED} {bad!r}"):
                solution.best_endpoint_pair(bad)
            with self.assertRaises(ValueError, msg=f"best_sightseeing_pair seed {SEED} {bad!r}"):
                solution.best_sightseeing_pair(bad)
            self.assertEqual(solution.top_k_pairs(bad, 3), [], f"top_k_pairs seed {SEED} {bad!r}")
            checked += 3
        for text in ("", "   \n ", "3 1 2", "2\n5", "1 4"):
            with self.assertRaises(ValueError, msg=f"solve seed {SEED} {text!r}"):
                solution.solve(text)
            checked += 1
        for d in (0, -1):
            with self.assertRaises(ValueError, msg=f"best_pair_min_gap seed {SEED} {([1, 2, 3], d)!r}"):
                solution.best_pair_min_gap([1, 2, 3], d)
            checked += 1
        stream = solution.StreamingBestPair()
        self.assertIsNone(stream.best())
        stream.add(5)
        self.assertIsNone(stream.best())
        checked += 2

        samples = [
            [3, -2, 7, 1, 5],
            [4, -9],
            [-5, -1, -3, -2],
            [1, 1, 1, 1],
            [5, 2, 5, 5],
            [3, 4, 3, 4],
            [2, 5, 2, 5, 0],
            [6, 0, 1, 1],
            [9, -5, -5, 1],
            [BIG, -BIG, BIG],
            [-BIG, -BIG],
            [-BIG] * 5,
            [BIG] * 4,
            [0, 0],
            [-1, BIG, -BIG, BIG - 1, BIG],
            # The second-best value repeats before a unique maximum, so the tie rule needs index 0.
            [3, 3, 9],
            [4, 4, 4, 9, 0],
            # arr[i] + i ties at indices 0 and 1, so the sightseeing tie rule needs index 0.
            [3, 2, 9],
            [1, 2, 1, 2],
        ]
        for arr in samples:
            checked += self._compare_all(solution, arr, rng, small_k=True)
            checked += self._compare_all(solution, arr, rng)

        # Random arrays. Small value ranges make many equal scores, so the tie rule is
        # exercised often. The loop runs at least 500 arrays, which is far more than
        # 500 comparisons because each array checks every function.
        cases = 0
        while cases < 500 or checked < 500:
            n = rng.randint(2, 9)
            roll = rng.random()
            if roll < 0.2:
                arr = [rng.choice([-BIG, BIG, BIG - 1, -BIG + 1, 0]) for _ in range(n)]
            elif roll < 0.6:
                arr = [rng.randint(-2, 2) for _ in range(n)]
            else:
                arr = [rng.randint(-4, 4) for _ in range(n)]
            checked += self._compare_all(solution, arr, rng, small_k=rng.random() < 0.5)
            cases += 1

    def _compare_all(self, solution, arr, rng, small_k=False):
        """Compare every public function on arr. small_k picks k below n + 2 for top_k_pairs."""
        checked = 0
        want = oracle_pair(arr)
        got = solution.best_endpoint_pair(list(arr))
        if got != want:
            self.fail(f"best_endpoint_pair seed {SEED} {arr!r}: got {got}, want {want}")
        got = solution.best_endpoint_value(list(arr))
        if got != want[2]:
            self.fail(f"best_endpoint_value seed {SEED} {arr!r}: got {got}, want {want[2]}")
        text = render(arr, rng)
        got = solution.solve(text)
        expect = f"{want[0]} {want[1]} {want[2]}"
        if got != expect:
            self.fail(f"solve seed {SEED} {text!r}: got {got!r}, want {expect!r}")
        checked += 3

        d = rng.randint(1, len(arr) + 1)
        got = solution.best_pair_min_gap(list(arr), d)
        want_gap = oracle_gap(arr, d)
        if got != want_gap:
            self.fail(f"best_pair_min_gap seed {SEED} {(arr, d)!r}: got {got}, want {want_gap}")
        checked += 1

        got = solution.best_sightseeing_pair(list(arr))
        want_sight = oracle_sightseeing(arr)
        if got != want_sight:
            self.fail(f"best_sightseeing_pair seed {SEED} {arr!r}: got {got}, want {want_sight}")
        checked += 1

        if small_k:
            k = rng.randint(0, len(arr) + 1)
        else:
            k = rng.randint(0, len(arr) * (len(arr) - 1) // 2 + 2)
        got = solution.top_k_pairs(list(arr), k)
        want_top = oracle_top_k(arr, k)
        if got != want_top:
            self.fail(f"top_k_pairs seed {SEED} {(arr, k)!r}: got {got}, want {want_top}")
        checked += 1

        stream = solution.StreamingBestPair()
        for t, x in enumerate(arr):
            stream.add(x)
            prefix = arr[:t + 1]
            want_stream = oracle_pair(prefix)
            got = stream.best()
            if got != want_stream:
                self.fail(f"StreamingBestPair seed {SEED} {prefix!r}: got {got}, want {want_stream}")
            checked += 1
        return checked


if __name__ == "__main__":
    unittest.main()
