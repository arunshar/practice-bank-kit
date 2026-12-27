"""Tests for b097. Brute-force references live in this file."""

import random
import tracemalloc
import unittest
from collections import Counter

from solution import (
    AnyTieTracker,
    BusiestServiceTracker,
    LateEventTracker,
    busiest_at,
    peak_window,
)

BAD_INTS = [1.0, "1", None, True]
BAD_NAMES = ["", None, 7, b"auth"]


def brute_counts(events, window, now):
    return Counter(name for t, name in events if now - window < t <= now)


def brute_ranking(events, window, now):
    counts = brute_counts(events, window, now)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def brute_busiest(events, window, now):
    ranking = brute_ranking(events, window, now)
    return ranking[0] if ranking else None


def brute_peak(events, window):
    """Try every integer window end that can hold an event."""
    if not events:
        return None
    times = [t for t, _ in events]
    options = []
    for end in range(min(times), max(times) + window):
        for name, count in brute_counts(events, window, end).items():
            options.append((-count, name, end))
    count, name, end = min(options)
    return name, -count, end


class ExampleTests(unittest.TestCase):
    def test_example_1_events_leave_the_window(self):
        tracker = BusiestServiceTracker(10)
        tracker.record(1, "auth")
        tracker.record(3, "search")
        tracker.record(4, "auth")
        self.assertEqual(tracker.busiest(4), ("auth", 2))
        self.assertEqual(tracker.busiest(10), ("auth", 2))
        self.assertEqual(tracker.busiest(11), ("auth", 1))
        self.assertEqual(tracker.busiest(13), ("auth", 1))
        self.assertIsNone(tracker.busiest(14))

    def test_example_2_tie_goes_to_first_name(self):
        tracker = BusiestServiceTracker(5)
        tracker.record(5, "video")
        tracker.record(5, "feed")
        self.assertEqual(tracker.busiest(5), ("feed", 1))
        tracker.record(6, "video")
        self.assertEqual(tracker.busiest(6), ("video", 2))

    def test_example_3_time_cannot_go_back(self):
        tracker = BusiestServiceTracker(5)
        tracker.record(8, "auth")
        with self.assertRaises(ValueError):
            tracker.record(7, "auth")
        with self.assertRaises(ValueError):
            tracker.busiest(7)
        self.assertEqual(tracker.busiest(8), ("auth", 1))


class BaseTests(unittest.TestCase):
    def test_empty_tracker(self):
        self.assertIsNone(BusiestServiceTracker(3).busiest(0))

    def test_window_of_one_holds_one_time_unit(self):
        tracker = BusiestServiceTracker(1)
        tracker.record(5, "a")
        tracker.record(5, "a")
        self.assertEqual(tracker.busiest(5), ("a", 2))
        self.assertIsNone(tracker.busiest(6))

    def test_negative_times(self):
        tracker = BusiestServiceTracker(3)
        tracker.record(-5, "a")
        self.assertEqual(tracker.busiest(-3), ("a", 1))
        self.assertIsNone(tracker.busiest(-2))

    def test_leader_falls_and_rises_again(self):
        tracker = BusiestServiceTracker(4)
        for t, name in [(1, "b"), (1, "b"), (1, "b"), (3, "b"), (3, "a"), (3, "a")]:
            tracker.record(t, name)
        self.assertEqual(tracker.busiest(4), ("b", 4))
        self.assertEqual(tracker.busiest(5), ("a", 2))
        tracker.record(5, "b")
        tracker.record(5, "b")
        self.assertEqual(tracker.busiest(5), ("b", 3))
        self.assertEqual(tracker.busiest(7), ("b", 2))

    def test_tie_is_case_sensitive(self):
        tracker = BusiestServiceTracker(4)
        tracker.record(1, "auth")
        tracker.record(1, "Zoo")
        self.assertEqual(tracker.busiest(1), ("Zoo", 1))

    def test_query_moves_the_clock(self):
        tracker = BusiestServiceTracker(5)
        tracker.record(1, "a")
        tracker.busiest(4)
        with self.assertRaises(ValueError):
            tracker.record(3, "a")
        tracker.record(4, "a")
        self.assertEqual(tracker.busiest(4), ("a", 2))

    def test_failed_call_changes_nothing(self):
        tracker = BusiestServiceTracker(5)
        tracker.record(1, "a")
        with self.assertRaises(ValueError):
            tracker.record(100, "")
        with self.assertRaises(ValueError):
            tracker.top_k(100, 0)
        self.assertEqual(tracker.busiest(1), ("a", 1))

    def test_counts_survive_a_large_expiry(self):
        # Fifty events leave at once, and "a" must keep its lower counts.
        tracker = BusiestServiceTracker(10)
        for _ in range(50):
            tracker.record(0, "z")
        for t, name in [(1, "a"), (1, "a"), (5, "a"), (5, "a"), (5, "b")]:
            tracker.record(t, name)
        self.assertEqual(tracker.busiest(9), ("z", 50))
        self.assertEqual(tracker.busiest(10), ("a", 4))
        self.assertEqual(tracker.busiest(11), ("a", 2))
        self.assertIsNone(tracker.busiest(15))

    def test_memory_follows_the_window_without_queries(self):
        tracker = BusiestServiceTracker(1)
        tracemalloc.start()
        try:
            for t in range(50_000):
                tracker.record(t, "a")
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 1_000_000)
        self.assertEqual(tracker.busiest(49_999), ("a", 1))

    def test_adversarial_names_are_compared_by_code_point(self):
        # ASCII "2" comes before the Arabic-Indic digit two, and the two differ.
        tracker = BusiestServiceTracker(3)
        tracker.record(0, "svc\u0662")
        tracker.record(0, "svc2")
        self.assertEqual(tracker.busiest(0), ("svc2", 1))
        self.assertEqual(tracker.top_k(0, 5), [("svc2", 1), ("svc\u0662", 1)])

    def test_adversarial_queries_between_expiries(self):
        # A query pops stale entries at every step while the leader falls.
        tracker = BusiestServiceTracker(40)
        for t in range(40):
            tracker.record(t, "a")
        for _ in range(20):
            tracker.record(39, "b")
        for now in range(39, 80):
            left = max(0, 79 - now)
            expected = ("a", left) if left >= 20 else ("b", 20)
            self.assertEqual(tracker.busiest(now), expected if now < 79 else None)


