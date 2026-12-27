"""Tests for m042: group anagrams."""
import random
import unittest

from solution import (
    group_anagrams,
    group_anagrams_by_size,
    group_chunked_words,
    group_lowercase_anagrams,
)


def normalize(groups):
    """Sort members and groups, so that comparisons ignore order."""
    return sorted(sorted(group) for group in groups)


def is_anagram(left, right):
    """Cross out the characters of left from right, one at a time."""
    rest = list(right)
    for char in left:
        if char not in rest:
            return False
        rest.remove(char)
    return not rest


def brute_positions(words):
    """Compare each word with the first member of every group."""
    groups = []
    for position, word in enumerate(words):
        for group in groups:
            if is_anagram(words[group[0]], word):
                group.append(position)
                break
        else:
            groups.append([position])
    return groups


def brute_groups(words):
    return [[words[i] for i in group] for group in brute_positions(words)]


def random_words(rng, alphabet):
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 5)))
        for _ in range(rng.randint(0, 14))
    ]


SOURCE_WORDS = ["eat", "tea", "tan", "ate", "nat", "bat"]
SOURCE_GROUPS = [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]

# Each case holds only lowercase words, so both base functions must agree.
LOWERCASE_CASES = [
    (SOURCE_WORDS, SOURCE_GROUPS),
    (["", "a", ""], [["", ""], ["a"]]),
    (["ab", "ab", "ba"], [["ab", "ab", "ba"]]),
    (["aab", "abb", "ab"], [["aab"], ["abb"], ["ab"]]),
    ([], []),
    ([""], [[""]]),
    (["z", "a", "z"], [["z", "z"], ["a"]]),
    # Equal lengths and equal sums of letter positions, but not anagrams.
    (["ad", "bc"], [["ad"], ["bc"]]),
    # Counts 1 and 11 versus 11 and 1 collide if counts are joined as text.
    (["a" + "b" * 11, "a" * 11 + "b"], [["a" + "b" * 11], ["a" * 11 + "b"]]),
]


class BaseTests(unittest.TestCase):
    def test_examples_and_edges(self):
        for function in (group_anagrams, group_lowercase_anagrams):
            for words, expected in LOWERCASE_CASES:
                with self.subTest(function=function.__name__, words=words):
                    self.assertEqual(
                        normalize(function(words)), normalize(expected)
                    )

    def test_characters_compare_exactly(self):
        words = ["Ab", "bA", "ab", "a b", "b a", "1-2", "2-1", "\u00e9a", "a\u00e9"]
        expected = [["Ab", "bA"], ["ab"], ["a b", "b a"], ["1-2", "2-1"],
                    ["\u00e9a", "a\u00e9"]]
        self.assertEqual(normalize(group_anagrams(words)), normalize(expected))

    def test_composed_and_decomposed_accents_differ(self):
        words = ["\u00e9", "e\u0301"]
        self.assertEqual(len(group_anagrams(words)), 2)

    def test_input_is_unchanged(self):
        for function in (group_anagrams, group_anagrams_by_size,
                         group_lowercase_anagrams):
            words = list(SOURCE_WORDS)
            function(words)
            self.assertEqual(words, SOURCE_WORDS)

    def test_bad_input_is_rejected(self):
        for function in (group_anagrams, group_anagrams_by_size,
                         group_lowercase_anagrams):
            for bad in ("eat", "", ["a", 1], [None], [b"a"], [["a"]]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)

    def test_lowercase_rejects_other_characters(self):
        # "`" and "{" sit directly below "a" and directly above "z".
        for bad in ("`", "{", "A", "Z", " ", "1", "\u00e9", "ab_c"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    group_lowercase_anagrams(["ok", bad])

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(1500):
            words = random_words(rng, "abz")
            expected = normalize(brute_groups(words))
            self.assertEqual(normalize(group_anagrams(words)), expected)
            self.assertEqual(normalize(group_lowercase_anagrams(words)), expected)

    def test_long_words(self):
        size = 200_000
        words = ["a" * size + "b" * size, "ba" * size, "a" * size + "b" * (size - 1) + "c"]
        expected = normalize([words[:2], words[2:]])
        self.assertTrue(normalize(group_anagrams(words)) == expected)
        self.assertTrue(normalize(group_lowercase_anagrams(words)) == expected)


class AdversarialTests(unittest.TestCase):
    def test_lookalike_digits_and_case_expansions_stay_apart(self):
        # Arabic-Indic digits equal 1 and 2 as numbers, but not as characters.
        words = ["12", "\u0661\u0662", "21", "\u0662\u0661", "\u00df", "ss"]
        expected = [["12", "21"], ["\u0661\u0662", "\u0662\u0661"],
                    ["\u00df"], ["ss"]]
        self.assertEqual(normalize(group_anagrams(words)), normalize(expected))

    def test_characters_outside_the_basic_plane(self):
        words = ["\U0001f600a", "a\U0001f600", "\U0001f601a"]
        self.assertEqual(group_chunked_words([[w] for w in words]), [[0, 1], [2]])
        self.assertEqual(
            normalize(group_anagrams(words)), normalize([words[:2], words[2:]]))

    def test_lowercase_rejects_full_width_letter(self):
        with self.assertRaises(ValueError):
            group_lowercase_anagrams(["\uff41"])

    def test_every_letter_has_its_own_slot(self):
        letters = [chr(ord("a") + i) for i in range(26)]
        self.assertEqual(len(group_lowercase_anagrams(letters)), 26)


class BySizeTests(unittest.TestCase):
    def test_largest_group_comes_first(self):
        words = ["bat", "tan", "eat", "nat", "tea", "ate"]
        self.assertEqual(group_anagrams_by_size(words), SOURCE_GROUPS)

    def test_ties_keep_first_appearance(self):
        words = ["z", "ba", "m", "dc", "ab", "a", "cd"]
        self.assertEqual(
            group_anagrams_by_size(words),
            [["ba", "ab"], ["dc", "cd"], ["z"], ["m"], ["a"]],
        )

    def test_empty(self):
        self.assertEqual(group_anagrams_by_size([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1000):
            words = random_words(rng, "abC\u00e9")
            groups = brute_groups(words)
            expected = []
            for size in range(len(words), 0, -1):
                expected.extend(group for group in groups if len(group) == size)
            self.assertEqual(group_anagrams_by_size(words), expected)


class ChunkedTests(unittest.TestCase):
    def test_example(self):
        words = [["ea", "t"], ["b"], ["t", "", "ea"]]
        self.assertEqual(group_chunked_words(words), [[0, 2], [1]])

    def test_empty_words_share_a_group(self):
        self.assertEqual(group_chunked_words([[], ["a"], ["", ""]]), [[0, 2], [1]])
        self.assertEqual(group_chunked_words([]), [])

    def test_counts_matter(self):
        self.assertEqual(group_chunked_words([["aa", "b"], ["ab", "b"]]), [[0], [1]])

    def test_accepts_one_pass_iterators(self):
        words = (iter(pieces) for pieces in [["no"], ["o", "n"], ["on", "o"]])
        self.assertEqual(group_chunked_words(words), [[0, 1], [2]])

    def test_bad_input_is_rejected(self):
        for bad in ("eat", "", [["a", 1]], [[None]], [[b"a"]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    group_chunked_words(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(99)
        for _ in range(1000):
            words = random_words(rng, "abC\u00e9")
            chunked = []
            for word in words:
                cut = rng.randint(0, len(word))
                chunked.append([word[:cut], word[cut:]])
            self.assertEqual(group_chunked_words(chunked), brute_positions(words))


if __name__ == "__main__":
    unittest.main()
