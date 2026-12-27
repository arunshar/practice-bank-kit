import random
import unittest

from solution import (
    BoundedWindowStream,
    longest_bounded_window,
    longest_window_bounds,
    running_lengths,
)

# (nums, limit, longest length). The first three come from the source.
CASES = [
    ([8, 2, 4, 7], 4, 2),
    ([10, 1, 2, 4, 7, 2], 5, 4),
    ([4, 2, 2, 2, 4, 4, 2, 2], 0, 3),
    ([6], 0, 1),
    ([1, 5, 9], 4, 2),
    ([3, 9, 4, 5], 100, 4),
]


def brute_running(nums, limit):
    """Independent brute force: try every start for every right end."""
    result = []
    for right in range(len(nums)):
        for start in range(right + 1):
            window = nums[start:right + 1]
            if max(window) - min(window) <= limit:
                result.append(len(window))
                break
    return result


def brute_bounds(nums, limit):
    """Independent brute force: try lengths from long to short, and starts from the left."""
    for length in range(len(nums), 0, -1):
        for start in range(len(nums) - length + 1):
            window = nums[start:start + length]
            if max(window) - min(window) <= limit:
                return (start, start + length - 1)
    return None


class LongestWindowTest(unittest.TestCase):
    def test_examples(self):
        for nums, limit, expected in CASES:
            with self.subTest(nums=nums, limit=limit):
                self.assertEqual(longest_bounded_window(nums, limit), expected)

    def test_empty_array(self):
        self.assertEqual(longest_bounded_window([], 3), 0)

    def test_negative_limit(self):
        for nums in ([], [1], [1, 2]):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                longest_bounded_window(nums, -1)

    def test_spread_equal_to_limit_is_valid(self):
        self.assertEqual(longest_bounded_window([1, 6], 5), 2)
        self.assertEqual(longest_bounded_window([6, 1], 5), 2)
        self.assertEqual(longest_bounded_window([1, 7], 5), 1)
        self.assertEqual(longest_bounded_window([7, 1], 5), 1)

    def test_limit_zero(self):
        self.assertEqual(longest_bounded_window([5, 5, 5, 5], 0), 4)
        self.assertEqual(longest_bounded_window([1, 2, 1, 2], 0), 1)
        self.assertEqual(longest_bounded_window([1, 1, 2, 2, 2], 0), 3)

    def test_one_step_must_drop_several_elements(self):
        self.assertEqual(longest_bounded_window([1, 2, 3, 4, 9, 9], 5), 4)
        self.assertEqual(longest_bounded_window([9, 8, 7, 6, 1, 1, 1, 1, 1], 4), 5)

    def test_zero_and_negative_values(self):
        self.assertEqual(longest_bounded_window([-3, 0, 2, -1], 5), 4)
        self.assertEqual(longest_bounded_window([-3, 0, 3, -1], 5), 3)

    def test_largest_values(self):
        self.assertEqual(longest_bounded_window([1, 10**9], 10**9), 2)
        self.assertEqual(longest_bounded_window([1, 10**9], 10**9 - 1), 2)
        self.assertEqual(longest_bounded_window([1, 10**9], 10**9 - 2), 1)

    def test_input_is_not_changed(self):
        nums = [10, 1, 2, 4, 7, 2]
        longest_bounded_window(nums, 5)
        running_lengths(nums, 5)
        longest_window_bounds(nums, 5)
        self.assertEqual(nums, [10, 1, 2, 4, 7, 2])

    def test_large_inputs(self):
        n = 100000
        self.assertEqual(longest_bounded_window(list(range(1, n + 1)), n), n)
        self.assertEqual(longest_bounded_window(list(range(n, 0, -1)), n // 2), n // 2 + 1)
        self.assertEqual(longest_bounded_window([7] * n, 0), n)
        self.assertEqual(longest_bounded_window([1, 10**9] * (n // 2), 5), 1)


class RunningLengthsTest(unittest.TestCase):
    def test_known_arrays(self):
        self.assertEqual(running_lengths([10, 1, 2, 4, 7, 2], 5), [1, 1, 2, 3, 3, 4])
        self.assertEqual(running_lengths([8, 2, 4, 7], 4), [1, 1, 2, 2])
        self.assertEqual(running_lengths([4, 2, 2, 2, 4, 4, 2, 2], 0), [1, 1, 2, 3, 1, 2, 1, 2])

    def test_empty_array_and_negative_limit(self):
        self.assertEqual(running_lengths([], 0), [])
        for nums in ([], [1]):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                running_lengths(nums, -1)


class WindowBoundsTest(unittest.TestCase):
    def test_unique_window(self):
        self.assertEqual(longest_window_bounds([10, 1, 2, 4, 7, 2], 5), (2, 5))
        self.assertEqual(longest_window_bounds([6], 0), (0, 0))

    def test_tie_gives_the_leftmost_window(self):
        self.assertEqual(longest_window_bounds([8, 2, 4, 7], 4), (1, 2))
        self.assertEqual(longest_window_bounds([1, 50, 100], 0), (0, 0))

    def test_empty_array_and_negative_limit(self):
        self.assertIsNone(longest_window_bounds([], 0))
        for nums in ([], [1]):
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                longest_window_bounds(nums, -1)


class StreamTest(unittest.TestCase):
    def test_push_and_best(self):
        stream = BoundedWindowStream(5)
        self.assertEqual(stream.best, 0)
        seen = [(stream.push(value), stream.best) for value in [10, 1, 2, 4, 7, 2, 50]]
        self.assertEqual(seen, [(1, 1), (1, 1), (2, 2), (3, 3), (3, 3), (4, 4), (1, 4)])

    def test_streams_are_independent(self):
        first, second = BoundedWindowStream(0), BoundedWindowStream(0)
        first.push(1)
        first.push(1)
        self.assertEqual(second.push(1), 1)
        self.assertEqual(first.push(1), 3)

    def test_negative_limit(self):
        with self.assertRaises(ValueError):
            BoundedWindowStream(-1)


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(1438)
        for _ in range(3000):
            top = rng.choice([2, 5, 20])
            nums = [rng.randint(-top, top) for _ in range(rng.randint(0, 14))]
            limit = rng.randint(0, 2 * top)
            expected = brute_running(nums, limit)
            with self.subTest(nums=nums, limit=limit):
                self.assertEqual(running_lengths(nums, limit), expected)
                self.assertEqual(longest_bounded_window(nums, limit), max(expected, default=0))
                self.assertEqual(longest_window_bounds(nums, limit), brute_bounds(nums, limit))
                stream = BoundedWindowStream(limit)
                self.assertEqual([stream.push(value) for value in nums], expected)
                self.assertEqual(stream.best, max(expected, default=0))


class AdversarialTest(unittest.TestCase):
    def test_repeated_extremes(self):
        # Every old copy of an extreme must leave the window, not only the first one.
        self.assertEqual(running_lengths([5, 1, 5, 1, 5], 3), [1, 1, 1, 1, 1])
        self.assertEqual(running_lengths([5, 5, 1, 1, 5, 5], 3), [1, 2, 1, 2, 1, 2])

    def test_one_value_expires_fronts_of_both_deques(self):
        nums = [5, 9, 1, 8, 2, 6, 5]
        self.assertEqual(running_lengths(nums, 4), brute_running(nums, 4))
        self.assertEqual(longest_bounded_window(nums, 4), 3)

    def test_window_shrinks_and_then_grows_past_the_old_best(self):
        nums = [1, 2, 3, 50, 51, 52, 53, 1]
        self.assertEqual(longest_bounded_window(nums, 3), 4)
        self.assertEqual(longest_window_bounds(nums, 3), (3, 6))

    def test_values_beyond_32_bits(self):
        self.assertEqual(longest_bounded_window([-(2**62), 2**62], 2**63), 2)
        self.assertEqual(longest_bounded_window([-(2**62), 2**62], 2**63 - 1), 1)


if __name__ == "__main__":
    unittest.main()
