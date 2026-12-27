"""Tests for m006: k-th largest element of an unsorted array."""
import itertools
import random
import unittest
from collections import Counter

from solution import (
    KthLargestStream,
    kth_largest,
    kth_largest_distinct,
    kth_largest_guaranteed,
    kth_largest_in_place,
    kth_largest_one_pass,
    kth_smallest,
)

BASE = [7, 2, 9, 4, 9, 1]


def on_copy(nums, k):
    return kth_largest_in_place(list(nums), k)


def from_generator(nums, k):
    return kth_largest_one_pass((value for value in nums), k)


# Every function here must agree on the base contract.
SAME_CONTRACT = [
    ("kth_largest", kth_largest),
    ("kth_largest_in_place", on_copy),
    ("kth_largest_one_pass", from_generator),
    ("kth_largest_guaranteed", kth_largest_guaranteed),
]


def brute_largest(nums, k):
    """Remove the maximum k - 1 times, then read the maximum."""
    left = list(nums)
    for _ in range(k - 1):
        left.remove(max(left))
    return max(left)


class CountedInt(int):
    """An int that counts comparisons and stops the test when there are too many."""

    count = 0
    budget = 0

    def _tick(self):
        CountedInt.count += 1
        if CountedInt.count > CountedInt.budget:
            raise AssertionError("far too many comparisons for this input size")

    def __lt__(self, other):
        self._tick()
        return int(self) < int(other)

    def __gt__(self, other):
        self._tick()
        return int(self) > int(other)

    def __le__(self, other):
        self._tick()
        return int(self) <= int(other)

    def __ge__(self, other):
        self._tick()
        return int(self) >= int(other)

    def __eq__(self, other):
        self._tick()
        return int(self) == int(other)

    def __ne__(self, other):
        self._tick()
        return int(self) != int(other)

    __hash__ = int.__hash__


