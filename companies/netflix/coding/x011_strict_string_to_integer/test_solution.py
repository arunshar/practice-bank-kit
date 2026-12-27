import random
import re
import unittest
from itertools import product

from solution import (
    IntegerRangeError,
    parse_int,
    parse_int_bits,
    parse_int_chunks,
    parse_int_lenient,
    parse_int_spare_zero,
)

LOW, HIGH = -2147483648, 2147483647
STRICT = r"-?(0|[1-9][0-9]*)"
SPARE = r"-?(0|0?[1-9][0-9]*)"


def brute(text, pattern=STRICT, low=LOW, high=HIGH):
    """Slow reference: whole-string pattern, then a big-integer range check."""
    if re.fullmatch(pattern, text) is None:
        return "error"
    value = int(text)
    return value if low <= value <= high else "error"


def brute_lenient(text):
    match = re.match(r" *([+-]?[0-9]+)", text)
    return max(LOW, min(HIGH, int(match.group(1)))) if match else 0


def outcome(function, *args):
    try:
        return function(*args)
    except ValueError:
        return "error"


def random_text(rng):
    """Mix values near the limits with strings that hold random damage."""
    kind = rng.randrange(3)
    if kind == 0:
        return str(rng.choice([LOW, HIGH, 0]) + rng.randint(-30, 30))
    if kind == 1:
        return str(rng.randint(-10**11, 10**11))
    text = list(str(rng.randint(-10**10, 10**10)))
    for _ in range(rng.randint(1, 2)):
        text.insert(rng.randint(0, len(text)), rng.choice("-+0a .9"))
    return "".join(text)


