"""Tests for s012. The brute force below shares no code with the solution."""

import json
import random
import tracemalloc
import unittest

from solution import (
    SlidingTopK,
    TopKStream,
    answer_json,
    top_k_frequent,
    top_k_frequent_alternative,
    top_k_from_servers,
    top_k_words,
)

BAD_SIZES = [0, -1, 1.5, "2", None, True, False]


def brute_top(values, k):
    """The k best values, higher count first, then smaller value."""
    values = list(values)
    pairs = [(value, values.count(value)) for value in set(values)]
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))
    return [value for value, _ in pairs[:k]]


def random_list(rng, max_length=40, spread=6):
    return [rng.randint(-spread, spread) for _ in range(rng.randint(0, max_length))]


class BaseProblemTest(unittest.TestCase):
    builds = (top_k_frequent, top_k_frequent_alternative)

    def check(self, nums, k, expected):
        for build in self.builds:
            with self.subTest(build=build.__name__, nums=nums[:10], k=k):
                self.assertEqual(build(nums, k), expected)

    def test_source_example(self):
        self.check([1, 1, 1, 2, 2, 3], 2, [1, 2])

    def test_own_examples(self):
        self.check([6], 1, [6])
        self.check([9, 9, 9, -4, -4, 5], 2, [-4, 9])
        self.check([4, 4, 7, 7], 2, [4, 7])
        self.check([7, 7, 4, 4], 1, [4])

    def test_output_is_ascending_and_not_by_count(self):
        self.check([3, 3, 3, 1, 1, 2, 2, 2, 2, 0], 3, [1, 2, 3])

    def test_tie_for_last_place_prefers_smaller_value(self):
        self.check([9, 3, 9, 5, 3, 5, 7, 7, 7], 2, [3, 7])
        self.check([2, -2, 0], 2, [-2, 0])

    def test_all_equal_and_all_distinct(self):
        self.check([8] * 50, 1, [8])
        self.check([3, 1, 2], 3, [1, 2, 3])

    def test_zero_and_negative_values_in_a_large_tie(self):
        # Three values tie for one free place, and the most negative one wins.
        self.check([0, 0, 5, 5, 5, -1, -1, -7, -7], 2, [-7, 5])
        self.check([0, -1, -2, -3], 3, [-3, -2, -1])

    def test_input_is_not_changed(self):
        for build in self.builds:
            nums = [3, 1, 3, 2]
            build(nums, 1)
            self.assertEqual(nums, [3, 1, 3, 2])

    def test_invalid_k(self):
        for build in self.builds:
            for k in BAD_SIZES + [3]:
                with self.subTest(build=build.__name__, k=k):
                    with self.assertRaises(ValueError):
                        build([1, 1, 2], k)
            with self.assertRaises(ValueError):
                build([], 1)

    def test_value_range(self):
        self.check([-10_000, 10_000, 10_000, -10_000, 0], 2, [-10_000, 10_000])
        for build in self.builds:
            for bad in (-10_001, 10_001, 1.0, "1", None, True):
                with self.subTest(build=build.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        build([1, 1, bad], 1)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(500):
            nums = random_list(rng) or [0]
            for k in range(1, len(set(nums)) + 1):
                self.check(nums, k, sorted(brute_top(nums, k)))

    def test_largest_size(self):
        # Every allowed value appears once, plus extra copies of three values.
        nums = list(range(-10_000, 10_001))
        nums += [-10_000] * 40_000 + [10_000] * 30_000 + [0] * 9_999
        self.assertEqual(len(nums), 100_000)
        random.Random(1).shuffle(nums)
        self.check(nums, 3, [-10_000, 0, 10_000])
        self.check(nums, 20_001, list(range(-10_000, 10_001)))


class JsonTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            json.loads(answer_json('{"nums": [1, 1, 1, 2, 2, 3], "k": 2}')), [1, 2]
        )

    def test_result_is_text(self):
        self.assertEqual(answer_json('{"k": 1, "nums": [-5, -5, 7]}'), "[-5]")

    def test_invalid_input(self):
        for text in (
            "", "[1, 2]", "3", '{"nums": [1]}', '{"k": 1}',
            '{"nums": "11", "k": 1}', '{"nums": {"1": 1}, "k": 1}',
            '{"nums": [1], "k": "1"}', '{"nums": [1], "k": true}',
            '{"nums": [1], "k": 2}', '{"nums": [1.0], "k": 1}',
            '{"nums": [], "k": 1}', '{"nums": [1], "k": 1',
            '{"nums": [[1]], "k": 1}', '{"nums": [NaN], "k": 1}',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                answer_json(text)

    def test_deep_nesting(self):
        with self.assertRaises(ValueError):
            answer_json("[" * 200_000 + "]" * 200_000)


class WordsTest(unittest.TestCase):
    def test_order_and_ties(self):
        words = ["vm", "disk", "vm", "net", "disk", "blob"]
        self.assertEqual(top_k_words(words, 3), ["disk", "vm", "blob"])

    def test_edges(self):
        self.assertEqual(top_k_words([], 2), [])
        self.assertEqual(top_k_words(["b", "a", "ab"], 9), ["a", "ab", "b"])
        self.assertEqual(top_k_words(["a", "B"], 2), ["B", "a"])
        self.assertEqual(top_k_words((c for c in "xxy"), 1), ["x"])

    def test_invalid_k(self):
        for k in BAD_SIZES:
            with self.subTest(k=k), self.assertRaises(ValueError):
                top_k_words(["a"], k)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            words = [rng.choice("abcdef") for _ in range(rng.randint(0, 30))]
            k = rng.randint(1, 7)
            self.assertEqual(top_k_words(words, k), brute_top(words, k))


class StreamTest(unittest.TestCase):
    def test_answers_at_every_moment(self):
        stream = TopKStream(2)
        self.assertEqual(stream.top_k(), [])
        seen = []
        for num in [5, 3, 3, 9, 9, 9, 5, 5, 5, 1]:
            stream.add(num)
            seen.append(stream.top_k())
        self.assertEqual(
            seen,
            [[5], [3, 5], [3, 5], [3, 5], [3, 9], [9, 3], [9, 3], [5, 9],
             [5, 9], [5, 9]],
        )

    def test_equal_count_with_smaller_value_takes_the_place(self):
        stream = TopKStream(1)
        for num, expected in [(4, [4]), (6, [4]), (2, [2]), (6, [6]), (2, [2])]:
            stream.add(num)
            self.assertEqual(stream.top_k(), expected)

    def test_asking_does_not_change_the_state(self):
        stream = TopKStream(2)
        for num in [1, 2, 2]:
            stream.add(num)
        stream.top_k().clear()
        self.assertEqual(stream.top_k(), [2, 1])

    def test_value_returns_after_it_was_evicted(self):
        stream, seen = TopKStream(2), []
        for num in [-1, -1, 0, 5, 5, 0, 0, -1, 5, -1, 5, 0, 0]:
            stream.add(num)
            seen.append(num)
            self.assertEqual(stream.top_k(), brute_top(seen, 2))

    def test_invalid_k(self):
        for k in BAD_SIZES:
            with self.subTest(k=k), self.assertRaises(ValueError):
                TopKStream(k)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(120):
            k, spread = rng.randint(1, 5), rng.randint(1, 8)
            stream, seen = TopKStream(k), []
            for num in random_list(rng, 80, spread):
                stream.add(num)
                seen.append(num)
                self.assertEqual(stream.top_k(), brute_top(seen, k))

    def test_long_stream(self):
        rng = random.Random(9)
        stream, counts = TopKStream(10), {}
        for _ in range(100_000):
            num = int(rng.paretovariate(1.0)) % 5_000
            counts[num] = counts.get(num, 0) + 1
            stream.add(num)
        expected = sorted(counts, key=lambda v: (-counts[v], v))[:10]
        self.assertEqual(stream.top_k(), expected)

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


class SlidingWindowTest(unittest.TestCase):
    def test_boundary_of_the_window(self):
        window = SlidingTopK(1, 3)
        results = []
        for num in [7, 7, 1, 1, 1, 7]:
            window.add(num)
            results.append(window.top_k())
        self.assertEqual(results, [[7], [7], [7], [1], [1], [1]])

    def test_values_that_left_are_not_reported(self):
        window = SlidingTopK(5, 1)
        self.assertEqual(window.top_k(), [])
        window.add(4)
        window.add(8)
        self.assertEqual(window.top_k(), [8])

    def test_invalid_sizes(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    SlidingTopK(bad, 3)
                with self.assertRaises(ValueError):
                    SlidingTopK(3, bad)

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(120):
            k, size = rng.randint(1, 4), rng.randint(1, 12)
            window, seen = SlidingTopK(k, size), []
            for num in random_list(rng, 50, 4):
                window.add(num)
                seen.append(num)
                self.assertEqual(window.top_k(), brute_top(seen[-size:], k))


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
            self.assertEqual(
                top_k_from_servers(servers, k), brute_top(everything, k)
            )


if __name__ == "__main__":
    unittest.main()
