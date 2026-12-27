import math
import random
import unittest
from fractions import Fraction

from solution import (
    negate_int32,
    power_baseline,
    power_int32,
    power_iterative,
    power_recursive,
)

LOW32 = -2147483648
HIGH32 = 2147483647
LOW64 = -9223372036854775808
HIGH64 = 9223372036854775807

ALL = (power_baseline, power_recursive, power_iterative, power_int32)
FAST = (power_recursive, power_iterative, power_int32)
FAST64 = (power_recursive, power_iterative)


def brute_power(x, n):
    """Exact answer as a fraction, one factor at a time."""
    factor = Fraction(x) if n >= 0 else 1 / Fraction(x)
    result = Fraction(1)
    for _ in range(abs(n)):
        result *= factor
    return result


def allowed_error(n):
    """Relative error limit: at most 2|n| roundings, each at most 2**-53."""
    return 1.01 * 2 * abs(n) * 2.0**-53


class PowerCase(unittest.TestCase):
    def check_all(self, functions, x, n, expected):
        for f in functions:
            with self.subTest(f=f.__name__, x=x, n=n):
                got = f(x, n)
                self.assertIsInstance(got, float)
                self.assertEqual(got, expected)

    def check_raises(self, functions, x, n):
        for f in functions:
            with self.subTest(f=f.__name__, x=x, n=n):
                with self.assertRaises(ValueError):
                    f(x, n)


class TestExamples(PowerCase):
    def test_examples(self):
        for x, n, expected in (
            (2.0, 10, 1024.0),
            (2.0, -2, 0.25),
            (-2.0, 3, -8.0),
            (-2.0, -3, -0.125),
            (7.5, 0, 1.0),
            (0.0, 5, 0.0),
            (0.0, 0, 1.0),
        ):
            self.check_all(ALL, x, n, expected)

    def test_example_zero_base_negative_exponent(self):
        self.check_raises(ALL, 0.0, -1)

    def test_example_minimum_exponent(self):
        self.check_all(FAST, -1.0, LOW32, 1.0)

    def test_variant_examples(self):
        self.assertEqual(negate_int32(5), -5)
        self.assertEqual(negate_int32(LOW32), LOW32)
        self.check_raises((power_int32,), 2.0, HIGH32 + 1)


class TestBoundaries(PowerCase):
    def test_small_exponents_exactly(self):
        for n in range(-20, 21):
            self.check_all(ALL, 2.0, n, math.ldexp(1.0, n))
            self.check_all(ALL, -2.0, n, math.ldexp(-1.0 if n % 2 else 1.0, n))

    def test_zero_exponent(self):
        for x in (0.0, -0.0, 1.0, -3.5, 1e308, 5e-324, 0, 9):
            self.check_all(ALL, x, 0, 1.0)

    def test_zero_base(self):
        for x in (0.0, -0.0, 0):
            for n in (1, 2, 3, 100):
                self.check_all(ALL, x, n, 0.0)
            for n in (-1, -2, -7):
                self.check_raises(ALL, x, n)
            self.check_raises(FAST, x, LOW32)

    def test_integer_base_gives_float(self):
        self.check_all(ALL, 3, 4, 81.0)
        self.check_all(ALL, 4, -1, 0.25)

    def test_ends_of_32_bits(self):
        self.check_all(FAST, 1.0, LOW32, 1.0)
        self.check_all(FAST, -1.0, LOW32 + 1, -1.0)
        self.check_all(FAST, -1.0, HIGH32, -1.0)
        self.check_all(FAST, -1.0, HIGH32 - 1, 1.0)
        self.check_all(FAST, 2.0, LOW32, 0.0)
        self.check_all(FAST, 0.5, LOW32, math.inf)
        self.check_all(FAST, 2.0, HIGH32, math.inf)

    def test_value_at_ends_of_32_bits(self):
        # The base is close to 1, so the result is neither 0 nor infinite.
        x = 1.0 + 2.0**-31
        for n in (LOW32, LOW32 + 1, HIGH32 - 1, HIGH32):
            expected = math.exp(n * math.log1p(2.0**-31))
            for f in FAST:
                with self.subTest(f=f.__name__, n=n):
                    limit = allowed_error(n) + 1e-14
                    self.assertTrue(math.isclose(f(x, n), expected, rel_tol=limit))

    def test_ends_of_64_bits(self):
        self.check_all(FAST64, -1.0, LOW64, 1.0)
        self.check_all(FAST64, -1.0, LOW64 + 1, -1.0)
        self.check_all(FAST64, -1.0, HIGH64, -1.0)
        self.check_all(FAST64, 2.0, LOW64, 0.0)
        self.check_all(FAST64, 0.5, LOW64, math.inf)

    def test_float_range(self):
        self.check_all(ALL, 2.0, 1023, 2.0**1023)
        self.check_all(ALL, 2.0, 1024, math.inf)
        self.check_all(ALL, -2.0, 1025, -math.inf)
        # The smallest positive float is a correct answer here, not 0.0.
        self.check_all(ALL, 2.0, -1074, 5e-324)
        self.check_all(ALL, 2.0, -1076, 0.0)

    def test_invalid_input(self):
        for n in (2.0, 0.5, "2", None, True, False):
            self.check_raises(ALL, 2.0, n)
        for x in (math.inf, -math.inf, math.nan, "2", None, True, 10**400, 1j):
            self.check_raises(ALL, x, 2)
            self.check_raises(ALL, x, 0)


