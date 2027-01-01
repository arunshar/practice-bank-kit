import random
import time
import unittest
from itertools import permutations

from solution import (
    all_letter_orders,
    has_unique_order,
    is_sorted_by,
    letter_order,
    letter_order_alternative,
    smallest_letter_order,
)


def sorted_under(words, order):
    """Compare every pair of words, using lists of letter positions."""
    keys = [[order.index(ch) for ch in word] for word in words]
    return all(
        keys[i] <= keys[j]
        for i in range(len(keys))
        for j in range(i + 1, len(keys))
    )


def all_valid_orders(words):
    """Try every permutation of the letters that appear."""
    letters = sorted(set("".join(words)))
    candidates = ("".join(p) for p in permutations(letters))
    return [order for order in candidates if sorted_under(words, order)]


ANY_ORDER = (letter_order, letter_order_alternative)

CONTRADICTIONS = [
    ["z", "x", "z"],
    ["abc", "ab"],
    ["note", "not"],
    ["m", "p", "m"],
    ["a", "b", "c", "a"],
    ["a", ""],
    ["x", "ab", "a"],
    # The letters q and r are fine, and only a and b conflict.
    ["qa", "qb", "ra", "rb", "rba", "raa"],
]


class ExampleTests(unittest.TestCase):
    def test_source_examples(self):
        cases = [
            (["wrt", "wrf", "er", "ett", "rftt"], "wertf"),
            (["z", "x", "z"], ""),
            (["abc", "ab"], ""),
        ]
        for words, expected in cases:
            for function in ANY_ORDER + (smallest_letter_order,):
                with self.subTest(words=words, function=function.__name__):
                    self.assertEqual(function(words), expected)

    def test_single_answer_examples(self):
        for function in ANY_ORDER:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(["ba", "bc", "ac"]), "bac")
                self.assertEqual(function(["kx", "kb", "xk", "xb"]), "kxb")

    def test_several_answer_examples(self):
        for words in (["za", "zb", "ca"], ["dog"], ["not", "note"]):
            for function in ANY_ORDER:
                with self.subTest(words=words, function=function.__name__):
                    self.assertIn(function(words), all_valid_orders(words))

    def test_all_orders_examples(self):
        self.assertEqual(
            all_letter_orders(["za", "zb", "ca"]),
            ["abzc", "azbc", "azcb", "zabc", "zacb", "zcab"],
        )
        self.assertEqual(
            all_letter_orders(["wrt", "wrf", "er", "ett", "rftt"]), ["wertf"]
        )
        self.assertEqual(
            all_letter_orders(["dog"]), ["dgo", "dog", "gdo", "god", "odg", "ogd"]
        )

    def test_contradictions(self):
        for words in CONTRADICTIONS:
            with self.subTest(words=words):
                self.assertEqual(all_valid_orders(words), [])
                self.assertEqual(letter_order(words), "")
                self.assertEqual(letter_order_alternative(words), "")
                self.assertEqual(smallest_letter_order(words), "")
                self.assertEqual(all_letter_orders(words), [])
                self.assertIs(has_unique_order(words), False)

    def test_smallest_examples(self):
        self.assertEqual(smallest_letter_order(["za", "zb", "ca"]), "abzc")
        self.assertEqual(smallest_letter_order(["dog"]), "dgo")

    def test_unique_examples(self):
        self.assertIs(has_unique_order(["ba", "bc", "ac"]), True)
        self.assertIs(has_unique_order(["kx", "kb", "xk", "xb"]), True)
        self.assertIs(has_unique_order(["dog"]), False)
        self.assertIs(has_unique_order(["za", "zb", "ca"]), False)

    def test_known_alphabet_examples(self):
        self.assertIs(is_sorted_by(["ba", "bc", "ac"], "bac"), True)
        self.assertIs(is_sorted_by(["ba", "bc", "ac"], "abc"), False)


