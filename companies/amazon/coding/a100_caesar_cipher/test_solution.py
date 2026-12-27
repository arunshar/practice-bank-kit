"""Tests for a100: Caesar cipher that keeps letter case."""
import random
import unittest

from solution import caesar_shift, caesar_shift_chunks, caesar_shift_long, caesar_unshift

EXAMPLES = [
    ("Hello, World!", 3, "Khoor, Zruog!"),
    ("xyz XYZ", 3, "abc ABC"),
    ("abc", -1, "zab"),
    ("Route 66", 29, "Urxwh 66"),
    ("Az", 26, "Az"),
    ("", 5, ""),
]
BAD_SHIFTS = [1.0, "3", None, True, False]


def one_step(char):
    """Move one character forward by one place."""
    if char == "z":
        return "a"
    if char == "Z":
        return "A"
    if char in "abcdefghijklmnopqrstuvwxy" or char in "ABCDEFGHIJKLMNOPQRSTUVWXY":
        return chr(ord(char) + 1)
    return char


def brute_force(text, shift):
    """Take single steps. Backward steps are replaced by 25 forward steps each."""
    steps = shift if shift >= 0 else -shift * 25
    for _ in range(steps):
        text = "".join(one_step(char) for char in text)
    return text


def join_chunks(text, shift):
    """Run the piece version on pieces of three characters and join the result."""
    pieces = [text[i:i + 3] for i in range(0, len(text), 3)]
    return "".join(caesar_shift_chunks(pieces, shift))


FORWARD = [caesar_shift, caesar_shift_long, join_chunks]


class ForwardTests(unittest.TestCase):
    def check(self, text, shift, expected):
        for function in FORWARD:
            with self.subTest(function=function.__name__, text=text[:30], shift=shift):
                self.assertEqual(function(text, shift), expected)

    def test_examples(self):
        for text, shift, expected in EXAMPLES:
            self.check(text, shift, expected)

    def test_wrap_boundaries(self):
        self.check("azAZ", 1, "baBA")
        self.check("azAZ", -1, "zyZY")
        self.check("azAZ", 25, "zyZY")
        self.check("azAZ", -25, "baBA")

    def test_whole_alphabet_wraps_within_its_case(self):
        self.check("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 13, "NOPQRSTUVWXYZABCDEFGHIJKLM")
        self.check("abcdefghijklmnopqrstuvwxyz", 13, "nopqrstuvwxyzabcdefghijklm")

    def test_full_turns_change_nothing(self):
        for shift in (0, 26, -26, 52, 26 * 10**20, -26 * 10**20):
            self.check("The Quick Brown Fox, 42", shift, "The Quick Brown Fox, 42")

    def test_very_large_shifts(self):
        self.check("xyz", 26 * 10**20 + 3, "abc")
        self.check("abc", -26 * 10**20 - 3, "xyz")

    def test_ascii_neighbors_of_the_letters_stay(self):
        # These characters sit just outside the two letter ranges.
        self.check("@[`{", 1, "@[`{")
        self.check("0123456789 \t\n!~\x00", 7, "0123456789 \t\n!~\x00")

    def test_non_ascii_letters_stay(self):
        # Accented, Greek, sharp s, full-width A, Kelvin sign, long s, dotted capital I, emoji.
        text = "\u00e9\u00c9\u03b1\u03a9\u00df\uff21\u212a\u017f\u0130\U0001f600"
        self.check(text, 5, text)
        self.check("caf\u00e9", 1, "dbg\u00e9")

    def test_non_ascii_digits_and_combining_marks_stay(self):
        # Arabic-Indic three, superscript two, Roman numeral one, circled a.
        self.check("\u0663\u00b2\u2160\u24d0", 9, "\u0663\u00b2\u2160\u24d0")
        # A plain e followed by a combining accent: only the e moves.
        self.check("e\u0301", 1, "f\u0301")

    def test_every_letter_and_shift(self):
        for start in ("A", "a"):
            letters = [chr(ord(start) + i) for i in range(26)]
            for shift in range(-27, 28):
                expected = "".join(letters[(i + shift) % 26] for i in range(26))
                self.check("".join(letters), shift, expected)

    def test_long_text(self):
        self.check("aZ9" * 50_000, 1, "bA9" * 50_000)

    def test_invalid_shift(self):
        for function in FORWARD + [caesar_unshift]:
            for shift in BAD_SHIFTS:
                for text in ("abc", ""):
                    with self.subTest(function=function.__name__, shift=shift, text=text):
                        with self.assertRaises(ValueError):
                            function(text, shift)

    def test_random_against_brute_force(self):
        rng = random.Random(100)
        characters = "abcmnxyzABCMNXYZ 09@[`{\u00e9"
        for _ in range(400):
            text = "".join(rng.choice(characters) for _ in range(rng.randint(0, 12)))
            shift = rng.randint(-60, 60)
            self.check(text, shift, brute_force(text, shift))


class UnshiftTests(unittest.TestCase):
    def test_examples_backward(self):
        for text, shift, shifted in EXAMPLES:
            with self.subTest(text=text, shift=shift):
                self.assertEqual(caesar_unshift(shifted, shift), text)

    def test_round_trip(self):
        text = "The Quick Brown Fox Jumps Over 13 Lazy Dogs. \u00e9"
        for shift in range(-80, 81):
            with self.subTest(shift=shift):
                self.assertEqual(caesar_unshift(caesar_shift(text, shift), shift), text)


class ChunkTests(unittest.TestCase):
    def test_one_output_piece_per_input_piece(self):
        self.assertEqual(list(caesar_shift_chunks(["xy", "", "Z!"], 3)), ["ab", "", "C!"])
        self.assertEqual(list(caesar_shift_chunks([], 3)), [])

    def test_bad_shift_fails_at_the_call(self):
        with self.assertRaises(ValueError):
            caesar_shift_chunks(["abc"], "3")

    def test_pieces_are_read_only_when_needed(self):
        read = []

        def source():
            for piece in ("a", "b", "c"):
                read.append(piece)
                yield piece

        result = iter(caesar_shift_chunks(source(), 1))
        self.assertEqual(read, [])
        self.assertEqual(next(result), "b")
        self.assertEqual(read, ["a"])
        self.assertEqual(list(result), ["c", "d"])


if __name__ == "__main__":
    unittest.main()
