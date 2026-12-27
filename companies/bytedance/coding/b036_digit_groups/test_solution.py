"""Tests for b036. They import only from the module `solution`."""

import itertools
import random
import unittest

from solution import (
    DigitGroupStream,
    digit_group_rounds,
    digit_group_sum,
    digit_group_sum_any_k,
    digit_group_sum_in_place,
)

# (digits, k, every string from the input to the answer), all worked out by hand.
TRACES = [
    ("1234567", 3, ["1234567", "6157", "127"]),
    ("00000", 2, ["00000", "000", "00"]),
    ("999", 2, ["999", "189", "99"]),
    ("9999", 2, ["9999", "1818", "99"]),
    ("100", 2, ["100", "10"]),
    ("42", 2, ["42"]),
    ("007", 3, ["007"]),
    ("", 3, [""]),
]

BAD_STRINGS = ["12a4", "-123", "1 23", "12.5", "\u0663\u0664\u0665", "1\u00b22", "12\n"]


def brute_force(digits, k):
    """Peel one group at a time and add digits by hand, with repeated string copies."""
    current = digits
    while len(current) > k:
        rest, built = current, ""
        while rest != "":
            group, rest = rest[:k], rest[k:]
            total = 0
            for ch in group:
                total += "0123456789".index(ch)
            built = built + str(total)
        current = built
    return current


def random_digits(rng, length):
    """Mix plain random digits with zeros, large digits and carry-heavy patterns."""
    alphabet = rng.choice(["0123456789", "0", "9", "09", "0001", "789", "19", "5"])
    return "".join(rng.choice(alphabet) for _ in range(length))


def run_in_place(digits, k):
    buffer = list(digits)
    length = digit_group_sum_in_place(buffer, k)
    return "".join(buffer[:length])


def run_stream(digits, k):
    stream = DigitGroupStream(k)
    for ch in digits:
        stream.push(ch)
    return stream.result()


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for digits, k, trace in TRACES:
            with self.subTest(digits=digits, k=k):
                self.assertEqual(digit_group_sum(digits, k), trace[-1])

    def test_length_equal_to_k_is_returned_unchanged(self):
        self.assertEqual(digit_group_sum("99", 2), "99")
        self.assertEqual(digit_group_sum("98765", 5), "98765")

    def test_length_one_more_than_k_runs_a_round(self):
        self.assertEqual(digit_group_sum("987654", 5), "354")

    def test_k_far_larger_than_the_string(self):
        self.assertEqual(digit_group_sum("0123", 10**12), "0123")

    def test_unchanged_length_is_not_a_stop(self):
        # The first round gives 189, which has the same length as the input.
        self.assertEqual(digit_group_sum("999", 2), "99")

    def test_leading_zeros_survive(self):
        self.assertEqual(digit_group_sum("0000001", 3), "001")

    def test_three_digit_group_sum(self):
        # 12 nines sum to 108, and the last digit forms its own group.
        self.assertEqual(digit_group_sum("9" * 12 + "5", 12), "1085")

    def test_invalid_k(self):
        for k in (1, 0, -1, -3, 2.0, "2", None):
            for digits in ("12345", "1", ""):
                with self.subTest(k=k, digits=digits):
                    with self.assertRaises(ValueError):
                        digit_group_sum(digits, k)

    def test_invalid_characters(self):
        for digits in BAD_STRINGS:
            for k in (2, 50):  # 50 checks that a short input is validated too
                with self.subTest(digits=digits, k=k):
                    with self.assertRaises(ValueError):
                        digit_group_sum(digits, k)

    def test_exhaustive_short_strings(self):
        for length in range(0, 6):
            for chars in itertools.product("0189", repeat=length):
                digits = "".join(chars)
                for k in range(2, 7):
                    self.assertEqual(digit_group_sum(digits, k), brute_force(digits, k))

    def test_random_against_brute_force(self):
        rng = random.Random(36)
        for _ in range(3000):
            digits = random_digits(rng, rng.randint(0, 80))
            k = rng.randint(2, 15)
            self.assertEqual(
                digit_group_sum(digits, k), brute_force(digits, k), (digits, k)
            )

    def test_large_input(self):
        rng = random.Random(7)
        digits = "".join(rng.choice("0123456789") for _ in range(200_000))
        for k in (2, 3, 1000):
            answer = digit_group_sum(digits, k)
            self.assertLessEqual(len(answer), k)
            # A round keeps the digit sum modulo 9.
            self.assertEqual(sum(map(int, answer)) % 9, sum(map(int, digits)) % 9)


class Rounds(unittest.TestCase):
    def test_examples(self):
        for digits, k, trace in TRACES:
            with self.subTest(digits=digits, k=k):
                self.assertEqual(digit_group_rounds(digits, k), trace)

    def test_shrink_rates_from_the_write_up(self):
        rng = random.Random(11)
        for _ in range(1500):
            digits = random_digits(rng, rng.randint(0, 300))
            k = rng.choice([2, 2, 2, 3, 4, 5, 11, 12])
            sizes = [len(text) for text in digit_group_rounds(digits, k)]
            if k == 2:
                for first, third in zip(sizes, sizes[2:]):
                    self.assertLessEqual(3 * third, 2 * first + 3)
            else:
                for first, second in zip(sizes, sizes[1:]):
                    self.assertLess(6 * second, 5 * first)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            digit_group_rounds("123", 1)
        with self.assertRaises(ValueError):
            digit_group_rounds("12x", 2)


