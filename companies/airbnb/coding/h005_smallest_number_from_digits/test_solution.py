import random
import unittest
from itertools import permutations

from solution import (
    NO_ANSWER,
    next_number_same_digits,
    smallest_arrangement_with_zeros,
    smallest_number,
    smallest_number_above,
    smallest_number_from_int,
)


def brute(digits, accept, leading_zeros=False):
    """Try every arrangement and return the smallest accepted one, or ''."""
    best = None
    for order in set(permutations(digits)):
        text = "".join(map(str, order))
        if not text or (len(text) > 1 and text[0] == "0" and not leading_zeros):
            continue
        if accept(int(text)) and (best is None or int(text) < int(best)):
            best = text
    return "" if best is None else best


class SourceExamples(unittest.TestCase):
    def test_part_one(self):
        self.assertEqual(smallest_number([1, 3, 3, 4, 2]), "12334")
        self.assertEqual(smallest_number([0, 1, 2]), "12")

    def test_part_two(self):
        self.assertEqual(smallest_number([7, 1, 8], 719), "781")
        self.assertEqual(smallest_number_from_int(178, 200), "718")


class BankExamples(unittest.TestCase):
    def test_table(self):
        self.assertEqual(smallest_number_from_int(201), "102")
        self.assertEqual(smallest_number_from_int(100, 10), "100")
        self.assertEqual(smallest_number([0, 0, 1]), "1")
        self.assertEqual(smallest_number([0, 0, 1], 1), "100")
        self.assertEqual(smallest_number([7, 1, 8], 718), "718")
        self.assertEqual(smallest_number([7, 1, 8], 872), "")
        self.assertEqual(smallest_number([7, 1, 8], 1000), "")

    def test_sentinel(self):
        self.assertEqual(NO_ANSWER, "")


class EdgeCases(unittest.TestCase):
    def test_zero_and_negative_bounds(self):
        # A bound of 0 is still a bound, so the zero is used.
        self.assertEqual(smallest_number([0, 1, 2], 0), "102")
        self.assertEqual(smallest_number([0, 1, 2], -50), "102")
        self.assertEqual(smallest_number_above([0], -1), "0")
        self.assertEqual(smallest_number_above([0], 0), "")

    def test_all_zeros(self):
        self.assertEqual(smallest_number([0, 0]), "")
        self.assertEqual(smallest_number([0, 0], 0), "")
        self.assertEqual(smallest_number([0], 0), "0")
        self.assertEqual(smallest_number([0], 1), "")
        self.assertEqual(smallest_number_from_int(0), "0")
        self.assertEqual(smallest_arrangement_with_zeros([0, 0], 0), "00")

    def test_empty_list(self):
        self.assertEqual(smallest_number([]), "")
        self.assertEqual(smallest_number([], 0), "")
        self.assertEqual(smallest_number_above([], -1), "")
        self.assertEqual(smallest_arrangement_with_zeros([], 0), "")

    def test_step_back_over_several_positions(self):
        # The match runs for three digits, but only the first digit can grow.
        self.assertEqual(smallest_number([1, 9, 8, 2], 1983), "2189")
        self.assertEqual(smallest_number([1, 2, 3, 1], 1132), "1132")
        # The match runs for three digits, but the second digit has to grow.
        self.assertEqual(smallest_number([1, 2, 3, 1], 1133), "1213")

    def test_zeros_and_repeats_next_to_the_bound(self):
        self.assertEqual(smallest_number([0, 0, 1, 1], 1010), "1010")
        self.assertEqual(smallest_number([0, 0, 1, 1], 1011), "1100")
        self.assertEqual(smallest_number([0, 0, 1, 1], 1101), "")
        self.assertEqual(smallest_number([0, 0, 9], 899), "900")  # leave at the first digit
        self.assertEqual(smallest_number_above([9, 9], 98), "99")
        self.assertEqual(smallest_number_above([9, 9], 99), "")   # 99 + 1 has three digits

    def test_conversion_limit(self):
        # A list has no limit, because its digits are never turned into one integer.
        self.assertEqual(smallest_number([2] * 5000 + [1]), "1" + "2" * 5000)
        self.assertEqual(smallest_number([0] * 5000 + [1], 7), "1" + "0" * 5000)

    def test_input_is_not_changed(self):
        digits = [7, 1, 8]
        smallest_number(digits, 719)
        smallest_arrangement_with_zeros(digits, 719)
        self.assertEqual(digits, [7, 1, 8])

    def test_long_inputs(self):
        # Only the first digit can exceed the bound here.
        digits = [1] * 3999 + [2]
        self.assertEqual(smallest_number(digits, int("1" * 3999 + "3")),
                         "1" * 3998 + "21")
        self.assertEqual(smallest_number([2] + [1] * 3999, int("2" + "1" * 3998 + "2")), "")
        self.assertEqual(next_number_same_digits(int("1" + "9" * 3999)),
                         "91" + "9" * 3998)

    def test_bad_input(self):
        for bad in ([-1], [10], [1, 2.0], ["1"], [True]):
            with self.assertRaises(ValueError):
                smallest_number(bad)
            with self.assertRaises(ValueError):
                smallest_number(bad, 1)
            with self.assertRaises(ValueError):
                smallest_number_above(bad, 1)
            with self.assertRaises(ValueError):
                smallest_arrangement_with_zeros(bad, 1)
        for bad in (-1, 1.5, "12", True):
            with self.assertRaises(ValueError):
                smallest_number_from_int(bad)
            with self.assertRaises(ValueError):
                next_number_same_digits(bad)
        for bad in (1.5, "3", True):
            with self.assertRaises(ValueError):
                smallest_number([1], bad)
            with self.assertRaises(ValueError):
                smallest_number_from_int(1, bad)
            with self.assertRaises(ValueError):
                smallest_number_above([1], bad)
            with self.assertRaises(ValueError):
                smallest_arrangement_with_zeros([1], bad)


