"""Tests for s024. The brute force tries every permutation of the letters."""
import random
import unittest
from itertools import permutations

from solution import (
    alien_order,
    find_conflict,
    find_order,
    is_sorted_under,
    is_valid_answer,
    order_status,
    smallest_order,
)

# These lists are sorted under at least one alphabet.
CHAIN = ["mq", "md", "qd", "qk", "dm", "kk"]
LOOSE = ["gt", "gtoo", "p"]
# These lists are not sorted under any alphabet.
CYCLE = ["rs", "rt", "rs"]
PREFIX = ["plan", "pla"]


def letters_of(words):
    return sorted({letter for word in words for letter in word})


def sorted_under(words, order):
    """Definition of sortedness: compare the rank lists of neighboring words."""
    ranked = [[order.index(letter) for letter in word] for word in words]
    return all(a <= b for a, b in zip(ranked, ranked[1:]))


def brute_orders(words):
    """Every valid order, listed from the smallest to the largest by code point."""
    return [
        "".join(p) for p in permutations(letters_of(words)) if sorted_under(words, p)
    ]


def must_precede(words):
    """All (earlier, later) letter pairs that neighboring words force."""
    pairs = set()
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                pairs.add((a, b))
                break
    return pairs


def random_words(rng):
    alphabet = rng.sample("abcdeXYé7", rng.randint(1, 5))
    count = rng.randint(0, 6)
    words = ["".join(rng.choices(alphabet, k=rng.randint(0, 4))) for _ in range(count)]
    if rng.random() < 0.6:  # Most random lists conflict, so sort many of them.
        words.sort(key=lambda word: [alphabet.index(letter) for letter in word])
        if len(words) > 1 and rng.random() < 0.3:
            i = rng.randrange(len(words) - 1)
            words[i], words[i + 1] = words[i + 1], words[i]
    return words


class ExampleTests(unittest.TestCase):
    def check_valid(self, words):
        order = alien_order(words)
        self.assertEqual(sorted(order), letters_of(words))
        self.assertTrue(sorted_under(words, order), (words, order))
        self.assertTrue(is_valid_answer(words, order), (words, order))

    def test_example_1_source_prefix_case(self):
        self.assertEqual(alien_order(["abc", "ab"]), "")

    def test_example_2_chain_with_repeated_constraints(self):
        self.assertEqual(alien_order(CHAIN), "mqdk")

    def test_example_3_letters_without_constraints(self):
        self.check_valid(LOOSE)

    def test_example_4_cycle(self):
        self.assertEqual(alien_order(CYCLE), "")

    def test_example_5_longer_word_before_its_prefix(self):
        self.assertEqual(alien_order(PREFIX), "")

    def test_example_6_equal_words(self):
        self.assertEqual(alien_order(["c", "c"]), "c")

    def test_example_7_single_word(self):
        self.check_valid(["hi"])