class ValidationTests(unittest.TestCase):
    def test_window(self):
        for cls in (BusiestServiceTracker, AnyTieTracker, LateEventTracker):
            for bad in BAD_INTS + [0, -1]:
                with self.subTest(cls=cls.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        cls(bad)
        for bad in BAD_INTS + [0, -1]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    busiest_at([], bad, [])
                with self.assertRaises(ValueError):
                    peak_window([], bad)

    def test_times_and_names(self):
        for cls in (BusiestServiceTracker, AnyTieTracker, LateEventTracker):
            tracker = cls(5)
            for bad in BAD_INTS:
                with self.subTest(cls=cls.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        tracker.record(bad, "a")
                    with self.assertRaises(ValueError):
                        tracker.busiest(bad)
            for bad in BAD_NAMES:
                with self.subTest(cls=cls.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        tracker.record(1, bad)

    def test_finished_log_inputs(self):
        for bad in BAD_INTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    busiest_at([(1, "a")], 5, [bad])
                with self.assertRaises(ValueError):
                    busiest_at([(bad, "a")], 5, [1])
                with self.assertRaises(ValueError):
                    peak_window([(bad, "a")], 5)
        for bad in BAD_NAMES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    peak_window([(1, bad)], 5)

    def test_k(self):
        for bad in BAD_INTS + [0, -1]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    BusiestServiceTracker(5).top_k(1, bad)


class VariantTests(unittest.TestCase):
    def test_any_tie_expiry(self):
        tracker = AnyTieTracker(3)
        self.assertIsNone(tracker.busiest(0))
        tracker.record(1, "a")
        tracker.record(1, "a")
        tracker.record(2, "b")
        self.assertEqual(tracker.busiest(3), ("a", 2))
        self.assertEqual(tracker.busiest(4), ("b", 1))
        self.assertIsNone(tracker.busiest(5))

    def test_top_k(self):
        tracker = BusiestServiceTracker(10)
        self.assertEqual(tracker.top_k(0, 3), [])
        for name in ["c", "b", "a", "c"]:
            tracker.record(1, name)
        self.assertEqual(tracker.top_k(1, 2), [("c", 2), ("a", 1)])
        self.assertEqual(tracker.top_k(1, 9), [("c", 2), ("a", 1), ("b", 1)])
        self.assertEqual(tracker.top_k(11, 9), [])

    def test_late_events(self):
        tracker = LateEventTracker(10)
        self.assertTrue(tracker.record(20, "a"))
        self.assertTrue(tracker.record(11, "b"))   # the oldest time that counts
        self.assertFalse(tracker.record(10, "b"))  # exactly one window old
        self.assertTrue(tracker.record(12, "b"))
        self.assertEqual(tracker.busiest(20), ("b", 2))
        self.assertEqual(tracker.busiest(21), ("a", 1))
        with self.assertRaises(ValueError):
            tracker.busiest(20)
        self.assertTrue(tracker.record(20, "b"))   # late but inside the window
        self.assertEqual(tracker.busiest(22), ("a", 1))

    def test_finished_log(self):
        events = [(4, "auth"), (1, "auth"), (3, "search")]
        self.assertEqual(
            busiest_at(events, 10, [14, 4, 0, 11, 4]),
            [None, ("auth", 2), None, ("auth", 1), ("auth", 2)],
        )
        self.assertEqual(busiest_at(events, 10, []), [])
        self.assertEqual(busiest_at([], 10, [1]), [None])

    def test_peak_window(self):
        self.assertIsNone(peak_window([], 5))
        self.assertEqual(peak_window([(1, "a"), (6, "a")], 5), ("a", 1, 1))
        self.assertEqual(peak_window([(5, "a"), (1, "a")], 5), ("a", 2, 5))
        # Both reach 2. The smaller name wins although it peaks later.
        events = [(1, "b"), (2, "b"), (50, "a"), (51, "a"), (90, "a"), (91, "a")]
        self.assertEqual(peak_window(events, 5), ("a", 2, 51))


class RandomTests(unittest.TestCase):
    def test_streams_match_brute_force(self):
        rng = random.Random(97)
        for _ in range(400):
            window = rng.randint(1, 8)
            names = "abcde"[: rng.randint(1, 5)]
            base, any_tie = BusiestServiceTracker(window), AnyTieTracker(window)
            events, now = [], rng.randint(-5, 5)
            for _ in range(60):
                now += rng.choice([0, 0, 0, 1, 1, 2, window])
                if rng.random() < 0.7:
                    name = rng.choice(names)
                    events.append((now, name))
                    base.record(now, name)
                    any_tie.record(now, name)
                else:
                    expected = brute_busiest(events, window, now)
                    self.assertEqual(base.busiest(now), expected)
                    k = rng.randint(1, 6)
                    ranking = brute_ranking(events, window, now)
                    self.assertEqual(base.top_k(now, k), ranking[:k])
                    found = any_tie.busiest(now)
                    if expected is None:
                        self.assertIsNone(found)
                    else:
                        self.assertEqual(found[1], expected[1])
                        self.assertIn(found, ranking)

    def test_adversarial_bursts_match_brute_force(self):
        # Large bursts expire together, so the heap is rebuilt many times.
        rng = random.Random(970)
        for _ in range(60):
            window = rng.randint(2, 6)
            base, late = BusiestServiceTracker(window), LateEventTracker(window)
            any_tie = AnyTieTracker(window)
            events, now = [], 0
            for _ in range(25):
                now += rng.randint(0, 2)
                name = rng.choice("abc")
                for _ in range(rng.choice([1, 2, 30])):
                    events.append((now, name))
                    for tracker in (base, late, any_tie):
                        tracker.record(now, name)
                if rng.random() < 0.4:
                    expected = brute_busiest(events, window, now)
                    self.assertEqual(base.busiest(now), expected)
                    self.assertEqual(late.busiest(now), expected)
                    self.assertEqual(any_tie.busiest(now)[1], expected[1])

    def test_late_streams_match_brute_force(self):
        rng = random.Random(98)
        for _ in range(300):
            window = rng.randint(1, 8)
            tracker = LateEventTracker(window)
            events, clock = [], None
            for _ in range(60):
                around = 0 if clock is None else clock
                if rng.random() < 0.7:
                    t, name = around + rng.randint(-10, 2), rng.choice("abcd")
                    counted = clock is None or t > clock - window
                    self.assertEqual(tracker.record(t, name), counted)
                    events.append((t, name))
                    clock = t if clock is None else max(clock, t)
                else:
                    clock = around + rng.choice([0, 0, 1, 3])
                    self.assertEqual(
                        tracker.busiest(clock), brute_busiest(events, window, clock)
                    )

    def test_finished_logs_match_brute_force(self):
        rng = random.Random(99)
        for _ in range(400):
            window = rng.randint(1, 8)
            events = [
                (rng.randint(-10, 15), rng.choice("abcd"))
                for _ in range(rng.randint(0, 25))
            ]
            queries = [rng.randint(-12, 25) for _ in range(10)]
            self.assertEqual(
                busiest_at(events, window, queries),
                [brute_busiest(events, window, q) for q in queries],
            )
            self.assertEqual(peak_window(events, window), brute_peak(events, window))


if __name__ == "__main__":
    unittest.main()
