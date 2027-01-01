import random
import time
import unittest

from solution import (
    BoundedKthStream,
    BoundedMedianStream,
    KthSmallestStream,
    MedianStream,
    answer_kth_calls,
)

EXAMPLES = [
    ([5, 2, 10, 4], [5.0, 3.5, 5.0, 4.5]),
    ([1, 2, 3], [1.0, 1.5, 2.0]),
    ([7, 7, 7, 1], [7.0, 7.0, 7.0, 7.0]),
    ([-3, -8], [-3.0, -5.5]),
]


def expected_median(values):
    """Brute force: sort everything and read the middle."""
    ordered = sorted(values)
    half = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return float(ordered[half])
    return (ordered[half - 1] + ordered[half]) / 2


def medians_after_each_add(tracker, values):
    result = []
    for value in values:
        tracker.add(value)
        result.append(tracker.median())
    return result


def median_trackers():
    return [MedianStream(), BoundedMedianStream(-10, 10)]


def kth_trackers():
    return [KthSmallestStream(), BoundedMedianStream(-10, 10), BoundedKthStream(-10, 10)]


class MedianTests(unittest.TestCase):
    def test_examples(self):
        for values, expected in EXAMPLES:
            for tracker in median_trackers():
                with self.subTest(values=values, tracker=type(tracker).__name__):
                    self.assertEqual(medians_after_each_add(tracker, values), expected)

    def test_float_example(self):
        self.assertEqual(medians_after_each_add(MedianStream(), [0.5, 0.25]), [0.5, 0.375])

    def test_empty_stream(self):
        for tracker in median_trackers():
            self.assertEqual(tracker.count(), 0)
            with self.assertRaises(ValueError):
                tracker.median()

    def test_result_is_a_float_and_queries_change_nothing(self):
        for tracker in median_trackers():
            for value in [4, -6, 9, 0]:
                tracker.add(value)
                self.assertIsInstance(tracker.median(), float)
            self.assertEqual([tracker.median() for _ in range(3)], [2.0, 2.0, 2.0])
            self.assertEqual(tracker.count(), 4)

    def test_sorted_and_reversed_arrivals(self):
        for values in [list(range(-10, 11)), list(range(10, -11, -1))]:
            expected = [expected_median(values[:i]) for i in range(1, len(values) + 1)]
            for tracker in median_trackers():
                with self.subTest(first=values[0], tracker=type(tracker).__name__):
                    self.assertEqual(medians_after_each_add(tracker, values), expected)

    def test_random_mixed_calls(self):
        rng = random.Random(26)
        for _ in range(200):
            trackers, seen = median_trackers(), []
            for _ in range(rng.randint(1, 40)):
                value = rng.randint(-10, 10)
                seen.append(value)
                for tracker in trackers:
                    tracker.add(value)
                if rng.random() < 0.6:
                    for tracker in trackers:
                        self.assertEqual(tracker.median(), expected_median(seen))
                        self.assertEqual(tracker.count(), len(seen))

    def test_random_floats_and_ints(self):
        rng = random.Random(295)
        for _ in range(40):
            tracker, seen = MedianStream(), []
            for _ in range(50):
                seen.append(rng.choice([rng.uniform(-1e9, 1e9), rng.randint(-10**9, 10**9)]))
                tracker.add(seen[-1])
                self.assertAlmostEqual(tracker.median(), expected_median(seen), delta=1e-5)

    def test_large_ints_keep_their_order(self):
        # These neighbors become equal if they are turned into floats too early.
        tracker = MedianStream()
        for value in [2**53 + 1, -(2**53)]:
            tracker.add(value)
        self.assertEqual(tracker.median(), 0.5)

    def test_extremes_that_close_in_on_the_middle(self):
        # Each pair of arrivals lies on both sides of all later pairs.
        values = [x for i in range(10) for x in (-10 + i, 10 - i)] + [0]
        expected = [expected_median(values[:i]) for i in range(1, len(values) + 1)]
        for tracker in median_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                self.assertEqual(medians_after_each_add(tracker, values), expected)

    def test_practice_size(self):
        rng = random.Random(7)
        values = [rng.randint(-10**9, 10**9) for _ in range(50_000)]
        tracker = MedianStream()
        for value in values:
            tracker.add(value)
            last = tracker.median()
        self.assertEqual(last, expected_median(values))

    def test_medians_can_sort(self):
        # This is the argument from solution.md, run as a check.
        rng = random.Random(3)
        values = [rng.randint(-50, 50) for _ in range(40)]
        tracker = MedianStream()
        for value in values + [-1000] * (len(values) - 1):
            tracker.add(value)
        ordered = [tracker.median()]
        for _ in range(len(values) - 1):
            tracker.add(1000)
            tracker.add(1000)
            ordered.append(tracker.median())
        self.assertEqual(ordered, sorted(values))


