"""Tests for g138. They import only public names from the module solution."""

import itertools
import random
import re
import time
import tracemalloc
import unittest

from solution import (decode, decode_chunks, decode_escaped, decode_suffix, decoded_length,
                      encode_shortest)

PREFIX_SOURCE = [
    ("3[a]2[bc]", "aaabcbc"),
    ("2[abc]3[cd]ef", "abcabccdcdcdef"),
    ("3[a2[c]]", "accaccacc"),
]
SUFFIX_SOURCE = [
    ("a(abc){3}", "aabcabcabc"),
    ("a(b(c){2}){3}d", "abccbccbccd"),
    ("a(b){2}c(d){3}", "abbcddd"),
]
BAD_PREFIX = ["2", "2a", "a2", "2[a", "a]", "[", "]", "][", "2[a]3", "2(a)", "2[3]", "[a]]", "2[[a]"]
BAD_SUFFIX = ["(", ")", "(a", "a)", ")(", "((a)", "(a))", "{2}", "a{2}", "}", "a}", "(a){2}{3}",
              "(a){2}}", "(a){", "(a){2", "(a){}", "(a){-1}", "(a){+2}", "(a){ 2}", "(a){1_0}",
              "(a){x}", "(a){2x}", "(a) {2}", "({2})", "(a{2})", "(a){\u0662}", "(a){\u00b2}"]


def slow_decode(text):
    """Rewrite one innermost k[group] at a time. Group texts never hold digits."""
    group = re.compile(r"([0-9]*)\[([^\[\]0-9]*)\]")
    while (match := group.search(text)) is not None:
        count = int(match.group(1) or "1")
        text = text[:match.start()] + match.group(2) * count + text[match.end():]
    if re.search(r"[\[\]0-9]", text):
        raise ValueError("malformed")
    return text


def slow_decode_suffix(text):
    """Rewrite one innermost (group){k} at a time."""
    group = re.compile(r"\(([^(){}]*)\)(?:\{([0-9]+)\})?")
    while (match := group.search(text)) is not None:
        count = int(match.group(2) or "1")
        text = text[:match.start()] + match.group(1) * count + text[match.end():]
    if re.search(r"[(){}]", text):
        raise ValueError("malformed")
    return text


def random_forms(rng, depth):
    """Return the same random content as k[group], as (group){k} and decoded."""
    prefix, suffix, plain = [], [], []
    for _ in range(rng.randint(0, 3)):
        if depth == 0 or rng.random() < 0.4:
            run = "".join(rng.choices("abc", k=rng.randint(1, 3)))
            for form in (prefix, suffix, plain):
                form.append(run)
        else:
            inner_prefix, inner_suffix, inner_plain = random_forms(rng, depth - 1)
            count = rng.choice(["", "0", "1", "2", "3", "03", "11"])
            prefix.append(f"{count}[{inner_prefix}]")
            suffix.append(f"({inner_suffix})" + (f"{{{count}}}" if count else ""))
            plain.append(inner_plain * int(count or "1"))
    return "".join(prefix), "".join(suffix), "".join(plain)


def cut(rng, text):
    """Cut a string into random chunks. Some chunks may be empty."""
    marks = sorted(rng.randint(0, len(text)) for _ in range(rng.randint(0, 5)))
    return [text[a:b] for a, b in zip([0] + marks, marks + [len(text)])]


def compare(case, text, function, slow):
    """Check that both functions agree, including on malformed text."""
    try:
        expected = slow(text)
    except ValueError:
        with case.assertRaises(ValueError, msg=text):
            function(text)
    else:
        case.assertEqual(function(text), expected, text)


