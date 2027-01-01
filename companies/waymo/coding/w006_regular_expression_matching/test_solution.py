"""Tests for w006. The slow reference matchers below are independent of the solution."""
import random
import re
import time
import unittest

from solution import contains_match, is_full_match, is_full_match_extended, is_glob_match


def slow_match(text, pattern, marks="*"):
    """Direct recursive definition, for short inputs only."""
    if not pattern:
        return not text
    symbol = pattern[0]
    mark = pattern[1] if len(pattern) > 1 and pattern[1] in marks else ""
    rest = pattern[1 + len(mark):]
    low = 0 if mark in ("*", "?") and mark else 1
    high = len(text) if mark in ("*", "+") and mark else 1
    for copies in range(0, high + 1):
        if copies > len(text):
            break
        if copies > 0 and symbol not in (".", text[copies - 1]):
            break
        if copies >= low and slow_match(text[copies:], rest, marks):
            return True
    return False


def slow_glob(text, pattern):
    if not pattern:
        return not text
    if pattern[0] == "*":
        return any(slow_glob(text[k:], pattern[1:]) for k in range(len(text) + 1))
    return bool(text) and pattern[0] in ("?", text[0]) and slow_glob(text[1:], pattern[1:])


def random_text(rng, limit, alphabet="ab"):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, limit)))


def random_pattern(rng, limit, marks):
    return "".join(rng.choice("ab.") + rng.choice(["", ""] + list(marks))
                   for _ in range(rng.randint(0, limit)))


class TestFullMatch(unittest.TestCase):
    def check(self, cases):
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(is_full_match(text, pattern), expected)

    def test_question_examples(self):
        self.check([
            ("stop", "st.p", True),
            ("stop", "sto", False),
            ("goo", "go*o", True),
            ("g", "go*", True),
            ("left", "x*le*f*t", True),
            ("lane", ".*", True),
            ("lane", ".*x", False),
            ("", "a*b*", True),
        ])

    def test_source_examples(self):
        self.check([("aa", "a", False), ("aa", "a*", True), ("ab", ".*", True)])

    def test_preparation_drills(self):
        self.check([
            ("", "", True), ("a", "", False), ("", ".", False),              # empty strings
            ("b", "a*b", True), ("go", "gx*o", True), ("a", "aa*", True),    # zero copies
            ("aaa", "a*a*", True), ("aba", "a*b*a*", True), ("abab", "a*b*a*", False),  # repeated stars
            ("aab", "a*", False), ("stops", "st.p", False),                  # prefix only
            ("a", "ab*", True), ("a", "ab*c", False),                        # the text ends first
        ])

    def test_empty_inputs(self):
        self.check([("", "", True), ("", ".", False), ("", ".*", True), ("", "a*b", False), ("a", "", False)])

    def test_match_covers_the_whole_text(self):
        self.check([("ab", "a", False), ("ab", "b", False), ("xab", "ab", False), ("aab", "a*", False)])

    def test_star_gives_back_characters(self):
        self.check([("aaa", "a*a", True), ("aaa", "a*aaa", True), ("aaa", "a*aaaa", False),
                    ("abcbc", ".*bc", True), ("abcbd", ".*bc", False)])

    def test_dot_star_may_take_different_characters(self):
        self.check([("abc", ".*", True), ("abc", "a.*c", True), ("ac", "a.c", False)])

    def test_star_binds_to_one_element_only(self):
        self.check([("abab", "ab*", False), ("abbb", "ab*", True), ("a", "ab*", True)])

    def test_special_characters_inside_the_text(self):
        self.check([("a.", "a.", True), ("a.", "ab", False), (".", "a", False), ("a*", "a*", False),
                    ("a*", "a.", True), ("**", ".*", True)])

    def test_plus_question_and_other_symbols_are_literal(self):
        self.check([("a+", "a+", True), ("aa", "a+", False), ("a?", "a?", True), ("", "+*", True),
                    ("++", "+*", True), ("[a]", "[a]", True), ("a\\", "a\\", True)])

    def test_case_newline_and_non_ascii(self):
        self.check([("A", "a", False), ("a\nb", "a.b", True), ("\n", ".", True), ("é道道", "é道*", True),
                    ("7²", "7.", True)])

    def test_bad_star_raises(self):
        for pattern in ("*", "*a", "a**", "a*b**", ".**"):
            for text in ("", "a", "zzz"):
                with self.subTest(text=text, pattern=pattern):
                    with self.assertRaises(ValueError):
                        is_full_match(text, pattern)

    def test_random_against_two_references(self):
        rng = random.Random(6)
        seen = {True: 0, False: 0}
        for _ in range(6000):
            text, pattern = random_text(rng, 7), random_pattern(rng, 5, "*")
            expected = slow_match(text, pattern)
            self.assertEqual(expected, re.fullmatch(pattern, text, re.DOTALL) is not None)
            self.assertIs(is_full_match(text, pattern), expected, (text, pattern))
            seen[expected] += 1
        self.assertGreater(min(seen.values()), 500)

    def test_many_stars_finish_quickly(self):
        self.assertIs(is_full_match("a" * 400, "a*" * 200 + "b"), False)
        self.assertIs(is_full_match("a" * 400, "a*" * 200), True)

    def test_long_inputs_do_not_hit_the_recursion_limit(self):
        self.assertIs(is_full_match("ab" * 10000, ".*b"), True)
        self.assertIs(is_full_match("ab", "x*" * 20000 + "ab"), True)
        self.assertIs(is_full_match("a" * 1500, "a" * 1500), True)

    def test_special_symbols_in_random_text(self):
        # A "*" or "." in the text is an ordinary character, so only the pattern gives it meaning.
        rng = random.Random(64)
        for _ in range(3000):
            text, pattern = random_text(rng, 6, "a.*"), random_pattern(rng, 4, "*")
            self.assertIs(is_full_match(text, pattern), slow_match(text, pattern), (text, pattern))

    def test_letter_seen_both_starred_and_plain(self):
        self.check([("aab", "a*ab*b", True), ("ab", "a*ab*b", True), ("b", "a*ab*b", False),
                    ("a", "a*ab*b", False), ("mississippi", "mis*is*p*.", False)])


