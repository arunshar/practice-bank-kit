"""Tests for g139. They import only public names from the module solution."""

import itertools
import random
import time
import unittest

from solution import LineCounter, count_lines, least_ragged_lines, render_lines

SEPARATORS = [" ", " ", "  ", "\n", " \n ", "\n\n", "\t"]
SOURCE_TEXT = "Hello world\nFoo bar baz qux"

# text, width, lines
CASES = [
    (SOURCE_TEXT, 10, ["Hello", "world", "Foo bar", "baz qux"]),
    (SOURCE_TEXT, 11, ["Hello world", "Foo bar baz", "qux"]),
    ("a\n\n\nb", 1, ["a", "", "", "b"]),
    (" leading", 7, ["leading"]),
    ("abc def", 3, ["abc", "def"]),
    ("a b c", 1, ["a", "b", "c"]),
    ("a b c", 2, ["a", "b", "c"]),
    ("a b c", 3, ["a b", "c"]),
    ("one   two", 7, ["one two"]),
    ("one  \t two   ", 7, ["one two"]),
    ("end\n", 5, ["end", ""]),
    ("\n", 5, ["", ""]),
    ("", 5, [""]),
    ("   ", 1, [""]),
    (" \n ", 1, ["", ""]),
    ("ab \n cd", 2, ["ab", "cd"]),
    ("ab cd\nef", 5, ["ab cd", "ef"]),
    ("a\r\nb", 1, ["a", "b"]),
]


