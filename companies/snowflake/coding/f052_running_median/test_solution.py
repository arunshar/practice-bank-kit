import random
import tracemalloc
import unittest

from solution import (BaselineMedianFinder, BoundedMedianFinder, MedianFinder,
                      MostlyBoundedMedianFinder, WindowMedianFinder)

EXAMPLES = [
    ([1, 2, 3], [1.0, 1.5, 2.0]),
    ([5, 2, 10, 4], [5.0, 3.5, 5.0, 4.5]),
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


def expected_after_each_add(values):
    return [expected_median(values[:i]) for i in range(1, len(values) + 1)]


def medians_after_each_add(finder, values):
    result = []
    for value in values:
        finder.addNum(value)
        result.append(finder.findMedian())
    return result


def all_finders():
    """One object of each kind, all able to hold ints from -10 to 10."""
    return [BaselineMedianFinder(), MedianFinder(), BoundedMedianFinder(-10, 10),
            MostlyBoundedMedianFinder(-10, 10), MostlyBoundedMedianFinder(-2, 3),
            WindowMedianFinder(1000)]


class SharedBehavior(unittest.TestCase):
    def test_examples(self):
        for values, expected in EXAMPLES:
            for finder in all_finders():
                with self.subTest(values=values, kind=type(finder).__name__):
                    self.assertEqual(medians_after_each_add(finder, values), expected)

    def test_empty_stream(self):
        for finder in all_finders():
            with self.subTest(kind=type(finder).__name__):
                with self.assertRaises(ValueError):
                    finder.findMedian()

    def test_result_is_float(self):
        for finder in all_finders():
            with self.subTest(kind=type(finder).__name__):
                finder.addNum(3)
                self.assertIsInstance(finder.findMedian(), float)
                finder.addNum(3)
                self.assertIsInstance(finder.findMedian(), float)

    def test_repeated_queries(self):
        for finder in all_finders():
            with self.subTest(kind=type(finder).__name__):
                for value in [4, -6, 9, 0]:
                    finder.addNum(value)
                self.assertEqual([finder.findMedian() for _ in range(3)], [2.0, 2.0, 2.0])

    def test_rejected_value_changes_nothing(self):
        for finder in all_finders():
            with self.subTest(kind=type(finder).__name__):
                finder.addNum(1)
                finder.addNum(2)
                for bad in [True, None, "3", "\u0663", 3.0, 2.5, float("nan"), float("inf"), [1]]:
                    with self.assertRaises(ValueError):
                        finder.addNum(bad)
                self.assertEqual(finder.findMedian(), 1.5)
                finder.addNum(9)
                self.assertEqual(finder.findMedian(), 2.0)

    def test_sorted_and_reversed_arrivals(self):
        for values in [list(range(-10, 11)), list(range(10, -11, -1))]:
            expected = expected_after_each_add(values)
            for finder in all_finders():
                with self.subTest(first=values[0], kind=type(finder).__name__):
                    self.assertEqual(medians_after_each_add(finder, values), expected)

    def test_random_mixed_calls(self):
        rng = random.Random(52)
        for _ in range(150):
            finders = all_finders()
            seen = []
            for _ in range(rng.randint(1, 40)):
                value = rng.randint(-10, 10)
                seen.append(value)
                for finder in finders:
                    finder.addNum(value)
                if rng.random() < 0.6:
                    for finder in finders:
                        self.assertEqual(finder.findMedian(), expected_median(seen))

    def test_objects_do_not_share_state(self):
        for first, second in zip(all_finders(), all_finders()):
            first.addNum(5)
            with self.assertRaises(ValueError):
                second.findMedian()


class BaseProblem(unittest.TestCase):
    def test_random_large_values(self):
        rng = random.Random(295)
        for _ in range(60):
            values = [rng.randint(-10**9, 10**9) for _ in range(50)]
            self.assertEqual(medians_after_each_add(MedianFinder(), values),
                             expected_after_each_add(values))

    def test_practice_size(self):
        # 50,000 adds, each followed by a query.
        rng = random.Random(7)
        values = [rng.randint(-10**9, 10**9) for _ in range(50_000)]
        self.assertEqual(medians_after_each_add(MedianFinder(), values)[-1],
                         expected_median(values))

    def test_medians_can_sort(self):
        # This is the reduction from solution.md, run as a check.
        rng = random.Random(3)
        values = [rng.randint(-50, 50) for _ in range(40)]
        finder = MedianFinder()
        for value in values:
            finder.addNum(value)
        for _ in range(len(values) - 1):
            finder.addNum(-1000)
        ordered = [finder.findMedian()]
        for _ in range(len(values) - 1):
            finder.addNum(1000)
            finder.addNum(1000)
            ordered.append(finder.findMedian())
        self.assertEqual(ordered, sorted(values))

    def test_ints_too_large_for_exact_floats(self):
        # These neighbors become equal if they are turned into floats too early.
        base = 2**60
        for kind in [MedianFinder, lambda: WindowMedianFinder(5)]:
            finder = kind()
            for value in [base + 1, base + 3, base - 1, base - 3, base]:
                finder.addNum(value)
            self.assertEqual(finder.findMedian(), float(base))
            small = kind()
            for value in [2**53 + 1, -(2**53)]:
                small.addNum(value)
            self.assertEqual(small.findMedian(), 0.5)


class RangeFinders(unittest.TestCase):
    def test_both_ends_are_included(self):
        for kind in [BoundedMedianFinder, MostlyBoundedMedianFinder]:
            self.assertEqual(medians_after_each_add(kind(-2, 3), [-2, 3, 3]), [-2.0, 0.5, 3.0])

    def test_range_of_one_value(self):
        for kind in [BoundedMedianFinder, MostlyBoundedMedianFinder]:
            self.assertEqual(medians_after_each_add(kind(4, 4), [4, 4]), [4.0, 4.0])

    def test_bounded_rejects_values_just_outside(self):
        finder = BoundedMedianFinder(5, 8)
        finder.addNum(5)
        for bad in [4, 9, -1, 0]:
            with self.assertRaises(ValueError):
                finder.addNum(bad)
        self.assertEqual(finder.findMedian(), 5.0)
        finder.addNum(8)
        self.assertEqual(finder.findMedian(), 6.5)

    def test_bad_ranges(self):
        for kind in [BoundedMedianFinder, MostlyBoundedMedianFinder]:
            for low, high in [(3, 2), (0.0, 5), (0, "5"), (False, 5), (0, True), (None, 5)]:
                with self.subTest(kind=kind.__name__, low=low, high=high):
                    with self.assertRaises(ValueError):
                        kind(low, high)

    def test_middle_values_on_both_sides_of_an_edge(self):
        # One middle value is outside the range and the other is inside it.
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianFinder(0, 9), [-1, 0]),
                         [-1.0, -0.5])
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianFinder(0, 9), [10, 9]),
                         [10.0, 9.5])
        # The two middle values are on opposite sides of the range.
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianFinder(0, 9), [-100, 50]),
                         [-100.0, -25.0])

    def test_everything_outside_the_range(self):
        for values in [[500, -7, 400, 300, -9, 200, 100], list(range(-1, -30, -1)),
                       list(range(60, 30, -1))]:
            self.assertEqual(medians_after_each_add(MostlyBoundedMedianFinder(0, 9), values),
                             expected_after_each_add(values))

    def test_ninety_nine_percent_inside(self):
        rng = random.Random(99)
        values = []
        for _ in range(3000):
            if rng.random() < 0.01:
                values.append(rng.choice([-1, 1]) * rng.randint(10**6, 10**9))
            else:
                values.append(rng.randint(0, 100))
        finder = MostlyBoundedMedianFinder(0, 100)
        for i, value in enumerate(values, start=1):
            finder.addNum(value)
            if i % 25 == 0:
                self.assertEqual(finder.findMedian(), expected_median(values[:i]))

    def test_middle_moves_between_the_tails(self):
        # A tail is sorted by a query and then grows again.
        values = [-5, -9, -7, 50, 40, 60, 45, 3, -8, -6, -20, -30, 41]
        self.assertEqual(medians_after_each_add(MostlyBoundedMedianFinder(0, 5), values),
                         expected_after_each_add(values))

    def test_random_many_outliers(self):
        rng = random.Random(1)
        for _ in range(200):
            low = rng.randint(-5, 5)
            finder = MostlyBoundedMedianFinder(low, low + rng.randint(0, 4))
            values = [rng.randint(-12, 12) for _ in range(25)]
            self.assertEqual(medians_after_each_add(finder, values),
                             expected_after_each_add(values))

    def test_negative_range_far_from_zero(self):
        low = -10**12
        values = [low, low + 4, low + 1, low + 1, low + 3, low]
        for kind in [BoundedMedianFinder, MostlyBoundedMedianFinder]:
            self.assertEqual(medians_after_each_add(kind(low, low + 4), values),
                             expected_after_each_add(values))


