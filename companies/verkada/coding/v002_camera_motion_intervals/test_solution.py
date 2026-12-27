"""Tests for v002: camera motion intervals."""

import random
import unittest

from solution import (
    MotionTracker,
    common_motion_intervals,
    common_motion_intervals_many_cameras,
    motion_intervals,
    overlap_of_intervals,
)

SOURCE = [
    [1, 0.4], [5, 0.2], [11, 0.9], [15, 0.9],
    [17, 0.8], [25, 0.5], [27, 0.8], [36, 0.9],
]
BOTH = (common_motion_intervals, common_motion_intervals_many_cameras)


def on(*times):
    """Qualifying readings at the given times."""
    return [[t, 1.0] for t in times]


def runs(*spans):
    """A stream whose motion intervals are the given spans, with a quiet reading after each."""
    stream = []
    for start, end in spans:
        stream.append([start, 1.0])
        if end != start:
            stream.append([end, 1.0])
        stream.append([end + 0.5, 0.0])
    return stream


def brute_force(streams, threshold, strict):
    """Test every half step of time directly. Timestamps must be small non-negative integers."""
    if not streams:
        return []

    def good(value):
        return value > threshold if strict else value >= threshold

    def covered(stream, doubled):
        for t, value in stream:
            if 2 * t == doubled:
                return good(value)
        for (a, x), (b, y) in zip(stream, stream[1:]):
            if 2 * a < doubled < 2 * b:
                return good(x) and good(y)
        return False

    top = max((t for stream in streams for t, _ in stream), default=0)
    result, start = [], None
    for doubled in range(2 * top + 2):
        if all(covered(stream, doubled) for stream in streams):
            if start is None:
                start = doubled
            last = doubled
        elif start is not None:
            result.append([start // 2, last // 2])
            start = None
    return result


class SingleCameraTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(motion_intervals(SOURCE, 0.8), [[11, 17], [27, 36]])

    def test_source_example_strict(self):
        self.assertEqual(motion_intervals(SOURCE, 0.8, strict=True), [[11, 15], [36, 36]])

    def test_single_qualifying_reading(self):
        self.assertEqual(motion_intervals([[1, 0.1], [4, 0.9], [6, 0.2]], 0.8), [[4, 4]])

    def test_empty_and_quiet(self):
        self.assertEqual(motion_intervals([], 0.5), [])
        self.assertEqual(motion_intervals([[1, 0.1], [2, 0.2]], 0.5), [])

    def test_run_from_time_zero_to_the_end(self):
        self.assertEqual(motion_intervals(on(0, 3, 9), 0.5), [[0, 9]])

    def test_long_gap_does_not_split(self):
        self.assertEqual(motion_intervals(on(1, 10**9), 0.5), [[1, 10**9]])

    def test_tuples_and_threshold_limits(self):
        self.assertEqual(motion_intervals([(1, 0.0), (2, 1.0)], 0), [[1, 2]])
        self.assertEqual(motion_intervals([(1, 0.0), (2, 1.0)], 1), [[2, 2]])
        self.assertEqual(motion_intervals([(1, 1.0)], 1, strict=True), [])

    def test_bad_input(self):
        for readings in (
            [[2, 0.9], [1, 0.9]],
            [[1, 0.9], [1, 0.9]],
            [[1, float("nan")]],
            [[float("inf"), 0.9]],
            [[True, 0.9]],
            [[1, "0.9"]],
        ):
            with self.subTest(readings=readings), self.assertRaises(ValueError):
                motion_intervals(readings, 0.5)
        for threshold in (-0.1, 1.1, float("nan"), True):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    motion_intervals([], threshold)
                with self.assertRaises(ValueError):
                    MotionTracker(threshold)
                for function in BOTH:
                    with self.assertRaises(ValueError):
                        function([], threshold)


class OverlapTests(unittest.TestCase):
    def test_shared_endpoint(self):
        self.assertEqual(overlap_of_intervals([[1, 5]], [[5, 9]]), [[5, 5]])
        self.assertEqual(overlap_of_intervals([[5, 9]], [[1, 5]]), [[5, 5]])

    def test_one_long_against_many(self):
        short = [[1, 2], [4, 4], [6, 12]]
        self.assertEqual(overlap_of_intervals([[0, 9]], short), [[1, 2], [4, 4], [6, 9]])
        self.assertEqual(overlap_of_intervals(short, [[0, 9]]), [[1, 2], [4, 4], [6, 9]])

    def test_equal_ends_and_empty(self):
        self.assertEqual(overlap_of_intervals([[1, 4], [6, 7]], [[2, 4], [7, 8]]), [[2, 4], [7, 7]])
        self.assertEqual(overlap_of_intervals([], [[1, 2]]), [])
        self.assertEqual(overlap_of_intervals([[1, 2]], []), [])

    def test_bad_lists(self):
        for bad in ([[3, 2]], [[4, 5], [1, 2]], [[1, 3], [3, 5]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    overlap_of_intervals(bad, [])
                with self.assertRaises(ValueError):
                    overlap_of_intervals([], bad)


class ManyCameraTests(unittest.TestCase):
    def check(self, streams, threshold, expected):
        for function in BOTH:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(streams, threshold), expected)

    def test_example_three(self):
        a = [[1, 0.9], [10, 0.9]]
        b = [[4, 0.9], [12, 0.9]]
        c = [[10, 0.9], [11, 0.9]]
        self.check([a, b, c], 0.5, [[10, 10]])

    def test_zero_and_one_camera(self):
        self.check([], 0.5, [])
        self.check([SOURCE], 0.8, [[11, 17], [27, 36]])

    def test_camera_without_motion(self):
        self.check([on(1, 9), [[1, 0.0]], on(2, 3)], 0.5, [])
        self.check([on(1, 9), []], 0.5, [])

    def test_equal_ends_across_cameras(self):
        a = runs((1, 5), (7, 9))
        b = runs((2, 5), (6, 9))
        c = runs((0, 20))
        self.check([a, b, c], 0.5, [[2, 5], [7, 9]])

    def test_result_after_disjoint_first_intervals(self):
        self.check([runs((1, 2), (8, 9)), runs((5, 8))], 0.5, [[8, 8]])

    def test_strict_is_passed_on(self):
        for function in BOTH:
            self.assertEqual(function([SOURCE, SOURCE], 0.8, strict=True), [[11, 15], [36, 36]])

    def test_later_camera_is_still_checked(self):
        for function in BOTH:
            with self.assertRaises(ValueError):
                function([[], [[2, 1.0], [1, 1.0]]], 0.5)


class TrackerTests(unittest.TestCase):
    def test_reports_when_a_quiet_reading_arrives(self):
        tracker = MotionTracker(0.8)
        seen = [tracker.add(t, v) for t, v in SOURCE]
        self.assertEqual(seen, [None, None, None, None, None, [11, 17], None, None])
        self.assertEqual(tracker.finish(), [27, 36])
        self.assertIsNone(tracker.finish())

    def test_strict_and_time_zero(self):
        tracker = MotionTracker(0.5, strict=True)
        self.assertIsNone(tracker.add(0, 0.9))
        self.assertEqual(tracker.add(1, 0.5), [0, 0])

    def test_rejected_reading_changes_nothing(self):
        tracker = MotionTracker(0.5)
        tracker.add(3, 0.9)
        for timestamp, value in ((3, 0.1), (2, 0.9), (4, float("nan"))):
            with self.assertRaises(ValueError):
                tracker.add(timestamp, value)
        tracker.add(4, 0.9)
        self.assertEqual(tracker.finish(), [3, 4])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2002)
        for _ in range(3000):
            streams = [
                [[t, rng.choice([0.2, 0.5, 0.9, 0.9])]
                 for t in sorted(rng.sample(range(16), rng.randint(0, 10)))]
                for _ in range(rng.randint(0, 4))
            ]
            strict = rng.random() < 0.3
            expected = brute_force(streams, 0.5, strict)
            for function in BOTH:
                self.assertEqual(function(streams, 0.5, strict), expected, streams)
            for stream in streams:
                single = brute_force([stream], 0.5, strict)
                self.assertEqual(motion_intervals(stream, 0.5, strict), single, stream)
                tracker = MotionTracker(0.5, strict)
                found = [tracker.add(t, v) for t, v in stream] + [tracker.finish()]
                self.assertEqual([x for x in found if x is not None], single, stream)


class AdversarialTests(unittest.TestCase):
    def test_negative_timestamps_and_shared_instant(self):
        a = [[-9, 0.9], [-5, 0.9], [-4, 0.0]]
        b = [[-5, 0.9], [0, 0.9]]
        for function in BOTH:
            self.assertEqual(function([a, b], 0.5), [[-5, -5]])
            self.assertEqual(function([b, a], 0.5), [[-5, -5]])

    def test_many_identical_cameras(self):
        stream = runs((0, 3), (5, 5), (8, 12))
        for function in BOTH:
            self.assertEqual(function([stream] * 3000, 0.5), [[0, 3], [5, 5], [8, 12]])

    def test_negative_and_large_intensity(self):
        readings = [[1, -3.0], [2, 0.0], [3, 7.5]]
        self.assertEqual(motion_intervals(readings, 0), [[2, 3]])
        self.assertEqual(motion_intervals(readings, 0, strict=True), [[3, 3]])


if __name__ == "__main__":
    unittest.main()
