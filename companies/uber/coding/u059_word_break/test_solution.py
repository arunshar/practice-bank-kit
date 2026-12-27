import itertools
import random
import unittest

from solution import (
    all_segmentations,
    can_segment,
    can_segment_second_way,
    count_segmentations,
    one_segmentation,
)


def brute_force(s, words):
    """Try every set of cut positions, and sort by the piece lengths."""
    if not s:
        return []
    found = []
    for mask in range(1 << (len(s) - 1)):
        pieces, start = [], 0
        for cut in range(1, len(s)):
            if mask >> (cut - 1) & 1:
                pieces.append(s[start:cut])
                start = cut
        pieces.append(s[start:])
        if all(piece in words for piece in pieces):
            found.append(pieces)
    return sorted(found, key=lambda pieces: [len(piece) for piece in pieces])


class SegmentationTest(unittest.TestCase):
    def check(self, s, words, expected):
        """Compare all five functions with the full ordered list of splits."""
        self.assertIs(can_segment(s, words), bool(expected))
        self.assertIs(can_segment_second_way(s, words), bool(expected))
        self.assertEqual(one_segmentation(s, words), expected[0] if expected else None)
        self.assertEqual(all_segmentations(s, words), expected)
        self.assertEqual(count_segmentations(s, words), len(expected))

    def test_table_example_true(self):
        self.check("leetcode", ["leet", "code"], [["leet", "code"]])

    def test_table_example_false(self):
        self.check("catsandog", ["cats", "dog", "sand", "and", "cat"], [])

    def test_word_is_reused(self):
        self.check("redbluered", ["blue", "red"], [["red", "blue", "red"]])

    def test_longest_or_shortest_first_choice_is_not_enough(self):
        self.check("aaaaaaa", ["aaaa", "aaa"], [["aaa", "aaaa"], ["aaaa", "aaa"]])
        self.check("abcd", ["abc", "ab", "cd"], [["ab", "cd"]])
        self.check("abcd", ["ab", "abc", "d"], [["abc", "d"]])

    def test_pieces_do_not_overlap_or_leave_gaps(self):
        self.check("abc", ["ab", "bc"], [])
        self.check("abxcd", ["ab", "cd"], [])
        self.check("xab", ["ab"], [])
        self.check("abx", ["ab"], [])

    def test_two_splits_in_order(self):
        self.check(
            "catsanddog",
            ["cats", "cat", "sand", "and", "dog"],
            [["cat", "sand", "dog"], ["cats", "and", "dog"]],
        )

    def test_whole_string_is_one_word(self):
        self.check("a", ["a"], [["a"]])
        self.check("hello", ["hello"], [["hello"]])
        self.check("a", ["b"], [])

    def test_word_longer_than_string(self):
        self.check("ab", ["abc"], [])
        self.check("ab", ["abc", "a", "b"], [["a", "b"]])

    def test_short_and_long_word_lengths_together(self):
        self.check("a" * 8, ["a" * 8, "a"], [["a"] * 8, ["a" * 8]])
        self.check("b" + "a" * 8, ["a" * 8, "b"], [["b", "a" * 8]])
        self.check("ab", ["c" * 8, "ab", "d" * 16], [["ab"]])

    def test_duplicate_words_do_not_repeat_splits(self):
        self.check("aa", ["a", "a", "aa", "aa"], [["a", "a"], ["aa"]])

    def test_empty_string_and_empty_list(self):
        self.check("", ["a"], [])
        self.check("", [], [])
        self.check("abc", [], [])

    def test_exact_characters(self):
        self.check("Ab", ["ab"], [])
        self.check("caf\u00e9 9!", ["caf\u00e9", " ", "9!"], [["caf\u00e9", " ", "9!"]])

    def test_characters_that_only_look_equal(self):
        # One accented character is not the same as a letter plus an accent.
        self.check("e\u0301", ["\u00e9"], [])
        self.check("\u0663", ["3"], [])
        self.check("\u0663" * 2, ["\u0663"], [["\u0663", "\u0663"]])

    def test_longest_words_fill_the_longest_string(self):
        words = [letter * 20 for letter in "abc"]
        pieces = words * 5
        self.check("".join(pieces), words, [pieces])
        self.check("".join(pieces)[:-1], words, [])

    def test_only_the_last_word_rescues_the_split(self):
        s = "a" * 299 + "b"
        words = ["a" * length for length in range(1, 20)] + ["ab"]
        self.assertIs(can_segment(s, words), True)
        self.assertIs(can_segment_second_way(s, words), True)
        self.assertEqual(one_segmentation(s, words), ["a"] * 298 + ["ab"])

    def test_invalid_words(self):
        for function in (
            can_segment,
            can_segment_second_way,
            one_segmentation,
            all_segmentations,
            count_segmentations,
        ):
            for s in ("abc", ""):
                with self.subTest(function=function.__name__, s=s):
                    with self.assertRaises(ValueError):
                        function(s, "abc")
                    with self.assertRaises(ValueError):
                        function(s, ["a", ""])

    def test_words_can_be_a_generator_and_are_not_changed(self):
        self.assertTrue(can_segment("abab", (word for word in ["ab"])))
        self.assertTrue(can_segment_second_way("abab", (word for word in ["ab"])))
        self.assertTrue(can_segment("abab", {"ab"}))
        self.assertFalse(can_segment("aba", frozenset({"ab"})))
        words = ["b", "a", "b"]
        all_segmentations("ab", words)
        self.assertEqual(words, ["b", "a", "b"])

    def test_long_string_whose_last_piece_cannot_match(self):
        words = ["a" * length for length in range(1, 21)]
        self.check("a" * 299 + "b", words, [])
        self.check("b" + "a" * 299, words, [])

    def test_large_counts(self):
        # With pieces of length 1 and 2 the counts follow the Fibonacci rule.
        previous, current = 1, 1
        for _ in range(299):
            previous, current = current, previous + current
        self.assertEqual(count_segmentations("a" * 300, ["a", "aa"]), current)
        # With every length allowed, each of the 14 gaps is cut or not cut.
        words = ["a" * length for length in range(1, 16)]
        self.assertEqual(count_segmentations("a" * 15, words), 2**14)
        self.assertEqual(len(all_segmentations("a" * 15, words)), 2**14)

    def test_many_pieces(self):
        self.check("a" * 5000, ["a"], [["a"] * 5000])

    def test_every_small_dictionary(self):
        choices = ["a", "b", "ab", "ba", "aab"]
        strings = ["".join(p) for size in range(6) for p in itertools.product("ab", repeat=size)]
        for size in range(len(choices) + 1):
            for words in itertools.combinations(choices, size):
                for s in strings:
                    self.check(s, words, brute_force(s, words))

    def test_dead_ends_at_every_position(self):
        # Words that end in an extra a leave a rest that starts with b, so they
        # always fail, and only one split survives.
        s = "ab" * 100 + "c"
        words = ["ab", "aba", "ababa", "c"]
        self.check(s, words, [["ab"] * 100 + ["c"]])
        self.check(s + "d", words, [])

    def test_random_against_brute_force(self):
        rng = random.Random(59)
        outcomes = {True: 0, False: 0}
        for _ in range(2500):
            alphabet = rng.choice(["ab", "abc"])
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 9)))
            words = [
                "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 4)))
                for _ in range(rng.randint(0, 7))
            ]
            expected = brute_force(s, words)
            outcomes[bool(expected)] += 1
            with self.subTest(s=s, words=words):
                self.check(s, words, expected)
        self.assertGreater(min(outcomes.values()), 300)


if __name__ == "__main__":
    unittest.main()
