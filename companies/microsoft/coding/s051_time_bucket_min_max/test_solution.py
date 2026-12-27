"""Tests for s051. Run with: practicebank test s051 --target solution"""

import random
import unittest

from solution import (
    LateBucketAggregator,
    bucket_min_max,
    bucket_min_max_with_gaps,
    bucket_time_range,
    merge_bucket_maps,
    session_min_max,
    sliding_min_max,
    stream_bucket_min_max,
)

EXAMPLE_1 = [(1, 5), (3, 2), (9, 8), (10, 4), (12, 7), (25, 1)]
NAN = float("nan")


def brute_buckets(events, width):
    """Walk every bucket over the span and scan all events for each one."""
    result = {}
    if not events:
        return result
    start = 0
    while start > min(t for t, _ in events):
        start -= width
    while start <= max(t for t, _ in events):
        inside = [v for t, v in events if start <= t < start + width]
        if inside:
            result[start] = (min(inside), max(inside))
        start += width
    return result


def random_events(rng, ordered=False):
    times = [rng.randint(-30, 30) for _ in range(rng.randint(0, 25))]
    if ordered:
        times.sort()
    return [(t, rng.randint(-9, 9)) for t in times]


class BaseTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(bucket_min_max(EXAMPLE_1, 10), {0: (2, 8), 10: (4, 7), 20: (1, 1)})

    def test_example_2_out_of_order(self):
        events = [(12, 3), (2, 9), (11, -4), (4, 9)]
        self.assertEqual(bucket_min_max(events, 5), {10: (-4, 3), 0: (9, 9)})

    def test_example_3_negative_times(self):
        events = [(-1, 6), (0, 2), (-10, 1), (-11, 3)]
        self.assertEqual(bucket_min_max(events, 10), {-10: (1, 6), 0: (2, 2), -20: (3, 3)})

    def test_example_4_empty(self):
        self.assertEqual(bucket_min_max([], 10), {})

    def test_width_one_and_equal_times(self):
        self.assertEqual(bucket_min_max([(4, 1), (4, 3), (5, 2)], 1), {4: (1, 3), 5: (2, 2)})

    def test_all_values_below_or_above_zero(self):
        self.assertEqual(bucket_min_max([(0, -5), (1, -2)], 10), {0: (-5, -2)})
        self.assertEqual(bucket_min_max([(0, 5), (1, 2)], 10), {0: (2, 5)})

    def test_infinity_and_floats(self):
        events = [(0, float("inf")), (1, 0.5), (2, float("-inf"))]
        self.assertEqual(bucket_min_max(events, 3), {0: (float("-inf"), float("inf"))})

    def test_large_timestamps_stay_exact(self):
        t = 10**18 + 7
        self.assertEqual(bucket_min_max([(t, 1)], 10), {10**18: (1, 1)})

    def test_reads_a_one_shot_iterator(self):
        self.assertEqual(bucket_min_max(iter(EXAMPLE_1), 10), bucket_min_max(EXAMPLE_1, 10))

    def test_invalid_width(self):
        for width in (0, -1, 2.0, True, "3", None):
            with self.subTest(width=width), self.assertRaises(ValueError):
                bucket_min_max(EXAMPLE_1, width)

    def test_invalid_events(self):
        for event in ((1.5, 1), (True, 1), ("1", 1), (1, NAN), (1, "2"), (1, None), (1, True)):
            with self.subTest(event=event), self.assertRaises(ValueError):
                bucket_min_max([(0, 0), event], 10)

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(1500):
            events, width = random_events(rng), rng.randint(1, 12)
            self.assertEqual(bucket_min_max(events, width), brute_buckets(events, width))

    def test_negative_times_beyond_float_precision(self):
        # Division through a float would put both events in a wrong bucket.
        t = -(10**18) - 1
        self.assertEqual(
            bucket_min_max([(t, 1), (t + 1, 2)], 10), {-(10**18) - 10: (1, 1), -(10**18): (2, 2)}
        )

    def test_large_input(self):
        rng = random.Random(7)
        events = [(i, rng.randint(-1000, 1000)) for i in range(200_000)]
        rng.shuffle(events)
        result = bucket_min_max(events, 2)
        self.assertEqual(len(result), 100_000)


class StreamTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            list(stream_bucket_min_max(EXAMPLE_1, 10)), [(0, 2, 8), (10, 4, 7), (20, 1, 1)]
        )

    def test_empty(self):
        self.assertEqual(list(stream_bucket_min_max([], 10)), [])

    def test_bucket_is_reported_when_a_later_one_begins(self):
        read = []

        def endless():
            t = 0
            while True:
                read.append(t)
                yield t, t
                t += 1

        out = stream_bucket_min_max(endless(), 10)
        self.assertEqual(next(out), (0, 0, 9))
        self.assertEqual(read[-1], 10)
        self.assertEqual(next(out), (10, 10, 19))
        self.assertEqual(read[-1], 20)

    def test_bad_width_fails_at_the_call(self):
        with self.assertRaises(ValueError):
            stream_bucket_min_max([], 0)

    def test_time_going_backward(self):
        with self.assertRaises(ValueError):
            list(stream_bucket_min_max([(5, 1), (4, 1)], 10))

    def test_random(self):
        rng = random.Random(52)
        for _ in range(800):
            events, width = random_events(rng, ordered=True), rng.randint(1, 12)
            expected = [(s, *p) for s, p in sorted(brute_buckets(events, width).items())]
            self.assertEqual(list(stream_bucket_min_max(events, width)), expected)


class GapAndTimeRangeTests(unittest.TestCase):
    def test_gap_example(self):
        self.assertEqual(
            bucket_min_max_with_gaps([(35, 2), (5, 1)], 10),
            [(0, (1, 1)), (10, None), (20, None), (30, (2, 2))],
        )

    def test_gap_edges(self):
        self.assertEqual(bucket_min_max_with_gaps([], 10), [])
        self.assertEqual(bucket_min_max_with_gaps([(7, 3)], 1), [(7, (3, 3))])
        self.assertEqual(
            bucket_min_max_with_gaps([(-11, 3), (0, 2)], 10),
            [(-20, (3, 3)), (-10, None), (0, (2, 2))],
        )
        with self.assertRaises(ValueError):
            bucket_min_max_with_gaps([], 0)

    def test_time_range(self):
        self.assertEqual(bucket_time_range([3, 14, 8, 11], 10), {0: (3, 8), 10: (11, 14)})
        self.assertEqual(bucket_time_range([], 10), {})
        with self.assertRaises(ValueError):
            bucket_time_range([1.5], 10)


