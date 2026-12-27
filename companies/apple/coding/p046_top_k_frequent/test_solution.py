"""Tests for p046. The brute force below shares no code with the solution."""

import os
import random
import tempfile
import tracemalloc
import unittest

from solution import (
    ApproximateCounter,
    ApproximateTopK,
    SlidingTopK,
    TopKStream,
    heavy_hitters,
    top_k_frequent,
    top_k_frequent_alternative,
    top_k_from_file,
    top_k_from_servers,
    top_n_log_lines,
    values_above_median_frequency,
)

BAD_SIZES = [0, -1, 1.5, "2", None, True, False]


def brute_ranked(values):
    """All (value, count) pairs, higher count first, then smaller value."""
    pairs = [(value, list(values).count(value)) for value in set(values)]
    return sorted(pairs, key=lambda pair: (-pair[1], pair[0]))


def brute_top(values, k):
    return [value for value, _ in brute_ranked(values)[:k]]


def random_list(rng, max_length=40, spread=6):
    return [rng.randint(-spread, spread) for _ in range(rng.randint(0, max_length))]


class BaseProblemTest(unittest.TestCase):
    builds = (top_k_frequent, top_k_frequent_alternative)

    def check(self, nums, k, expected):
        for build in self.builds:
            with self.subTest(build=build.__name__, nums=nums[:10], k=k):
                self.assertEqual(sorted(build(nums, k)), sorted(expected))

    def test_source_examples(self):
        self.check([1, 1, 1, 2, 2, 3], 2, [1, 2])
        self.check([1], 1, [1])

    def test_own_examples(self):
        self.check([-5, -5, 7], 1, [-5])
        self.check([4, 4, 9, 9], 2, [4, 9])
        self.check([4, 4, 9, 9], 1, [4])

    def test_tie_for_last_place_prefers_smaller_value(self):
        self.check([9, 3, 9, 5, 3, 5, 7, 7, 7], 2, [7, 3])
        self.check([2, -2, 0], 2, [-2, 0])

    def test_all_equal_and_all_distinct(self):
        self.check([8] * 50, 1, [8])
        self.check([3, 1, 2], 3, [1, 2, 3])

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

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(500):
            nums = random_list(rng) or [0]
            for k in range(1, len(set(nums)) + 1):
                self.check(nums, k, brute_top(nums, k))

    def test_largest_size(self):
        # Value v appears once, plus extra copies of three planted values.
        nums = list(range(-10_000, 10_001))
        nums += [-10_000] * 40_000 + [10_000] * 30_000 + [0] * 9_999
        self.assertEqual(len(nums), 100_000)
        random.Random(1).shuffle(nums)
        self.check(nums, 3, [-10_000, 0, 10_000])
        self.check(nums, 20_001, list(range(-10_000, 10_001)))


class LogLinesTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            top_n_log_lines(["b", "a", "b", "c"], 2), [("b", 2), ("a", 1)]
        )

    def test_line_endings_and_blank_lines(self):
        lines = ["x\n", "x\r\n", "x", "", "\n", "  \t\n", "\r\n"]
        self.assertEqual(top_n_log_lines(lines, 5), [("x", 3)])

    def test_case_and_spaces_matter(self):
        lines = ["GET /a", "get /a", "GET  /a", " GET /a", "GET /a "]
        self.assertEqual(
            top_n_log_lines(lines, 9), [(line, 1) for line in sorted(lines)]
        )

    def test_only_one_line_ending_is_removed(self):
        self.assertEqual(top_n_log_lines(["x\n\n", "x"], 5), [("x", 1), ("x\n", 1)])

    def test_accepts_a_generator_and_empty_input(self):
        self.assertEqual(top_n_log_lines((c for c in "aab"), 1), [("a", 2)])
        self.assertEqual(top_n_log_lines([], 3), [])

    def test_invalid_n(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                top_n_log_lines(["a"], n)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            lines = [rng.choice("abcdef") for _ in range(rng.randint(0, 30))]
            n = rng.randint(1, 7)
            self.assertEqual(top_n_log_lines(lines, n), brute_ranked(lines)[:n])


class FileTest(unittest.TestCase):
    def run_on(self, text, k, max_counters):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "numbers.txt")
            with open(path, "w", encoding="utf-8", newline="") as output:
                output.write(text)
            try:
                return top_k_from_file(path, k, max_counters)
            finally:
                # The input must survive unchanged.
                with open(path, encoding="utf-8", newline="") as source:
                    self.assertEqual(source.read(), text)

    def test_source_example(self):
        text = "1\n1\n1\n2\n2\n3\n"
        for limit in (1, 2, 3, 100):
            with self.subTest(limit=limit):
                self.assertEqual(self.run_on(text, 2, limit), [1, 2])

    def test_formats(self):
        self.assertEqual(self.run_on(" 7\n+7\r\n007\n\n-7", 2, 1), [7, -7])
        self.assertEqual(self.run_on("0\n-0\n5", 5, 1), [0, 5])
        self.assertEqual(self.run_on("", 2, 1), [])
        self.assertEqual(self.run_on("\n  \n", 2, 1), [])

    def test_bad_lines(self):
        for bad in ("x", "1.5", "1_000", "\u0663", "\u00b2", "1 2", "-", "+-1"):
            for limit in (1, 10):
                with self.subTest(bad=bad, limit=limit):
                    with self.assertRaises(ValueError):
                        self.run_on(f"4\n5\n{bad}\n", 1, limit)

    def test_invalid_sizes(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.run_on("1\n", bad, 5)
                with self.assertRaises(ValueError):
                    self.run_on("1\n", 1, bad)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(40):
            nums = random_list(rng, 60, 12)
            if rng.random() < 0.3:
                nums = [n * 10**20 for n in nums]
            text = "".join(f"{n}\n" for n in nums)
            k, limit = rng.randint(1, 8), rng.randint(1, 12)
            self.assertEqual(self.run_on(text, k, limit), brute_top(nums, k))

    def test_many_distinct_values_with_a_small_limit(self):
        nums = list(range(2_000)) + [1_234] * 3 + [77] * 2
        text = "".join(f"{n}\n" for n in nums)
        self.assertEqual(self.run_on(text, 4, 50), [1_234, 77, 0, 1])


class MemoryLimitTest(unittest.TestCase):
    """Limits that the question states but that no result shows."""

    def test_file_memory_ignores_the_distinct_values(self):
        # Counts for all 200,000 values at once need far more than 10 MB.
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "numbers.txt")
            with open(path, "w", encoding="utf-8") as output:
                output.writelines(f"{n}\n" for n in range(200_000))
                output.write("7\n7\n5\n")
            tracemalloc.start()
            try:
                self.assertEqual(top_k_from_file(path, 2, 20_000), [7, 5])
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
        self.assertLess(peak, 10_000_000)

    def test_stream_memory_does_not_grow_with_the_stream(self):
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

    def test_heavy_hitters_memory_ignores_the_distinct_values(self):
        nums = list(range(50_000))
        tracemalloc.start()
        try:
            self.assertEqual(heavy_hitters(nums, 3), [])
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 20_000)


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


