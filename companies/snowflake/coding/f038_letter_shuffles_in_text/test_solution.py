import random
import time
import tracemalloc
import unittest

from solution import (
    AnagramStream,
    contains_anagram,
    find_anagrams,
    find_disjoint_anagrams,
    find_near_anagrams,
)


def brute_starts(s, p):
    size, want = len(p), sorted(p)
    return [i for i in range(len(s) - size + 1) if sorted(s[i:i + size]) == want]


def brute_disjoint(s, p):
    result, i = [], 0
    while i + len(p) <= len(s):
        if sorted(s[i:i + len(p)]) == sorted(p):
            result.append(i)
            i += len(p)
        else:
            i += 1
    return result


def brute_changes(run, p):
    """Fewest replacements, found by crossing out equal characters."""
    left = list(p)
    for char in run:
        if char in left:
            left.remove(char)
    return len(left)


def brute_near(s, p, limit):
    size = len(p)
    return [i for i in range(len(s) - size + 1)
            if brute_changes(s[i:i + size], p) <= limit]


def random_text(rng, alphabet, low, high):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for s, p, expected in [
            ("cbaebabacd", "abc", [0, 6]),
            ("abab", "ab", [0, 1, 2]),
            ("abbaa", "aab", [2]),
            ("ab", "abc", []),
        ]:
            with self.subTest(s=s, p=p):
                self.assertEqual(find_anagrams(s, p), expected)

    def test_edges(self):
        self.assertEqual(find_anagrams("", "a"), [])
        self.assertEqual(find_anagrams("a", "a"), [0])
        self.assertEqual(find_anagrams("b", "a"), [])
        self.assertEqual(find_anagrams("aba", "a"), [0, 2])
        self.assertEqual(find_anagrams("ba", "ab"), [0])
        self.assertEqual(find_anagrams("aaaa", "aa"), [0, 1, 2])

    def test_match_only_at_the_last_position(self):
        self.assertEqual(find_anagrams("xxxba", "ab"), [3])

    def test_character_outside_pattern_splits_matches(self):
        self.assertEqual(find_anagrams("abxcab", "abc"), [3])

    def test_surplus_of_one_letter_drains_slowly(self):
        self.assertEqual(find_anagrams("aaaabbbb", "aabb"), [2])
        self.assertEqual(find_anagrams("aaaaab", "aab"), [3])

    def test_right_total_but_wrong_amounts(self):
        # The first pair has the same set of characters. The second has the same sum of codes.
        self.assertEqual(find_anagrams("aabb", "abbb"), [])
        self.assertEqual(find_anagrams("bb", "ac"), [])

    def test_match_right_after_a_foreign_character_leaves(self):
        self.assertEqual(find_anagrams("xabxba", "ab"), [1, 4])
        self.assertEqual(find_anagrams("zzzz", "ab"), [])

    def test_exact_matching(self):
        self.assertEqual(find_anagrams("abbA", "Ab"), [2])
        self.assertEqual(find_anagrams("ab ba", "a b"), [0, 2])

    def test_any_alphabet(self):
        self.assertEqual(find_anagrams("1\u00e9n\u0663n\u00e9", "n\u00e91"), [0])
        self.assertEqual(find_anagrams("a\u4e2da", "\u4e2da"), [0, 1])
        # One accented code point differs from a letter plus a combining mark.
        self.assertEqual(find_anagrams("e\u0301", "\u00e9"), [])

    def test_bad_input(self):
        functions = (find_anagrams, contains_anagram, find_disjoint_anagrams,
                     lambda s, p: find_near_anagrams(s, p, 1))
        for function in functions:
            for bad in ("", None, 5, ["a"], b"a"):
                with self.subTest(p=bad), self.assertRaises(ValueError):
                    function("abc", bad)
            for bad in (None, 5, ["a"], b"a"):
                with self.subTest(s=bad), self.assertRaises(ValueError):
                    function(bad, "a")

    def test_long_pattern_is_fast(self):
        s, p = "ab" * 50_000, "ab" * 10_000
        started = time.perf_counter()
        found = find_anagrams(s, p)
        self.assertLess(time.perf_counter() - started, 3)
        self.assertEqual(found, list(range(100_000 - 20_000 + 1)))

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(2000):
            p = random_text(rng, "abc", 1, 5)
            s = random_text(rng, "abcd", 0, 25)
            self.assertEqual(find_anagrams(s, p), brute_starts(s, p), (s, p))


class ContainsTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(contains_anagram("xxoab", "bao"), True)
        self.assertIs(contains_anagram("xxoxab", "bao"), False)
        self.assertIs(contains_anagram("", "a"), False)
        self.assertIs(contains_anagram("ab", "abc"), False)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(500):
            p, s = random_text(rng, "abc", 1, 5), random_text(rng, "abcd", 0, 12)
            self.assertIs(contains_anagram(s, p), bool(brute_starts(s, p)), (s, p))


class DisjointTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_disjoint_anagrams("ababa", "ab"), [0, 2])
        self.assertEqual(find_disjoint_anagrams("aaaaa", "aa"), [0, 2])
        self.assertEqual(find_disjoint_anagrams("abab", "ab"), [0, 2])  # touching runs
        self.assertEqual(find_disjoint_anagrams("", "ab"), [])

    def test_random(self):
        rng = random.Random(2)
        for _ in range(600):
            p, s = random_text(rng, "ab", 1, 4), random_text(rng, "abc", 0, 25)
            self.assertEqual(find_disjoint_anagrams(s, p), brute_disjoint(s, p), (s, p))


class NearTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(find_near_anagrams("texaz", "tea", 0), [])
        self.assertEqual(find_near_anagrams("texaz", "tea", 1), [0, 1])
        self.assertEqual(find_near_anagrams("texaz", "tea", 2), [0, 1, 2])

    def test_large_limit_needs_a_full_run(self):
        self.assertEqual(find_near_anagrams("xyzw", "abc", 3), [0, 1])
        self.assertEqual(find_near_anagrams("xyzw", "abc", 99), [0, 1])
        self.assertEqual(find_near_anagrams("ab", "abc", 99), [])

    def test_bad_limit(self):
        for bad in (-1, 1.0, None, True, "1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                find_near_anagrams("ab", "ab", bad)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(800):
            p, s = random_text(rng, "abc", 1, 5), random_text(rng, "abcd", 0, 20)
            limit = rng.randint(0, 6)
            self.assertEqual(find_near_anagrams(s, p, limit),
                             brute_near(s, p, limit), (s, p, limit))


class StreamTests(unittest.TestCase):
    def test_example(self):
        stream = AnagramStream("tea")
        self.assertEqual([stream.feed(c) for c in "eata"], [None, None, 0, None])

    def test_bad_pattern(self):
        for bad in ("", None, 5, ["a"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                AnagramStream(bad)

    def test_bad_character_changes_nothing(self):
        stream = AnagramStream("ab")
        self.assertIsNone(stream.feed("a"))
        for bad in ("", "ab", None, 1, b"a"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stream.feed(bad)
        self.assertEqual(stream.feed("b"), 0)

    def test_streams_are_independent(self):
        first, second = AnagramStream("ab"), AnagramStream("ab")
        first.feed("a")
        self.assertIsNone(second.feed("b"))
        self.assertEqual(first.feed("b"), 0)

    def test_memory_does_not_grow_with_the_stream(self):
        stream = AnagramStream("abc")
        tracemalloc.start()
        try:
            for number in range(60_000):  # 20,000 different characters
                stream.feed(chr(0x4E00 + number % 20_000))
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 200_000)

    def test_random(self):
        rng = random.Random(4)
        for _ in range(500):
            p, s = random_text(rng, "abc", 1, 5), random_text(rng, "abcd", 0, 25)
            stream = AnagramStream(p)
            got = [start for start in map(stream.feed, s) if start is not None]
            self.assertEqual(got, brute_starts(s, p), (s, p))


if __name__ == "__main__":
    unittest.main()
