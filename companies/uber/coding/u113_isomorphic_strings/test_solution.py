import itertools
import random
import unittest

from solution import (
    group_isomorphic,
    is_isomorphic,
    is_isomorphic_alternative,
    matches_pattern,
)

BOTH = (is_isomorphic, is_isomorphic_alternative)
ALPHABET = "abc"
SWAPS = [dict(zip(ALPHABET, p)) for p in itertools.permutations(ALPHABET)]


def brute_by_swaps(s, t):
    """Try every one-to-one replacement of the three letters."""
    return any("".join(swap[char] for char in s) == t for swap in SWAPS)


def brute_by_pairs(s, t):
    """Two positions must agree in s exactly when they agree in t."""
    return len(s) == len(t) and all(
        (s[i] == s[j]) == (t[i] == t[j]) for i in range(len(s)) for j in range(i)
    )


class BaseTests(unittest.TestCase):
    def check(self, s, t, expected):
        for function in BOTH:
            with self.subTest(function=function.__name__, s=s[:20], t=t[:20]):
                self.assertIs(function(s, t), expected)
                self.assertIs(function(t, s), expected)

    def test_source_examples(self):
        self.check("egg", "add", True)
        self.check("foo", "bar", False)

    def test_two_characters_meet_at_one(self):
        # check() runs both directions, so this is also one character that splits.
        self.check("ab", "aa", False)
        self.check("abab", "cccc", False)

    def test_swapped_letters(self):
        self.check("ab", "ba", True)
        self.check("badc", "abcd", True)

    def test_conflict_only_at_the_last_position(self):
        self.check("abca", "xyzy", False)
        self.check("abcd", "xyzx", False)

    def test_spaces_digits_and_case(self):
        self.check("a1 a1", "b b b", False)
        self.check("a1 a1", "b\x00~b\x00", True)
        self.check("aA", "bb", False)
        self.check("aA", "Aa", True)

    def test_lengths(self):
        self.check("", "", True)
        self.check("", "a", False)
        self.check("ab", "abc", False)
        self.check("x", "y", True)

    def test_every_ascii_character(self):
        every = "".join(map(chr, range(128)))
        self.check(every, every[1:] + every[0], True)
        self.check(every, every[:-1] + every[0], False)

    def test_largest_size(self):
        n = 50_000
        self.check("ab" * (n // 2), "ba" * (n // 2), True)
        self.check("a" * n, "a" * (n - 1) + "b", False)

    def test_every_short_pair(self):
        for length in range(5):
            words = ["".join(p) for p in itertools.product(ALPHABET, repeat=length)]
            for s, t in itertools.product(words, repeat=2):
                expected = brute_by_swaps(s, t)
                for function in BOTH:
                    self.assertIs(function(s, t), expected, (s, t))

    def test_random_against_pairs(self):
        rng = random.Random(113)
        for _ in range(3000):
            n = rng.randint(1, 10)
            letters = "abcdef"[: rng.randint(1, 6)]
            s = "".join(rng.choices(letters, k=n))
            shuffled = rng.sample(letters, len(letters))
            t = [shuffled[letters.index(char)] for char in s]
            if rng.random() < 0.6:  # one change often breaks the match
                t[rng.randrange(n)] = rng.choice(letters)
            t = "".join(t)
            self.check(s, t, brute_by_pairs(s, t))


class GroupTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            group_isomorphic(["egg", "foo", "bar", "add", "car"]),
            [["egg", "foo", "add"], ["bar", "car"]],
        )

    def test_empty_words_repeats_and_lengths(self):
        self.assertEqual(group_isomorphic([]), [])
        self.assertEqual(
            group_isomorphic(["aa", "", "a", "bb", "", "aa", "b"]),
            [["aa", "bb", "aa"], ["", ""], ["a", "b"]],
        )

    def test_shapes_with_more_than_ten_letters(self):
        # As joined digits, both words would read 0 1 2 3 4 5 6 7 8 9 1 0.
        self.assertEqual(
            group_isomorphic(["abcdefghijk", "abcdefghijba"]),
            [["abcdefghijk"], ["abcdefghijba"]],
        )

    def test_random_against_pairs(self):
        rng = random.Random(1131)
        for _ in range(300):
            words = [
                "".join(rng.choices(ALPHABET, k=rng.randint(0, 4)))
                for _ in range(rng.randint(0, 8))
            ]
            expected = []
            for word in words:
                for group in expected:
                    if brute_by_pairs(group[0], word):
                        group.append(word)
                        break
                else:
                    expected.append([word])
            self.assertEqual(group_isomorphic(words), expected, words)


class PatternTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(matches_pattern("abba", ["go", "stop", "stop", "go"]), True)
        self.assertIs(matches_pattern("abba", ["go", "go", "go", "go"]), False)

    def test_conflicts(self):
        self.assertIs(matches_pattern("aa", ["x", "y"]), False)
        self.assertIs(matches_pattern("ab", ["x", "x"]), False)
        self.assertIs(matches_pattern("aba", ["x", "y", "y"]), False)

    def test_lengths_and_empty_input(self):
        self.assertIs(matches_pattern("", []), True)
        self.assertIs(matches_pattern("a", []), False)
        self.assertIs(matches_pattern("ab", ["x"]), False)
        self.assertIs(matches_pattern("a", ["x", "x"]), False)
        self.assertIs(matches_pattern("a", [""]), True)

    def test_a_word_may_equal_a_pattern_character(self):
        self.assertIs(matches_pattern("ab", ["b", "a"]), True)
        self.assertIs(matches_pattern("ab", ["b", "b"]), False)

    def test_random_against_pairs(self):
        rng = random.Random(1132)
        for _ in range(2000):
            n = rng.randint(0, 6)
            pattern = "".join(rng.choices(ALPHABET, k=n))
            words = rng.choices(["go", "stop", "a", ""], k=n)
            self.assertIs(
                matches_pattern(pattern, words), brute_by_pairs(pattern, words)
            )


class AdversarialTests(unittest.TestCase):
    def test_both_strings_use_the_same_letters(self):
        for function in BOTH:
            with self.subTest(function=function.__name__):
                self.assertIs(function("abcb", "bcac"), True)  # a to b, b to c, c to a
                self.assertIs(function("abab", "abba"), False)  # equal letter counts
                self.assertIs(function("aab", "baa"), False)

    def test_only_one_direction_sees_the_last_conflict(self):
        for function in BOTH:
            with self.subTest(function=function.__name__):
                self.assertIs(function("abcabcd", "xyzxyzx"), False)
                self.assertIs(function("xyzxyzx", "abcabcd"), False)
        self.assertIs(matches_pattern("abcd", ["x", "y", "z", "x"]), False)
        self.assertEqual(group_isomorphic(["abab", "abba", "cdcd", "aabb"]),
                         [["abab", "cdcd"], ["abba"], ["aabb"]])


if __name__ == "__main__":
    unittest.main()
