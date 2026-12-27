import itertools
import random
import secrets
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    DECK_SIZE,
    deal,
    index_from_bits,
    new_deck,
    shuffle_deck,
    shuffled_copy,
)


class _NeedChoice(Exception):
    def __init__(self, bound):
        super().__init__(bound)
        self.bound = bound


def exact_distribution(run):
    """Brute force: follow every possible answer of the random source.

    run(randbelow) performs one call and returns a hashable outcome. The result
    maps each outcome to its exact probability.
    """
    totals = {}
    stack = [((), Fraction(1))]
    while stack:
        script, probability = stack.pop()
        answers = iter(script)

        def randbelow(bound):
            for value in answers:
                return value
            raise _NeedChoice(bound)

        try:
            outcome = run(randbelow)
        except _NeedChoice as need:
            for value in range(need.bound):
                stack.append((script + (value,), probability / need.bound))
        else:
            totals[outcome] = totals.get(outcome, 0) + probability
    return totals


def shuffled_outcome(cards, randbelow):
    deck = list(cards)
    shuffle_deck(deck, randbelow)
    return tuple(deck)


class ShuffleTests(unittest.TestCase):
    def test_new_deck(self):
        self.assertEqual(DECK_SIZE, 52)
        self.assertEqual(new_deck(), list(range(1, 53)))
        self.assertIsNot(new_deck(), new_deck())

    def test_source_example_keeps_every_card(self):
        deck = new_deck()
        self.assertIsNone(shuffle_deck(deck, random.Random(1).randrange))
        self.assertEqual(sorted(deck), new_deck())
        self.assertNotEqual(deck, new_deck())

    def test_empty_and_single(self):
        for cards in ([], ["only"]):
            deck = list(cards)
            shuffle_deck(deck)
            self.assertEqual(deck, cards)

    def test_exactly_uniform_on_small_decks(self):
        for size in range(7):
            cards = tuple(range(size))
            got = exact_distribution(lambda r: shuffled_outcome(cards, r))
            orders = list(itertools.permutations(cards))
            self.assertEqual(got, {o: Fraction(1, len(orders)) for o in orders})

    def test_linear_number_of_draws(self):
        bounds = []

        def randbelow(bound):
            bounds.append(bound)
            return 0

        shuffle_deck(new_deck(), randbelow)
        self.assertLessEqual(len(bounds), 52)
        self.assertTrue(all(1 <= b <= 52 for b in bounds))

    def test_every_card_reaches_every_position(self):
        # Seeded, so the result is the same on every run. For a fair shuffle the
        # statistic is about 52/51 times a chi-square value with 51 * 51 = 2601
        # degrees of freedom. Its mean is 2652 and its sd is about 74.
        source = random.Random(12345).randrange
        trials = 20_000
        counts = [[0] * 52 for _ in range(52)]
        for _ in range(trials):
            deck = list(range(52))
            shuffle_deck(deck, source)
            for position, card in enumerate(deck):
                counts[card][position] += 1
        expected = trials / 52
        statistic = sum((c - expected) ** 2 / expected for row in counts for c in row)
        self.assertLess(statistic, 2652 + 5 * 74)

    def test_bad_source_values_raise(self):
        for bad in (lambda n: -1, lambda n: n, lambda n: 0.0, lambda n: None):
            deck = new_deck()
            with self.assertRaises(ValueError):
                shuffle_deck(deck, bad)
            self.assertEqual(sorted(deck), new_deck())

    def test_default_source_ignores_the_seeded_generator(self):
        orders = []
        for _ in range(2):
            random.seed(7)
            deck = new_deck()
            shuffle_deck(deck)
            orders.append(deck)
        self.assertNotEqual(orders[0], orders[1])
        self.assertEqual(sorted(orders[0]), new_deck())

    def test_default_source_is_secrets(self):
        bounds = []
        original = secrets.randbelow

        def spy(bound):
            bounds.append(bound)
            return original(bound)

        secrets.randbelow = spy
        try:
            shuffle_deck(new_deck())
            deal(new_deck(), 2)
        finally:
            secrets.randbelow = original
        self.assertGreaterEqual(len(bounds), 53)


