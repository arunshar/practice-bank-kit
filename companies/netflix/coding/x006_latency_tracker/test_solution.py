"""Tests for x006. They import only public names from the module solution."""

import math
import random
import sys
import threading
import unittest

from solution import (
    MAX_TRACKABLE_LATENCY,
    MIN_RELATIVE_ERROR,
    MIN_TRACKABLE_LATENCY,
    ApproxLatencyTracker,
    LatencyTracker,
    WriteHeavyLatencyTracker,
)


class FakeClock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


def brute_percentile(latencies, percentile):
    """Sort and index. percentile is an int here, so the ceiling is exact."""
    if not latencies:
        return math.nan
    ordered = sorted(latencies)
    return ordered[(percentile * len(ordered) + 99) // 100 - 1]


def run_threads(targets):
    """Run the callables at once and re-raise the first error of any thread."""
    errors = []
    barrier = threading.Barrier(len(targets))

    def guarded(target):
        try:
            barrier.wait()
            target()
        except BaseException as error:  # A thread would otherwise hide it.
            errors.append(error)

    threads = [threading.Thread(target=guarded, args=(t,), daemon=True) for t in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    if any(thread.is_alive() for thread in threads):
        raise AssertionError("a thread is stuck, so there may be a deadlock")
    if errors:
        raise errors[0]


class PercentilePositionTests(unittest.TestCase):
    """With the latencies 1 to count, the answer equals its own position."""

    def position(self, count, percentile):
        tracker = LatencyTracker(10)
        for latency in range(1, count + 1):
            tracker.set_latency(5, latency)
        return tracker.get_percentile_latency(10, percentile)

    def test_p99_positions(self):
        cases = {1: 1, 2: 2, 99: 99, 100: 99, 101: 100, 200: 198, 201: 199, 1000: 990}
        for count, expected in cases.items():
            self.assertEqual(self.position(count, 99), expected, count)

    def test_no_floating_point_drift(self):
        # In floats, 0.07 * 100 and 0.55 * 100 land just above 7 and 55.
        self.assertEqual(self.position(100, 7), 7)
        self.assertEqual(self.position(100, 55), 55)
        self.assertEqual(self.position(1000, 99.9), 999)

    def test_ends_of_the_range(self):
        self.assertEqual(self.position(10, 100), 10)
        self.assertEqual(self.position(10, 1), 1)

    def test_bad_percentile(self):
        for count in (0, 10):
            for percentile in (0, -1, 101, 100.5, math.nan, True, "99", None):
                with self.assertRaises(ValueError):
                    self.position(count, percentile)


class ExactContract:
    """Tests that every exact tracker must pass."""

    def make(self, retention, **options):
        raise NotImplementedError

    def fill(self, tracker, samples):
        for timestamp, latency in samples:
            tracker.set_latency(timestamp, latency)

    def test_reported_example(self):
        tracker = self.make(100)
        self.fill(tracker, [(1000, 10.0), (1005, 20.0), (1010, 30.0)])
        self.assertEqual(tracker.get_p99_latency(20), 30.0)

    def test_empty_window(self):
        self.assertTrue(math.isnan(self.make(10).get_p99_latency(10)))
        self.assertEqual(self.make(10, empty_value=0.0).get_p99_latency(10), 0.0)

    def test_single_sample(self):
        tracker = self.make(10)
        tracker.set_latency(5, 7.5)
        for window in (0, 1, 10):
            self.assertEqual(tracker.get_p99_latency(window), 7.5)

    def test_ceil_rule(self):
        for count, expected in ((99, 99), (100, 99), (101, 100), (200, 198), (201, 199)):
            tracker = self.make(10)
            values = list(range(1, count + 1))
            random.Random(count).shuffle(values)
            self.fill(tracker, [(1, value) for value in values])
            self.assertEqual(tracker.get_p99_latency(10), expected, count)

    def test_window_edges_are_inclusive(self):
        tracker = self.make(100)
        self.fill(tracker, [(89, 500.0), (90, 400.0), (100, 1.0)])
        self.assertEqual(tracker.get_p99_latency(9), 1.0)
        self.assertEqual(tracker.get_p99_latency(10), 400.0)
        self.assertEqual(tracker.get_p99_latency(11), 500.0)

    def test_window_of_size_zero(self):
        tracker = self.make(100)
        self.fill(tracker, [(9, 50.0), (10, 1.0), (10, 2.0)])
        self.assertEqual(tracker.get_p99_latency(0), 2.0)

    def test_retention_edge_is_inclusive(self):
        tracker = self.make(10)
        self.fill(tracker, [(0, 9.0), (10, 1.0)])
        self.assertEqual(tracker.get_p99_latency(10), 9.0)
        tracker.set_latency(11, 1.0)
        self.assertEqual(tracker.get_p99_latency(10), 1.0)

    def test_retention_zero(self):
        tracker = self.make(0)
        self.fill(tracker, [(1, 5.0), (1, 6.0), (2, 1.0)])
        self.assertEqual(tracker.get_p99_latency(0), 1.0)

    def test_out_of_order_samples(self):
        tracker = self.make(10)
        self.fill(tracker, [(100, 1.0), (95, 7.0), (98, 3.0), (90, 8.0), (89, 99.0)])
        self.assertEqual(tracker.get_p99_latency(1), 1.0)
        self.assertEqual(tracker.get_p99_latency(2), 3.0)
        self.assertEqual(tracker.get_p99_latency(5), 7.0)
        self.assertEqual(tracker.get_p99_latency(10), 8.0)  # 89 is too old.

    def test_negative_timestamps(self):
        tracker = self.make(10)
        self.fill(tracker, [(-20, 9.0), (-10, 4.0), (-5, 2.0)])
        self.assertEqual(tracker.get_p99_latency(10), 4.0)

    def test_other_percentiles_and_duplicates(self):
        tracker = self.make(10)
        self.fill(tracker, [(1, v) for v in (5, 1, 5, 2, 5, 3, 5, 4, 5, 10)])
        self.assertEqual(tracker.get_percentile_latency(10, 1), 1)
        self.assertEqual(tracker.get_percentile_latency(10, 40), 4)
        self.assertEqual(tracker.get_percentile_latency(10, 50), 5)
        self.assertEqual(tracker.get_percentile_latency(10, 90), 5)
        self.assertEqual(tracker.get_percentile_latency(10, 90.1), 10)
        self.assertEqual(tracker.get_percentile_latency(10, 100), 10)

    def test_late_samples_after_a_partial_eviction(self):
        # A few old samples have just expired when late ones arrive.
        tracker = self.make(10)
        self.fill(tracker, [(t, float(t)) for t in range(12)])  # 0 has expired.
        self.fill(tracker, [(1, 100.0), (0, 999.0), (5, 50.0)])
        self.assertEqual(tracker.get_p99_latency(10), 100.0)
        self.assertEqual(tracker.get_p99_latency(9), 50.0)
        self.assertEqual(tracker.get_percentile_latency(10, 1), 1.0)
        self.fill(tracker, [(12, 12.0)])
        self.assertEqual(tracker.get_p99_latency(10), 50.0)

    def test_queries_do_not_change_the_answer(self):
        tracker = self.make(50)
        self.fill(tracker, [(0, 9.0), (50, 1.0)])
        self.assertEqual(tracker.get_p99_latency(1), 1.0)
        self.assertEqual(tracker.get_p99_latency(50), 9.0)

    def test_clock_defines_now(self):
        clock = FakeClock(100)
        tracker = self.make(20, clock=clock)
        self.assertTrue(math.isnan(tracker.get_p99_latency(20)))
        self.fill(tracker, [(100, 4.0), (105, 8.0)])
        self.assertEqual(tracker.get_p99_latency(20), 4.0)  # 105 is ahead of now.
        clock.now = 105
        self.assertEqual(tracker.get_p99_latency(20), 8.0)
        clock.now = 120
        self.assertEqual(tracker.get_percentile_latency(20, 1), 4.0)
        clock.now = 121
        self.assertEqual(tracker.get_percentile_latency(20, 1), 8.0)
        clock.now = 126
        self.assertTrue(math.isnan(tracker.get_p99_latency(20)))

    def test_clock_that_steps_back_is_ignored(self):
        clock = FakeClock(100)
        tracker = self.make(20, clock=clock)
        tracker.set_latency(100, 4.0)
        clock.now = 50
        self.assertEqual(tracker.get_p99_latency(0), 4.0)

    def test_validation(self):
        for retention in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                self.make(retention)
        tracker = self.make(10)
        for timestamp in (1.5, "1", True, None):
            with self.assertRaises(ValueError):
                tracker.set_latency(timestamp, 1.0)
        for latency in (-0.1, math.nan, math.inf, "1", True, None, 10**400, -(10**400)):
            with self.assertRaises(ValueError):
                tracker.set_latency(1, latency)
        for window in (-1, 11, 1.5, True, None):
            with self.assertRaises(ValueError):
                tracker.get_p99_latency(window)
        for percentile in (0, 101, math.nan):
            with self.assertRaises(ValueError):
                tracker.get_percentile_latency(10, percentile)
        # None of the rejected calls may leave a sample behind.
        self.assertTrue(math.isnan(tracker.get_p99_latency(10)))

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(150):
            retention = rng.randint(0, 30)
            tracker = self.make(retention)
            seen, base = [], rng.randint(-50, 50)
            for _ in range(rng.randint(1, 120)):
                base += rng.choice((0, 0, 1, 2, 9))
                timestamp = base - rng.choice((0, 0, 0, 3, 25))
                latency = rng.choice((rng.random() * 100, float(rng.randint(0, 5))))
                tracker.set_latency(timestamp, latency)
                seen.append((timestamp, latency))
                if rng.random() < 0.4:
                    now = max(t for t, _ in seen)
                    window = rng.randint(0, retention)
                    percentile = rng.choice((99, 99, 90, 50, 1, 100))
                    # A sample that arrived too late still falls outside every
                    # legal window, because now never moves back.
                    inside = [v for t, v in seen if now - window <= t]
                    self.assertEqual(
                        tracker.get_percentile_latency(window, percentile),
                        brute_percentile(inside, percentile),
                    )

    def test_concurrent_writes_lose_nothing(self):
        for seed in range(3):
            tracker = self.make(10_000)
            rng = random.Random(seed)
            plans = [
                [(rng.randint(0, 3000), rng.random()) for _ in range(1200)] for _ in range(8)
            ]
            run_threads([lambda plan=plan: self.fill(tracker, plan) for plan in plans])
            everything = [sample for plan in plans for sample in plan]
            now = max(t for t, _ in everything)
            for window in (0, 1, 10, 500, 1500, 3000):
                inside = [v for t, v in everything if t >= now - window]
                for percentile in (1, 50, 99, 100):
                    self.assertEqual(
                        tracker.get_percentile_latency(window, percentile),
                        brute_percentile(inside, percentile),
                    )

    def test_reads_during_writes_are_consistent(self):
        tracker = self.make(200)
        writers, per_writer = 4, 1500

        def write():
            # The latency equals the timestamp, so a correct maximum is now.
            for step in range(per_writer):
                tracker.set_latency(step, float(step))
                newest = tracker.get_percentile_latency(0, 100)
                if not step <= newest < per_writer:
                    raise AssertionError("a thread did not see its own write")

        def read():
            previous = -1.0
            for _ in range(1500):
                newest = tracker.get_percentile_latency(50, 100)
                if math.isnan(newest):
                    continue
                if newest < previous:
                    raise AssertionError("now moved back")
                previous = newest

        run_threads([write] * writers + [read] * 3)
        # Each of 201 retained timestamps holds four equal samples.
        expected = brute_percentile([v for v in range(1299, 1500) for _ in range(4)], 99)
        self.assertEqual(tracker.get_p99_latency(200), expected)


class LatencyTrackerTests(ExactContract, unittest.TestCase):
    def make(self, retention, **options):
        return LatencyTracker(retention, **options)

    def test_memory_stays_bounded(self):
        tracker = self.make(100)
        for timestamp in range(20_000):
            tracker.set_latency(timestamp, 1.0)
            self.assertLessEqual(tracker.sample_count(), 101)
        self.assertEqual(tracker.sample_count(), 101)
        tracker.set_latency(10**9, 1.0)
        self.assertEqual(tracker.sample_count(), 1)

    def test_a_read_evicts_when_a_clock_is_given(self):
        clock = FakeClock(0)
        tracker = self.make(10, clock=clock)
        for _ in range(50):
            tracker.set_latency(0, 1.0)
        clock.now = 11
        self.assertTrue(math.isnan(tracker.get_p99_latency(10)))
        self.assertEqual(tracker.sample_count(), 0)

    def test_late_sample_is_not_stored(self):
        tracker = self.make(10)
        tracker.set_latency(100, 1.0)
        tracker.set_latency(89, 1.0)
        self.assertEqual(tracker.sample_count(), 1)


class WriteHeavyLatencyTrackerTests(ExactContract, unittest.TestCase):
    def make(self, retention, **options):
        return WriteHeavyLatencyTracker(retention, writers=3, **options)

    def test_bad_writers(self):
        for writers in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                WriteHeavyLatencyTracker(10, writers=writers)

    def test_idle_thread_leaves_no_stale_sample_in_the_window(self):
        tracker = self.make(10)
        run_threads([lambda: tracker.set_latency(0, 99.0)])
        run_threads([lambda: tracker.set_latency(50, 1.0)])
        self.assertEqual(tracker.get_p99_latency(10), 1.0)
        self.assertEqual(tracker.sample_count(), 1)

    def test_memory_stays_bounded(self):
        tracker = self.make(100)
        for timestamp in range(5_000):
            tracker.set_latency(timestamp, 1.0)
        self.assertEqual(tracker.sample_count(), 101)

    def test_window_spans_samples_of_many_threads(self):
        tracker = self.make(10)
        for value in range(1, 8):
            run_threads([lambda v=value: tracker.set_latency(v, float(v))])
        self.assertEqual(tracker.get_percentile_latency(10, 100), 7.0)
        self.assertEqual(tracker.get_percentile_latency(10, 1), 1.0)
        self.assertEqual(tracker.get_percentile_latency(2, 1), 5.0)


class ApproxLatencyTrackerTests(unittest.TestCase):
    def assert_close(self, answer, exact, relative_error):
        self.assertLessEqual(abs(answer - exact), exact * relative_error * (1 + 1e-9))

    def test_reported_example(self):
        tracker = ApproxLatencyTracker(100)
        for timestamp, latency in ((1000, 10.0), (1005, 20.0), (1010, 30.0)):
            tracker.set_latency(timestamp, latency)
        self.assert_close(tracker.get_p99_latency(20), 30.0, 0.01)

    def test_empty(self):
        self.assertTrue(math.isnan(ApproxLatencyTracker(10).get_p99_latency(5)))
        self.assertEqual(ApproxLatencyTracker(10, empty_value=0.0).get_p99_latency(5), 0.0)

    def test_zero_and_the_trackable_limits(self):
        tracker = ApproxLatencyTracker(10)
        tracker.set_latency(1, 0)
        tracker.set_latency(1, MIN_TRACKABLE_LATENCY / 2)
        self.assertEqual(tracker.get_p99_latency(10), 0.0)
        tracker.set_latency(1, MIN_TRACKABLE_LATENCY)
        self.assert_close(tracker.get_p99_latency(10), MIN_TRACKABLE_LATENCY, 0.01)
        self.assertEqual(tracker.get_percentile_latency(10, 50), 0.0)
        tracker.set_latency(1, MAX_TRACKABLE_LATENCY)
        self.assert_close(tracker.get_p99_latency(10), MAX_TRACKABLE_LATENCY, 0.01)
        with self.assertRaises(ValueError):
            tracker.set_latency(1, MAX_TRACKABLE_LATENCY * 1.01)

    def test_smallest_relative_error(self):
        tracker = ApproxLatencyTracker(10, relative_error=MIN_RELATIVE_ERROR)
        for latency in (MIN_TRACKABLE_LATENCY, 0.3, 7.0, MAX_TRACKABLE_LATENCY):
            tracker.set_latency(1, latency)
            answer = tracker.get_percentile_latency(10, 100)
            self.assertLessEqual(abs(answer - latency), latency * MIN_RELATIVE_ERROR * 1.01)

    def test_a_query_covers_whole_buckets(self):
        tracker = ApproxLatencyTracker(100, bucket_width=10)
        for timestamp, latency in ((9, 900.0), (10, 500.0), (25, 1.0)):
            tracker.set_latency(timestamp, latency)
        self.assert_close(tracker.get_p99_latency(5), 1.0, 0.01)  # From 20.
        self.assert_close(tracker.get_p99_latency(6), 500.0, 0.01)  # From 19.
        self.assert_close(tracker.get_p99_latency(15), 500.0, 0.01)  # From 10.
        self.assert_close(tracker.get_p99_latency(16), 900.0, 0.01)  # From 9.

    def test_random_against_brute_force(self):
        rng = random.Random(60)
        for _ in range(150):
            retention, width = rng.randint(0, 40), rng.choice((1, 1, 3, 10))
            error = rng.choice((0.001, 0.01, 0.2))
            tracker = ApproxLatencyTracker(retention, width, error)
            seen, base = [], rng.randint(-50, 50)
            for _ in range(rng.randint(1, 120)):
                base += rng.choice((0, 0, 1, 2, 9))
                timestamp = base - rng.choice((0, 0, 0, 3, 25))
                latency = rng.choice((0.0, 1.0, 10 ** rng.uniform(-6, 9)))
                tracker.set_latency(timestamp, latency)
                seen.append((timestamp, latency))
                if rng.random() < 0.4:
                    now = max(t for t, _ in seen)
                    window = rng.randint(0, retention)
                    percentile = rng.choice((99, 90, 50, 1, 100))
                    start = (now - window) // width * width
                    exact = brute_percentile([v for t, v in seen if t >= start], percentile)
                    answer = tracker.get_percentile_latency(window, percentile)
                    self.assert_close(answer, exact, error)

    def test_memory_does_not_follow_traffic(self):
        tracker = ApproxLatencyTracker(100, bucket_width=10, relative_error=0.05)
        rng = random.Random(1)
        sizes = []
        for timestamp in range(0, 2000):
            for _ in range(20):
                tracker.set_latency(timestamp, rng.uniform(1, 100))
            sizes.append(tracker.stored_count())
        # 11 buckets touch a full window, and [1, 100] spans at most 48 bins.
        self.assertLessEqual(max(sizes), 11 * 48)
        tracker.set_latency(10**9, 1.0)
        self.assertEqual(tracker.stored_count(), 1)

    def test_concurrent_writes_lose_nothing(self):
        tracker = ApproxLatencyTracker(1000)

        def write():
            for step in range(3000):
                tracker.set_latency(step % 7, 1.0 if step % 2 else 1000.0)
                if step % 100 == 0:
                    tracker.get_p99_latency(1000)

        run_threads([write] * 8)
        # Exactly half of the 24000 samples are small, so the rank is exact.
        self.assert_close(tracker.get_percentile_latency(1000, 50), 1.0, 0.01)
        self.assert_close(tracker.get_percentile_latency(1000, 50.01), 1000.0, 0.01)

    def test_validation(self):
        for options in (
            {"retention": -1},
            {"retention": 5, "bucket_width": 0},
            {"retention": 5, "bucket_width": 1.5},
            {"retention": 5, "relative_error": 0},
            {"retention": 5, "relative_error": 1},
            {"retention": 5, "relative_error": math.nan},
            {"retention": 5, "relative_error": 1e-17},
        ):
            with self.assertRaises(ValueError):
                ApproxLatencyTracker(**options)
        tracker = ApproxLatencyTracker(5)
        for timestamp, latency in ((1.5, 1.0), (1, -1.0), (1, math.nan), (1, math.inf)):
            with self.assertRaises(ValueError):
                tracker.set_latency(timestamp, latency)
        for window in (-1, 6):
            with self.assertRaises(ValueError):
                tracker.get_p99_latency(window)
        with self.assertRaises(ValueError):
            tracker.get_percentile_latency(5, 0)


def setUpModule():
    # Switch threads very often, so a missing lock is likely to show.
    global _old_interval
    _old_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)


def tearDownModule():
    sys.setswitchinterval(_old_interval)


if __name__ == "__main__":
    unittest.main()
