import random
import string
import unittest

from solution import (
    iter_reverse_alphanumeric_runs,
    reverse_across_fixed,
    reverse_alphanumeric_runs,
    reverse_alphanumeric_runs_in_place,
    reverse_runs_where,
)

SOURCE_IN = "Hello! 2026!!! Let's dance!!!"
SOURCE_OUT = "olleH! 6202!!! teL's ecnad!!!"
ALNUM = set(string.ascii_letters + string.digits)
# The ASCII neighbors of each accepted range, plus characters outside ASCII.
POOL = "abzABZ0189" + "/:@[`{" + " '!_" + "\u00e9\u0663\u00b2\u96ea"

CASES = [
    (SOURCE_IN, SOURCE_OUT),
    ("abc123", "321cba"),
    ("  ab  cd", "  ba  dc"),
    ("snake_case", "ekans_esac"),
    ("?!  ...", "?!  ..."),
    ("", ""),
    ("a", "a"),
    ("!", "!"),
    ("ab", "ba"),
    ("ab!", "ba!"),
    ("!ab", "!ba"),
    ("a-b", "a-b"),
    ("ab-cd", "ba-dc"),
    ("ab\ncd\tef", "ba\ndc\tfe"),
]


def brute(text, accepted=ALNUM):
    """For each index, find its run by scanning and read the mirror index."""
    out = []
    for i, char in enumerate(text):
        if char not in accepted:
            out.append(char)
            continue
        lo = hi = i
        while lo > 0 and text[lo - 1] in accepted:
            lo -= 1
        while hi + 1 < len(text) and text[hi + 1] in accepted:
            hi += 1
        out.append(text[lo + hi - i])
    return "".join(out)


def brute_across(text):
    stack = [c for c in text if c in ALNUM]
    return "".join(stack.pop() if c in ALNUM else c for c in text)


