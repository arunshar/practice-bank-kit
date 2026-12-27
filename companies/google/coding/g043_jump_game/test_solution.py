"""Tests for g043 Jump Game. Run: practicebank test g043 --target solution"""

import random
import unittest
from collections import deque

from solution import (
    StreamingJump,
    can_jump,
    can_jump_backward,
    can_reach_binary,
    can_reach_zero,
    min_jumps,
    min_jumps_equal_values,
    min_jumps_path,
)


# ---------- Brute-force references (plain BFS over explicit edges) ----------

def bfs_dist(n, neighbors, start=0):
    dist = [-1] * n
    if n == 0:
        return dist
    dist[start] = 0
    q = deque([start])
    while q:
        i = q.popleft()
        for j in neighbors(i):
            if 0 <= j < n and dist[j] == -1:
                dist[j] = dist[i] + 1
                q.append(j)
    return dist


def brute_min_jumps(nums):
    n = len(nums)
    if n <= 1:
        return 0
    return bfs_dist(n, lambda i: range(i + 1, i + nums[i] + 1))[n - 1]


def brute_can_jump(nums):
    return len(nums) <= 1 or brute_min_jumps(nums) != -1


def brute_reach_zero(arr, start):
    n = len(arr)
    dist = bfs_dist(n, lambda i: (i + arr[i], i - arr[i]), start)
    return any(dist[i] != -1 and arr[i] == 0 for i in range(n))


def brute_equal_values(arr):
    n = len(arr)
    if n <= 1:
        return 0
    return bfs_dist(
        n, lambda i: [i - 1, i + 1] + [j for j in range(n) if arr[j] == arr[i]]
    )[n - 1]


def brute_binary(s, lo, hi):
    n = len(s)
    if n == 0 or s[0] != "0":
        return False
    dist = bfs_dist(
        n, lambda i: [j for j in range(i + lo, i + hi + 1) if j < n and s[j] == "0"]
    )
    return dist[n - 1] != -1


class TestBase(unittest.TestCase):
    def test_record_examples(self):
        self.assertTrue(can_jump([2, 3, 1, 1, 4]))
        self.assertFalse(can_jump([3, 2, 1, 0, 4]))
        self.assertTrue(can_jump_backward([2, 3, 1, 1, 4]))
        self.assertFalse(can_jump_backward([3, 2, 1, 0, 4]))

    def test_edges(self):
        for f in (can_jump, can_jump_backward):
            self.assertTrue(f([]))
            self.assertTrue(f([0]))
            self.assertTrue(f([5]))
            self.assertFalse(f([0, 1]))
            self.assertTrue(f([1, 0]))
            self.assertTrue(f([0] * 1 + [0] * 0))
            self.assertFalse(f([1, 0, 0]))
            self.assertTrue(f([2, 0, 0]))

    def test_large_values_and_size(self):
        big = [10 ** 5] + [0] * (10 ** 4 - 1)
        self.assertTrue(can_jump(big))
        self.assertTrue(can_jump_backward(big))
        ones = [1] * 10 ** 4
        self.assertTrue(can_jump(ones))
        self.assertEqual(min_jumps(ones), 10 ** 4 - 1)
        wall = [1] * 5000 + [0] + [1] * 4999
        self.assertFalse(can_jump(wall))
        self.assertEqual(min_jumps(wall), -1)


class TestMinJumps(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_jumps([2, 3, 1, 1, 4]), 2)
        self.assertEqual(min_jumps([2, 3, 0, 1, 4]), 2)
        self.assertEqual(min_jumps([3, 2, 1, 0, 4]), -1)

    def test_edges(self):
        self.assertEqual(min_jumps([]), 0)
        self.assertEqual(min_jumps([0]), 0)
        self.assertEqual(min_jumps([1, 0]), 1)
        self.assertEqual(min_jumps([0, 1]), -1)
        self.assertEqual(min_jumps([10 ** 5, 1, 1]), 1)

    def test_path(self):
        self.assertEqual(min_jumps_path([2, 3, 1, 1, 4]), [0, 1, 4])
        self.assertEqual(min_jumps_path([0]), [0])
        self.assertIsNone(min_jumps_path([3, 2, 1, 0, 4]))
        self.assertIsNone(min_jumps_path([]))


