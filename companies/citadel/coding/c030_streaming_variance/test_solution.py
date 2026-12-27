import json
import math
import pickle
import random
import unittest
from fractions import Fraction

from solution import (
    RunningVariance,
    SlidingVariance,
    distributed_variance,
    variance,
    variance_by_key,
    weighted_variance,
)

CLASSIC = [2, 4, 4, 4, 5, 5, 7, 9]
SHIFTED = [1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16]
BAD_VALUES = [math.nan, math.inf, -math.inf, "3", None, True, 1.1e100, -(10 ** 400)]
BAD_DDOF = [-1, 2, 0.0, True, None]


def exact_variance(values, ddof=0, weights=None):
    """Brute force with exact fractions, straight from the definition."""
    xs = [Fraction(x) for x in values]
    ws = [Fraction(1)] * len(xs) if weights is None else [Fraction(w) for w in weights]
    total = sum(ws)
    mean = sum(w * x for x, w in zip(xs, ws)) / total
    return sum(w * (x - mean) ** 2 for x, w in zip(xs, ws)) / (total - ddof)


def exact_mean(values):
    return sum(Fraction(x) for x in values) / len(values)


def running(values):
    state = RunningVariance()
    for value in values:
        state.add(value)
    return state


def random_values(rng, size):
    """Mix small integers, plain floats, and small changes around a very large level."""
    kind = rng.randrange(3)
    if kind == 0:
        return [rng.randint(-5, 5) for _ in range(size)]
    if kind == 1:
        return [rng.uniform(-100, 100) for _ in range(size)]
    return [1e9 + rng.random() for _ in range(size)]


class Base(unittest.TestCase):
    def assertClose(self, actual, exact, values=()):
        """Relative error 1e-6, plus a tiny allowance for rounding when the answer is 0."""
        scale = max((abs(float(v)) for v in values), default=1.0)
        self.assertGreaterEqual(actual, 0)
        self.assertLessEqual(abs(actual - float(exact)),
                             1e-6 * float(exact) + 1e-24 * scale * scale)


class TestVariance(Base):
    def test_example_1(self):
        self.assertClose(variance(CLASSIC), 4)
        self.assertClose(variance(CLASSIC, ddof=1), Fraction(32, 7))

    def test_example_2_large_level(self):
        self.assertClose(variance(SHIFTED), 22.5)
        self.assertClose(variance(SHIFTED, ddof=1), 30)

    def test_small_counts(self):
        self.assertEqual(variance([7]), 0)
        self.assertClose(variance([1, 2], ddof=1), 0.5)
        for values, ddof in (([], 0), ([], 1), ([7], 1)):
            with self.assertRaises(ValueError):
                variance(values, ddof)

    def test_neighboring_floats(self):
        # The true mean lies between two floats, so a plain two-pass sum is twice too large.
        step = 2.0 ** -23
        for values in ([1e9, 1e9 + step], [1e9, 1e9 + step, 1e9 + 5 * step]):
            for ddof in (0, 1):
                exact = float(exact_variance(values, ddof))
                self.assertLessEqual(abs(variance(values, ddof) - exact), 1e-9 * exact)

    def test_one_pass_input_is_accepted(self):
        self.assertClose(variance(x for x in CLASSIC), 4)

    def test_equal_values(self):
        self.assertClose(variance([0.1] * 7), 0, [0.1])

    def test_limits_of_magnitude(self):
        self.assertClose(variance([-1e100, 1e100]), 1e200)

    def test_bad_input(self):
        for bad in BAD_VALUES:
            with self.subTest(value=repr(bad)[:20]), self.assertRaises(ValueError):
                variance([1, bad, 2])
        for bad in BAD_DDOF:
            with self.subTest(ddof=bad), self.assertRaises(ValueError):
                variance([1, 2, 3], ddof=bad)

    def test_random(self):
        rng = random.Random(30)
        for _ in range(300):
            values = random_values(rng, rng.randint(2, 30))
            ddof = rng.randrange(2)
            self.assertClose(variance(values, ddof), exact_variance(values, ddof), values)