class CopyTests(unittest.TestCase):
    def test_input_is_unchanged(self):
        cards = tuple(new_deck())
        result = shuffled_copy(cards, random.Random(3).randrange)
        self.assertEqual(cards, tuple(new_deck()))
        self.assertEqual(sorted(result), list(cards))
        self.assertNotEqual(result, list(cards))

    def test_exactly_uniform(self):
        got = exact_distribution(lambda r: tuple(shuffled_copy("abcd", r)))
        self.assertEqual(len(got), 24)
        self.assertEqual(set(got.values()), {Fraction(1, 24)})


class DealTests(unittest.TestCase):
    def test_exactly_uniform_for_every_size(self):
        for size in range(6):
            cards = list(range(size))
            for k in range(size + 1):
                got = exact_distribution(lambda r: tuple(deal(cards, k, r)))
                hands = list(itertools.permutations(cards, k))
                self.assertEqual(got, {h: Fraction(1, len(hands)) for h in hands})
                self.assertEqual(cards, list(range(size)))

    def test_full_deck_and_limits(self):
        self.assertEqual(sorted(deal(new_deck(), 52)), new_deck())
        self.assertEqual(deal(new_deck(), 0), [])
        for k in (-1, 53):
            with self.assertRaises(ValueError):
                deal(new_deck(), k)

    def test_bad_source_values_raise(self):
        for bad in (lambda n: -1, lambda n: n):
            with self.assertRaises(ValueError):
                deal(new_deck(), 5, bad)

    def test_huge_deck(self):
        hand = deal(range(10**12), 5, random.Random(9).randrange)
        self.assertEqual(len(set(hand)), 5)


class BitTests(unittest.TestCase):
    def test_uniform_within_twelve_bits(self):
        length = 12
        total = 2**length
        for n in range(1, 10):
            counts = Counter()
            unfinished = 0
            for word in itertools.product((0, 1), repeat=length):
                bits = iter(word)
                try:
                    counts[index_from_bits(n, lambda: next(bits))] += 1
                except StopIteration:
                    unfinished += 1
            self.assertEqual(set(counts), set(range(n)))
            self.assertLess(unfinished, total // 4)
            for value in range(n):
                # A fair result has probability exactly 1/n.
                self.assertLessEqual(counts[value] * n, total)
                self.assertLessEqual(total, (counts[value] + unfinished) * n)

    def test_one_outcome_needs_no_bits(self):
        def bit():
            raise AssertionError("no bit is needed")

        self.assertEqual(index_from_bits(1, bit), 0)

    def test_power_of_two_uses_exact_width(self):
        bits = iter([1, 1, 1])
        self.assertEqual(index_from_bits(8, lambda: next(bits)), 7)
        self.assertEqual(list(bits), [])

    def test_bad_arguments(self):
        for n in (0, -3):
            # The source runs out, so a missing check fails instead of looping.
            bits = iter([0] * 100)
            with self.assertRaises(ValueError):
                index_from_bits(n, lambda: next(bits))
        for bad in (-1, 2):
            bits = iter([bad] * 100)
            with self.assertRaises(ValueError):
                index_from_bits(52, lambda: next(bits))

    def test_drives_the_shuffle(self):
        source = random.Random(5)
        deck = new_deck()
        shuffle_deck(deck, lambda n: index_from_bits(n, lambda: source.getrandbits(1)))
        self.assertEqual(sorted(deck), new_deck())


class AdversarialTests(unittest.TestCase):
    def test_repeated_cards_are_moved_by_position(self):
        got = exact_distribution(lambda r: shuffled_outcome("aab", r))
        self.assertEqual(got, {tuple(w): Fraction(1, 3) for w in ("aab", "aba", "baa")})
        self.assertEqual(sorted(deal("aab", 3)), ["a", "a", "b"])

    def test_first_pick_may_be_any_position(self):
        for pick in (0, 1):
            deck = ["x", "y"]
            shuffle_deck(deck, lambda bound: pick)
            self.assertEqual(deck, ["y", "x"] if pick == 0 else ["x", "y"])
        self.assertEqual(deal([None], 1), [None])

    def test_index_is_an_int(self):
        for one in (1, 1.0, True):
            result = index_from_bits(2, lambda: one)
            self.assertIs(type(result), int)
            self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