class TestExtended(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("goo", "go+", True), ("g", "go+", False), ("go", "go+", True),
            ("color", "colou?r", True), ("colour", "colou?r", True), ("colouur", "colou?r", False),
            ("", "a+", False), ("", "a?", True), ("", "", True), ("aaa", "a+a+a+", True),
            ("aa", "a+a+a+", False), ("abc", ".+", True), ("aa", "a?", False), ("baab", "b.*b?", True),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(is_full_match_extended(text, pattern), expected)

    def test_bad_marks_raise(self):
        for pattern in ("+", "?a", "*a", "a+?", "a*+", "a??", "b.**"):
            for text in ("a", "", pattern):  # the text never excuses a misplaced mark
                with self.subTest(text=text, pattern=pattern):
                    with self.assertRaises(ValueError):
                        is_full_match_extended(text, pattern)

    def test_text_symbols_case_and_newline(self):
        cases = [
            (".", "a+", False), ("a+", "a+", False), ("?", "a?", False), ("+?*", ".+", True), ("a+", "a.?", True),
            ("\n", ".+", True), ("a\nb", "a.?b", True), ("A", "a+", False), ("aA", "a+", False),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(is_full_match_extended(text, pattern), expected)

    def test_random_against_two_references(self):
        rng = random.Random(61)
        for _ in range(5000):
            text, pattern = random_text(rng, 7), random_pattern(rng, 5, "*+?")
            expected = slow_match(text, pattern, "*+?")
            self.assertEqual(expected, re.fullmatch(pattern, text, re.DOTALL) is not None)
            self.assertIs(is_full_match_extended(text, pattern), expected, (text, pattern))


class TestContains(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("the lane ends", "l.ne", True), ("the lane ends", "l.nd", False), ("xxab", "ab", True),
            ("abxx", "ab", True), ("xabx", "ab", True), ("a", "ab", False), ("", "", True), ("abc", "", True),
            ("", "a*", True), ("bbb", "a*", True), ("", "a", False), ("aab", "ab", True), ("xacbx", "a.*b", True),
            ("ba", "a.*b", False),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(contains_match(text, pattern), expected)

    def test_bad_star_raises(self):
        for pattern in ("*", "a**", "a***"):
            for text in ("aaa", "", pattern):
                with self.subTest(text=text, pattern=pattern):
                    with self.assertRaises(ValueError):
                        contains_match(text, pattern)

    def test_text_symbols_case_and_newline(self):
        cases = [
            ("x.x", "a", False), ("b*", "ab*", False), ("x*x", "x.x", True), ("x\ny", "x.y", True),
            ("xAx", "a", False), ("x\n\ny", "x.*y", True),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(contains_match(text, pattern), expected)

    def test_overlapping_starts_and_long_input(self):
        # The successful piece starts while an earlier attempt is still open.
        self.assertIs(contains_match("aaab", "aab"), True)
        self.assertIs(contains_match("abababc", "ababc"), True)
        self.assertIs(contains_match("a" * 20000 + "b", "ab"), True)
        self.assertIs(contains_match("a" * 20000, "ab"), False)

    def test_starred_front_on_a_long_text_finishes_quickly(self):
        start = time.perf_counter()
        self.assertIs(contains_match("a" * 3000, "a*b"), False)
        self.assertLess(time.perf_counter() - start, 1.0)

    def test_random_against_all_pieces(self):
        rng = random.Random(62)
        for _ in range(3000):
            text, pattern = random_text(rng, 7, "abc"), random_pattern(rng, 5, "*")
            n = len(text)
            expected = any(slow_match(text[i:j], pattern) for i in range(n + 1) for j in range(i, n + 1))
            self.assertIs(contains_match(text, pattern), expected, (text, pattern))


class TestGlob(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("run_07.log", "run_??.log", True), ("run_7.log", "run_??.log", False), ("run_07.log", "*.log", True),
            ("run_07.logs", "*.log", False), ("", "", True), ("", "*", True), ("", "**", True), ("", "?", False),
            ("a", "", False), ("abc", "a**c", True), ("abcbc", "*bc", True), ("aab", "a", False),
            ("a.b", "a.b", True), ("axb", "a.b", False), ("*a", "*", True), ("*xb", "*b", True),
            ("abab", "*a?a*", True), ("abba", "*a?a*", False), ("abaca", "*a?a", True),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(is_glob_match(text, pattern), expected)

    def test_text_symbols_case_and_newline(self):
        cases = [
            ("a\nb", "a?b", True), ("a\n\nb", "a*b", True), ("a*b", "a?b", True), ("a?b", "axb", False),
            (".", "a", False), ("Run.log", "run.*", False), ("\n", "?", True),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(is_glob_match(text, pattern), expected)

    def test_many_stars_and_long_input_finish(self):
        self.assertIs(is_glob_match("a" * 2000, "*a" * 200 + "*b"), False)
        self.assertIs(is_glob_match("a" * 20000, "*" * 20000), True)

    def test_random_against_reference(self):
        rng = random.Random(63)
        for _ in range(6000):
            text = random_text(rng, 8, "ab*")
            pattern = random_text(rng, 7, "ab?**")
            self.assertIs(is_glob_match(text, pattern), slow_glob(text, pattern), (text, pattern))


if __name__ == "__main__":
    unittest.main()