class TestRunningVariance(Base):
    def test_example_3_after_every_value(self):
        state = RunningVariance()
        expected = [(2, 0), (3, 1), (Fraction(10, 3), Fraction(8, 9))]
        for value, (mean, var) in zip([2, 4, 4], expected):
            state.add(value)
            self.assertAlmostEqual(state.mean, float(mean), places=12)
            self.assertClose(state.variance(), var)
        self.assertEqual(state.count, 3)

    def test_large_level(self):
        self.assertClose(running(SHIFTED).variance(1), 30)

    def test_too_few_values(self):
        state = RunningVariance()
        self.assertEqual(state.count, 0)
        with self.assertRaises(ValueError):
            state.mean
        with self.assertRaises(ValueError):
            state.variance()
        state.add(5)
        self.assertEqual(state.variance(), 0)
        with self.assertRaises(ValueError):
            state.variance(ddof=1)

    def test_bad_value_changes_nothing(self):
        state = running([1, 3])
        for bad in BAD_VALUES:
            with self.subTest(value=repr(bad)[:20]), self.assertRaises(ValueError):
                state.add(bad)
        self.assertEqual((state.count, state.mean, state.variance()), (2, 2, 1))
        for bad in BAD_DDOF:
            with self.subTest(ddof=bad), self.assertRaises(ValueError):
                state.variance(ddof=bad)

    def test_stated_precision_without_any_allowance(self):
        rng = random.Random(300)
        for _ in range(100):
            values = [1e9 + sign * rng.uniform(1, 2) for sign in (1, -1) * rng.randint(1, 20)]
            exact = float(exact_variance(values))
            half = len(values) // 2
            sliding = SlidingVariance(len(values))
            for value in values:
                sliding.add(value)
            for got in (variance(values), running(values).variance(), sliding.variance(),
                        distributed_variance([values[:half], values[half:]]),
                        weighted_variance(values, [0.3] * len(values))):
                self.assertLessEqual(abs(got - exact), 1e-6 * exact)

    def test_state_does_not_grow(self):
        rng = random.Random(1)
        values = [1e9 + rng.gauss(0, 1) for _ in range(20_000)]
        state = running(values)
        self.assertClose(state.variance(1), exact_variance(values, 1), values)
        self.assertLess(len(pickle.dumps(state)), 2_000)
        self.assertLessEqual(len(state.to_record()), 8)

    def test_random(self):
        rng = random.Random(31)
        for _ in range(200):
            values = random_values(rng, rng.randint(2, 30))
            state = running(values)
            self.assertAlmostEqual(state.mean, float(exact_mean(values)), delta=1e-6)
            for ddof in (0, 1):
                self.assertClose(state.variance(ddof), exact_variance(values, ddof), values)


