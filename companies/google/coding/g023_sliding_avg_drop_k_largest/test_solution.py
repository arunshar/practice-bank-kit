"""Tests for g023. Run: practicebank test g023 --target solution"""

import random
import unittest
from typing import List, Sequence

from solution import (
    StreamingDropKAverage,
    format_averages,
    sliding_avg_drop_k_largest,
    sliding_avg_drop_k_largest_heaps,
    sliding_trimmed_mean,
    solve_io,
)


def brute(nums: Sequence[int], w: int, k: int, j: int = 0) -> List[float]:
    """Sort every window, drop k largest and j smallest, average the rest."""
    out = []
    for s in range(len(nums) - w + 1):
        win = sorted(nums[s:s + w])
        kept = win[j:w - k]
        out.append(sum(kept) / len(kept))
    return out


def stream_all(nums: Sequence[int], w: int, k: int) -> List[float]:
    st = StreamingDropKAverage(w, k)
    res = [st.push(x) for x in nums]
    assert all(r is None for r in res[:w - 1])
    return [r for r in res[w - 1:]]  # type: ignore[misc]


ALL_IMPLS = (
    sliding_avg_drop_k_largest,
    sliding_avg_drop_k_largest_heaps,
    stream_all,
)


class TestExamples(unittest.TestCase):
    def test_reported_example(self):
        nums = [1, 5, 2, 4, 3]
        for f in ALL_IMPLS:
            got = f(nums, 3, 1)
            self.assertEqual(format_averages(got), "1.500000 3.000000 2.500000")

    def test_io_format(self):
        self.assertEqual(solve_io("5 3 1\n1 5 2 4 3\n"),
                         "1.500000 3.000000 2.500000")


class TestEdgeCases(unittest.TestCase):
    def check(self, nums, w, k):
        want = brute(nums, w, k)
        for f in ALL_IMPLS:
            got = f(nums, w, k)
            self.assertEqual(len(got), len(want))
            for a, b in zip(got, want):
                self.assertAlmostEqual(a, b, places=9)

    def test_single_element(self):
        self.check([7], 1, 0)

    def test_k_zero_is_plain_moving_average(self):
        self.check([3, -1, 4, 1, 5, 9, 2, 6], 3, 0)

    def test_k_is_w_minus_one_gives_window_min(self):
        nums = [5, 3, 8, 1, 9, 2]
        got = sliding_avg_drop_k_largest(nums, 3, 2)
        self.assertEqual(got, [3.0, 1.0, 1.0, 1.0])
        self.check(nums, 3, 2)

    def test_window_equals_n(self):
        self.check([4, 4, 1, 9, 0], 5, 2)

    def test_all_ties(self):
        self.check([2] * 10, 4, 2)

    def test_duplicates_of_max_counted_by_occurrence(self):
        # Window [9, 9, 1] with k=1 drops one 9, so the mean is (9 + 1) / 2.
        got = sliding_avg_drop_k_largest([9, 9, 1], 3, 1)
        self.assertEqual(got, [5.0])
        self.check([9, 9, 1, 9, 9, 9, 1], 3, 1)

    def test_large_and_negative_values(self):
        big = 10 ** 9
        nums = [big, -big, big, big, -big, 0, big - 1]
        for w in range(1, len(nums) + 1):
            for k in range(w):
                self.check(nums, w, k)

    def test_exactness_with_large_sums(self):
        # 2000 copies of 10^9 averaged must print exactly.
        nums = [10 ** 9] * 2000
        got = sliding_avg_drop_k_largest(nums, 2000, 3)
        self.assertEqual(format_averages(got), "1000000000.000000")

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            sliding_avg_drop_k_largest([1, 2], 2, 2)
        with self.assertRaises(ValueError):
            sliding_avg_drop_k_largest([1, 2], 3, 0)
        with self.assertRaises(ValueError):
            sliding_avg_drop_k_largest_heaps([], 1, 0)
        with self.assertRaises(ValueError):
            StreamingDropKAverage(2, 2)


class TestTrimmedVariant(unittest.TestCase):
    def test_trimmed_small_case(self):
        # Window [1,5,2,4,3], drop 1 largest and 1 smallest: mean of 2,3,4 = 3.
        self.assertEqual(sliding_trimmed_mean([1, 5, 2, 4, 3], 5, 1, 1), [3.0])

    def test_trimmed_invalid(self):
        with self.assertRaises(ValueError):
            sliding_trimmed_mean([1, 2, 3], 3, 1, 2)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20261211)
        for _ in range(400):
            n = rng.randint(1, 40)
            w = rng.randint(1, n)
            k = rng.randint(0, w - 1)
            lo, hi = rng.choice([(-3, 3), (-10 ** 9, 10 ** 9), (0, 1)])
            nums = [rng.randint(lo, hi) for _ in range(n)]
            want = brute(nums, w, k)
            for f in ALL_IMPLS:
                got = f(nums, w, k)
                self.assertEqual(format_averages(got), format_averages(want),
                                 msg=f"{f.__name__} {nums} w={w} k={k}")
            j = rng.randint(0, w - 1 - k)
            got_t = sliding_trimmed_mean(nums, w, k, j)
            want_t = brute(nums, w, k, j)
            self.assertEqual(format_averages(got_t), format_averages(want_t))

    def test_medium_size_agreement(self):
        rng = random.Random(7)
        nums = [rng.randint(-1000, 1000) for _ in range(20000)]
        a = sliding_avg_drop_k_largest(nums, 500, 37)
        b = sliding_avg_drop_k_largest_heaps(nums, 500, 37)
        self.assertEqual(format_averages(a), format_averages(b))


class TestAdversarial(unittest.TestCase):
    def test_stream_memory_stays_bounded(self):
        # Increasing stream: the oldest value is the smallest and sits deep in
        # the 'rest' max-heap, so without compaction stale entries pile up.
        st = StreamingDropKAverage(10, 1)
        for x in range(20000):
            st.push(x)
        split = st._split
        self.assertLessEqual(len(split.rest), 2 * 10 + 16)
        self.assertLessEqual(len(split.top), 2 * 10 + 16)
        self.assertEqual(st.push(20000), sum(range(19991, 20000)) / 9)

    def test_decreasing_stream_bounded_and_correct(self):
        nums = list(range(5000, 0, -1))
        got = stream_all(nums, 7, 3)
        self.assertEqual(format_averages(got), format_averages(brute(nums, 7, 3)))
        st = StreamingDropKAverage(7, 3)
        for x in nums:
            st.push(x)
        self.assertLessEqual(len(st._split.top) + len(st._split.rest), 2 * 7 + 32)

    def test_ties_at_the_split_boundary(self):
        # Many equal values straddle the k-largest boundary.
        nums = [5, 5, 5, 1, 5, 5, 9, 5, 5, 1]
        for w in range(1, len(nums) + 1):
            for k in range(w):
                want = format_averages(brute(nums, w, k))
                for f in ALL_IMPLS:
                    self.assertEqual(format_averages(f(nums, w, k)), want)

    def test_full_scale_runs(self):
        rng = random.Random(11)
        n = 200000
        nums = [rng.randint(-10 ** 9, 10 ** 9) for _ in range(n)]
        a = sliding_avg_drop_k_largest_heaps(nums, 1000, 250)
        self.assertEqual(len(a), n - 1000 + 1)
        # Spot-check a few windows against sorting.
        for s in (0, 12345, n - 1000):
            win = sorted(nums[s:s + 1000])[:750]
            self.assertAlmostEqual(a[s], sum(win) / 750, places=6)


if __name__ == "__main__":
    unittest.main()
