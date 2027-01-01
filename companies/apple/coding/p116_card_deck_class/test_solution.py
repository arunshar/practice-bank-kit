import itertools
import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import Card, Deck, QuickShuffleDeck, deal_hands, index_from_bits

# Written out by hand, so that the tests do not share a table with the solution.
CANONICAL = (
    "2C 2D 2H 2S 3C 3D 3H 3S 4C 4D 4H 4S 5C 5D 5H 5S 6C 6D 6H 6S 7C 7D 7H 7S "
    "8C 8D 8H 8S 9C 9D 9H 9S 10C 10D 10H 10S JC JD JH JS QC QD QH QS "
    "KC KD KH KS AC AD AH AS"
).split()

DECKS = (Deck, QuickShuffleDeck)


class _NeedChoice(Exception):
    def __init__(self, bound):
        super().__init__(bound)
        self.bound = bound


def exact_distribution(run):
    """Brute force: follow every possible answer of the random source.

    run(randbelow) performs one experiment and returns a hashable outcome. The
    result maps each outcome to its exact probability.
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


def draw_all(deck):
    cards = []
    while deck.size():
        cards.append(deck.draw())
    return cards


def call_all(deck_class, names):
    """Replay a list of method names and collect the results, as the source does."""
    deck = deck_class(random.Random(1).randrange)
    return [None] + [getattr(deck, name)() for name in names]


class SourceExamples(unittest.TestCase):
    def test_example_1_fresh_order(self):
        for cls in DECKS:
            self.assertEqual(call_all(cls, ["order"]), [None, CANONICAL])

    def test_example_2_two_draws(self):
        for cls in DECKS:
            self.assertEqual(call_all(cls, ["draw", "draw", "size", "order"]),
                             [None, "2C", "2D", 50, CANONICAL[2:]])

    def test_example_3_shuffle_keeps_every_card(self):
        for cls in DECKS:
            self.assertEqual(call_all(cls, ["shuffle", "order", "size"]),
                             [None, None, CANONICAL, 52])


class CardTests(unittest.TestCase):
    def test_text_and_order(self):
        self.assertEqual(str(Card("3", "C")), "3C")
        self.assertEqual(str(Card("10", "H")), "10H")
        self.assertEqual(Card("A", "S"), Card("A", "S"))
        self.assertEqual(len({Card("A", "S"), Card("A", "S")}), 1)
        self.assertLess(Card("9", "S"), Card("10", "C"))
        self.assertLess(Card("K", "S"), Card("A", "C"))
        self.assertLess(Card("5", "D"), Card("5", "H"))
        self.assertFalse(Card("5", "D") < Card("5", "D"))

    def test_bad_cards(self):
        for rank, suit in (("1", "C"), ("11", "C"), ("a", "C"), ("", "C"),
                           ("2", "c"), ("2", "X"), ("2", ""), ("2", "CD"), (2, "C")):
            with self.subTest(rank=rank, suit=suit):
                with self.assertRaises(ValueError):
                    Card(rank, suit)


class DeckTests(unittest.TestCase):
    def test_fresh_deck_draws_in_canonical_order(self):
        for cls in DECKS:
            self.assertEqual(draw_all(cls()), CANONICAL)

    def test_empty_deck(self):
        for cls in DECKS:
            deck = cls()
            draw_all(deck)
            for _ in range(2):
                self.assertEqual(deck.draw(), "")
                self.assertEqual(deck.order(), [])
                self.assertEqual(deck.size(), 0)
                self.assertIsNone(deck.shuffle())

    def test_order_does_not_change_the_draw_order(self):
        for cls in DECKS:
            plain, watched = (cls(random.Random(4).randrange) for _ in range(2))
            for deck in (plain, watched):
                deck.shuffle()
            expected = draw_all(plain)
            got = []
            while watched.size():
                snapshot = watched.order()
                self.assertEqual(snapshot, [c for c in CANONICAL if c not in got])
                snapshot.clear()  # the caller owns the snapshot
                got.append(watched.draw())
            self.assertEqual(got, expected)
            self.assertNotEqual(got, CANONICAL)
            self.assertEqual(sorted(got), sorted(CANONICAL))

    def test_shuffle_is_exactly_uniform_on_what_remains(self):
        for cls in DECKS:
            for left in range(6):
                def run(randbelow):
                    deck = cls(randbelow)
                    for _ in range(52 - left):
                        deck.draw()
                    deck.shuffle()
                    return tuple(draw_all(deck))

                with self.subTest(cls=cls.__name__, left=left):
                    orders = list(itertools.permutations(CANONICAL[52 - left:]))
                    self.assertEqual(exact_distribution(run),
                                     {o: Fraction(1, len(orders)) for o in orders})

    def test_second_shuffle_between_draws_is_exactly_uniform(self):
        for cls in DECKS:
            def run(randbelow):
                deck = cls(randbelow)
                for _ in range(48):
                    deck.draw()
                deck.shuffle()
                first = deck.draw()
                deck.shuffle()
                return (first, *draw_all(deck))

            self.assertEqual(exact_distribution(run),
                             {o: Fraction(1, 24) for o in itertools.permutations(CANONICAL[48:])})

    def test_every_card_reaches_every_position(self):
        # Seeded, so the result is the same on every run. For a fair shuffle the
        # statistic is about 52/51 times a chi-square value with 51 * 51 = 2601
        # degrees of freedom. Its mean is 2652 and its sd is about 74.
        where = {card: i for i, card in enumerate(CANONICAL)}
        for cls in DECKS:
            source = random.Random(12345).randrange
            trials = 3000
            counts = [[0] * 52 for _ in range(52)]
            for _ in range(trials):
                deck = cls(source)
                deck.shuffle()
                for position, card in enumerate(draw_all(deck)):
                    counts[where[card]][position] += 1
            expected = trials / 52
            statistic = sum((c - expected) ** 2 / expected for row in counts for c in row)
            self.assertLess(statistic, 2652 + 5 * 74)

    def test_bad_source_values_raise(self):
        for cls in DECKS:
            for bad in (lambda n: -1, lambda n: n, lambda n: 0.0, lambda n: None):
                deck = cls(bad)
                with self.assertRaises(ValueError):
                    deck.shuffle()
                    deck.draw()
                self.assertEqual(deck.order(), CANONICAL)

    def test_default_source_ignores_the_seeded_generator(self):
        for cls in DECKS:
            orders = []
            for _ in range(2):
                random.seed(7)
                deck = cls()
                deck.shuffle()
                orders.append(draw_all(deck))
            self.assertNotEqual(orders[0], orders[1])

    def test_two_decks_are_independent(self):
        for cls in DECKS:
            one, two = cls(), cls()
            one.draw()
            self.assertEqual((one.size(), two.size()), (51, 52))

    def test_quick_shuffle_does_constant_work(self):
        # A full shuffle of 52 cards needs 51 random numbers.
        calls = []

        def source(bound):
            calls.append(bound)
            return 0

        deck = QuickShuffleDeck(source)
        for _ in range(1000):
            deck.shuffle()
        self.assertLessEqual(len(calls), 2000)
        self.assertEqual(deck.size(), 52)


class RandomTests(unittest.TestCase):
    def test_call_sequences_against_a_simple_model(self):
        """The model keeps the undrawn cards, and the next card when it is known."""
        rng = random.Random(116)
        for _ in range(150):
            for cls in DECKS:
                deck = cls(rng.randrange)
                left = list(CANONICAL)
                shuffled = False
                weights = rng.choice([(0, 6, 1, 1), (1, 6, 1, 1), (3, 3, 1, 1)])
                for _ in range(rng.randint(1, 120)):
                    op = rng.choices(["shuffle", "draw", "order", "size"], weights)[0]
                    result = getattr(deck, op)()
                    if op == "shuffle":
                        self.assertIsNone(result)
                        shuffled = True
                    elif op == "size":
                        self.assertEqual(result, len(left))
                    elif op == "order":
                        self.assertEqual(result, left)
                    elif not left:
                        self.assertEqual(result, "")
                    else:
                        self.assertIn(result, left if shuffled else left[:1])
                        left.remove(result)


class DealTests(unittest.TestCase):
    def test_cards_go_round_the_table(self):
        for cls in DECKS:
            deck = cls()
            self.assertEqual(deal_hands(deck, 3, 2),
                             [["2C", "2S"], ["2D", "3C"], ["2H", "3D"]])
            self.assertEqual(deck.size(), 46)

    def test_limits(self):
        for cls in DECKS:
            deck = cls()
            self.assertEqual(deal_hands(deck, 2, 0), [[], []])
            for players, each in ((0, 5), (-1, 5), (2, -1), (5, 11), (53, 1),
                                  (2.0, 1), (2, 1.0), (True, 1), (2, None)):
                with self.subTest(players=players, each=each):
                    with self.assertRaises(ValueError):
                        deal_hands(deck, players, each)
                    self.assertEqual(deck.size(), 52)
            self.assertEqual(len(deal_hands(deck, 4, 13)[3]), 13)
            self.assertEqual(deck.size(), 0)
            self.assertEqual(deal_hands(deck, 1, 0), [[]])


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
        for n in (0, -3, 2.0, True, None):
            # The source runs out, so a missing check fails instead of looping.
            bits = iter([0] * 100)
            with self.assertRaises(ValueError):
                index_from_bits(n, lambda: next(bits))
        for bad in (-1, 2):
            bits = iter([bad] * 100)
            with self.assertRaises(ValueError):
                index_from_bits(52, lambda: next(bits))

    def test_drives_the_deck(self):
        source = random.Random(5)
        for cls in DECKS:
            deck = cls(lambda n: index_from_bits(n, lambda: source.getrandbits(1)))
            deck.shuffle()
            self.assertEqual(sorted(draw_all(deck)), sorted(CANONICAL))


class AdversarialTests(unittest.TestCase):
    def test_dealing_follows_the_draw_order_after_a_shuffle(self):
        for cls in DECKS:
            one, two = (cls(random.Random(8).randrange) for _ in range(2))
            for deck in (one, two):
                deck.draw()
                deck.shuffle()
            hands = deal_hands(one, 4, 6)
            drawn = [two.draw() for _ in range(24)]
            self.assertEqual(hands, [drawn[player::4] for player in range(4)])
            self.assertEqual(draw_all(one), draw_all(two))

    def test_rejected_numbers_are_thrown_away_completely(self):
        # 63 and 52 are too large for n = 52, and 001010 is 10.
        bits = iter([1] * 6 + [1, 1, 0, 1, 0, 0] + [0, 0, 1, 0, 1, 0] + [1])
        self.assertEqual(index_from_bits(52, lambda: next(bits)), 10)
        self.assertEqual(list(bits), [1])

    def test_order_between_draws_of_a_shuffled_deck(self):
        for cls in DECKS:
            deck = cls(random.Random(3).randrange)
            deck.shuffle()
            gone = [deck.draw() for _ in range(30)]
            deck.shuffle()
            self.assertEqual(deck.order(), [c for c in CANONICAL if c not in gone])
            self.assertEqual(sorted(gone + draw_all(deck)), sorted(CANONICAL))


if __name__ == "__main__":
    unittest.main()
