"""Tests for p130. Run: practicebank test p130 --target solution"""
import itertools
import random
import unittest

from solution import (
    LongestUniqueStream,
    answer_for_line,
    longest_at_most_k_copies,
    longest_unique_length,
    longest_unique_length_alt,
    longest_unique_length_ascii,
    longest_unique_substring,
)

# (input, best length, leftmost best piece)
SOURCE_EXAMPLES = [
    ("zxyzxyz", 3, "zxy"),  # the source names "xyz", which starts later and is equally long
    ("xxxx", 1, "x"),
]
OWN_EXAMPLES = [
    ("abcabcbb", 3, "abc"),
    ("pwwkew", 3, "wke"),
    ("", 0, ""),
    (" ", 1, " "),
    ("a", 1, "a"),
    ("ab", 2, "ab"),
    ("aa", 1, "a"),
    ("abba", 2, "ab"),  # the old copy of "a" lies before the window
    ("dvdf", 3, "vdf"),  # the window keeps "v" after the repeat of "d"
    ("tmmzuxt", 5, "mzuxt"),  # an old copy outside the window must be ignored
    ("abcda", 4, "abcd"),  # the repeat is the leftmost character of the window
    ("aA", 2, "aA"),
    ("a b a", 3, "a b"),
    ("aab~ !b", 5, "ab~ !"),
]
ASCII_EXAMPLES = SOURCE_EXAMPLES + OWN_EXAMPLES


def brute_piece(s, k=1):
    """Check every piece. Return the leftmost longest one with at most k copies of each character."""
    best = ""
    for start in range(len(s)):
        for end in range(start + 1, len(s) + 1):
            piece = s[start:end]
            if len(piece) > len(best) and all(piece.count(ch) <= k for ch in piece):
                best = piece
    return best


def random_texts(seed, rounds, alphabets, max_length):
    rng = random.Random(seed)
    for _ in range(rounds):
        alphabet = rng.choice(alphabets)
        yield "".join(rng.choice(alphabet) for _ in range(rng.randint(0, max_length)))


class BaseProblem(unittest.TestCase):
    def test_source_examples(self):
        for s, length, _ in SOURCE_EXAMPLES:
            self.assertEqual(longest_unique_length(s), length, repr(s))

    def test_own_examples(self):
        for s, length, _ in OWN_EXAMPLES:
            self.assertEqual(longest_unique_length(s), length, repr(s))

    def test_all_printable_ascii(self):
        printable = "".join(chr(c) for c in range(32, 127))
        self.assertEqual(longest_unique_length(printable), 95)
        self.assertEqual(longest_unique_length(printable * 3), 95)

    def test_characters_outside_ascii(self):
        self.assertEqual(longest_unique_length("\u00e9e\u00e9"), 2)
        self.assertEqual(longest_unique_length("\u4f60\u597d\u4f60\u4eec"), 3)
        # "e" plus a combining accent is two code points, so two copies hold a repeat.
        self.assertEqual(longest_unique_length("e\u0301e\u0301"), 2)

    def test_largest_stated_size(self):
        printable = "".join(chr(c) for c in range(32, 127))
        self.assertEqual(longest_unique_length((printable * 11)[:1000]), 95)
        self.assertEqual(longest_unique_length(" " * 1000), 1)

    def test_random_against_brute_force(self):
        for s in random_texts(12, 1500, ["ab", "abc", "abcdef", "aA 1~\u00e9z"], 14):
            self.assertEqual(longest_unique_length(s), len(brute_piece(s)), repr(s))

    def test_large_inputs(self):
        self.assertEqual(longest_unique_length("a" * 100_000), 1)
        distinct = "".join(chr(0x10000 + i) for i in range(50_000))
        self.assertEqual(longest_unique_length(distinct), 50_000)
        self.assertEqual(longest_unique_length(distinct + distinct), 50_000)


class ProgramForm(unittest.TestCase):
    def test_line_endings(self):
        for line in ("abcabcbb", "abcabcbb\n", "abcabcbb\r\n"):
            self.assertEqual(answer_for_line(line), 3, repr(line))

    def test_empty_line(self):
        for line in ("", "\n", "\r\n"):
            self.assertEqual(answer_for_line(line), 0, repr(line))

    def test_outer_spaces_count(self):
        self.assertEqual(answer_for_line(" ab\n"), 3)
        self.assertEqual(answer_for_line("ab \n"), 3)
        self.assertEqual(answer_for_line(" \n"), 1)

    def test_more_than_one_line_is_rejected(self):
        for line in ("ab\ncd", "ab\n\n", "a\rb\n"):
            with self.assertRaises(ValueError, msg=repr(line)):
                answer_for_line(line)

    def test_lone_carriage_return_is_rejected(self):
        for line in ("\r", "ab\r", "ab\r\r\n"):
            with self.assertRaises(ValueError, msg=repr(line)):
                answer_for_line(line)


