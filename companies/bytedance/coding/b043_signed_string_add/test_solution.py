"""Tests for b043. Python's int is the brute-force oracle on short inputs."""

import itertools
import random
import re
import unittest

from solution import add_signed, add_signed_blocks, subtract_signed, sum_signed

SEED = 43

BAD_INPUTS = [
    "", "-", "+5", "+", "--5", "5-", "1-2", " 5", "5 ", "-  5", "1 2", "5\n",
    "1.5", "1e3", "0x1f", "1_000", "12a", "abc",
    "\u0663",    # ARABIC-INDIC DIGIT THREE, accepted by str.isdigit and by int
    "1\u00b2",   # SUPERSCRIPT TWO, accepted by str.isdigit
    "\uff15",    # FULLWIDTH DIGIT FIVE
    "\u22125",   # MINUS SIGN, which is not the ASCII hyphen
    [], ["-"], ["12"], ["1", ""], ["", "1"], ["1", "-"], ["-5"], [1, 2],
]


def brute_add(a, b):
    """Convert, add and print. The task forbids this in a real answer."""
    return str(int(a) + int(b))


def random_number(rng, max_digits):
    """Random text with extra leading zeros, many 0s and 9s, and maybe a minus."""
    alphabet = rng.choice(["0123456789", "09", "0001", "9998"])
    digits = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max_digits)))
    return rng.choice(["", "-"]) + "0" * rng.choice([0, 0, 1, 3]) + digits


class SourceExamples(unittest.TestCase):
    def test_sum_from_source(self):
        self.assertEqual(add_signed("123", "456"), "579")

    def test_normalization_from_source(self):
        self.assertEqual(add_signed("00012", "0"), "12")
        self.assertEqual(add_signed("-00012", "0"), "-12")


