"""Tests for g145. Run: practicebank test g145 --target solution"""

import random
import unittest

from solution import (
    GoodSubarrayRanges,
    count_good_subarrays,
    running_totals,
    sum_good_subarrays,
    sum_step_subarrays,
)

SOURCE = [3, 5, 6, 7, 6]


def good_blocks(arr, step=1):
    """Every good block, checked pair by pair."""
    found = []
    for i in range(len(arr)):
        for j in range(i, len(arr)):
            block = arr[i : j + 1]
            steps = [b - a for a, b in zip(block, block[1:])]
            if all(s == step for s in steps) or all(s == -step for s in steps):
                found.append(block)
    return found


def brute_sum(arr, step=1):
    return sum(sum(block) for block in good_blocks(arr, step))


def random_walk(rng, longest, steps):
    """An array whose neighbors often differ by one of the given steps."""
    values = [rng.randint(-5, 5)]
    for _ in range(rng.randint(0, longest - 1)):
        values.append(values[-1] + rng.choice(steps))
    return values


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(sum_good_subarrays(SOURCE), 82)
        self.assertEqual(sum_good_subarrays([1, 2, 3]), 20)
        self.assertEqual(sum_good_subarrays([3, 2, 1]), 20)

    def test_source_list_of_blocks(self):
        expected = [[3], [5], [6], [7], [6], [5, 6], [6, 7], [5, 6, 7], [7, 6]]
        self.assertCountEqual(good_blocks(SOURCE), expected)

    def test_two_elements(self):
        self.assertEqual(sum_good_subarrays([1, 2]), 6)
        self.assertEqual(sum_good_subarrays([2, 1]), 6)
        self.assertEqual(sum_good_subarrays([2, 2]), 4)
        self.assertEqual(sum_good_subarrays([1, 3]), 4)

    def test_edges(self):
        self.assertEqual(sum_good_subarrays([]), 0)
        self.assertEqual(sum_good_subarrays([4]), 4)
        self.assertEqual(sum_good_subarrays([1]), 1)
        self.assertEqual(sum_good_subarrays([-1]), -1)
        self.assertEqual(sum_good_subarrays([1, 2, 1]), 10)
        self.assertEqual(sum_good_subarrays([-1, 0, 1]), 0)

    def test_one_long_run(self):
        n = 100_000
        low = 10**9 - n + 1
        run = list(range(low, low + n))
        expected = (run[0] + run[-1]) * n * (n + 1) * (n + 2) // 12
        self.assertGreater(expected, 2**63)
        self.assertEqual(sum_good_subarrays(run), expected)
        self.assertEqual(sum_good_subarrays(run[::-1]), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(145)
        for _ in range(600):
            arr = random_walk(rng, 14, [1, 1, 1, -1, -1, -1, 0, 2, -2])
            self.assertEqual(sum_good_subarrays(arr), brute_sum(arr), arr)


class AdversarialTests(unittest.TestCase):
    def test_every_step_turns_around(self):
        # Every pair of neighbors is good, and nothing longer is.
        n = 100_000
        arr = [0, 1] * (n // 2)
        self.assertEqual(sum_good_subarrays(arr), n // 2 + (n - 1))
        self.assertEqual(count_good_subarrays(arr), n + (n - 1))
        self.assertEqual(GoodSubarrayRanges(arr).total(1, n - 1), n // 2 + (n - 2))

    def test_slices_that_start_and_end_inside_long_runs(self):
        arr = [*range(-40, 41), *range(39, -31, -1), -30, -30, *range(-29, 30)]
        ranges = GoodSubarrayRanges(arr)
        for left in range(0, len(arr), 7):
            for right in range(left, len(arr), 5):
                expected = sum_good_subarrays(arr[left : right + 1])
                self.assertEqual(ranges.total(left, right), expected, (left, right))


class VariantTests(unittest.TestCase):
    def test_count(self):
        self.assertEqual(count_good_subarrays(SOURCE), 9)
        self.assertEqual(count_good_subarrays([]), 0)
        self.assertEqual(count_good_subarrays([8]), 1)
        self.assertEqual(count_good_subarrays([1, 2, 1]), 5)

    def test_step(self):
        self.assertEqual(sum_step_subarrays([1, 3, 5, 3], 2), 41)
        self.assertEqual(sum_step_subarrays([2, 2, 2], 0), 20)
        self.assertEqual(sum_step_subarrays([], 3), 0)
        self.assertEqual(sum_step_subarrays(SOURCE, 1), 82)
        with self.assertRaises(ValueError):
            sum_step_subarrays([1, 2], -1)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(300):
            arr = random_walk(rng, 12, [0, 0, 1, -1, 2, -2, 2, -2])
            self.assertEqual(count_good_subarrays(arr), len(good_blocks(arr)), arr)
            for step in range(4):
                self.assertEqual(
                    sum_step_subarrays(arr, step), brute_sum(arr, step), (arr, step)
                )


class RunningTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(list(running_totals(SOURCE)), [3, 8, 25, 63, 82])
        self.assertEqual(list(running_totals([])), [])

    def test_reads_one_value_at_a_time(self):
        def endless():
            value = 0
            while True:
                value += 1
                yield value

        totals = running_totals(endless())
        self.assertEqual([next(totals) for _ in range(3)], [1, 6, 20])

    def test_random_prefixes(self):
        rng = random.Random(3)
        for _ in range(200):
            arr = random_walk(rng, 12, [1, 1, -1, -1, 0, 2])
            expected = [brute_sum(arr[: i + 1]) for i in range(len(arr))]
            self.assertEqual(list(running_totals(arr)), expected, arr)


class RangeTests(unittest.TestCase):
    def test_source_array(self):
        ranges = GoodSubarrayRanges(SOURCE)
        self.assertEqual(ranges.total(0, 4), 82)
        self.assertEqual(ranges.total(1, 3), 60)
        self.assertEqual(ranges.total(2, 4), 45)
        self.assertEqual(ranges.total(3, 3), 7)

    def test_bad_slices(self):
        ranges = GoodSubarrayRanges(SOURCE)
        for left, right in ((-1, 2), (2, 1), (0, 5), (5, 5)):
            with self.subTest(left=left, right=right), self.assertRaises(IndexError):
                ranges.total(left, right)
        with self.assertRaises(IndexError):
            GoodSubarrayRanges([]).total(0, 0)

    def test_later_changes_to_the_input_do_not_matter(self):
        arr = [1, 2, 3]
        ranges = GoodSubarrayRanges(arr)
        arr[1] = 50
        self.assertEqual(ranges.total(0, 2), 20)

    def test_every_slice_of_random_arrays(self):
        rng = random.Random(4)
        for _ in range(150):
            arr = random_walk(rng, 11, [1, 1, 1, -1, -1, -1, 0, 2])
            ranges = GoodSubarrayRanges(arr)
            for left in range(len(arr)):
                for right in range(left, len(arr)):
                    self.assertEqual(
                        ranges.total(left, right),
                        brute_sum(arr[left : right + 1]),
                        (arr, left, right),
                    )


if __name__ == "__main__":
    unittest.main()
