"""Tests for a055. Run with: practicebank test a055 --target solution"""

import itertools
import random
import unittest

from solution import (
    DiscardFrequencyStack,
    FrequencyStack,
    SmallestTieFrequencyStack,
)

BAD_VALUES = [True, False, 1.0, "1", None]


class ListModel:
    """Brute force: a plain list that recounts everything on each call."""

    def __init__(self, smallest_tie=False):
        self.items = []
        self.smallest_tie = smallest_tie

    def push(self, val):
        self.items.append(val)

    def choose(self):
        best = max(self.items.count(v) for v in self.items)
        tied = [v for v in self.items if self.items.count(v) == best]
        return min(tied) if self.smallest_tie else tied[-1]

    def discard(self, val):
        for i in range(len(self.items) - 1, -1, -1):
            if self.items[i] == val:
                del self.items[i]
                return True
        return False

    def pop(self):
        val = self.choose()
        self.discard(val)
        return val


def filled(cls, values):
    stack = cls()
    for v in values:
        stack.push(v)
    return stack


def pops(stack, times):
    return [stack.pop() for _ in range(times)]


class RecencyTieCases:
    """Cases shared by the two classes that break ties by recency."""

    cls = None

    def test_example_1_public(self):
        self.assertEqual(pops(filled(self.cls, [5, 7, 5, 7, 4, 5]), 4), [5, 7, 5, 4])

    def test_example_1_drained(self):
        self.assertEqual(
            pops(filled(self.cls, [5, 7, 5, 7, 4, 5]), 6), [5, 7, 5, 4, 7, 5]
        )

    def test_example_2_all_distinct(self):
        self.assertEqual(pops(filled(self.cls, [1, 2, 3]), 3), [3, 2, 1])

    def test_example_3_older_copy_keeps_its_place(self):
        self.assertEqual(pops(filled(self.cls, [9, 9, 8]), 3), [9, 8, 9])

    def test_example_4_interleaved(self):
        s = filled(self.cls, [1, 1])
        out = [s.pop()]
        s.push(2)
        out.append(s.pop())
        s.push(1)
        out += [s.pop(), s.pop()]
        self.assertEqual(out, [1, 2, 1, 1])

    def test_tie_uses_latest_copy_and_not_first_copy(self):
        self.assertEqual(pops(filled(self.cls, [1, 2, 2, 1]), 4), [1, 2, 2, 1])

    def test_push_returns_none(self):
        self.assertIsNone(self.cls().push(1))

    def test_zero_negative_and_large_values(self):
        self.assertEqual(
            pops(filled(self.cls, [0, -1, 10**9, -1, 0]), 5), [0, -1, 10**9, -1, 0]
        )

    def test_empty_pop_raises_and_stack_stays_usable(self):
        s = self.cls()
        with self.assertRaises(IndexError):
            s.pop()
        s.push(3)
        self.assertEqual(s.pop(), 3)
        with self.assertRaises(IndexError):
            s.pop()
        s.push(3)
        s.push(4)
        self.assertEqual(pops(s, 2), [4, 3])

    def test_bad_value_raises_and_changes_nothing(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad):
                s = filled(self.cls, [1, 2])
                with self.assertRaises(ValueError):
                    s.push(bad)
                self.assertEqual(pops(s, 2), [2, 1])
                with self.assertRaises(IndexError):
                    s.pop()

    def test_many_copies_of_one_value(self):
        n = 50_000
        s = filled(self.cls, [7] * n + [8])
        self.assertEqual(pops(s, n - 1), [7] * (n - 1))
        self.assertEqual(pops(s, 2), [8, 7])

    def test_many_distinct_values(self):
        n = 50_000
        self.assertEqual(
            pops(filled(self.cls, range(n)), n), list(range(n - 1, -1, -1))
        )


class FrequencyStackTest(RecencyTieCases, unittest.TestCase):
    cls = FrequencyStack

    def test_peek_matches_pop_and_changes_nothing(self):
        s = filled(FrequencyStack, [5, 7, 5, 7])
        self.assertEqual([s.peek(), s.peek()], [7, 7])
        self.assertEqual(pops(s, 4), [7, 5, 7, 5])

    def test_peek_empty_raises(self):
        with self.assertRaises(IndexError):
            FrequencyStack().peek()

    def test_every_short_push_order(self):
        for size in range(7):
            for values in itertools.product((0, -1, 2), repeat=size):
                s, model = filled(FrequencyStack, values), ListModel()
                model.items = list(values)
                for _ in values:
                    self.assertEqual(s.pop(), model.pop(), values)

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(400):
            s, model = FrequencyStack(), ListModel()
            for _ in range(60):
                if model.items and rng.random() < 0.45:
                    self.assertEqual(s.peek(), model.choose())
                    self.assertEqual(s.pop(), model.pop())
                else:
                    v = rng.randint(-2, 2)
                    s.push(v)
                    model.push(v)
            while model.items:
                self.assertEqual(s.pop(), model.pop())
            with self.assertRaises(IndexError):
                s.pop()


