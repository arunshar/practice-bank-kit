"""Tests for g010 Russian doll envelopes."""

import random
import unittest
from functools import lru_cache
from itertools import product

from solution import (
    length_of_lis,
    longest_mountain_subsequence,
    max_boxes_3d,
    max_envelopes,
    max_envelopes_chain,
    max_envelopes_non_strict,
    max_envelopes_rotatable,
)


def brute_chain(items, fits):
    """Longest path in the 'fits inside' DAG by memoized DFS, no sorting trick."""
    items = [tuple(x) for x in items]
    n = len(items)

    @lru_cache(maxsize=None)
    def best(i):
        return 1 + max((best(j) for j in range(n) if fits(items[i], items[j])), default=0)

    return max((best(i) for i in range(n)), default=0)


def strict2(a, b):
    return a[0] < b[0] and a[1] < b[1]


def brute_rot(envs):
    # Try every orientation choice exhaustively for tiny inputs.
    best = 0
    for flips in product([False, True], repeat=len(envs)):
        oriented = [(h, w) if f else (w, h) for (w, h), f in zip(envs, flips)]
        best = max(best, brute_chain(oriented, strict2))
    return best


def brute_non_strict(envs):
    # Non-strict nesting allows equal envelopes, so a DAG needs a tie break by index.
    items = [tuple(e) for e in envs]
    n = len(items)
    order = sorted(range(n), key=lambda i: items[i])

    @lru_cache(maxsize=None)
    def best(p):
        i = order[p]
        return 1 + max(
            (best(q) for q in range(p + 1, n)
             if items[i][0] <= items[order[q]][0] and items[i][1] <= items[order[q]][1]),
            default=0,
        )

    return max((best(p) for p in range(n)), default=0)


def brute_lis(nums):
    n = len(nums)
    best = 0
    for mask in range(1 << n):
        seq = [nums[i] for i in range(n) if mask >> i & 1]
        if all(seq[k] < seq[k + 1] for k in range(len(seq) - 1)):
            best = max(best, len(seq))
    return best


def brute_mountain(nums):
    n = len(nums)
    best = 0
    for mask in range(1 << n):
        seq = [nums[i] for i in range(n) if mask >> i & 1]
        m = len(seq)
        for p in range(1, m - 1):
            if all(seq[k] < seq[k + 1] for k in range(p)) and all(
                seq[k] > seq[k + 1] for k in range(p, m - 1)
            ):
                best = max(best, m)
    return best


def is_valid_chain(chain, envs):
    pool = [tuple(e) for e in envs]
    for e in chain:
        if e not in pool:
            return False
        pool.remove(e)
    return all(strict2(chain[i], chain[i + 1]) for i in range(len(chain) - 1))


class TestBase(unittest.TestCase):
    def test_reference_example(self):
        self.assertEqual(max_envelopes([[5, 4], [6, 4], [6, 7], [2, 3]]), 3)

    def test_empty(self):
        self.assertEqual(max_envelopes([]), 0)
        self.assertEqual(max_envelopes_chain([]), [])

    def test_single(self):
        self.assertEqual(max_envelopes([[7, 9]]), 1)

    def test_all_equal(self):
        self.assertEqual(max_envelopes([[1, 1]] * 3), 1)

    def test_width_ties_do_not_chain(self):
        self.assertEqual(max_envelopes([[1, 1], [1, 2], [1, 3], [1, 4]]), 1)

    def test_height_ties_do_not_chain(self):
        self.assertEqual(max_envelopes([[1, 5], [2, 5], [3, 5]]), 1)

    def test_bank_example(self):
        self.assertEqual(max_envelopes([[4, 5], [4, 6], [6, 7], [2, 3], [1, 1]]), 4)

    def test_large_values(self):
        big = 10 ** 9
        self.assertEqual(max_envelopes([[big, big], [1, 1], [big - 1, big - 1]]), 3)

    def test_long_chain(self):
        envs = [[i, i] for i in range(1, 20001)]
        random.Random(1).shuffle(envs)
        self.assertEqual(max_envelopes(envs), 20000)


