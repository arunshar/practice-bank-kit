import itertools
import random
import tracemalloc
import unittest

from solution import (
    FIRST_VERSION_LIMIT,
    matches,
    matches_extended,
    matches_fast,
    matches_first,
    matches_regex,
    matches_repeat,
)

EXAMPLES = [
    ("AAPL", "AAPL", True),
    ("AAPL", "AA", False),
    ("AAPL", "A*L", True),
    ("AAPL", "AAPL*", True),
    ("abcbd", "a*bd", True),
    ("abab", "ab*aba", False),
    ("", "*", True),
    ("", "", True),
    ("a", "", False),
]

EDGES = [
    ("", "a", False),
    ("", "***", True),
    ("", "*a", False),
    ("AA", "AAPL", False),
    ("abc", "***", True),
    ("abc", "a**c", True),
    ("abc", "*b", False),
    ("abc", "b*", False),
    ("aba", "ab*a", True),
    ("aba", "ab*ba", False),
    ("ab", "a*b", True),
    ("a", "a*a", False),
    ("aaa", "a*a*a*a", False),
    ("mississippi", "m*iss*ppi", True),
    ("mississippi", "m*issip*issippi", False),
    ("abcabd", "*abd", True),
    ("abab", "*ab", True),  # the pattern ends once while text is left
    ("aab", "*ab", True),  # the retry must reuse a character it already read
    ("aaab", "*aab*", True),
    ("ababac", "*abac*c", False),
    ("ababacc", "*abac*c", True),
    # Digits from different scripts are different characters, and so are
    # composed and decomposed accents. A character outside the BMP is one character.
    ("\u0661", "1", False),
    ("\u00e9", "e\u0301", False),
    ("x\U0001f600y", "x*y", True),
    # A star in the text is an ordinary character.
    ("*", "*", True),
    ("*ab", "*b", True),
    ("**ab", "*ab", True),
    ("a*b", "a*b", True),
    ("a*b", "ab", False),
    ("*", "a", False),
    # These characters are not special, and case matters.
    ("abc", "a?c", False),
    ("abc", "a.c", False),
    ("a?c", "a?c", True),
    ("a\\b", "a\\*", True),
    ("Abc", "a*", False),
    ("a\nb", "a*b", True),
    ("\u00e9t\u00e9", "\u00e9*\u00e9", True),
    ("\u00e9", "e*", False),
]

BAD_TYPES = [(None, "a"), ("a", None), (b"a", "a"), ("a", b"a"), (1, "1"), (["a"], "a")]


def brute(text, pattern):
    """Try every length for every star."""
    if not pattern:
        return not text
    if pattern[0] == "*":
        return any(brute(text[i:], pattern[1:]) for i in range(len(text) + 1))
    return bool(text) and text[0] == pattern[0] and brute(text[1:], pattern[1:])


def brute_repeat(text, pattern):
    """Try every number of copies for every repeated character."""
    if not pattern:
        return not text
    if len(pattern) > 1 and pattern[1] == "*":
        copies = 0
        while True:
            if brute_repeat(text[copies:], pattern[2:]):
                return True
            if copies == len(text) or text[copies] != pattern[0]:
                return False
            copies += 1
    return bool(text) and text[0] == pattern[0] and brute_repeat(text[1:], pattern[1:])


def brute_extended(text, pattern):
    if not pattern:
        return not text
    if pattern[0] == "*":
        return any(brute_extended(text[i:], pattern[1:]) for i in range(len(text) + 1))
    if not text:
        return False
    if pattern[0] == "\\":
        return pattern[1] == text[0] and brute_extended(text[1:], pattern[2:])
    return pattern[0] in ("?", text[0]) and brute_extended(text[1:], pattern[1:])


def random_word(rng, alphabet, longest):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))


