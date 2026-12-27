import random
import unittest

from solution import (BaselineMedianStream, BoundedMedianStream, MedianStream, MedianTracker,
                      MostlyBoundedMedianStream, make_median_tracker)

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


def all_int_trackers():
    """One tracker of each kind, all able to hold ints from -10 to 10."""
    return [BaselineMedianStream(), MedianStream(), BoundedMedianStream(-10, 10),
            MostlyBoundedMedianStream(-10, 10), MostlyBoundedMedianStream(-2, 3)]


class SharedBehavior(unittest.TestCase):
    def test_examples(self):
        for values, expected in EXAMPLES:
            for tracker in all_int_trackers():
                with self.subTest(values=values, tracker=type(tracker).__name__):
                    self.assertEqual(medians_after_each_add(tracker, values), expected)

    def test_empty_stream(self):
        for tracker in all_int_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                self.assertEqual(tracker.count(), 0)
                with self.assertRaises(ValueError):
                    tracker.median()

    def test_result_is_float(self):
        for tracker in all_int_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                tracker.add(3)
                self.assertIsInstance(tracker.median(), float)
                tracker.add(3)
                self.assertIsInstance(tracker.median(), float)

    def test_repeated_queries_and_count(self):
        for tracker in all_int_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                for value in [4, -6, 9, 0]:
                    tracker.add(value)
                self.assertEqual([tracker.median() for _ in range(3)], [2.0, 2.0, 2.0])
                self.assertEqual(tracker.count(), 4)

    def test_rejected_value_changes_nothing(self):
        for tracker in all_int_trackers():
            with self.subTest(tracker=type(tracker).__name__):
                tracker.add(1)
                tracker.add(2)
                for bad in [True, None, "3", float("nan"), float("inf"), float("-inf"), [1]]:
                    with self.assertRaises(ValueError):
                        tracker.add(bad)
                self.assertEqual(tracker.count(), 2)
                self.assertEqual(tracker.median(), 1.5)

    def test_sorted_and_reversed_arrivals(self):
        for values in [list(range(-10, 11)), list(range(10, -11, -1))]:
            expected = [expected_median(values[:i]) for i in range(1, len(values) + 1)]
            for tracker in all_int_trackers():
                with self.subTest(first=values[0], tracker=type(tracker).__name__):
                    self.assertEqual(medians_after_each_add(tracker, values), expected)

    def test_random_mixed_calls(self):
        rng = random.Random(26)
        for _ in range(150):
            trackers = all_int_trackers()
            seen = []
            for _ in range(rng.randint(1, 40)):
                value = rng.randint(-10, 10)
                seen.append(value)
                for tracker in trackers:
                    tracker.add(value)
                if rng.random() < 0.6:
                    for tracker in trackers:
                        self.assertEqual(tracker.median(), expected_median(seen))
                        self.assertEqual(tracker.count(), len(seen))


class BaseProblem(unittest.TestCase):
    def test_float_example(self):
        for tracker in [BaselineMedianStream(), MedianStream()]:
            self.assertEqual(medians_after_each_add(tracker, [0.5, 0.25]), [0.5, 0.375])

    def test_random_floats_and_ints(self):
        rng = random.Random(295)
        for _ in range(60):
            tracker = MedianStream()
            seen = []
            for _ in range(50):
                value = rng.choice([rng.uniform(-1e9, 1e9), rng.randint(-10**9, 10**9)])
                seen.append(value)
                tracker.add(value)
                self.assertAlmostEqual(tracker.median(), expected_median(seen), delta=1e-5)

    def test_practice_size(self):
        # 50,000 adds, each followed by a query.
        rng = random.Random(7)
        values = [rng.randint(-10**9, 10**9) for _ in range(50_000)]
        tracker = MedianStream()
        for value in values:
            tracker.add(value)
            last = tracker.median()
        self.assertEqual(last, expected_median(values))

    def test_medians_can_sort(self):
        # This is the reduction from solution.md, run as a check.
        rng = random.Random(3)
        values = [rng.randint(-50, 50) for _ in range(40)]
        tracker = MedianStream()
        for value in values:
            tracker.add(value)
        for _ in range(len(values) - 1):
            tracker.add(-1000)
        ordered = [tracker.median()]
        for _ in range(len(values) - 1):
            tracker.add(1000)
            tracker.add(1000)
            ordered.append(tracker.median())
        self.assertEqual(ordered, sorted(values))


