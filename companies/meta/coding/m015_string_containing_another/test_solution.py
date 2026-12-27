"""Tests for m015: a string that contains another list entry."""

import random
import unittest

from solution import (
    compare_approaches,
    find_all_containing_strings,
    find_containing_pair,
    find_containing_string,
    find_containing_string_v1,
    find_containing_string_v2,
    find_containing_string_v3,
    find_containing_string_v4,
    find_pair_sharing_substring,
)

APPROACHES = {
    "base": find_containing_string,
    "v1": find_containing_string_v1,
    "v2": find_containing_string_v2,
    "v3": find_containing_string_v3,
    "v4": find_containing_string_v4,
}

# (words, answer, index pair)
CASES = [
    (["programming", "am", "pro"], "programming", (0, 1)),  # source example
    (["cat", "dog", "bird"], None, None),
    (["ab", "xaby", "zab"], "xaby", (1, 0)),
    (["abc", "abcd"], "abcd", (1, 0)),
    (["bcd", "abcd"], "abcd", (1, 0)),
    (["abcd", "cd", "bc"], "abcd", (0, 1)),
    (["abcd", "bc", "cd"], "abcd", (0, 1)),
    (["ace", "abcde"], None, None),
    (["ab", "ab"], "ab", (0, 1)),
    (["x", "ab", "y", "ab", "ab"], "ab", (1, 3)),
    (["", "a"], "a", (1, 0)),
    (["a", ""], "a", (0, 1)),
    (["", ""], "", (0, 1)),
    ([""], None, None),
    (["abc"], None, None),
    ([], None, None),
    (["Am", "programming"], None, None),
    (["caf\u00e9 \U0001f600!", "\u00e9 \U0001f600"], "caf\u00e9 \U0001f600!", (0, 1)),
    # Only a suffix of the prefix "xab" matches, and "xabz" is a near miss.
    (["xabc", "xabz", "ab"], "xabc", (0, 2)),
    (["aabaac", "abaab", "aac"], "aabaac", (0, 2)),
]


def slow_pairs(words):
    """List (outer, smallest inner) for every containing entry."""
    pairs = []
    for i, outer in enumerate(words):
        for j, inner in enumerate(words):
            if i != j and inner in outer:
                pairs.append((i, j))
                break
    return pairs


def slow_shared(words, min_length):
    """Check every pair in the order of the tie rule."""
    for j in range(len(words)):
        for i in range(j):
            a, b = words[i], words[j]
            for start in range(len(a)):
                piece = a[start : start + min_length]
                if len(piece) == min_length and piece in b:
                    return i, j
    return None


def random_words(rng):
    alphabet = rng.choice(["a", "ab", "abc", "abcdef"])
    low = rng.choice([0, 1, 3])
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(low, 8)))
        for _ in range(rng.randint(0, 7))
    ]


