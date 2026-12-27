"""Tests for b091 (maximum swap). Run: practicebank test b091 --target solution"""

import random
import sys
import unittest
from itertools import combinations

from solution import (
    MaximumSwapStream,
    find_best_swap,
    maximum_k_swaps,
    maximum_swap,
    maximum_swap_arithmetic,
    maximum_swap_exactly_one,
    maximum_swap_numeral,
    maximum_swap_signed,
    minimum_swap,
)


def exchange(text, i, j):
    chars = list(text)
    chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)


def one_swap_results(text):
    """Map each pair of positions to the text that its swap gives."""
    return {
        (i, j): exchange(text, i, j) for i, j in combinations(range(len(text)), 2)
    }


def brute_maximum(num):
    return max([num] + [int(t) for t in one_swap_results(str(num)).values()])


def brute_minimum(num):
    allowed = [int(t) for t in one_swap_results(str(num)).values() if t[0] != "0"]
    return min([num] + allowed)


def brute_best_swap(text):
    """Return the only best pair, or None. Fail when the best pair is a tie."""
    results = one_swap_results(text)
    top = max(results.values(), default=text)
    if top <= text:
        return None
    winners = [pair for pair, result in results.items() if result == top]
    assert len(winners) == 1, (text, winners)
    return winners[0]


def brute_k_swaps(num, k):
    seen = {str(num)}
    for _ in range(k):
        seen |= {t for text in seen for t in one_swap_results(text).values()}
    return max(int(text) for text in seen)


def random_number(rng, max_digits, alphabet="0123456789"):
    length = rng.randint(1, max_digits)
    return int("".join(rng.choice(alphabet) for _ in range(length)))


EXAMPLES = [
    (4827, 8427),
    (8653, 8653),
    (1993, 9913),
    (98368, 98863),
    (120, 210),
    (7747, 7774),
    (100, 100),
    (5, 5),
    (0, 0),
]

# Two swaps of 1022 reach 2210. Taking the best single swap twice reaches 2201.
GREEDY_TRAP = (1022, 2210, 2201)

NOT_WHOLE_NUMBERS = [-1, -10, True, False, 1.0, "12", None]


class MaximumSwapTest(unittest.TestCase):
    def test_examples(self):
        for num, expected in EXAMPLES:
            with self.subTest(num=num):
                self.assertEqual(maximum_swap(num), expected)

    def test_two_digits(self):
        self.assertEqual(maximum_swap(12), 21)
        self.assertEqual(maximum_swap(21), 21)
        self.assertEqual(maximum_swap(11), 11)

    def test_first_and_last_positions(self):
        self.assertEqual(maximum_swap(1000000002), 2000000001)

    def test_every_number_below_20000(self):
        for num in range(20000):
            self.assertEqual(maximum_swap(num), brute_maximum(num), num)

    def test_random_against_brute_force(self):
        rng = random.Random(91)
        for _ in range(3000):
            num = random_number(rng, 12, rng.choice(["0123456789", "012", "89"]))
            self.assertEqual(maximum_swap(num), brute_maximum(num), num)

    def test_bad_input(self):
        for bad in NOT_WHOLE_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                maximum_swap(bad)


class NumeralTest(unittest.TestCase):
    def test_examples(self):
        for num, expected in EXAMPLES:
            with self.subTest(num=num):
                self.assertEqual(maximum_swap_numeral(str(num)), str(expected))

    def test_long_numeral(self):
        n = 200000
        self.assertEqual(maximum_swap_numeral("1" * n + "2"), "2" + "1" * n)
        self.assertEqual(maximum_swap_numeral("9" * n), "9" * n)

    def test_bad_numerals(self):
        bad_values = ["", "01", "00", "-12", "+1", " 12", "1.5", "\u0661\u0662", "1\u00b2", 12, None]
        for bad in bad_values:
            for function in (maximum_swap_numeral, find_best_swap):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad)


