"""Tests for m076: top N frequent words in a file."""

import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from solution import (
    top_words_except,
    top_words_in_chunks,
    top_words_in_file,
    top_words_in_large_file,
)


def brute_words(text):
    """Split one character at a time, straight from the word rule."""
    words, current = [], ""
    for i, char in enumerate(text):
        joins = (
            char == "'"
            and 0 < i < len(text) - 1
            and text[i - 1].isalnum()
            and text[i + 1].isalnum()
        )
        if char.isalnum() or joins:
            current += char
        else:
            words.append(current)
            current = ""
    words.append(current)
    return [word.lower() for word in words if word]


def brute_top(text, n, ignored=()):
    words = [word for word in brute_words(text) if word not in ignored]
    pairs = [(word, words.count(word)) for word in set(words)]
    pairs.sort()
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs[:n]


class FileCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)

    def write(self, content):
        path = self.folder / "input.txt"
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        path.write_bytes(data)
        return path

    def check(self, content, n, expected):
        """Every exact function must give the same answer."""
        path = self.write(content)
        self.assertEqual(top_words_in_file(path, n), expected)
        self.assertEqual(top_words_except(path, n, []), expected)
        self.assertEqual(top_words_in_chunks([content], n), expected)
        self.assertEqual(top_words_in_chunks(list(content), n), expected)
        for parts in (1, 3):
            self.assertEqual(top_words_in_large_file(path, n, parts), expected)


class ExampleTests(FileCase):
    def test_two_lines(self):
        self.check(
            "The cat saw the dog.\nThe dog ran.", 2, [("the", 3), ("dog", 2)]
        )

    def test_tie_is_alphabetical(self):
        self.check("b a c b a", 2, [("a", 2), ("b", 2)])

    def test_tie_at_the_last_place(self):
        self.check("pear fig pear kiwi", 2, [("pear", 2), ("fig", 1)])

    def test_apostrophes_and_quotes(self):
        self.check("Don't stop, don't! 'Stop'", 5, [("don't", 2), ("stop", 2)])

    def test_underscore_and_hyphen_separate(self):
        self.check("error_404 error-404", 3, [("404", 2), ("error", 2)])

    def test_empty_file(self):
        self.check("", 3, [])


class RuleTests(FileCase):
    def test_no_words_at_all(self):
        self.check(" .,!\n\n''' _ -- '\n", 3, [])

    def test_n_zero_one_exact_and_too_large(self):
        text = "x y y z z z"
        everything = [("z", 3), ("y", 2), ("x", 1)]
        for n in (0, 1, 2, 3, 4, 100):
            self.check(text, n, everything[:n])

    def test_apostrophe_edges(self):
        self.check(
            "dogs' 'tis rock'n'roll a''b",
            9,
            [("a", 1), ("b", 1), ("dogs", 1), ("rock'n'roll", 1), ("tis", 1)],
        )

    def test_curly_apostrophe_separates(self):
        self.check("don\u2019t", 5, [("don", 1), ("t", 1)])

    def test_non_ascii_letters(self):
        self.check("Caf\u00e9 CAF\u00c9 \u6771\u4eac", 5, [("caf\u00e9", 2), ("\u6771\u4eac", 1)])

    def test_byte_order_mark_is_not_part_of_a_word(self):
        self.check("\ufeffhello hello", 5, [("hello", 2)])

    def test_line_break_ends_a_word(self):
        self.check("over-\nflow over\r\nflow", 5, [("flow", 2), ("over", 2)])
        self.check("don'\nt", 5, [("don", 1), ("t", 1)])

    def test_digits_sort_before_letters(self):
        self.check("b 10 a 9", 4, [("10", 1), ("9", 1), ("a", 1), ("b", 1)])

    def test_path_may_be_a_string(self):
        path = str(self.write("a"))
        self.assertEqual(top_words_in_file(path, 1), [("a", 1)])
        self.assertEqual(top_words_in_large_file(path, 1, 2), [("a", 1)])

    def test_bad_n(self):
        path = self.write("a b")
        for bad in (-1, 1.0, "1", None, True, False):
            with self.subTest(n=bad):
                with self.assertRaises(ValueError):
                    top_words_in_file(path, bad)
                with self.assertRaises(ValueError):
                    top_words_except(path, bad, [])
                with self.assertRaises(ValueError):
                    top_words_in_chunks(["a"], bad)
                with self.assertRaises(ValueError):
                    top_words_in_large_file(path, bad, 2)

    def test_missing_file(self):
        missing = self.folder / "missing.txt"
        for n in (0, 1):
            with self.assertRaises(FileNotFoundError):
                top_words_in_file(missing, n)
            with self.assertRaises(FileNotFoundError):
                top_words_except(missing, n, [])
            with self.assertRaises(FileNotFoundError):
                top_words_in_large_file(missing, n, 2)

    def test_invalid_utf8(self):
        path = self.write(b"good \xff bad")
        with self.assertRaises(UnicodeDecodeError):
            top_words_in_file(path, 1)
        with self.assertRaises(UnicodeDecodeError):
            top_words_in_large_file(path, 1, 2)