class SharedCases:
    """Cases that matches and matches_fast must both pass."""

    def check(self, text, pattern, expected):
        with self.subTest(text=text[:40], pattern=pattern[:40]):
            self.assertIs(self.function(text, pattern), expected)

    def test_examples(self):
        for case in EXAMPLES:
            self.check(*case)

    def test_edges(self):
        for case in EDGES:
            self.check(*case)

    def test_pieces_that_repeat_inside_themselves(self):
        self.check("aaabaaaab", "*aaaab*", True)
        self.check("aabaabaaa", "*aabaaa*", True)
        self.check("abababca", "*ababca*", True)
        self.check("aabaabaab", "*aabaaa*", False)
        # A middle piece may not reach into the text that the last piece needs.
        self.check("xaby", "x*aby*y", False)
        self.check("ab", "*ab*b", False)
        self.check("a\x00b", "a*\x00b", True)

    def test_random_long_pieces(self):
        rng = random.Random(465)
        for _ in range(1500):
            text = random_word(rng, "ab", 40)
            pattern = "*".join(random_word(rng, "aab", 6) for _ in range(rng.randint(2, 4)))
            row = [True] + [False] * len(text)  # row[t]: the pattern so far covers text[:t]
            for char in pattern:
                if char == "*":
                    for t in range(1, len(text) + 1):
                        row[t] = row[t] or row[t - 1]
                else:
                    row = [False] + [row[t] and text[t] == char for t in range(len(text))]
            self.assertIs(self.function(text, pattern), row[-1], (text, pattern))

    def test_all_small_inputs(self):
        texts = ["".join(w) for n in range(5) for w in itertools.product("ab", repeat=n)]
        patterns = ["".join(w) for n in range(5) for w in itertools.product("ab*", repeat=n)]
        for text in texts:
            for pattern in patterns:
                self.assertIs(self.function(text, pattern), brute(text, pattern), (text, pattern))

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        seen = set()
        for _ in range(6000):
            text = random_word(rng, "aab*", 10)
            pattern = random_word(rng, "aab**", 8)
            expected = brute(text, pattern)
            seen.add(expected)
            self.assertIs(self.function(text, pattern), expected, (text, pattern))
        self.assertEqual(seen, {True, False})

    def test_long_text(self):
        self.check("ab" * 100_000, "*ba*ab", True)
        self.check("ab" * 100_000, "*bb*", False)
        self.check("a" * 200_000, "a*" * 2_500, True)

    def test_long_pattern_without_star(self):
        self.check("x" * 5_000, "x" * 5_000, True)
        self.check("x" * 5_001, "x" * 5_000, False)

    def test_bad_types(self):
        for text, pattern in BAD_TYPES:
            with self.subTest(text=text, pattern=pattern):
                with self.assertRaises(ValueError):
                    self.function(text, pattern)


class TestMatches(SharedCases, unittest.TestCase):
    function = staticmethod(matches)


class TestMatchesFirst(SharedCases, unittest.TestCase):
    function = staticmethod(matches_first)

    # The two long cases of SharedCases are beyond this version's limit.
    def test_long_text(self):
        half = FIRST_VERSION_LIMIT // 2
        self.check("a" * half, "*" * half, True)
        self.check("a" * half, "a" * half, True)
        self.check("a" * (FIRST_VERSION_LIMIT - 2), "*b", False)

    def test_long_pattern_without_star(self):
        for text, pattern in (("a" * FIRST_VERSION_LIMIT, "*"), ("", "*" * (FIRST_VERSION_LIMIT + 1))):
            with self.subTest(text=len(text), pattern=len(pattern)):
                with self.assertRaises(ValueError):
                    matches_first(text, pattern)


class TestFollowUpTwoMemory(unittest.TestCase):
    def test_extra_memory_stays_small(self):
        text = "ab" * 25_000 + "c"
        pattern = "*ab*" + "b*" * 1_000 + "c"
        tracemalloc.start()
        try:
            result = matches(text, pattern)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertIs(result, True)
        self.assertLess(peak, 8_000)


class TestMatchesFast(SharedCases, unittest.TestCase):
    function = staticmethod(matches_fast)

    def test_long_repetitive_input(self):
        text = "a" * 200_000
        self.check(text, "*" + "a" * 4_000 + "b*", False)
        self.check(text + "b", "*" + "a" * 4_000 + "b*", True)