class EdgeCaseTests(unittest.TestCase):
    def test_prefix_before_longer_word_is_fine(self):
        self.assertEqual(sorted(alien_order(["pla", "plan"])), list("alnp"))

    def test_only_first_difference_counts(self):
        # a < b is forced. The later pair (d, c) forces nothing.
        self.assertEqual(smallest_order(["ad", "bc"]), "abcd")
        self.assertEqual(order_status(["ad", "bc"]), "many")

    def test_no_words_and_no_letters(self):
        for words in ([], [""], ["", ""]):
            self.assertEqual(find_order(words), "")
            self.assertEqual(alien_order(words), "")
            self.assertEqual(order_status(words), "unique")
            self.assertIsNone(find_conflict(words))

    def test_empty_word_is_a_prefix_of_every_word(self):
        self.assertEqual(find_order(["", "a"]), "a")
        self.assertIsNone(find_order(["a", ""]))
        self.assertEqual(find_conflict(["a", ""]), ("prefix", ["a", ""]))

    def test_failure_is_none_in_find_order(self):
        self.assertIsNone(find_order(CYCLE))
        self.assertIsNone(find_order(PREFIX))

    def test_letter_seen_only_in_a_later_position(self):
        self.assertEqual(sorted(alien_order(["a", "bz"])), ["a", "b", "z"])

    def test_letters_outside_a_to_z(self):
        self.assertEqual(alien_order(["é", "Z", "z", "3", "字"]), "éZz3字")

    def test_words_from_a_generator(self):
        self.assertEqual(alien_order(word for word in CHAIN), "mqdk")

    def test_input_list_is_not_changed(self):
        words = list(CHAIN)
        alien_order(words)
        self.assertEqual(words, CHAIN)

    def test_long_chain_has_no_recursion_limit(self):
        chain = [chr(0x4E00 + i) for i in range(5000)]
        self.assertEqual(alien_order(chain), "".join(chain))
        self.assertEqual(smallest_order(chain), "".join(chain))
        kind, cycle = find_conflict(chain + chain[:1])
        self.assertEqual((kind, len(cycle)), ("cycle", 5000))

    def test_bad_input_raises(self):
        for function in (
            alien_order, find_order, smallest_order, order_status, find_conflict
        ):
            for words in ("abc", ["a", 3], ["a", None], ["ab", "a", 3]):
                with self.assertRaises(ValueError):
                    function(words)

    def test_prefix_that_is_not_a_neighbor_gives_a_cycle(self):
        # The word "ab" is not directly before "a", so the conflict shows up as a cycle.
        kind, cycle = find_conflict(["ab", "c", "a"])
        self.assertEqual((kind, sorted(cycle)), ("cycle", ["a", "c"]))
        self.assertIsNone(find_order(["ab", "c", "a"]))

    def test_characters_that_look_alike_stay_different(self):
        # ASCII 2, Arabic-Indic 2 and full-width 2 are three different letters.
        self.assertEqual(alien_order(["\u0662", "2", "\uff12"]), "\u06622\uff12")
        # A decomposed e with an accent is two code points, and the composed one is one.
        self.assertEqual(sorted(alien_order(["e\u0301", "\u00e9"])), ["e", "\u00e9", "\u0301"])


class VariantTests(unittest.TestCase):
    def test_smallest_order_uses_new_letters_at_once(self):
        # The letter x frees a, and a must then go before y, which was ready earlier.
        self.assertEqual(smallest_order(["x", "a", "ay"]), "xay")
        self.assertEqual(smallest_order(["cz", "ca", "d"]), "cdza")
        self.assertEqual(smallest_order(CYCLE), "")
        self.assertEqual(smallest_order(PREFIX), "")

    def test_order_status(self):
        self.assertEqual(order_status(CHAIN), "unique")
        self.assertEqual(order_status(LOOSE), "many")
        self.assertEqual(order_status(CYCLE), "none")
        self.assertEqual(order_status(PREFIX), "none")

    def test_choice_that_appears_late(self):
        # The letter a is alone at first, and then b and c are free together.
        self.assertEqual(order_status(["a", "b", "ba", "bb"]), "unique")
        self.assertEqual(order_status(["a", "b", "ba", "bc"]), "many")

    def test_find_conflict(self):
        self.assertIsNone(find_conflict(CHAIN))
        self.assertEqual(find_conflict(PREFIX), ("prefix", ["plan", "pla"]))
        # Two prefix conflicts exist, and the first one is reported.
        self.assertEqual(find_conflict(["ab", "a", "cd", "c"]), ("prefix", ["ab", "a"]))
        # A prefix conflict is reported before a cycle that appears earlier in the list.
        self.assertEqual(find_conflict(["r", "s", "r", "xy", "x"]), ("prefix", ["xy", "x"]))
        kind, cycle = find_conflict(CYCLE)
        self.assertEqual((kind, sorted(cycle)), ("cycle", ["s", "t"]))

    def test_conflict_cycle_leaves_out_the_tail(self):
        # The cycle a, b, c leads to d and e, which are stuck but not on the cycle.
        kind, cycle = find_conflict(["a", "b", "c", "a", "d", "e"])
        self.assertEqual((kind, sorted(cycle)), ("cycle", ["a", "b", "c"]))

    def test_conflict_with_two_separate_cycles(self):
        # The forced pairs are x < p, p < q, q < p, r < s and s < r, so x is on no cycle.
        words = ["x", "p", "q", "qr", "qs", "qsrs", "qsrr", "qsrrq", "qsrrp"]
        kind, cycle = find_conflict(words)
        self.assertEqual(kind, "cycle")
        self.assertIn(sorted(cycle), (["p", "q"], ["r", "s"]))
        self.assertEqual(alien_order(words), "")
        # Each half of the list alone still has its own cycle.
        self.assertEqual(sorted(find_conflict(["qr", "qs", "qsrs", "qsrr"])[1]), ["r", "s"])

    def test_checker_with_letters_that_the_order_lacks(self):
        # Two unknown letters must not pass as equal, and an unknown one must not pass as first.
        self.assertFalse(is_valid_answer(["a", "b"], "c"))
        self.assertFalse(is_valid_answer(["a", "b"], "b"))
        self.assertFalse(is_valid_answer(["a", "b"], ""))

    def test_is_valid_answer(self):
        for order in ("gtpo", "ogpt", "tgop"):
            self.assertTrue(is_valid_answer(LOOSE, order))
        self.assertFalse(is_valid_answer(LOOSE, "pgto"))  # p comes before g
        self.assertFalse(is_valid_answer(LOOSE, "gtp"))  # o is missing
        self.assertFalse(is_valid_answer(LOOSE, "gtpoz"))  # z is extra
        self.assertFalse(is_valid_answer(LOOSE, "gtpog"))  # g appears twice
        self.assertFalse(is_valid_answer(LOOSE, "ggtpo"))  # sorted, but g repeats
        self.assertFalse(is_valid_answer(LOOSE, ""))
        self.assertFalse(is_valid_answer(["abc", "ab"], "abc"))
        self.assertTrue(is_valid_answer(["c", "c"], "c"))
        self.assertTrue(is_valid_answer(["", "a"], "a"))
        self.assertFalse(is_valid_answer(["a", ""], "a"))
        self.assertTrue(is_valid_answer([], ""))
        self.assertFalse(is_valid_answer([], "a"))
        self.assertTrue(is_valid_answer((word for word in CHAIN), "mqdk"))

    def test_is_valid_answer_rejects_bad_input(self):
        for words, order in (("ab", "ab"), (["a", 3], "a"), (["b", 3], "a"), (["a"], None)):
            with self.assertRaises(ValueError):
                is_valid_answer(words, order)

    def test_is_sorted_under(self):
        self.assertTrue(is_sorted_under(CHAIN, "mqdk"))
        self.assertTrue(is_sorted_under(CHAIN, "mqdkz"))
        self.assertFalse(is_sorted_under(CHAIN, "qmdk"))
        self.assertFalse(is_sorted_under(PREFIX, "plan"))
        self.assertTrue(is_sorted_under([], ""))

    def test_is_sorted_under_rejects_a_bad_order(self):
        with self.assertRaises(ValueError):
            is_sorted_under(["a", "b"], "aba")
        with self.assertRaises(ValueError):
            is_sorted_under(["a", "b"], "a")
        with self.assertRaises(ValueError):
            is_sorted_under("ab", "ab")