class TestInt32(PowerCase):
    def test_negate(self):
        for value in (0, 1, -1, 77, -77, HIGH32, LOW32 + 1):
            self.assertEqual(negate_int32(value), -value)
        self.assertEqual(negate_int32(LOW32), LOW32)

    def test_negate_rejects(self):
        for value in (HIGH32 + 1, LOW32 - 1, 1.0, None, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                negate_int32(value)

    def test_exponent_range(self):
        for n in (HIGH32 + 1, LOW32 - 1, LOW64, HIGH64):
            self.check_raises((power_int32,), 1.0, n)


class TestRandom(PowerCase):
    def test_against_exact_fractions(self):
        rng = random.Random(27)
        for _ in range(1500):
            n = rng.randint(-60, 60)
            x = rng.choice((-1, 1)) * rng.uniform(0.05, 20.0)
            exact = brute_power(x, n)
            for f in ALL:
                error = abs(Fraction(f(x, n)) / exact - 1)
                self.assertLessEqual(error, allowed_error(n), (f.__name__, x, n))

    def test_exact_integer_powers(self):
        # These results fit in 53 bits, so no rounding is allowed.
        rng = random.Random(50)
        for _ in range(500):
            x, n = rng.randint(-9, 9), rng.randint(0, 16)
            self.check_all(ALL, x, n, float(brute_power(x, n)))


class Checked32(int):
    """An int that fails when any arithmetic result leaves the 32-bit range."""

    @classmethod
    def make(cls, value):
        if not LOW32 <= value <= HIGH32:
            raise AssertionError(f"{value} does not fit in 32 bits")
        return cls(value)

    def __add__(self, other):
        return self.make(int(self) + int(other))

    def __sub__(self, other):
        return self.make(int(self) - int(other))

    def __floordiv__(self, other):
        return self.make(int(self) // int(other))

    def __mod__(self, other):
        return self.make(int(self) % int(other))

    def __neg__(self):
        return self.make(-int(self))

    def __abs__(self):
        return self.make(abs(int(self)))


class TestAdversarial(PowerCase):
    def test_int32_loop_never_leaves_the_range(self):
        with self.assertRaises(AssertionError):
            power_iterative(-1.0, Checked32(LOW32))  # this one negates n
        for n in (LOW32, LOW32 + 1, -3, -1, 0, 1, 3, HIGH32 - 1, HIGH32):
            with self.subTest(n=n):
                expected = -1.0 if n % 2 else 1.0
                self.assertEqual(power_int32(-1.0, Checked32(n)), expected)

    def test_extreme_bases(self):
        tiny, huge = 5e-324, 1.7976931348623157e308
        self.check_all(ALL, tiny, 1, tiny)
        self.check_all(ALL, -tiny, 2, 0.0)
        self.check_all(ALL, -tiny, -3, -math.inf)
        self.check_all(ALL, huge, 1, huge)
        self.check_all(ALL, -huge, 3, -math.inf)
        self.check_all(ALL, huge, -1, 1.0 / huge)
        self.check_all(ALL, huge, -2, 0.0)

    def test_powers_of_a_half_near_the_smallest_float(self):
        for n in range(1015, 1076):
            sign = -1.0 if n % 2 else 1.0
            self.check_all(ALL, 0.5, n, math.ldexp(1.0, -n))
            self.check_all(ALL, -0.5, n, math.ldexp(sign, -n))


if __name__ == "__main__":
    unittest.main()