class TestMatchesRepeat(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("aab", "c*a*b", True),
            ("aa", "a*b*a", True),
            ("ab", "a*", False),
            ("", "", True),
            ("a", "", False),
            ("", "a", False),
            ("", "a*", True),
            ("", "a*b*", True),
            ("", "a*b", False),
            ("aaa", "a*a", True),
            ("a", "a*aa", False),
            ("b", "a*", False),
            ("ba", "a*b", False),
            ("abc", "a.c", False),
            ("...", ".*", True),
            ("abc", ".*", False),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(matches_repeat(text, pattern), expected)

    def test_repeating_character_beside_equal_plain_ones(self):
        # The count of copies must be exact at both ends of its range.
        for size in range(6):
            with self.subTest(size=size):
                self.assertIs(matches_repeat("a" * size, "aa*a"), size >= 2)
                self.assertIs(matches_repeat("a" * size, "a*b*a*"), True)
        self.assertIs(matches_repeat("\u0661\u0661", "1*"), False)

    def test_badly_placed_star(self):
        for pattern in ("*", "*a", "a**", "ab**c", "a*b**"):
            for text in ("", "a", "zzz"):
                with self.subTest(text=text, pattern=pattern):
                    with self.assertRaises(ValueError):
                        matches_repeat(text, pattern)

    def test_random_against_brute_force(self):
        rng = random.Random(461)
        seen = set()
        for _ in range(8000):
            text = random_word(rng, "aab", 8)
            pattern = "".join(
                rng.choice("aab") + rng.choice(["", "*"]) for _ in range(rng.randint(0, 6))
            )
            expected = brute_repeat(text, pattern)
            seen.add(expected)
            self.assertIs(matches_repeat(text, pattern), expected, (text, pattern))
        self.assertEqual(seen, {True, False})

    def test_long_inputs(self):
        self.assertIs(matches_repeat("a" * 5_000, "a*" * 50), True)
        self.assertIs(matches_repeat("a" * 5_000, "a*" * 50 + "b"), False)

    def test_bad_types(self):
        for text, pattern in BAD_TYPES:
            with self.subTest(text=text, pattern=pattern):
                with self.assertRaises(ValueError):
                    matches_repeat(text, pattern)


def brute_regex(text, pattern):
    """Try every number of copies for every repeated item."""
    if not pattern:
        return not text
    if len(pattern) > 1 and pattern[1] == "*":
        copies = 0
        while True:
            if brute_regex(text[copies:], pattern[2:]):
                return True
            if copies == len(text) or pattern[0] not in (".", text[copies]):
                return False
            copies += 1
    return bool(text) and pattern[0] in (".", text[0]) and brute_regex(text[1:], pattern[1:])


class TestMatchesRegex(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("ab", ".*", True),
            ("aab", "c*a*b", True),
            ("abc", "a.c", True),
            ("ab", ".", False),
            ("", ".", False),
            ("", ".*", True),
            ("", "", True),
            ("a", "", False),
            ("a.c", "a.c", True),
            ("ac", "a.c", False),
            ("aa", "a", False),
            ("aa", "a*", True),
            ("mississippi", "mis*is*p*.", False),
            ("mississippi", "mis*is*ip*.", True),
            ("ab", ".*c", False),
            ("a\nb", "a.b", True),
            ("x\U0001f600y", "x.y", True),
            ("e\u0301", ".", False),
            ("a*b", "a.b", True),
            ("abc", "a?c", False),
            ("a?c", "a?c", True),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(matches_regex(text, pattern), expected)

    def test_dot_stays_plain_elsewhere(self):
        for function in (matches, matches_fast, matches_first, matches_repeat, matches_extended):
            with self.subTest(function=function.__name__):
                self.assertIs(function("a", "."), False)
                self.assertIs(function(".", "."), True)

    def test_badly_placed_star(self):
        for pattern in ("*", "*a", "a**", ".**", "a*.**"):
            for text in ("", "a", "zzz"):
                with self.subTest(text=text, pattern=pattern):
                    with self.assertRaises(ValueError):
                        matches_regex(text, pattern)

    def test_random_against_brute_force(self):
        rng = random.Random(463)
        seen = set()
        for _ in range(8000):
            text = random_word(rng, "aab.", 8)
            pattern = "".join(
                rng.choice("aab.") + rng.choice(["", "*"]) for _ in range(rng.randint(0, 6))
            )
            expected = brute_regex(text, pattern)
            seen.add(expected)
            self.assertIs(matches_regex(text, pattern), expected, (text, pattern))
        self.assertEqual(seen, {True, False})

    def test_long_inputs(self):
        self.assertIs(matches_regex("ab" * 2_500, ".*" * 50), True)
        self.assertIs(matches_regex("ab" * 2_500, ".*" * 50 + "c"), False)

    def test_bad_types(self):
        for text, pattern in BAD_TYPES:
            with self.subTest(text=text, pattern=pattern):
                with self.assertRaises(ValueError):
                    matches_regex(text, pattern)


class TestMatchesExtended(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("a*c", r"a\*?", True),
            ("abc", r"a\*?", False),
            ("", "?", False),
            ("a", "?", True),
            ("ab", "?", False),
            ("a", "?*", True),
            ("", "?*", False),
            ("a", "?*?", False),
            ("ab", "?*?", True),
            ("abcde", "*c?e", True),
            ("?", r"\?", True),
            ("a", r"\?", False),
            ("a", r"\a", True),
            ("\\", r"\\", True),
            ("\\abc", r"\\*", True),
            ("x*", r"*\*", True),
            ("x*y", r"*\*", False),
            ("**x*", r"*\*", True),
            ("", r"\*", False),
            ("", "", True),
        ]
        for text, pattern, expected in cases:
            with self.subTest(text=text, pattern=pattern):
                self.assertIs(matches_extended(text, pattern), expected)

    def test_unfinished_escape(self):
        for pattern in ("\\", "a\\", "*\\", "\\\\\\"):
            for text in ("", "a", "zz"):
                with self.subTest(text=text, pattern=pattern):
                    with self.assertRaises(ValueError):
                        matches_extended(text, pattern)

    def test_random_against_brute_force(self):
        rng = random.Random(462)
        pieces = ["a", "b", "*", "*", "?", r"\*", r"\?", r"\\", r"\a"]
        seen = set()
        for _ in range(8000):
            text = random_word(rng, "aab*?\\", 8)
            pattern = "".join(rng.choice(pieces) for _ in range(rng.randint(0, 6)))
            expected = brute_extended(text, pattern)
            seen.add(expected)
            self.assertIs(matches_extended(text, pattern), expected, (text, pattern))
        self.assertEqual(seen, {True, False})

    def test_long_text(self):
        self.assertIs(matches_extended("ab" * 100_000, "*?a*b"), True)
        self.assertIs(matches_extended("ab" * 100_000, r"*\**"), False)

    def test_bad_types(self):
        for text, pattern in BAD_TYPES:
            with self.subTest(text=text, pattern=pattern):
                with self.assertRaises(ValueError):
                    matches_extended(text, pattern)


if __name__ == "__main__":
    unittest.main()