class RangeTrackers(unittest.TestCase):
    def test_both_ends_are_included(self):
        for kind in [BoundedMedianStream, MostlyBoundedMedianStream]:
            self.assertEqual(medians_after_each_add(kind(-2, 3), [-2, 3, 3]), [-2.0, 0.5, 3.0])

    def test_range_of_one_value(self):
        for kind in [BoundedMedianStream, MostlyBoundedMedianStream]:
            self.assertEqual(medians_after_each_add(kind(4, 4), [4, 4]), [4.0, 4.0])

    def test_bounded_rejects_values_just_outside(self):
        tracker = BoundedMedianStream(5, 8)
        tracker.add(5)
        for bad in [4, 9, -1, 0]:
            with self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.count(), 1)
        self.assertEqual(tracker.median(), 5.0)

    def test_bad_ranges(self):
        for kind in [BoundedMedianStream, MostlyBoundedMedianStream]:
            for low, high in [(3, 2), (0.0, 5), (0, "5"), (False, 5), (0, True), (None, 5)]:
                with self.subTest(kind=kind.__name__, low=low, high=high):
                    with self.assertRaises(ValueError):
                        kind(low, high)

    def test_floats_are_rejected(self):
        for kind in [BoundedMedianStream, MostlyBoundedMedianStream]:
            for bad in [3.0, 2.5]:
                with self.assertRaises(ValueError):
                    kind(0, 5).add(bad)

    def test_middle_values_on_both_sides_of_an_edge(self):
        # One middle value is outside the range and the other is inside it.
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianStream(0, 9), [-1, 0]),
                         [-1.0, -0.5])
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianStream(0, 9), [10, 9]),
                         [10.0, 9.5])
        # The two middle values are in opposite tails.
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianStream(0, 9), [-100, 50]),
                         [-100.0, -25.0])

    def test_everything_outside_the_range(self):
        values = [500, -7, 400, 300, -9, 200, 100]
        expected = [expected_median(values[:i]) for i in range(1, len(values) + 1)]
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianStream(0, 9), values), expected)

    def test_ninety_nine_percent_inside(self):
        rng = random.Random(99)
        values = []
        for _ in range(3000):
            if rng.random() < 0.01:
                values.append(rng.choice([-1, 1]) * rng.randint(10**6, 10**9))
            else:
                values.append(rng.randint(0, 100))
        tracker = MostlyBoundedMedianStream(0, 100)
        for i, value in enumerate(values, start=1):
            tracker.add(value)
            if i % 25 == 0:
                self.assertEqual(tracker.median(), expected_median(values[:i]))

    def test_random_heavy_tails(self):
        rng = random.Random(1)
        for _ in range(200):
            low = rng.randint(-5, 5)
            tracker = MostlyBoundedMedianStream(low, low + rng.randint(0, 4))
            seen = []
            for _ in range(25):
                value = rng.randint(-12, 12)
                seen.append(value)
                tracker.add(value)
                self.assertEqual(tracker.median(), expected_median(seen))


class Factory(unittest.TestCase):
    def test_kinds(self):
        self.assertIs(type(make_median_tracker()), MedianStream)
        self.assertIs(type(make_median_tracker(0, 9)), BoundedMedianStream)
        self.assertIs(type(make_median_tracker(0, 9, allow_outliers=True)),
                      MostlyBoundedMedianStream)

    def test_each_kind_works_through_the_interface(self):
        for tracker in [make_median_tracker(), make_median_tracker(0, 10),
                        make_median_tracker(3, 6, allow_outliers=True)]:
            self.assertIsInstance(tracker, MedianTracker)
            self.assertEqual(medians_after_each_add(tracker, [5, 2, 10, 4]), [5.0, 3.5, 5.0, 4.5])

    def test_bad_arguments(self):
        for args in [(0, None), (None, 0), (None, None, True), (5, 4), (5, 4, True)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    make_median_tracker(*args)


class Adversarial(unittest.TestCase):
    def test_ints_too_large_for_exact_floats(self):
        # These neighbors become equal if they are turned into floats too early.
        base = 2**60
        tracker = MedianStream()
        for value in [base + 1, base + 3, base - 1, base - 3, base]:
            tracker.add(value)
        self.assertEqual(tracker.median(), float(base))
        small = MedianStream()
        for value in [2**53 + 1, -(2**53)]:
            small.add(value)
        self.assertEqual(small.median(), 0.5)

    def test_negative_range_far_from_zero(self):
        low = -10**12
        values = [low, low + 4, low + 1, low + 1, low + 3, low]
        expected = [expected_median(values[:i]) for i in range(1, len(values) + 1)]
        for kind in [BoundedMedianStream, MostlyBoundedMedianStream]:
            self.assertEqual(medians_after_each_add(kind(low, low + 4), values), expected)

    def test_tail_values_that_arrive_after_a_query(self):
        # Each query falls in a tail, and the next value belongs before the old ones.
        for values in [list(range(-1, -30, -1)), list(range(60, 30, -1))]:
            expected = [expected_median(values[:i]) for i in range(1, len(values) + 1)]
            tracker = MostlyBoundedMedianStream(0, 9)
            self.assertEqual(medians_after_each_add(tracker, values), expected)

    def test_zeros_of_every_kind(self):
        tracker = MedianStream()
        self.assertEqual(medians_after_each_add(tracker, [0, -0.0, 0.0, -1, 1]), [0.0] * 5)

    def test_trackers_do_not_share_state(self):
        for first, second in zip(all_int_trackers(), all_int_trackers()):
            first.add(5)
            self.assertEqual(second.count(), 0)


if __name__ == "__main__":
    unittest.main()
