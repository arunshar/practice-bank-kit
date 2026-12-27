import random
import unittest
from collections import Counter
from itertools import combinations, islice

from solution import (
    concatenated_words,
    concatenated_words_without_reuse,
    count_splits,
    first_splits,
    iter_splits,
    splits_from_dictionary,
    two_word_splits,
)

SNOW = ["snow", "ball", "snowball", "fight", "snowballfight", "ballfight"]
GO = ["go", "gogo", "gogogo"]


def brute(targets, parts, max_parts=None, reuse=True):
    """Try every set of cut positions."""
    copies = Counter(p for p in parts if p)
    result = {}
    for word in dict.fromkeys(t for t in targets if t):
        n = len(word)
        found = []
        for cut_count in range(1, n):
            if max_parts is not None and cut_count + 1 > max_parts:
                break
            for cuts in combinations(range(1, n), cut_count):
                bounds = (0,) + cuts + (n,)
                split = [word[a:b] for a, b in zip(bounds, bounds[1:])]
                if any(p not in copies for p in split):
                    continue
                if not reuse and any(c > copies[p] for p, c in Counter(split).items()):
                    continue
                found.append(split)
        if found:
            found.sort(key=lambda s: [len(p) for p in s])
            result[word] = found
    return result


class Examples(unittest.TestCase):
    def test_example_1_snow(self):
        expected = {
            "snowball": [["snow", "ball"]],
            "snowballfight": [
                ["snow", "ball", "fight"],
                ["snow", "ballfight"],
                ["snowball", "fight"],
            ],
            "ballfight": [["ball", "fight"]],
        }
        result = concatenated_words(SNOW)
        self.assertEqual(result, expected)
        self.assertEqual(list(result), ["snowball", "snowballfight", "ballfight"])

    def test_example_2_reuse(self):
        self.assertEqual(
            concatenated_words(GO),
            {
                "gogo": [["go", "go"]],
                "gogogo": [["go", "go", "go"], ["go", "gogo"], ["gogo", "go"]],
            },
        )

    def test_example_3_uncovered_tail(self):
        self.assertEqual(concatenated_words(["a", "aa", "aab"]), {"aa": [["a", "a"]]})

    def test_example_4_none(self):
        self.assertEqual(concatenated_words(["sun", "moon"]), {})


