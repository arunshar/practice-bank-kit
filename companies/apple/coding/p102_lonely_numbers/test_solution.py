import random
import unittest

from solution import (
    LonelyTracker,
    find_lonely_numbers,
    find_lonely_numbers_restricted,
    find_lonely_numbers_within,
)


def brute(nums, k=1):
    """Check every value against every other item of the list."""
    result = []
    for i, n in enumerate(nums):
        others = nums[:i] + nums[i + 1:]
        if all(m != n and abs(m - n) > k for m in others):
            result.append(n)
    return sorted(result)


def tracked(nums):
    tracker = LonelyTracker()
    for x in nums:
        tracker.add(x)
    return tracker.lonely()


BASE = (find_lonely_numbers, find_lonely_numbers_restricted, tracked)

CASES = [
    ([1, 3, 5, 7], [1, 3, 5, 7]),
    ([1, 2, 5, 7], [5, 7]),
    ([4, 4, 7, 9], [7, 9]),
    ([5, 5, 6], []),
    ([], []),
    ([0], [0]),
    ([3, 3], []),
    ([3, 3, 3], []),
    ([9, 1, 5], [1, 5, 9]),
    ([2, 1], []),
    ([6, 8, 7], []),
    ([4, 6, 6], [4]),
    ([-3, -1, 0, 4], [-3, 4]),
    ([-1, 1], [-1, 1]),
    ([10**9, -10**9], [-10**9, 10**9]),
    ([10**9 - 1, 10**9], []),
]


class BaseTests(unittest.TestCase):
    def test_cases(self):
        for fn in BASE:
            for nums, expected in CASES:
                with self.subTest(fn=fn.__name__, nums=nums):
                    self.assertEqual(fn(list(nums)), expected)

    def test_input_unchanged(self):
        for fn in (find_lonely_numbers, find_lonely_numbers_restricted):
            nums = [9, 2, 2, 5]
            fn(nums)
            self.assertEqual(nums, [9, 2, 2, 5])

    def test_bad_items(self):
        for fn in BASE:
            for bad in ([1.0], ["1"], [True], [None], [3, 2.5]):
                with self.subTest(fn=fn.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        fn(bad)

    def test_large_input(self):
        nums = list(range(0, 200000, 2))
        for fn in BASE:
            self.assertEqual(fn(nums[::-1]), nums)


class GapTests(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(find_lonely_numbers_within([1, 4], 3), [])
        self.assertEqual(find_lonely_numbers_within([1, 5], 3), [1, 5])
        self.assertEqual(find_lonely_numbers_within([1, 4, 20], 3), [20])
        self.assertEqual(find_lonely_numbers_within([2, 2, 3], 0), [3])
        self.assertEqual(find_lonely_numbers_within([3, 2, 2], 0), [3])
        self.assertEqual(find_lonely_numbers_within([1, 2, 2], 0), [1])
        self.assertEqual(find_lonely_numbers_within([], 5), [])

    def test_bad_k(self):
        for bad in (-1, 1.5, True, None):
            with self.subTest(k=bad):
                with self.assertRaises(ValueError):
                    find_lonely_numbers_within([1, 2], bad)

    def test_bad_item(self):
        with self.assertRaises(ValueError):
            find_lonely_numbers_within([1, "2"], 1)


class TrackerTests(unittest.TestCase):
    def test_status_changes(self):
        tracker = LonelyTracker()
        self.assertEqual(tracker.lonely(), [])
        for value, expected in [(5, [5]), (8, [5, 8]), (6, [8]),
                                (8, []), (1, [1]), (3, [1, 3]), (2, [])]:
            tracker.add(value)
            self.assertEqual(tracker.lonely(), expected)

    def test_initial_values(self):
        self.assertEqual(LonelyTracker([4, 4, 7, 9]).lonely(), [7, 9])

    def test_rejected_value_changes_nothing(self):
        tracker = LonelyTracker([1])
        for bad in (2.0, True, "2"):
            with self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.lonely(), [1])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(102)
        for _ in range(1500):
            span = rng.choice([3, 8, 30])
            nums = [rng.randint(-span, span) for _ in range(rng.randint(0, 14))]
            expected = brute(nums)
            for fn in BASE:
                self.assertEqual(fn(list(nums)), expected, (fn.__name__, nums))
            k = rng.randint(0, 5)
            self.assertEqual(find_lonely_numbers_within(nums, k),
                             brute(nums, k), (nums, k))

    def test_tracker_after_every_add(self):
        rng = random.Random(7)
        for _ in range(300):
            tracker = LonelyTracker()
            seen = []
            for _ in range(20):
                value = rng.randint(-6, 6)
                tracker.add(value)
                seen.append(value)
                self.assertEqual(tracker.lonely(), brute(seen), seen)


class AdversarialTests(unittest.TestCase):
    def test_repeated_neighbor_on_each_side(self):
        for nums, expected in (([-1, -1, 0, 2], [2]), ([1, 1, 0, -2], [-2]),
                               ([7, 6, 6, 8, 8], []), ([0, -10**9, 10**9, 0], [-10**9, 10**9])):
            for fn in BASE:
                with self.subTest(fn=fn.__name__, nums=nums):
                    self.assertEqual(fn(list(nums)), expected)

    def test_huge_gap_parameter(self):
        self.assertEqual(find_lonely_numbers_within([-10**9, 10**9], 2 * 10**9 - 1), [-10**9, 10**9])
        self.assertEqual(find_lonely_numbers_within([-10**9, 10**9], 2 * 10**9), [])
        self.assertEqual(find_lonely_numbers_within([5], 10**18), [5])


if __name__ == "__main__":
    unittest.main()