class EdgeTests(unittest.TestCase):
    def test_no_letters(self):
        for words in ([], [""], ["", ""]):
            with self.subTest(words=words):
                self.assertEqual(letter_order(words), "")
                self.assertEqual(letter_order_alternative(words), "")
                self.assertEqual(smallest_letter_order(words), "")
                self.assertEqual(all_letter_orders(words), [""])
                self.assertIs(has_unique_order(words), True)
                self.assertIs(is_sorted_by(words, ""), True)

    def test_empty_word_first(self):
        self.assertEqual(letter_order(["", "b", "a"]), "ba")

    def test_equal_neighbors(self):
        self.assertEqual(letter_order(["b", "b", "a", "a"]), "ba")
        self.assertIs(is_sorted_by(["b", "b", "a", "a"], "ba"), True)

    def test_one_letter(self):
        self.assertEqual(letter_order(["aaa"]), "a")
        self.assertIs(has_unique_order(["a", "aa"]), True)

    def test_same_rule_seen_twice(self):
        words = ["xa", "xb", "ya", "yb"]
        self.assertIn(letter_order(words), all_valid_orders(words))
        self.assertEqual(smallest_letter_order(words), "abxy")

    def test_only_first_difference_counts(self):
        # The second letters d and c must not create a rule.
        self.assertEqual(smallest_letter_order(["ad", "bc"]), "abcd")

    def test_non_ascii_digits_are_separate_letters(self):
        # Arabic-Indic three and fullwidth three are not the same letter as "3".
        words = ["\u0663", "\uff13", "3"]
        self.assertEqual(letter_order(words), "\u0663\uff133")
        self.assertIs(has_unique_order(words), True)

    def test_prefix_problem_hidden_behind_equal_words(self):
        self.assertEqual(letter_order(["a", "b", "bc", "bc", "b"]), "")

    def test_cycle_beside_a_valid_part(self):
        # x comes before y without a conflict, while a, b and c form a cycle.
        words = ["xa", "xb", "ya", "yab", "yac", "yb", "yc", "ya"]
        self.assertEqual(letter_order(words), "")
        self.assertEqual(letter_order_alternative(words), "")
        self.assertEqual(smallest_letter_order(words), "")
        self.assertEqual(all_letter_orders(words), [])

    def test_letter_reached_twice_is_not_a_cycle(self):
        # Both b and c lead to d, so the second visit to d must be harmless.
        words = ["a", "b", "bb", "bd", "cb", "cd", "d"]
        self.assertEqual(all_valid_orders(words), ["abcd"])
        self.assertEqual(letter_order_alternative(words), "abcd")
        diamond = ["ka", "kb", "la", "lc", "mb", "md", "nc", "nd"]
        self.assertIn(letter_order_alternative(diamond), all_letter_orders(diamond))
        self.assertNotEqual(letter_order_alternative(diamond), "")

    def test_number_of_orders_without_any_rule(self):
        orders = all_letter_orders(["gfedcba"])
        self.assertEqual(len(orders), 5040)
        self.assertEqual(len(set(orders)), 5040)
        self.assertEqual((orders[0], orders[-1]), ("abcdefg", "gfedcba"))

    def test_all_orders_are_those_that_the_checker_accepts(self):
        words = ["ab", "ac", "bd", "d"]
        accepted = [
            "".join(order) for order in permutations("abcd")
            if is_sorted_by(words, "".join(order))
        ]
        self.assertEqual(accepted, ["abcd", "abdc"])
        self.assertEqual(all_letter_orders(words), accepted)

    def test_one_letter_before_many_others(self):
        # Letter x comes before 2,000 letters, and every first letter forms a chain.
        size = 2000
        first = [chr(0x4E00 + i) for i in range(size)]
        after = [chr(0x7000 + i) for i in range(size)]
        words = [word for p, y in zip(first, after) for word in (p + "x", p + y)]
        for function in ANY_ORDER:
            order = function(words)
            self.assertEqual(len(order), 2 * size + 1)
            self.assertIs(is_sorted_by(words, order), True)

    def test_case_digits_and_symbols(self):
        self.assertEqual(letter_order(["b", "B", "7", "-", "é"]), "bB7-é")

    def test_input_is_not_changed(self):
        words = ["za", "zb", "ca"]
        letter_order(words)
        letter_order_alternative(words)
        smallest_letter_order(words)
        all_letter_orders(words)
        has_unique_order(words)
        self.assertEqual(words, ["za", "zb", "ca"])

    def test_tuple_input(self):
        self.assertEqual(letter_order(("b", "a")), "ba")

    def test_known_alphabet_prefix_and_extra_letters(self):
        self.assertIs(is_sorted_by(["not", "note"], "zeton"), True)
        self.assertIs(is_sorted_by(["note", "not"], "zeton"), False)
        self.assertIs(is_sorted_by(["a", ""], "a"), False)