class AboveMedianTest(unittest.TestCase):
    def test_small_cases(self):
        cases = [
            ([], []),
            ([5, 5], []),
            ([1, 2, 3], []),
            ([1, 1, 1, 2, 2, 3], [1]),         # counts 3, 2, 1 and median 2
            ([1, 1, 1, 2], [1]),               # counts 3, 1 and median 2
            ([1, 1, 2, 2, 3, 4], [1, 2]),      # counts 2, 2, 1, 1, median 1.5
            ([8, 8, 8, 3, 3, 3, 1], []),       # counts 3, 3, 1 and median 3
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(values_above_median_frequency(nums), expected)

    def test_random_against_brute_force(self):
        import statistics
        rng = random.Random(41)
        for _ in range(500):
            nums = random_list(rng) or [1]
            pairs = brute_ranked(nums)
            middle = statistics.median([count for _, count in pairs])
            expected = [value for value, count in pairs if count > middle]
            self.assertEqual(values_above_median_frequency(nums), expected)


class HeavyHittersTest(unittest.TestCase):
    def test_threshold_is_strict(self):
        self.assertEqual(heavy_hitters([1, 1, 2, 2], 2), [])
        self.assertEqual(heavy_hitters([1, 1, 2, 2, 1], 2), [1])
        self.assertEqual(heavy_hitters([1, 1, 2, 2], 3), [1, 2])

    def test_late_value_that_is_not_frequent(self):
        self.assertEqual(heavy_hitters([1, 2, 3], 2), [])

    def test_edges(self):
        self.assertEqual(heavy_hitters([], 3), [])
        self.assertEqual(heavy_hitters([6, 6], 1), [])
        self.assertEqual(heavy_hitters([6], 2), [6])

    def test_invalid_k(self):
        for k in BAD_SIZES:
            with self.subTest(k=k), self.assertRaises(ValueError):
                heavy_hitters([1], k)

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(800):
            nums, k = random_list(rng, 30, 3), rng.randint(1, 8)
            expected = [v for v, c in brute_ranked(nums) if c * k > len(nums)]
            self.assertEqual(heavy_hitters(nums, k), expected)


class ApproximateTest(unittest.TestCase):
    def test_estimates_stay_inside_the_promised_range(self):
        rng = random.Random(61)
        counter, truth = ApproximateCounter(0.01, 1e-6, seed=3), {}
        total = 10_000
        for _ in range(total):
            value = rng.randint(-1_000, 1_000)
            truth[value] = truth.get(value, 0) + 1
            counter.add(value)
        for value in range(-1_000, 1_001):
            count = truth.get(value, 0)
            self.assertGreaterEqual(counter.estimate(value), count)
            self.assertLessEqual(counter.estimate(value), count + 0.01 * total)

    def test_never_too_low_even_with_a_loose_error(self):
        counter = ApproximateCounter(0.9, 0.5, seed=1)
        for value in range(200):
            counter.add(value % 20)
        for value in range(20):
            self.assertGreaterEqual(counter.estimate(value), 10)

    def test_nothing_added(self):
        self.assertEqual(ApproximateCounter(0.1, 0.1, seed=0).estimate(5), 0)
        self.assertEqual(ApproximateTopK(2, 0.1, 0.1, seed=0).top_k(), [])

    def test_extreme_failure_probabilities(self):
        for probability in (5e-324, 1e-310, 1 - 2**-53):
            with self.subTest(probability=probability):
                counter = ApproximateCounter(0.1, probability, seed=0)
                counter.add(3)
                self.assertGreaterEqual(counter.estimate(3), 1)

    def test_clear_leaders_are_found(self):
        # The leaders are far apart compared with the allowed error of 100.
        values = [-3] * 3_000 + [8] * 2_000 + [5] * 1_000
        values += list(range(100, 4_100))
        random.Random(71).shuffle(values)
        top = ApproximateTopK(3, 0.01, 1e-9, seed=2)
        for value in values:
            top.add(value)
        self.assertEqual([value for value, _ in top.top_k()], [-3, 8, 5])
        for (_, estimate), count in zip(top.top_k(), (3_000, 2_000, 1_000)):
            self.assertTrue(count <= estimate <= count + 100)

    def test_fewer_values_than_k(self):
        top = ApproximateTopK(5, 0.001, 1e-6, seed=4)
        for value in [2, 2, 1]:
            top.add(value)
        self.assertEqual(top.top_k(), [(2, 2), (1, 1)])

    def test_invalid_arguments(self):
        for bad in (0, 1, -0.1, 1.5, float("nan")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ApproximateCounter(bad, 0.1, seed=0)
                with self.assertRaises(ValueError):
                    ApproximateCounter(0.1, bad, seed=0)
        for k in BAD_SIZES:
            with self.subTest(k=k), self.assertRaises(ValueError):
                ApproximateTopK(k, 0.1, 0.1, seed=0)
        counter = ApproximateCounter(0.1, 0.1, seed=0)
        for value in (2**60, -(2**60)):
            with self.assertRaises(ValueError):
                counter.add(value)
            with self.assertRaises(ValueError):
                counter.estimate(value)
        counter.add(2**60 - 1)
        counter.add(1 - 2**60)


if __name__ == "__main__":
    unittest.main()