class FindBestSwapTest(unittest.TestCase):
    def test_named_cases(self):
        cases = {
            "4827": (0, 1),
            "1993": (0, 2),
            "98368": (2, 4),
            "7747": (2, 3),
            "8653": None,
            "77": None,
            "5": None,
            "0": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(find_best_swap(text), expected)

    def test_best_pair_is_unique_and_matches(self):
        for num in range(20000):
            self.assertEqual(find_best_swap(str(num)), brute_best_swap(str(num)), num)


class MinimumSwapTest(unittest.TestCase):
    def test_named_cases(self):
        cases = {
            0: 0,
            7: 7,
            10: 10,
            21: 12,
            310: 130,
        }
        for num, expected in cases.items():
            with self.subTest(num=num):
                self.assertEqual(minimum_swap(num), expected)

    def test_zero_may_not_lead(self):
        self.assertEqual(minimum_swap(100), 100)
        self.assertEqual(minimum_swap(2020), 2002)
        self.assertEqual(minimum_swap(1230), 1032)

    def test_rightmost_copy_of_the_smallest_digit(self):
        self.assertEqual(minimum_swap(9119), 1199)
        self.assertEqual(minimum_swap(1900), 1009)

    def test_every_number_below_20000(self):
        for num in range(20000):
            self.assertEqual(minimum_swap(num), brute_minimum(num), num)

    def test_random_against_brute_force(self):
        rng = random.Random(191)
        for _ in range(3000):
            num = random_number(rng, 12, rng.choice(["0123456789", "012", "01"]))
            self.assertEqual(minimum_swap(num), brute_minimum(num), num)

    def test_bad_input(self):
        for bad in NOT_WHOLE_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                minimum_swap(bad)


class SignedTest(unittest.TestCase):
    def test_named_cases(self):
        cases = {-21: -12, -12: -12, -10: -10, -1230: -1032, 0: 0, 4827: 8427}
        for num, expected in cases.items():
            with self.subTest(num=num):
                self.assertEqual(maximum_swap_signed(num), expected)

    def test_against_brute_force(self):
        for num in range(1, 5000):
            self.assertEqual(maximum_swap_signed(num), brute_maximum(num), num)
            self.assertEqual(maximum_swap_signed(-num), -brute_minimum(num), num)

    def test_bad_input(self):
        for bad in (True, 1.0, "12", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                maximum_swap_signed(bad)


class KSwapsTest(unittest.TestCase):
    def test_zero_swaps(self):
        self.assertEqual(maximum_k_swaps(1234, 0), 1234)
        self.assertEqual(maximum_k_swaps(0, 0), 0)

    def test_enough_swaps_sorts_the_digits(self):
        self.assertEqual(maximum_k_swaps(2341, 3), 4321)
        self.assertEqual(maximum_k_swaps(1234, 100), 4321)

    def test_one_swap_matches_the_base_problem(self):
        for num in range(5000):
            self.assertEqual(maximum_k_swaps(num, 1), maximum_swap(num), num)

    def test_choice_of_copy_matters(self):
        self.assertEqual(maximum_k_swaps(GREEDY_TRAP[0], 2), GREEDY_TRAP[1])
        self.assertEqual(maximum_swap(maximum_swap(GREEDY_TRAP[0])), GREEDY_TRAP[2])

    def test_same_arrangement_reached_with_different_swap_counts(self):
        # Two routes reach one arrangement, and the cheaper route must be kept.
        for num, k, expected in [(72818, 3, 88721), (42364613, 5, 66443321)]:
            with self.subTest(num=num, k=k):
                self.assertEqual(brute_k_swaps(num, k), expected)
                self.assertEqual(maximum_k_swaps(num, k), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(291)
        for _ in range(400):
            num = random_number(rng, 6, rng.choice(["0123456789", "0123", "12"]))
            for k in range(4):
                self.assertEqual(maximum_k_swaps(num, k), brute_k_swaps(num, k), (num, k))

    def test_bad_input(self):
        for bad in NOT_WHOLE_NUMBERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    maximum_k_swaps(bad, 1)
                with self.assertRaises(ValueError):
                    maximum_k_swaps(12, bad)


class ArithmeticTest(unittest.TestCase):
    def test_every_number_below_20000(self):
        for num in range(20000):
            self.assertEqual(maximum_swap_arithmetic(num), brute_maximum(num), num)

    def test_random_against_brute_force(self):
        rng = random.Random(391)
        for _ in range(2000):
            num = random_number(rng, 14)
            self.assertEqual(maximum_swap_arithmetic(num), brute_maximum(num), num)

    def test_bad_input(self):
        for bad in NOT_WHOLE_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                maximum_swap_arithmetic(bad)


class ExactlyOneSwapTest(unittest.TestCase):
    def test_named_cases(self):
        cases = {4827: 8427, 7744: 7744, 8653: 8635, 21: 12, 10: 1, 11: 11}
        for num, expected in cases.items():
            with self.subTest(num=num):
                self.assertEqual(maximum_swap_exactly_one(num), expected)

    def test_every_number_below_20000(self):
        for num in range(10, 20000):
            expected = max(int(t) for t in one_swap_results(str(num)).values())
            self.assertEqual(maximum_swap_exactly_one(num), expected, num)

    def test_bad_input(self):
        for bad in NOT_WHOLE_NUMBERS + [0, 9]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                maximum_swap_exactly_one(bad)


class StreamTest(unittest.TestCase):
    def check(self, text):
        stream = MaximumSwapStream()
        for end, char in enumerate(text, start=1):
            self.assertEqual(stream.append(int(char)), brute_best_swap(text[:end]), text[:end])

    def test_every_prefix(self):
        for num in range(3000):
            self.check(str(num))

    def test_random_prefixes(self):
        rng = random.Random(491)
        for _ in range(500):
            self.check(str(random_number(rng, 12, rng.choice(["0123456789", "789"]))))

    def test_bad_digits(self):
        for bad in (-1, 10, True, "3", 1.0, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                MaximumSwapStream().append(bad)

    def test_leading_zero(self):
        stream = MaximumSwapStream()
        self.assertIsNone(stream.append(0))
        with self.assertRaises(ValueError):
            stream.append(0)
        with self.assertRaises(ValueError):
            stream.append(5)


class AdversarialTest(unittest.TestCase):
    def test_top_of_the_stated_range(self):
        top = 10**18
        for function in (maximum_swap, maximum_swap_arithmetic, minimum_swap):
            with self.subTest(function=function.__name__):
                self.assertEqual(function(top), top)
        # The gain is far above 2**53, so a float anywhere would lose digits.
        self.assertEqual(maximum_swap(10**17 + 9), 900000000000000001)
        self.assertEqual(maximum_swap_arithmetic(10**17 + 9), 900000000000000001)

    def test_only_the_last_pair_can_improve(self):
        self.assertEqual(maximum_swap(999999999999999989), 999999999999999998)
        self.assertEqual(maximum_swap_arithmetic(999999999999999989), 999999999999999998)

    def test_equal_digits_between_the_swapped_pair(self):
        # The copies of 8 in front stay, and the last 9 of three moves.
        self.assertEqual(find_best_swap("8898989"), (0, 6))
        self.assertEqual(maximum_swap(8898989), 9898988)

    def test_numeral_above_the_integer_digit_limit(self):
        limit = sys.get_int_max_str_digits()
        if limit == 0:
            self.skipTest("this interpreter has no digit limit")
        numeral = "1" + "0" * limit
        self.assertEqual(maximum_swap_numeral(numeral), numeral)
        with self.assertRaises(ValueError):
            maximum_swap(10**limit)

    def test_k_swaps_with_many_repeated_digits(self):
        rng = random.Random(1091)
        for _ in range(60):
            num = random_number(rng, 7, "0011229")
            self.assertEqual(maximum_k_swaps(num, 3), brute_k_swaps(num, 3), num)


if __name__ == "__main__":
    unittest.main()
