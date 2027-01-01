"""Tests for p117. The slow reference below rewrites one innermost group at a time."""
import itertools
import random
import re
import unittest

from solution import char_at, decode_mixed, decode_string, decoded_length

SOURCE_EXAMPLES = [
    ("3[a]2[bc]", "aaabcbc"),
    ("3[a2[c]]", "accaccacc"),
    ("2[abc]3[cd]ef", "abcabccdcdcdef"),
]
OUR_EXAMPLES = [
    ("abc", "abc"),
    ("12[ab]", "ab" * 12),
    ("1[a]", "a"),
    ("2[2[2[z]]y]", "zzzzyzzzzy"),
    ("10[2[a]]b", "a" * 20 + "b"),
    ("300[a]", "a" * 300),
]
# Wrong in every function of this entry.
MALFORMED = [
    "3", "a3", "[", "]", "[a]", "a[b]", "2[", "2[a", "2[a]]", "a]", "2]", "2[4]",
    "2[a]3", "0[a]", "00[a]", "2[0[a]]", "-1[a]", "2 [a]", "2[a b]", " ", "A", "2[B]",
    "2(a)", "\u0662[a]", "\u00b2[a]", "\u00e9", "2[a\n]", "2[[a]]",
]


def slow_decode(s):
    """Rewrite the leftmost innermost group until no group is left."""
    group = re.compile(r"([0-9]+)\[([a-z]*)\]")
    while True:
        match = group.search(s)
        if match is None:
            break
        count = int(match.group(1))
        if count == 0:
            raise ValueError("malformed")
        s = s[: match.start()] + match.group(2) * count + s[match.end():]
    if re.fullmatch(r"[a-z]*", s) is None:
        raise ValueError("malformed")
    return s


def slow_mixed(s):
    """Write out the counts that stand before one letter, then decode the rest."""
    def repeat(match):
        if int(match.group(1)) == 0:
            raise ValueError("malformed")
        return match.group(2) * int(match.group(1))

    return slow_decode(re.sub(r"([0-9]+)([a-z])", repeat, s))


def random_encoded(rng, depth):
    parts = []
    for _ in range(rng.randint(0, 3)):
        if depth == 0 or rng.random() < 0.4:
            parts.append("".join(rng.choice("abc") for _ in range(rng.randint(1, 3))))
        else:
            count = rng.choice(["1", "2", "3", "03", "11"])
            parts.append(f"{count}[{random_encoded(rng, depth - 1)}]")
    return "".join(parts)


class DecodeTests(unittest.TestCase):
    def test_examples(self):
        for s, expected in SOURCE_EXAMPLES + OUR_EXAMPLES:
            for fn in (decode_string, decode_mixed):
                with self.subTest(fn=fn.__name__, s=s):
                    self.assertEqual(fn(s), expected)

    def test_empty_parts_and_leading_zeros(self):
        for s, expected in [("", ""), ("2[]", ""), ("2[3[]a]", "aa"),
                            ("9" * 30 + "[]b", "b"), ("007[a]", "a" * 7)]:
            with self.subTest(s=s):
                self.assertEqual(decode_string(s), expected)

    def test_length_of_a_count(self):
        self.assertEqual(decode_string("1" * 4300 + "[]a"), "a")
        for fn in (decode_string, decode_mixed, decoded_length):
            with self.assertRaises(ValueError):
                fn("1" * 4301 + "[]a")

    def test_largest_output_of_the_source(self):
        self.assertEqual(decode_string("250[200[ab]]"), "ab" * 50_000)
        self.assertEqual(len(decode_string("10[10[10[10[10[a]]]]]")), 10**5)

    def test_malformed(self):
        for s in MALFORMED + ["3a", "2[3a]", None, 5, b"2[a]", ["a"]]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                decode_string(s)

    def test_deep_nesting(self):
        depth = 50_000
        self.assertEqual(decode_string("1[" * depth + "a" + "]" * depth), "a")
        wide = "1[" * depth + "2[a]" * 20_000 + "]" * depth
        self.assertEqual(decode_string(wide), "a" * 40_000)

    def test_every_short_string(self):
        for size in range(7):
            for chars in itertools.product("a20[]", repeat=size):
                self.compare("".join(chars), decode_string, slow_decode)
                self.compare("".join(chars), decode_mixed, slow_mixed)

    def test_random_raw_strings(self):
        rng = random.Random(117)
        parts = ["a", "bc", "2[", "3[", "]", "]", "[", "10", "0", "1"]
        for _ in range(20_000):
            s = "".join(rng.choices(parts, k=rng.randint(1, 9)))
            # Skip the rare inputs with very large counts, which the slow code builds.
            if re.search(r"[0-9]{4}", s) is None:
                self.compare(s, decode_string, slow_decode)
                self.compare(s, decode_mixed, slow_mixed)

    def compare(self, s, fast, slow):
        try:
            expected = slow(s)
        except ValueError:
            with self.assertRaises(ValueError, msg=s):
                fast(s)
        else:
            self.assertEqual(fast(s), expected, s)