class BaseContract(unittest.TestCase):
    def check_all(self, nums, k, expected):
        for name, function in SAME_CONTRACT:
            with self.subTest(function=name, k=k, nums=nums[:12]):
                self.assertEqual(function(nums, k), expected)

    def test_examples(self):
        for k, expected in [(1, 9), (2, 9), (3, 7), (6, 1)]:
            self.check_all(BASE, k, expected)
        self.check_all([-5, -1, -3], 3, -5)
        self.check_all([42], 1, 42)

    def test_every_position(self):
        for k, expected in enumerate([9, 9, 7, 4, 2, 1], start=1):
            self.check_all(BASE, k, expected)

    def test_all_equal(self):
        for k in range(1, 6):
            self.check_all([3] * 5, k, 3)

    def test_ties_around_the_answer(self):
        for k, expected in enumerate([5, 5, 5, 2, 2, 0], start=1):
            self.check_all([5, 2, 5, 0, 2, 5], k, expected)

    def test_large_magnitudes(self):
        self.check_all([10**30, -10**30, 0], 2, 0)

    def test_bad_k_raises(self):
        for name, function in SAME_CONTRACT:
            for nums, k in [([], 1), ([], 0), ([1, 2], 3), ([1, 2], 0),
                            ([1, 2], -1), ([1, 2], 1.0), ([1, 2], True),
                            ([1, 2], "1"), ([1, 2], None)]:
                with self.subTest(function=name, nums=nums, k=k):
                    with self.assertRaises(ValueError):
                        function(nums, k)

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(600):
            size = rng.randint(1, 40)
            spread = rng.choice([1, 3, 50])
            nums = [rng.randint(-spread, spread) for _ in range(size)]
            k = rng.randint(1, size)
            self.check_all(nums, k, brute_largest(nums, k))

    def test_medium_sizes_against_sorting(self):
        rng = random.Random(60)
        for size in (99, 500, 2001):
            nums = [rng.randint(-size, size) for _ in range(size)]
            ordered = sorted(nums, reverse=True)
            for k in (1, 2, size // 2, size - 1, size):
                self.check_all(nums, k, ordered[k - 1])


class SmallAndExtremeCases(unittest.TestCase):
    def test_every_short_list_over_three_values(self):
        for size in range(1, 6):
            for nums in itertools.product((-1, 0, 1), repeat=size):
                ordered = sorted(nums, reverse=True)
                for k in range(1, size + 1):
                    for name, function in SAME_CONTRACT:
                        if function(list(nums), k) != ordered[k - 1]:
                            self.fail(f"{name} is wrong for {nums}, k={k}")

    def test_every_position_at_sizes_nine_to_sixteen(self):
        rng = random.Random(106)
        for size in range(9, 17):
            for spread in (1, 4, 100):
                nums = [rng.randint(-spread, spread) for _ in range(size)]
                ordered = sorted(nums, reverse=True)
                for k in range(1, size + 1):
                    for name, function in SAME_CONTRACT:
                        with self.subTest(function=name, nums=nums, k=k):
                            self.assertEqual(function(nums, k), ordered[k - 1])

    def test_enormous_k(self):
        for name, function in SAME_CONTRACT:
            with self.subTest(function=name), self.assertRaises(ValueError):
                function([1, 2, 3], 10**30)
        self.assertIsNone(KthLargestStream(10**30, [1, 2]).add(3))


class InputHandling(unittest.TestCase):
    def test_input_stays_unchanged(self):
        for function in (kth_largest, kth_smallest, kth_largest_distinct,
                         kth_largest_guaranteed, kth_largest_one_pass):
            nums = list(range(12)) + [3, 3]
            before = list(nums)
            with self.subTest(function=function.__name__):
                function(nums, 4)
                self.assertEqual(nums, before)

    def test_tuple_input(self):
        self.assertEqual(kth_largest((4, 8, 6), 2), 6)

    def test_in_place_keeps_the_same_values(self):
        rng = random.Random(16)
        for _ in range(200):
            nums = [rng.randint(0, 6) for _ in range(rng.randint(1, 20))]
            before = Counter(nums)
            kth_largest_in_place(nums, rng.randint(1, len(nums)))
            self.assertEqual(Counter(nums), before)

    def test_in_place_bad_k_leaves_the_list(self):
        nums = [2, 3, 1]
        for k in (0, -1, 4):
            with self.assertRaises(ValueError):
                kth_largest_in_place(nums, k)
            self.assertEqual(nums, [2, 3, 1])


class AmountOfWork(unittest.TestCase):
    def test_hard_input_orders(self):
        size = 3000
        half = size // 2
        shapes = {
            "constant": [5] * size,
            "ascending": list(range(size)),
            "descending": list(range(size, 0, -1)),
            "two values": [i % 2 for i in range(size)],
            "up then down": list(range(half)) + list(range(half, 0, -1)),
        }
        for shape, raw in shapes.items():
            ordered = sorted(raw, reverse=True)
            for name, function in SAME_CONTRACT:
                for k in (1, half, size):
                    with self.subTest(shape=shape, function=name, k=k):
                        nums = [CountedInt(value) for value in raw]
                        CountedInt.count = 0
                        CountedInt.budget = 100 * size
                        result = int(function(nums, k))
                        self.assertEqual(result, ordered[k - 1])


class SmallestAndDistinct(unittest.TestCase):
    def test_smallest_every_position(self):
        for k, expected in enumerate([1, 2, 4, 7, 9, 9], start=1):
            self.assertEqual(kth_smallest(BASE, k), expected)

    def test_smallest_random(self):
        rng = random.Random(26)
        for _ in range(300):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(1, 25))]
            k = rng.randint(1, len(nums))
            self.assertEqual(kth_smallest(nums, k), sorted(nums)[k - 1])

    def test_distinct_every_position(self):
        for k, expected in enumerate([9, 7, 4, 2, 1], start=1):
            self.assertEqual(kth_largest_distinct(BASE, k), expected)

    def test_distinct_random(self):
        rng = random.Random(36)
        for _ in range(300):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(1, 25))]
            unique = []
            for value in sorted(nums, reverse=True):
                if value not in unique:
                    unique.append(value)
            k = rng.randint(1, len(unique))
            self.assertEqual(kth_largest_distinct(nums, k), unique[k - 1])

    def test_bad_k_raises(self):
        for function in (kth_smallest, kth_largest_distinct):
            for nums, k in [([], 1), ([1, 2], 0), ([1, 2], -1), ([1, 2], 3),
                            ([1, 2], True), ([1, 2], 1.5)]:
                with self.subTest(function=function.__name__, nums=nums, k=k):
                    with self.assertRaises(ValueError):
                        function(nums, k)

    def test_distinct_counts_different_values_only(self):
        with self.assertRaises(ValueError):
            kth_largest_distinct([4, 4, 4], 2)


class Stream(unittest.TestCase):
    def test_example(self):
        stream = KthLargestStream(3, [5, 1])
        self.assertEqual([stream.add(v) for v in (4, 8, 2, 10)], [1, 4, 4, 5])

    def test_none_until_k_values(self):
        stream = KthLargestStream(3)
        self.assertEqual([stream.add(v) for v in (6, 6, 6, 7)], [None, None, 6, 6])

    def test_k_one_is_the_running_maximum(self):
        stream = KthLargestStream(1, [])
        self.assertEqual([stream.add(v) for v in (-4, -9, 0, 0, 3)], [-4, -4, 0, 0, 3])

    def test_initial_longer_than_k_and_unchanged(self):
        initial = [9, 1, 8, 2, 7]
        stream = KthLargestStream(2, initial)
        self.assertEqual(stream.add(0), 8)
        self.assertEqual(stream.add(10), 9)
        self.assertEqual(initial, [9, 1, 8, 2, 7])

    def test_streams_are_independent(self):
        first, second = KthLargestStream(1), KthLargestStream(1)
        first.add(100)
        self.assertEqual(second.add(1), 1)

    def test_bad_k_raises(self):
        for k in (0, -1, 1.0, True, None):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    KthLargestStream(k, [1, 2, 3])

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(150):
            k = rng.randint(1, 8)
            seen = [rng.randint(-6, 6) for _ in range(rng.randint(0, 12))]
            stream = KthLargestStream(k, seen)
            for _ in range(20):
                value = rng.randint(-6, 6)
                seen.append(value)
                expected = brute_largest(seen, k) if len(seen) >= k else None
                self.assertEqual(stream.add(value), expected)


if __name__ == "__main__":
    unittest.main()
