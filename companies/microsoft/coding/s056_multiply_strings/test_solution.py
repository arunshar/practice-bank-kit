import random
import unittest

from solution import multiply_large, multiply_signed, multiply_strings


def add_strings(x, y):
    """Column addition of two digit strings."""
    width = max(len(x), len(y))
    x, y = x.zfill(width), y.zfill(width)
    digits, carry = [], 0
    for p, q in zip(reversed(x), reversed(y)):
        carry, digit = divmod(int(p) + int(q) + carry, 10)
        digits.append(str(digit))
    if carry:
        digits.append(str(carry))
    return "".join(reversed(digits)).lstrip("0") or "0"


def brute_force(a, b):
    """Shift the total by one place and add a once per unit of each digit."""
    total = "0"
    for ch in b:
        total += "0"
        for _ in range(int(ch)):
            total = add_strings(total, a)
    return total.lstrip("0") or "0"


def random_digits(rng, length, alphabet="0123456789"):
    return "".join(rng.choice(alphabet) for _ in range(length))


EXAMPLES = [
    ("2", "3", "6"),
    ("123", "456", "56088"),
    ("99", "99", "9801"),
    ("10", "10", "100"),
    ("0", "98765", "0"),
    ("007", "08", "56"),
]

EDGE_CASES = [
    ("0", "0", "0"),
    ("000", "00", "0"),
    ("000", "12", "0"),
    ("1", "1", "1"),
    ("9", "9", "81"),
    ("1", "90807060504030201", "90807060504030201"),
    ("1000000", "1000000", "1000000000000"),
    ("999999", "999999", "999998000001"),
    ("1000001", "1000001", "1000002000001"),
    ("4294967296", "4294967296", "18446744073709551616"),
    ("101", "1001", "101101"),
]

BAD_INPUTS = ["", " ", "-", "+1", "1.0", "1 2", " 12", "12\n", "1e3", "0x1f",
              "1_000", "\u0663", "\u00b2", "--1", "1-", None, 12, ["1"]]


class UnsignedTests(unittest.TestCase):
    functions = (multiply_strings, multiply_large)

    def check(self, a, b, expected):
        for function in self.functions:
            with self.subTest(function=function.__name__, a=a[:30], b=b[:30]):
                self.assertEqual(function(a, b), expected)
                self.assertEqual(function(b, a), expected)

    def test_examples(self):
        for case in EXAMPLES:
            self.check(*case)

    def test_edge_cases(self):
        for case in EDGE_CASES:
            self.check(*case)

    def test_bad_input_in_either_place(self):
        for function in self.functions:
            for bad in BAD_INPUTS + ["-1", "-0"]:
                for other in ("0", "7"):
                    with self.subTest(function=function.__name__, bad=bad):
                        with self.assertRaises(ValueError):
                            function(bad, other)
                        with self.assertRaises(ValueError):
                            function(other, bad)

    def test_every_small_pair(self):
        for x in range(120):
            for y in range(120):
                for function in self.functions:
                    self.assertEqual(function(str(x), str(y)), str(x * y))

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        for _ in range(300):
            alphabet = rng.choice(["0123456789", "09", "9", "01"])
            a = random_digits(rng, rng.randint(1, 25), alphabet)
            b = random_digits(rng, rng.randint(1, 25), alphabet)
            self.check(a, b, brute_force(a, b))

    def test_all_nines(self):
        # (10^n - 1)^2 is n-1 nines, an 8, n-1 zeros and a 1.
        for n in (1, 2, 5, 6, 7, 60, 191, 192, 193, 198, 199, 400, 1000):
            nines = "9" * n
            self.check(nines, nines, "9" * (n - 1) + "8" + "0" * (n - 1) + "1")

    def test_powers_of_ten(self):
        for m, n in ((5, 6), (6, 6), (200, 300), (900, 450)):
            self.check("1" + "0" * m, "1" + "0" * n, "1" + "0" * (m + n))


class LargeTests(unittest.TestCase):
    def test_zero_blocks_and_one_missing_group(self):
        # Long runs of zeros give empty halves and pieces. A length just under
        # twice the other one leaves the shorter number with no high half.
        for groups in (33, 34, 65, 66, 67):
            digits = 6 * groups
            sparse = "7" + "0" * (digits - 2) + "3"
            for other in (6 * (2 * groups - 1), 6 * 2 * groups, 6 * 5 * groups + 1):
                hole = "1" + "0" * (other - 1)
                nines = "9" * other
                for partner in (hole, nines):
                    self.assertEqual(multiply_large(partner, sparse),
                                     multiply_strings(partner, sparse))

    def test_agrees_with_base_on_many_shapes(self):
        rng = random.Random(4356)
        shapes = [(rng.randint(150, 900), rng.randint(150, 900))
                  for _ in range(25)]
        shapes += [(1500, 200), (200, 1500), (1200, 600), (1194, 600),
                   (1206, 600), (390, 198), (396, 198), (402, 204)]
        for m, n in shapes:
            for alphabet in ("0123456789", "09", "0000000000001"):
                a = random_digits(rng, m, alphabet)
                b = random_digits(rng, n, alphabet)
                with self.subTest(m=m, n=n, alphabet=alphabet):
                    self.assertEqual(multiply_large(a, b),
                                     multiply_strings(a, b))

    def test_agrees_with_python_integers(self):
        # Python limits str/int conversion to 4300 digits by default.
        rng = random.Random(77)
        for _ in range(20):
            a = random_digits(rng, rng.randint(1000, 2100))
            b = random_digits(rng, rng.randint(1000, 2100))
            self.assertEqual(multiply_large(a, b), str(int(a) * int(b)))

    def test_twenty_thousand_digits(self):
        n = 20000
        self.assertEqual(multiply_large("9" * n, "9" * n),
                         "9" * (n - 1) + "8" + "0" * (n - 1) + "1")

    def test_long_zero_and_short_partner(self):
        self.assertEqual(multiply_large("0" * 5000, "9" * 5000), "0")
        self.assertEqual(multiply_large("0" * 3000 + "12", "12"), "144")
        self.assertEqual(multiply_large("3" * 5000, "2"), "6" * 5000)


class SignedTests(unittest.TestCase):
    def test_long_signed_and_leading_zeros(self):
        # (10^n + 1)(10^n - 1) = 10^(2n) - 1
        for n in (1, 7, 250):
            left = "-00" + "1" + "0" * (n - 1) + "1"
            self.assertEqual(multiply_signed(left, "9" * n), "-" + "9" * (2 * n))
            self.assertEqual(multiply_signed(left, "-" + "9" * n), "9" * (2 * n))
        self.assertEqual(multiply_signed("-000", "-" + "9" * 300), "0")

    def test_sign_rules(self):
        for a, b, expected in [
            ("-2", "3", "-6"), ("2", "-3", "-6"), ("-2", "-3", "6"),
            ("2", "3", "6"), ("-0", "5", "0"), ("0", "-5", "0"),
            ("-0", "-0", "0"), ("-007", "08", "-56"),
            ("-123", "456", "-56088"),
        ]:
            with self.subTest(a=a, b=b):
                self.assertEqual(multiply_signed(a, b), expected)

    def test_every_small_signed_pair(self):
        for x in range(-25, 26):
            for y in range(-25, 26):
                self.assertEqual(multiply_signed(str(x), str(y)), str(x * y))

    def test_bad_input(self):
        for bad in BAD_INPUTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    multiply_signed(bad, "0")
                with self.assertRaises(ValueError):
                    multiply_signed("7", bad)


if __name__ == "__main__":
    unittest.main()
