import random
import unittest

from solution import (
    SlidingWindowMax,
    max_sliding_window,
    max_sliding_window_arrays,
    max_sliding_window_brute,
    min_sliding_window,
)

ARRAY_VERSIONS = (max_sliding_window, max_sliding_window_brute, max_sliding_window_arrays)
LINEAR_VERSIONS = (max_sliding_window, max_sliding_window_arrays)


def reference(nums, k, pick=max):
    """Independent brute force: collect each window with explicit indices."""
    return [pick([nums[start + j] for j in range(k)]) for start in range(len(nums) - k + 1)]


class CountingInt(int):
    """An int that counts order comparisons, so the speed test needs no clock."""

    count = 0

    def __lt__(self, other):
        CountingInt.count += 1
        return int(self) < int(other)

    def __le__(self, other):
        CountingInt.count += 1
        return int(self) <= int(other)

    def __gt__(self, other):
        CountingInt.count += 1
        return int(self) > int(other)

    def __ge__(self, other):
        CountingInt.count += 1
        return int(self) >= int(other)


class LiveInt(int):
    """An int that counts how many instances are alive, so a test can see what is stored."""

    alive = 0

    def __new__(cls, value):
        LiveInt.alive += 1
        return super().__new__(cls, value)

    def __del__(self):
        LiveInt.alive -= 1


class ArrayTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for solve in ARRAY_VERSIONS:
            with self.subTest(solve=solve.__name__, nums=nums, k=k):
                self.assertEqual(solve(nums, k), expected)

    def test_first_example(self):
        self.check([1, 3, -1, -3, 5, 3, 6, 7], 3, [3, 3, 5, 5, 6, 7])

    def test_other_examples(self):
        self.check([4, 4, 2, 4, 1, 1], 2, [4, 4, 4, 4, 1])
        self.check([-5, -2, -9], 1, [-5, -2, -9])
        self.check([2, 8, 5], 3, [8])
        self.check([9, 7, 5, 3], 2, [9, 7, 5])

    def test_window_of_one_returns_equal_list(self):
        self.check([3, 1, 2, 2], 1, [3, 1, 2, 2])

    def test_window_of_full_length(self):
        self.check([1, 2, 9], 3, [9])
        self.check([9, 2, 1], 3, [9])
        self.check([7], 1, [7])

    def test_maximum_expires_exactly_when_it_leaves(self):
        self.check([9, 1, 2, 3], 3, [9, 3])
        self.check([9, 1, 1, 1, 1], 3, [9, 1, 1])

    def test_equal_maximum_survives_when_the_older_copy_leaves(self):
        self.check([5, 5, 1, 1], 2, [5, 5, 1])
        self.check([5, 1, 5, 1, 1], 3, [5, 5, 5])
        self.check([2, 2, 2, 2], 3, [2, 2])

    def test_all_negative(self):
        self.check([-4, -3, -8, -9, -7], 2, [-3, -3, -8, -7])

    def test_increasing_and_decreasing(self):
        self.check([1, 2, 3, 4, 5], 3, [3, 4, 5])
        self.check([5, 4, 3, 2, 1], 3, [5, 4, 3])

    def test_length_that_is_not_a_multiple_of_k(self):
        self.check([6, 1, 1, 1, 8, 1, 1], 4, [6, 8, 8, 8])

    def test_empty_array(self):
        self.check([], 1, [])
        self.check([], 4, [])

    def test_invalid_window_size(self):
        for solve in ARRAY_VERSIONS + (min_sliding_window,):
            for nums, k in (([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 0), ([], -2)):
                with self.subTest(solve=solve.__name__, nums=nums, k=k):
                    with self.assertRaises(ValueError):
                        solve(nums, k)

    def test_input_is_not_changed(self):
        for solve in ARRAY_VERSIONS + (min_sliding_window,):
            nums = [3, 1, 4, 1, 5]
            solve(nums, 2)
            self.assertEqual(nums, [3, 1, 4, 1, 5])

    def test_random_against_reference(self):
        rng = random.Random(9)
        for _ in range(3000):
            n = rng.randint(1, 14)
            k = rng.randint(1, n)
            spread = rng.choice([1, 3, 50])  # small spreads force many ties
            nums = [rng.randint(-spread, spread) for _ in range(n)]
            expected = reference(nums, k)
            for solve in ARRAY_VERSIONS:
                self.assertEqual(solve(nums, k), expected, (solve.__name__, nums, k))
            self.assertEqual(min_sliding_window(nums, k), reference(nums, k, min), (nums, k))

    def test_linear_number_of_comparisons(self):
        n, k = 2000, 1000
        rng = random.Random(90)
        shapes = {
            "increasing": list(range(n)),
            "decreasing": list(range(n, 0, -1)),
            "equal": [7] * n,
            "random": [rng.randint(-999, 999) for _ in range(n)],
        }
        for name, raw in shapes.items():
            nums = [CountingInt(value) for value in raw]
            for solve in LINEAR_VERSIONS:
                with self.subTest(solve=solve.__name__, shape=name):
                    CountingInt.count = 0
                    solve(nums, k)
                    # A full scan of every window needs about one million comparisons.
                    self.assertLessEqual(CountingInt.count, 6 * n)


class MinimumTests(unittest.TestCase):
    def test_minimum(self):
        self.assertEqual(min_sliding_window([1, 3, -1, -3, 5, 3, 6, 7], 3), [-1, -3, -3, -3, 3, 3])
        self.assertEqual(min_sliding_window([1, 9, 9, 9], 3), [1, 9])
        self.assertEqual(min_sliding_window([], 2), [])


class StreamingTests(unittest.TestCase):
    def test_first_example_as_a_stream(self):
        window = SlidingWindowMax(3)
        answers = [window.push(value) for value in [1, 3, -1, -3, 5, 3, 6, 7]]
        self.assertEqual(answers, [None, None, 3, 3, 5, 5, 6, 7])

    def test_window_of_one_answers_at_once(self):
        window = SlidingWindowMax(1)
        self.assertEqual([window.push(value) for value in [2, 0, -1]], [2, 0, -1])

    def test_two_streams_do_not_share_state(self):
        first, second = SlidingWindowMax(2), SlidingWindowMax(2)
        first.push(100)
        self.assertIsNone(second.push(1))
        self.assertEqual(second.push(2), 2)
        self.assertEqual(first.push(3), 100)

    def test_invalid_window_size(self):
        for k in (0, -1):
            with self.assertRaises(ValueError):
                SlidingWindowMax(k)

    def test_random_against_reference(self):
        rng = random.Random(19)
        for _ in range(1000):
            n = rng.randint(1, 14)
            k = rng.randint(1, n + 2)  # k can exceed the number of values seen so far
            nums = [rng.randint(-3, 3) for _ in range(n)]
            window = SlidingWindowMax(k)
            answers = [window.push(value) for value in nums]
            expected = [None] * min(n, k - 1) + reference(nums, k)
            self.assertEqual(answers, expected, (nums, k))


class AdversarialTests(unittest.TestCase):
    """Extreme values, storage in the stream, and longer arrays."""

    def test_values_beyond_fixed_width_integers(self):
        low, high = -(2**63), 2**63 - 1
        nums = [low, low, high, low, 10**30, -(10**30)]
        for solve in ARRAY_VERSIONS:
            self.assertEqual(solve(nums, 2), [low, high, high, 10**30, 10**30], solve.__name__)
        # Negating the smallest 64-bit value is safe with Python integers.
        self.assertEqual(min_sliding_window(nums, 2), [low, low, low, low, -(10**30)])

    def test_stream_stores_at_most_k_values(self):
        k = 50
        rng = random.Random(29)
        for values in (range(500, 0, -1), [3] * 500, [rng.randint(0, 9) for _ in range(500)]):
            window = SlidingWindowMax(k)
            before = LiveInt.alive
            for value in values:
                window.push(LiveInt(value))
                self.assertLessEqual(LiveInt.alive - before, k)
            del window

    def test_long_random_arrays_with_ties(self):
        rng = random.Random(39)
        n = 400
        for k in (1, 2, 7, 199, 200, 201, 399, 400):
            nums = [rng.randint(-4, 4) for _ in range(n)]
            expected = reference(nums, k)
            for solve in ARRAY_VERSIONS:
                self.assertEqual(solve(nums, k), expected, (solve.__name__, k))
            self.assertEqual(min_sliding_window(nums, k), reference(nums, k, min), k)


class ZeroAndBoundaryTests(unittest.TestCase):
    def test_zeros_do_not_count_as_missing(self):
        for solve in ARRAY_VERSIONS:
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve([0, 0, -1, -1, -1], 2), [0, 0, -1, -1])
                self.assertEqual(solve([0, -1, -2], 3), [0])
        window = SlidingWindowMax(2)
        self.assertEqual([window.push(v) for v in (0, 0, -1, -1)], [None, 0, 0, -1])

    def test_stream_drops_each_maximum_on_time(self):
        k = 5
        window = SlidingWindowMax(k)
        answers = [window.push(value) for value in range(20, 0, -1)]
        self.assertEqual(answers, [None] * (k - 1) + list(range(20, k - 1, -1)))


if __name__ == "__main__":
    unittest.main()
