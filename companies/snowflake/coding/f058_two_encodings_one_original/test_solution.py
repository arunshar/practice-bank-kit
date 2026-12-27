import random
import unittest

from solution import (
    find_shared_original,
    is_encoding_of,
    share_original,
    share_original_whole_numbers,
)


def readings(text, split=True):
    """Every way to read text, as lists of letters with None for a free spot."""
    if not text:
        return [[]]
    if text[0] not in "123456789":
        return [[text[0]] + rest for rest in readings(text[1:], split)]
    run = 1
    while run < len(text) and text[run] in "123456789":
        run += 1
    sizes = range(1, run + 1) if split else [run]
    return [
        [None] * int(text[:size]) + rest
        for size in sizes
        for rest in readings(text[size:], split)
    ]


def brute_share(s1, s2, split=True):
    right = readings(s2, split)
    return any(
        len(a) == len(b)
        and all(x is None or y is None or x == y for x, y in zip(a, b))
        for a in readings(s1, split)
        for b in right
    )


def brute_encodes(original, encoded):
    return any(
        len(r) == len(original)
        and all(x is None or x == y for x, y in zip(r, original))
        for r in readings(encoded)
    )


def random_encoded(rng, max_len, letters="ab", digits="123456789"):
    out = ""
    run = 0
    for _ in range(rng.randint(0, max_len)):
        if run < 3 and rng.random() < 0.5:
            out += rng.choice(digits)
            run += 1
        else:
            out += rng.choice(letters)
            run = 0
    return out


def random_encoding(rng, original):
    """Encode original at random. Retry until the result obeys the rules."""
    while True:
        out, pos = "", 0
        while pos < len(original):
            if rng.random() < 0.5:
                out += original[pos]
                pos += 1
            else:
                size = rng.randint(1, min(15, len(original) - pos))
                out += str(size)
                pos += size
        runs = "".join(c if c in "0123456789" else " " for c in out).split()
        if "0" not in out and all(len(r) <= 3 for r in runs):
            return out


EXAMPLES = [
    ("internationalization", "i18n", True),
    ("l123e", "44", True),
    ("a5b", "c5b", False),
    ("112s", "g841", True),
    ("ab", "a2", False),
    ("a1", "1b", True),
    ("12", "abc", True),
    ("12", "abcd", False),
    ("a1c", "1b1", True),
    ("a1c", "2d", False),
]


class ShareOriginalTest(unittest.TestCase):
    def test_examples(self):
        for s1, s2, expected in EXAMPLES:
            with self.subTest(s1=s1, s2=s2):
                self.assertIs(share_original(s1, s2), expected)
                self.assertIs(share_original(s2, s1), expected)
                self.assertIs(brute_share(s1, s2), expected)

    def test_empty(self):
        self.assertTrue(share_original("", ""))
        self.assertFalse(share_original("", "a"))
        self.assertFalse(share_original("1", ""))

    def test_exact_end_and_one_off(self):
        self.assertTrue(share_original("3", "abc"))
        self.assertFalse(share_original("3", "ab"))
        self.assertFalse(share_original("3", "abcd"))
        self.assertTrue(share_original("999", "999"))
        self.assertTrue(share_original("999", "a998"))
        self.assertFalse(share_original("a999", "999"))

    def test_letter_after_gap_must_match(self):
        self.assertTrue(share_original("2x", "ab1"))
        self.assertTrue(share_original("2x", "abx"))
        self.assertFalse(share_original("2x", "aby"))

    def test_middle_split_is_considered(self):
        # The lengths 24, 15, 6 and 123 come from 1+23, 12+3, 1+2+3 and 123.
        self.assertTrue(share_original("123", "a" * 24))
        self.assertTrue(share_original("123", "a" * 15))
        self.assertTrue(share_original("123", "a" * 6))
        self.assertTrue(share_original("123", "a" * 123))
        self.assertFalse(share_original("123", "a" * 33))

    def test_both_ends_reached_with_different_lengths(self):
        self.assertFalse(share_original("1", "2"))
        self.assertFalse(share_original("a9", "a8"))
        self.assertFalse(share_original("99", "17"))  # {18, 99} and {8, 17}
        self.assertTrue(share_original("99", "a89"))  # both can cover 18

    def test_every_pair_agrees_but_not_all_three(self):
        # 12, 21 and 129 agree in pairs, at the lengths 3, 12 and 21.
        for s1, s2, size in (("12", "21", 3), ("12", "129", 12), ("21", "129", 21)):
            self.assertTrue(share_original(s1, s2))
            self.assertEqual(len(find_shared_original(s1, s2)), size)
        for size in range(1, 131):
            text = "a" * size
            self.assertFalse(all(is_encoding_of(text, s) for s in ("12", "21", "129")))

    def test_letters_are_not_limited_to_a_to_z(self):
        self.assertTrue(share_original("A-é", "1-1"))
        self.assertFalse(share_original("a", "A"))
        # An Arabic-Indic three and a superscript two are plain letters here.
        self.assertFalse(share_original("\u0663", "abc"))
        self.assertTrue(share_original("\u0663", "1"))
        self.assertTrue(share_original("\u00b2", "1"))

    def test_invalid_input(self):
        checks = (
            share_original,
            find_shared_original,
            share_original_whole_numbers,
        )
        for bad in ("0", "a10", "1234", None, 12):
            for check in checks:
                with self.subTest(bad=bad, check=check.__name__):
                    with self.assertRaises(ValueError):
                        check(bad, "a")
                    with self.assertRaises(ValueError):
                        check("a", bad)
        self.assertTrue(share_original("999a999", "999a999"))

    def test_random_against_brute(self):
        rng = random.Random(58)
        seen = {True: 0, False: 0}
        for _ in range(4000):
            digits = rng.choice(["12", "123", "123456789"])
            s1 = random_encoded(rng, 7, digits=digits)
            s2 = random_encoded(rng, 7, digits=digits)
            expected = brute_share(s1, s2)
            seen[expected] += 1
            self.assertIs(share_original(s1, s2), expected, (s1, s2))
        self.assertGreater(min(seen.values()), 200)

    def test_two_encodings_of_one_string(self):
        rng = random.Random(2060)
        for _ in range(500):
            original = "".join(
                rng.choice("abc") for _ in range(rng.randint(0, 40))
            )
            s1 = random_encoding(rng, original)
            s2 = random_encoding(rng, original)
            self.assertTrue(share_original(s1, s2), (original, s1, s2))

    def test_large_inputs(self):
        s1 = "987a" * 10
        s2 = "b978" * 9 + "b97c"
        self.assertFalse(share_original(s1, s2))
        # Long inputs must not hit a recursion limit.
        self.assertTrue(share_original("a" * 5000, "a" * 5000))
        self.assertFalse(share_original("a" * 5000, "a" * 4999 + "b"))