class ValidationTests(unittest.TestCase):
    def test_bad_words(self):
        for words in ("abc", None, 5, ["a", 1], ["a", None], [["a"]], {"a"}):
            with self.subTest(words=words):
                for function in (
                    letter_order,
                    letter_order_alternative,
                    smallest_letter_order,
                    all_letter_orders,
                    has_unique_order,
                ):
                    with self.assertRaises(ValueError):
                        function(words)
                with self.assertRaises(ValueError):
                    is_sorted_by(words, "abc")

    def test_bad_alphabet(self):
        for order in ("aba", "a", "", None, ["a", "b"]):
            with self.subTest(order=order):
                with self.assertRaises(ValueError):
                    is_sorted_by(["a", "b"], order)

    def test_missing_letter_after_an_early_failure(self):
        with self.assertRaises(ValueError):
            is_sorted_by(["b", "a", "z"], "ab")

    def test_missing_letter_that_no_comparison_reaches(self):
        for words, order in ((["z"], "a"), (["az", "b"], "ab"), (["a", "ab"], "a")):
            with self.subTest(words=words, order=order):
                with self.assertRaises(ValueError):
                    is_sorted_by(words, order)


class RandomTests(unittest.TestCase):
    def check(self, words):
        valid = all_valid_orders(words)
        if valid:
            self.assertIn(letter_order(words), valid)
            self.assertIn(letter_order_alternative(words), valid)
            self.assertEqual(smallest_letter_order(words), min(valid))
        else:
            self.assertEqual(letter_order(words), "")
            self.assertEqual(letter_order_alternative(words), "")
            self.assertEqual(smallest_letter_order(words), "")
        self.assertEqual(all_letter_orders(words), valid)
        self.assertIs(has_unique_order(words), len(valid) == 1)
        return len(valid)

    def test_against_all_permutations(self):
        rng = random.Random(29)
        seen = {"none": 0, "one": 0, "many": 0}
        for trial in range(1500):
            alphabet = rng.sample("abcde", rng.randint(1, 5))
            words = [
                "".join(rng.choices(alphabet, k=rng.randint(0, 4)))
                for _ in range(rng.randint(0, 8))
            ]
            if trial % 3:  # Two thirds of the lists are truly sorted.
                words.sort(key=lambda word: [alphabet.index(c) for c in word])
            count = self.check(words)
            seen["none" if count == 0 else "one" if count == 1 else "many"] += 1
        # The data must cover all three outcomes.
        self.assertGreater(min(seen.values()), 50)

    def test_known_alphabet(self):
        rng = random.Random(30)
        for _ in range(1500):
            order = "".join(rng.sample("abcd", 4))
            words = [
                "".join(rng.choices("abcd", k=rng.randint(0, 3)))
                for _ in range(rng.randint(0, 3))
            ]
            self.assertIs(is_sorted_by(words, order), sorted_under(words, order))


class SizeTests(unittest.TestCase):
    def test_long_chain_of_letters(self):
        letters = [chr(0x4E00 + i) for i in range(5000)]
        random.Random(31).shuffle(letters)
        expected = "".join(letters)
        self.assertEqual(letter_order(letters), expected)
        self.assertEqual(letter_order_alternative(letters), expected)
        self.assertEqual(smallest_letter_order(letters), expected)
        self.assertEqual(all_letter_orders(letters), [expected])
        self.assertIs(has_unique_order(letters), True)
        for function in ANY_ORDER:
            self.assertEqual(function(letters + letters[:1]), "")

    def test_all_orders_rejects_a_cycle_quickly(self):
        # Ten letters have no rule, so trying their 10! orders first is slow.
        begin = time.perf_counter()
        self.assertEqual(all_letter_orders(["acdefghijkl", "b", "a"]), [])
        self.assertLess(time.perf_counter() - begin, 2.0)

    def test_many_words(self):
        rng = random.Random(32)
        order = "qwertyuiopasdfghjklzxcvbnm"
        rank = {ch: i for i, ch in enumerate(order)}
        words = ["".join(rng.choices(order, k=8)) for _ in range(20000)]
        words.sort(key=lambda word: [rank[ch] for ch in word])
        for function in ANY_ORDER:
            self.assertEqual(function(words), order)
        self.assertEqual(all_letter_orders(words), [order])
        self.assertIs(is_sorted_by(words, order), True)


if __name__ == "__main__":
    unittest.main()