class ContainingStringTest(unittest.TestCase):
    def test_cases_for_every_approach(self):
        for words, answer, _ in CASES:
            for name, approach in APPROACHES.items():
                with self.subTest(words=words, approach=name):
                    self.assertEqual(approach(words), answer)

    def test_index_pairs(self):
        for words, _, pair in CASES:
            with self.subTest(words=words):
                self.assertEqual(find_containing_pair(words), pair)

    def test_all_containing_strings(self):
        self.assertEqual(
            find_all_containing_strings(["mass", "as", "hero", "superhero"]),
            ["mass", "superhero"],
        )
        self.assertEqual(find_all_containing_strings(["ab", "c", "ab"]), ["ab", "ab"])
        self.assertEqual(find_all_containing_strings(["a", "b"]), [])
        self.assertEqual(find_all_containing_strings([]), [])

    def test_match_only_through_a_chain_of_suffixes(self):
        # Reading "abcde" passes the suffixes "bcd" and "cd" before it meets "d".
        words = ["abcde", "bcdx", "cdy", "d"]
        for name, approach in APPROACHES.items():
            with self.subTest(approach=name):
                self.assertEqual(approach(words), "abcde")
        self.assertEqual(find_containing_pair(words), (0, 3))

    def test_equal_strings_after_removing_duplicates(self):
        words = ["ab", "ab", "xab", "xab"]
        self.assertEqual(find_all_containing_strings(words), words)
        unique = list(dict.fromkeys(words))
        self.assertEqual(find_all_containing_strings(unique), ["xab"])
        self.assertEqual(find_containing_pair(unique), (1, 0))

    def test_code_points_are_compared_exactly(self):
        # The same visible letter, written as one code point and as two.
        words = ["caf\u00e9", "e\u0301", "\ud800x", "\ud800"]
        for name, approach in APPROACHES.items():
            with self.subTest(approach=name):
                self.assertEqual(approach(words), "\ud800x")

    def test_input_is_not_changed(self):
        for name, approach in APPROACHES.items():
            words = ["programming", "am", "pro"]
            approach(words)
            with self.subTest(approach=name):
                self.assertEqual(words, ["programming", "am", "pro"])

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(4000):
            words = random_words(rng)
            pairs = slow_pairs(words)
            answer = words[pairs[0][0]] if pairs else None
            for name, approach in APPROACHES.items():
                self.assertEqual(approach(words), answer, (name, words))
            self.assertEqual(
                find_containing_pair(words), pairs[0] if pairs else None, words
            )
            self.assertEqual(
                find_all_containing_strings(words), [words[i] for i, _ in pairs], words
            )

    def test_long_repetitive_input(self):
        # No entry contains another, and all of them share long runs.
        words = ["a" * 100_000 + "b", "a" * 150_000]
        self.assertIsNone(find_containing_string(words))
        self.assertEqual(find_containing_string(words + ["a" * 99_999 + "b"]), words[0])


class SharedSubstringTest(unittest.TestCase):
    def test_examples(self):
        words = ["planet", "cranky", "lantern"]
        self.assertEqual(find_pair_sharing_substring(words, 2), (0, 1))
        self.assertEqual(find_pair_sharing_substring(words, 3), (0, 2))
        self.assertIsNone(find_pair_sharing_substring(words, 4))

    def test_edges(self):
        self.assertIsNone(find_pair_sharing_substring([], 1))
        self.assertIsNone(find_pair_sharing_substring(["", ""], 1))
        self.assertIsNone(find_pair_sharing_substring(["aaaa"], 2))
        self.assertEqual(find_pair_sharing_substring(["ab", "ab"], 2), (0, 1))
        self.assertIsNone(find_pair_sharing_substring(["ab", "ab"], 3))
        # Entry 2 shares "cd" with entry 1 and "ab" with entry 0.
        self.assertEqual(find_pair_sharing_substring(["ab", "cd", "cdab"], 2), (0, 2))

    def test_bad_length(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                find_pair_sharing_substring(["a", "a"], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(16)
        for _ in range(3000):
            words = random_words(rng)
            k = rng.randint(1, 5)
            self.assertEqual(
                find_pair_sharing_substring(words, k), slow_shared(words, k), (words, k)
            )


class CompareApproachesTest(unittest.TestCase):
    def test_reports_every_approach(self):
        results = compare_approaches(APPROACHES, ["programming", "am", "pro"])
        self.assertEqual(list(results), list(APPROACHES))
        for result in results.values():
            self.assertEqual(result.answer, "programming")
            self.assertGreaterEqual(result.seconds, 0)
            self.assertLess(result.seconds, 10)
            self.assertGreaterEqual(result.peak_bytes, 0)

    def test_memory_field_sees_a_large_allocation(self):
        def small(words):
            return None

        def large(words):
            block = bytearray(1_000_000)
            return None if block else "x"

        results = compare_approaches({"small": small, "large": large}, [], 1)
        self.assertGreaterEqual(results["large"].peak_bytes, 1_000_000)
        self.assertLess(results["small"].peak_bytes, 1_000_000)

    def test_rejects_bad_input(self):
        def always_none(words):
            return None

        def always_x(words):
            return "x"

        with self.assertRaises(ValueError):
            compare_approaches({"a": always_none, "b": always_x}, ["x"])
        with self.assertRaises(ValueError):
            compare_approaches({"a": always_none}, ["x"], repeats=0)
        self.assertEqual(compare_approaches({}, ["x"]), {})


if __name__ == "__main__":
    unittest.main()