def random_text(rng, limit=14):
    return "".join(rng.choice(POOL) for _ in range(rng.randint(0, limit)))


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(reverse_alphanumeric_runs(SOURCE_IN), SOURCE_OUT)

    def test_cases(self):
        for text, want in CASES:
            with self.subTest(text=text):
                self.assertEqual(reverse_alphanumeric_runs(text), want)

    def test_every_ascii_character(self):
        for code in range(128):
            char = chr(code)
            want = "2" + char + "1" if char in ALNUM else "1" + char + "2"
            with self.subTest(code=code):
                self.assertEqual(reverse_alphanumeric_runs("1" + char + "2"), want)

    def test_non_ascii_characters_stay_fixed(self):
        # An accented letter, an Arabic digit, a superscript two, a CJK letter.
        for char in "\u00e9\u0663\u00b2\u96ea":
            with self.subTest(char=char):
                self.assertEqual(
                    reverse_alphanumeric_runs("ab" + char + "cd"), "ba" + char + "dc"
                )

    def test_unusual_code_points_split_runs(self):
        # A combining accent, a full-width digit, an emoji, a NUL and a lone surrogate.
        for char in "\u0301\uff11\U0001f600\x00\ud800":
            with self.subTest(code=ord(char)):
                self.assertEqual(
                    reverse_alphanumeric_runs(char + "ab1" + char + "Cd" + char),
                    char + "1ba" + char + "dC" + char)

    def test_even_and_odd_run_lengths(self):
        for size in range(1, 30):
            run = (string.ascii_letters + string.digits)[-size:]
            self.assertEqual(reverse_alphanumeric_runs("." + run + "."),
                             "." + run[::-1] + ".")

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(4000):
            text = random_text(rng)
            got = reverse_alphanumeric_runs(text)
            self.assertEqual(got, brute(text), text)
            self.assertEqual(reverse_alphanumeric_runs(got), text)

    def test_large_inputs(self):
        self.assertEqual(
            reverse_alphanumeric_runs("a" * 200000 + "b"), "b" + "a" * 200000
        )
        self.assertEqual(reverse_alphanumeric_runs("ab " * 70000), "ba " * 70000)

    def test_wrong_type(self):
        for bad in (None, 12, b"ab", ["a", "b"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reverse_alphanumeric_runs(bad)


class InPlaceTests(unittest.TestCase):
    def test_changes_the_same_list_and_returns_none(self):
        for text, want in CASES:
            chars = list(text)
            with self.subTest(text=text):
                self.assertIsNone(reverse_alphanumeric_runs_in_place(chars))
                self.assertEqual(chars, list(want))

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(1000):
            text = random_text(rng)
            chars = list(text)
            reverse_alphanumeric_runs_in_place(chars)
            self.assertEqual("".join(chars), brute(text))

    def test_bad_list_is_left_unchanged(self):
        for bad_item in ("xy", "", 5, None):
            chars = ["a", "b", " ", bad_item]
            before = list(chars)
            with self.subTest(bad_item=bad_item):
                with self.assertRaises(ValueError):
                    reverse_alphanumeric_runs_in_place(chars)
                self.assertEqual(chars, before)

    def test_wrong_container(self):
        for bad in ("ab", ("a", "b"), None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reverse_alphanumeric_runs_in_place(bad)


class StreamTests(unittest.TestCase):
    def test_every_two_way_cut(self):
        for cut in range(len(SOURCE_IN) + 1):
            chunks = [SOURCE_IN[:cut], SOURCE_IN[cut:]]
            with self.subTest(cut=cut):
                self.assertEqual(
                    "".join(iter_reverse_alphanumeric_runs(chunks)), SOURCE_OUT
                )

    def test_random_cuts(self):
        rng = random.Random(35)
        for _ in range(1500):
            chunks = [random_text(rng, 5) for _ in range(rng.randint(0, 6))]
            pieces = list(iter_reverse_alphanumeric_runs(chunks))
            self.assertEqual("".join(pieces), brute("".join(chunks)))
            self.assertNotIn("", pieces)

    def test_no_input(self):
        self.assertEqual(list(iter_reverse_alphanumeric_runs([])), [])
        self.assertEqual(list(iter_reverse_alphanumeric_runs(["", ""])), [])

    def test_output_is_as_early_as_possible(self):
        given = []

        def feed():
            for chunk in ["ab!cd", "ef", " ", "gh"]:
                given.append(chunk)
                yield chunk

        seen = {}
        for piece in iter_reverse_alphanumeric_runs(feed()):
            seen[len(given)] = seen.get(len(given), "") + piece
        # The run cdef can end only at chunk 3, and gh ends with the stream.
        self.assertEqual(seen, {1: "ba!", 3: "fedc ", 4: "hg"})

    def test_bad_chunk(self):
        stream = iter_reverse_alphanumeric_runs(["a ", None])
        self.assertEqual(next(stream), "a ")
        with self.assertRaises(ValueError):
            next(stream)


class CustomRuleTests(unittest.TestCase):
    def test_apostrophe_joins(self):
        def rule(char):
            return char in ALNUM or char == "'"

        self.assertEqual(reverse_runs_where("Let's dance!", rule), "s'teL ecnad!")

    def test_unicode_rule(self):
        self.assertEqual(reverse_runs_where("caf\u00e9 ok", str.isalnum), "\u00e9fac ko")

    def test_all_or_nothing(self):
        self.assertEqual(reverse_runs_where("a b!", lambda c: True), "!b a")
        self.assertEqual(reverse_runs_where("a b!", lambda c: False), "a b!")

    def test_random_against_brute_force(self):
        rng = random.Random(36)
        for _ in range(1000):
            text = random_text(rng)
            accepted = set(rng.sample(POOL, 8))
            got = reverse_runs_where(text, lambda c: c in accepted)
            self.assertEqual(got, brute(text, accepted))

    def test_wrong_arguments(self):
        with self.assertRaises(ValueError):
            reverse_runs_where(None, str.isalnum)
        with self.assertRaises(ValueError):
            reverse_runs_where("", None)


class AcrossTests(unittest.TestCase):
    def test_examples(self):
        for text, want in [
            (SOURCE_IN, "ecnad! steL!!! 620'2 olleH!!!"),
            ("Let's", "ste'L"),
            ("ab-cd", "dc-ba"),
            ("", ""),
            ("!?", "!?"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(reverse_across_fixed(text), want)

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(2000):
            text = random_text(rng)
            self.assertEqual(reverse_across_fixed(text), brute_across(text))

    def test_wrong_type(self):
        with self.assertRaises(ValueError):
            reverse_across_fixed(["a"])


if __name__ == "__main__":
    unittest.main()
