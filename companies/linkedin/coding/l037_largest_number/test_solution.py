"""Tests for l037. The brute-force checks try every order of short lists."""

import random
import unittest
from fractions import Fraction
from itertools import combinations, permutations

from solution import (
    largest_number,
    largest_number_choosing,
    smallest_number,
    smallest_number_nonzero_start,
)

ALL_VALUES_FUNCTIONS = (
    largest_number,
    smallest_number,
    smallest_number_nonzero_start,
    lambda values: largest_number_choosing(values, 1),
)


def joined_numbers(values):
    """Yield (first value, joined number) for every order."""
    for order in permutations(values):
        yield order[0], int("".join(map(str, order)))


def brute_largest(values):
    return str(max(number for _, number in joined_numbers(values)))


def brute_smallest(values):
    return str(min(number for _, number in joined_numbers(values)))


def brute_nonzero_start(values):
    if not any(values):
        return "0"
    return str(min(number for first, number in joined_numbers(values) if first))


def brute_choosing(values, count):
    return str(max(int(brute_largest(c)) for c in combinations(values, count)))


def random_values(rng, max_size):
    """Short lists over few digits, so zeros, repeats and prefixes are common."""
    digits = rng.choice(["01", "012", "89", "0123456789"])
    return [
        int("".join(rng.choice(digits) for _ in range(rng.randint(1, 4))))
        for _ in range(rng.randint(1, max_size))
    ]


class LargestNumberTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([10, 2], "210"),
            ([7, 72, 70, 4], "772704"),
            ([12, 121], "12121"),
            ([8, 0, 0], "800"),
            ([0, 0], "0"),
            ([5], "5"),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(largest_number(values), expected)

    def test_single_zero(self):
        self.assertEqual(largest_number([0]), "0")

    def test_input_order_does_not_matter(self):
        for order in permutations([7, 72, 70, 4]):
            self.assertEqual(largest_number(order), "772704")

    def test_equal_joins(self):
        self.assertEqual(largest_number([1, 11, 111]), "111111")
        self.assertEqual(largest_number([21, 2121, 21]), "21212121")

    def test_shared_prefixes_and_periods(self):
        self.assertEqual(largest_number([121, 12, 1212, 1]), "1212121211")
        self.assertEqual(largest_number([98, 989, 9]), "998998")

    def test_repeated_values(self):
        self.assertEqual(largest_number([3, 30, 3, 30]), "333030")

    def test_result_larger_than_a_machine_integer(self):
        big = 10**100
        self.assertEqual(largest_number([big, 9]), "9" + str(big))

    def test_input_is_not_changed(self):
        values = [4, 70, 72, 7]
        for function in ALL_VALUES_FUNCTIONS:
            function(values)
            self.assertEqual(values, [4, 70, 72, 7])

    def test_bad_values(self):
        bad = [[], [-1], [3, -30], [True], [1, 2.0], ["12"], [None]]
        for function in ALL_VALUES_FUNCTIONS:
            for values in bad:
                with self.subTest(values=values):
                    with self.assertRaises(ValueError):
                        function(values)

    def test_random_against_every_order(self):
        rng = random.Random(37)
        for _ in range(600):
            values = random_values(rng, 6)
            with self.subTest(values=values):
                self.assertEqual(largest_number(values), brute_largest(values))

    def test_large_list_against_exact_fractions(self):
        # s repeated forever after a decimal point is int(s) / (10^len(s) - 1).
        rng = random.Random(179)
        values = [rng.randrange(10 ** rng.randint(1, 10)) for _ in range(20000)]
        ordered = sorted(
            map(str, values),
            key=lambda s: Fraction(int(s), 10 ** len(s) - 1),
            reverse=True,
        )
        self.assertEqual(largest_number(values), "".join(ordered))


class SmallestNumberTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_number([0, 12, 5]), "125")
        self.assertEqual(smallest_number([7, 72, 70, 4]), "470727")

    def test_zeros(self):
        self.assertEqual(smallest_number([0, 0]), "0")
        self.assertEqual(smallest_number([0, 100, 0]), "100")

    def test_random_against_every_order(self):
        rng = random.Random(38)
        for _ in range(600):
            values = random_values(rng, 6)
            with self.subTest(values=values):
                self.assertEqual(smallest_number(values), brute_smallest(values))


class NonzeroStartTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_number_nonzero_start([0, 5, 3]), "305")
        self.assertEqual(smallest_number_nonzero_start([0, 12, 121]), "120121")

    def test_zeros(self):
        self.assertEqual(smallest_number_nonzero_start([0, 0]), "0")
        self.assertEqual(smallest_number_nonzero_start([0, 0, 7]), "700")

    def test_longer_first_piece_can_win(self):
        self.assertEqual(smallest_number_nonzero_start([0, 2, 10]), "1002")
        self.assertEqual(smallest_number_nonzero_start([0, 1, 100]), "10001")

    def test_shorter_first_piece_can_win(self):
        self.assertEqual(smallest_number_nonzero_start([0, 1, 11]), "1011")
        self.assertEqual(smallest_number_nonzero_start([0, 0, 1, 2]), "1002")

    def test_large_lists_with_a_zero(self):
        # Trying every value in front would take far too long here.
        values = list(range(1, 30001))
        result = smallest_number_nonzero_start([0] + values)
        self.assertEqual(result, "10000" + "0" + smallest_number(
            [v for v in values if v != 10000]))
        # 1 and 11 tie in every comparison, so equal values are not neighbors.
        result = smallest_number_nonzero_start([0] + [1, 11] * 20000)
        self.assertEqual(result, "10" + "1" * (3 * 20000 - 1))

    def test_no_zero_in_the_list(self):
        self.assertEqual(smallest_number_nonzero_start([7, 72, 70, 4]), "470727")

    def test_random_against_every_order(self):
        rng = random.Random(39)
        for _ in range(600):
            values = random_values(rng, 5) + [0] * rng.randint(0, 1)
            with self.subTest(values=values):
                self.assertEqual(
                    smallest_number_nonzero_start(values),
                    brute_nonzero_start(values),
                )


class ChoosingTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(largest_number_choosing([9, 80, 7, 81], 2), "8180")

    def test_count_limits(self):
        values = [9, 80, 7]
        self.assertEqual(largest_number_choosing(values, 1), "80")
        self.assertEqual(largest_number_choosing(values, 3), "9807")
        for count in (0, -1, 4, True, 1.0, None):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    largest_number_choosing(values, count)

    def test_zeros(self):
        self.assertEqual(largest_number_choosing([0, 0, 0], 2), "0")
        self.assertEqual(largest_number_choosing([0, 0, 6], 2), "60")

    def test_random_against_every_choice(self):
        rng = random.Random(40)
        for _ in range(300):
            values = random_values(rng, 5)
            count = rng.randint(1, len(values))
            with self.subTest(values=values, count=count):
                self.assertEqual(
                    largest_number_choosing(values, count),
                    brute_choosing(values, count),
                )


if __name__ == "__main__":
    unittest.main()
