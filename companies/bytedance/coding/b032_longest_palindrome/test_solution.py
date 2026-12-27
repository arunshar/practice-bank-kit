"""Tests for b032. Run: practicebank test b032 --target solution"""
import random
import unittest

from solution import (
    PalindromeChecker,
    PalindromeStream,
    count_palindromic_substrings,
    longest_palindrome,
    longest_palindrome_dp,
    longest_palindrome_manacher,
    longest_palindrome_starts,
    palindrome_radii,
)

# The sources show no example. (input, leftmost longest piece, number of palindromic pieces)
OWN_EXAMPLES = [
    ("", "", 0),
    ("z", "z", 1),
    ("aa", "aa", 3),
    ("ab", "a", 2),
    ("aaaa", "aaaa", 10),
    ("xnoony", "noon", 8),
    ("racecar", "racecar", 10),
    ("abacdc", "aba", 8),
    ("abcd", "a", 4),
    ("baaab", "baaab", 9),
    ("abb", "bb", 4),  # the answer touches the end of the string
    ("bba", "bb", 4),  # the answer touches the start of the string
    ("aabbaaX", "aabbaa", 12),
    ("Abba", "bb", 5),  # upper case and lower case differ
    ("a b a", "a b a", 7),  # a space counts
    ("#a#", "#a#", 4),  # the usual separator character is legal input
    ("##", "##", 3),
    ("a#b", "a", 3),
    ("^aa$", "aa", 5),  # the usual sentinel characters are legal input
    ("\x00a\x00", "\x00a\x00", 4),
    ("1\u0661", "1", 2),  # an ASCII digit and an Arabic digit are different characters
    ("\u4e0a\u6d77\u4e0a", "\u4e0a\u6d77\u4e0a", 4),
]

BASE_FUNCTIONS = [longest_palindrome, longest_palindrome_dp, longest_palindrome_manacher]


def brute_ranges(s):
    """Every non-empty palindromic range (start, end), with the end exclusive."""
    return [
        (i, j)
        for i in range(len(s))
        for j in range(i + 1, len(s) + 1)
        if s[i:j] == s[i:j][::-1]
    ]


def brute_longest(s):
    best = ""
    for i, j in brute_ranges(s):
        if j - i > len(best):
            best = s[i:j]
    return best


def random_texts(seed, rounds, max_length):
    """Mix plain random strings with strings that have long mirrored parts."""
    rng = random.Random(seed)
    for _ in range(rounds):
        alphabet = rng.choice(["a", "ab", "abc", "a#", "aB \u00e9"])
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, max_length)))
        if rng.random() < 0.4:
            s = s + s[::-1][rng.randint(0, 1):] + rng.choice(["", "a", s])
        yield s


class CountingItem:
    """A value that counts how often it is compared."""

    comparisons = 0

    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        CountingItem.comparisons += 1
        return isinstance(other, CountingItem) and self.value == other.value

    __hash__ = None


