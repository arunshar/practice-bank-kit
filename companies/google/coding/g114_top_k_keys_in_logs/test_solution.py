import random
import tracemalloc
import unittest

from solution import (
    ApproximateTopK,
    CountMinSketch,
    OnlineTopK,
    first_field,
    top_k_buckets,
    top_k_external,
    top_k_from_log,
    top_k_heap,
    top_k_quickselect,
    top_k_sharded,
    top_k_sort,
)

CHAT = ["A says hi", "B says hi", "A says bye", "C says hi", "A says yo"]
BUILDS = (top_k_sort, top_k_heap, top_k_buckets, top_k_quickselect)
BAD_SIZES = (0, -1, True, 1.5, "2", None)


def brute_counts(items, k):
    """The k highest counts, found by slow repeated counting."""
    items = list(items)
    return sorted((items.count(key) for key in set(items)), reverse=True)[:k]


class Checks(unittest.TestCase):
    def check(self, result, items, k):
        """A result is right if its keys differ and have the highest counts."""
        items = list(items)
        self.assertEqual(len(set(result)), len(result), result)
        self.assertEqual(
            sorted((items.count(key) for key in result), reverse=True),
            brute_counts(items, k),
            (result, items[:50], k),
        )

    def check_pairs(self, pairs, items, k):
        """Also check the reported counts and their order."""
        items = list(items)
        self.check([key for key, _ in pairs], items, k)
        self.assertEqual([count for _, count in pairs], brute_counts(items, k))
        for key, count in pairs:
            self.assertEqual(count, items.count(key))


class BuildTests(Checks):
    def test_integers(self):
        for build in BUILDS:
            with self.subTest(build=build.__name__):
                self.assertEqual(set(build([1, 1, 1, 2, 2, 3], 2)), {1, 2})
                self.assertEqual(build([5], 1), [5])
                self.assertEqual(build([], 3), [])
                self.assertEqual(sorted(build([3, 1, 2], 9)), [1, 2, 3])
                self.assertEqual(build([8] * 50, 1), [8])

    def test_keys_that_cannot_be_compared(self):
        items = ["x", 1, ("t",), None, "x", None, None]
        for build in BUILDS:
            with self.subTest(build=build.__name__):
                self.assertEqual(set(build(items, 2)), {None, "x"})

    def test_bad_k(self):
        for build in BUILDS:
            for k in BAD_SIZES:
                with self.subTest(build=build.__name__, k=k):
                    with self.assertRaises(ValueError):
                        build([1, 1, 2], k)

    def test_random_against_brute_force(self):
        rng = random.Random(114)
        for _ in range(500):
            spread = rng.choice([2, 6, 30])
            items = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 40))]
            for k in (1, 2, 5, rng.randint(1, 45)):
                for build in BUILDS:
                    self.check(build(items, k), items, k)

    def test_quickselect_with_the_worst_pivots(self):
        class Lowest:
            """Always picks one end, so every round removes little."""

            def __init__(self, end):
                self.end, self.calls = end, 0

            def randint(self, low, high):
                self.calls += 1
                return (low, high)[self.end]

        items = [key for key in range(1, 200) for _ in range(key)]
        for end in (0, 1):
            for order in (items, items[::-1]):
                for k in (1, 100, 198):
                    chooser = Lowest(end)
                    result = top_k_quickselect(order, k, chooser)
                    self.assertEqual(set(result), set(range(200 - k, 200)))
                    self.assertLessEqual(chooser.calls, 2 * 8)


class LogTests(Checks):
    def test_reported_example(self):
        result = top_k_from_log(CHAT, 2)
        self.assertIn(set(result), ({"A", "B"}, {"A", "C"}))

    def test_first_field(self):
        self.assertEqual(first_field("10.0.0.1\tGET /\n"), "10.0.0.1")
        self.assertEqual(first_field("  A says hi"), "A")
        self.assertIsNone(first_field(" \n"))

    def test_blank_lines_generator_and_own_key(self):
        self.assertEqual(top_k_from_log(iter(["\n", "a x\n", "", "a y"]), 5), ["a"])
        second = top_k_from_log(CHAT, 1, key_of=lambda line: line.split()[2])
        self.assertEqual(second, ["hi"])


class OnlineTests(Checks):
    def test_every_moment_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(120):
            k = rng.randint(1, 5)
            online, seen = OnlineTopK(k), []
            self.assertEqual(online.top_k(), [])
            for _ in range(rng.randint(1, 60)):
                key = rng.choice("abcdefgh")
                seen.append(key)
                online.add(key)
                self.check_pairs(online.top_k(), seen, k)

    def test_memory_does_not_grow_with_the_stream(self):
        tracemalloc.start()
        try:
            online = OnlineTopK(2)
            for i in range(20_000):
                online.add(i % 2)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 100_000)

    def test_bad_k(self):
        for k in BAD_SIZES:
            with self.subTest(k=k), self.assertRaises(ValueError):
                OnlineTopK(k)