class TestMerge(Base):
    def test_unequal_parts(self):
        left, right = running([0]), running([10, 10, 10])
        left.merge(right)
        self.assertEqual((left.count, left.mean), (4, 7.5))
        self.assertClose(left.variance(), 18.75)
        self.assertEqual((right.count, right.mean, right.variance()), (3, 10, 0))

    def test_empty_sides(self):
        state = running([1, 3])
        state.merge(RunningVariance())
        self.assertEqual((state.count, state.mean, state.variance()), (2, 2, 1))
        empty = RunningVariance()
        empty.merge(state)
        self.assertEqual((empty.count, empty.mean, empty.variance()), (2, 2, 1))
        both = RunningVariance()
        both.merge(RunningVariance())
        self.assertEqual(both.count, 0)

    def test_objects_stay_separate_after_a_merge(self):
        source, target = running([1, 3]), RunningVariance()
        target.merge(source)
        target.add(100)
        source.add(2)
        self.assertEqual((source.count, source.mean), (3, 2))
        self.assertEqual(target.count, 3)

    def test_merge_with_itself_counts_values_twice(self):
        state = running([1, 3])
        state.merge(state)
        self.assertEqual((state.count, state.mean), (4, 2))
        self.assertClose(state.variance(ddof=1), Fraction(4, 3))

    def test_bad_argument(self):
        with self.assertRaises(ValueError):
            running([1]).merge([1, 2])

    def test_record_round_trip_through_json(self):
        for values in ([], [5], CLASSIC, SHIFTED, [-1e100, 1e100]):
            before = running(values)
            after = RunningVariance.from_record(json.loads(json.dumps(before.to_record())))
            self.assertEqual(after.count, len(values))
            after.add(6)
            exact = exact_variance(values + [6])
            self.assertClose(after.variance(), exact, values + [6])

    def test_bad_records(self):
        for bad in ([], "abc", None, [math.nan] * 3, [-1, 0.0, 0.0], [1, 5.0, 3.0],
                    [0, 1.0, 0.0], [True, 5.0, 0.0], [2, 5.0, -1.0], [2, 5.0, math.inf]):
            with self.subTest(record=bad), self.assertRaises(ValueError):
                RunningVariance.from_record(bad)

    def test_random_merge_shapes(self):
        rng = random.Random(32)
        for _ in range(200):
            values = random_values(rng, rng.randint(2, 40))
            parts = [[] for _ in range(rng.randint(1, 6))]
            for value in values:
                rng.choice(parts).append(value)
            states = [running(part) for part in parts]
            while len(states) > 1:  # combine two random states until one is left
                other = states.pop(rng.randrange(len(states)))
                rng.choice(states).merge(other)
            self.assertEqual(states[0].count, len(values))
            self.assertClose(states[0].variance(1), exact_variance(values, 1), values)


class TestDistributed(Base):
    def test_example_4(self):
        parts = [[2, 4, 4], [], [4, 5], [5, 7, 9]]
        self.assertClose(distributed_variance(parts), 4)
        self.assertClose(distributed_variance(parts, ddof=1), Fraction(32, 7))

    def test_one_value_per_partition(self):
        self.assertClose(distributed_variance([[x] for x in SHIFTED], 1), 30)

    def test_one_pass_partitions(self):
        self.assertClose(distributed_variance(iter([iter([1, 2]), iter([3])])), Fraction(2, 3))

    def test_errors(self):
        for parts, ddof in (([], 0), ([[], []], 0), ([[], [4]], 1), ([[1], [math.nan]], 0),
                            ([[1, 2, 3]], 2)):
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                distributed_variance(parts, ddof)

    def test_random(self):
        rng = random.Random(33)
        for _ in range(200):
            parts = [random_values(rng, rng.randrange(8)) for _ in range(rng.randint(1, 6))]
            values = [x for part in parts for x in part]
            if values:
                self.assertClose(distributed_variance(parts), exact_variance(values), values)


class TestByKey(Base):
    SPLITS = [[("A", 1), ("B", 10), ("A", 3)], [], [("A", 5), ("C", 7)], [("B", 14)]]

    def test_example_5(self):
        result = variance_by_key(self.SPLITS)
        self.assertEqual(set(result), {"A", "B", "C"})
        self.assertClose(result["A"], Fraction(8, 3))
        self.assertClose(result["B"], 4)
        self.assertEqual(result["C"], 0)

    def test_too_few_values_for_a_key(self):
        result = variance_by_key(self.SPLITS, ddof=1)
        self.assertClose(result["A"], 4)
        self.assertClose(result["B"], 8)
        self.assertIsNone(result["C"])

    def test_empty_and_bad_input(self):
        self.assertEqual(variance_by_key([]), {})
        self.assertEqual(variance_by_key([[], []]), {})
        with self.assertRaises(ValueError):
            variance_by_key([[("A", math.nan)]])
        with self.assertRaises(ValueError):
            variance_by_key([], ddof=2)

    def test_random(self):
        rng = random.Random(34)
        for _ in range(100):
            splits = [[(rng.randrange(-2, 3), rng.uniform(-9, 9)) for _ in range(rng.randrange(9))]
                      for _ in range(rng.randrange(5))]
            groups = {}
            for split in splits:
                for key, value in split:
                    groups.setdefault(key, []).append(value)
            result = variance_by_key(splits, ddof=1)
            self.assertEqual(set(result), set(groups))
            for key, values in groups.items():
                if len(values) == 1:
                    self.assertIsNone(result[key])
                else:
                    self.assertClose(result[key], exact_variance(values, 1), values)