class PrefixTests(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in PREFIX_SOURCE:
            with self.subTest(text=text):
                self.assertEqual(decode(text), expected)

    def test_edges(self):
        for text, expected in [("", ""), ("abc", "abc"), ("[a]", "a"), ("0[a]b", "b"), ("1[a]", "a"),
                               ("12[a]", "a" * 12), ("007[a]", "a" * 7), ("2[]", ""),
                               ("2[3[a]b]", "aaabaaab"),
                               ("2[a]2[b]", "aabb"), ("x3[y]z", "xyyyz"), ("9[[[a]]]", "a" * 9),
                               ("(a){b}", "(a){b}"), ("\u0662[a]", "\u0662a"),
                               ("2[\u00e9 ]", "\u00e9 \u00e9 ")]:
            with self.subTest(text=text):
                self.assertEqual(decode(text), expected)

    def test_malformed(self):
        for text in BAD_PREFIX + ["0[2]", None, 3, b"2[a]", ["a"]]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    decode(text)
                with self.assertRaises(ValueError):
                    decoded_length(text)

    def test_count_size(self):
        self.assertEqual(decode("0" * 5000 + "2[a]"), "aa")
        self.assertEqual(decode("9" * 4300 + "[]"), "")
        with self.assertRaises(ValueError):
            decode("9" * 4301 + "[]")

    def test_removed_group_may_be_huge(self):
        self.assertEqual(decode("x0[" + "9" * 30 + "[a]]y"), "xy")

    def test_deep_nesting(self):
        depth = 50_000
        self.assertEqual(decode("1[" * depth + "ab" + "]" * depth), "ab")
        self.assertEqual(decode("[" * depth + "ab]" * depth), "ab" * depth)
        self.assertEqual(decode_suffix("(" * depth + "ab" + ")" * depth), "ab")
        self.assertEqual(decoded_length("1[" * depth + "ab" + "]" * depth), 2)

    def test_every_short_string(self):
        for size in range(6):
            for chars in itertools.product("ab20[]", repeat=size):
                compare(self, "".join(chars), decode, slow_decode)

    def test_other_brackets(self):
        self.assertEqual(decode("3{a2{c}}", "{}"), "accaccacc")
        self.assertEqual(decode("2{[a]}", "{}"), "[a][a]")
        for brackets in ("", "[", "[[", "[]]", "1]", "[2", None, 5):
            with self.subTest(brackets=brackets), self.assertRaises(ValueError):
                decode("a", brackets)


class SuffixTests(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in SUFFIX_SOURCE:
            with self.subTest(text=text):
                self.assertEqual(decode_suffix(text), expected)

    def test_edges(self):
        for text, expected in [("", ""), ("(ab){12}", "ab" * 12), ("(a){99}", "a" * 99), ("(a)", "a"),
                               ("(a){0}b", "b"), ("(a){1}", "a"), ("(){5}", ""), ("a2(b){2}", "a2bb"),
                               ("2(a){3}3", "2aaa3"), ("(a){2}(b){2}", "aabb"), ("((a)(b)){2}", "abab"),
                               ("2[a]", "2[a]"), ("(a){007}", "a" * 7)]:
            with self.subTest(text=text):
                self.assertEqual(decode_suffix(text), expected)

    def test_malformed(self):
        for text in BAD_SUFFIX + [None, 3, b"(a){2}"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_suffix(text)

    def test_every_short_string(self):
        for size in range(6):
            for chars in itertools.product("a2(){}", repeat=size):
                compare(self, "".join(chars), decode_suffix, slow_decode_suffix)


class EscapeTests(unittest.TestCase):
    def test_examples(self):
        for text, expected in [(r"2[\[a\]]", "[a][a]"), (r"\3[a]", "3a"), (r"2[\2]", "22"),
                               (r"a\\b", "a\\b"), (r"2[\\]", "\\\\"), (r"\a", "a"),
                               ("3[a2[c]]", "accaccacc")]:
            with self.subTest(text=text):
                self.assertEqual(decode_escaped(text), expected)

    def test_malformed(self):
        for text in ("\\", "a\\", "2[a\\", "2[a\\]", "3\\[a]", None):
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_escaped(text)

    def test_backslash_is_a_letter_in_the_base_form(self):
        self.assertEqual(decode("2[\\]"), "\\\\")

    def test_random(self):
        rng = random.Random(8)

        def make(depth):
            coded, plain = "", ""
            for _ in range(rng.randint(0, 4)):
                if depth and rng.random() < 0.4:
                    inner, inner_plain = make(depth - 1)
                    count = rng.randint(0, 3)
                    coded += f"{count}[{inner}]"
                    plain += inner_plain * count
                else:
                    char = rng.choice("ab[]23\\")
                    coded += char if char in "ab" else "\\" + char
                    plain += char
            return coded, plain

        for _ in range(3000):
            coded, plain = make(3)
            self.assertEqual(decode_escaped(coded), plain, coded)


class StreamTests(unittest.TestCase):
    def test_examples_with_every_single_cut(self):
        for text, expected in PREFIX_SOURCE + [("12[ab]c", "ab" * 12 + "c")]:
            for i in range(len(text) + 1):
                with self.subTest(text=text, i=i):
                    self.assertEqual("".join(decode_chunks([text[:i], text[i:]])), expected)
            self.assertEqual("".join(decode_chunks(text)), expected)  # one character per chunk

    def test_edges(self):
        self.assertEqual(list(decode_chunks([])), [])
        self.assertEqual(list(decode_chunks(["", "ab", "", "c"])), ["ab", "c"])
        self.assertEqual(list(decode_chunks(["3[]0[a]2[0[b]]"])), [])

    def test_malformed(self):
        for text in BAD_PREFIX + [None, 3]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                list(decode_chunks([text]))

    def test_plain_text_is_released_at_once(self):
        def endless():
            yield "ab2[c]"
            while True:
                yield "x"

        pieces = decode_chunks(endless())
        self.assertEqual("".join(itertools.islice(pieces, 5)), "abccxx")

    def test_pieces_before_an_error_are_kept(self):
        pieces = decode_chunks(["ab", "]"])
        self.assertEqual(next(pieces), "ab")
        with self.assertRaises(ValueError):
            next(pieces)

    def test_huge_output_uses_little_memory(self):
        tracemalloc.start()
        try:
            pieces = decode_chunks(["1000000000[ab1000000000[c]]"])
            start = "".join(itertools.islice(pieces, 20_000))
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(start, "ab" + "c" * 19_999)
        self.assertLess(peak, 1_000_000)

    def test_groups_that_write_nothing_are_skipped(self):
        text = "a1000000000[1000000000[]0[b]]c"
        self.assertEqual(list(decode_chunks([text])), ["a", "c"])


    def test_empty_groups_are_not_visited_in_every_copy(self):
        # Reading the 20,000 empty groups again for each copy would take minutes.
        text = "50000[a" + "[]3[0[b]]" * 10_000 + "]"
        began = time.perf_counter()
        self.assertEqual("".join(decode_chunks([text])), "a" * 50_000)
        self.assertLess(time.perf_counter() - began, 5)

    def test_silent_groups_between_writing_groups(self):
        text = "2[[]a0[3[b]]2[c[]]4[]]0[d]e"
        for cut_at in range(len(text) + 1):
            self.assertEqual("".join(decode_chunks([text[:cut_at], text[cut_at:]])), "accacce")


class LengthTests(unittest.TestCase):
    def test_huge_output(self):
        self.assertEqual(decoded_length("x1000000000[1000000000[ab]c]y"), (2 * 10**9 + 1) * 10**9 + 2)
        self.assertEqual(decoded_length(""), 0)


class EncodeTests(unittest.TestCase):
    def test_examples(self):
        for text, expected in [("", ""), ("a", "a"), ("aaa", "aaa"), ("aaaa", "aaaa"), ("aaaaa", "5[a]"),
                               ("abbbabbbcabbbabbbc", "2[2[abbb]c]"), ("aaaaaaaaaa", "10[a]")]:
            with self.subTest(text=text):
                self.assertEqual(encode_shortest(text), expected)

    def test_source_strings_round_trip(self):
        for _, text in PREFIX_SOURCE + SUFFIX_SOURCE:
            self.assertEqual(decode(encode_shortest(text)), text)
            self.assertLessEqual(len(encode_shortest(text)), len(text))

    def test_bad_text(self):
        for text in ("a2", "[", "]", None, 5):
            with self.subTest(text=text), self.assertRaises(ValueError):
                encode_shortest(text)

    def test_against_all_short_encodings(self):
        # List every well-formed encoding over a and b with at most `limit`
        # characters, and note the shortest one for each decoded string.
        limit = 9
        forms = [[""]]
        for size in range(1, limit + 1):
            level = [letter + rest for letter in "ab" for rest in forms[size - 1]]
            for inner in range(1, size - 2):
                for digit in "23456789":
                    level += [f"{digit}[{body}]{rest}" for body in forms[inner]
                              for rest in forms[size - inner - 3]]
            forms.append(level)
        shortest = {}
        for level in forms:
            for form in level:
                shortest.setdefault(slow_decode(form), len(form))
        # Any other string of 10 letters needs at least 10 characters.
        for size in range(11):
            for chars in itertools.product("ab", repeat=size):
                text = "".join(chars)
                coded = encode_shortest(text)
                self.assertEqual(decode(coded), text)
                expected = min(shortest.get(text, size), size)
                self.assertEqual(len(coded), expected, text)
        # Longer strings that are known to have a short form.
        rng = random.Random(3)
        known = sorted(text for text in shortest if 10 < len(text) <= 24)
        for text in rng.sample(known, 150):
            self.assertLessEqual(len(encode_shortest(text)), shortest[text], text)
            self.assertEqual(decode(encode_shortest(text)), text)

    def test_two_hundred_letters(self):
        text = "ab" * 50 + "c" * 100
        self.assertEqual(encode_shortest(text), "50[ab]100[c]")


class RandomAgreementTests(unittest.TestCase):
    def test_all_functions_agree(self):
        rng = random.Random(394)
        for _ in range(3000):
            prefix, suffix, plain = random_forms(rng, 3)
            self.assertEqual(slow_decode(prefix), plain)
            self.assertEqual(decode(prefix), plain, prefix)
            self.assertEqual(decode_suffix(suffix), plain, suffix)
            self.assertEqual(decode_escaped(prefix), plain, prefix)
            self.assertEqual(decoded_length(prefix), len(plain), prefix)
            pieces = list(decode_chunks(cut(rng, prefix)))
            self.assertNotIn("", pieces)
            self.assertEqual("".join(pieces), plain, prefix)

    def test_random_raw_strings(self):
        rng = random.Random(138)
        parts = ["a", "b", "[", "]", "2[a", "]", "0[", "1", "3[", "b]"]
        outcomes = set()
        for _ in range(10_000):
            text = "".join(rng.choices(parts, k=rng.randint(1, 8)))
            try:
                expected = slow_decode(text)
            except ValueError:
                expected = None
            outcomes.add(expected is None)
            for function in (decode, lambda t: "".join(decode_chunks(cut(rng, t)))):
                if expected is None:
                    with self.assertRaises(ValueError, msg=text):
                        function(text)
                else:
                    self.assertEqual(function(text), expected, text)
        self.assertEqual(outcomes, {True, False})


if __name__ == "__main__":
    unittest.main()