class Window(unittest.TestCase):
    def check(self, size, values):
        expected = [expected_median(values[max(0, i - size):i])
                    for i in range(1, len(values) + 1)]
        self.assertEqual(medians_after_each_add(WindowMedianFinder(size), values), expected)

    def test_small_case_by_hand(self):
        self.assertEqual(medians_after_each_add(WindowMedianFinder(3), [1, 9, 2, 8, 3]),
                         [1.0, 5.0, 2.0, 8.0, 3.0])

    def test_halves_stay_ordered_and_balanced(self):
        # Crossed halves can still give the right median, so look inside the object.
        rng = random.Random(99)
        streams = [(2, [1, 5, 9])]
        streams += [(rng.randint(1, 7), [rng.randint(-6, 6) for _ in range(40)])
                    for _ in range(300)]
        for size, values in streams:
            finder = WindowMedianFinder(size)
            for i, value in enumerate(values, start=1):
                finder.addNum(value)
                live = [[key for key, arrival in heap if arrival >= i - size]
                        for heap in finder._heaps]
                lower, upper = sorted(-key for key in live[0]), sorted(live[1])
                self.assertEqual(lower + upper, sorted(values[max(0, i - size):i]))
                self.assertIn(len(lower) - len(upper), (0, 1))

    def test_window_of_one(self):
        self.check(1, [4, 4, -7, 0, 12])

    def test_rising_falling_and_equal_values(self):
        for size in [1, 2, 3, 4, 7]:
            for values in [list(range(60)), list(range(60, 0, -1)), [5] * 30]:
                with self.subTest(size=size, first=values[0]):
                    self.check(size, values)

    def test_random_against_brute_force(self):
        rng = random.Random(480)
        for _ in range(400):
            spread = rng.choice([2, 10, 1000])
            self.check(rng.randint(1, 9), [rng.randint(-spread, spread) for _ in range(50)])

    def test_rejected_value_takes_no_place(self):
        finder = WindowMedianFinder(2)
        finder.addNum(1)
        finder.addNum(3)
        with self.assertRaises(ValueError):
            finder.addNum("9")
        self.assertEqual(finder.findMedian(), 2.0)
        finder.addNum(5)
        self.assertEqual(finder.findMedian(), 4.0)

    def test_bad_sizes(self):
        for bad in [0, -1, 2.0, True, None, "3"]:
            with self.subTest(size=bad):
                with self.assertRaises(ValueError):
                    WindowMedianFinder(bad)

    def test_memory_does_not_grow_with_the_stream(self):
        # The values are built during the loop, so only the finder can hold them.
        for step in [1, -1]:
            finder = WindowMedianFinder(10)
            tracemalloc.start()
            try:
                for i in range(20_000):
                    finder.addNum(10**6 + step * i)
                used, _ = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            self.assertLess(used, 100_000)


if __name__ == "__main__":
    unittest.main()