class BaseProblem(unittest.TestCase):
    def test_own_examples(self):
        cases = [
            ("-123", "456", "333"),
            ("123", "-456", "-333"),
            ("-999", "-1", "-1000"),
            ("1000", "-1", "999"),
            ("-1000", "999", "-1"),
            ("5", "-5", "0"),
            ("-0", "0", "0"),
            ("00012", "-00012", "0"),
        ]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(add_signed(a, b), expected)
                self.assertEqual(add_signed(b, a), expected)

    def test_character_arrays(self):
        self.assertEqual(add_signed(["1", "2", "3"], ["4", "5", "6"]), "579")
        self.assertEqual(add_signed(["-", "0", "7"], ("7",)), "0")

    def test_inputs_are_not_changed(self):
        a, b = ["-", "0", "9", "9"], ["0", "1"]
        add_signed(a, b)
        self.assertEqual((a, b), (["-", "0", "9", "9"], ["0", "1"]))

    def test_every_spelling_of_zero(self):
        zeros = ["0", "-0", "000", "-000"]
        for a in zeros:
            for b in zeros:
                with self.subTest(a=a, b=b):
                    self.assertEqual(add_signed(a, b), "0")
                    self.assertEqual(subtract_signed(a, b), "0")

    def test_ties_in_magnitude(self):
        for digits in ("1", "10", "907", "123456789012345678901234567890"):
            with self.subTest(digits=digits):
                self.assertEqual(add_signed(digits, "-" + digits), "0")
                self.assertEqual(add_signed("-000" + digits, digits), "0")

    def test_same_length_first_difference_decides_the_sign(self):
        self.assertEqual(add_signed("2100", "-1999"), "101")
        self.assertEqual(add_signed("1999", "-2100"), "-101")
        self.assertEqual(add_signed("1009", "-1010"), "-1")

    def test_leading_zeros_do_not_make_a_number_larger(self):
        self.assertEqual(add_signed("0000005", "-12"), "-7")

    def test_long_carry_and_borrow_chains(self):
        n = 20000  # far above Python's default limit for int conversion
        nines, power = "9" * n, "1" + "0" * n
        self.assertEqual(add_signed(nines, "1"), power)
        self.assertEqual(add_signed("-1", "-" + nines), "-" + power)
        self.assertEqual(add_signed(power, "-1"), nines)
        self.assertEqual(add_signed("1", "-" + power), "-" + nines)
        self.assertEqual(add_signed(power, "-" + nines), "1")

    def test_all_small_pairs(self):
        for x in range(-112, 113):
            for y in range(-112, 113):
                self.assertEqual(add_signed(str(x), str(y)), str(x + y))

    def test_bad_input(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    add_signed(bad, "1")
                with self.assertRaises(ValueError):
                    add_signed("1", bad)

    def test_every_short_text(self):
        # Every text of up to 4 characters, legal or not, against small partners.
        for size in range(5):
            for chars in itertools.product("-019", repeat=size):
                text = "".join(chars)
                for other in ("0", "-1", "99", "-0100"):
                    with self.subTest(text=text, other=other):
                        if re.fullmatch("-?[0-9]+", text):
                            total = int(text) + int(other)
                            difference = int(text) - int(other)
                            self.assertEqual(add_signed(text, other), str(total))
                            self.assertEqual(add_signed_blocks(text, other, 2), str(total))
                            self.assertEqual(subtract_signed(text, other), str(difference))
                        else:
                            with self.assertRaises(ValueError):
                                add_signed(text, other)

    def test_random_against_brute_force(self):
        rng = random.Random(SEED)
        for _ in range(8000):
            a, b = random_number(rng, 12), random_number(rng, 12)
            self.assertEqual(add_signed(a, b), brute_add(a, b), (a, b))
        for _ in range(100):
            a, b = random_number(rng, 900), random_number(rng, 900)
            self.assertEqual(add_signed(a, b), brute_add(a, b), (a, b))


class Subtraction(unittest.TestCase):
    def test_examples(self):
        for a, b, expected in [
            ("5", "-3", "8"), ("-5", "3", "-8"), ("3", "5", "-2"),
            ("-3", "-5", "2"), ("7", "7", "0"), ("-7", "-7", "0"),
            ("0", "4", "-4"), ("4", "0", "4"), ("0", "-4", "4"),
        ]:
            with self.subTest(a=a, b=b):
                self.assertEqual(subtract_signed(a, b), expected)

    def test_bad_input(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                subtract_signed("1", bad)

    def test_random_against_brute_force(self):
        rng = random.Random(SEED + 1)
        for _ in range(4000):
            a, b = random_number(rng, 12), random_number(rng, 12)
            self.assertEqual(subtract_signed(a, b), str(int(a) - int(b)), (a, b))


class Blocks(unittest.TestCase):
    def test_inner_blocks_keep_their_zeros(self):
        self.assertEqual(add_signed_blocks("1000000000", "5"), "1000000005")
        self.assertEqual(add_signed_blocks("999999999", "1"), "1000000000")
        self.assertEqual(add_signed_blocks("1000000000", "-1"), "999999999")
        self.assertEqual(add_signed_blocks("-1000000000", "1000000000"), "0")

    def test_block_size_limits(self):
        for size in (-1, 0, 19, 2.5, 9.0, "9", None, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                add_signed_blocks("1", "2", size)
        self.assertEqual(add_signed_blocks("99", "1", 1), "100")
        # A borrow crosses two full blocks, and the top block disappears.
        self.assertEqual(add_signed_blocks("1" + "0" * 36, "-1", 18), "9" * 36)
        self.assertEqual(add_signed_blocks("9" * 18, "1", 18), "1" + "0" * 18)

    def test_bad_input(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                add_signed_blocks(bad, "1")

    def test_random_against_brute_force(self):
        rng = random.Random(SEED + 2)
        for _ in range(5000):
            a, b = random_number(rng, 40), random_number(rng, 40)
            size = rng.choice([1, 2, 3, 9, 18])
            self.assertEqual(
                add_signed_blocks(a, b, size), brute_add(a, b), (a, b, size)
            )


class ManyNumbers(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(sum_signed([]), "0")
        self.assertEqual(sum_signed(["-007"]), "-7")
        self.assertEqual(sum_signed(["-0", "0"]), "0")
        self.assertEqual(sum_signed(["10", "-3", "-7"]), "0")
        self.assertEqual(sum_signed(["99", "1", "-1000", ["5"]]), "-895")

    def test_signs_that_alternate_at_a_power_of_ten(self):
        power = "1" + "0" * 5000
        self.assertEqual(sum_signed([power] + ["-1", "1"] * 3000), power)

    def test_bad_input(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sum_signed(["1", bad])

    def test_random_against_brute_force(self):
        rng = random.Random(SEED + 3)
        for _ in range(1500):
            numbers = [random_number(rng, 15) for _ in range(rng.randint(0, 12))]
            expected = str(sum(int(number) for number in numbers))
            self.assertEqual(sum_signed(numbers), expected, numbers)


if __name__ == "__main__":
    unittest.main()
