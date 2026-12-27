import random
import unittest

from solution import (
    consecutive_sum_table,
    count_any_integer_sums,
    count_consecutive_sums,
    count_consecutive_sums_large,
    list_consecutive_sums,
)


def brute_runs(n, lowest_start=1):
    """Try every start and add numbers until the sum reaches or passes n."""
    runs = []
    for start in range(lowest_start, n + 1):
        total, value = 0, start
        # While the values are not positive, the sum can still grow later.
        while value <= 0 or total < n:
            total += value
            value += 1
            if total == n:
                runs.append((start, value - start))
    return sorted(runs, key=lambda run: run[1])


class SourceExamples(unittest.TestCase):
    def test_five(self):
        self.assertEqual(count_consecutive_sums(5), 2)

    def test_fifteen(self):
        self.assertEqual(count_consecutive_sums(15), 4)


class BaseProblem(unittest.TestCase):
    def test_bank_examples(self):
        for n, expected in [(1, 1), (3, 2), (8, 1), (9, 3)]:
            with self.subTest(n=n):
                self.assertEqual(count_consecutive_sums(n), expected)

    def test_start_of_one_counts(self):
        # 1 + 2 + ... + 10 = 55, and also 55, 27+28, 9+10+11+12+13.
        self.assertEqual(count_consecutive_sums(55), 4)

    def test_powers_of_two(self):
        for power in range(30):
            self.assertEqual(count_consecutive_sums(2 ** power), 1)

    def test_top_of_the_range(self):
        # 10**9 = 2**9 * 5**9, and 999999937 is prime.
        self.assertEqual(count_consecutive_sums(10 ** 9), 10)
        self.assertEqual(count_consecutive_sums(999_999_937), 2)

    def test_longest_run_near_the_top(self):
        # 1 + 2 + ... + 44720 = 999961560.
        self.assertEqual(list_consecutive_sums(999_961_560)[-1], (1, 44720))

    def test_one_below_and_one_above_a_triangular_number(self):
        # Length 44720 fits only at 999961560 itself among these three values.
        for n, fits in [(999_961_559, False), (999_961_560, True), (999_961_561, False)]:
            with self.subTest(n=n):
                runs = list_consecutive_sums(n)
                self.assertEqual((1, 44720) in runs, fits)
                self.assertTrue(all(s >= 1 and k * s + k * (k - 1) // 2 == n for s, k in runs))

    def test_square_of_a_large_prime(self):
        # The odd divisors of 31607**2 are 1, 31607 and 31607**2.
        for function in (count_consecutive_sums, count_consecutive_sums_large):
            self.assertEqual(function(31607 ** 2), 3)

    def test_all_small_values_against_brute_force(self):
        for n in range(1, 301):
            with self.subTest(n=n):
                self.assertEqual(count_consecutive_sums(n), len(brute_runs(n)))


class ListRuns(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list_consecutive_sums(5), [(5, 1), (2, 2)])
        self.assertEqual(
            list_consecutive_sums(15), [(15, 1), (7, 2), (4, 3), (1, 5)]
        )
        self.assertEqual(list_consecutive_sums(1), [(1, 1)])

    def test_against_brute_force(self):
        for n in range(1, 301):
            with self.subTest(n=n):
                self.assertEqual(list_consecutive_sums(n), brute_runs(n))


class LargeValues(unittest.TestCase):
    def test_small_values_agree(self):
        for n in range(1, 301):
            with self.subTest(n=n):
                self.assertEqual(count_consecutive_sums_large(n), len(brute_runs(n)))

    def test_very_large_values(self):
        self.assertEqual(count_consecutive_sums_large(2 ** 200), 1)
        self.assertEqual(count_consecutive_sums_large(2 ** 200 * 3 ** 5), 6)
        self.assertEqual(count_consecutive_sums_large(3 ** 40 * 5 ** 2 * 7), 246)


class AnyIntegers(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_any_integer_sums(5), 4)
        self.assertEqual(count_any_integer_sums(1), 2)  # 1, and 0+1

    def test_against_brute_force(self):
        for n in range(1, 61):
            with self.subTest(n=n):
                # The lowest start that works is 1 - n, so -n - 2 is low enough.
                expected = len(brute_runs(n, lowest_start=-n - 2))
                self.assertEqual(count_any_integer_sums(n), expected)


class Table(unittest.TestCase):
    def test_small_tables(self):
        self.assertEqual(consecutive_sum_table(0), [0])
        self.assertEqual(consecutive_sum_table(1), [0, 1])
        self.assertEqual(consecutive_sum_table(9), [0, 1, 1, 2, 1, 2, 2, 2, 1, 3])

    def test_every_limit(self):
        expected = [0] + [len(brute_runs(n)) for n in range(1, 121)]
        for limit in range(121):
            with self.subTest(limit=limit):
                self.assertEqual(consecutive_sum_table(limit), expected[: limit + 1])


class RandomChecks(unittest.TestCase):
    def test_medium_values_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(60):
            n = rng.randint(301, 5000)
            runs = brute_runs(n)
            with self.subTest(n=n):
                self.assertEqual(count_consecutive_sums(n), len(runs))
                self.assertEqual(count_consecutive_sums_large(n), len(runs))
                self.assertEqual(list_consecutive_sums(n), runs)

    def test_two_methods_agree_on_large_values(self):
        rng = random.Random(829)
        for _ in range(60):
            n = rng.randint(1, 10 ** 9)
            with self.subTest(n=n):
                self.assertEqual(
                    count_consecutive_sums(n), count_consecutive_sums_large(n)
                )


class BadInput(unittest.TestCase):
    def test_bad_n(self):
        functions = [
            count_consecutive_sums,
            list_consecutive_sums,
            count_consecutive_sums_large,
            count_any_integer_sums,
        ]
        for function in functions:
            for bad in (0, -1, -15, True, 5.0, "5", None):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)

    def test_bad_limit(self):
        for bad in (-1, True, 2.0, "3", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    consecutive_sum_table(bad)


if __name__ == "__main__":
    unittest.main()