class BaseAndManacherTests(unittest.TestCase):
    def test_examples(self):
        for function in BASE_FUNCTIONS:
            for s, expected, _ in OWN_EXAMPLES:
                with self.subTest(function=function.__name__, s=s):
                    self.assertEqual(function(s), expected)

    def test_leftmost_piece_wins_a_tie(self):
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function("abaxcdc"), "aba")
                self.assertEqual(function("xaaybbz"), "aa")
                self.assertEqual(function("cdcabaefe"), "cdc")

    def test_all_short_strings(self):
        texts = [""]
        for _ in range(7):
            texts += [t + ch for t in texts for ch in "ab" if len(t) < 7]
        for s in set(texts):
            expected = brute_longest(s)
            for function in BASE_FUNCTIONS:
                with self.subTest(function=function.__name__, s=s):
                    self.assertEqual(function(s), expected)

    def test_random_against_brute_force(self):
        for s in random_texts(seed=32, rounds=600, max_length=14):
            expected = brute_longest(s)
            for function in BASE_FUNCTIONS:
                with self.subTest(function=function.__name__, s=s):
                    self.assertEqual(function(s), expected)

    def test_nested_mirrors(self):
        """Fibonacci words and doubled mirrors reach the edge in many different ways."""
        words = ["a", "ab"]
        while len(words[-1]) < 60:
            words.append(words[-1] + words[-2])
        mirror = ""
        for ch in "abcab":
            mirror = mirror + ch + mirror
        for s in words + [w + w[::-1] for w in words] + [mirror, mirror + "c", "b" + mirror]:
            expected = brute_longest(s)
            for function in BASE_FUNCTIONS:
                with self.subTest(function=function.__name__, s=s):
                    self.assertEqual(function(s), expected)

    def test_code_points_are_not_normalized(self):
        """An accent as a separate code point breaks the mirror, as assumption 5 says."""
        for function in BASE_FUNCTIONS:
            self.assertEqual(function("\u00e9t\u00e9"), "\u00e9t\u00e9")
            self.assertEqual(function("e\u0301te\u0301"), "e")

    def test_base_on_input_longer_than_the_recursion_limit(self):
        self.assertEqual(longest_palindrome("a" * 1500), "a" * 1500)
        self.assertEqual(longest_palindrome("x" + "ab" * 600), "ab" * 599 + "a")