class Variants(unittest.TestCase):
    def test_strictly_greater(self):
        self.assertEqual(smallest_number_above([7, 1, 8], 718), "781")
        self.assertEqual(smallest_number_above([7, 1, 8], 717), "718")
        self.assertEqual(smallest_number_above([7, 1, 8], 871), "")

    def test_leading_zeros_allowed(self):
        self.assertEqual(smallest_arrangement_with_zeros([0, 1, 2], 5), "012")
        self.assertEqual(smallest_arrangement_with_zeros([0, 1, 2], 12), "012")
        self.assertEqual(smallest_arrangement_with_zeros([0, 1, 2], 13), "021")
        self.assertEqual(smallest_arrangement_with_zeros([0, 1, 2], 211), "")
        self.assertEqual(smallest_arrangement_with_zeros([0, 1, 2], 1000), "")

    def test_next_number(self):
        self.assertEqual(next_number_same_digits(178), "187")
        self.assertEqual(next_number_same_digits(2541), "4125")
        self.assertEqual(next_number_same_digits(2331), "3123")
        self.assertEqual(next_number_same_digits(100), "")
        self.assertEqual(next_number_same_digits(0), "")


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(4000):
            top = rng.choice([1, 3, 9])
            digits = [rng.randint(0, top) for _ in range(rng.randint(0, 5))]
            bound = rng.randint(-2, 10 ** rng.randint(0, 6))
            if digits and rng.random() < 0.6:
                # Stay close to a real arrangement to reach the hard cases.
                rng.shuffle(digits)
                bound = int("".join(map(str, digits))) + rng.randint(-2, 2)
            with self.subTest(digits=digits, bound=bound):
                self.assertEqual(smallest_number(digits, bound),
                                 brute(digits, lambda v: v >= bound))
                self.assertEqual(smallest_number_above(digits, bound),
                                 brute(digits, lambda v: v > bound))
                self.assertEqual(smallest_arrangement_with_zeros(digits, bound),
                                 brute(digits, lambda v: v >= bound, True))
                self.assertEqual(smallest_number(digits),
                                 brute([d for d in digits if d], lambda v: True))

    def test_integer_forms(self):
        rng = random.Random(6)
        for _ in range(1500):
            n = rng.randint(0, 10 ** rng.randint(1, 5))
            bound = rng.randint(0, 10 ** rng.randint(1, 6))
            digits = [int(c) for c in str(n)]
            with self.subTest(n=n, bound=bound):
                self.assertEqual(smallest_number_from_int(n),
                                 brute(digits, lambda v: True))
                self.assertEqual(smallest_number_from_int(n, bound),
                                 brute(digits, lambda v: v >= bound))
                self.assertEqual(next_number_same_digits(n),
                                 brute(digits, lambda v: v > n))


if __name__ == "__main__":
    unittest.main()