class LateTests(unittest.TestCase):
    def test_example(self):
        agg = LateBucketAggregator(10, 5)
        for event in ((3, 1), (12, 7), (8, 9)):
            self.assertEqual(agg.add(*event), [])
        self.assertEqual(agg.add(15, 2), [(0, 1, 9)])
        self.assertEqual(agg.add(9, 100), [])
        self.assertEqual(agg.dropped, 1)
        self.assertEqual(agg.flush(), [(10, 2, 7)])

    def test_one_event_closes_several_in_order(self):
        agg = LateBucketAggregator(10, 20)
        for t in (25, 5, 15):
            self.assertEqual(agg.add(t, t), [])
        self.assertEqual(agg.add(100, 0), [(0, 5, 5), (10, 15, 15), (20, 25, 25)])

    def test_dropped_event_does_not_open_a_missing_bucket(self):
        agg = LateBucketAggregator(10, 0)
        agg.add(50, 1)
        self.assertEqual(agg.add(5, 1), [])
        self.assertEqual(agg.dropped, 1)
        self.assertEqual(agg.flush(), [(50, 1, 1)])

    def test_zero_lateness_closes_exactly_at_the_bucket_end(self):
        agg = LateBucketAggregator(10, 0)
        self.assertEqual(agg.add(-1, 4), [])
        self.assertEqual(agg.add(-10, 6), [])  # Late, but its bucket is still open.
        self.assertEqual(agg.add(0, 5), [(-10, 4, 6)])
        self.assertEqual(agg.add(-1, 0), [])
        self.assertEqual((agg.dropped, agg.flush()), (1, [(0, 5, 5)]))

    def test_rejected_add_changes_nothing(self):
        agg = LateBucketAggregator(10, 0)
        agg.add(5, 1)
        for event in ((99, NAN), (99.5, 1)):
            with self.assertRaises(ValueError):
                agg.add(*event)
        self.assertEqual(agg.add(6, 3), [])
        self.assertEqual((agg.dropped, agg.flush()), (0, [(0, 1, 3)]))

    def test_invalid_settings_and_use_after_flush(self):
        for args in ((0, 1), (10, -1), (10, 1.5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                LateBucketAggregator(*args)
        agg = LateBucketAggregator(10, 0)
        self.assertEqual(agg.flush(), [])
        with self.assertRaises(ValueError):
            agg.add(1, 1)
        with self.assertRaises(ValueError):
            agg.flush()

    def test_random_against_the_written_rule(self):
        rng = random.Random(53)
        for _ in range(800):
            events = random_events(rng)
            width, lateness = rng.randint(1, 8), rng.randint(0, 20)
            agg = LateBucketAggregator(width, lateness)
            kept, dropped, reported, latest = [], 0, set(), None
            for t, v in events:
                latest = t if latest is None else max(latest, t)
                limit = latest - lateness
                if t // width * width + width <= limit:
                    dropped += 1
                else:
                    kept.append((t, v))
                expected = [
                    (s, *p)
                    for s, p in sorted(brute_buckets(kept, width).items())
                    if s + width <= limit and s not in reported
                ]
                reported.update(b[0] for b in expected)
                self.assertEqual(agg.add(t, v), expected)
            rest = [
                (s, *p)
                for s, p in sorted(brute_buckets(kept, width).items())
                if s not in reported
            ]
            self.assertEqual((agg.dropped, agg.flush()), (dropped, rest))


class SlidingTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            sliding_min_max([(1, 4), (3, 9), (6, 5), (8, 1)], 5),
            [(4, 4), (4, 9), (5, 9), (1, 5)],
        )

    def test_edges(self):
        self.assertEqual(sliding_min_max([], 5), [])
        self.assertEqual(sliding_min_max([(2, 5), (2, 1)], 1), [(5, 5), (1, 5)])
        with self.assertRaises(ValueError):
            sliding_min_max([(2, 5), (1, 1)], 5)
        with self.assertRaises(ValueError):
            sliding_min_max([], 0)

    def test_equal_values_survive_until_the_last_one_leaves(self):
        events = [(-5, 3), (-3, 3), (0, 7), (2, 7), (3, 5)]
        self.assertEqual(
            sliding_min_max(events, 5), [(3, 3), (3, 3), (3, 7), (7, 7), (5, 7)]
        )

    def test_random(self):
        rng = random.Random(54)
        for _ in range(800):
            events, width = random_events(rng, ordered=True), rng.randint(1, 15)
            expected = []
            for i, (now, _) in enumerate(events):
                inside = [v for t, v in events[: i + 1] if now - width < t <= now]
                expected.append((min(inside), max(inside)))
            self.assertEqual(sliding_min_max(events, width), expected)


class SessionAndMergeTests(unittest.TestCase):
    def test_session_example(self):
        self.assertEqual(
            session_min_max([(1, 4), (6, 9), (12, 5)], 5), [(1, 6, 4, 9), (12, 12, 5, 5)]
        )

    def test_session_edges(self):
        self.assertEqual(session_min_max([], 5), [])
        self.assertEqual(
            session_min_max([(1, 4), (1, 2), (2, 7)], 0), [(1, 1, 2, 4), (2, 2, 7, 7)]
        )
        with self.assertRaises(ValueError):
            session_min_max([], -1)
        with self.assertRaises(ValueError):
            session_min_max([(3, 1), (2, 1)], 5)

    def test_session_random(self):
        rng = random.Random(55)
        for _ in range(500):
            events, gap = random_events(rng, ordered=True), rng.randint(0, 8)
            cuts = [i for i in range(1, len(events)) if events[i][0] - events[i - 1][0] > gap]
            edges = [0] + cuts + [len(events)]
            expected = []
            for a, b in zip(edges, edges[1:]):
                group = events[a:b]
                if group:
                    values = [v for _, v in group]
                    expected.append((group[0][0], group[-1][0], min(values), max(values)))
            self.assertEqual(session_min_max(events, gap), expected)

    def test_merge_matches_one_machine(self):
        rng = random.Random(56)
        for _ in range(300):
            events, width = random_events(rng), rng.randint(1, 12)
            shards = [events[i::3] for i in range(3)]
            parts = [bucket_min_max(shard, width) for shard in shards]
            copies = [dict(part) for part in parts]
            self.assertEqual(merge_bucket_maps(parts), brute_buckets(events, width))
            self.assertEqual(parts, copies)

    def test_merge_empty(self):
        self.assertEqual(merge_bucket_maps([]), {})
        self.assertEqual(merge_bucket_maps([{}, {0: (1, 2)}]), {0: (1, 2)})


if __name__ == "__main__":
    unittest.main()