class AdversarialTests(FileCase):
    def test_non_ascii_digits(self):
        # Arabic-Indic digits and a superscript two are alphanumeric in Python.
        self.check(
            "\u0663\u0664 x\u00b2 \u0663\u0664 34",
            5,
            [("\u0663\u0664", 2), ("34", 1), ("x\u00b2", 1)],
        )

    def test_lowercase_that_changes_the_length(self):
        # The lowercase form of U+0130 has two characters, and the second one
        # is a combining mark that the word rule would reject.
        self.check("\u0130x \u0130X", 5, [("i\u0307x", 2)])
        path = self.write("\u0130x a")
        self.assertEqual(top_words_except(path, 5, ["\u0130X"]), [("a", 1)])

    def test_apostrophe_run_across_chunks(self):
        self.assertEqual(
            top_words_in_chunks(["a", "'", "'", "b'", "c", "'"], 5),
            [("a", 1), ("b'c", 1)],
        )

    def test_word_longer_than_the_read_size(self):
        long_word = "ab" * 50_000
        self.check_large(f"x {long_word} x", [("x", 2), (long_word, 1)])

    def check_large(self, content, expected):
        path = self.write(content)
        self.assertEqual(top_words_in_file(path, 5), expected)
        self.assertEqual(top_words_in_large_file(path, 5, 3), expected)


class IgnoredTests(FileCase):
    def test_ignored_words_do_not_use_up_places(self):
        path = self.write("the the the of of cat cat dog")
        self.assertEqual(
            top_words_except(path, 2, ["The", "OF"]), [("cat", 2), ("dog", 1)]
        )

    def test_whole_words_only(self):
        path = self.write("the then don't don")
        self.assertEqual(
            top_words_except(path, 5, {"the", "don"}), [("don't", 1), ("then", 1)]
        )

    def test_everything_ignored(self):
        self.assertEqual(top_words_except(self.write("a A"), 5, ("a",)), [])

    def test_bad_entries(self):
        path = self.write("a")
        for bad in ("the", [""], ["two words"], ["well-known"], ["'a"], [3], [None]):
            with self.subTest(ignored=bad), self.assertRaises(ValueError):
                top_words_except(path, 1, bad)


class ChunkTests(unittest.TestCase):
    def test_cut_inside_a_word(self):
        self.assertEqual(
            top_words_in_chunks(["to", "day to", " day"], 3),
            [("day", 1), ("to", 1), ("today", 1)],
        )

    def test_every_two_cut_positions(self):
        text = "It's 'so' don't_so"
        expected = brute_top(text, 9)
        for i in range(len(text) + 1):
            for j in range(i, len(text) + 1):
                pieces = [text[:i], text[i:j], text[j:]]
                self.assertEqual(top_words_in_chunks(pieces, 9), expected, pieces)

    def test_no_chunks_and_empty_chunks(self):
        self.assertEqual(top_words_in_chunks([], 2), [])
        self.assertEqual(top_words_in_chunks(["", ""], 2), [])
        self.assertEqual(top_words_in_chunks(["a", "", "b"], 2), [("ab", 1)])

    def test_generator_input(self):
        pieces = (piece for piece in ("a b", "b a"))
        self.assertEqual(top_words_in_chunks(pieces, 2), [("a", 2), ("bb", 1)])

    def test_one_word_over_many_chunks(self):
        self.assertEqual(
            top_words_in_chunks(["ab"] * 50_000, 1), [("ab" * 50_000, 1)]
        )

    def test_bad_chunk(self):
        for bad in (b"a", None, 3):
            with self.subTest(chunk=bad), self.assertRaises(ValueError):
                top_words_in_chunks(["a", bad], 1)


class LargeFileTests(FileCase):
    def test_long_single_line(self):
        # The line is far longer than a normal read buffer.
        text = " ".join(f"w{i % 1000}" for i in range(60_000)) + " w7"
        path = self.write(text)
        expected = [("w7", 61), ("w0", 60), ("w1", 60)]
        self.assertEqual(top_words_in_file(path, 3), expected)
        for parts in (1, 2, 16):
            self.assertEqual(top_words_in_large_file(path, 3, parts), expected)

    def test_more_parts_than_words(self):
        path = self.write("b a b")
        self.assertEqual(top_words_in_large_file(path, 5, 20), [("b", 2), ("a", 1)])

    def test_temporary_files_are_removed(self):
        good = self.write("a b c a")
        bad = self.folder / "bad.txt"
        bad.write_bytes(b"a \xff")
        work = self.folder / "work"
        work.mkdir()
        with mock.patch.object(tempfile, "tempdir", str(work)):
            top_words_in_large_file(good, 2, 4)
            self.assertEqual(os.listdir(work), [])
            with self.assertRaises(UnicodeDecodeError):
                top_words_in_large_file(bad, 2, 4)
            self.assertEqual(os.listdir(work), [])

    def test_bad_parts(self):
        path = self.write("a")
        for bad in (0, -1, 2.0, "2", None, True):
            with self.subTest(parts=bad), self.assertRaises(ValueError):
                top_words_in_large_file(path, 1, bad)


class RandomTests(FileCase):
    def test_against_brute_force(self):
        rng = random.Random(76)
        for _ in range(400):
            size = rng.randint(0, 60)
            text = "".join(rng.choice("aAbB1\u00e9'' _-\n") for _ in range(size))
            n = rng.randint(0, 8)
            expected = brute_top(text, n)
            path = self.write(text)
            self.assertEqual(top_words_in_file(path, n), expected, repr(text))
            self.assertEqual(
                top_words_in_large_file(path, n, rng.randint(1, 4)),
                expected,
                repr(text),
            )
            self.assertEqual(
                top_words_except(path, n, ["A", "b"]),
                brute_top(text, n, ("a", "b")),
                repr(text),
            )
            pieces, start = [], 0
            while start < size:
                end = start + rng.randint(1, 6)
                pieces.append(text[start:end])
                start = end
            self.assertEqual(top_words_in_chunks(pieces, n), expected, pieces)


if __name__ == "__main__":
    unittest.main()