def slow_lines(text, width, break_long_words=False):
    """Join one more word at a time and measure the whole text of the line."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            if len(word) > width and not break_long_words:
                raise ValueError
            if line and len(line + " " + word) <= width:
                line = line + " " + word
                continue
            if line:
                lines.append(line)
            while len(word) > width:
                lines.append(word[:width])
                word = word[width:]
            line = word
        lines.append(line)
    return lines


def every_layout(words, width):
    """Yield each way to cut the words into lines that fit."""
    gaps = len(words) - 1
    for cuts in itertools.product((False, True), repeat=max(gaps, 0)):
        lines = [[words[0]]]
        for word, new_line in zip(words[1:], cuts):
            if new_line:
                lines.append([])
            lines[-1].append(word)
        texts = [" ".join(line) for line in lines]
        if all(len(text) <= width for text in texts):
            yield texts


def penalty(lines, width):
    return sum((width - len(line)) ** 2 for line in lines[:-1])


def random_text(rng, longest, separators):
    parts = []
    for _ in range(rng.randint(0, 12)):
        parts.append("x" * rng.randint(1, longest))
        parts.append(rng.choice(separators))
    return "".join(rng.choice(["", " ", "\n"]) + "".join(parts))


class CountTests(unittest.TestCase):
    def test_cases(self):
        for text, width, lines in CASES:
            with self.subTest(text=text, width=width):
                self.assertEqual(count_lines(text, width), len(lines))
                self.assertEqual(render_lines(text, width), lines)
                self.assertEqual(count_lines(text, width, break_long_words=True), len(lines))

    def test_source_example(self):
        self.assertEqual(count_lines(SOURCE_TEXT, 10), 4)

    def test_width_has_to_hold_the_space(self):
        self.assertEqual(count_lines("ab cd", 4), 2)
        self.assertEqual(count_lines("ab cd", 5), 1)

    def test_spaces_beyond_the_width_open_no_line(self):
        # The spaces after a full line and the spaces alone on a line take no room.
        self.assertEqual(count_lines("abc" + " " * 50, 3), 1)
        self.assertEqual(count_lines("abc   \n" + " " * 50 + "\nabc", 3), 3)
        self.assertEqual(render_lines("abc   \n" + " " * 50 + "\nabc", 3), ["abc", "", "abc"])

    def test_long_word_is_an_error(self):
        for text, width in (("abcd", 3), ("ab abcd", 3), ("abcd ab", 3), ("a\nabcd\n", 3)):
            for function in (count_lines, render_lines, least_ragged_lines):
                with self.subTest(text=text, function=function), self.assertRaises(ValueError):
                    function(text, width)
        self.assertEqual(count_lines("abc", 3), 1)

    def test_bad_arguments(self):
        for text, width in (("a", 0), ("a", -1), ("a", 1.0), ("a", "1"), ("a", None), ("a", True),
                            (None, 5), (b"a", 5), (["a"], 5)):
            for function in (count_lines, render_lines, least_ragged_lines):
                with self.subTest(text=text, width=width, function=function):
                    with self.assertRaises(ValueError):
                        function(text, width)

    def test_only_the_newline_character_breaks(self):
        # All of these are whitespace, and str.splitlines would break at some of them.
        for char in "\t\r\v\f\x1c\x85\xa0\u2003\u2028\u2029":
            with self.subTest(char=char):
                self.assertEqual(count_lines(f"a{char}b", 3), 1)
                self.assertEqual(render_lines(f"a{char}b", 3), ["a b"])

    def test_random_against_slow_method(self):
        rng = random.Random(139)
        for _ in range(4000):
            width = rng.randint(1, 9)
            text = random_text(rng, width, SEPARATORS)
            expected = slow_lines(text, width)
            self.assertEqual(render_lines(text, width), expected, (text, width))
            self.assertEqual(count_lines(text, width), len(expected), (text, width))

    def test_fewest_lines(self):
        rng = random.Random(68)
        for _ in range(300):
            width = rng.randint(1, 8)
            words = ["y" * rng.randint(1, width) for _ in range(rng.randint(1, 8))]
            fewest = min(len(lines) for lines in every_layout(words, width))
            self.assertEqual(count_lines(" ".join(words), width), fewest)

    def test_large_text(self):
        text = "word " * 100_000
        began = time.perf_counter()
        self.assertEqual(count_lines(text, 9), 50_000)
        self.assertEqual(len(render_lines(text, 9)), 50_000)
        self.assertLess(time.perf_counter() - began, 3)


class BreakingTests(unittest.TestCase):
    def test_examples(self):
        for text, width, lines in (
            ("ab abcdefg h", 3, ["ab", "abc", "def", "g h"]),
            ("abcdef", 3, ["abc", "def"]),
            ("abcdef g", 3, ["abc", "def", "g"]),
            ("abcd", 1, ["a", "b", "c", "d"]),
            ("\nabcd\n", 3, ["", "abc", "d", ""]),
        ):
            with self.subTest(text=text, width=width):
                self.assertEqual(render_lines(text, width, break_long_words=True), lines)
                self.assertEqual(count_lines(text, width, break_long_words=True), len(lines))

    def test_random(self):
        rng = random.Random(7)
        for _ in range(3000):
            width = rng.randint(1, 6)
            text = random_text(rng, 15, SEPARATORS + [""])
            expected = slow_lines(text, width, break_long_words=True)
            self.assertEqual(render_lines(text, width, break_long_words=True), expected, (text, width))
            self.assertEqual(count_lines(text, width, break_long_words=True), len(expected))


class StreamTests(unittest.TestCase):
    def test_every_cut(self):
        for text, width, lines in CASES:
            for cut in range(len(text) + 1):
                with self.subTest(text=text, cut=cut):
                    counter = LineCounter(width)
                    counter.feed(text[:cut])
                    counter.feed(text[cut:])
                    self.assertEqual(counter.total(), len(lines))

    def test_full_last_part_of_a_long_word(self):
        # "abcdef" ends exactly at the width, so the next word needs a new line.
        counter = LineCounter(3, break_long_words=True)
        totals = []
        for piece in ("ab", "cde", "f", " ", "g", "h", "\n"):
            counter.feed(piece)
            totals.append(counter.total())
        self.assertEqual(totals, [1, 2, 2, 2, 3, 3, 4])

    def test_total_after_each_character(self):
        for break_long_words in (False, True):
            counter = LineCounter(10, break_long_words)
            self.assertEqual(counter.total(), 1)
            for i, char in enumerate(SOURCE_TEXT, 1):
                counter.feed(char)
                self.assertEqual(counter.total(), count_lines(SOURCE_TEXT[:i], 10))
                self.assertEqual(counter.total(), counter.total())  # asking changes nothing

    def test_long_word_across_pieces(self):
        counter = LineCounter(3)
        counter.feed("ab")
        with self.assertRaises(ValueError):
            counter.feed("cd")
        counter = LineCounter(3, break_long_words=True)
        for piece in ("ab", "cd", "efg"):
            counter.feed(piece)
        self.assertEqual(counter.total(), 3)

    def test_bad_arguments(self):
        for width in (0, 1.5, None, True):
            with self.assertRaises(ValueError):
                LineCounter(width)
        with self.assertRaises(ValueError):
            LineCounter(3).feed(b"a")


class RaggedTests(unittest.TestCase):
    def test_examples(self):
        text = "aaa bb cc ddddd"
        self.assertEqual(render_lines(text, 6), ["aaa bb", "cc", "ddddd"])
        self.assertEqual(least_ragged_lines(text, 6), ["aaa", "bb cc", "ddddd"])
        self.assertEqual(least_ragged_lines("", 4), [""])
        self.assertEqual(least_ragged_lines("a\n\n b ", 4), ["a", "", "b"])

    def test_tie_goes_to_the_longer_first_line(self):
        # The other layout is "a", "b c", "dd". Both leave one line with 2 unused.
        self.assertEqual(least_ragged_lines("a b c dd", 3), ["a b", "c", "dd"])

    def test_random_against_every_layout(self):
        rng = random.Random(10)
        ties = 0
        for _ in range(1000):
            width = rng.randint(1, 9)
            words = ["z" * rng.randint(1, min(width, 5)) for _ in range(rng.randint(1, 8))]
            layouts = list(every_layout(words, width))
            smallest = min(penalty(lines, width) for lines in layouts)
            tied = [lines for lines in layouts if penalty(lines, width) == smallest]
            ties += len(tied) > 1
            expected = max(tied, key=lambda lines: [len(line) for line in lines])
            self.assertEqual(least_ragged_lines(" ".join(words), width), expected)
        self.assertGreater(ties, 10)


if __name__ == "__main__":
    unittest.main()
