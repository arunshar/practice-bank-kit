"""Tests for p044. Run: practicebank test p044 --target solution"""

import random
import time
import unittest
from collections import Counter

from solution import LiveAbbreviator, abbreviate_words


def brute_force(words):
    """Follow the statement literally, one round of growth at a time."""

    def build(word, prefix_len):
        hidden = len(word) - prefix_len - 1
        short = word[:prefix_len] + str(hidden) + word[-1]
        return short if hidden > 0 and len(short) < len(word) else word

    prefix = [1] * len(words)
    while True:
        shown = [build(w, p) for w, p in zip(words, prefix)]
        seen = Counter(shown)
        if all(c == 1 for c in seen.values()):
            return shown
        for i, text in enumerate(shown):
            if seen[text] > 1:
                prefix[i] += 1


def random_words(rng, max_count, max_len, alphabet):
    count = rng.randint(0, max_count)
    # A few shared lengths and a small alphabet make collisions common.
    pool = {
        "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max_len)))
        for _ in range(count)
    }
    words = sorted(pool)
    rng.shuffle(words)
    return words


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        words = ["like", "god", "internal", "me", "internet",
                 "interval", "intension", "face", "intrusion"]
        expected = ["l2e", "god", "internal", "me", "i6t",
                    "interval", "inte4n", "f2e", "intr4n"]
        self.assertEqual(abbreviate_words(words), expected)

    def test_example_2_different_prefix_lengths(self):
        self.assertEqual(
            abbreviate_words(["stainer", "stapler", "stamper", "sleeper"]),
            ["stai2r", "stap2r", "stam2r", "sl4r"])

    def test_example_3_short_words(self):
        self.assertEqual(abbreviate_words(["a", "to", "cat", "door"]),
                         ["a", "to", "cat", "d2r"])

    def test_example_4_kept_after_collision(self):
        self.assertEqual(abbreviate_words(["banana", "bandna"]),
                         ["banana", "bandna"])

    def test_example_5_two_digit_count_and_length_tie(self):
        self.assertEqual(abbreviate_words(["abcdefghijkl"]), ["a10l"])


class EdgeTests(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(abbreviate_words([]), [])

    def test_accepts_a_generator(self):
        self.assertEqual(abbreviate_words(w for w in ["door", "face"]),
                         ["d2r", "f2e"])

    def test_hidden_count_boundary(self):
        # Three letters hide one, four letters hide two.
        self.assertEqual(abbreviate_words(["abc"]), ["abc"])
        self.assertEqual(abbreviate_words(["abcd"]), ["a2d"])

    def test_same_ends_but_other_length_do_not_collide(self):
        self.assertEqual(abbreviate_words(["abcde", "abcdxe"]), ["a3e", "a4e"])

    def test_other_last_letter_does_not_collide(self):
        self.assertEqual(abbreviate_words(["abcde", "abcdf"]), ["a3e", "a3f"])

    def test_case_matters(self):
        self.assertEqual(abbreviate_words(["Door", "door"]), ["D2r", "d2r"])

    def test_letters_outside_a_to_z(self):
        self.assertEqual(abbreviate_words(["école", "été", "straße"]),
                         ["é3e", "été", "s4e"])

    def test_digits_outside_ascii_are_ordinary_characters(self):
        self.assertEqual(abbreviate_words(["a\u0661\u0662b", "a\u0661\u0662\u0663b"]),
                         ["a2b", "a3b"])

    def test_collision_that_ends_with_exactly_two_hidden(self):
        # The words split at the letter that leaves two hidden, then one later.
        self.assertEqual(abbreviate_words(["abcxyz", "abdxyz"]), ["abc2z", "abd2z"])
        self.assertEqual(abbreviate_words(["abcxyz", "abcwyz"]), ["abcxyz", "abcwyz"])

    def test_hidden_count_drops_from_ten_to_nine(self):
        first, second = "ab" + "c" * 9 + "z", "ad" + "c" * 9 + "z"
        self.assertEqual(abbreviate_words([first, second]), ["ab9z", "ad9z"])

    def test_input_list_is_not_changed(self):
        words = ["like", "lake"]
        abbreviate_words(words)
        self.assertEqual(words, ["like", "lake"])

    def test_bad_words_raise(self):
        for bad in ([""], ["ok", ""], ["a2c"], ["word9"], ["0"],
                    ["same", "same"], [None], [7], [b"abc"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                abbreviate_words(bad)


class LiveTests(unittest.TestCase):
    def test_answers_change_as_words_arrive(self):
        live = LiveAbbreviator()
        live.add("intension")
        self.assertEqual(live.abbreviation("intension"), "i7n")
        live.add("intrusion")
        self.assertEqual(live.abbreviation("intension"), "inte4n")
        self.assertEqual(live.abbreviation("intrusion"), "intr4n")

    def test_unknown_word(self):
        live = LiveAbbreviator()
        with self.assertRaises(KeyError):
            live.abbreviation("door")
        live.add("door")
        with self.assertRaises(KeyError):
            live.abbreviation("doer")

    def test_rejected_add_changes_nothing(self):
        live = LiveAbbreviator()
        live.add("door")
        for bad in ("door", "", "do0r", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                live.add(bad)
        self.assertEqual(live.abbreviation("door"), "d2r")
        with self.assertRaises(KeyError):
            live.abbreviation("do0r")

    def test_random_streams_and_at_most_one_earlier_change(self):
        rng = random.Random(527)
        for _ in range(300):
            words = random_words(rng, 14, 8, "ab")
            live = LiveAbbreviator()
            before = {}
            for i, word in enumerate(words):
                live.add(word)
                seen = words[: i + 1]
                now = {w: live.abbreviation(w) for w in seen}
                self.assertEqual([now[w] for w in seen], brute_force(seen))
                changed = [w for w in before if before[w] != now[w]]
                self.assertLessEqual(len(changed), 1)
                before = now


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(3000):
            words = random_words(rng, 25, rng.choice([4, 7, 14]),
                                 rng.choice(["ab", "abc", "aBé"]))
            got = abbreviate_words(words)
            self.assertEqual(got, brute_force(words), words)
            self.assertEqual(len(set(got)), len(words))
            self.assertTrue(all(len(g) <= len(w) for g, w in zip(got, words)))


class SizeTests(unittest.TestCase):
    def test_one_very_long_shared_prefix(self):
        middle = "x" * 100_000
        words = ["s" + middle + "abcde", "s" + middle + "bbcde"]
        expected = ["s" + middle + "a3e", "s" + middle + "b3e"]
        self.assertTrue(abbreviate_words(words) == expected)

    def test_many_words(self):
        letters = "abcdefghij"
        words = ["q" + "".join(letters[int(d)] for d in f"{i:05d}") + "zz"
                 for i in range(100_000)]
        start = time.perf_counter()
        got = abbreviate_words(words)
        self.assertLess(time.perf_counter() - start, 8)
        # Five letters after "q" are all needed, so one letter would be hidden.
        self.assertEqual(got, words)


if __name__ == "__main__":
    unittest.main()
