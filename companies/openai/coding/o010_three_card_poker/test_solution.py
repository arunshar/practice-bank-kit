import random
import unittest
from itertools import combinations, permutations

from solution import (
    PART1_ORDER,
    PART2_ORDER,
    Card,
    Game,
    classify,
    compare_hands,
    discard_below_pair,
    discard_unless_pair,
    find_winners,
    format_log,
    parse_card,
    shuffled_deck,
    standard_deck,
)


def cards(text):
    return [parse_card(word) for word in text.split()]


def stack(*hands):
    """Build a draw order that gives each listed hand to one seat."""
    split = [cards(hand) for hand in hands]
    return [hand[i] for i in range(3) for hand in split]


def brute_beats(a, b, with_flush, ace_high):
    """Decide by explicit cases whether hand a beats hand b."""

    def describe(hand):
        ranks = sorted((1 if c.rank == 14 and not ace_high else c.rank) for c in hand)
        low, mid, high = ranks
        if low == high:
            return 3, [high]
        if with_flush and hand[0].suit == hand[1].suit == hand[2].suit:
            return 2, [high, mid, low]
        if low == mid:
            return 1, [mid, high]
        if mid == high:
            return 1, [mid, low]
        return 0, [high, mid, low]

    level_a, ranks_a = describe(a)
    level_b, ranks_b = describe(b)
    if level_a != level_b:
        return level_a > level_b
    for x, y in zip(ranks_a, ranks_b):
        if x != y:
            return x > y
    return False


class CardTests(unittest.TestCase):
    def test_face_values(self):
        self.assertEqual([c.rank for c in cards("2S 10H JD QC KS AH")], [2, 10, 11, 12, 13, 14])

    def test_text_round_trip(self):
        for card in standard_deck():
            self.assertEqual(parse_card(str(card)), card)

    def test_bad_text(self):
        for text in ("", "H", "5", "1H", "0S", "-5H", "11H", "15H", "5X", "5h", "\u0665H", " 5H", None):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_card(text)

    def test_bad_rank_or_suit(self):
        for rank, suit in ((1, "S"), (0, "S"), (-1, "S"), (15, "S"), (True, "S"), ("5", "S"), (5, "X"), (5, "")):
            with self.subTest(rank=rank, suit=suit), self.assertRaises(ValueError):
                Card(rank, suit)

    def test_rank_limits_are_accepted(self):
        self.assertEqual((Card(2, "S").rank, Card(14, "C").rank), (2, 14))

    def test_deck(self):
        self.assertEqual(len(set(standard_deck())), 52)
        self.assertEqual(set(shuffled_deck(4)), set(standard_deck()))
        self.assertEqual(len(shuffled_deck(4)), 52)
        self.assertEqual(shuffled_deck(4), shuffled_deck(4))
        self.assertNotEqual(shuffled_deck(4), shuffled_deck(5))