class EdgeCases(unittest.TestCase):
    def test_empty_and_single(self):
        for words in ([], [""], ["a"], ["ab"]):
            with self.subTest(words=words):
                self.assertEqual(concatenated_words(words), {})
                self.assertEqual(two_word_splits(words), {})
                self.assertEqual(concatenated_words_without_reuse(words), {})
                self.assertEqual(first_splits(words), {})
                self.assertEqual(count_splits(words), {})

    def test_empty_strings_are_never_parts(self):
        self.assertEqual(concatenated_words(["", "a", "", "aa"]), {"aa": [["a", "a"]]})
        self.assertEqual(two_word_splits(["", "a"]), {})

    def test_duplicates_give_one_entry(self):
        self.assertEqual(concatenated_words(["aa", "a", "aa", "a"]), {"aa": [["a", "a"]]})

    def test_case_and_unicode(self):
        self.assertEqual(concatenated_words(["Go", "go", "gogo"]), {"gogo": [["go", "go"]]})
        self.assertEqual(
            concatenated_words(["\u00e9", "\u96ea", "\u96ea\u00e9", "4", "44"]),
            {"\u96ea\u00e9": [["\u96ea", "\u00e9"]], "44": [["4", "4"]]},
        )

    def test_input_is_not_changed(self):
        words = list(GO)
        concatenated_words(words)
        concatenated_words_without_reuse(words)
        self.assertEqual(words, GO)

    def test_bad_words(self):
        functions = [
            concatenated_words,
            two_word_splits,
            concatenated_words_without_reuse,
            first_splits,
            count_splits,
            lambda w: splits_from_dictionary(w, ["a"]),
            lambda w: splits_from_dictionary(["a"], w),
            lambda w: iter_splits("a", w),
        ]
        for number, function in enumerate(functions):
            for bad in ("abc", ["a", 3], [None], [b"a"]):
                with self.subTest(function=number, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)

    def test_bad_max_parts(self):
        for bad in (1, 0, -1, 2.0, True, "2"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    concatenated_words(GO, bad)
                with self.assertRaises(ValueError):
                    splits_from_dictionary(GO, GO, bad)
                with self.assertRaises(ValueError):
                    iter_splits("gogo", GO, bad)


class Variants(unittest.TestCase):
    def test_max_parts(self):
        self.assertEqual(
            concatenated_words(SNOW, 2)["snowballfight"],
            [["snow", "ballfight"], ["snowball", "fight"]],
        )
        self.assertEqual(len(concatenated_words(SNOW, 3)["snowballfight"]), 3)
        self.assertEqual(concatenated_words(["a", "aaa"], 2), {})
        self.assertEqual(concatenated_words(["a", "aaa"], 3), {"aaa": [["a"] * 3]})

    def test_two_words(self):
        self.assertEqual(
            two_word_splits(SNOW),
            {
                "snowball": [("snow", "ball")],
                "snowballfight": [("snow", "ballfight"), ("snowball", "fight")],
                "ballfight": [("ball", "fight")],
            },
        )
        self.assertEqual(two_word_splits(["a", "aa", "aaaa"]),
                         {"aa": [("a", "a")], "aaaa": [("aa", "aa")]})

    def test_without_reuse(self):
        self.assertEqual(
            concatenated_words_without_reuse(GO),
            {"gogogo": [["go", "gogo"], ["gogo", "go"]]},
        )
        # A second copy of "go" allows two uses, but not three.
        self.assertEqual(
            concatenated_words_without_reuse(["go"] + GO),
            {"gogo": [["go", "go"]], "gogogo": [["go", "gogo"], ["gogo", "go"]]},
        )

    def test_separate_dictionary(self):
        self.assertEqual(
            splits_from_dictionary(["redcar", "car", "bluecar"], ["red", "car", "redcar"]),
            {"redcar": [["red", "car"]]},
        )
        # Targets are not parts.
        self.assertEqual(splits_from_dictionary(["ab", "abab"], ["a"]), {})
        self.assertEqual(splits_from_dictionary(["aaa"], ["a", "aa"], 2),
                         {"aaa": [["a", "aa"], ["aa", "a"]]})

    def test_first_and_count(self):
        self.assertEqual(first_splits(SNOW)["snowballfight"], ["snow", "ball", "fight"])
        self.assertEqual(count_splits(SNOW),
                         {"snowball": 1, "snowballfight": 3, "ballfight": 1})

    def test_iterator(self):
        self.assertEqual(list(iter_splits("gogogo", GO)), concatenated_words(GO)["gogogo"])
        self.assertEqual(list(iter_splits("gogogo", GO, 2)), [["go", "gogo"], ["gogo", "go"]])
        self.assertEqual(list(iter_splits("", GO)), [])
        self.assertEqual(list(iter_splits("go", GO)), [])
        with self.assertRaises(ValueError):
            iter_splits(None, GO)


class Scale(unittest.TestCase):
    def test_huge_count_is_not_listed(self):
        words = ["a" * k for k in range(1, 61)]
        self.assertEqual(count_splits(words)["a" * 60], 2 ** 59 - 1)
        self.assertEqual(first_splits(words)["a" * 60], ["a"] * 60)
        self.assertEqual(list(islice(iter_splits("a" * 60, words), 2)),
                         [["a"] * 60, ["a"] * 58 + ["aa"]])

    def test_dead_tail_finishes_quickly(self):
        word = "a" * 300 + "b"
        self.assertNotIn(word, concatenated_words([word, "a"] + ["a" * 299]))
        self.assertEqual(list(iter_splits(word, ["a", "aa", "aaa"])), [])
        self.assertEqual(concatenated_words_without_reuse(["a", "aa", "aaa", word]),
                         {"aaa": [["a", "aa"], ["aa", "a"]]})

    def test_tight_part_limit_finishes_quickly(self):
        self.assertEqual(list(iter_splits("a" * 300, ["a", "aa", "aaa"], 100)), [["aaa"] * 100])
        self.assertEqual(list(iter_splits("a" * 300, ["a", "aa", "aaa"], 99)), [])

    def test_deep_split(self):
        word = "a" * 2000
        self.assertEqual(concatenated_words(["a", word]), {word: [["a"] * 2000]})
        self.assertEqual(concatenated_words_without_reuse(["a"] * 2000 + [word]),
                         {word: [["a"] * 2000]})


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        nonempty = 0
        for _ in range(500):
            alphabet = rng.choice(["a", "ab", "abc"])
            words = ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
                     for _ in range(rng.randint(0, 7))]
            pool = [w for w in words if w]
            for _ in range(rng.randint(0, 3)):  # add words that are likely buildable
                if pool:
                    words.append("".join(rng.choice(pool) for _ in range(rng.randint(2, 3))))
            rng.shuffle(words)
            expected = brute(words, words)
            nonempty += bool(expected)
            with self.subTest(words=words):
                actual = concatenated_words(words)
                self.assertEqual(actual, expected)
                self.assertEqual(list(actual), list(expected))
                self.assertEqual(count_splits(words), {w: len(s) for w, s in expected.items()})
                self.assertEqual(first_splits(words), {w: s[0] for w, s in expected.items()})
                self.assertEqual(concatenated_words(words, 3), brute(words, words, 3))
                pairs = {w: [list(p) for p in s] for w, s in two_word_splits(words).items()}
                self.assertEqual(pairs, brute(words, words, 2))
                self.assertEqual(concatenated_words(words, 2), pairs)
                self.assertEqual(concatenated_words_without_reuse(words),
                                 brute(words, words, reuse=False))
                half = len(words) // 2
                self.assertEqual(splits_from_dictionary(words[:half], words[half:]),
                                 brute(words[:half], words[half:]))
        self.assertGreater(nonempty, 200)