class DiscardFrequencyStackTest(RecencyTieCases, unittest.TestCase):
    cls = DiscardFrequencyStack

    def test_variant_example(self):
        s = filled(DiscardFrequencyStack, [1, 2, 1, 2])
        self.assertIs(s.discard(2), True)
        self.assertEqual(pops(s, 3), [1, 2, 1])

    def test_discard_missing_value(self):
        s = filled(DiscardFrequencyStack, [1])
        self.assertIs(s.discard(2), False)
        self.assertIs(s.discard(1), True)
        self.assertIs(s.discard(1), False)
        with self.assertRaises(IndexError):
            s.pop()

    def test_discard_only_most_frequent_value(self):
        s = filled(DiscardFrequencyStack, [3, 3, 3, 4])
        self.assertIs(s.discard(3), True)
        self.assertEqual(pops(s, 3), [3, 4, 3])

    def test_push_after_discard_counts_as_most_recent(self):
        s = filled(DiscardFrequencyStack, [1, 1, 2, 2])
        self.assertIs(s.discard(1), True)
        s.push(1)
        self.assertEqual(pops(s, 4), [1, 2, 2, 1])

    def test_discard_in_push_order_is_fast(self):
        # A search from the end of a list would need about n * n / 2 steps.
        n = 50_000
        s = filled(DiscardFrequencyStack, range(n))
        self.assertTrue(all(s.discard(v) for v in range(n - 1)))
        self.assertEqual(s.pop(), n - 1)
        with self.assertRaises(IndexError):
            s.pop()

    def test_every_short_sequence_of_calls(self):
        calls = [("push", 0), ("push", 1), ("push", 2), ("discard", 0), ("pop", None)]
        for sequence in itertools.product(calls, repeat=6):
            s, model = DiscardFrequencyStack(), ListModel()
            for name, val in sequence:
                if name == "push":
                    s.push(val)
                    model.push(val)
                elif name == "discard":
                    self.assertEqual(s.discard(val), model.discard(val), sequence)
                elif model.items:
                    self.assertEqual(s.pop(), model.pop(), sequence)
            while model.items:
                self.assertEqual(s.pop(), model.pop(), sequence)

    def test_discard_bad_value_raises(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad):
                s = filled(DiscardFrequencyStack, [0, 1])
                with self.assertRaises(ValueError):
                    s.discard(bad)
                self.assertEqual(pops(s, 2), [1, 0])

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        for _ in range(400):
            s, model = DiscardFrequencyStack(), ListModel()
            for _ in range(60):
                roll = rng.random()
                v = rng.randint(-2, 2)
                if roll < 0.25:
                    self.assertEqual(s.discard(v), model.discard(v))
                elif model.items and roll < 0.45:
                    self.assertEqual(s.pop(), model.pop())
                else:
                    s.push(v)
                    model.push(v)
            while model.items:
                self.assertEqual(s.pop(), model.pop())
            with self.assertRaises(IndexError):
                s.pop()


class SmallestTieFrequencyStackTest(unittest.TestCase):
    def test_variant_example(self):
        s = filled(SmallestTieFrequencyStack, [5, 3, 5, 3, 4])
        self.assertEqual(pops(s, 5), [3, 5, 3, 4, 5])

    def test_recency_is_ignored(self):
        self.assertEqual(pops(filled(SmallestTieFrequencyStack, [1, 2]), 2), [1, 2])
        self.assertEqual(pops(filled(SmallestTieFrequencyStack, [2, 1]), 2), [1, 2])

    def test_negative_value_is_smaller(self):
        self.assertEqual(
            pops(filled(SmallestTieFrequencyStack, [0, -3, 2]), 3), [-3, 0, 2]
        )

    def test_empty_pop_raises(self):
        s = SmallestTieFrequencyStack()
        with self.assertRaises(IndexError):
            s.pop()
        s.push(1)
        s.pop()
        with self.assertRaises(IndexError):
            s.pop()

    def test_bad_value_raises(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad):
                s = SmallestTieFrequencyStack()
                with self.assertRaises(ValueError):
                    s.push(bad)
                with self.assertRaises(IndexError):
                    s.pop()

    def test_random_against_brute_force(self):
        rng = random.Random(57)
        for _ in range(400):
            s, model = SmallestTieFrequencyStack(), ListModel(smallest_tie=True)
            for _ in range(60):
                if model.items and rng.random() < 0.45:
                    self.assertEqual(s.pop(), model.pop())
                else:
                    v = rng.randint(-2, 2)
                    s.push(v)
                    model.push(v)
            while model.items:
                self.assertEqual(s.pop(), model.pop())


if __name__ == "__main__":
    unittest.main()
