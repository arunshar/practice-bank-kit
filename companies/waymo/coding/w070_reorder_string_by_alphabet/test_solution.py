"""Tests for w070. They import only public names from the solution module."""

import itertools
import random
import unittest
from collections import Counter

from solution import FixedOrder, longest_in_order, reorder, reorder_keep_others


def follows(result, order):
    """True when the characters of result that are in order never go backward."""
    places = [order.index(c) for c in result if c in order]
    return all(a <= b for a, b in zip(places, places[1:]))


def brute_longest(target, order, strict):
    places = [order.index(c) for c in target if c in order]
    for size in range(len(places), 0, -1):
        for picked in itertools.combinations(places, size):
            if all(a < b or (a == b and not strict) for a, b in zip(picked, picked[1:])):
                return size
    return 0


def random_case(rng, longest):
    order = "".join(rng.sample("abcdefg", rng.randrange(8)))
    return "".join(rng.choice("abcdefghij") for _ in range(rng.randrange(longest))), order


class ReorderTests(unittest.TestCase):
    def check(self, target, order):
        for result in (reorder(target, order), FixedOrder(order).reorder(target)):
            self.assertEqual(Counter(result), Counter(target))
            self.assertTrue(follows(result, order), (target, order, result))

    def test_examples(self):
        for target, order in (("cabbad", "cba"), ("xyzzy", "zx"), ("hello", ""), ("", "abc"),
                              ("aaa", "a"), ("aaa", "b"), ("Ab", "bA")):
            with self.subTest(target=target, order=order):
                self.check(target, order)
        # These results have no freedom.
        self.assertEqual(reorder("cabba", "cba"), "cbbaa")
        self.assertEqual(reorder("Ab", "bA"), "bA")
        self.assertEqual(reorder("", "abc"), "")

    def test_random(self):
        rng = random.Random(70)
        for _ in range(3000):
            self.check(*random_case(rng, 15))

    def test_repeated_character_in_order(self):
        for call in (reorder, longest_in_order, reorder_keep_others, lambda t, o: FixedOrder(o)):
            with self.assertRaises(ValueError):
                call("abc", "aba")
            with self.assertRaises(ValueError):
                call("", "aa")

    def test_one_order_for_many_targets(self):
        order = "".join(chr(code) for code in range(0x4E00, 0x4E00 + 5000))
        fixed = FixedOrder(order)
        self.assertEqual(fixed.reorder(order[7] + order[4000] + order[7] + order[0]),
                         order[0] + order[7] * 2 + order[4000])
        self.assertEqual(fixed.reorder(""), "")
        self.assertEqual(fixed.reorder(order[::-1]), order)

    def test_large_input(self):
        target = "dcba?" * 40000
        self.assertEqual(Counter(reorder(target, "abcd")), Counter(target))
        self.assertTrue(reorder("dcba" * 40000, "abcd") == "a" * 40000 + "b" * 40000 + "c" * 40000 + "d" * 40000)


class LongestTests(unittest.TestCase):
    def test_examples(self):
        for target, order, strict, answer in [
            ("bacab", "cba", True, 2), ("bacab", "cba", False, 3), ("aaaa", "a", True, 1),
            ("aaaa", "a", False, 4), ("xyz", "abc", True, 0), ("", "abc", False, 0), ("abc", "", True, 0),
            ("abcd", "abcd", True, 4), ("dcba", "abcd", False, 1), ("a?b?c", "abc", True, 3),
        ]:
            with self.subTest(target=target, strict=strict):
                self.assertEqual(longest_in_order(target, order, strict), answer)
        self.assertEqual(longest_in_order("bacab", "cba"), 2)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(1500):
            target, order = random_case(rng, 10)
            for strict in (True, False):
                self.assertEqual(longest_in_order(target, order, strict), brute_longest(target, order, strict))


class KeepOthersTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(reorder_keep_others("a-b-c", "cba"), "c-b-a")
        self.assertEqual(reorder_keep_others("cabbad!", "cba"), "cbbaad!")
        self.assertEqual(reorder_keep_others("xyz", "abc"), "xyz")
        self.assertEqual(reorder_keep_others("", ""), "")

    def test_random(self):
        rng = random.Random(2)
        for _ in range(2000):
            target, order = random_case(rng, 15)
            result = reorder_keep_others(target, order)
            self.assertEqual(Counter(result), Counter(target))
            self.assertTrue(follows(result, order))
            self.assertEqual([c if c not in order else "" for c in target],
                             [c if c not in order else "" for c in result])


class AdversarialTests(unittest.TestCase):
    def test_accent_with_its_own_code_point(self):
        accent = "\u0301"  # it follows its letter and counts as a separate character
        for function in (reorder, lambda t, o: FixedOrder(o).reorder(t)):
            self.assertEqual(function("e" + accent + "\u00e9", accent + "e\u00e9"), accent + "e\u00e9")
            self.assertEqual(function("\U0001f600a\U0001f600", "a\U0001f600"), "a\U0001f600\U0001f600")

    def test_long_runs_in_variant_2(self):
        size = 50000
        self.assertEqual(longest_in_order("a" * size, "ba", strict=True), 1)
        self.assertEqual(longest_in_order("a" * size, "ba", strict=False), size)
        self.assertEqual(longest_in_order("ab" * size, "ba", strict=False), size)
        self.assertEqual(longest_in_order("ba" * size, "ba", strict=False), size + 1)
        alphabet = "".join(chr(0x4E00 + i) for i in range(20000))
        self.assertEqual(longest_in_order(alphabet * 2, alphabet), 20000)
        self.assertEqual(longest_in_order(alphabet[::-1], alphabet, strict=False), 1)


if __name__ == "__main__":
    unittest.main()
