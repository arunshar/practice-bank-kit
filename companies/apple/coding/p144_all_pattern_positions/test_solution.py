"""Tests for p144. The reference answers come from brute force in this file."""

import itertools
import random
import unittest

from solution import find_pattern, find_patterns, find_separate_matches, iter_pattern


def brute(s, pattern):
    """Compare the pattern with the slice at every index."""
    return [i for i in range(len(s)) if s[i:i + len(pattern)] == pattern]


def brute_separate(s, pattern):
    picked = []
    for i in brute(s, pattern):
        if not picked or i >= picked[-1] + len(pattern):
            picked.append(i)
    return picked


EXAMPLES = [
    ("abcabc", "abc", [0, 3]),
    ("aaaa", "aa", [0, 1, 2]),
    ("hello", "xyz", []),
    ("abababa", "aba", [0, 2, 4]),
    ("aabaaab", "aab", [0, 4]),
    ("", "a", []),
    ("ab", "abc", []),
    ("abc", "abc", [0]),
    ("Abc abc", "abc", [4]),
]


class BaseProblem(unittest.TestCase):
    def test_question_examples(self):
        for s, pattern, expected in EXAMPLES:
            with self.subTest(s=s, pattern=pattern):
                self.assertEqual(find_pattern(s, pattern), expected)
                self.assertEqual(list(iter_pattern(s, pattern)), expected)

    def test_one_character(self):
        self.assertEqual(find_pattern("a", "a"), [0])
        self.assertEqual(find_pattern("banana", "a"), [1, 3, 5])

    def test_match_at_both_ends(self):
        self.assertEqual(find_pattern("xyaaxy", "xy"), [0, 4])

    def test_printable_characters_have_no_special_meaning(self):
        self.assertEqual(find_pattern("a.c abc a.c", "a.c"), [0, 8])
        self.assertEqual(find_pattern("* ** *", "*"), [0, 2, 3, 5])
        self.assertEqual(find_pattern("a  b", " "), [1, 2])

    def test_largest_source_input(self):
        s = "a" * 10_000
        self.assertEqual(find_pattern(s, "a" * 1_000), list(range(9_001)))
        self.assertEqual(find_pattern(s, "a" * 999 + "b"), [])
        self.assertEqual(find_pattern(s, "b" + "a" * 999), [])

    def test_long_repetitive_input(self):
        # Comparing each slice letter by letter would need about 10**10 steps here.
        n = 200_000
        s = "a" * n
        self.assertEqual(find_pattern(s, "a" * (n // 2) + "b"), [])
        self.assertEqual(len(find_pattern(s, "a" * (n // 2))), n // 2 + 1)

    def test_bad_arguments(self):
        for call in (find_pattern, find_separate_matches, iter_pattern):
            with self.subTest(call=call.__name__):
                with self.assertRaises(ValueError):
                    call("abc", "")  # iter_pattern raises before the first value
                with self.assertRaises(TypeError):
                    call("abc", None)
                with self.assertRaises(TypeError):
                    call("abc", ["a"])
        for call in (find_pattern, find_separate_matches):
            with self.assertRaises(TypeError):
                call(["a", "b"], "a")
            with self.assertRaises(TypeError):
                call(None, "a")

    def test_every_short_string(self):
        for n in range(7):
            for letters in itertools.product("ab", repeat=n):
                s = "".join(letters)
                for m in range(1, 5):
                    for chars in itertools.product("ab", repeat=m):
                        pattern = "".join(chars)
                        self.assertEqual(find_pattern(s, pattern), brute(s, pattern))
                        self.assertEqual(find_separate_matches(s, pattern),
                                         brute_separate(s, pattern))

    def test_random_against_brute_force(self):
        rng = random.Random(144)
        for _ in range(3000):
            letters = rng.choice(("ab", "abc", "aab"))
            s = "".join(rng.choice(letters) for _ in range(rng.randint(0, 30)))
            if s and rng.random() < 0.6:
                start = rng.randrange(len(s))
                pattern = s[start:start + rng.randint(1, 8)]
            else:
                pattern = "".join(rng.choice(letters) for _ in range(rng.randint(1, 6)))
            self.assertEqual(find_pattern(s, pattern), brute(s, pattern), (s, pattern))
            self.assertEqual(find_separate_matches(s, pattern), brute_separate(s, pattern),
                             (s, pattern))


class Generator(unittest.TestCase):
    def test_signal_comes_with_the_last_character(self):
        read = []

        def source():
            for char in "abcabcab":
                read.append(char)
                yield char

        matches = iter_pattern(source(), "abc")
        self.assertEqual(read, [])
        self.assertEqual(next(matches), 0)
        self.assertEqual("".join(read), "abc")
        self.assertEqual(next(matches), 3)
        self.assertEqual("".join(read), "abcabc")
        with self.assertRaises(StopIteration):
            next(matches)
        self.assertEqual("".join(read), "abcabcab")

    def test_endless_text(self):
        matches = iter_pattern(itertools.cycle("ab"), "aba")
        self.assertEqual([next(matches) for _ in range(5)], [0, 2, 4, 6, 8])

    def test_match_across_pieces(self):
        self.assertEqual(list(iter_pattern(["xa", "", "b", "cabc"], "abc")), [1, 4])
        self.assertEqual(list(iter_pattern([], "abc")), [])
        self.assertEqual(list(iter_pattern(["", ""], "abc")), [])

    def test_piece_that_is_not_a_string(self):
        matches = iter_pattern(["ab", 7], "ab")
        self.assertEqual(next(matches), 0)
        with self.assertRaises(TypeError):
            next(matches)

    def test_random_pieces(self):
        rng = random.Random(1441)
        for _ in range(1000):
            s = "".join(rng.choice("ab") for _ in range(rng.randint(0, 25)))
            pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 5)))
            cuts = sorted(rng.randint(0, len(s)) for _ in range(rng.randint(0, 5)))
            pieces = [s[a:b] for a, b in zip([0] + cuts, cuts + [len(s)])]
            self.assertEqual(list(iter_pattern(pieces, pattern)), brute(s, pattern),
                             (pieces, pattern))


class Separate(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_separate_matches("aaaa", "aa"), [0, 2])
        self.assertEqual(find_separate_matches("aaaaa", "aa"), [0, 2])
        self.assertEqual(find_separate_matches("abababa", "aba"), [0, 4])
        self.assertEqual(find_separate_matches("", "aba"), [])


class ManyPatterns(unittest.TestCase):
    def test_question_example(self):
        self.assertEqual(find_patterns("ushers", ["he", "she", "hers", "his"]),
                         {"he": [2], "she": [1], "hers": [2], "his": []})

    def test_keys_and_repeats(self):
        found = find_patterns("aaa", ["aa", "a", "aa", "aaaa"])
        self.assertEqual(found, {"aa": [0, 1], "a": [0, 1, 2], "aaaa": []})
        self.assertEqual(list(found), ["aa", "a", "aaaa"])
        self.assertEqual(find_patterns("abc", []), {})
        self.assertEqual(find_patterns("", ["a"]), {"a": []})

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            find_patterns("abc", ["a", ""])
        for s, patterns in (("abc", "ab"), ("abc", [1]), (None, ["a"])):
            with self.subTest(s=s, patterns=patterns), self.assertRaises(TypeError):
                find_patterns(s, patterns)

    def test_random_against_brute_force(self):
        rng = random.Random(1442)
        for _ in range(1500):
            letters = rng.choice(("ab", "abc"))
            s = "".join(rng.choice(letters) for _ in range(rng.randint(0, 25)))
            patterns = ["".join(rng.choice(letters) for _ in range(rng.randint(1, 5)))
                        for _ in range(rng.randint(0, 7))]
            expected = {pattern: brute(s, pattern) for pattern in patterns}
            self.assertEqual(find_patterns(s, patterns), expected, (s, patterns))

class Adversarial(unittest.TestCase):
    def test_patterns_that_need_several_fallbacks(self):
        # Every pattern of 5 to 9 letters over two letters. Each text starts with a part
        # of the pattern and then repeats it, so a wrong fallback loses or adds a match.
        for m in range(5, 10):
            for letters in itertools.product("ab", repeat=m):
                pattern = "".join(letters)
                for cut in range(1, m):
                    s = pattern[:cut] + pattern + pattern[cut:]
                    self.assertEqual(find_pattern(s, pattern), brute(s, pattern), (s, pattern))

    def test_many_patterns_that_end_at_the_same_character(self):
        patterns = ["a" * size for size in range(50, 0, -1)] + ["ba", "aab", "b"]
        s = "a" * 120 + "b" + "a" * 60
        found = find_patterns(s, patterns)
        self.assertEqual(found, {pattern: brute(s, pattern) for pattern in patterns})
        self.assertEqual(list(found), patterns)


if __name__ == "__main__":
    unittest.main()