class ClassifyTests(unittest.TestCase):
    def test_each_category(self):
        self.assertEqual(classify(cards("4S 4H 4D")), "three_of_a_kind")
        self.assertEqual(classify(cards("4S 9H 4D")), "pair")
        self.assertEqual(classify(cards("4S 9H 5D")), "high_card")

    def test_flush_counts_only_in_part_two(self):
        hand = cards("2H 7H 9H")
        self.assertEqual(classify(hand, PART1_ORDER), "high_card")
        self.assertEqual(classify(hand, PART2_ORDER), "flush")

    def test_two_cards_of_one_suit_are_not_a_flush(self):
        self.assertEqual(classify(cards("2H 7H 9S"), PART2_ORDER), "high_card")

    def test_consecutive_ranks_are_not_special(self):
        self.assertEqual(classify(cards("5S 6H 7D"), PART2_ORDER), "high_card")

    def test_hand_matching_two_categories_takes_the_stronger(self):
        # These hands need more than one deck.
        self.assertEqual(classify(cards("5H 5H 9H"), PART2_ORDER), "flush")
        self.assertEqual(classify(cards("5H 5H 5H"), PART2_ORDER), "three_of_a_kind")

    def test_three_of_a_kind_is_not_a_pair(self):
        self.assertEqual(classify(cards("4S 4H 4D"), ("pair", "high_card")), "high_card")

    def test_counts_over_every_hand(self):
        part1, part2 = {}, {}
        for hand in combinations(standard_deck(), 3):
            for order, tally in ((PART1_ORDER, part1), (PART2_ORDER, part2)):
                name = classify(hand, order)
                tally[name] = tally.get(name, 0) + 1
        self.assertEqual(part1, {"three_of_a_kind": 52, "pair": 3744, "high_card": 18304})
        self.assertEqual(
            part2, {"three_of_a_kind": 52, "flush": 1144, "pair": 3744, "high_card": 17160}
        )

    def test_wrong_hand_size(self):
        for text in ("", "5H 6H", "5H 6H 7H 8H"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                classify(cards(text))

    def test_bad_order(self):
        hand = cards("4S 9H 5D")
        for order in ((), ("pair",), ("high_card", "pair"), ("pair", "pair", "high_card"), ("royal", "high_card")):
            with self.subTest(order=order), self.assertRaises(ValueError):
                classify(hand, order)


class CompareTests(unittest.TestCase):
    def check_descending(self, texts, order, ace_high=True):
        hands = [cards(text) for text in texts]
        for i, first in enumerate(hands):
            for j, second in enumerate(hands):
                expected = (i < j) - (i > j)
                self.assertEqual(
                    compare_hands(first, second, order, ace_high), expected, (texts[i], texts[j])
                )

    def test_part_one_ladder(self):
        self.check_descending(
            ["AS AH AD", "2S 2H 2D", "AS AH KD", "AS AH 2D", "3S 3H 2D", "2S 2H AD", "AS KH QD",
             "AS KH 2D", "AS QH JD", "KS QH JD", "5S 4H 2D", "4S 3H 2D"],
            PART1_ORDER,
        )

    def test_part_two_ladder(self):
        self.check_descending(
            ["2S 2H 2D", "AH KH QH", "9H 7H 3H", "9D 7D 2D", "9S 6S 5S", "4C 3C 2C", "AS AH KD", "2S 2H 3D", "AS KH QD"],
            PART2_ORDER,
        )

    def test_flush_changes_the_winner(self):
        flush, pair = cards("2H 7H 9H"), cards("KD KS 3C")
        self.assertEqual(compare_hands(flush, pair, PART1_ORDER), -1)
        self.assertEqual(compare_hands(flush, pair, PART2_ORDER), 1)

    def test_suits_never_break_a_tie(self):
        self.assertEqual(compare_hands(cards("5S 5H 9D"), cards("5D 5C 9S")), 0)
        self.assertEqual(compare_hands(cards("2H 7H 9H"), cards("2S 7S 9S"), PART2_ORDER), 0)

    def test_flush_with_a_repeated_rank_compares_high_card_first(self):
        # The first hand needs two decks. Its highest card is a nine.
        first, second = cards("5H 5H 9H"), cards("8S 7S 6S")
        self.assertEqual(compare_hands(first, second, PART2_ORDER), 1)
        self.assertEqual(compare_hands(first, cards("9D 6D 2D"), PART2_ORDER), -1)

    def test_high_card_with_a_repeated_rank_compares_high_card_first(self):
        # Without a pair category, two twos and an ace are just a high-card hand.
        order = ("three_of_a_kind", "high_card")
        self.assertEqual(compare_hands(cards("2S 2H AD"), cards("3S 4H KD"), order), 1)
        self.assertEqual(compare_hands(cards("9S 9H 3D"), cards("9D 8H 7D"), order), 1)
        self.assertEqual(compare_hands(cards("9S 3H 3D"), cards("9D 4H 2D"), order), -1)

    def test_part_two_changes_only_comparisons_with_a_flush(self):
        rng = random.Random(52)
        changed = 0
        for _ in range(4000):
            deck = rng.sample(standard_deck(), 6)
            first, second = deck[:3], deck[3:]
            before = compare_hands(first, second, PART1_ORDER)
            after = compare_hands(first, second, PART2_ORDER)
            if before != after:
                changed += 1
                self.assertIn("flush", (classify(first, PART2_ORDER), classify(second, PART2_ORDER)))
        self.assertGreater(changed, 0)

    def test_low_ace(self):
        self.assertEqual(compare_hands(cards("AS 5H 3D"), cards("KS 5D 3H")), 1)
        self.assertEqual(compare_hands(cards("AS 5H 3D"), cards("KS 5D 3H"), ace_high=False), -1)
        self.check_descending(["2S 2H 2D", "AS AH AD"], PART1_ORDER, ace_high=False)
        self.check_descending(["2S 2H 3D", "2D 2C AS", "AH AD KS"], PART1_ORDER, ace_high=False)

    def test_card_order_does_not_matter(self):
        target = cards("8S 8H 3D")
        for text in ("8S 8H 3D", "2H 7H 9H", "AS KH 2D", "6S 6H 6D"):
            results = {
                compare_hands(list(p), target, PART2_ORDER) for p in permutations(cards(text))
            }
            self.assertEqual(len(results), 1, text)


class WinnerTests(unittest.TestCase):
    def test_no_hands(self):
        self.assertEqual(find_winners({}), [])

    def test_shared_win_keeps_mapping_order(self):
        hands = {"zed": cards("5S 5H 9D"), "bo": cards("4S 4H AD"), "ana": cards("5D 5C 9S")}
        self.assertEqual(find_winners(hands), ["zed", "ana"])

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        ties = 0
        for trial in range(3000):
            # A deck cut to few ranks makes ties and repeated categories common.
            top = rng.choice([4, 6, 14])
            deck = [c for c in standard_deck() if c.rank <= top or c.rank == 14]
            if rng.random() < 0.5:
                deck *= 2
            rng.shuffle(deck)
            count = rng.randint(2, 5)
            hands = {f"p{i}": deck[3 * i:3 * i + 3] for i in range(count)}
            with_flush, ace_high = rng.random() < 0.5, rng.random() < 0.5
            order = PART2_ORDER if with_flush else PART1_ORDER
            expected = [
                name for name, hand in hands.items()
                if not any(brute_beats(other, hand, with_flush, ace_high) for other in hands.values())
            ]
            ties += len(expected) > 1
            self.assertEqual(find_winners(hands, order, ace_high), expected, hands)
        self.assertGreater(ties, 50)


class GameTests(unittest.TestCase):
    def test_example_1_full_log(self):
        game = Game(["ana", "bo"], cards("5H KD 5S QC 2D 9S"))
        log = game.play()
        self.assertEqual(log, [
            ("start", ("ana", "bo")),
            ("deal", "ana", "5H"),
            ("deal", "bo", "KD"),
            ("deal", "ana", "5S"),
            ("deal", "bo", "QC"),
            ("deal", "ana", "2D"),
            ("deal", "bo", "9S"),
            ("hand", "ana", ("5H", "5S", "2D"), "pair"),
            ("hand", "bo", ("KD", "QC", "9S"), "high_card"),
            ("winner", ("ana",)),
        ])
        self.assertEqual(format_log(log)[0], "Game starts: ana, bo")
        self.assertEqual(format_log(log)[1], "ana receives 5H")
        self.assertEqual(format_log(log)[-2], "bo holds KD QC 9S (high_card)")
        self.assertEqual(format_log(log)[-1], "Winner: ana")

    def test_example_2_flush(self):
        deck = stack("2H 7H 9H", "KD KS 3C")
        self.assertEqual(Game(["ana", "bo"], deck).play()[-1], ("winner", ("bo",)))
        self.assertEqual(Game(["ana", "bo"], deck, PART2_ORDER).play()[-1], ("winner", ("ana",)))

    def test_example_3_discard_rules(self):
        names = ["ana", "bo", "cy", "di"]
        deck = stack("AH 9H 3H", "8D 8S KC", "4S 4H 4D", "AS QD 7C")
        plain = Game(names, deck, PART2_ORDER).play()
        only_pairs = Game(names, deck, PART2_ORDER, discard_unless_pair).play()
        pair_or_better = Game(names, deck, PART2_ORDER, discard_below_pair).play()
        self.assertEqual(plain[-1], ("winner", ("cy",)))
        # The deals and the hands are the same. Only the end of the log differs.
        self.assertEqual(only_pairs[:-4], plain[:-1])
        self.assertEqual(only_pairs[-4:], [
            ("discard", "ana", "flush"),
            ("discard", "cy", "three_of_a_kind"),
            ("discard", "di", "high_card"),
            ("winner", ("bo",)),
        ])
        self.assertEqual(pair_or_better, plain[:-1] + [("discard", "di", "high_card"), ("winner", ("cy",))])
        self.assertIn("di is discarded (high_card)", format_log(pair_or_better))

    def test_example_4_tie(self):
        log = Game(["ana", "bo"], stack("5S 5H 9D", "5D 5C 9S")).play()
        self.assertEqual(log[-1], ("winner", ("ana", "bo")))
        self.assertEqual(format_log(log)[-1], "Tie: ana, bo")

    def test_everyone_discarded(self):
        game = Game(["ana", "bo"], stack("2S 5H 9D", "3D 6C KS"), discard=discard_unless_pair)
        log = game.play()
        self.assertEqual(log[-1], ("winner", ()))
        self.assertEqual(format_log(log)[-1], "No winner")
        self.assertEqual(game.check_result(), [])
        self.assertEqual(game.log, log)

    def test_custom_discard_rule_sees_the_cards(self):
        def drop_kings(category, hand):
            return any(card.rank == 13 for card in hand)

        game = Game(["ana", "bo"], stack("KS KH 9D", "3D 6C 8S"), discard=drop_kings)
        self.assertEqual(game.play()[-1], ("winner", ("bo",)))

    def test_low_ace_reaches_the_game(self):
        deck = stack("AS 5H 3D", "KS 5D 3H")
        self.assertEqual(Game(["ana", "bo"], deck).play()[-1], ("winner", ("ana",)))
        self.assertEqual(Game(["ana", "bo"], deck, ace_high=False).play()[-1], ("winner", ("bo",)))

    def test_step_by_step_interface(self):
        deck = cards("5H KD 5S QC 2D 9S")
        game = Game(["ana", "bo"], deck)
        self.assertEqual(game.log, [("start", ("ana", "bo"))])
        self.assertEqual(game.deal_card(), ("ana", parse_card("5H")))
        self.assertEqual(game.deal_card(), ("bo", parse_card("KD")))
        for _ in range(3):
            game.deal_card()
        with self.assertRaises(RuntimeError):
            game.check_result()
        self.assertEqual(len(game.log), 6)
        game.deal_card()
        with self.assertRaises(RuntimeError):
            game.deal_card()
        self.assertEqual([p.name for p in game.players], ["ana", "bo"])
        self.assertEqual(game.players[0].cards, cards("5H 5S 2D"))
        self.assertEqual(game.check_result(), ["ana"])
        finished = game.log
        self.assertEqual(game.check_result(), ["ana"])
        self.assertEqual(game.play(), finished)
        self.assertEqual(deck, cards("5H KD 5S QC 2D 9S"))

    def test_returned_values_are_copies(self):
        game = Game(["ana", "bo"], cards("5H KD 5S QC 2D 9S"))
        game.play().clear()
        game.log.clear()
        game.check_result().clear()
        self.assertEqual(len(game.log), 10)
        self.assertEqual(game.check_result(), ["ana"])

    def test_failing_rule_leaves_the_log_alone(self):
        def broken(category, hand):
            raise KeyError("broken rule")

        game = Game(["ana", "bo"], cards("5H KD 5S QC 2D 9S"), discard=broken)
        with self.assertRaises(KeyError):
            game.play()
        self.assertEqual(len(game.log), 7)

    def test_player_limits(self):
        names = [f"p{i}" for i in range(18)]
        log = Game(names[:17], shuffled_deck(1)).play()
        dealt = [event[2] for event in log if event[0] == "deal"]
        self.assertEqual((len(dealt), len(set(dealt))), (51, 51))
        with self.assertRaises(ValueError):
            Game(names, shuffled_deck(1))

    def test_bad_setup(self):
        deck = shuffled_deck(2)
        for names in ([], ["ana"], ["ana", "ana"], ["ana", ""], ["ana", "  "], ["ana", 3]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                Game(names, deck)
        with self.assertRaises(ValueError):
            Game(["ana", "bo"], deck[:5])
        with self.assertRaises(ValueError):
            Game(["ana", "bo"], deck, ("pair",))

    def test_unknown_event(self):
        with self.assertRaises(ValueError):
            format_log([("explode",)])


if __name__ == "__main__":
    unittest.main()