class KthTests(unittest.TestCase):
    def test_example(self):
        for tracker in kth_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                for value in [5, 2, 10, 4, 2]:
                    tracker.add(value)
                got = [tracker.kth_smallest(k) for k in range(1, 6)]
                self.assertEqual(got, [2, 2, 4, 5, 10])
                self.assertEqual(tracker.count(), 5)

    def test_bad_k_changes_nothing(self):
        for tracker in kth_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                with self.assertRaises(ValueError):
                    tracker.kth_smallest(1)
                tracker.add(3)
                tracker.add(8)
                for bad in (0, 3, -1, True, 1.0, None):
                    with self.assertRaises(ValueError):
                        tracker.kth_smallest(bad)
                self.assertEqual([tracker.kth_smallest(k) for k in (1, 2)], [3, 8])

    def test_random(self):
        rng = random.Random(126)
        for _ in range(200):
            trackers, seen = kth_trackers(), []
            for _ in range(rng.randint(1, 30)):
                seen.append(rng.randint(-10, 10))
                for tracker in trackers:
                    tracker.add(seen[-1])
                k = rng.randint(1, len(seen))
                for tracker in trackers:
                    self.assertEqual(tracker.kth_smallest(k), sorted(seen)[k - 1])

    def test_every_k_for_many_range_sizes(self):
        rng = random.Random(4)
        for size in range(1, 20):
            for kind in (BoundedKthStream, BoundedMedianStream):
                tracker = kind(5, 4 + size)
                seen = [rng.randint(5, 4 + size) for _ in range(25)] + [5, 4 + size]
                for value in seen:
                    tracker.add(value)
                got = [tracker.kth_smallest(k) for k in range(1, len(seen) + 1)]
                self.assertEqual(got, sorted(seen))

    def test_floats(self):
        tracker = KthSmallestStream()
        for value in [0.5, -1, 0.25, 7]:
            tracker.add(value)
        self.assertEqual([tracker.kth_smallest(k) for k in (1, 2, 3, 4)], [-1, 0.25, 0.5, 7])

    def test_neighboring_large_ints_stay_apart(self):
        # As floats, the first two of these values would be equal.
        big = 2**53
        values = [big + 1, big, big + 2, big + 1]
        tracker = KthSmallestStream()
        for value in values:
            tracker.add(value)
        self.assertEqual([tracker.kth_smallest(k) for k in range(1, 5)], sorted(values))
        calls = [("add", value) for value in values] + [("kth", k) for k in range(1, 5)]
        self.assertEqual(answer_kth_calls(calls), sorted(values))
        narrow = BoundedKthStream(big, big + 2)
        for value in values:
            narrow.add(value)
        self.assertEqual([narrow.kth_smallest(k) for k in range(1, 5)], sorted(values))

    def test_hard_arrival_orders_stay_fast(self):
        n = 20_000
        began = time.perf_counter()
        for values in (range(n), range(n, 0, -1), [1] * n):
            tracker = KthSmallestStream()
            for value in values:
                tracker.add(value)
            ordered = sorted(values)
            for k in range(1, n + 1, 7):
                self.assertEqual(tracker.kth_smallest(k), ordered[k - 1])
        self.assertLess(time.perf_counter() - began, 4)


class KnownCallsTests(unittest.TestCase):
    def test_example(self):
        calls = [("add", 5), ("add", 2), ("kth", 1), ("add", 0.5), ("kth", 1), ("kth", 3)]
        self.assertEqual(answer_kth_calls(calls), [2, 0.5, 5])
        self.assertEqual(answer_kth_calls([]), [])
        self.assertEqual(answer_kth_calls(iter([("add", 1)])), [])

    def test_calls_can_come_from_an_iterator(self):
        calls = [("add", 5), ("add", 2), ("kth", 2), ("kth", 1)]
        self.assertEqual(answer_kth_calls(iter(calls)), [5, 2])

    def test_bad_calls(self):
        for calls in (
            [("kth", 1)],
            [("add", 1), ("kth", 2), ("add", 2)],
            [("add", 1), ("kth", 0)],
            [("pop", 1)],
            [("add", float("nan"))],
        ):
            with self.subTest(calls=calls), self.assertRaises(ValueError):
                answer_kth_calls(calls)

    def test_random(self):
        rng = random.Random(9)
        for _ in range(300):
            calls, seen, expected = [], [], []
            for _ in range(rng.randint(1, 30)):
                if seen and rng.random() < 0.5:
                    k = rng.randint(1, len(seen))
                    calls.append(("kth", k))
                    expected.append(sorted(seen)[k - 1])
                else:
                    seen.append(rng.choice([rng.randint(-9, 9), rng.randint(-9, 9) / 4]))
                    calls.append(("add", seen[-1]))
            self.assertEqual(answer_kth_calls(calls), expected)


class InputRuleTests(unittest.TestCase):
    def test_rejected_value_changes_nothing(self):
        everyone = [MedianStream(), KthSmallestStream(),
                    BoundedMedianStream(-10, 10), BoundedKthStream(-10, 10)]
        for tracker in everyone:
            with self.subTest(tracker=type(tracker).__name__):
                tracker.add(1)
                for bad in [True, None, "3", float("nan"), float("inf"), float("-inf"), [1]]:
                    with self.assertRaises(ValueError):
                        tracker.add(bad)
                self.assertEqual(tracker.count(), 1)

    def test_range_rules(self):
        for kind in (BoundedMedianStream, BoundedKthStream):
            with self.subTest(kind=kind.__name__):
                tracker = kind(-2, 3)
                for bad in (-3, 4, 2.0):
                    with self.assertRaises(ValueError):
                        tracker.add(bad)
                tracker.add(-2)
                tracker.add(3)
                self.assertEqual([tracker.kth_smallest(1), tracker.kth_smallest(2)], [-2, 3])
                single = kind(4, 4)
                single.add(4)
                self.assertEqual(single.kth_smallest(1), 4)
                for low, high in [(3, 2), (0.0, 5), (0, "5"), (False, 5), (None, 5)]:
                    with self.assertRaises(ValueError):
                        kind(low, high)


if __name__ == "__main__":
    unittest.main()
