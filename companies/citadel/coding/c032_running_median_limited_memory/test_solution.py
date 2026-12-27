import random
import tracemalloc
import unittest
from fractions import Fraction

from solution import (
    AVERAGE,
    LOWER,
    UPPER,
    ApproximateMedian,
    BoundedIntegerMedian,
    ExactMedian,
    separating_suffix,
)

STREAM = [5, 1, 9, 3, 8]


def brute_median(values, rule):
    """Sort everything and read the middle."""
    ordered = sorted(values)
    low = ordered[(len(ordered) - 1) // 2]
    high = ordered[len(ordered) // 2]
    if rule == "lower":
        return low
    if rule == "upper":
        return high
    return (Fraction(low) + Fraction(high)) / 2


def rank_error(values, answer):
    """Distance from the lower median's rank to the closest rank of answer."""
    below = sum(v < answer for v in values)
    up_to = sum(v <= answer for v in values)
    if below == up_to:
        raise AssertionError(f"{answer!r} is not a value of the stream")
    target = (len(values) + 1) // 2
    return max(below + 1 - target, target - up_to, 0)


def feed(tracker, values):
    for value in values:
        tracker.add(value)
    return tracker


class ExactTrackerChecks:
    """Checks shared by the two exact classes."""

    def make(self):
        raise NotImplementedError

    def prefix_answers(self, rule):
        tracker = self.make()
        answers = []
        for value in STREAM:
            tracker.add(value)
            answers.append(tracker.median(rule))
        return answers

    def test_source_example_lower(self):
        self.assertEqual(self.prefix_answers(LOWER), [5, 1, 5, 3, 5])

    def test_source_example_upper(self):
        self.assertEqual(self.prefix_answers(UPPER), [5, 5, 5, 5, 5])

    def test_source_stream_average(self):
        self.assertEqual(self.prefix_answers(AVERAGE), [5, 3, 5, 4, 5])

    def test_average_can_be_a_half(self):
        self.assertEqual(feed(self.make(), [2, 1]).median(AVERAGE), Fraction(3, 2))

    def test_lower_is_the_default(self):
        self.assertEqual(feed(self.make(), [5, 1]).median(), 1)

    def test_empty_and_unknown_rule(self):
        tracker = self.make()
        self.assertEqual(len(tracker), 0)
        for rule in (LOWER, UPPER, AVERAGE):
            with self.assertRaises(ValueError):
                tracker.median(rule)
        tracker.add(1)
        with self.assertRaises(ValueError):
            tracker.median("middle")

    def test_ties(self):
        tracker = feed(self.make(), [4, 4, 4, 7])
        self.assertEqual([tracker.median(r) for r in (LOWER, UPPER, AVERAGE)], [4, 4, 4])
        feed(tracker, [7, 7])
        self.assertEqual(
            [tracker.median(r) for r in (LOWER, UPPER, AVERAGE)], [4, 7, Fraction(11, 2)]
        )

    def test_reading_twice_changes_nothing(self):
        tracker = feed(self.make(), STREAM)
        self.assertEqual([tracker.median(), tracker.median(), len(tracker)], [5, 5, 5])

    def test_random_against_sorting(self):
        rng = random.Random(32)
        for _ in range(150):
            top = rng.choice([0, 1, 3, 9])
            tracker, seen = self.make(), []
            for _ in range(rng.randint(1, 30)):
                seen.append(rng.randint(0, top))
                tracker.add(seen[-1])
                self.assertEqual(len(tracker), len(seen))
                for rule in (LOWER, UPPER, AVERAGE):
                    self.assertEqual(tracker.median(rule), brute_median(seen, rule))


class ExactMedianTest(ExactTrackerChecks, unittest.TestCase):
    def make(self):
        return ExactMedian()

    def test_negative_and_real_values(self):
        rng = random.Random(1)
        tracker, seen = ExactMedian(), []
        for _ in range(400):
            seen.append(rng.uniform(-1, 1))
            tracker.add(seen[-1])
            for rule in (LOWER, UPPER, AVERAGE):
                self.assertEqual(tracker.median(rule), brute_median(seen, rule))

    def test_average_does_not_round_or_overflow(self):
        self.assertEqual(feed(ExactMedian(), [2**60, 2**60 + 1]).median(AVERAGE),
                         Fraction(2**61 + 1, 2))
        self.assertEqual(feed(ExactMedian(), [1e308, 1e308]).median(AVERAGE), Fraction(1e308))

    def test_bad_values(self):
        tracker = feed(ExactMedian(), [2])
        for bad in (float("nan"), float("inf"), -float("inf"), True, "3", None):
            with self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual((len(tracker), tracker.median()), (1, 2))


class BoundedIntegerMedianTest(ExactTrackerChecks, unittest.TestCase):
    def make(self):
        return BoundedIntegerMedian(9)

    def test_every_small_range(self):
        # Every max_value from 0 to 17 covers sizes on both sides of powers of two.
        rng = random.Random(9)
        for top in range(18):
            for value in range(top + 1):
                self.assertEqual(feed(BoundedIntegerMedian(top), [value]).median(), value)
            tracker, seen = BoundedIntegerMedian(top), []
            for _ in range(40):
                seen.append(rng.randint(0, top))
                tracker.add(seen[-1])
                for rule in (LOWER, UPPER):
                    self.assertEqual(tracker.median(rule), brute_median(seen, rule))

    def test_wide_range(self):
        rng = random.Random(10)
        values = [rng.randint(0, 20_000) for _ in range(2001)]
        tracker = BoundedIntegerMedian(20_000)
        for count, value in enumerate(values, 1):
            tracker.add(value)
            if count % 100 == 1:
                self.assertEqual(tracker.median(UPPER), brute_median(values[:count], "upper"))

    def test_bad_values(self):
        tracker = feed(BoundedIntegerMedian(9), [9])
        for bad in (-1, 10, 3.0, True, "3", None):
            with self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual((len(tracker), tracker.median()), (1, 9))

    def test_bad_max_value(self):
        for bad in (-1, 2.0, True, None):
            with self.assertRaises(ValueError):
                BoundedIntegerMedian(bad)

    def test_memory_does_not_follow_the_stream(self):
        tracker = feed(BoundedIntegerMedian(50), range(51))
        rng = random.Random(3)
        tracemalloc.start()
        try:
            for _ in range(30_000):
                tracker.add(rng.randrange(51))
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 30_000)  # Less than one byte per value.

    def test_rounding_reals_to_a_grid(self):
        # Follow-up: with B equal cells on [0, 1], the value error is <= 1 / (2B).
        cells = 64
        rng = random.Random(4)
        tracker, seen = BoundedIntegerMedian(cells - 1), []
        for _ in range(500):
            seen.append(rng.choice([0.0, 1.0, rng.random() ** 3]))
            tracker.add(min(int(seen[-1] * cells), cells - 1))
            guess = (tracker.median() + 0.5) / cells
            self.assertLessEqual(abs(guess - brute_median(seen, "lower")), 0.5 / cells)


class ApproximateMedianTest(unittest.TestCase):
    def assert_close(self, tracker, seen, epsilon):
        allowed = Fraction(epsilon) * len(seen) // 1
        self.assertLessEqual(rank_error(seen, tracker.median()), allowed)

    def test_ten_values_example(self):
        self.assertIn(feed(ApproximateMedian(0.2), range(1, 11)).median(), {3, 4, 5, 6, 7})

    def test_exact_while_the_allowed_error_is_below_one(self):
        # floor(0.1 * n) is 0 for n <= 9, so the lower median itself is required.
        self.assertEqual(
            [feed(ApproximateMedian(0.1), STREAM[:k]).median() for k in range(1, 6)],
            [5, 1, 5, 3, 5],
        )
        rng = random.Random(5)
        for _ in range(100):
            tracker, seen = ApproximateMedian(0.1), []
            for _ in range(9):
                seen.append(rng.randint(-5, 5))
                tracker.add(seen[-1])
                self.assertEqual(tracker.median(), brute_median(seen, "lower"))

    def test_error_after_every_value(self):
        rng = random.Random(6)
        for epsilon in (0.01, 0.05, 0.1, Fraction(1, 7), 0.25, 0.3, 0.49):
            shapes = {
                "random": [rng.random() for _ in range(500)],
                "rising": list(range(500)),
                "falling": list(range(500, 0, -1)),
                "ties": [rng.randint(0, 4) for _ in range(500)],
                "one value": [7] * 500,
                "ends first": [i if i % 2 else -i for i in range(500, 0, -1)],
                "ends last": [i if i % 2 else -i for i in range(500)],
                "jump": [rng.random() + 9 * (i > 250) for i in range(500)],
            }
            for name, values in shapes.items():
                with self.subTest(epsilon=epsilon, shape=name):
                    tracker, seen = ApproximateMedian(epsilon), []
                    for value in values:
                        seen.append(value)
                        tracker.add(value)
                        self.assert_close(tracker, seen, epsilon)

    def test_many_short_random_streams(self):
        rng = random.Random(7)
        for _ in range(600):
            epsilon = Fraction(rng.randint(1, 24), 50)
            tracker, seen = ApproximateMedian(epsilon), []
            for _ in range(rng.randint(1, 60)):
                seen.append(rng.randint(0, 30))
                tracker.add(seen[-1])
                self.assert_close(tracker, seen, epsilon)

    def test_value_right_after_the_minimum_has_an_uncertain_rank(self):
        # Mostly falling input keeps placing new values next to the smallest entry.
        seen, tracker = [], ApproximateMedian(Fraction(19, 100))
        for value in [1000, 486, 998, 94, 996, 581, 994, 993, 992, 991,
                      30, 989, 988, 590, 986, 985, 984, 983]:
            seen.append(value)
            tracker.add(value)
            self.assert_close(tracker, seen, Fraction(19, 100))

    def test_no_merge_while_twice_the_error_is_below_two(self):
        # Here 2 * epsilon * n is 1.56, and the exact lower median is still required.
        tracker = feed(ApproximateMedian(Fraction(13, 100)), [36, 48, 4, 16, 7, 31])
        self.assertEqual(tracker.median(), 16)

    def test_long_stream_needs_few_values(self):
        rng = random.Random(8)
        size = 100_000
        for name, values in (
            ("random", [rng.random() for _ in range(size)]),
            ("rising", list(range(size))),
            ("ends first", [i if i % 2 else -i for i in range(size, 0, -1)]),
        ):
            with self.subTest(shape=name):
                tracker, peak = ApproximateMedian(0.01), 0
                for value in values:
                    tracker.add(value)
                    peak = max(peak, tracker.stored_count())
                self.assertEqual(len(tracker), size)
                self.assertLessEqual(peak, 2000)
                self.assert_close(tracker, values, 0.01)

    def test_bad_input(self):
        for bad in (0.0, -0.1, 0.5, 1.0, float("nan"), 0, 1, True, "0.1", None):
            with self.assertRaises(ValueError):
                ApproximateMedian(bad)
        tracker = ApproximateMedian(0.1)
        with self.assertRaises(ValueError):
            tracker.median()
        tracker.add(2)
        for bad in (float("nan"), float("inf"), True, "3", None):
            with self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual((len(tracker), tracker.stored_count(), tracker.median()), (1, 1, 2))


class SeparatingSuffixTest(unittest.TestCase):
    def check(self, first, second, low=0, high=1):
        suffix = separating_suffix(first, second, low, high)
        self.assertLess(len(suffix), len(first))
        self.assertTrue(all(low <= value <= high for value in suffix))
        for rule in ("lower", "upper", "average"):
            self.assertNotEqual(
                brute_median([*first, *suffix], rule), brute_median([*second, *suffix], rule)
            )

    def test_example(self):
        # Both streams have median 0.5 now, and they differ only in the largest value.
        self.check([0.2, 0.5, 0.7], [0.2, 0.5, 0.9])

    def test_default_range_is_zero_to_one(self):
        self.assertEqual(separating_suffix([0.2, 0.5, 0.7], [0.2, 0.5, 0.9]), [1, 1])
        self.assertEqual(separating_suffix([0.1, 0.5, 0.9], [0.2, 0.5, 0.9]), [0, 0])
        for outside in (-0.1, 1.1):
            with self.assertRaises(ValueError):
                separating_suffix([0.5], [outside])

    def test_middle_position_needs_no_padding(self):
        self.assertEqual(separating_suffix([0, 0, 1], [0, 1, 1]), [])

    def test_small_cases(self):
        self.check([0], [1])
        self.check([0.1, 0.5, 0.9], [0.2, 0.5, 0.9])
        self.check([0, 0, 0, 0], [0, 0, 0, 1])
        self.check([0, 1, 1, 1], [1, 1, 1, 1])

    def test_random_pairs(self):
        rng = random.Random(11)
        for _ in range(1500):
            size = rng.randint(1, 9)
            first = [rng.randint(-2, 3) for _ in range(size)]
            second = [rng.randint(-2, 3) for _ in range(size)]
            if sorted(first) != sorted(second):
                self.check(first, second, -2, 3)

    def test_bad_input(self):
        for args in (
            ([], []),
            ([0, 1], [1, 0]),
            ([0], [0, 1]),
            ([2], [0]),
            ([0], [-1]),
            ([True], [0]),
            ([float("nan")], [0]),
            ([0], [1], 1, 0),
        ):
            with self.assertRaises(ValueError):
                separating_suffix(*args)


if __name__ == "__main__":
    unittest.main()
