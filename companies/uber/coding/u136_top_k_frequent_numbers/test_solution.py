"""Tests for u136. The brute force below shares no code with the solution."""

import random
import tracemalloc
import unittest

from solution import (
    TopKStream,
    top_k_frequent,
    top_k_frequent_second_method,
    top_k_frequent_third_method,
    top_k_from_servers,
)

BUILDS = (top_k_frequent, top_k_frequent_second_method, top_k_frequent_third_method)
BAD_SIZES = [0, -1, 1.5, "2", None, True, False]


def brute_top(values, k):
    """Sort all distinct values by higher count, then smaller value."""
    values = list(values)
    return sorted(set(values), key=lambda v: (-values.count(v), v))[:k]


def random_list(rng, max_length=40, spread=6):
    return [rng.randint(-spread, spread) for _ in range(rng.randint(0, max_length))]


class BaseProblemTest(unittest.TestCase):
    def check(self, nums, k, expected):
        for build in BUILDS:
            with self.subTest(build=build.__name__, nums=nums[:10], k=k):
                self.assertEqual(sorted(build(nums, k)), sorted(expected))

    def test_source_examples(self):
        self.check([1, 2, 2, 3, 3, 3], 2, [2, 3])
        self.check([7, 7], 1, [7])

    def test_own_examples(self):
        self.check([-5, -5, -5, 4, 4, 0], 2, [-5, 4])
        self.check([6, -2, 6, 9], 3, [6, -2, 9])
        self.check([4, 4, 9, 9], 1, [4])

    def test_tie_for_the_last_place_prefers_smaller_values(self):
        self.check([9, 3, 9, 5, 3, 5, 7, 7, 7], 2, [7, 3])
        self.check([2, -2, 0], 2, [-2, 0])

    def test_tie_inside_the_answer(self):
        self.check([4, 4, 9, 9, 1], 2, [4, 9])

    def test_every_count_different_and_every_count_equal(self):
        # Value v appears v times, and then every value appears twice.
        rising = [v for v in range(1, 61) for _ in range(v)]
        flat = list(range(60, 0, -1)) * 2
        for k in (1, 2, 30, 59, 60):
            self.check(rising, k, range(61 - k, 61))
            self.check(flat, k, range(1, k + 1))

    def test_all_equal_and_k_equal_to_the_distinct_count(self):
        self.check([8] * 50, 1, [8])
        self.check([3, 1, 2], 3, [1, 2, 3])
        self.check([-1000, 1000, -1000], 2, [-1000, 1000])

    def test_input_is_not_changed(self):
        for build in BUILDS:
            nums = [3, 1, 3, 2]
            build(nums, 1)
            self.assertEqual(nums, [3, 1, 3, 2])

    def test_invalid_k(self):
        for build in BUILDS:
            for k in BAD_SIZES + [3]:
                with self.subTest(build=build.__name__, k=k):
                    with self.assertRaises(ValueError):
                        build([1, 1, 2], k)
            with self.assertRaises(ValueError):
                build([], 1)

    def test_random_against_brute_force(self):
        rng = random.Random(136)
        for _ in range(300):
            nums = random_list(rng) or [0]
            for k in range(1, len(set(nums)) + 1):
                self.check(nums, k, brute_top(nums, k))

    def test_largest_size_in_the_source(self):
        # Every value once, plus extra copies of three planted values.
        nums = list(range(-1000, 1001))
        nums += [-1000] * 4_000 + [1000] * 3_000 + [0] * 999
        self.assertEqual(len(nums), 10_000)
        random.Random(1).shuffle(nums)
        self.check(nums, 3, [-1000, 0, 1000])
        self.check(nums, 2_001, list(range(-1000, 1001)))


class StreamTest(unittest.TestCase):
    def test_example(self):
        stream = TopKStream(2)
        self.assertEqual(stream.top_k(), [])
        seen = []
        for num in [5, 3, 3, 9, 9, 9]:
            stream.add(num)
            seen.append(stream.top_k())
        self.assertEqual(seen, [[5], [3, 5], [3, 5], [3, 5], [3, 9], [9, 3]])

    def test_equal_count_with_smaller_value_takes_the_place(self):
        stream = TopKStream(1)
        for num, expected in [(4, [4]), (6, [4]), (2, [2]), (6, [6]), (2, [2])]:
            stream.add(num)
            self.assertEqual(stream.top_k(), expected)

    def test_value_that_leaves_and_comes_back(self):
        # The weakest member changes at every step, so old heap entries pile up.
        stream = TopKStream(2)
        seen = []
        for num in [1, 2, 3, 3, 2, 2, 1, 1, 1, 3, 3, 3, 2, 2, 2]:
            stream.add(num)
            seen.append(num)
            self.assertEqual(stream.top_k(), brute_top(seen, 2))

    def test_asking_does_not_change_the_state(self):
        stream = TopKStream(2)
        for num in [1, 2, 2]:
            stream.add(num)
        stream.top_k().clear()
        self.assertEqual(stream.top_k(), [2, 1])

    def test_invalid_k(self):
        for k in BAD_SIZES:
            with self.subTest(k=k), self.assertRaises(ValueError):
                TopKStream(k)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(150):
            k, spread = rng.randint(1, 5), rng.randint(1, 8)
            stream, seen = TopKStream(k), []
            for num in random_list(rng, 80, spread):
                stream.add(num)
                seen.append(num)
                self.assertEqual(stream.top_k(), brute_top(seen, k))

    def test_memory_does_not_grow_with_the_stream(self):
        for k in (1, 2, 3):
            with self.subTest(k=k):
                tracemalloc.start()
                try:
                    stream = TopKStream(k)
                    for i in range(5_000):
                        stream.add(i % k)
                    _, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 100_000)
                self.assertEqual(sorted(stream.top_k()), list(range(k)))


class ServersTest(unittest.TestCase):
    def test_runner_up_on_every_server_wins(self):
        # 1 and 2 lead their own servers, but 9 leads overall.
        servers = [[1, 1, 1, 9, 9], [2, 2, 2, 9, 9]]
        self.assertEqual(top_k_from_servers(servers, 1), [9])
        self.assertEqual(top_k_from_servers(servers, 9), [9, 1, 2])

    def test_empty_inputs(self):
        self.assertEqual(top_k_from_servers([], 2), [])
        self.assertEqual(top_k_from_servers([[], []], 2), [])
        self.assertEqual(top_k_from_servers([[], [3]], 2), [3])

    def test_invalid_k(self):
        for k in BAD_SIZES:
            for servers in ([], [[1]]):
                with self.subTest(k=k), self.assertRaises(ValueError):
                    top_k_from_servers(servers, k)

    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(300):
            servers = [random_list(rng, 15, 6) for _ in range(rng.randint(1, 5))]
            everything = [num for part in servers for num in part]
            k = rng.randint(1, 8)
            self.assertEqual(top_k_from_servers(servers, k), brute_top(everything, k))


if __name__ == "__main__":
    unittest.main()