class TestOtherVariants(unittest.TestCase):
    def test_reach_zero(self):
        self.assertTrue(can_reach_zero([4, 2, 3, 0, 3, 1, 2], 5))
        self.assertTrue(can_reach_zero([4, 2, 3, 0, 3, 1, 2], 0))
        self.assertFalse(can_reach_zero([3, 0, 2, 1, 2], 2))
        self.assertTrue(can_reach_zero([0], 0))
        self.assertFalse(can_reach_zero([1], 0))
        self.assertFalse(can_reach_zero([], 0))

    def test_equal_values(self):
        self.assertEqual(min_jumps_equal_values([100, -23, -23, 404, 100, 23, 23, 23, 3, 404]), 3)
        self.assertEqual(min_jumps_equal_values([7, 6, 9, 6, 9, 6, 9, 7]), 1)
        self.assertEqual(min_jumps_equal_values([7]), 0)
        self.assertEqual(min_jumps_equal_values([]), 0)
        self.assertEqual(min_jumps_equal_values([5] * 10 ** 4), 1)

    def test_binary(self):
        self.assertTrue(can_reach_binary("011010", 2, 3))
        self.assertFalse(can_reach_binary("01101110", 2, 3))
        self.assertTrue(can_reach_binary("0", 1, 1))
        self.assertFalse(can_reach_binary("01", 1, 1))
        self.assertFalse(can_reach_binary("", 1, 1))
        self.assertTrue(can_reach_binary("0" * 10 ** 4, 1, 10 ** 4))

    def test_streaming(self):
        sj = StreamingJump()
        self.assertFalse(sj.reachable())
        got = [sj.push(v) for v in [3, 2, 1, 0, 4]]
        self.assertEqual(got, [True, True, True, True, False])
        self.assertFalse(sj.reachable())
        sj2 = StreamingJump()
        self.assertEqual([sj2.push(v) for v in [2, 3, 1, 1, 4]], [True] * 5)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(43)
        for _ in range(1500):
            n = rng.randint(1, 14)
            nums = [rng.randint(0, 4) for _ in range(n)]
            self.assertEqual(can_jump(nums), brute_can_jump(nums), nums)
            self.assertEqual(can_jump_backward(nums), brute_can_jump(nums), nums)
            self.assertEqual(min_jumps(nums), brute_min_jumps(nums), nums)
            path = min_jumps_path(nums)
            best = brute_min_jumps(nums)
            if best == -1:
                self.assertIsNone(path)
            else:
                self.assertEqual(len(path) - 1, best, nums)
                self.assertEqual(path[0], 0)
                self.assertEqual(path[-1], n - 1)
                for a, b in zip(path, path[1:]):
                    self.assertTrue(a < b <= a + nums[a], (nums, path))
            sj = StreamingJump()
            for k, v in enumerate(nums):
                self.assertEqual(sj.push(v), brute_can_jump(nums[: k + 1]))

            arr = [rng.randint(0, 5) for _ in range(n)]
            start = rng.randrange(n)
            self.assertEqual(can_reach_zero(arr, start), brute_reach_zero(arr, start))

            vals = [rng.randint(-2, 2) for _ in range(n)]
            self.assertEqual(min_jumps_equal_values(vals), brute_equal_values(vals), vals)

            s = "0" + "".join(rng.choice("0011") for _ in range(n - 1))
            lo = rng.randint(1, 4)
            hi = rng.randint(lo, 6)
            self.assertEqual(can_reach_binary(s, lo, hi), brute_binary(s, lo, hi), (s, lo, hi))


class TestAdversarialReview(unittest.TestCase):
    def test_all_ones_long_path(self):
        nums = [1] * 10 ** 4
        self.assertEqual(min_jumps(nums), 10 ** 4 - 1)
        path = min_jumps_path(nums)
        self.assertEqual(path, list(range(10 ** 4)))

    def test_late_block_and_overshoot(self):
        nums = [1] * 9998 + [0, 0]
        self.assertFalse(can_jump(nums))
        self.assertEqual(min_jumps(nums), -1)
        self.assertIsNone(min_jumps_path(nums))
        self.assertEqual(min_jumps([10 ** 5, 0, 0, 0]), 1)
        self.assertEqual(min_jumps_path([10 ** 5, 0, 0, 0]), [0, 3])

    def test_equal_values_large_group_is_linear(self):
        arr = [7] * 50000 + [8]
        self.assertEqual(min_jumps_equal_values(arr), 2)
        self.assertEqual(min_jumps_equal_values([7] * 50000), 1)

    def test_streaming_ties_with_frontier(self):
        sj = StreamingJump()
        self.assertEqual([sj.push(v) for v in [1, 1, 0, 5]], [True, True, True, False])


if __name__ == "__main__":
    unittest.main()