class InPlace(unittest.TestCase):
    def test_examples(self):
        for digits, k, trace in TRACES:
            with self.subTest(digits=digits, k=k):
                self.assertEqual(run_in_place(digits, k), trace[-1])

    def test_buffer_keeps_its_size(self):
        buffer = list("1234567")
        self.assertEqual(digit_group_sum_in_place(buffer, 3), 3)
        self.assertEqual(len(buffer), 7)

    def test_random_against_brute_force(self):
        rng = random.Random(360)
        for _ in range(1500):
            digits = random_digits(rng, rng.randint(0, 60))
            k = rng.randint(2, 14)
            self.assertEqual(run_in_place(digits, k), brute_force(digits, k), (digits, k))

    def test_invalid_input(self):
        for buffer, k in ((list("123"), 1), (list("123"), -2), (["1", "x"], 2),
                          (["12", "3"], 2), (["", "3"], 2)):
            with self.subTest(buffer=buffer, k=k):
                with self.assertRaises(ValueError):
                    digit_group_sum_in_place(buffer, k)


class AnyK(unittest.TestCase):
    def test_k_equal_to_one(self):
        self.assertEqual(digit_group_sum_any_k("", 1), "")
        self.assertEqual(digit_group_sum_any_k("7", 1), "7")
        self.assertIsNone(digit_group_sum_any_k("10", 1))
        self.assertIsNone(digit_group_sum_any_k("00", 1))

    def test_larger_k_matches_the_examples(self):
        for digits, k, trace in TRACES:
            with self.subTest(digits=digits, k=k):
                self.assertEqual(digit_group_sum_any_k(digits, k), trace[-1])

    def test_invalid_input(self):
        # True equals 1 in Python, but it is not a group size.
        for digits, k in (("12", 0), ("12", -1), ("", 0), ("1x", 1), ("x", 1),
                          ("10", True), ("7", True), ("7", False)):
            with self.subTest(digits=digits, k=k):
                with self.assertRaises(ValueError):
                    digit_group_sum_any_k(digits, k)


class LengthBoundaries(unittest.TestCase):
    def test_all_methods_agree_around_multiples_of_k(self):
        # All nines give the widest sums, and k = 12 is the first k with a three-digit sum.
        for k in range(2, 14):
            for length in (k - 1, k, k + 1, 2 * k - 1, 2 * k, 2 * k + 1, k * k, k * k + 1):
                for pattern in ("9", "0", "90", "09", "19", "0009"):
                    digits = (pattern * length)[:length]
                    expected = brute_force(digits, k)
                    with self.subTest(digits=digits, k=k):
                        self.assertEqual(digit_group_sum(digits, k), expected)
                        self.assertEqual(digit_group_rounds(digits, k)[-1], expected)
                        self.assertEqual(digit_group_sum_any_k(digits, k), expected)
                        self.assertEqual(run_in_place(digits, k), expected)
                        self.assertEqual(run_stream(digits, k), expected)

    def test_total_work_stays_linear(self):
        # The write-up claims that the lengths over all rounds have a sum of O(n).
        for pattern in ("9", "0", "19", "0123456789", "91"):
            digits = (pattern * 40_000)[:40_000]
            for k in (2, 3, 4, 12):
                total = sum(map(len, digit_group_rounds(digits, k)))
                self.assertLess(total, 6 * len(digits), (pattern, k))


class Stream(unittest.TestCase):
    def test_examples(self):
        for digits, k, trace in TRACES:
            with self.subTest(digits=digits, k=k):
                self.assertEqual(run_stream(digits, k), trace[-1])

    def test_result_after_every_prefix(self):
        # This also shows that result() does not change the stream.
        rng = random.Random(99)
        for _ in range(150):
            digits = random_digits(rng, rng.randint(0, 50))
            k = rng.randint(2, 13)
            stream = DigitGroupStream(k)
            self.assertEqual(stream.result(), "")
            for end, ch in enumerate(digits, start=1):
                stream.push(ch)
                self.assertEqual(
                    stream.result(), brute_force(digits[:end], k), (digits[:end], k)
                )

    def test_long_stream(self):
        rng = random.Random(5)
        digits = random_digits(rng, 30_000)
        for k in (2, 7):
            self.assertEqual(run_stream(digits, k), digit_group_sum(digits, k))

    def test_invalid_input(self):
        for k in (1, 0, -1):
            with self.assertRaises(ValueError):
                DigitGroupStream(k)
        stream = DigitGroupStream(2)
        for bad in ("", "12", "x", "\u0663"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    stream.push(bad)
        self.assertEqual(stream.result(), "")


if __name__ == "__main__":
    unittest.main()
