import random
import unittest

from solution import (
    HIGH,
    LOW,
    find_average_median,
    find_kth_smallest,
    find_median,
    find_median_across_shards,
    find_median_unbounded,
    find_median_with_oracle,
)


class CountingOracle:
    """Answers the three queries and counts the calls to the two counts."""

    def __init__(self, values):
        self._values = list(values)
        self.calls = 0

    def total(self):
        return len(self._values)

    def count_less(self, x):
        self.calls += 1
        return sum(1 for v in self._values if v < x)

    def count_greater(self, x):
        self.calls += 1
        return sum(1 for v in self._values if v > x)


class NoIndexNoSort:
    """Allows len and iteration only, so indexing and slicing fail."""

    def __init__(self, values):
        self._values = list(values)

    def __len__(self):
        return len(self._values)

    def __iter__(self):
        return iter(self._values)

    def __getitem__(self, index):
        raise AssertionError("the array was indexed")


def brute_median(values):
    return sorted(values)[(len(values) + 1) // 2 - 1]


def brute_average(values):
    s = sorted(values)
    n = len(s)
    return (s[(n - 1) // 2] + s[n // 2]) / 2


def random_values(rng):
    n = rng.randint(1, 12)
    kind = rng.randrange(3)
    if kind == 0:  # many ties
        return [rng.randint(-3, 3) for _ in range(n)]
    if kind == 1:  # wide range
        return [rng.randint(-10**9, 10**9) for _ in range(n)]
    edges = [-10**9, -10**9 + 1, -1, 0, 1, 10**9 - 1, 10**9]
    return [rng.choice(edges) for _ in range(n)]


class MedianTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(find_median([3, 1, 5]), 3)
        self.assertEqual(find_median([7, 2, 9, 4, 6]), 6)
        self.assertEqual(find_median([5, 5, 5, 1, 9]), 5)

    def test_even_length_takes_lower_middle(self):
        self.assertEqual(find_median([1, 2]), 1)
        self.assertEqual(find_median([4, 1, 3, 2]), 2)

    def test_single_element_and_limits(self):
        self.assertEqual((LOW, HIGH), (-10**9, 10**9))
        for v in (-10**9, -10**9 + 1, -1, 0, 1, 10**9 - 1, 10**9):
            self.assertEqual(find_median([v]), v)
        self.assertEqual(find_median([-10**9, 10**9]), -10**9)
        self.assertEqual(find_median([-10**9, 10**9, 10**9]), 10**9)

    def test_does_not_index_the_array(self):
        self.assertEqual(find_median(NoIndexNoSort([9, -4, 2])), 2)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            find_median([])
        for fn in (find_median_with_oracle, find_median_unbounded, find_average_median):
            with self.assertRaises(ValueError):
                fn(CountingOracle([]))
        with self.assertRaises(ValueError):
            find_median_across_shards([])

    def test_call_budget(self):
        # 2 * 10**9 + 1 candidates need at most 31 halvings.
        for values in ([-10**9], [10**9], [0] * 50, [-7, 8, 9]):
            oracle = CountingOracle(values)
            find_median_with_oracle(oracle)
            self.assertLessEqual(oracle.calls, 31)

    def test_large_input(self):
        values = list(range(1000)) * 2
        self.assertEqual(find_median(values), 499)


class VariantTests(unittest.TestCase):
    def test_every_rank(self):
        values = [5, 1, 5, -2, 9, 5]
        for k in range(1, len(values) + 1):
            self.assertEqual(find_kth_smallest(CountingOracle(values), k), sorted(values)[k - 1])

    def test_bad_rank_and_bounds(self):
        for k in (0, -1, 4):
            with self.assertRaises(ValueError):
                find_kth_smallest(CountingOracle([1, 2, 3]), k)
        with self.assertRaises(ValueError):
            find_kth_smallest(CountingOracle([1]), 1, 5, 4)
        with self.assertRaises(ValueError):
            find_kth_smallest(CountingOracle([1, 2, 3]), 1, 2, 3)
        with self.assertRaises(ValueError):
            find_kth_smallest(CountingOracle([1, 2, 3]), 3, 1, 2)

    def test_answer_on_a_bound(self):
        self.assertEqual(find_kth_smallest(CountingOracle([1, 2, 3]), 1, 1, 3), 1)
        self.assertEqual(find_kth_smallest(CountingOracle([1, 2, 3]), 3, 1, 3), 3)
        self.assertEqual(find_kth_smallest(CountingOracle([4]), 1, 4, 4), 4)

    def test_unbounded(self):
        specials = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 1023, 1024, 1025,
                    -1023, -1024, -1025, 10**30, -(10**30)]
        for v in specials:
            oracle = CountingOracle([v])
            self.assertEqual(find_median_unbounded(oracle), v)
            self.assertLessEqual(oracle.calls, 2 * abs(v).bit_length() + 3)

    def test_average(self):
        self.assertEqual(find_average_median(CountingOracle([1, 2])), 1.5)
        self.assertEqual(find_average_median(CountingOracle([4, 1, 3, 2])), 2.5)
        self.assertEqual(find_average_median(CountingOracle([1, 7, 7, 9])), 7.0)
        self.assertEqual(find_average_median(CountingOracle([3, 1, 5])), 3.0)
        self.assertEqual(find_average_median(CountingOracle([-10**9, 10**9])), 0.0)
        self.assertIsInstance(find_average_median(CountingOracle([2])), float)

    def test_shards(self):
        shards = [CountingOracle([7, 2]), CountingOracle([]), CountingOracle([9, 4, 6])]
        self.assertEqual(find_median_across_shards(shards), 6)


class RandomTests(unittest.TestCase):
    def test_against_sorting(self):
        rng = random.Random(99)
        for _ in range(600):
            values = random_values(rng)
            expected = brute_median(values)
            self.assertEqual(find_median(values), expected, values)
            self.assertEqual(find_median_unbounded(CountingOracle(values)), expected, values)
            self.assertEqual(
                find_average_median(CountingOracle(values)), brute_average(values), values
            )
            k = rng.randint(1, len(values))
            self.assertEqual(
                find_kth_smallest(CountingOracle(values), k), sorted(values)[k - 1]
            )
            cut = rng.randint(0, len(values))
            shards = [CountingOracle(values[:cut]), CountingOracle(values[cut:])]
            self.assertEqual(find_median_across_shards(shards), expected, values)


class AdversarialTests(unittest.TestCase):
    def test_all_equal_at_each_limit_with_even_length(self):
        for v in (LOW, -1, 0, HIGH):
            oracle = CountingOracle([v] * 4)
            self.assertEqual(find_median_with_oracle(oracle), v)
            self.assertLessEqual(oracle.calls, 31)
            self.assertEqual(find_average_median(CountingOracle([v] * 4)), v)

    def test_call_budget_over_many_targets(self):
        rng = random.Random(990)
        worst = 0
        for _ in range(2000):
            v = rng.randint(LOW, HIGH)
            oracle = CountingOracle([v])
            self.assertEqual(find_median_with_oracle(oracle), v)
            worst = max(worst, oracle.calls)
        self.assertLessEqual(worst, 31)

    def test_middles_at_both_limits(self):
        values = [HIGH, LOW, HIGH, LOW]
        self.assertEqual(find_median(values), LOW)
        self.assertEqual(find_average_median(CountingOracle(values)), 0.0)


if __name__ == "__main__":
    unittest.main()