class RandomTests(unittest.TestCase):
    def test_against_every_permutation(self):
        rng = random.Random(17)
        seen = {"none": 0, "unique": 0, "many": 0}
        for _ in range(3000):
            words = random_words(rng)
            valid = brute_orders(words)
            status = "none" if not valid else "unique" if len(valid) == 1 else "many"
            seen[status] += 1
            with self.subTest(words=words):
                self.assertEqual(order_status(words), status)
                if valid:
                    self.assertIn(alien_order(words), valid)
                    self.assertIn(find_order(words), valid)
                    self.assertEqual(smallest_order(words), valid[0])
                    self.assertIsNone(find_conflict(words))
                else:
                    self.assertEqual(alien_order(words), "")
                    self.assertIsNone(find_order(words))
                    self.assertEqual(smallest_order(words), "")
                    self.check_conflict(words)
                order = "".join(rng.sample(letters_of(words), len(letters_of(words))))
                self.assertEqual(is_sorted_under(words, order), sorted_under(words, order))
                self.assertEqual(is_valid_answer(words, order), order in valid)
        self.assertGreater(min(seen.values()), 200, seen)

    def check_conflict(self, words):
        kind, detail = find_conflict(words)
        if kind == "prefix":
            longer, shorter = detail
            self.assertIn((longer, shorter), list(zip(words, words[1:])))
            self.assertTrue(longer.startswith(shorter) and longer != shorter)
        else:
            self.assertEqual(kind, "cycle")
            self.assertEqual(len(detail), len(set(detail)))
            self.assertGreaterEqual(len(detail), 2)
            closed = list(zip(detail, detail[1:] + detail[:1]))
            self.assertLessEqual(set(closed), must_precede(words))


if __name__ == "__main__":
    unittest.main()
