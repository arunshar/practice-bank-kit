import random
import unittest

from solution import (
    MOD,
    max_xor_product,
    max_xor_product_no_loop,
    max_xor_product_up_to,
    smallest_best_x,
    solve_line,
)


def brute(a, b, count):
    """Try x = 0 .. count - 1. Return (true maximum, smallest x that reaches it)."""
    best, best_x = -1, -1
    for x in range(count):
        product = (a ^ x) * (b ^ x)
        if product > best:
            best, best_x = product, x
    return best, best_x


class Examples(unittest.TestCase):
    def check(self, a, b, n, x, expected):
        self.assertEqual(max_xor_product(a, b, n), expected)
        self.assertEqual(max_xor_product_no_loop(a, b, n), expected)
        self.assertEqual(max_xor_product_up_to(a, b, 2**n - 1), expected)
        self.assertEqual(smallest_best_x(a, b, n), x)

    def test_source_example(self):
        self.check(12, 5, 4, 2, 98)
        self.assertEqual(solve_line("12 5 4"), "98")

    def test_fixed_high_bits_differ(self):
        self.check(8, 1, 2, 2, 30)

    def test_no_free_bits(self):
        self.check(6, 7, 0, 0, 42)

    def test_equal_inputs(self):
        self.check(0, 0, 3, 7, 49)

    def test_product_above_modulus(self):
        # 65535 * 65535 = 4294836225, which is 294836197 modulo MOD.
        self.check(0, 0, 16, 65535, 294836197)

    def test_bounded_example(self):
        # x = 0, 1, 2 give 0, 5, 12 while x = 3 would give 21.
        self.assertEqual(max_xor_product_up_to(0, 4, 2), 12)
        self.assertEqual(max_xor_product_up_to(0, 4, 3), 21)


class Edges(unittest.TestCase):
    def test_zero_product(self):
        for f in (max_xor_product, max_xor_product_no_loop, max_xor_product_up_to):
            self.assertEqual(f(0, 9, 0), 0)

    def test_one_free_bit_is_a_tie(self):
        self.assertEqual(max_xor_product(1, 0, 1), 0)
        self.assertEqual(smallest_best_x(1, 0, 1), 0)
        self.assertEqual(smallest_best_x(0, 1, 1), 0)

    def test_tie_returns_smaller_x(self):
        # x = 2 and x = 11 give the factors 14 and 7 in opposite orders.
        for a, b in ((12, 5), (5, 12)):
            self.assertEqual(smallest_best_x(a, b, 4), brute(a, b, 16)[1])

    def test_largest_limits(self):
        top = 2**50 - 1
        half = 2**49
        cases = [
            (top, 0, half * (half - 1)),
            (0, top, half * (half - 1)),
            (top, top, top * top),
            (0, 0, top * top),
        ]
        for a, b, product in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(max_xor_product(a, b, 50), product % MOD)
                self.assertEqual(max_xor_product_no_loop(a, b, 50), product % MOD)
                self.assertEqual(max_xor_product_up_to(a, b, top), product % MOD)

    def test_n_wider_than_inputs(self):
        self.assertEqual(max_xor_product(1, 2, 10), brute(1, 2, 1024)[0] % MOD)

    def test_limit_zero(self):
        self.assertEqual(max_xor_product_up_to(6, 7, 0), 42)

    def test_long_inputs_do_not_recurse(self):
        self.assertEqual(max_xor_product(0, 0, 3000), pow(2**3000 - 1, 2, MOD))


class Validation(unittest.TestCase):
    def test_bad_numbers(self):
        functions = (max_xor_product, max_xor_product_no_loop,
                     max_xor_product_up_to, smallest_best_x)
        bad = [(-1, 0, 1), (0, -1, 1), (0, 0, -1), (True, 0, 1), (0, 1.0, 1), (0, 0, "1")]
        for f in functions:
            for args in bad:
                with self.subTest(f=f.__name__, args=args):
                    with self.assertRaises(ValueError):
                        f(*args)

    def test_bad_lines(self):
        for line in ("", "1 2", "1 2 3 4", "-1 2 3", "1 2 x", "1 2 \u0663", "1 2 \u00b2"):
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    solve_line(line)

    def test_spaces_and_newline(self):
        self.assertEqual(solve_line("  12  5 4\n"), "98")


class AgainstBruteForce(unittest.TestCase):
    def test_every_small_case(self):
        for n in range(5):
            for a in range(32):
                for b in range(32):
                    best, x = brute(a, b, 2**n)
                    self.assertEqual(max_xor_product(a, b, n), best % MOD)
                    self.assertEqual(max_xor_product_no_loop(a, b, n), best % MOD)
                    self.assertEqual(smallest_best_x(a, b, n), x)

    def test_every_small_limit(self):
        for a in range(16):
            for b in range(16):
                for limit in range(35):
                    best, _ = brute(a, b, limit + 1)
                    self.assertEqual(max_xor_product_up_to(a, b, limit), best % MOD)

    def test_true_maximum_beats_larger_remainder(self):
        # x = 65535 has the largest product, but a smaller x has a larger remainder.
        products = [x * x for x in range(2**16)]
        self.assertLess(max(products) % MOD, max(p % MOD for p in products))
        self.assertEqual(max_xor_product(0, 0, 16), max(products) % MOD)

    def test_no_one_or_two_bit_change_helps_at_full_width(self):
        rng = random.Random(84)
        for n in (47, 49, 50):
            for shared in (False, True):
                a = rng.getrandbits(50)
                b = a ^ rng.getrandbits(n) if shared else rng.getrandbits(50)
                x = smallest_best_x(a, b, n)
                self.assertLess(x, 2**n)
                best = (a ^ x) * (b ^ x)
                for i in range(n):
                    for j in range(i, n):
                        y = x ^ (1 << i) ^ (1 << j if j != i else 0)
                        self.assertLessEqual((a ^ y) * (b ^ y), best)

    def test_random_large_values(self):
        rng = random.Random(81)
        for _ in range(500):
            n = rng.randint(0, 9)
            a = rng.getrandbits(50)
            # Half of the cases share their fixed high bits.
            b = a ^ rng.getrandbits(n) if n and rng.random() < 0.5 else rng.getrandbits(50)
            best, x = brute(a, b, 2**n)
            self.assertEqual(max_xor_product(a, b, n), best % MOD)
            self.assertEqual(max_xor_product_no_loop(a, b, n), best % MOD)
            self.assertEqual(smallest_best_x(a, b, n), x)

    def test_random_full_width_agreement(self):
        rng = random.Random(82)
        for _ in range(2000):
            a, b, n = rng.getrandbits(50), rng.getrandbits(50), rng.randint(0, 50)
            expected = max_xor_product(a, b, n)
            self.assertEqual(max_xor_product_no_loop(a, b, n), expected)
            self.assertEqual(max_xor_product_up_to(a, b, 2**n - 1), expected)

    def test_random_limits(self):
        rng = random.Random(83)
        for _ in range(1500):
            width = rng.choice((4, 8, 50))
            a, b = rng.getrandbits(width), rng.getrandbits(width)
            limit = rng.randint(0, 200)
            best, _ = brute(a, b, limit + 1)
            self.assertEqual(max_xor_product_up_to(a, b, limit), best % MOD)


if __name__ == "__main__":
    unittest.main()