class ExternalTests(Checks):
    def test_reported_example(self):
        for limit in (1, 2, 3, 10):
            result = top_k_external(CHAT, 2, limit)
            self.assertIn(set(result), ({"A", "B"}, {"A", "C"}))

    def test_edges(self):
        self.assertEqual(top_k_external([], 2, 1), [])
        self.assertEqual(top_k_external(["", "\n"], 2, 1), [])
        whole = top_k_external(["a b", "a b", "\r", "é"], 1, 1, key_of=lambda s: s)
        self.assertEqual(whole, ["a b"])

    def test_bad_arguments(self):
        for bad in BAD_SIZES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    top_k_external(CHAT, bad, 5)
                with self.assertRaises(ValueError):
                    top_k_external(CHAT, 1, bad)
        with self.assertRaises(ValueError):
            top_k_external(CHAT, 1, 1, fan_in=1)
        with self.assertRaises(ValueError):
            top_k_external(["a\nb"], 1, 1, key_of=lambda s: s)

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(120):
            size = rng.randint(1, 20)
            keys = [f"u{rng.randint(0, size)}" for _ in range(rng.randint(0, 60))]
            k = rng.randint(1, 8)
            result = top_k_external(
                (f"{key} did something" for key in keys),
                k, rng.randint(1, 10), rng.randint(2, 4),
            )
            self.check(result, keys, k)

    def test_memory_ignores_the_number_of_distinct_keys(self):
        tracemalloc.start()
        try:
            lines = (f"key{i % 60_000}" for i in range(60_003))
            result = top_k_external(lines, 3, 4_000)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(set(result), {"key0", "key1", "key2"})
        self.assertLess(peak, 3_000_000)


class ShardedTests(Checks):
    def test_key_that_wins_only_in_total(self):
        # Each machine alone would report x or y, but z wins with 4.
        machines = [["x"] * 3 + ["z"] * 2, ["y"] * 3 + ["z"] * 2]
        self.assertEqual(top_k_sharded(machines, 1), [("z", 4)])

    def test_edges(self):
        self.assertEqual(top_k_sharded([], 1), [])
        self.assertEqual(top_k_sharded([[], []], 1), [])
        with self.assertRaises(ValueError):
            top_k_sharded([], 0)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(200):
            machines = [
                [rng.choice("abcdefghij") for _ in range(rng.randint(0, 20))]
                for _ in range(rng.randint(1, 5))
            ]
            k = rng.randint(1, 12)
            everything = [key for keys in machines for key in keys]
            self.check_pairs(top_k_sharded(machines, k), everything, k)


class SketchTests(unittest.TestCase):
    def test_size(self):
        sketch = CountMinSketch(0.001, 0.01)
        self.assertEqual((sketch.width, sketch.depth), (2719, 5))

    def test_never_too_low_and_rarely_too_high(self):
        rng = random.Random(2)
        keys = [f"k{int(rng.paretovariate(0.7))}" for _ in range(5_000)]
        sketch = CountMinSketch(0.01, 0.01, seed=1)
        for key in keys:
            sketch.add(key)
        distinct = set(keys)
        extra = [sketch.estimate(key) - keys.count(key) for key in distinct]
        self.assertGreaterEqual(min(extra), 0)
        too_high = sum(e > 0.01 * len(keys) for e in extra)
        self.assertLessEqual(too_high, 0.02 * len(distinct))

    def test_merge_equals_one_sketch(self):
        whole, left, right = (CountMinSketch(0.1, 0.1, seed=5) for _ in range(3))
        for i in range(300):
            whole.add(f"k{i % 40}")
            (left if i % 3 else right).add(f"k{i % 40}")
        left.merge(right)
        for i in range(40):
            self.assertEqual(left.estimate(f"k{i}"), whole.estimate(f"k{i}"))
        with self.assertRaises(ValueError):
            left.merge(CountMinSketch(0.1, 0.1, seed=6))

    def test_bad_arguments(self):
        for error, failure in ((0, 0.1), (1, 0.1), (0.1, 0), (0.1, 1)):
            with self.assertRaises(ValueError):
                CountMinSketch(error, failure)
        with self.assertRaises(ValueError):
            CountMinSketch(0.1, 0.1).add("a", 0)
        with self.assertRaises(ValueError):
            ApproximateTopK(0, 0.1, 0.1)

    def test_clear_winners_are_found(self):
        rng = random.Random(9)
        keys = ["a"] * 900 + ["b"] * 600 + ["c"] * 400
        keys += [f"rare{i}" for i in range(3_000)]
        rng.shuffle(keys)
        finder = ApproximateTopK(3, 0.005, 0.001)
        for key in keys:
            finder.add(key)
        result = finder.top_k()
        self.assertEqual([key for key, _ in result], ["a", "b", "c"])
        for key, estimate in result:
            self.assertGreaterEqual(estimate, keys.count(key))


if __name__ == "__main__":
    unittest.main()
