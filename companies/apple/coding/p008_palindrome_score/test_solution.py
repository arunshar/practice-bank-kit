"""Tests for p008. They import only from the module solution."""

import random
import string
import sys
import unittest
from fractions import Fraction
from itertools import product

from solution import (
    DEFAULT_MAX_EDITS,
    MAX_REPORTED_MISMATCHES,
    answer_for_line,
    clean_text,
    is_clean_palindrome,
    is_palindrome,
    length_normalized_blend,
    longest_palindromic_block,
    min_edits_to_palindrome,
    palindromic_content_percent,
    score_palindrome,
)


def brute_edits(t, allow_replace=True):
    """Fill the full table of intervals, shortest first."""
    n = len(t)
    cost = [[0] * (n + 1) for _ in range(n + 2)]  # cost[i][j] is for t[i:j]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length
            if t[i] == t[j - 1]:
                cost[i][j] = cost[i + 1][j - 1]
            else:
                options = [cost[i + 1][j], cost[i][j - 1]]
                if allow_replace:
                    options.append(cost[i + 1][j - 1])
                cost[i][j] = 1 + min(options)
    return cost[0][n]


def string_distance(a, b, allow_replace):
    """Plain edit distance between two strings."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            swap = 0 if x == y else (1 if allow_replace else 2)
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + swap))
        row = new
    return row[-1]


def brute_score(t, pair_weight=70):
    """Score an already clean string straight from the definition."""
    pairs = len(t) // 2
    if pairs == 0:
        return 100
    bad = sum(t[i] != t[-1 - i] for i in range(pairs))
    exact = 100 - Fraction(pair_weight * bad + (100 - pair_weight) * brute_edits(t), pairs)
    rounded = int(exact + Fraction(1, 2))
    if bad:
        rounded = min(rounded, 99)
    if exact > 0:
        rounded = max(rounded, 1)
    return rounded


def brute_clean(s):
    """Build the kept characters by looking each one up, then reverse them."""
    table = dict(zip(string.ascii_uppercase, string.ascii_lowercase))
    table.update((ch, ch) for ch in string.ascii_lowercase + string.digits)
    kept = [table[ch] for ch in s if ch in table]
    return kept == list(reversed(kept))


def lines_run(function, *args):
    """Call function and return (its result, the number of Python lines it ran)."""
    count = 0

    def tracer(frame, event, arg):
        nonlocal count
        count += event == "line"
        return tracer

    previous = sys.gettrace()
    sys.settrace(tracer)
    try:
        result = function(*args)
    finally:
        sys.settrace(previous)
    return result, count


def brute_block(t):
    best = (0, 0)
    for i in range(len(t)):
        for j in range(i + 1, len(t) + 1):
            if t[i:j] == t[i:j][::-1] and j - i > best[1]:
                best = (i, j - i)
    return best


class ExactCheckTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertIs(is_palindrome("racecar"), True)
        self.assertIs(is_palindrome("apple"), False)

    def test_edges(self):
        for s in ["", "a", "aa", "aba", "abba", "  ", "!a!"]:
            self.assertTrue(is_palindrome(s), s)
        for s in ["ab", "abca", "abcdba", "RaceCar", "a ", "aab"]:
            self.assertFalse(is_palindrome(s), s)

    def test_line_format(self):
        self.assertEqual(answer_for_line("racecar\n"), "true")
        self.assertEqual(answer_for_line("racecar"), "true")
        self.assertEqual(answer_for_line("apple\n"), "false")
        self.assertEqual(answer_for_line("aba\r\n"), "true")
        self.assertEqual(answer_for_line("\n"), "true")
        self.assertEqual(answer_for_line(""), "true")
        self.assertEqual(answer_for_line("aba \n"), "false")
        self.assertEqual(answer_for_line(" aba \n"), "true")

    def test_maximum_length(self):
        half = "ab" * 25_000
        self.assertTrue(is_palindrome(half + half[::-1]))
        self.assertFalse(is_palindrome(half + "xy" + half[::-1]))

    def test_random_against_reverse(self):
        rng = random.Random(8)
        for _ in range(2000):
            s = "".join(rng.choice("aA ") for _ in range(rng.randrange(9)))
            self.assertEqual(is_palindrome(s), s == s[::-1], s)


class CleanCheckTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertIs(is_clean_palindrome("Was it a car or a cat I saw?"), True)
        self.assertIs(is_clean_palindrome("tab a cat"), False)

    def test_own_examples(self):
        self.assertIs(is_clean_palindrome("RaceCar"), True)
        self.assertIs(is_clean_palindrome("0P"), False)
        self.assertIs(is_clean_palindrome("?!"), True)
        self.assertIs(is_clean_palindrome("1a2!"), False)

    def test_short_strings(self):
        for s in ["", " ", "a", "?", "a.", ".a", ",a.", "aA", "a  A", "..a.a", "a.a.."]:
            self.assertTrue(is_clean_palindrome(s), s)
        for s in ["ab", "a.b", ".ab", "ab.", "a1", "1 2", "aab"]:
            self.assertFalse(is_clean_palindrome(s), s)

    def test_neighbors_of_the_letter_and_digit_ranges_are_skipped(self):
        for ch in "/:@[`{_ ~":
            self.assertTrue(is_clean_palindrome("ab" + ch + "ba"), ch)
            self.assertTrue(is_clean_palindrome(ch + "aba"), ch)
            self.assertTrue(is_clean_palindrome("aba" + ch), ch)
        for ch in "09azAZ":
            self.assertTrue(is_clean_palindrome(ch + "." + ch.swapcase()), ch)
            self.assertFalse(is_clean_palindrome(ch + "m"), ch)
            self.assertFalse(is_clean_palindrome("m" + ch), ch)

    def test_characters_outside_ascii_are_skipped(self):
        # An accented e, an Arabic-Indic digit, and the Kelvin sign, which
        # lower() would turn into a plain k.
        for ch in "\u00e9\u0661\u212a":
            self.assertTrue(is_clean_palindrome(ch + "aba"), ascii(ch))
        self.assertTrue(is_clean_palindrome("k\u212aok"))

    def test_every_pair_of_printable_characters(self):
        # This covers pairs such as "0P", whose codes differ by 32 although
        # they are not two cases of one letter.
        printable = [chr(code) for code in range(32, 127)]
        for a, b in product(printable, repeat=2):
            self.assertIs(is_clean_palindrome(a + b), brute_clean(a + b), a + b)

    def test_skipped_characters_on_one_side_only(self):
        self.assertTrue(is_clean_palindrome("a" + "!" * 994 + "bCcBA"))
        self.assertTrue(is_clean_palindrome("AbCcB" + "!" * 994 + "a"))
        self.assertFalse(is_clean_palindrome("a" + "!" * 994 + "bCdBA"))
        self.assertFalse(is_clean_palindrome("AbCdB" + "!" * 994 + "a"))
        # One letter in the middle of the skipped part has no partner to match.
        self.assertTrue(is_clean_palindrome("?" * 300 + "z" + "?" * 699))
        self.assertFalse(is_clean_palindrome("?" * 300 + "zy" + "?" * 698))

    def test_lengths_of_the_source(self):
        half = "aB3, " * 100
        self.assertTrue(is_clean_palindrome(half + half[::-1].swapcase()))
        self.assertFalse(is_clean_palindrome("a" * 499 + "bc" + "A" * 499))
        self.assertTrue(is_clean_palindrome("." * 1000))
        self.assertTrue(is_clean_palindrome("." * 998 + "a" + "A"))
        self.assertFalse(is_clean_palindrome("b" + "." * 998 + "a"))

    def test_random_against_brute_force(self):
        rng = random.Random(125)
        answers = set()
        for _ in range(3000):
            s = "".join(rng.choice("aAbB1., ") for _ in range(rng.randrange(10)))
            expected = brute_clean(s)
            answers.add(expected)
            self.assertIs(is_clean_palindrome(s), expected, s)
        for _ in range(500):
            half = "".join(chr(rng.randrange(32, 127)) for _ in range(rng.randrange(12)))
            s = half + rng.choice(["", "x", "?"]) + half[::-1].swapcase()
            self.assertIs(is_clean_palindrome(s), True, s)
            spot = rng.randrange(len(s) + 1)
            s = s[:spot] + chr(rng.randrange(32, 127)) + s[spot + 1:]
            self.assertIs(is_clean_palindrome(s), brute_clean(s), s)
        self.assertEqual(answers, {True, False})

    def test_agrees_with_the_cleanup_of_the_score_on_ascii(self):
        rng = random.Random(1250)
        for _ in range(500):
            s = "".join(rng.choice("aAbB1.,") for _ in range(rng.randrange(8)))
            self.assertEqual(is_clean_palindrome(s), is_palindrome(clean_text(s)[0]), s)
            self.assertEqual(is_clean_palindrome(s), score_palindrome(s).score == 100, s)


class CleanTest(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(clean_text("A man, 1!"), ("aman1", 4))
        self.assertEqual(clean_text(""), ("", 0))
        self.assertEqual(clean_text(" _-!"), ("", 4))

    def test_other_scripts(self):
        # Escapes: e with acute accent in one and in two code points, a
        # Cyrillic capital, and the German sharp s, which folds to "ss".
        self.assertEqual(clean_text("\u00c9"), ("\u00e9", 0))
        self.assertEqual(clean_text("E\u0301"), ("\u00e9", 0))
        self.assertEqual(clean_text("\u0416"), ("\u0436", 0))
        self.assertEqual(clean_text("\u00df"), ("ss", 0))
        # A small j with caron, which case folding splits in two.
        self.assertEqual(clean_text("\u01f0"), ("\u01f0", 0))


class EditTest(unittest.TestCase):
    def test_known_counts(self):
        cases = [
            ("", 0, 0), ("a", 0, 0), ("ab", 1, 1), ("aba", 0, 0), ("abca", 1, 1),
            ("abcdef", 3, 5), ("xabcba", 1, 1), ("abcbax", 1, 1), ("abcdba", 1, 1),
            ("abcde", 2, 4),
        ]
        for t, with_replace, without in cases:
            self.assertEqual(min_edits_to_palindrome(t), with_replace, t)
            self.assertEqual(min_edits_to_palindrome(t, allow_replace=False), without, t)

    def test_budget_boundary(self):
        self.assertEqual(min_edits_to_palindrome("abcdef", 3), 3)
        self.assertIsNone(min_edits_to_palindrome("abcdef", 2))
        self.assertEqual(min_edits_to_palindrome("aba", 0), 0)
        self.assertIsNone(min_edits_to_palindrome("ab", 0))
        self.assertEqual(min_edits_to_palindrome("abcdef", 5, allow_replace=False), 5)
        self.assertIsNone(min_edits_to_palindrome("abcdef", 4, allow_replace=False))

    def test_negative_budget(self):
        with self.assertRaises(ValueError):
            min_edits_to_palindrome("a", -1)

    def test_against_every_nearby_palindrome(self):
        palindromes = [
            "".join(p) for size in range(6) for p in product("abc", repeat=size) if p == p[::-1]
        ]
        for size in range(5):
            for letters in product("abc", repeat=size):
                t = "".join(letters)
                for allow in (True, False):
                    want = min(string_distance(t, p, allow) for p in palindromes)
                    self.assertEqual(min_edits_to_palindrome(t, allow_replace=allow), want, t)

    def test_random_against_table(self):
        rng = random.Random(80)
        for _ in range(1500):
            alphabet = "abcdef"[: rng.randint(1, 6)]
            t = "".join(rng.choice(alphabet) for _ in range(rng.randrange(16)))
            for allow in (True, False):
                want = brute_edits(t, allow)
                self.assertEqual(min_edits_to_palindrome(t, allow_replace=allow), want, t)
                budget = rng.randrange(8)
                got = min_edits_to_palindrome(t, budget, allow)
                self.assertEqual(got, want if want <= budget else None, (t, budget))


class ScoreTest(unittest.TestCase):
    def test_source_illustrations(self):
        self.assertEqual(score_palindrome("RaceCar").score, 100)
        self.assertEqual(score_palindrome("abca").score, 50)
        self.assertEqual(score_palindrome("abcdef").score, 0)

    def test_own_examples(self):
        cases = {"": 100, "Q": 100, "?!": 100, "ab": 0, "xabcba": 20, "kayakk": 43}
        for text, want in cases.items():
            self.assertEqual(score_palindrome(text).score, want, text)
        self.assertEqual(score_palindrome("A man, a plan, a canal: Panama").score, 100)

    def test_full_report(self):
        report = score_palindrome("X-abc ba!")
        self.assertEqual(report.cleaned, "xabcba")
        self.assertEqual(report.removed_count, 3)
        self.assertEqual(report.pair_count, 3)
        self.assertEqual(report.mismatch_count, 3)
        self.assertEqual(report.mismatch_positions, ((0, 5), (1, 4), (2, 3)))
        self.assertEqual(report.edit_count, 1)
        self.assertEqual(report.pair_score, 0.0)
        self.assertAlmostEqual(report.edit_score, 200 / 3)

    def test_no_pairs_report(self):
        report = score_palindrome("!!")
        self.assertEqual((report.pair_count, report.removed_count, report.edit_count), (0, 2, 0))
        self.assertEqual((report.pair_score, report.edit_score), (100.0, 100.0))

    def test_raw_policy(self):
        self.assertEqual(score_palindrome("RaceCar", clean=False).score, 33)
        raw = score_palindrome("a a ", clean=False)
        self.assertEqual((raw.cleaned, raw.removed_count), ("a a ", 0))

    def test_rounding_guards(self):
        near_top = "a" * 1000 + "bc" + "a" * 1000
        self.assertEqual(score_palindrome(near_top).score, 99)
        # 600 distinct characters, except that one mirrored pair matches.
        chars = [chr(0x4E00 + i) for i in range(600)]
        self.assertEqual(score_palindrome("".join(chars)).score, 0)
        chars[-1] = chars[0]
        near_zero = score_palindrome("".join(chars))
        self.assertEqual((near_zero.mismatch_count, near_zero.score), (299, 1))

    def test_half_rounds_up(self):
        # Eight pairs with one replacement: 87.5 becomes 88.
        # Forty pairs with three replacements: 92.5 becomes 93.
        self.assertEqual(score_palindrome("aaaaaaabcaaaaaaa").score, 88)
        text = "a" * 37 + "bcd" + "efg" + "a" * 37
        self.assertEqual(score_palindrome(text).score, 93)

    def test_position_limit(self):
        text = "a" * 30 + "b" * 30
        report = score_palindrome(text)
        self.assertEqual(report.mismatch_count, 30)
        want = tuple((i, 59 - i) for i in range(MAX_REPORTED_MISMATCHES))
        self.assertEqual(report.mismatch_positions, want)

    def test_edit_budget_in_score(self):
        self.assertEqual(score_palindrome("xabcba", max_edits=1).score, 20)
        report = score_palindrome("xabcba", max_edits=0)
        self.assertIsNone(report.edit_count)
        self.assertEqual((report.edit_score, report.score), (0.0, 0))

    def test_default_budget_is_exact_on_short_text(self):
        self.assertEqual(DEFAULT_MAX_EDITS, 200)
        size = 2 * DEFAULT_MAX_EDITS + 1
        text = "".join(chr(0x4E00 + i) for i in range(size))
        self.assertEqual(score_palindrome(text).edit_count, DEFAULT_MAX_EDITS)
        text += chr(0x4E00 + size)
        self.assertIsNone(score_palindrome(text).edit_count)

    def test_weights(self):
        self.assertEqual(score_palindrome("xabcba", pair_weight=100).score, 0)
        self.assertEqual(score_palindrome("xabcba", pair_weight=0).score, 67)
        for bad in (-1, 101, 70.5, 70.0, float("nan"), True):
            with self.assertRaises(ValueError):
                score_palindrome("aba", pair_weight=bad)
        with self.assertRaises(ValueError):
            score_palindrome("aba", max_edits=-1)

    def test_two_shifts_that_cancel(self):
        # x and y are the two extra characters, at different depths. Between
        # them the pairs are shifted by one, and inside both they line up again.
        text = "abxcdefggfyedcba"
        report = score_palindrome(text)
        self.assertEqual((report.mismatch_count, report.edit_count, report.score), (4, 2, 58))
        self.assertEqual(report.edit_count, brute_edits(text))
        self.assertEqual(report.score, brute_score(text))

    def test_non_ascii_digits_and_dotted_capital(self):
        # Arabic-Indic digits are kept. A Turkish dotted capital I folds to i
        # plus a separate dot, and only the i is kept.
        self.assertEqual(score_palindrome("\u0661\u0662\u0661").score, 100)
        self.assertEqual(score_palindrome("\u0661\u0662").score, 0)
        self.assertEqual(clean_text("\u0130"), ("i", 1))
        self.assertEqual(clean_text("\u00bd!"), ("\u00bd", 1))

    def test_random_against_definition(self):
        rng = random.Random(800)
        for _ in range(1500):
            alphabet = "ab1cde"[: rng.randint(1, 6)]
            t = "".join(rng.choice(alphabet) for _ in range(rng.randrange(18)))
            weight = rng.choice([0, 35, 70, 100])
            report = score_palindrome(t, pair_weight=weight)
            self.assertEqual(report.score, brute_score(t, weight), t)
            self.assertEqual(report.score == 100, t == t[::-1], t)
            self.assertEqual(report.score, score_palindrome(t[::-1], pair_weight=weight).score)
            self.assertLessEqual(report.pair_score, report.edit_score)

    def test_long_text(self):
        half = "abcdefghij" * 30_000
        report = score_palindrome(half + "xy" + half[::-1])
        self.assertEqual((report.pair_count, report.edit_count, report.score), (300_001, 1, 99))


class VariantTest(unittest.TestCase):
    def test_length_normalized_blend(self):
        self.assertEqual(length_normalized_blend("RaceCar"), 100)
        self.assertEqual(length_normalized_blend("abca"), 58)
        self.assertEqual(length_normalized_blend("abcdef"), 15)
        self.assertEqual(length_normalized_blend("abcdef", allow_replace=False), 5)
        self.assertEqual(length_normalized_blend(""), 100)
        self.assertEqual(length_normalized_blend("z!"), 100)

    def test_half_rounds_up_in_both_variants(self):
        # The exact values are 22.5 and 62.5. Rounding to even would lower both.
        self.assertEqual(length_normalized_blend("abab"), 23)
        self.assertEqual(palindromic_content_percent("aaaaabaa"), 63)

    def test_blocks(self):
        cases = {
            "": (0, 0), "a": (0, 1), "ab": (0, 1), "abba": (0, 4), "xabcba": (1, 5),
            "aabb": (0, 2), "abcc": (2, 2), "a|b": (0, 1),
        }
        for t, want in cases.items():
            self.assertEqual(longest_palindromic_block(t), want, t)

    def test_random_blocks(self):
        rng = random.Random(8000)
        for _ in range(1500):
            t = "".join(rng.choice("ab|") for _ in range(rng.randrange(14)))
            self.assertEqual(longest_palindromic_block(t), brute_block(t), t)

    def test_block_work_grows_in_step_with_the_length(self):
        small, small_lines = lines_run(longest_palindromic_block, "a" * 200)
        large, large_lines = lines_run(longest_palindromic_block, "a" * 800)
        self.assertEqual((small, large), ((0, 200), (0, 800)))
        self.assertLess(large_lines / small_lines, 6)  # four times the length

    def test_content_percent(self):
        cases = {"": 100, "..": 100, "Race car": 100, "abcdef": 17, "xabcba": 83, "abca": 25}
        for text, want in cases.items():
            self.assertEqual(palindromic_content_percent(text), want, text)
        self.assertEqual(palindromic_content_percent("a" * 999 + "b"), 99)


if __name__ == "__main__":
    unittest.main()
