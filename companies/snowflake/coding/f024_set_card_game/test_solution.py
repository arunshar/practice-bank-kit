import random
import unittest
from itertools import product

from solution import find_sets, find_sets_basic, is_set

R1 = ("red", "oval", 1, "solid")
R2 = ("red", "oval", 2, "solid")
R3 = ("red", "oval", 3, "solid")
G1 = ("green", "oval", 1, "solid")
G3 = ("green", "oval", 3, "solid")
P1 = ("purple", "oval", 1, "solid")


def oracle_is_set(a, b, c):
    """Apply the rule literally, one attribute at a time."""
    for x, y, z in zip(a, b, c):
        same = x == y and y == z
        different = x != y and y != z and x != z
        if not (same or different):
            return False
    return True


def oracle_find(cards):
    n = len(cards)
    return [
        (i, j, k)
        for i in range(n)
        for j in range(i + 1, n)
        for k in range(j + 1, n)
        if oracle_is_set(cards[i], cards[j], cards[k])
    ]


class IsSetTest(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_set(R1, R2, R3), True)
        self.assertIs(
            is_set(R1, ("green", "diamond", 2, "striped"),
                   ("purple", "squiggle", 3, "open")), True)
        self.assertIs(is_set(R1, R2, G3), False)

    def test_two_equal_values_fail_at_every_position(self):
        for column in range(4):
            for odd in range(3):
                cards = [[0, 0, 0, 0] for _ in range(3)]
                cards[odd][column] = 1
                with self.subTest(column=column, odd=odd):
                    self.assertFalse(is_set(*map(tuple, cards)))

    def test_equal_cards(self):
        self.assertTrue(is_set(R1, R1, R1))
        self.assertFalse(is_set(R1, R1, R2))

    def test_other_attribute_counts(self):
        self.assertTrue(is_set((1,), (2,), (3,)))
        self.assertFalse(is_set((1,), (2,), (2,)))
        self.assertTrue(is_set((0,) * 7, (1,) * 7, (2,) * 7))
        self.assertFalse(is_set((0,) * 7, (1,) * 7, (2,) * 6 + (1,)))

    def test_values_need_not_come_from_a_fixed_three(self):
        self.assertTrue(is_set((10, "a"), (25, "a"), (-4, "a")))
        # The sum of these numbers is a multiple of 3, but 1 appears twice.
        self.assertFalse(is_set((1,), (1,), (4,)))

    def test_bad_cards(self):
        with self.assertRaises(ValueError):
            is_set((1, 2), (1, 2), (1,))
        with self.assertRaises(ValueError):
            is_set((1,), (1, 2), (1, 2))
        with self.assertRaises(ValueError):
            is_set((), (), ())


class FindSetsTest(unittest.TestCase):
    finders = (find_sets_basic, find_sets)

    def check(self, cards, expected):
        for finder in self.finders:
            with self.subTest(finder=finder.__name__):
                self.assertEqual(finder(cards), expected)

    def test_example(self):
        self.check([R1, R2, G1, R3, P1], [(0, 1, 3), (0, 2, 4)])

    def test_small_collections(self):
        self.check([], [])
        self.check([R1], [])
        self.check([R1, R2], [])
        self.check([R1, R2, R3], [(0, 1, 2)])

    def test_only_two_values_seen(self):
        self.check([(0,), (1,), (0,), (1,)], [])

    def test_equal_cards_use_positions(self):
        self.check([R1, R1], [])
        self.check([R1, R1, R2], [])
        self.check([R1, R1, R1], [(0, 1, 2)])
        self.check([R1] * 4, [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
        self.check([R1, R2, R3, R3, R1],
                   [(0, 1, 2), (0, 1, 3), (1, 2, 4), (1, 3, 4)])

    def test_bad_cards(self):
        for finder in self.finders:
            for bad in ([(1, 2), (1,)], [(1,), (1, 2), (1, 2)], [()]):
                with self.subTest(finder=finder.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        finder(bad)

    def test_fourth_value(self):
        cards = [(0, "a"), (0, "b"), (0, "c"), (0, "d")]
        self.assertEqual(find_sets_basic(cards),
                         [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
        with self.assertRaises(ValueError):
            find_sets(cards)

    def test_same_value_in_different_attributes(self):
        # Five distinct values overall, but at most three per attribute.
        self.check([("a", "c"), ("b", "d"), ("c", "e")], [(0, 1, 2)])

    def test_input_is_not_changed(self):
        for finder in self.finders:
            cards = [["x", 1], ["y", 1], ["z", 1]]
            self.assertEqual(finder(cards), [(0, 1, 2)])
            self.assertEqual(cards, [["x", 1], ["y", 1], ["z", 1]])

    def test_full_deck(self):
        deck = list(product("rgp", "ods", (1, 2, 3), "xyz"))
        found = find_sets(deck)
        self.assertEqual(len(found), 81 * 80 // 6)
        self.assertEqual(found, oracle_find(deck))

    def test_random_against_oracle(self):
        rng = random.Random(24)
        for _ in range(400):
            width = rng.randint(1, 5)
            size = rng.randint(0, 16)
            values = [rng.sample(["a", "b", "c", 1, 2, 3], 3)
                      for _ in range(width)]
            cards = [tuple(rng.choice(column) for column in values)
                     for _ in range(size)]
            expected = oracle_find(cards)
            self.assertEqual(find_sets_basic(cards), expected)
            self.assertEqual(find_sets(cards), expected)

    def test_random_basic_with_many_values(self):
        rng = random.Random(25)
        for _ in range(150):
            width = rng.randint(1, 3)
            cards = [tuple(rng.randrange(6) for _ in range(width))
                     for _ in range(rng.randint(0, 12))]
            self.assertEqual(find_sets_basic(cards), oracle_find(cards))

    def test_larger_collection(self):
        # One set is planted among 500 random cards with 31 attributes.
        rng = random.Random(26)
        cards = [(rng.choice("ab"),) + tuple(rng.choice("xyz") for _ in range(30))
                 for _ in range(500)]
        cards[40] = ("a",) + ("x",) * 30
        cards[250] = ("b",) + ("y",) * 30
        cards[499] = ("c",) + ("z",) * 30
        found = find_sets(cards)
        self.assertIn((40, 250, 499), found)
        for i, j, k in found:
            self.assertTrue(i < j < k)
            self.assertTrue(oracle_is_set(cards[i], cards[j], cards[k]))


class AdversarialTest(unittest.TestCase):
    def test_zero_none_and_negative_values(self):
        cards = [(0, None), (-1, None), (1, None), (0, "")]
        for finder in (find_sets_basic, find_sets):
            with self.subTest(finder=finder.__name__):
                self.assertEqual(finder(cards), [(0, 1, 2)])

    def test_digits_from_another_script_are_different_values(self):
        # The second value is the Arabic-Indic digit one.
        self.assertTrue(is_set(("1",), ("\u0661",), ("2",)))
        self.assertFalse(is_set(("1",), ("1",), ("\u0661",)))

    def test_first_and_last_positions_are_used(self):
        cards = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 2)]
        self.assertEqual(find_sets(cards), oracle_find(cards))
        self.assertEqual(find_sets(cards), [(0, 3, 4), (1, 2, 4)])

    def test_pairs_of_equal_cards_give_every_combination(self):
        cards = [(0,), (1,), (2,)] * 2
        self.assertEqual(len(find_sets(cards)), 8)
        self.assertEqual(find_sets(cards), oracle_find(cards))


if __name__ == "__main__":
    unittest.main()