class Variants(unittest.TestCase):
    def test_alt_and_ascii_examples(self):
        for s, length, _ in ASCII_EXAMPLES:
            self.assertEqual(longest_unique_length_alt(s), length, repr(s))
            self.assertEqual(longest_unique_length_ascii(s), length, repr(s))

    def test_alt_and_ascii_random(self):
        for s in random_texts(34, 1000, ["ab", "abcd", "aA 1~\x00\x7f"], 14):
            expected = len(brute_piece(s))
            self.assertEqual(longest_unique_length_alt(s), expected, repr(s))
            self.assertEqual(longest_unique_length_ascii(s), expected, repr(s))

    def test_alt_large_input(self):
        distinct = "".join(chr(0x10000 + i) for i in range(50_000))
        self.assertEqual(longest_unique_length_alt(distinct + distinct), 50_000)

    def test_ascii_border(self):
        self.assertEqual(longest_unique_length_ascii("\x00\x7f\x00"), 2)
        for s in ("\x80", "ab\u00e9", "\u4f60"):
            with self.assertRaises(ValueError, msg=repr(s)):
                longest_unique_length_ascii(s)

    def test_substring_examples_and_ties(self):
        for s, _, piece in ASCII_EXAMPLES:
            self.assertEqual(longest_unique_substring(s), piece, repr(s))

    def test_substring_random_is_leftmost(self):
        for s in random_texts(56, 1000, ["ab", "abc", "abcdef"], 14):
            self.assertEqual(longest_unique_substring(s), brute_piece(s), repr(s))

    def test_k_copies_small(self):
        cases = [("aaabb", 2, 4), ("aaabb", 1, 2), ("aaabb", 3, 5), ("aaa", 2, 2),
                 ("abcabc", 0, 0), ("", 0, 0), ("", 5, 0), ("abab", 9, 4)]
        for s, k, expected in cases:
            self.assertEqual(longest_at_most_k_copies(s, k), expected, repr((s, k)))

    def test_k_copies_rejects_negative(self):
        for s in ("", "abc"):
            with self.assertRaises(ValueError, msg=repr(s)):
                longest_at_most_k_copies(s, -1)

    def test_k_copies_random(self):
        for s in random_texts(78, 600, ["ab", "abc", "abcdef"], 14):
            for k in range(4):
                self.assertEqual(longest_at_most_k_copies(s, k), len(brute_piece(s, k)), repr((s, k)))


class Stream(unittest.TestCase):
    def test_piece_crosses_chunk_borders(self):
        stream = LongestUniqueStream()
        answers = [stream.feed(chunk) for chunk in ("ab", "", "cd", "a", "e")]
        self.assertEqual(answers, [2, 2, 4, 4, 5])

    def test_nothing_received(self):
        self.assertEqual(LongestUniqueStream().feed(""), 0)

    def test_streams_do_not_share_state(self):
        first, second = LongestUniqueStream(), LongestUniqueStream()
        first.feed("abc")
        self.assertEqual(second.feed("a"), 1)

    def test_random_chunks_match_every_prefix(self):
        rng = random.Random(90)
        for s in random_texts(91, 400, ["ab", "abc", "abcdef"], 14):
            stream = LongestUniqueStream()
            done = 0
            while done < len(s):
                size = rng.randint(0, 4)
                answer = stream.feed(s[done:done + size])
                done = min(len(s), done + size)
                self.assertEqual(answer, len(brute_piece(s[:done])), repr((s, done)))


class Adversarial(unittest.TestCase):
    def test_digits_outside_ascii_are_different_characters(self):
        # int() reads all three as 1, but their code points differ.
        ones = "1\u0661\uff11"
        self.assertEqual(longest_unique_length(ones + ones), 3)
        self.assertEqual(longest_unique_length_alt(ones + ones), 3)
        self.assertEqual(longest_unique_substring(ones + ones), ones)
        for digit in ones[1:]:
            with self.assertRaises(ValueError):
                longest_unique_length_ascii("1" + digit)

    def test_stale_copies_of_every_character(self):
        # After the double "z", every other character has an old copy before the window.
        s = "abcdefghijzz" + "jihgfedcba"
        for function in (longest_unique_length, longest_unique_length_alt, longest_unique_length_ascii):
            self.assertEqual(function(s), 11, function.__name__)
        self.assertEqual(longest_unique_substring(s), "abcdefghijz")

    def test_full_ascii_table_at_the_length_limit(self):
        table = "".join(chr(c) for c in range(128))
        s = (table * 800)[:100_000]
        for function in (longest_unique_length, longest_unique_length_alt, longest_unique_length_ascii):
            self.assertEqual(function(s), 128, function.__name__)
        self.assertEqual(longest_at_most_k_copies(s, 3), 384)
        self.assertEqual(LongestUniqueStream().feed(s), 128)

    def test_every_short_text_over_four_characters(self):
        for size in range(7):
            for letters in itertools.product("ab c", repeat=size):
                s = "".join(letters)
                piece = brute_piece(s)
                self.assertEqual(longest_unique_length(s), len(piece), repr(s))
                self.assertEqual(longest_unique_length_alt(s), len(piece), repr(s))
                self.assertEqual(longest_unique_length_ascii(s), len(piece), repr(s))
                self.assertEqual(longest_unique_substring(s), piece, repr(s))
                self.assertEqual(answer_for_line(s), len(piece), repr(s))

    def test_text_followed_by_its_reverse(self):
        # After the middle, every step meets a copy that is one place further back.
        printable = "".join(chr(c) for c in range(32, 127))
        s = printable + printable[::-1]
        for function in (longest_unique_length, longest_unique_length_alt, longest_unique_length_ascii):
            self.assertEqual(function(s), 95, function.__name__)
        self.assertEqual(longest_unique_substring(s), printable)
        stream = LongestUniqueStream()
        self.assertEqual([stream.feed(printable), stream.feed(printable[::-1] + "\t")], [95, 96])

    def test_k_copies_limit_is_reached_exactly(self):
        self.assertEqual(longest_at_most_k_copies("a" * 9, 9), 9)
        self.assertEqual(longest_at_most_k_copies("a" * 9, 8), 8)
        self.assertEqual(longest_at_most_k_copies("a" * 9, 10), 9)


if __name__ == "__main__":
    unittest.main()