class Adversarial(unittest.TestCase):
    def test_very_long_word_with_a_deep_trie(self):
        # The word is one trie path of 50,001 letters, and its only split is long too.
        word = "b" + "a" * 50_000
        self.assertEqual(concatenated_words(["a", word]), {})
        result = first_splits(["a", "b", word])
        self.assertEqual(result, {word: ["b"] + ["a"] * 50_000})

    def test_copies_are_given_back_between_branches_and_words(self):
        # "ab" is needed by several branches and again by the next word.
        words = ["a", "b", "ab", "abab", "ababab", "ab"]
        self.assertEqual(concatenated_words_without_reuse(words),
                         brute(words, words, reuse=False))
        self.assertEqual(concatenated_words_without_reuse(words)["ababab"],
                         brute(words, words, reuse=False)["ababab"])

    def test_limit_applies_to_the_whole_path(self):
        words = ["a", "aa", "aaa", "aaaaaa"]
        for limit in range(2, 8):
            with self.subTest(limit=limit):
                self.assertEqual(concatenated_words(words, limit), brute(words, words, limit))

    def test_digits_from_another_script_do_not_match(self):
        self.assertEqual(concatenated_words(["1", "\u0661", "1\u0661", "11"]),
                         {"1\u0661": [["1", "\u0661"]], "11": [["1", "1"]]})

    def test_joined_accents_are_separate_characters(self):
        # "e" plus a combining accent is two characters, and it is not U+00E9.
        self.assertEqual(concatenated_words(["e", "\u0301", "e\u0301", "\u00e9"]),
                         {"e\u0301": [["e", "\u0301"]]})


if __name__ == "__main__":
    unittest.main()
