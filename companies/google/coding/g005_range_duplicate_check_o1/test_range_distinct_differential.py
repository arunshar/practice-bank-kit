"""Direct range scans for the constant-time duplicate checker."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle_distinct(a, l, r):
    return len(set(a[l:r + 1])) == (r - l + 1)


def oracle_within_k(a, k):
    if k <= 0:
        return False
    n = len(a)
    return any(a[i] == a[j] and j - i <= k for i in range(n) for j in range(i + 1, n))


class RangeDistinctDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        samples = [
            [],
            [1],
            [5, 5],
            [1, 2, 3, 1, 4],
            [-2, -2, 0],
            [7, 7, 7],
        ]
        for a in samples:
            for k in (-1, 0, 1, 2, len(a)):
                self.assertEqual(solution.has_duplicate_within_k(a, k), oracle_within_k(a, k), (a, k))
                checked += 1
            if not a:
                continue
            checker = solution.RangeDistinct(a)
            for l in range(len(a)):
                for r in range(l, len(a)):
                    self.assertEqual(checker.query(l, r), oracle_distinct(a, l, r), (a, l, r))
                    checked += 1
        while checked < 500:
            n = rng.randint(0, 8)
            a = [rng.choice([-3, -1, 0, 1, 1, 2, 4, 4]) for _ in range(n)]
            k = rng.randint(-1, n + 1)
            if solution.has_duplicate_within_k(a, k) != oracle_within_k(a, k):
                self.fail(f"within_k seed {SEED} {(a, k)}")
            if n:
                checker = solution.RangeDistinct(list(a))
                for _ in range(3):
                    l = rng.randrange(n)
                    r = rng.randrange(l, n)
                    if checker.query(l, r) != oracle_distinct(a, l, r):
                        self.fail(f"query seed {SEED} {(a, l, r)}")
                    i = rng.randrange(n)
                    a[i] = rng.choice([-5, 0, 1, 3, 9])
                    checker.update(i, a[i])
                    if checker.query(l, r) != oracle_distinct(a, l, r):
                        self.fail(f"update seed {SEED} {(a, i, l, r)}")
                    checked += 2
            checked += 1


if __name__ == "__main__":
    unittest.main()