class RadiiTests(unittest.TestCase):
    def test_hand_traced_radii(self):
        self.assertEqual(palindrome_radii(""), [0])
        self.assertEqual(palindrome_radii("a"), [0, 1, 0])
        self.assertEqual(palindrome_radii("aa"), [0, 1, 2, 1, 0])
        self.assertEqual(palindrome_radii("aba"), [0, 1, 0, 3, 0, 1, 0])
        self.assertEqual(palindrome_radii("abb"), [0, 1, 0, 1, 2, 1, 0])

    def test_radii_match_the_definition(self):
        for s in random_texts(seed=33, rounds=400, max_length=12):
            expected = [0] * (2 * len(s) + 1)
            for start, end in brute_ranges(s):
                expected[start + end] = max(expected[start + end], end - start)
            with self.subTest(s=s):
                self.assertEqual(palindrome_radii(s), expected)

    def test_number_of_character_comparisons_is_linear(self):
        """Only characters are counted, because comparing two separators calls no __eq__ here.

        Each position fails at most once (2n + 1), and at most n successes are between characters.
        """
        n = 600
        for text in ("a" * n, "ab" * (n // 2), "a" * (n // 2) + "b" * (n // 2), "aab" * (n // 3)):
            items = [CountingItem(ch) for ch in text]
            CountingItem.comparisons = 0
            palindrome_radii(items)
            with self.subTest(text=text[:6]):
                self.assertLessEqual(CountingItem.comparisons, 3 * n + 1)

    def test_manacher_on_a_long_input(self):
        s = "b" + "a" * 20_000 + "c"
        self.assertEqual(longest_palindrome_manacher(s), "a" * 20_000)

    def test_items_that_equal_the_separator(self):
        """None is the internal separator, and it must still be safe as an item."""
        self.assertEqual(palindrome_radii([None]), [0, 1, 0])
        self.assertEqual(palindrome_radii([None, None]), [0, 1, 2, 1, 0])
        self.assertEqual(palindrome_radii([None, 0, None]), [0, 1, 0, 3, 0, 1, 0])
        self.assertEqual(palindrome_radii([0, None]), [0, 1, 0, 1, 0])


class AllLongestTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_palindrome_starts(""), (0, []))
        self.assertEqual(longest_palindrome_starts("abcd"), (1, [0, 1, 2, 3]))
        self.assertEqual(longest_palindrome_starts("abaxcdc"), (3, [0, 4]))
        self.assertEqual(longest_palindrome_starts("ababa"), (5, [0]))
        self.assertEqual(longest_palindrome_starts("ababXbaba"), (9, [0]))
        self.assertEqual(longest_palindrome_starts("abab"), (3, [0, 1]))  # the two pieces overlap
        self.assertEqual(longest_palindrome_starts("aaxaa"), (5, [0]))
        self.assertEqual(longest_palindrome_starts("aaxyaa"), (2, [0, 4]))  # equal text twice

    def test_random_against_brute_force(self):
        for s in random_texts(seed=34, rounds=400, max_length=12):
            ranges = brute_ranges(s)
            length = max((j - i for i, j in ranges), default=0)
            starts = [i for i, j in ranges if j - i == length]
            with self.subTest(s=s):
                self.assertEqual(longest_palindrome_starts(s), (length, starts))


class CountTests(unittest.TestCase):
    def test_examples(self):
        for s, _, expected in OWN_EXAMPLES:
            with self.subTest(s=s):
                self.assertEqual(count_palindromic_substrings(s), expected)

    def test_random_against_brute_force(self):
        for s in random_texts(seed=35, rounds=400, max_length=12):
            with self.subTest(s=s):
                self.assertEqual(count_palindromic_substrings(s), len(brute_ranges(s)))


class CheckerTests(unittest.TestCase):
    def test_every_range_of_random_texts(self):
        for s in random_texts(seed=36, rounds=150, max_length=10):
            checker = PalindromeChecker(s)
            for i in range(len(s) + 1):
                for j in range(i, len(s) + 1):
                    with self.subTest(s=s, i=i, j=j):
                        self.assertIs(checker.is_palindrome(i, j), s[i:j] == s[i:j][::-1])

    def test_empty_range_is_a_palindrome(self):
        checker = PalindromeChecker("abc")
        for i in range(4):
            self.assertTrue(checker.is_palindrome(i, i))
        self.assertTrue(PalindromeChecker("").is_palindrome(0, 0))

    def test_bad_ranges_raise(self):
        checker = PalindromeChecker("abc")
        for left, right in ((-1, 1), (-2, -1), (-1, -1), (0, 4), (4, 4), (2, 1), (3, 0)):
            with self.subTest(left=left, right=right):
                with self.assertRaises(ValueError):
                    checker.is_palindrome(left, right)
        with self.assertRaises(ValueError):
            PalindromeChecker("").is_palindrome(0, 1)


class StreamTests(unittest.TestCase):
    def test_small_trace(self):
        stream = PalindromeStream()
        self.assertEqual(stream.best(), "")
        self.assertEqual(stream.feed(""), 0)
        self.assertEqual(stream.feed("no"), 1)
        self.assertEqual(stream.best(), "n")
        self.assertEqual(stream.feed("on"), 4)  # the piece crosses a chunk border
        self.assertEqual(stream.best(), "noon")
        self.assertEqual(stream.feed(""), 4)
        self.assertEqual(stream.feed("xyz"), 4)
        self.assertEqual(stream.best(), "noon")

    def test_every_prefix_of_random_texts(self):
        for s in random_texts(seed=37, rounds=250, max_length=12):
            stream = PalindromeStream()
            for end, ch in enumerate(s, 1):
                expected = brute_longest(s[:end])
                with self.subTest(s=s, end=end):
                    self.assertEqual(stream.feed(ch), len(expected))
                    self.assertEqual(stream.best(), expected)

    def test_chunk_borders_do_not_matter(self):
        rng = random.Random(38)
        for s in random_texts(seed=39, rounds=150, max_length=20):
            stream = PalindromeStream()
            position = 0
            while position < len(s):
                step = rng.randint(0, 5)
                stream.feed(s[position:position + step])
                position += step
            with self.subTest(s=s):
                self.assertEqual(stream.best(), brute_longest(s))

    def test_long_stream(self):
        stream = PalindromeStream()
        self.assertEqual(stream.feed("a" * 10_000), 10_000)
        self.assertEqual(stream.feed("b"), 10_000)
        self.assertEqual(stream.feed("a" * 10_000), 20_001)


if __name__ == "__main__":
    unittest.main()
