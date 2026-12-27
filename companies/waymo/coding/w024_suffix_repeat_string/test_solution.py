"""Tests for w024. The slow reference below rewrites one innermost group at a time."""
import itertools
import random
import re
import unittest

from solution import char_at, expand, expand_prefix, expanded_length

SOURCE_EXAMPLES = [
    ("a(b(c){2}){2}", "abccbcc"),
    ("abs(cs){3}g", "abscscscsg"),
    ("(a){2}b(c){3}", "aabccc"),
]
OUR_EXAMPLES = [
    ("x(ab){0}y", "xy"),
    ("x(ab)y", "xaby"),
    ("(ab){12}", "ab" * 12),
    ("a2(b){2}", "a2bb"),
]
MALFORMED = [
    "(", ")", "(a", "a)", ")(", "((a)", "(a))", "{2}", "a{2}", "}", "a}",
    "(a){2}{3}", "(a){2}}", "(a){", "(a){2", "(a){}", "(a){-1}", "(a){+2}",
    "(a){ 2}", "(a){1_0}", "(a){x}", "(a){2x}", "(a) {2}", "({2})", "(a{2})",
    "(a){\u0662}", "(a){\u00b2}", "(a){(2)}",
]


def slow_expand(text):
    """Rewrite the leftmost innermost group until no group is left."""
    group = re.compile(r"\(([^(){}]*)\)(?:\{([0-9]+)\})?")
    while True:
        match = group.search(text)
        if match is None:
            break
        count = 1 if match.group(2) is None else int(match.group(2))
        text = text[: match.start()] + match.group(1) * count + text[match.end():]
    if any(char in "(){}" for char in text):
        raise ValueError("malformed")
    return text


def random_pair(rng, depth):
    """Return the same random content in the suffix form and the prefix form."""
    suffix, prefix = [], []
    for _ in range(rng.randint(0, 3)):
        if depth == 0 or rng.random() < 0.4:
            run = "".join(rng.choice("abc") for _ in range(rng.randint(1, 3)))
            suffix.append(run)
            prefix.append(run)
        else:
            inner_suffix, inner_prefix = random_pair(rng, depth - 1)
            count = rng.choice(["", "0", "1", "2", "3", "03", "11"])
            suffix.append(f"({inner_suffix})" + (f"{{{count}}}" if count else ""))
            prefix.append(f"{count}[{inner_prefix}]")
    return "".join(suffix), "".join(prefix)


