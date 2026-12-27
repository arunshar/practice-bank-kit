"""Tests for c019. They import only from the module named solution."""

import contextlib
import io
import random
import unittest

from solution import (
    count_words,
    count_words_normalized,
    kth_largest_distinct,
    print_fizzbuzz,
    print_repeated,
    second_largest,
    squares_reversed,
)


def run_captured(function, *args):
    """Return (printed text, return value) of one call."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = function(*args)
    return buffer.getvalue(), result


def brute_kth(numbers, k):
    """Find the value with exactly k - 1 distinct larger values."""
    for value in numbers:
        larger = []
        for other in numbers:
            if other > value and other not in larger:
                larger.append(other)
        if len(larger) == k - 1:
            return value
    return None


def brute_count(text, separators):
    """Split one character at a time, then count each word by a full scan."""
    words, current = [], ""
    for character in text:
        if character in separators:
            if current:
                words.append(current)
            current = ""
        else:
            current += character
    if current:
        words.append(current)
    return {word: sum(1 for other in words if other == word) for word in words}


class PrintingCase(unittest.TestCase):
    def assert_raises_silently(self, function, *args):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            with self.assertRaises(ValueError):
                function(*args)
        self.assertEqual(buffer.getvalue(), "")


class PrintRepeatedTest(PrintingCase):
    def test_three_copies(self):
        self.assertEqual(run_captured(print_repeated, 3, "hi"),
                         ("hi\n\nhi\n\nhi\n", None))

    def test_one_copy_has_no_blank_line(self):
        self.assertEqual(run_captured(print_repeated, 1, "hi")[0], "hi\n")

    def test_zero_copies_print_nothing(self):
        self.assertEqual(run_captured(print_repeated, 0, "hi")[0], "")

    def test_negative_count(self):
        self.assert_raises_silently(print_repeated, -1, "hi")

    def test_empty_message(self):
        self.assertEqual(run_captured(print_repeated, 2, "")[0], "\n\n\n")

    def test_message_is_printed_unchanged(self):
        self.assertEqual(run_captured(print_repeated, 2, " %s {} \n")[0],
                         " %s {} \n\n\n %s {} \n\n")

    def test_many_counts(self):
        for n in range(1, 30):
            lines = run_captured(print_repeated, n, "x")[0].split("\n")
            expected = ["x" if i % 2 == 0 else "" for i in range(2 * n)]
            self.assertEqual(lines, expected)


class SquaresReversedTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(squares_reversed([1, 2, 3]), [9, 4, 1])

    def test_empty_and_single(self):
        self.assertEqual(squares_reversed([]), [])
        self.assertEqual(squares_reversed([-4]), [16])

    def test_order_is_by_position_not_by_size(self):
        self.assertEqual(squares_reversed([3, -1, 0, 2, 2]), [4, 4, 0, 1, 9])

    def test_floats(self):
        self.assertEqual(squares_reversed([0.5, -1.5]), [2.25, 0.25])

    def test_input_is_unchanged_and_result_is_new(self):
        numbers = [1, 0, 1]
        result = squares_reversed(numbers)
        self.assertIsNot(result, numbers)
        self.assertEqual(numbers, [1, 0, 1])
        numbers = [1, 2, 3]
        squares_reversed(numbers)
        self.assertEqual(numbers, [1, 2, 3])

    def test_random(self):
        rng = random.Random(19)
        for _ in range(300):
            numbers = [rng.randint(-50, 50) for _ in range(rng.randint(0, 12))]
            expected = []
            for value in numbers:
                expected.insert(0, value ** 2)
            self.assertEqual(squares_reversed(numbers), expected)


class PrintFizzbuzzTest(PrintingCase):
    def test_source_example(self):
        self.assertEqual(run_captured(print_fizzbuzz, 5),
                         ("1\n2\nFizz\n4\nBuzz\n", None))

    def test_first_fifteen(self):
        expected = ["1", "2", "Fizz", "4", "Buzz", "Fizz", "7", "8", "Fizz",
                    "Buzz", "11", "Fizz", "13", "14", "FizzBuzz"]
        self.assertEqual(
            run_captured(print_fizzbuzz, 15)[0].splitlines(), expected)

    def test_zero_and_one(self):
        self.assertEqual(run_captured(print_fizzbuzz, 0)[0], "")
        self.assertEqual(run_captured(print_fizzbuzz, 1)[0], "1\n")

    def test_negative(self):
        self.assert_raises_silently(print_fizzbuzz, -1)

    def test_long_run_against_marked_multiples(self):
        n = 1000
        labels = {value: "" for value in range(1, n + 1)}
        for multiple in range(3, n + 1, 3):
            labels[multiple] += "Fizz"
        for multiple in range(5, n + 1, 5):
            labels[multiple] += "Buzz"
        expected = [labels[value] or str(value) for value in range(1, n + 1)]
        self.assertEqual(
            run_captured(print_fizzbuzz, n)[0].splitlines(), expected)


class CountWordsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_words("the cat sat on the mat"),
                         {"the": 2, "cat": 1, "sat": 1, "on": 1, "mat": 1})

    def test_no_words(self):
        self.assertEqual(count_words(""), {})
        self.assertEqual(count_words(" \t\n "), {})

    def test_case_and_punctuation_are_kept(self):
        self.assertEqual(count_words("The the end."),
                         {"The": 1, "the": 1, "end.": 1})

    def test_mixed_whitespace(self):
        self.assertEqual(count_words("  a\tb\n\na  b\u00a0a "),
                         {"a": 3, "b": 2})

    def test_random(self):
        rng = random.Random(1904)
        for _ in range(500):
            text = "".join(rng.choice("abA. \n\t") for _ in range(rng.randint(0, 40)))
            self.assertEqual(count_words(text), brute_count(text, " \n\t"))


class SecondLargestTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(second_largest([3, 1, 4, 4, 5, 5, 2]), 4)
        self.assertIsNone(second_largest([7, 7, 7]))
        self.assertEqual(second_largest([-1, -2]), -2)

    def test_empty_and_single(self):
        self.assertIsNone(second_largest([]))
        self.assertIsNone(second_largest([0]))

    def test_order_does_not_matter(self):
        for numbers in ([1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1],
                        [3, 1, 2], [3, 2, 1]):
            self.assertEqual(second_largest(numbers), 2)

    def test_repeated_maximum_is_one_value(self):
        self.assertEqual(second_largest([5, 5, 4]), 4)
        self.assertEqual(second_largest([4, 5, 5]), 4)

    def test_zero_is_an_ordinary_value(self):
        self.assertEqual(second_largest([0, 5]), 0)
        self.assertEqual(second_largest([0, -5]), -5)
        self.assertEqual(second_largest([5, 0, -3]), 0)

    def test_very_large_and_very_small_values(self):
        self.assertEqual(second_largest([-10 ** 400, 10 ** 400]), -10 ** 400)

    def test_neighbors_that_floats_would_merge(self):
        self.assertEqual(float(2 ** 53), float(2 ** 53 + 1))
        self.assertEqual(second_largest([2 ** 53, 2 ** 53 + 1]), 2 ** 53)

    def test_input_is_unchanged(self):
        numbers = [2, 9, 9, 4]
        second_largest(numbers)
        self.assertEqual(numbers, [2, 9, 9, 4])

    def test_random(self):
        rng = random.Random(20260805)
        for _ in range(3000):
            numbers = [rng.randint(-5, 5) for _ in range(rng.randint(0, 9))]
            self.assertEqual(second_largest(numbers), brute_kth(numbers, 2),
                             numbers)


class CountWordsNormalizedTest(unittest.TestCase):
    def test_case_and_punctuation_are_ignored(self):
        self.assertEqual(count_words_normalized("The the end. Don't end!"),
                         {"the": 2, "end": 2, "don't": 1})

    def test_no_words(self):
        self.assertEqual(count_words_normalized(""), {})
        self.assertEqual(count_words_normalized("... '' - _"), {})

    def test_apostrophe_only_inside_a_word(self):
        self.assertEqual(count_words_normalized("'tis dogs' 'a' b''c"),
                         {"tis": 1, "dogs": 1, "a": 1, "b": 1, "c": 1})

    def test_two_apostrophes_in_one_word(self):
        self.assertEqual(count_words_normalized("Rock'n'Roll rock'n'roll'"),
                         {"rock'n'roll": 2})

    def test_folding_does_not_split_a_word(self):
        # The capital I with a dot folds to an i and a separate combining dot.
        self.assertEqual(count_words_normalized("\u0130x"), {"i\u0307x": 1})

    def test_other_marks_separate_words(self):
        self.assertEqual(count_words_normalized("a-b_a,b2 it\u2019s"),
                         {"a": 2, "b": 1, "b2": 1, "it": 1, "s": 1})

    def test_letters_outside_ascii(self):
        self.assertEqual(count_words_normalized("\u00c9t\u00e9 \u00e9t\u00e9"),
                         {"\u00e9t\u00e9": 2})
        self.assertEqual(count_words_normalized("Stra\u00dfe STRASSE"),
                         {"strasse": 2})

    def test_random(self):
        rng = random.Random(77)
        for _ in range(500):
            text = "".join(rng.choice("abAB1.,-_ \n") for _ in range(rng.randint(0, 40)))
            self.assertEqual(count_words_normalized(text),
                             brute_count(text.lower(), ".,-_ \n"))


class KthLargestDistinctTest(unittest.TestCase):
    def test_small_cases(self):
        numbers = [3, 1, 4, 4, 5, 5, 2]
        for k, expected in ((1, 5), (2, 4), (3, 3), (5, 1), (6, None)):
            self.assertEqual(kth_largest_distinct(numbers, k), expected)

    def test_empty(self):
        self.assertIsNone(kth_largest_distinct([], 1))

    def test_bad_k(self):
        for k in (0, -1):
            with self.assertRaises(ValueError):
                kth_largest_distinct([1, 2], k)
            with self.assertRaises(ValueError):
                kth_largest_distinct([], k)

    def test_value_that_left_can_come_back(self):
        self.assertEqual(kth_largest_distinct([1, 2, 3, 1, 1], 2), 2)

    def test_random(self):
        rng = random.Random(5)
        for _ in range(3000):
            numbers = [rng.randint(-5, 5) for _ in range(rng.randint(0, 10))]
            k = rng.randint(1, 6)
            before = list(numbers)
            self.assertEqual(kth_largest_distinct(numbers, k),
                             brute_kth(numbers, k), (numbers, k))
            self.assertEqual(numbers, before)


if __name__ == "__main__":
    unittest.main()
