import random
import tracemalloc
import unittest

from solution import (
    KDistinctStream,
    count_at_most_k,
    count_exactly_k,
    lengthOfLongestSubstringKDistinct,
    longest_at_most_k_text,
    longest_at_most_two,
    longest_exactly_k,
)

EXAMPLES = [
    ("eceba", 2, 3),  # the source's own example
    ("aabacbebebe", 3, 7),
    ("aaaa", 1, 4),
    ("abc", 5, 3),
    ("abc", 0, 0),
    ("", 2, 0),
]


def all_substrings(s):
    """Every non-empty substring, ordered by start and then by end."""
    return [s[i:j] for i in range(len(s)) for j in range(i + 1, len(s) + 1)]


def brute_text(s, k):
    best = ""
    for part in all_substrings(s):
        if len(set(part)) <= k and len(part) > len(best):
            best = part
    return best


def brute_longest_exactly(s, k):
    return max((len(p) for p in all_substrings(s) if len(set(p)) == k), default=0)


def stream_results(s, k):
    stream = KDistinctStream(k)
    return [stream.push(char) for char in s]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for s, k, expected in EXAMPLES:
            with self.subTest(s=s, k=k):
                self.assertEqual(lengthOfLongestSubstringKDistinct(s, k), expected)

    def test_k_equal_to_distinct_count_and_one_less(self):
        self.assertEqual(lengthOfLongestSubstringKDistinct("abcabc", 3), 6)
        self.assertEqual(lengthOfLongestSubstringKDistinct("abcabc", 2), 2)

    def test_empty_string_and_zero_k(self):
        self.assertEqual(lengthOfLongestSubstringKDistinct("", 0), 0)
        self.assertEqual(lengthOfLongestSubstringKDistinct("a", 0), 0)
        self.assertEqual(lengthOfLongestSubstringKDistinct("a", 1), 1)

    def test_answer_at_the_start_middle_and_end(self):
        self.assertEqual(lengthOfLongestSubstringKDistinct("aaabc", 1), 3)
        self.assertEqual(lengthOfLongestSubstringKDistinct("abbbc", 1), 3)
        self.assertEqual(lengthOfLongestSubstringKDistinct("abccc", 1), 3)

    def test_any_character_set(self):
        self.assertEqual(lengthOfLongestSubstringKDistinct("aAaA", 1), 1)
        self.assertEqual(lengthOfLongestSubstringKDistinct("1 1 2", 2), 4)
        self.assertEqual(lengthOfLongestSubstringKDistinct("\u00e9\u00e9\u4e2d\u4e2dz", 2), 4)
        self.assertEqual(lengthOfLongestSubstringKDistinct("e\u0301", 1), 1)  # combining accent

    def test_digits_from_other_scripts_are_different_characters(self):
        # These are the digit one in ASCII, Arabic-Indic and Devanagari.
        ones = "1\u0661\u0967"
        self.assertEqual(lengthOfLongestSubstringKDistinct(ones, 1), 1)
        self.assertEqual(lengthOfLongestSubstringKDistinct(ones + ones[-1], 2), 3)
        self.assertEqual(count_exactly_k(ones, 3), 1)

    def test_all_characters_differ(self):
        s = "".join(chr(0x4E00 + i) for i in range(20_000))
        self.assertEqual(lengthOfLongestSubstringKDistinct(s, 19_999), 19_999)
        self.assertEqual(longest_at_most_k_text(s, 19_999), s[:-1])
        self.assertEqual(lengthOfLongestSubstringKDistinct(s, 10**18), 20_000)
        self.assertEqual(longest_exactly_k(s, 20_001), 0)
        self.assertEqual(stream_results(s, 19_999)[-2:], [19_999, 19_999])

    def test_negative_k_is_rejected_everywhere(self):
        for function in (
            lengthOfLongestSubstringKDistinct,
            longest_at_most_k_text,
            longest_exactly_k,
            count_at_most_k,
            count_exactly_k,
        ):
            for s in ("", "abc"):
                with self.subTest(function=function.__name__, s=s):
                    with self.assertRaises(ValueError):
                        function(s, -1)
        with self.assertRaises(ValueError):
            KDistinctStream(-1)

    def test_large_input(self):
        s = "abcd" * 25_000
        self.assertEqual(lengthOfLongestSubstringKDistinct(s, 3), 3)
        self.assertEqual(lengthOfLongestSubstringKDistinct(s, 4), 100_000)
        self.assertEqual(stream_results(s, 3)[-1], 3)
        self.assertEqual(count_at_most_k("a" * 100_000, 1), 100_000 * 100_001 // 2)


class VariantTests(unittest.TestCase):
    def test_three_long_runs_match_closed_forms(self):
        # The c ends a window of 2 * n characters, and all n copies of a must leave it at once.
        n = 10_000
        s = "a" * n + "b" * n + "c" * n
        one = 3 * n * (n + 1) // 2  # substrings inside a single run
        two = 2 * n * n  # substrings that touch exactly two runs
        self.assertEqual(lengthOfLongestSubstringKDistinct(s, 2), 2 * n)
        self.assertEqual(longest_at_most_two(s), 2 * n)
        self.assertEqual(longest_at_most_k_text(s, 2), s[: 2 * n])
        self.assertEqual(longest_exactly_k(s, 1), n)
        self.assertEqual(count_at_most_k(s, 2), one + two)
        self.assertEqual([count_exactly_k(s, k) for k in (1, 2, 3, 4)], [one, two, n * n, 0])
        self.assertEqual(stream_results(s, 2)[-1], 2 * n)

    def test_limit_of_two(self):
        for s, expected in [
            ("eceba", 3),
            ("ccaabbb", 5),
            ("", 0),
            ("a", 1),
            ("ab", 2),
            ("aaaa", 4),
            ("abcabc", 2),
        ]:
            with self.subTest(s=s):
                self.assertEqual(longest_at_most_two(s), expected)

    def test_limit_of_two_keeps_the_whole_last_run(self):
        # The third character must keep the full run before it, and nothing more.
        self.assertEqual(longest_at_most_two("abbbc"), 4)
        self.assertEqual(longest_at_most_two("babbc"), 4)
        self.assertEqual(longest_at_most_two("abaac"), 4)
        self.assertEqual(longest_at_most_two("abaacaa"), 5)

    def test_limit_of_two_on_large_input(self):
        self.assertEqual(longest_at_most_two("ab" * 50_000), 100_000)
        self.assertEqual(longest_at_most_two("abc" * 33_000), 2)
        self.assertEqual(longest_at_most_two("a" * 50_000 + "b" * 50_000 + "c"), 100_000)

    def test_text(self):
        self.assertEqual(longest_at_most_k_text("eceba", 2), "ece")
        self.assertEqual(longest_at_most_k_text("aabacbebebe", 3), "cbebebe")
        self.assertEqual(longest_at_most_k_text("abc", 0), "")
        self.assertEqual(longest_at_most_k_text("", 2), "")

    def test_text_tie_returns_leftmost(self):
        self.assertEqual(longest_at_most_k_text("abcd", 2), "ab")
        self.assertEqual(longest_at_most_k_text("abbcc", 1), "bb")

    def test_text_copies_linear_work(self):
        class SliceCountingStr(str):
            """A string that counts the characters copied by slicing."""

            copied = 0

            def __getitem__(self, key):
                part = super().__getitem__(key)
                if isinstance(key, slice):
                    self.copied += len(part)
                return part

        count = 2_000
        s = SliceCountingStr("a" * count)
        self.assertEqual(longest_at_most_k_text(s, 1), "a" * count)
        self.assertLessEqual(s.copied, 2 * count)

    def test_exactly_k(self):
        self.assertEqual(longest_exactly_k("eceba", 2), 3)
        self.assertEqual(longest_exactly_k("aaaa", 2), 0)
        self.assertEqual(longest_exactly_k("aab", 1), 2)
        self.assertEqual(longest_exactly_k("abc", 0), 0)
        self.assertEqual(longest_exactly_k("", 1), 0)

    def test_counts(self):
        # "aba": a, b, a have one distinct character, and ab, ba, aba have two.
        self.assertEqual(count_at_most_k("aba", 1), 3)
        self.assertEqual(count_at_most_k("aba", 2), 6)
        self.assertEqual(count_exactly_k("aba", 2), 3)
        self.assertEqual(count_exactly_k("aba", 3), 0)
        self.assertEqual(count_at_most_k("aba", 0), 0)
        self.assertEqual(count_exactly_k("aba", 0), 0)
        self.assertEqual(count_exactly_k("", 1), 0)

    def test_stream(self):
        self.assertEqual(stream_results("eceba", 2), [1, 2, 3, 3, 3])
        self.assertEqual(stream_results("abc", 0), [0, 0, 0])
        # The second a is still inside the window after c arrives.
        self.assertEqual(stream_results("abacaa", 2), [1, 2, 3, 3, 3, 4])

    def test_stream_memory_does_not_grow_with_the_input(self):
        stream = KDistinctStream(2)
        tracemalloc.start()
        try:
            for char in "\u4e2d\u6587" * 500:
                stream.push(char)
            before, _ = tracemalloc.get_traced_memory()
            for char in "\u4e2d\u6587" * 20_000:
                best = stream.push(char)
            after, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(best, 41_000)
        # A stored copy of the 40,000 new characters needs at least 80,000 bytes.
        self.assertLess(after - before, 20_000)

    def test_stream_rejects_wrong_sized_pushes(self):
        for bad in ("", "ab"):
            with self.assertRaises(ValueError):
                KDistinctStream(2).push(bad)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(3000):
            alphabet = "abcde"[: rng.randint(1, 5)]
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            k = rng.randint(0, 6)
            parts = all_substrings(s)
            text = brute_text(s, k)
            with self.subTest(s=s, k=k):
                self.assertEqual(lengthOfLongestSubstringKDistinct(s, k), len(text))
                self.assertEqual(longest_at_most_two(s), len(brute_text(s, 2)))
                self.assertEqual(longest_at_most_k_text(s, k), text)
                self.assertEqual(longest_exactly_k(s, k), brute_longest_exactly(s, k))
                self.assertEqual(
                    count_at_most_k(s, k), sum(len(set(p)) <= k for p in parts)
                )
                self.assertEqual(
                    count_exactly_k(s, k), sum(len(set(p)) == k for p in parts)
                )
                self.assertEqual(
                    stream_results(s, k),
                    [len(brute_text(s[: i + 1], k)) for i in range(len(s))],
                )


if __name__ == "__main__":
    unittest.main()