class TestWeighted(Base):
    def test_example_6(self):
        self.assertClose(weighted_variance([1, 3], [1, 3]), 0.75)

    def test_zero_weight_is_ignored(self):
        self.assertClose(weighted_variance([1, 999, 3], [2, 0, 2]), 1)
        self.assertEqual(weighted_variance([5, 6], [0, 0.5]), 0)

    def test_limits_of_weight(self):
        self.assertClose(weighted_variance([1, 3], [1e-100, 1e-100]), 1)
        self.assertClose(weighted_variance([1, 3], [1e100, 1e100]), 1)

    def test_tiny_weights_with_tiny_differences(self):
        got = weighted_variance([0, 1e-115], [1e-100, 1e-100])
        self.assertLessEqual(abs(got - 2.5e-231), 1e-240)

    def test_bad_input(self):
        cases = [([], []), ([1, 2], [0, 0]), ([1, 2], [3, -1]), ([1, 2], [1]), ([1], [1, 2]),
                 ([1, 2], [1, math.nan]), ([math.inf, 2], [1, 1]), ([1, 2], [1, 1e-101]),
                 ([1, 2], [1, True])]
        for values, weights in cases:
            with self.subTest(values=values, weights=weights), self.assertRaises(ValueError):
                weighted_variance(values, weights)

    def test_random(self):
        rng = random.Random(35)
        for _ in range(200):
            values = random_values(rng, rng.randint(2, 20))
            weights = [rng.choice([0, 1, 2, 0.25, rng.uniform(0.1, 9)]) for _ in values]
            if sum(weights) > 0:
                self.assertClose(weighted_variance(values, weights),
                                 exact_variance(values, 0, weights), values)


class TestSliding(Base):
    def test_example_7(self):
        state = SlidingVariance(3)
        expected = [0, 0.25, Fraction(2, 3), Fraction(38, 3)]
        for value, var in zip([1, 2, 3, 10], expected):
            state.add(value)
            self.assertClose(state.variance(), var)
        self.assertEqual(state.count, 3)
        self.assertAlmostEqual(state.mean, 5, places=12)

    def test_window_of_one(self):
        state = SlidingVariance(1)
        for value in (3, -8, 3):
            state.add(value)
            self.assertEqual((state.count, state.mean, state.variance()), (1, value, 0))
            with self.assertRaises(ValueError):
                state.variance(ddof=1)

    def test_large_value_leaves_no_trace(self):
        state = SlidingVariance(3)
        for value in (1e12, 0.1, 0.2, 0.3):
            state.add(value)
        values = [0.1, 0.2, 0.3]
        self.assertClose(state.variance(), exact_variance(values), values)

    def test_errors(self):
        for bad in (0, -1, 2.0, True, None):
            with self.subTest(window=bad), self.assertRaises(ValueError):
                SlidingVariance(bad)
        state = SlidingVariance(2)
        with self.assertRaises(ValueError):
            state.mean
        with self.assertRaises(ValueError):
            state.variance()
        state.add(1)
        state.add(3)
        with self.assertRaises(ValueError):
            state.add(math.nan)
        self.assertEqual((state.count, state.mean, state.variance()), (2, 2, 1))
        with self.assertRaises(ValueError):
            state.variance(ddof=2)

    def test_random(self):
        rng = random.Random(36)
        for _ in range(60):
            window = rng.randint(1, 9)
            values = random_values(rng, 40)
            state = SlidingVariance(window)
            for end, value in enumerate(values, start=1):
                state.add(value)
                recent = values[max(0, end - window):end]
                self.assertEqual(state.count, len(recent))
                self.assertAlmostEqual(state.mean, float(exact_mean(recent)), delta=1e-6)
                self.assertClose(state.variance(), exact_variance(recent), recent)


if __name__ == "__main__":
    unittest.main()
