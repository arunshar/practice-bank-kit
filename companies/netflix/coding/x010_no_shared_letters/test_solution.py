"""Tests for x010. Run with: practicebank test x010 --target solution"""

import random
import unittest

from solution import (
    count_disjoint_pairs,
    count_pairs_any_characters,
    count_pairs_small_alphabet,
    count_unique_name_pairs,
    list_unique_name_pairs,
    solve_text,
)

LETTERS = "abcdefghijklmnopqrstuvwxyz"

EXAMPLES = [
    (["apple", "banana", "peach", "kiwi"], 3),
    (["ab", "cd", "a", "bcd"], 3),  # The source prints 2, which is wrong.
    (["a", "aa", "aaa"], 0),
    (["a", "b", "c", "d", "e"], 10),
    (["abc", "def", "ghi", "jkl"], 6),
    (["ab", "ac", "ad", "ae", "af", "ag"], 0),
]


def brute_count(names):
    """Compare every index pair, character by character."""
    total = 0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if not any(char in names[j] for char in names[i]):
                total += 1
    return total


def brute_unique_pairs(names):
    firsts = [n for i, n in enumerate(names) if n not in names[:i]]
    return [
        (a, b)
        for i, a in enumerate(firsts)
        for b in firsts[i + 1:]
        if not any(char in b for char in a)
    ]


