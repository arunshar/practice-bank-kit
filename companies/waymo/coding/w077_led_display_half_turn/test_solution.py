"""Tests for w077. They import only public names from the solution module."""

import itertools
import random
import unittest

from solution import (
    STANDARD_GLYPHS,
    count_up_to,
    numbers_of_length,
    reads_same,
    reads_same_on_segments,
    turned_digits,
)

# Middle point of each segment in a cell that is 2 wide and 4 high.
POINT = {"a": (1, 4), "b": (2, 3), "c": (2, 1), "d": (1, 0), "e": (0, 1), "f": (0, 3), "g": (1, 2)}


def brute_printed(digits):
    """Turn every digit, reverse the order and compare the whole text."""
    text = "".join(map(str, digits))
    return text[::-1].translate(str.maketrans("0123456789", "01xxxx9x86")) == text


def brute_segments(digits, glyphs=STANDARD_GLYPHS):
    """Rotate every lit point around the center of the whole display."""
    lit = {(3 * i + POINT[s][0], POINT[s][1]) for i, d in enumerate(digits) for s in glyphs[d]}
    width = 3 * len(digits) - 1
    return {(width - x, 4 - y) for x, y in lit} == lit


class ExampleTests(unittest.TestCase):
    # digits, printed answer, segment answer
    EXAMPLES = [
        ([6, 9], True, True),
        ([6, 6], False, False),
        ([1, 6, 0, 9, 1], True, False),
        ([8, 0, 8], True, True),
        ([2, 5, 2], False, True),
        ([2, 5], False, False),
        ([1], True, False),
        ([6, 8, 9, 6], False, False),
        ([0, 0], True, True),
        ([3, 3], False, False),
        ([9], False, False),
        ([], True, True),
    ]

    def test_examples(self):
        for digits, printed, segments in self.EXAMPLES:
            with self.subTest(digits=digits):
                self.assertIs(reads_same(digits), printed)
                self.assertIs(reads_same_on_segments(digits), segments)
                text = "".join(map(str, digits))
                self.assertIs(reads_same(text), printed)
                self.assertIs(reads_same_on_segments(text), segments)

    def test_segment_map(self):
        self.assertEqual(turned_digits(), {0: 0, 2: 2, 5: 5, 6: 9, 8: 8, 9: 6})

    def test_lists_of_numbers(self):
        self.assertEqual(numbers_of_length(1), ["0", "1", "8"])
        self.assertEqual(numbers_of_length(2), ["11", "69", "88", "96"])
        self.assertEqual(
            numbers_of_length(3),
            ["101", "111", "181", "609", "619", "689", "808", "818", "888", "906", "916", "986"],
        )

    def test_counts(self):
        for limit, expected in ((0, 1), (7, 2), (8, 3), (10, 3), (11, 4), (100, 7), (1000, 19)):
            with self.subTest(limit=limit):
                self.assertEqual(count_up_to(limit), expected)