class TestVariants(unittest.TestCase):
    def test_chain_example(self):
        envs = [[5, 4], [6, 4], [6, 7], [2, 3]]
        chain = max_envelopes_chain(envs)
        self.assertEqual(len(chain), 3)
        self.assertTrue(is_valid_chain(chain, envs))

    def test_rotation(self):
        # [3,1] rotated to [1,3] fits inside [2,4].
        self.assertEqual(max_envelopes([[3, 1], [2, 4]]), 1)
        self.assertEqual(max_envelopes_rotatable([[3, 1], [2, 4]]), 2)

    def test_non_strict(self):
        self.assertEqual(max_envelopes_non_strict([[1, 1]] * 3), 3)
        self.assertEqual(max_envelopes_non_strict([[1, 2], [2, 1]]), 1)
        self.assertEqual(max_envelopes_non_strict([]), 0)

    def test_boxes(self):
        self.assertEqual(max_boxes_3d([[1, 1, 1], [2, 2, 2], [2, 3, 3], [3, 3, 3]]), 3)
        self.assertEqual(max_boxes_3d([]), 0)

    def test_lis(self):
        self.assertEqual(length_of_lis([10, 9, 2, 5, 3, 7, 101, 18]), 4)
        self.assertEqual(length_of_lis([7, 7, 7]), 1)
        self.assertEqual(length_of_lis([]), 0)

    def test_mountain(self):
        self.assertEqual(longest_mountain_subsequence([1, 3, 5, 4, 2]), 5)
        self.assertEqual(longest_mountain_subsequence([1, 2, 3]), 0)
        self.assertEqual(longest_mountain_subsequence([2, 1, 1, 5, 6, 2, 3, 1]), 5)
        self.assertEqual(longest_mountain_subsequence([]), 0)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(300):
            n = rng.randint(0, 9)
            envs = [[rng.randint(1, 5), rng.randint(1, 5)] for _ in range(n)]
            expect = brute_chain(envs, strict2)
            self.assertEqual(max_envelopes(envs), expect)
            chain = max_envelopes_chain(envs)
            self.assertEqual(len(chain), expect)
            self.assertTrue(is_valid_chain(chain, envs))
            self.assertEqual(max_envelopes_non_strict(envs), brute_non_strict(envs))
            if n <= 7:
                self.assertEqual(max_envelopes_rotatable(envs), brute_rot(envs))
            boxes = [[rng.randint(1, 4) for _ in range(3)] for _ in range(n)]
            self.assertEqual(
                max_boxes_3d(boxes),
                brute_chain(boxes, lambda a, b: all(x < y for x, y in zip(a, b))),
            )
            nums = [rng.randint(1, 6) for _ in range(rng.randint(0, 10))]
            self.assertEqual(length_of_lis(nums), brute_lis(nums))
            self.assertEqual(longest_mountain_subsequence(nums), brute_mountain(nums))



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_max_size_random_fast_and_chain_valid(self):
        import time
        rng = random.Random(354)
        envs = [[rng.randint(1, 10**9), rng.randint(1, 10**9)] for _ in range(100_000)]
        t0 = time.perf_counter()
        ans = max_envelopes(envs)
        chain = max_envelopes_chain(envs)
        self.assertLess(time.perf_counter() - t0, 5.0)
        self.assertEqual(len(chain), ans)
        self.assertTrue(all(strict2(chain[i], chain[i + 1]) for i in range(len(chain) - 1)))

    def test_one_huge_width_group(self):
        envs = [[7, h] for h in range(1, 100_001)]
        self.assertEqual(max_envelopes(envs), 1)
        self.assertEqual(len(max_envelopes_chain(envs)), 1)
        self.assertEqual(max_envelopes_non_strict(envs), 100_000)

    def test_staircase_with_ties(self):
        # Width ties with rising heights next to a strict staircase.
        envs = [[1, 1], [2, 2], [2, 3], [3, 3], [3, 4], [4, 5]]
        self.assertEqual(max_envelopes(envs), 4)  # (1,1)(2,2)(3,3)(4,5) or similar
        self.assertEqual(max_envelopes(envs), brute_chain(envs, strict2))

    def test_main_reads_json(self):
        import io
        import sys
        from solution import main
        old_in, old_out = sys.stdin, sys.stdout
        sys.stdin = io.StringIO('{"envelopes": [[5,4],[6,4],[6,7],[2,3]]}')
        sys.stdout = io.StringIO()
        try:
            main()
            out = sys.stdout.getvalue()
        finally:
            sys.stdin, sys.stdout = old_in, old_out
        self.assertEqual(out.strip(), "3")

if __name__ == "__main__":
    unittest.main()