class FindSharedOriginalTest(unittest.TestCase):
    def test_forced_answers(self):
        self.assertEqual(find_shared_original("a1c", "1b1"), "abc")
        self.assertEqual(find_shared_original("a1", "a1", "z"), "az")
        self.assertEqual(
            find_shared_original("i18n", "internationalization"),
            "internationalization",
        )
        self.assertEqual(find_shared_original("", ""), "")
        self.assertIsNone(find_shared_original("ab", "a2"))

    def test_bad_filler(self):
        for filler in ("", "ab", "7", None):
            with self.assertRaises(ValueError):
                find_shared_original("1", "1", filler)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(2000):
            s1 = random_encoded(rng, 7, digits="1234")
            s2 = random_encoded(rng, 7, digits="1234")
            found = find_shared_original(s1, s2)
            if brute_share(s1, s2):
                self.assertIsNotNone(found, (s1, s2))
                self.assertTrue(brute_encodes(found, s1), (s1, s2, found))
                self.assertTrue(brute_encodes(found, s2), (s1, s2, found))
            else:
                self.assertIsNone(found, (s1, s2))


class IsEncodingOfTest(unittest.TestCase):
    def test_small(self):
        self.assertTrue(is_encoding_of("internationalization", "i18n"))
        self.assertTrue(is_encoding_of("abc", "12"))
        self.assertTrue(is_encoding_of("abc", "111"))
        self.assertFalse(is_encoding_of("abc", "4"))
        self.assertFalse(is_encoding_of("abc", "2"))
        self.assertFalse(is_encoding_of("abc", "2d"))
        self.assertTrue(is_encoding_of("", ""))
        self.assertFalse(is_encoding_of("", "1"))
        self.assertFalse(is_encoding_of("a", ""))

    def test_invalid(self):
        for original, encoded in (("a1", "2"), ("a", "0"), (None, "1")):
            with self.assertRaises(ValueError):
                is_encoding_of(original, encoded)

    def test_random(self):
        rng = random.Random(11)
        for _ in range(3000):
            original = "".join(
                rng.choice("ab") for _ in range(rng.randint(0, 14))
            )
            encoded = random_encoded(rng, 6, digits="1234")
            self.assertIs(
                is_encoding_of(original, encoded),
                brute_encodes(original, encoded),
                (original, encoded),
            )


class WholeNumbersTest(unittest.TestCase):
    def test_small(self):
        self.assertFalse(share_original_whole_numbers("12", "abc"))
        self.assertTrue(share_original_whole_numbers("12", "a" * 12))
        self.assertTrue(share_original_whole_numbers("i18n", "i5a12n"))
        # 123 has 123 characters here, so l123e has 125 and 44 has 44.
        self.assertFalse(share_original_whole_numbers("l123e", "44"))
        self.assertTrue(share_original_whole_numbers("", ""))

    def test_random(self):
        rng = random.Random(408)
        seen = {True: 0, False: 0}
        for _ in range(3000):
            s1 = random_encoded(rng, 5, digits="12")
            s2 = random_encoded(rng, 5, digits="12")
            expected = brute_share(s1, s2, split=False)
            seen[expected] += 1
            self.assertIs(
                share_original_whole_numbers(s1, s2), expected, (s1, s2)
            )
        self.assertGreater(min(seen.values()), 100)


if __name__ == "__main__":
    unittest.main()