class EdgeTests(unittest.TestCase):
    def test_every_single_digit(self):
        for digit in range(10):
            self.assertIs(reads_same([digit]), digit in (0, 1, 8))
            self.assertIs(reads_same_on_segments([digit]), digit in (0, 2, 5, 8))

    def test_input_forms(self):
        self.assertTrue(reads_same((6, 9)))
        self.assertTrue(reads_same(["6", "9"]))
        digits = [6, 9]
        reads_same(digits)
        self.assertEqual(digits, [6, 9])

    def test_long_display(self):
        self.assertTrue(reads_same([6] * 50000 + [8] + [9] * 50000))
        self.assertFalse(reads_same([6] * 50000 + [9] + [9] * 50000))

    def test_invalid_digits(self):
        # The bad item raises even when an earlier pair already decides the answer.
        for bad in ([10], [-1], [1.0], [True], [None], ["12"], [""], "6 9", "a", "٣", "²", [3, 5, 10]):
            for func in (reads_same, reads_same_on_segments):
                with self.subTest(bad=bad, func=func.__name__), self.assertRaises(ValueError):
                    func(bad)

    def test_other_glyphs(self):
        # This 6 has no top bar, and this 9 has no bottom bar. They still match.
        open_style = {**STANDARD_GLYPHS, 6: "cdefg", 9: "abcfg", 7: "abcf"}
        self.assertEqual(turned_digits(open_style), {0: 0, 2: 2, 5: 5, 6: 9, 8: 8, 9: 6})
        # Only one of the two has the extra bar, so the pair is lost.
        mixed = {**STANDARD_GLYPHS, 9: "abcfg"}
        self.assertEqual(turned_digits(mixed), {0: 0, 2: 2, 5: 5, 8: 8})
        self.assertFalse(reads_same_on_segments([6, 9], mixed))
        self.assertFalse(reads_same_on_segments([4], {0: "abcdef"}))
        for bad in ({0: "abx"}, {0: "ab", 1: "ba"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                turned_digits(bad)

    def test_invalid_numbers(self):
        for bad in (0, -1, 1.0, True, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                numbers_of_length(bad)
        for bad in (-1, 1.0, True, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_up_to(bad)

    def test_large_limit(self):
        # An n-digit block has 4 * 5**(n // 2 - 1) members, times 3 when n is odd.
        sizes = [3] + [4 * 5 ** (n // 2 - 1) * (3 if n % 2 else 1) for n in range(2, 41)]
        self.assertEqual(count_up_to(10**40 - 1), sum(sizes))
        self.assertEqual(count_up_to(10**40), sum(sizes))


class ExhaustiveTests(unittest.TestCase):
    def test_all_short_displays(self):
        for n in range(5):
            for digits in itertools.product(range(10), repeat=n):
                self.assertIs(reads_same(digits), brute_printed(digits), digits)
        for n in range(4):
            for digits in itertools.product(range(10), repeat=n):
                self.assertIs(reads_same_on_segments(digits), brute_segments(digits), digits)

    def test_lists_and_counts(self):
        good = [x for x in range(100000) if brute_printed([int(c) for c in str(x)])]
        for n in range(1, 6):
            self.assertEqual(numbers_of_length(n), [str(x) for x in good if len(str(x)) == n])
        running = 0
        members = set(good)
        for limit in range(20000):
            running += limit in members
            self.assertEqual(count_up_to(limit), running, limit)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(77)
        printed = {0: 0, 1: 1, 6: 9, 8: 8, 9: 6}
        segments = {0: 0, 2: 2, 5: 5, 6: 9, 8: 8, 9: 6}
        true_answers = 0
        for _ in range(3000):
            # Build a matching display, then often change one digit.
            pairs = rng.choice([printed, segments])
            half = [rng.choice(list(pairs)) for _ in range(rng.randint(0, 6))]
            middle = [rng.choice([0, 1, 2, 5, 8])] if rng.random() < 0.5 else []
            digits = half + middle + [pairs[d] for d in reversed(half)]
            if digits and rng.random() < 0.5:
                digits[rng.randrange(len(digits))] = rng.randint(0, 9)
            expected = brute_printed(digits)
            self.assertIs(reads_same(digits), expected, digits)
            self.assertIs(reads_same_on_segments(digits), brute_segments(digits), digits)
            true_answers += expected
        self.assertGreater(true_answers, 300)


class AdversarialTests(unittest.TestCase):
    def test_count_steps_exactly_at_each_listed_number(self):
        total = 0
        for n in range(1, 9):
            for text in numbers_of_length(n):
                number = int(text)
                total += 1
                self.assertEqual(count_up_to(number), total, number)
                if number:
                    self.assertEqual(count_up_to(number - 1), total - 1, number)

    def test_one_wrong_digit_anywhere(self):
        good = [9, 6, 1, 0, 8, 8, 8, 0, 1, 9, 6]
        self.assertTrue(reads_same(good))
        for place, old in enumerate(good):
            for new in range(10):
                changed = good[:place] + [new] + good[place + 1:]
                middle = place == len(good) // 2
                want = new == old or (middle and new in (0, 1, 8))
                self.assertIs(reads_same(changed), want, changed)
                self.assertIs(reads_same_on_segments(changed), brute_segments(changed), changed)


if __name__ == "__main__":
    unittest.main()
