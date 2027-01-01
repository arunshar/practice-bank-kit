"""Tests for b068. Run with: practicebank test b068 --target solution"""

import random
import unittest
from functools import lru_cache
from itertools import combinations

from solution import (
    count_below,
    largest_at_most,
    largest_below,
    largest_below_limited,
    largest_below_second_way,
    largest_below_signed,
    largest_below_text,
    smallest_above,
)

ALL_SETS = [
    list(chosen) for size in range(11) for chosen in combinations(range(10), size)
]


@lru_cache(maxsize=None)
def digits_in(number):
    """Return the set of digits that a non-negative number uses."""
    return frozenset(int(char) for char in str(number))


def is_valid(number, digits):
    """Tell whether a non-negative number uses only the given digits."""
    return digits_in(number).issubset(digits)


def fits_pool(number, pool):
    """Tell whether the pool has enough copies of every digit of number."""
    need = str(number)
    return all(pool.count(int(char)) >= need.count(char) for char in need)


def brute_below(n, digits):
    for number in range(n - 1, -1, -1):
        if is_valid(number, digits):
            return number
    return -1


def random_case(rng, limit):
    """Pick a digit set, and an n that often uses mostly allowed digits."""
    digits = rng.sample(range(10), rng.randint(1, 5))
    if rng.random() < 0.5:
        return rng.randrange(limit), digits
    chars = [str(rng.choice(digits)) for _ in range(rng.randint(1, len(str(limit)) - 1))]
    if rng.random() < 0.5:
        chars[rng.randrange(len(chars))] = str(rng.randrange(10))
    return int("".join(chars)), digits


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(largest_below(23415, [2, 4, 9]), 22999)

    def test_bank_examples(self):
        cases = [
            (2212, [2, 4, 9], 999),
            (4429, [2, 4, 9], 4424),
            (4422, [2, 4, 9], 4299),
            (999, [9], 99),
            (100, [0, 1], 11),
            (1000, [0], 0),
            (7, [7], -1),
            (3, [5, 8], -1),
        ]
        for n, digits, expected in cases:
            with self.subTest(n=n, digits=digits):
                self.assertEqual(largest_below(n, digits), expected)

    def test_zero_bound_has_no_answer(self):
        self.assertEqual(largest_below(0, [0, 1, 2]), -1)

    def test_zero_is_an_answer_only_when_allowed(self):
        self.assertEqual(largest_below(1, [0]), 0)
        self.assertEqual(largest_below(1, [1]), -1)

    def test_no_leading_zero(self):
        self.assertEqual(largest_below(10, [0, 5]), 5)
        self.assertEqual(largest_below(200, [0, 2]), 22)

    def test_empty_digit_set(self):
        self.assertEqual(largest_below(50, []), -1)

    def test_order_and_repeats_do_not_matter(self):
        self.assertEqual(largest_below(23415, [9, 2, 4, 2, 9]), 22999)
        self.assertEqual(largest_below(23415, {9, 4, 2}), 22999)

    def test_all_digits_gives_n_minus_one(self):
        for n in (1, 10, 100, 1001, 98760):
            self.assertEqual(largest_below(n, range(10)), n - 1)

    def test_drop_position_with_zero_and_ties(self):
        cases = [
            (4022, [2, 4], 2444),  # The 0 is not allowed and has nothing below it.
            (2000, [0, 2], 222),  # The only smaller first digit would be a leading zero.
            (2001, [0, 2], 2000),
            (10**12, [0, 9], 10**12 - 1),
            (5050, [0, 5], 5005),
        ]
        for n, digits, expected in cases:
            with self.subTest(n=n, digits=digits):
                self.assertEqual(largest_below(n, digits), expected)

    def test_bad_digits(self):
        for bad in (-1, 10, "2", 2.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below(100, [1, bad])

    def test_bad_bound(self):
        for bad in (-1, "12", 1.5, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below(bad, [1])

    def test_every_digit_set_on_small_bounds(self):
        for digits in ALL_SETS:
            allowed = set(digits)
            expected = -1  # The largest valid number seen below n.
            for n in range(125):
                self.assertEqual(largest_below(n, digits), expected, (n, digits))
                if is_valid(n, allowed):
                    expected = n

    def test_random_against_brute_force(self):
        rng = random.Random(68)
        for _ in range(1500):
            n, digits = random_case(rng, 10000)
            self.assertEqual(largest_below(n, digits), brute_below(n, digits), (n, digits))


class DigitString(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_below_text("23415", [2, 4, 9]), "22999")
        self.assertEqual(largest_below_text("1000", [0]), "0")
        self.assertIsNone(largest_below_text("7", [7]))
        self.assertIsNone(largest_below_text("0", [0]))
        self.assertIsNone(largest_below_text("12", []))

    def test_long_inputs(self):
        size = 200_000
        self.assertEqual(largest_below_text("9" * size, [9]), "9" * (size - 1))
        self.assertEqual(
            largest_below_text("2" * size, [1, 2]), "2" * (size - 1) + "1"
        )
        self.assertEqual(
            largest_below_text("3" + "2" * (size - 1) + "1", [2, 3, 8]),
            "2" + "8" * size,
        )

    def test_bad_text(self):
        for bad in ("", "-5", "1 2", "007", "00", "\u0663", "1\uff12", "\u00b2", "1.5", "7\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below_text(bad, [1])


class SecondWay(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("23415", [2, 4, 9], "22999"),  # source example
            ("4429", [2, 4, 9], "4424"),
            ("4422", [2, 4, 9], "4299"),
            ("2212", [2, 4, 9], "999"),
            ("999", [9], "99"),
            ("100", [0, 1], "11"),
            ("1000", [0], "0"),
            ("1", [0], "0"),
            ("2001", [0, 2], "2000"),
            ("7", [7], None),
            ("0", [0], None),
            ("12", [], None),
        ]
        for bound, digits, expected in cases:
            with self.subTest(bound=bound, digits=digits):
                self.assertEqual(largest_below_second_way(bound, digits), expected)

    def test_every_set_of_up_to_three_digits_on_small_bounds(self):
        for digits in ALL_SETS[:176]:  # 1 + 10 + 45 + 120 sets
            self.assertLessEqual(len(digits), 3)
            allowed = set(digits)
            expected = None  # The largest valid number seen below n.
            for n in range(105):
                self.assertEqual(largest_below_second_way(str(n), digits), expected, (n, digits))
                if is_valid(n, allowed):
                    expected = str(n)

    def test_random_against_brute_force(self):
        rng = random.Random(685)
        for _ in range(400):
            n, digits = random_case(rng, 10000)
            answer = brute_below(n, digits)
            expected = None if answer < 0 else str(answer)
            self.assertEqual(largest_below_second_way(str(n), digits), expected, (n, digits))

    def test_both_ways_agree_on_long_bounds(self):
        rng = random.Random(686)
        for _ in range(300):
            digits = rng.sample(range(10), rng.randint(1, 4))
            tail = "".join(str(rng.choice(digits)) for _ in range(40))
            bound = str(rng.randint(1, 9)) + tail
            self.assertEqual(
                largest_below_second_way(bound, digits), largest_below_text(bound, digits)
            )
        size = 50_000
        self.assertEqual(largest_below_second_way("2" * size, [1, 2]), "2" * (size - 1) + "1")
        self.assertEqual(largest_below_second_way("9" * size, [9]), "9" * (size - 1))

    def test_errors(self):
        for bad in ("", "-5", "007", "1\uff12", "\u00b2", "1.5"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below_second_way(bad, [1])
        with self.assertRaises(ValueError):
            largest_below_second_way("12", [1, 10])


class AtMost(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_at_most(2249, [2, 4, 9]), 2249)
        self.assertEqual(largest_at_most(23415, [2, 4, 9]), 22999)
        self.assertEqual(largest_at_most(0, [0]), 0)
        self.assertEqual(largest_at_most(0, [1]), -1)

    def test_random(self):
        rng = random.Random(681)
        for _ in range(400):
            n, digits = random_case(rng, 10000)
            self.assertEqual(largest_at_most(n, digits), brute_below(n + 1, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            largest_at_most(-1, [1])
        with self.assertRaises(ValueError):
            largest_at_most(5, [-5])


class SmallestAbove(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_above(23415, [2, 4, 9]), 24222)
        self.assertEqual(smallest_above(999, [2, 4, 9]), 2222)
        self.assertEqual(smallest_above(99, [0, 5]), 500)
        self.assertEqual(smallest_above(0, [0, 3]), 3)
        self.assertEqual(smallest_above(5, [0]), -1)
        self.assertEqual(smallest_above(5, []), -1)

    def test_every_digit_set_on_small_bounds(self):
        # Any nonzero digit d gives the valid number ddd, which is above 105.
        for digits in ALL_SETS:
            if not any(digits):
                continue
            allowed = set(digits)
            valid = [m for m in range(1000) if is_valid(m, allowed)]
            position = 0
            for n in range(105):
                while valid[position] <= n:
                    position += 1
                self.assertEqual(smallest_above(n, digits), valid[position], (n, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            smallest_above(-1, [1])
        with self.assertRaises(ValueError):
            smallest_above(1, [10])


class LimitedDigits(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_below_limited(23415, [2, 4, 9]), 942)
        self.assertEqual(largest_below_limited(23415, [9, 9, 4, 2, 2]), 22994)
        self.assertEqual(largest_below_limited(222, [2, 2, 1, 0]), 221)
        self.assertEqual(largest_below_limited(221, [2, 2, 1, 0]), 220)
        self.assertEqual(largest_below_limited(220, [2, 2, 1, 0]), 212)

    def test_edges(self):
        self.assertEqual(largest_below_limited(5, []), -1)
        self.assertEqual(largest_below_limited(0, [0, 1]), -1)
        self.assertEqual(largest_below_limited(5, [7]), -1)
        self.assertEqual(largest_below_limited(50, [0]), 0)
        self.assertEqual(largest_below_limited(100, [0, 0, 0]), 0)

    def test_random(self):
        rng = random.Random(682)
        for _ in range(300):
            pool = [rng.randrange(10) for _ in range(rng.randint(0, 6))]
            n = rng.randrange(3000)
            if pool and rng.random() < 0.5:
                n = int("".join(map(str, rng.sample(pool, min(len(pool), 4)))))
            expected = next(
                (m for m in range(n - 1, -1, -1) if fits_pool(m, pool)), -1
            )
            self.assertEqual(largest_below_limited(n, pool), expected, (n, pool))

    def test_errors(self):
        with self.assertRaises(ValueError):
            largest_below_limited(-1, [1])
        with self.assertRaises(ValueError):
            largest_below_limited(3, [-1])


class Signed(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_below_signed(23415, [2, 4, 9]), 22999)
        self.assertEqual(largest_below_signed(-23415, [2, 4, 9]), -24222)
        self.assertEqual(largest_below_signed(2, [2, 4, 9]), -2)
        self.assertEqual(largest_below_signed(1, [1]), -1)
        self.assertEqual(largest_below_signed(0, [0, 6]), -6)
        self.assertEqual(largest_below_signed(1, [0, 6]), 0)
        self.assertIsNone(largest_below_signed(0, [0]))
        self.assertIsNone(largest_below_signed(9, []))

    def test_random(self):
        rng = random.Random(683)
        for _ in range(500):
            digits = rng.sample(range(10), rng.randint(1, 4))
            n = rng.randint(-300, 300)
            # Any nonzero digit d gives -dddd, so the scan can stop at -10000.
            expected = next(
                (m for m in range(n - 1, -10000, -1) if is_valid(abs(m), digits)),
                None,
            )
            self.assertEqual(largest_below_signed(n, digits), expected, (n, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            largest_below_signed("5", [1])
        with self.assertRaises(ValueError):
            largest_below_signed(-5, [11])


class CountBelow(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_below(100, [2, 4, 9]), 12)
        self.assertEqual(count_below(10, [0, 1]), 2)
        self.assertEqual(count_below(0, [0, 1]), 0)
        self.assertEqual(count_below(500, []), 0)
        self.assertEqual(count_below(12345, range(10)), 12345)
        self.assertEqual(count_below(1000, [0]), 1)
        self.assertEqual(count_below(1112, [1]), 4)

    def test_long_bound(self):
        # Digits 0 and 1 write the binary numbers, so the count is the binary value.
        text = "1101" * 1000
        self.assertEqual(count_below(int(text), [0, 1]), int(text, 2))

    def test_every_digit_set_on_small_bounds(self):
        for digits in ALL_SETS:
            allowed = set(digits)
            seen = 0
            for n in range(125):
                self.assertEqual(count_below(n, digits), seen, (n, digits))
                seen += is_valid(n, allowed)

    def test_random(self):
        rng = random.Random(684)
        for _ in range(150):
            n, digits = random_case(rng, 10000)
            expected = sum(is_valid(m, digits) for m in range(n))
            self.assertEqual(count_below(n, digits), expected, (n, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            count_below(-1, [1])
        with self.assertRaises(ValueError):
            count_below(1, [-1])


class ReviewTests(unittest.TestCase):
    def test_every_function_agrees_with_the_sorted_list_of_valid_numbers(self):
        # One sorted list of valid numbers fixes the answer of five functions at once.
        for digits in ([0, 9], [0, 1, 9], [1], [8, 9], [0]):
            valid = [m for m in range(100_000) if is_valid(m, digits)]
            for n in (0, 1, 9, 10, 11, 90, 91, 99, 100, 101, 109, 900, 909, 990, 1000, 9009, 9999):
                below = [m for m in valid if m < n]
                above = [m for m in valid if m > n]
                with self.subTest(n=n, digits=digits):
                    self.assertEqual(largest_below(n, digits), below[-1] if below else -1)
                    self.assertEqual(count_below(n, digits), len(below))
                    self.assertEqual(smallest_above(n, digits), above[0] if above else -1)
                    at_most = n if n in valid else largest_below(n, digits)
                    self.assertEqual(largest_at_most(n, digits), at_most)

    def test_the_only_drop_is_far_from_the_digit_that_ends_the_match(self):
        # The match runs over 60,000 copied digits, and only the second digit could go lower.
        middle = "2" * 60_000
        for solve in (largest_below_text, largest_below_second_way):
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve("94" + middle + "1", [2, 4, 9]), "92" + "9" * 60_001)
                self.assertEqual(solve("20" + "0" * 60_000, [0, 2]), "2" * 60_001)
        # A tile that is missing ends the match too, so the drop happens at the first digit.
        self.assertEqual(largest_below_limited(4411, [4, 3, 1, 1]), 4311)
        self.assertEqual(largest_below_limited(4011, [4, 0, 1, 3]), 3410)


if __name__ == "__main__":
    unittest.main()
