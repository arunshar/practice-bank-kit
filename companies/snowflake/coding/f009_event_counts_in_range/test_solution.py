"""Tests for f009: count events of one type inside a time range."""
import pickle
import random
import time
import unittest

from solution import EventCounter, OutOfOrderEventCounter, RecentKeyWindow

SOURCE_EVENTS = [("login", 100), ("click", 110), ("login", 120), ("login", 200)]


def brute_count(events, event_type, start, end):
    return sum(1 for kind, t in events if kind == event_type and start <= t <= end)


def brute_window(records, capacity, query_time, inclusive):
    """Return (number of different keys, most frequent key) straight from the definition."""
    kept = records[-capacity:]
    keys = [k for t, k in kept if t < query_time or (inclusive and t == query_time)]
    best = None
    for key in sorted(set(keys)):
        if best is None or keys.count(key) > keys.count(best):
            best = key
    return len(set(keys)), best


class SharedCounterTests:
    """Rules that hold for both counters."""

    counter_class = None

    def build(self, events):
        counter = self.counter_class()
        for kind, t in events:
            self.assertIsNone(counter.receive(kind, t))
        return counter

    def test_source_example(self):
        c = self.build(SOURCE_EVENTS)
        self.assertEqual(c.count("login", 100, 150), 2)
        self.assertEqual(c.count("login", 100, 250), 3)
        self.assertEqual(c.count("click", 0, 1000), 1)

    def test_my_example(self):
        c = self.build(SOURCE_EVENTS)
        self.assertEqual(c.count("login", 120, 200), 2)
        self.assertEqual(c.count("login", 121, 199), 0)
        self.assertEqual(c.count("logout", 0, 1000), 0)
        self.assertEqual(c.count("login", 250, 100), 0)
        c.receive("login", 200)
        self.assertEqual(c.count("login", 200, 200), 2)

    def test_empty_stream(self):
        self.assertEqual(self.counter_class().count("login", 0, 10), 0)

    def test_each_boundary(self):
        c = self.build([("a", 5), ("a", 7)])
        cases = [(5, 7, 2), (6, 7, 1), (5, 6, 1), (6, 6, 0), (5, 5, 1), (7, 7, 1), (0, 4, 0), (8, 9, 0)]
        for start, end, expected in cases:
            with self.subTest(start=start, end=end):
                self.assertEqual(c.count("a", start, end), expected)

    def test_start_after_end_is_zero_even_with_events_between(self):
        c = self.build([("a", 5), ("a", 6), ("a", 7)])
        self.assertEqual(c.count("a", 8, 4), 0)
        self.assertEqual(c.count("a", 6, 5), 0)

    def test_all_events_at_one_time(self):
        c = self.build([("a", 9)] * 50)
        self.assertEqual(c.count("a", 9, 9), 50)
        self.assertEqual(c.count("a", 0, 8), 0)
        self.assertEqual(c.count("a", 10, 20), 0)

    def test_negative_zero_and_large_times(self):
        c = self.build([("a", -5), ("a", 0), ("a", 10**18)])
        self.assertEqual(c.count("a", -5, 0), 2)
        self.assertEqual(c.count("a", -4, 10**18), 2)
        self.assertEqual(c.count("a", -10, -1), 1)

    def test_types_are_exact_strings(self):
        c = self.build([("Login", 1), ("login", 2), ("", 3)])
        self.assertEqual(c.count("login", 0, 9), 1)
        self.assertEqual(c.count("", 0, 9), 1)

    def test_bad_arguments(self):
        c = self.build([("a", 1)])
        for bad in (1.5, "2", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    c.receive("a", bad)
                with self.assertRaises(ValueError):
                    c.count("a", bad, 5)
                with self.assertRaises(ValueError):
                    c.count("a", 0, bad)
        for bad in (None, 3, b"a"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    c.receive(bad, 2)
                with self.assertRaises(ValueError):
                    c.count(bad, 0, 5)
        self.assertEqual(c.count("a", 0, 5), 1)

    def test_queries_store_nothing(self):
        c = self.build(SOURCE_EVENTS)
        before = pickle.dumps(c)
        for i in range(20):
            self.assertEqual(c.count(f"unknown {i}", 0, 1000), 0)
            c.count("login", i, 150)
        self.assertEqual(pickle.dumps(c), before)

    def test_many_equal_times_between_two_others(self):
        c = self.build([("a", 1)] + [("a", 2)] * 5000 + [("a", 3)])
        self.assertEqual(c.count("a", 2, 2), 5000)
        self.assertEqual(c.count("a", 1, 2), 5001)
        self.assertEqual(c.count("a", 3, 3), 1)

    def test_two_objects_share_nothing(self):
        self.build([("a", 1)])
        self.assertEqual(self.counter_class().count("a", 0, 5), 0)

    def random_times(self, rng, size):
        return [rng.randint(-15, 15) for _ in range(size)]

    def test_random_against_brute_force(self):
        rng = random.Random(9009)
        for _ in range(150):
            counter, seen = self.counter_class(), []
            for t in self.random_times(rng, rng.randint(0, 40)):
                kind = rng.choice("abc")
                counter.receive(kind, t)
                seen.append((kind, t))
                for _ in range(3):  # queries are mixed with events
                    q, s, e = rng.choice("abcd"), rng.randint(-18, 18), rng.randint(-18, 18)
                    self.assertEqual(counter.count(q, s, e), brute_count(seen, q, s, e))


class EventCounterTests(SharedCounterTests, unittest.TestCase):
    counter_class = EventCounter

    def random_times(self, rng, size):
        return sorted(super().random_times(rng, size))

    def test_decreasing_time_is_rejected_and_changes_nothing(self):
        c = self.build([("a", 10)])
        with self.assertRaises(ValueError):
            c.receive("a", 9)
        with self.assertRaises(ValueError):
            c.receive("b", 9)  # the order rule covers all types together
        self.assertEqual(c.count("a", 0, 20), 1)
        self.assertEqual(c.count("b", 0, 20), 0)
        c.receive("b", 10)  # an equal timestamp is fine
        self.assertEqual(c.count("b", 10, 10), 1)

    def test_order_rule_compares_with_the_newest_event(self):
        c = self.build([("a", 10), ("b", 20)])
        with self.assertRaises(ValueError):
            c.receive("a", 15)  # later than the last "a", but earlier than the last event
        self.assertEqual(c.count("a", 0, 30), 1)

    def test_order_rule_starts_with_the_first_event(self):
        c = self.build([("a", -100)])
        with self.assertRaises(ValueError):
            c.receive("a", -101)

    def test_rejected_type_does_not_move_the_clock(self):
        c = self.build([("a", 1)])
        with self.assertRaises(ValueError):
            c.receive(None, 50)
        c.receive("a", 2)
        self.assertEqual(c.count("a", 1, 2), 2)

    def test_many_queries_are_fast(self):
        n = 60_000
        c = self.build(("a", t) for t in range(n))
        began = time.perf_counter()
        for i in range(3_000):
            self.assertEqual(c.count("a", i, n - 1 - i), n - 2 * i)
        self.assertLess(time.perf_counter() - began, 2.0)


class OutOfOrderEventCounterTests(SharedCounterTests, unittest.TestCase):
    counter_class = OutOfOrderEventCounter

    def test_late_event_is_counted(self):
        c = self.build([("a", 10), ("a", 30), ("a", 20), ("a", 5)])
        self.assertEqual(c.count("a", 5, 20), 3)
        self.assertEqual(c.count("a", 11, 29), 1)

    def test_long_streams_in_hard_orders(self):
        n = 20_000
        shuffled = list(range(n))
        random.Random(1).shuffle(shuffled)
        for name, order in (("up", range(n)), ("down", range(n - 1, -1, -1)), ("mixed", shuffled)):
            with self.subTest(order=name):
                c = self.build(("a", t) for t in order)
                for start in range(0, n, 997):
                    self.assertEqual(c.count("a", start, n + 5), n - start)
                    self.assertEqual(c.count("a", -5, start), start + 1)


class RecentKeyWindowTests(unittest.TestCase):
    def build(self, capacity, records, **options):
        window = RecentKeyWindow(capacity, **options)
        for t, key in records:
            self.assertIsNone(window.record(t, key))
        return window

    def test_example_from_question(self):
        records = [(1, "a"), (2, "b"), (3, "b"), (5, "c")]
        strict = self.build(3, records)
        inclusive = self.build(3, records, inclusive=True)
        self.assertEqual([strict.count_unique_before(t) for t in (5, 6)], [1, 2])
        self.assertEqual([inclusive.count_unique_before(t) for t in (5, 6)], [2, 2])
        self.assertEqual([strict.most_frequent_before(t) for t in (6, 2)], ["b", None])
        self.assertEqual([inclusive.most_frequent_before(t) for t in (6, 2)], ["b", "b"])

    def test_rollover_happens_only_past_capacity(self):
        w = self.build(2, [(1, "a"), (2, "b")])
        self.assertEqual(w.count_unique_before(9), 2)
        w.record(3, "b")
        self.assertEqual(w.count_unique_before(9), 1)
        self.assertEqual(w.count_unique_before(2), 0)

    def test_dropped_records_do_not_affect_frequency(self):
        w = self.build(3, [(1, "a"), (1, "a"), (1, "a"), (2, "b"), (3, "b")])
        self.assertEqual(w.most_frequent_before(9), "b")

    def test_equal_times_drop_the_first_arrival(self):
        w = self.build(2, [(4, "x"), (4, "y"), (4, "z")])
        self.assertEqual(w.count_unique_before(5), 2)
        self.assertEqual(w.most_frequent_before(5), "y")

    def test_tie_takes_smallest_key(self):
        w = self.build(4, [(1, "z"), (2, "b"), (3, "z"), (4, "b")])
        self.assertEqual(w.most_frequent_before(9), "b")
        self.assertEqual(w.most_frequent_before(4), "z")

    def test_empty_window(self):
        w = RecentKeyWindow(1)
        self.assertEqual(w.count_unique_before(100), 0)
        self.assertIsNone(w.most_frequent_before(100))

    def test_empty_string_key_is_not_none(self):
        self.assertEqual(self.build(1, [(1, "")]).most_frequent_before(2), "")

    def test_bad_arguments(self):
        for bad in (0, -1, 2.0, None, True):
            with self.subTest(capacity=bad), self.assertRaises(ValueError):
                RecentKeyWindow(bad)
        w = self.build(2, [(5, "a")])
        for args in ((4, "a"), (6, None), ("6", "a"), (True, "a")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                w.record(*args)
        with self.assertRaises(ValueError):
            w.count_unique_before(1.5)
        with self.assertRaises(ValueError):
            w.most_frequent_before("9")
        self.assertEqual(w.count_unique_before(9), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(300):
            capacity, inclusive = rng.randint(1, 8), rng.random() < 0.5
            window, seen, now = RecentKeyWindow(capacity, inclusive=inclusive), [], 0
            for _ in range(rng.randint(0, 25)):
                now += rng.randint(0, 2)
                key = rng.choice("abcd")
                window.record(now, key)
                seen.append((now, key))
                q = rng.randint(now - 8, now + 2)
                unique, best = brute_window(seen, capacity, q, inclusive)
                self.assertEqual(window.count_unique_before(q), unique)
                self.assertEqual(window.most_frequent_before(q), best)


if __name__ == "__main__":
    unittest.main()