class SourceExamples(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_int("6"), 6)
        self.assertEqual(parse_int("-6"), -6)

    def test_invalid(self):
        for text in ["012", "12a", "1-2", "2147483648", "00", "-01"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_int(text)


class Strict(unittest.TestCase):
    def assert_format_error(self, text):
        with self.assertRaises(ValueError) as caught:
            parse_int(text)
        self.assertNotIsInstance(caught.exception, IntegerRangeError)

    def test_zero(self):
        self.assertEqual(parse_int("0"), 0)
        self.assertEqual(parse_int("-0"), 0)

    def test_zeros_after_the_first_digit(self):
        self.assertEqual(parse_int("100"), 100)
        self.assertEqual(parse_int("-1002"), -1002)

    def test_exact_limits(self):
        self.assertEqual(parse_int("2147483647"), HIGH)
        self.assertEqual(parse_int("-2147483648"), LOW)

    def test_just_outside_the_limits(self):
        outside = [str(HIGH + k) for k in range(1, 25)]
        outside += [str(LOW - k) for k in range(1, 25)]
        for text in outside + ["9999999999", "10000000000", "-10000000000"]:
            with self.subTest(text=text), self.assertRaises(IntegerRangeError):
                parse_int(text)

    def test_format_errors(self):
        for text in ["", "-", "+", "+6", "--6", "6-", "-6-", " 6", "6 ", "6\n",
                     "1.0", "1e3", "1_000", "0x1", "000", "-00", "-012", "a"]:
            with self.subTest(text=text):
                self.assert_format_error(text)

    def test_non_ascii_digits_and_minus(self):
        for text in ["\u0663", "1\u0662", "\uff11", "\u00b2", "\u22126"]:
            with self.subTest(text=text):
                self.assert_format_error(text)

    def test_first_problem_decides_the_error(self):
        self.assert_format_error("12a99999999999")
        with self.assertRaises(IntegerRangeError):
            parse_int("99999999999a")

    def test_not_a_string(self):
        for value in [None, 6, b"6"]:
            with self.subTest(value=value), self.assertRaises(TypeError):
                parse_int(value)

    def test_longest_input(self):
        for text in ["9" * 100_000, "-" + "1" * 99_999]:
            with self.assertRaises(IntegerRangeError):
                parse_int(text)
        self.assert_format_error("0" * 100_000)

    def test_every_short_string(self):
        for length in range(6):
            for letters in product("-+019a", repeat=length):
                text = "".join(letters)
                self.assertEqual(outcome(parse_int, text), brute(text), text)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(20_000):
            text = random_text(rng)
            self.assertEqual(outcome(parse_int, text), brute(text), text)


class ReadLimit(unittest.TestCase):
    @staticmethod
    def characters_read(text):
        """Count the characters that the parser asks for before it stops."""
        count = 0

        def feed():
            nonlocal count
            for ch in text:
                count += 1
                yield ch

        outcome(parse_int_chunks, feed())
        return count

    def test_at_most_twelve_characters(self):
        for text, expected in [("-10000000000", 12), ("-2147483648", 11),
                               ("-21474836480", 12), ("-2147483649", 11),
                               ("10000000000", 11), ("-00", 3), ("9-9", 2)]:
            tail = "" if text == "-2147483648" else "5" * 1000
            with self.subTest(text=text):
                self.assertEqual(self.characters_read(text + tail), expected)

    def test_each_illegal_neighbour_at_every_position(self):
        # '/' and ':' sit next to '0' and '9' in ASCII.
        for bad in "/:-+ \x00\u0660\U0001d7ce\ud800":
            for position in range(4):
                text = "123"[:position] + bad + "123"[position:]
                if text == "-123":
                    continue
                with self.subTest(text=ascii(text)), self.assertRaises(ValueError):
                    parse_int(text)


class SpareZero(unittest.TestCase):
    def test_one_extra_zero(self):
        for text, value in [("012", 12), ("-01", -1), ("0", 0), ("-0", 0),
                            ("12", 12), ("02147483647", HIGH), ("-02147483648", LOW)]:
            with self.subTest(text=text):
                self.assertEqual(parse_int_spare_zero(text), value)

    def test_rejected(self):
        for text in ["00", "-00", "0012", "02147483648", "0-1", "0a", "+01", ""]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_int_spare_zero(text)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(10_000):
            text = random_text(rng)
            if rng.random() < 0.3:
                text = "0" + text
            self.assertEqual(outcome(parse_int_spare_zero, text), brute(text, SPARE), text)


class OtherWidths(unittest.TestCase):
    def test_every_value_near_small_ranges(self):
        for bits in range(1, 11):
            low, high = -(2 ** (bits - 1)), 2 ** (bits - 1) - 1
            for value in range(low - 40, high + 41):
                text = str(value)
                self.assertEqual(outcome(parse_int_bits, text, bits),
                                 brute(text, STRICT, low, high), (text, bits))

    def test_64_bits(self):
        self.assertEqual(parse_int_bits("9223372036854775807", 64), 2**63 - 1)
        self.assertEqual(parse_int_bits("-9223372036854775808", 64), -(2**63))
        for text in ["9223372036854775808", "-9223372036854775809"]:
            with self.assertRaises(IntegerRangeError):
                parse_int_bits(text, 64)

    def test_bad_width(self):
        for bits in [0, -1, 1.5, 32.0, True, None]:
            with self.subTest(bits=bits), self.assertRaises(ValueError) as caught:
                parse_int_bits("0", bits)
            self.assertNotIsInstance(caught.exception, IntegerRangeError)


class Chunks(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(parse_int_chunks(["-", "", "21", "47"]), -2147)
        self.assertEqual(parse_int_chunks(["", "0"]), 0)
        for chunks in [[], [""], ["-"], ["0", "1"], ["1", "-2"], ["-", "-1"]]:
            with self.subTest(chunks=chunks), self.assertRaises(ValueError):
                parse_int_chunks(chunks)

    def test_stops_at_the_first_problem(self):
        def endless_nines():
            for _ in range(1000):
                yield "9"
            raise AssertionError("read far past the first problem")

        with self.assertRaises(IntegerRangeError):
            parse_int_chunks(endless_nines())

    def test_random_splits_match_the_whole_string(self):
        rng = random.Random(13)
        for _ in range(5_000):
            text = random_text(rng)
            a, b = sorted(rng.randint(0, len(text)) for _ in range(2))
            chunks = [text[:a], text[a:b], text[b:]]
            self.assertEqual(outcome(parse_int_chunks, chunks), brute(text), chunks)


class Lenient(unittest.TestCase):
    def test_examples(self):
        for text, value in [("42", 42), ("   -042", -42), ("+7", 7), ("12a", 12),
                            ("1-2", 1), ("a12", 0), ("", 0), ("   ", 0), ("-", 0),
                            ("+-1", 0), ("- 1", 0), ("0001", 1), ("\u0663", 0)]:
            with self.subTest(text=text):
                self.assertEqual(parse_int_lenient(text), value)

    def test_clamping(self):
        for text, value in [("2147483647", HIGH), ("2147483648", HIGH),
                            ("-2147483648", LOW), ("-2147483649", LOW),
                            ("9" * 100_000, HIGH), ("-" + "9" * 99_999, LOW)]:
            self.assertEqual(parse_int_lenient(text), value)

    def test_random_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(10_000):
            text = " " * rng.randint(0, 2) + random_text(rng)
            self.assertEqual(parse_int_lenient(text), brute_lenient(text), text)


if __name__ == "__main__":
    unittest.main()