class MixedTests(unittest.TestCase):
    def test_count_before_one_letter(self):
        for s, expected in [("3a", "aaa"), ("3ab", "aaab"), ("3a2[bc]", "aaabcbc"),
                            ("2[3ab]", "aaabaaab"), ("12z", "z" * 12), ("a2b3", None),
                            ("2[3]", None), ("0a", None), ("3[a]0b", None)]:
            with self.subTest(s=s):
                if expected is None:
                    with self.assertRaises(ValueError):
                        decode_mixed(s)
                else:
                    self.assertEqual(decode_mixed(s), expected)

    def test_malformed(self):
        for s in MALFORMED + [None, 5]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                decode_mixed(s)


class LengthAndLookupTests(unittest.TestCase):
    def test_examples(self):
        for s, expected in SOURCE_EXAMPLES + OUR_EXAMPLES:
            with self.subTest(s=s):
                self.assertEqual(decoded_length(s), len(expected))
                found = "".join(char_at(s, i) for i in range(len(expected)))
                self.assertEqual(found, expected)

    def test_huge_output(self):
        s = "x1000000000[1000000000[ab]c]y"
        copy = 2 * 10**9 + 1
        self.assertEqual(decoded_length(s), copy * 10**9 + 2)
        for index, letter in [(0, "x"), (1, "a"), (copy - 1, "b"), (copy, "c"),
                              (copy + 1, "a"), (copy * 10**9, "c"), (copy * 10**9 + 1, "y")]:
            with self.subTest(index=index):
                self.assertEqual(char_at(s, index), letter)

    def test_empty_groups_are_passed_over(self):
        self.assertEqual(decoded_length("9[]3[2[]]b"), 1)
        self.assertEqual(char_at("9[]3[2[]]b", 0), "b")
        self.assertEqual(decoded_length(""), 0)

    def test_bad_index(self):
        for index in (-1, 9, 10, 1.0, "1", None, True):
            with self.subTest(index=index), self.assertRaises(ValueError):
                char_at("3[a2[c]]", index)
        with self.assertRaises(ValueError):
            char_at("", 0)

    def test_malformed(self):
        for s in MALFORMED + ["3a", None]:
            with self.subTest(s=s):
                with self.assertRaises(ValueError):
                    decoded_length(s)
                with self.assertRaises(ValueError):
                    char_at(s, 0)

    def test_deep_nesting(self):
        s = "1[" * 50_000 + "ab" + "]" * 50_000
        self.assertEqual(decoded_length(s), 2)
        self.assertEqual(char_at(s, 1), "b")


class RandomAgreementTests(unittest.TestCase):
    def test_all_functions_against_the_reference(self):
        rng = random.Random(2026)
        for _ in range(3_000):
            s = random_encoded(rng, 3)
            expected = slow_decode(s)
            self.assertEqual(decode_string(s), expected, s)
            self.assertEqual(decode_mixed(s), expected, s)
            self.assertEqual(decoded_length(s), len(expected), s)
            if expected:
                for i in {0, len(expected) - 1, rng.randrange(len(expected))}:
                    self.assertEqual(char_at(s, i), expected[i], (s, i))


class AdversarialTests(unittest.TestCase):
    def test_every_index_with_empty_groups_and_counts_of_one(self):
        cases = ["5[]1[a]2[]b", "2[1[]a3[]]1[1[b]c]", "01[2[]x]3[1[]]y", "2[a]2[2[]b]c",
                 "10[a]1[1[1[b]]]100[c]", "3[a1[b2[c]]3[]]d"]
        for s in cases:
            expected = slow_decode(s)
            with self.subTest(s=s):
                self.assertEqual(decode_string(s), expected)
                self.assertEqual(decoded_length(s), len(expected))
                self.assertEqual("".join(char_at(s, i) for i in range(len(expected))), expected)
                with self.assertRaises(ValueError):
                    char_at(s, len(expected))

    def test_output_around_a_group_is_not_repeated(self):
        self.assertEqual(decode_string("ab2[cd]ef3[g]h"), "abcdcdefgggh")
        self.assertEqual(decode_string("a2[b2[c]d]e"), "abccdbccde")
        self.assertEqual(decode_mixed("a2b2[3cd]2e"), "abbcccdcccdee")


if __name__ == "__main__":
    unittest.main()
