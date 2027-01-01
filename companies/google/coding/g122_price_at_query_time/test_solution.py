import random
import time
import unittest

from solution import (
    TimeMap,
    prices_at_queries,
    prices_in_any_order,
    prices_in_any_order_batch,
)

SOURCE = [(0, "Price A"), (50, "Price B"), (500, "Price C")]
ALL = (prices_at_queries, prices_in_any_order, prices_in_any_order_batch)
ANY_ORDER = (prices_in_any_order, prices_in_any_order_batch)


def brute(changes, queries):
    """Look at every change for every query."""
    answers = []
    for query in queries:
        price = None
        for when, new_price in changes:
            if when <= query:
                price = new_price
        answers.append(price)
    return answers


class SortedQueryTests(unittest.TestCase):
    def check(self, changes, queries, expected):
        for function in ALL:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(changes, queries), expected)

    def test_source_example(self):
        self.check(
            SOURCE,
            [-10, 20, 50, 499, 600],
            [None, "Price A", "Price B", "Price B", "Price C"],
        )

    def test_each_side_of_every_change(self):
        self.check(
            SOURCE,
            [-1, 0, 1, 49, 50, 51, 499, 500, 501],
            [None] + ["Price A"] * 3 + ["Price B"] * 3 + ["Price C"] * 2,
        )

    def test_equal_change_times(self):
        self.check([(5, 10), (5, 12), (9, 15)], [4, 5, 8, 9], [None, 12, 12, 15])

    def test_empty_lists(self):
        self.check([], [1, 2], [None, None])
        self.check(SOURCE, [], [])
        self.check([], [], [])

    def test_repeated_queries(self):
        self.check([(0, 7)], [3, 3], [7, 7])
        self.check([(0, 7)], [-1, -1, 0, 0], [None, None, 7, 7])

    def test_price_zero_is_a_price(self):
        self.check([(1, 0), (2, "")], [0, 1, 2], [None, 0, ""])

    def test_unsorted_queries_are_rejected(self):
        with self.assertRaises(ValueError):
            prices_at_queries(SOURCE, [20, 10])

    def test_unsorted_changes_are_rejected(self):
        for function in ALL:
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function([(5, "a"), (4, "b")], [1])

    def test_bad_timestamps(self):
        for function in ALL:
            for bad in (True, 1.0, "1", None, float("nan")):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([(bad, "a")], [1])
                    with self.assertRaises(ValueError):
                        function([(0, "a")], [bad])

    def test_random(self):
        rng = random.Random(122)
        for _ in range(1500):
            n, q = rng.randint(0, 8), rng.randint(0, 8)
            times = sorted(rng.randint(-6, 6) for _ in range(n))
            changes = [(when, f"p{i}") for i, when in enumerate(times)]
            queries = sorted(rng.randint(-8, 8) for _ in range(q))
            self.check(changes, queries, brute(changes, queries))


class AnyOrderTests(unittest.TestCase):
    def test_source_example_shuffled(self):
        for function in ANY_ORDER:
            self.assertEqual(
                function(SOURCE, [600, 50, -10, 499, 20, 50]),
                ["Price C", "Price B", None, "Price B", "Price A", "Price B"],
            )

    def test_repeated_queries_that_go_down(self):
        changes = [(5, "a"), (5, "b"), (9, "c")]
        for function in ANY_ORDER:
            self.assertEqual(
                function(changes, [9, 9, 8, 5, 5, 4, 9]), ["c", "c", "b", "b", "b", None, "c"]
            )

    def test_every_change_at_one_time(self):
        changes = [(-3, i) for i in range(50)]
        for function in ANY_ORDER:
            self.assertEqual(function(changes, [-3, -4, 10**30]), [49, None, 49])

    def test_random(self):
        rng = random.Random(981)
        for _ in range(1500):
            times = sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 8)))
            changes = [(when, f"p{i}") for i, when in enumerate(times)]
            queries = [rng.randint(-8, 8) for _ in range(rng.randint(0, 8))]
            before = (list(changes), list(queries))
            for function in ANY_ORDER:
                self.assertEqual(function(changes, queries), brute(changes, queries))
            self.assertEqual((changes, queries), before)

    def test_practice_size(self):
        n = 100_000
        changes = [(2 * i, i) for i in range(n)]
        queries = [2 * i + 1 for i in range(n)]
        expected = list(range(n))
        began = time.perf_counter()
        for function in ALL:
            self.assertEqual(function(changes, queries), expected)
        for function in ANY_ORDER:
            self.assertEqual(function(changes, queries[::-1]), expected[::-1])
        self.assertLess(time.perf_counter() - began, 4)


class TimeMapTests(unittest.TestCase):
    def test_reads_around_writes(self):
        store = TimeMap()
        store.set("k", "a", 10)
        store.set("k", "b", 20)
        store.set("other", "x", 1)
        got = [store.get("k", when) for when in (9, 10, 19, 20, 99)]
        self.assertEqual(got, ["", "a", "a", "b", "b"])
        self.assertEqual(store.get("missing", 5), "")
        self.assertEqual(store.get("other", 1), "x")

    def test_equal_time_replaces(self):
        store = TimeMap()
        store.set("k", "a", 3)
        store.set("k", "b", 3)
        self.assertEqual(store.get("k", 3), "b")

    def test_rejected_write_changes_nothing(self):
        store = TimeMap()
        store.set("k", "a", 5)
        with self.assertRaises(ValueError):
            store.set("k", "b", 4)
        self.assertEqual([store.get("k", 4), store.get("k", 5)], ["", "a"])
        for bad in (True, 1.5, "1"):
            with self.assertRaises(ValueError):
                store.set("k", "c", bad)
            with self.assertRaises(ValueError):
                store.get("k", bad)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(300):
            store, log, last = TimeMap(), {"a": [], "b": []}, {"a": 0, "b": 0}
            for step in range(30):
                key = rng.choice("ab")
                if rng.random() < 0.5:
                    last[key] += rng.randint(0, 2)
                    store.set(key, str(step), last[key])
                    log[key].append((last[key], str(step)))
                else:
                    when = rng.randint(-1, 20)
                    expected = brute(log[key], [when])[0]
                    self.assertEqual(store.get(key, when), expected or "")


if __name__ == "__main__":
    unittest.main()