def random_names(rng, alphabet, count, low, high):
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))
        for _ in range(count)
    ]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for names, expected in EXAMPLES:
            with self.subTest(names=names):
                self.assertEqual(count_disjoint_pairs(names), expected)

    def test_no_names_and_one_name(self):
        self.assertEqual(count_disjoint_pairs([]), 0)
        self.assertEqual(count_disjoint_pairs(["abc"]), 0)

    def test_equal_names_are_different_elements(self):
        self.assertEqual(count_disjoint_pairs(["a", "a", "b", "b", "b"]), 6)

    def test_anagrams_and_repeated_letters(self):
        self.assertEqual(count_disjoint_pairs(["ab", "ba", "aabb", "c"]), 3)

    def test_first_and_last_letters(self):
        self.assertEqual(count_disjoint_pairs(["a", "z", "az", "y"]), 4)
        self.assertEqual(count_disjoint_pairs(list(LETTERS)), 325)

    def test_whole_alphabet_blocks_every_pair(self):
        self.assertEqual(count_disjoint_pairs([LETTERS, "a", "z"]), 1)

    def test_maximum_size_with_few_letter_sets(self):
        names = ["ab"] * 100_000 + ["cd"] * 100_000
        self.assertEqual(count_disjoint_pairs(names), 10_000_000_000)

    def test_bad_names_raise(self):
        for bad in ["", "A", "a b", "a1", "\u00e9", "`", "{"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_disjoint_pairs(["a", bad])

    def test_input_is_not_changed(self):
        names = ["b", "a", "b"]
        count_disjoint_pairs(names)
        self.assertEqual(names, ["b", "a", "b"])

    def test_random_against_brute_force(self):
        rng = random.Random(1010)
        for _ in range(400):
            alphabet = LETTERS[-rng.randint(1, 26):]
            names = random_names(rng, alphabet, rng.randint(0, 25), 1, 6)
            self.assertEqual(count_disjoint_pairs(names), brute_count(names))


class UniqueNameTests(unittest.TestCase):
    def test_source_pairs(self):
        self.assertEqual(
            list_unique_name_pairs(["apple", "banana", "peach", "kiwi"]),
            [("apple", "kiwi"), ("banana", "kiwi"), ("peach", "kiwi")],
        )

    def test_repeated_names_count_once(self):
        names = ["a", "b", "a", "b"]
        self.assertEqual(count_disjoint_pairs(names), 4)
        self.assertEqual(count_unique_name_pairs(names), 1)
        self.assertEqual(list_unique_name_pairs(names), [("a", "b")])

    def test_different_names_with_the_same_letters_stay_apart(self):
        names = ["ab", "ba", "c"]
        self.assertEqual(count_unique_name_pairs(names), 2)
        self.assertEqual(
            list_unique_name_pairs(names), [("ab", "c"), ("ba", "c")]
        )

    def test_order_follows_first_positions(self):
        self.assertEqual(
            list_unique_name_pairs(["z", "b", "z", "a"]),
            [("z", "b"), ("z", "a"), ("b", "a")],
        )

    def test_empty_list_and_bad_names(self):
        self.assertEqual(count_unique_name_pairs([]), 0)
        self.assertEqual(list_unique_name_pairs([]), [])
        for function in (count_unique_name_pairs, list_unique_name_pairs):
            for bad in ["", "B"]:
                with self.assertRaises(ValueError):
                    function([bad])

    def test_random_against_brute_force(self):
        rng = random.Random(2020)
        for _ in range(300):
            names = random_names(rng, "abcdef", rng.randint(0, 20), 1, 3)
            expected = brute_unique_pairs(names)
            self.assertEqual(list_unique_name_pairs(names), expected)
            self.assertEqual(count_unique_name_pairs(names), len(expected))


class AnyCharacterTests(unittest.TestCase):
    def test_examples(self):
        for names, expected in EXAMPLES:
            with self.subTest(names=names):
                self.assertEqual(count_pairs_any_characters(names), expected)

    def test_other_scripts_case_and_spaces(self):
        self.assertEqual(count_pairs_any_characters(["A", "a"]), 1)
        self.assertEqual(count_pairs_any_characters(["a b", "c d"]), 0)
        self.assertEqual(
            count_pairs_any_characters(["\u6697\u9ed1", "\u9ed1\u955c", "dark"]), 2
        )
        # One code point and a two code point form of the same accent differ.
        self.assertEqual(count_pairs_any_characters(["\u00e9", "e\u0301"]), 1)

    def test_empty_names_pair_with_everything(self):
        self.assertEqual(count_pairs_any_characters([]), 0)
        self.assertEqual(count_pairs_any_characters([""]), 0)
        self.assertEqual(count_pairs_any_characters(["", "", "", "ab", "a"]), 9)

    def test_sizes_around_byte_boundaries(self):
        for size in [7, 8, 9, 15, 16, 17, 63, 64, 65]:
            with self.subTest(size=size):
                names = ["a"] * size + ["b"] * size
                self.assertEqual(count_pairs_any_characters(names), size * size)

    def test_random_against_brute_force(self):
        rng = random.Random(3030)
        alphabet = "abAB19 \u00e9\u6697\U0001f3ac"
        for _ in range(400):
            names = random_names(rng, alphabet, rng.randint(0, 25), 0, 4)
            self.assertEqual(
                count_pairs_any_characters(names), brute_count(names)
            )

    def test_many_different_names_agree_with_base(self):
        rng = random.Random(4040)
        names = random_names(rng, LETTERS, 1500, 1, 8)
        self.assertEqual(
            count_pairs_any_characters(names), count_disjoint_pairs(names)
        )


class SmallAlphabetTests(unittest.TestCase):
    def test_examples(self):
        for names, expected in EXAMPLES:
            with self.subTest(names=names):
                self.assertEqual(
                    count_pairs_small_alphabet(names, LETTERS), expected
                )

    def test_empty_names_and_empty_alphabet(self):
        self.assertEqual(count_pairs_small_alphabet([], ""), 0)
        self.assertEqual(count_pairs_small_alphabet([""], ""), 0)
        self.assertEqual(count_pairs_small_alphabet(["", "", ""], ""), 3)
        self.assertEqual(count_pairs_small_alphabet(["", "", "x"], "xy"), 3)

    def test_bad_input_raises(self):
        with self.assertRaises(ValueError):
            count_pairs_small_alphabet(["a"], "aba")
        with self.assertRaises(ValueError):
            count_pairs_small_alphabet(["a", "c"], "ab")

    def test_random_against_brute_force(self):
        rng = random.Random(5050)
        for _ in range(300):
            alphabet = "zq7\u00e9Bk"[: rng.randint(1, 6)]
            names = random_names(rng, alphabet, rng.randint(0, 25), 0, 4)
            self.assertEqual(
                count_pairs_small_alphabet(names, alphabet), brute_count(names)
            )

    def test_first_and_last_character_of_sixteen(self):
        alphabet = LETTERS[:16]
        names = [alphabet, alphabet[:-1], alphabet[1:], "a", "p", "p", ""]
        self.assertEqual(count_pairs_small_alphabet(names, alphabet), brute_count(names))
        self.assertEqual(count_pairs_small_alphabet(names, alphabet), 11)

    def test_every_set_of_twelve_letters(self):
        # The pairs of disjoint sets of 12 letters number (3**12 - 1) / 2.
        alphabet = LETTERS[:12]
        names = [
            "".join(alphabet[k] for k in range(12) if s >> k & 1)
            for s in range(1 << 12)
        ]
        self.assertEqual(
            count_pairs_small_alphabet(names, alphabet), (3**12 - 1) // 2
        )
        self.assertEqual(count_pairs_any_characters(names), (3**12 - 1) // 2)


class TextFormatTests(unittest.TestCase):
    def test_examples(self):
        for names, expected in EXAMPLES:
            text = f"{len(names)}\n{' '.join(names)}\n"
            self.assertEqual(solve_text(text), str(expected))

    def test_no_final_line_break(self):
        self.assertEqual(solve_text("2\na b"), "1")

    def test_accepted_layouts(self):
        for text in ["2\r\na b\r\n", " 2 \n  a   b \n\n \n", "002\na b"]:
            with self.subTest(text=text):
                self.assertEqual(solve_text(text), "1")

    def test_only_spaces_and_line_feeds_separate(self):
        for text in [
            "2\na\tb", "2\x0ba b", "2\na\u2003b", "2\na b\x0c", "\u00a02\na b",
            "2\u2028a b", "2\na\u00a0b",
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)

    def test_bad_text_raises(self):
        for text in [
            "", "\na b", "0\n", "-1\na", "x\na", "1.0\na", "\u0662\na b",
            "3\na b", "1\na b", "2\n", "2\na B", "1\na\nb",
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


if __name__ == "__main__":
    unittest.main()
