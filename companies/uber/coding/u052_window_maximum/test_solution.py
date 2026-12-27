import itertools
import random
import unittest

from solution import (
    SlidingWindowMax,
    TimeWindowMax,
    max_sliding_window,
    max_sliding_window_brute,
    max_sliding_window_plain,
    min_sliding_window,
)

ARRAY_VERSIONS = (max_sliding_window, max_sliding_window_brute, max_sliding_window_plain)
LINEAR_VERSIONS = (max_sliding_window, max_sliding_window_plain, min_sliding_window)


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

    def __neg__(self):
        return CountingInt(-int(self))


class TrackedInt(int):
    """An int that counts how many copies are alive (CPython frees them at once)."""

    alive = 0

    def __new__(cls, value):
        TrackedInt.alive += 1
        return super().__new__(cls, value)

    def __del__(self):
        TrackedInt.alive -= 1


def comparison_shapes(n):
    rng = random.Random(90)
    return {
        "increasing": list(range(n)),
        "decreasing": list(range(n, 0, -1)),
        "equal": [7] * n,
        "random": [rng.randint(-999, 999) for _ in range(n)],
    }


class ArrayTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for solve in ARRAY_VERSIONS:
            with self.subTest(solve=solve.__name__, nums=nums, k=k):
                self.assertEqual(solve(nums, k), expected)

    def test_mixed_example(self):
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
        for name, raw in comparison_shapes(n).items():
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
    def test_mixed_example_as_a_stream(self):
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


class StreamCostTests(unittest.TestCase):
    """Check time by counting comparisons and memory by counting live values."""

    def test_linear_number_of_comparisons(self):
        n = 2000
        for name, raw in comparison_shapes(n).items():
            by_count, by_time = SlidingWindowMax(1000), TimeWindowMax(1000)
            feeds = {
                "count": by_count.push,
                "time": lambda value: by_time.push(next(ticks), value),
            }
            for window, feed in feeds.items():
                with self.subTest(window=window, shape=name):
                    ticks = iter(range(n))
                    CountingInt.count = 0
                    for value in raw:
                        feed(CountingInt(value))
                    self.assertLessEqual(CountingInt.count, 6 * n)

    def test_memory_depends_on_the_window_only(self):
        k = 50
        for name, raw in comparison_shapes(1000).items():
            by_count, by_time = SlidingWindowMax(k), TimeWindowMax(k)
            for window in ("count", "time"):
                with self.subTest(window=window, shape=name):
                    before = TrackedInt.alive
                    most = 0
                    for t, value in enumerate(raw):
                        if window == "count":
                            by_count.push(TrackedInt(value))
                        else:
                            by_time.push(t, TrackedInt(value))
                        most = max(most, TrackedInt.alive - before)
                    self.assertLessEqual(most, 2 * k)


class TimeWindowTests(unittest.TestCase):
    def test_push(self):
        window = TimeWindowMax(10)
        events = [(0, 5), (3, 9), (4, 2), (12, 1), (13, 1), (14, 0), (40, -7)]
        self.assertEqual([window.push(t, v) for t, v in events], [5, 9, 9, 9, 2, 1, -7])

    def test_event_leaves_when_its_age_equals_the_duration(self):
        window = TimeWindowMax(5)
        window.push(10, 8)
        self.assertEqual(window.current(14), 8)
        self.assertIsNone(window.current(15))

    def test_empty_window(self):
        window = TimeWindowMax(5)
        self.assertIsNone(window.current(0))
        self.assertEqual(window.push(0, -3), -3)

    def test_equal_timestamps(self):
        window = TimeWindowMax(2)
        self.assertEqual([window.push(1, v) for v in (4, 6, 5)], [4, 6, 6])
        self.assertEqual(window.current(2), 6)
        self.assertIsNone(window.current(3))

    def test_equal_value_that_is_newer_survives(self):
        window = TimeWindowMax(3)
        window.push(0, 7)
        window.push(2, 7)
        self.assertEqual(window.current(4), 7)
        self.assertIsNone(window.current(5))

    def test_time_must_not_go_backwards_and_state_is_kept(self):
        window = TimeWindowMax(5)
        window.push(10, 8)
        self.assertEqual(window.current(12), 8)
        with self.assertRaises(ValueError):
            window.push(11, 99)
        with self.assertRaises(ValueError):
            window.current(11)
        self.assertEqual(window.current(12), 8)
        self.assertEqual(window.push(12, 1), 8)

    def test_invalid_duration(self):
        for duration in (0, -1):
            with self.assertRaises(ValueError):
                TimeWindowMax(duration)

    def test_random_against_reference(self):
        rng = random.Random(49)
        for _ in range(1000):
            duration = rng.randint(1, 8)
            window = TimeWindowMax(duration)
            events, now = [], rng.randint(-5, 5)
            for _ in range(rng.randint(1, 15)):
                now += rng.choice([0, 0, 1, 1, 2, 5, 9])
                push = rng.random() < 0.7
                if push:
                    events.append((now, rng.randint(-3, 3)))
                live = [v for t, v in events if now - duration < t]
                expected = max(live) if live else None
                got = window.push(*events[-1]) if push else window.current(now)
                self.assertEqual(got, expected, (duration, events, now))


class LargeInputTests(unittest.TestCase):
    def test_values_beyond_fixed_width_integers(self):
        low, high = -(2**63), 2**63 - 1
        nums = [low, low, high, low, 10**30, -(10**30)]
        for solve in ARRAY_VERSIONS:
            self.assertEqual(solve(nums, 2), [low, high, high, 10**30, 10**30], solve.__name__)
        # Negating the smallest 64-bit value is safe with Python integers.
        self.assertEqual(min_sliding_window(nums, 2), [low, low, low, low, -(10**30)])

    def test_every_small_array(self):
        # All arrays over three values, with zero and a negative, and every window size.
        for n in range(1, 7):
            for nums in itertools.product((-1, 0, 1), repeat=n):
                for k in range(1, n + 1):
                    expected = reference(nums, k)
                    for solve in ARRAY_VERSIONS:
                        self.assertEqual(solve(nums, k), expected, (solve.__name__, nums, k))
                    self.assertEqual(min_sliding_window(nums, k), reference(nums, k, min))

    def test_full_deque_expires_one_index_per_step(self):
        # Decreasing runs of exactly k values fill the deque before each reset.
        for k in (2, 3, 5):
            for length in (k - 1, k, k + 1):
                nums = list(range(length, 0, -1)) * 4
                for solve in ARRAY_VERSIONS:
                    self.assertEqual(solve(nums, k), reference(nums, k), (solve.__name__, k, length))

    def test_long_random_arrays_with_ties(self):
        rng = random.Random(39)
        n = 400
        for k in (1, 2, 7, 199, 200, 201, 399, 400):
            nums = [rng.randint(-4, 4) for _ in range(n)]
            expected = reference(nums, k)
            for solve in ARRAY_VERSIONS:
                self.assertEqual(solve(nums, k), expected, (solve.__name__, k))
            self.assertEqual(min_sliding_window(nums, k), reference(nums, k, min), k)


if __name__ == "__main__":
    unittest.main()