class ExpandTests(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in SOURCE_EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(expand(text), expected)

    def test_our_examples(self):
        for text, expected in OUR_EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(expand(text), expected)

    def test_empty_parts(self):
        for text in ("", "()", "(){5}", "(()){3}", "(){" + "9" * 30 + "}"):
            with self.subTest(text=text):
                self.assertEqual(expand(text), "")

    def test_counts(self):
        self.assertEqual(expand("(a){1}"), "a")
        self.assertEqual(expand("(a){007}"), "a" * 7)
        self.assertEqual(expand("(a){00}b"), "b")
        self.assertEqual(expand("(ab){1000}"), "ab" * 1000)

    def test_very_long_counts(self):
        zeros = "0" * 5000
        self.assertEqual(expand("(a){" + zeros + "2}"), "aa")
        self.assertEqual(expand("(a){" + zeros + "}b"), "b")
        self.assertEqual(expand_prefix(zeros + "2[a]"), "aa")
        self.assertEqual(expand("(){" + "9" * 4300 + "}"), "")
        for text in ("(){" + "9" * 4301 + "}", "((a){" + "9" * 4301 + "}){0}"):
            with self.assertRaises(ValueError):
                expand(text)

    def test_text_before_and_after_the_count(self):
        # The digits next to the braces are literals, not part of the count.
        self.assertEqual(expand("2(a){3}3"), "2aaa3")
        self.assertEqual(expand("(2){2}(3)4"), "2234")

    def test_zero_and_plain_groups_when_nested(self):
        self.assertEqual(expand("a((b){3}c){0}d"), "ad")
        self.assertEqual(expand("(a(b){0}c){2}"), "acac")
        self.assertEqual(expand("((a){2}b)"), "aab")
        self.assertEqual(expand("((a)(b)){2}"), "abab")

    def test_neighboring_groups(self):
        self.assertEqual(expand("(a){2}(b){2}"), "aabb")
        self.assertEqual(expand("((a){2}(b){2}){2}"), "aabbaabb")

    def test_other_literals(self):
        self.assertEqual(expand("[ (\u00e9 ){2}]-3"), "[ \u00e9 \u00e9 ]-3")

    def test_removed_group_may_be_huge(self):
        self.assertEqual(expand("x((a){" + "9" * 30 + "}){0}y"), "xy")

    def test_deep_nesting(self):
        depth = 50_000
        self.assertEqual(expand("(" * depth + "a" + ")" * depth), "a")
        self.assertEqual(expand("(" * depth + "ab" * depth + ")" * depth), "ab" * depth)

    def test_malformed(self):
        for text in MALFORMED:
            with self.subTest(text=text), self.assertRaises(ValueError):
                expand(text)

    def test_malformed_inside_removed_group(self):
        with self.assertRaises(ValueError):
            expand("(a{2}){0}")

    def test_not_a_string(self):
        for bad in (None, 3, b"(a){2}", ["a"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                expand(bad)

    def test_every_short_string(self):
        for size in range(6):
            for chars in itertools.product("a2(){}", repeat=size):
                self.compare_with_reference("".join(chars))

    def test_random_raw_strings(self):
        rng = random.Random(24)
        parts = ["a", "b", "(", ")", "(a", "){2}", "){0}", "){1", "}", "{", "0"]
        for _ in range(20_000):
            self.compare_with_reference("".join(rng.choices(parts, k=rng.randint(1, 8))))

    def compare_with_reference(self, text):
        try:
            expected = slow_expand(text)
        except ValueError:
            with self.assertRaises(ValueError, msg=text):
                expand(text)
        else:
            self.assertEqual(expand(text), expected, text)


class PrefixTests(unittest.TestCase):
    def test_examples(self):
        for text, expected in [
            ("a2[b2[c]]", "abccbcc"),
            ("abs3[cs]g", "abscscscsg"),
            ("2[a]b3[c]", "aabccc"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(expand_prefix(text), expected)

    def test_edges(self):
        for text, expected in [
            ("", ""), ("[a]", "a"), ("0[a]b", "b"), ("10[a]", "a" * 10),
            ("2[]", ""), ("(a){b}", "(a){b}"), ("2[3[a]b]", "aaabaaab"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(expand_prefix(text), expected)

    def test_malformed(self):
        for text in ("2", "2a", "a2", "2[a", "a]", "[", "]", "2[a]3", "2(a)", "\u0662]"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                expand_prefix(text)
        with self.assertRaises(ValueError):
            expand_prefix(None)

    def test_non_ascii_digit_is_a_literal(self):
        self.assertEqual(expand_prefix("\u0662[a]"), "\u0662a")


class LengthAndLookupTests(unittest.TestCase):
    def test_examples(self):
        for text, expected in SOURCE_EXAMPLES + OUR_EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(expanded_length(text), len(expected))
                found = "".join(char_at(text, i) for i in range(len(expected)))
                self.assertEqual(found, expected)

    def test_huge_output(self):
        text = "x((ab){1000000000}c){1000000000}y"
        copy = 2 * 10**9 + 1
        self.assertEqual(expanded_length(text), copy * 10**9 + 2)
        self.assertEqual(char_at(text, 0), "x")
        self.assertEqual(char_at(text, 1), "a")
        self.assertEqual(char_at(text, copy - 1), "b")
        self.assertEqual(char_at(text, copy), "c")
        self.assertEqual(char_at(text, copy + 1), "a")
        self.assertEqual(char_at(text, copy * 10**9), "c")
        self.assertEqual(char_at(text, copy * 10**9 + 1), "y")

    def test_empty_groups_are_passed_over(self):
        self.assertEqual(expanded_length("(){9}((a){9}){0}b"), 1)
        self.assertEqual(char_at("(){9}((a){9}){0}b", 0), "b")

    def test_bad_index(self):
        for index in (-1, 7, 8, 1.0, "1", None, True):
            with self.subTest(index=index), self.assertRaises(ValueError):
                char_at("a(b(c){2}){2}", index)
        with self.assertRaises(ValueError):
            char_at("", 0)

    def test_malformed(self):
        for text in MALFORMED + [None]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    expanded_length(text)
                with self.assertRaises(ValueError):
                    char_at(text, 0)

    def test_deep_nesting(self):
        text = "(" * 50_000 + "ab" + ")" * 50_000
        self.assertEqual(expanded_length(text), 2)
        self.assertEqual(char_at(text, 1), "b")


class RandomAgreementTests(unittest.TestCase):
    def test_all_functions_against_the_reference(self):
        rng = random.Random(2024)
        for _ in range(3_000):
            suffix, prefix = random_pair(rng, 3)
            expected = slow_expand(suffix)
            self.assertEqual(expand(suffix), expected, suffix)
            self.assertEqual(expand_prefix(prefix), expected, prefix)
            self.assertEqual(expanded_length(suffix), len(expected), suffix)
            if expected:
                spots = {0, len(expected) - 1, rng.randrange(len(expected))}
                for i in spots:
                    self.assertEqual(char_at(suffix, i), expected[i], (suffix, i))


if __name__ == "__main__":
    unittest.main()
