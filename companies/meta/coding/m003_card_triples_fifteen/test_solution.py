"""Tests for m003. They import only from the module named solution."""

import random
import unittest
from itertools import combinations

from solution import (
    Card,
    CardGame,
    best_plan_known_order,
    build_deck,
    count_dead_starts,
    evaluate_strategy,
    find_triple,
    improved_strategy,
    naive_strategy,
    play_game,
    shuffled_decks,
)


def make(*values):
    """Turn plain values into cards. The n-th copy of a value gets suit n."""
    used = {}
    cards = []
    for value in values:
        suit = used.get(value, 0)
        used[value] = suit + 1
        cards.append(Card(value, suit))
    return cards


def all_cards():
    return [Card(value, suit) for value in range(1, 10) for suit in range(4)]


def brute_max_triples(cards):
    """Try every set of three cards, with no shortcut."""
    best = 0
    for trio in combinations(cards, 3):
        if sum(card.value for card in trio) == 15:
            best = max(best, 1 + brute_max_triples([c for c in cards if c not in trio]))
    return best


def brute_known_order(table, stock):
    """Try every legal draw in every round and return the most draws."""
    best = 0
    for trio in combinations(table, 3):
        if sum(card.value for card in trio) == 15:
            left = [c for c in table if c not in trio] + stock[:3]
            best = max(best, 1 + brute_known_order(left, stock[3:]))
    return best


class DrawCards(unittest.TestCase):
    def test_deck_has_36_different_cards(self):
        deck = build_deck()
        self.assertEqual(len(deck), 36)
        self.assertEqual(sorted(deck), all_cards())

    def test_three_fives_score_fifteen(self):
        game = CardGame(make(5, 5, 5, 1), table_size=4)
        game.draw_cards(make(5, 5, 5))
        self.assertEqual(game.score, 15)
        self.assertEqual(game.table, (Card(1, 0),))

    def test_card_still_in_the_deck_is_rejected(self):
        # 9 is in the deck but not on the table. This is the reported failing test.
        game = CardGame(make(1, 5, 2, 9), table_size=3)
        with self.assertRaises(ValueError):
            game.draw_cards(make(1, 5, 9))
        self.assertEqual(game.score, 0)
        self.assertEqual(game.table, tuple(make(1, 5, 2)))
        self.assertEqual(game.undealt, (Card(9, 0),))

    def test_same_value_with_another_suit_is_rejected(self):
        game = CardGame(make(1, 5, 9), table_size=3)
        with self.assertRaises(ValueError):
            game.draw_cards([Card(1, 0), Card(5, 0), Card(9, 3)])

    def test_card_already_taken_is_rejected(self):
        game = CardGame(make(1, 5, 9, 1, 5, 9), table_size=6)
        game.draw_cards(make(1, 5, 9))
        with self.assertRaises(ValueError):
            game.draw_cards(make(1, 5, 9))
        self.assertEqual(game.score, 15)

    def test_one_card_used_three_times_is_rejected(self):
        game = CardGame(make(5, 5, 5), table_size=3)
        with self.assertRaises(ValueError):
            game.draw_cards([Card(5, 0)] * 3)

    def test_wrong_sum_or_count_is_rejected(self):
        game = CardGame(make(1, 5, 8, 2, 4, 9, 6), table_size=7)
        for bad in (make(1, 5, 8), make(9, 6), make(1, 2, 4, 8), []):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                game.draw_cards(bad)
        self.assertEqual(len(game.table), 7)

    def test_three_new_cards_arrive_in_deal_order(self):
        game = CardGame(make(1, 5, 9, 2, 8, 7, 6, 3), table_size=4)
        game.draw_cards(make(1, 5, 9))
        self.assertEqual(game.table, tuple(make(2, 8, 7, 6)))
        self.assertEqual(game.undealt, (Card(3, 0),))

    def test_short_final_deal(self):
        game = CardGame(make(1, 5, 9, 2, 8), table_size=3)
        game.draw_cards(make(1, 5, 9))
        self.assertEqual(game.table, tuple(make(2, 8)))
        self.assertEqual(game.undealt, ())
        self.assertFalse(game.is_perfect())

    def test_undealt_is_sorted(self):
        game = CardGame(make(1, 9, 2, 7, 3), table_size=1)
        self.assertEqual(game.undealt, tuple(make(2, 3, 7, 9)))

    def test_bad_games_are_rejected(self):
        for deck, size in (
            ([], 0), ([], 1), (make(1, 2, 3), 0), (make(1, 2, 3), -1), (make(1, 2, 3), 4),
            (make(1, 2, 3), True), (make(1, 2, 3), 2.0),
            ([Card(5, 0), Card(5, 0)], 1), ([Card(0, 0)], 1), ([Card(10, 0)], 1),
            ([Card(-1, 0)], 1), ([Card(1, 4)], 1), ([Card(1, -1)], 1),
            ([Card(True, 0)], 1), ([Card(1.0, 0)], 1), ([(1, 0)], 1),
        ):
            with self.subTest(deck=deck, size=size), self.assertRaises(ValueError):
                CardGame(deck, size)

    def test_smallest_and_largest_table(self):
        self.assertEqual(len(CardGame(all_cards(), 1).table), 1)
        self.assertEqual(len(CardGame(all_cards(), 36).table), 36)
        self.assertEqual(len(CardGame(all_cards()).table), 16)


class AnyTriple(unittest.TestCase):
    def test_small_cases(self):
        self.assertIsNone(find_triple([]))
        self.assertIsNone(find_triple(make(6, 9)))
        self.assertIsNone(find_triple(make(5, 5)))          # One 5 must not count twice.
        self.assertIsNone(find_triple(make(3, 9)))          # One 3 must not count twice.
        self.assertIsNone(find_triple(make(1, 7)))          # One 7 must not count twice.
        self.assertEqual(sorted(find_triple(make(5, 5, 5))), make(5, 5, 5))
        self.assertEqual(sorted(find_triple(make(9, 1, 5))), make(1, 5, 9))

    def test_bad_cards(self):
        for bad in ([Card(0, 0)], [Card(5, 0)] * 3, [Card(5, 9)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                find_triple(bad)

    def test_random_tables_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(3000):
            cards = rng.sample(all_cards(), rng.randint(0, 12))
            exists = any(sum(c.value for c in t) == 15 for t in combinations(cards, 3))
            for found in (find_triple(cards), naive_strategy(cards, [])):
                self.assertEqual(found is not None, exists)
                if found is not None:
                    self.assertEqual(len(set(found)), 3)
                    self.assertTrue(set(found) <= set(cards))
                    self.assertEqual(sum(c.value for c in found), 15)


class Simulation(unittest.TestCase):
    def test_one_round_game(self):
        game = play_game(make(1, 5, 9), naive_strategy, table_size=3)
        self.assertTrue(game.is_perfect())
        self.assertTrue(game.is_over())
        self.assertEqual(game.score, 15)

    def test_start_without_a_triple_scores_zero(self):
        low = make(*[1, 2, 3, 4] * 4)
        high = make(*[6, 7, 8, 9] * 4)
        for start in (low, high):
            deck = start + [c for c in all_cards() if c not in start]
            for strategy in (naive_strategy, improved_strategy):
                game = play_game(deck, strategy)
                self.assertEqual((game.score, game.is_perfect()), (0, False))
            self.assertEqual(best_plan_known_order(deck), [])

    def test_perfect_game_scores_180_and_table_sizes(self):
        sizes = []

        def spy(table, undealt):
            sizes.append((len(table), len(undealt)))
            return improved_strategy(table, undealt)

        deck = shuffled_decks(1, seed=1)[0]
        game = play_game(deck, spy)
        self.assertEqual((game.score, game.is_perfect()), (180, True))
        self.assertEqual(sizes, [(16, 20), (16, 17), (16, 14), (16, 11), (16, 8), (16, 5),
                                 (16, 2), (15, 0), (12, 0), (9, 0), (6, 0), (3, 0)])

    def test_table_of_15_always_gets_full_deals(self):
        sizes = []

        def spy(table, undealt):
            sizes.append((len(table), len(undealt)))
            return improved_strategy(table, undealt)

        game = play_game(shuffled_decks(1, seed=1)[0], spy, table_size=15)
        self.assertEqual((game.score, game.is_perfect()), (180, True))
        self.assertEqual(sizes, [(15, n) for n in range(21, -1, -3)] + [(n, 0) for n in (12, 9, 6, 3)])

    def test_game_stops_while_the_deck_still_holds_cards(self):
        # After 1 5 9, the table 2 2 2 1 has no triple, and the last 9 and 4 are never dealt.
        game = play_game(make(1, 5, 9, 2, 2, 2, 1, 9, 4), improved_strategy, table_size=4)
        self.assertEqual((game.score, game.is_perfect()), (15, False))
        self.assertEqual(game.undealt, tuple(make(4)) + (Card(9, 1),))

    def test_illegal_strategies_are_rejected(self):
        for bad in (lambda table, undealt: None, lambda table, undealt: tuple(table[:2]),
                    lambda table, undealt: tuple(make(1, 5, 9))):
            with self.assertRaises(ValueError):
                play_game(make(5, 5, 5, 1, 9), bad, table_size=3)

    def test_decks_are_reproducible_and_complete(self):
        first = shuffled_decks(20, seed=7)
        self.assertEqual(first, shuffled_decks(20, seed=7))
        self.assertNotEqual(first, shuffled_decks(20, seed=8))
        self.assertNotEqual(first[0], first[1])
        for deck in first:
            self.assertEqual(sorted(deck), all_cards())

    def test_bad_game_counts(self):
        for bad in (0, -1, 2.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                shuffled_decks(bad, seed=1)

    def test_report_matches_a_manual_count(self):
        report = evaluate_strategy(naive_strategy, 100, seed=4)
        games = [play_game(deck, naive_strategy) for deck in shuffled_decks(100, seed=4)]
        perfect = sum(game.score == 180 for game in games)
        self.assertEqual((report.games, report.perfect_games), (100, perfect))
        self.assertEqual(report.total_score, sum(game.score for game in games))
        self.assertAlmostEqual(report.perfect_rate, perfect / 100)
        self.assertAlmostEqual(report.average_score, report.total_score / 100)


class BetterStrategy(unittest.TestCase):
    def test_full_deck_on_the_table(self):
        self.assertEqual(play_game(all_cards(), improved_strategy, table_size=36).score, 180)

    def test_no_move_and_bad_cards(self):
        self.assertIsNone(improved_strategy([], []))
        self.assertIsNone(improved_strategy(make(1, 2, 3), make(9)))
        with self.assertRaises(ValueError):
            improved_strategy(make(5, 5, 5), make(5))

    def test_is_optimal_once_everything_is_dealt(self):
        rng = random.Random(12)
        for _ in range(250):
            cards = rng.sample(all_cards(), rng.randint(3, 10))
            game = play_game(cards, improved_strategy, table_size=len(cards))
            self.assertEqual(game.score, 15 * brute_max_triples(cards))

    def test_first_draw_that_keeps_the_game_alive(self):
        # Two draws are legal. 2 5 8 ends the game at 15 points and 3 4 8 leads to 45.
        deck = make(8, 5, 4, 3, 2, 1, 7, 9, 6)
        choice = improved_strategy(deck[:6], deck[6:])
        self.assertEqual(sorted(c.value for c in choice), [3, 4, 8])
        self.assertEqual(play_game(deck, improved_strategy, table_size=6).score, 45)
        self.assertEqual(len(best_plan_known_order(deck, 6)), 3)

    def test_result_ignores_the_order_of_undealt_cards(self):
        rng = random.Random(13)
        for deck in shuffled_decks(50, seed=13):
            table, undealt = deck[:16], deck[16:]
            expected = improved_strategy(table, undealt)
            rng.shuffle(undealt)
            self.assertEqual(improved_strategy(table, undealt), expected)

    def test_benchmark_on_2000_games(self):
        for table_size in (16, 15):
            with self.subTest(table_size=table_size):
                better = evaluate_strategy(improved_strategy, 2000, seed=15, table_size=table_size)
                naive = evaluate_strategy(naive_strategy, 2000, seed=15, table_size=table_size)
                self.assertGreaterEqual(better.perfect_rate, 0.999)
                self.assertGreater(better.perfect_rate, naive.perfect_rate)
                self.assertGreater(better.average_score, naive.average_score)


class KnownOrder(unittest.TestCase):
    def check_plan(self, deck, table_size):
        plan = best_plan_known_order(deck, table_size)
        game = CardGame(deck, table_size)
        for draw in plan:
            game.draw_cards(draw)  # This raises when the plan is illegal.
        return game.score

    def test_against_brute_force_on_short_decks(self):
        rng = random.Random(21)
        for _ in range(200):
            deck = rng.sample(all_cards(), rng.randint(1, 13))
            table_size = rng.randint(1, min(8, len(deck)))
            expected = brute_known_order(deck[:table_size], deck[table_size:])
            self.assertEqual(self.check_plan(deck, table_size), 15 * expected)

    def test_never_below_the_other_strategies(self):
        for deck in shuffled_decks(100, seed=22):
            best = self.check_plan(deck, 16)
            self.assertGreaterEqual(best, play_game(deck, improved_strategy).score)
            self.assertGreaterEqual(best, play_game(deck, naive_strategy).score)

    def test_bad_input(self):
        for deck, size in (([], 1), (make(1, 2), 3), ([Card(5, 0)] * 2, 1)):
            with self.subTest(deck=deck), self.assertRaises(ValueError):
                best_plan_known_order(deck, size)


class DeadStarts(unittest.TestCase):
    def test_small_tables_against_brute_force(self):
        for size in range(5):
            expected = sum(
                not any(sum(c.value for c in t) == 15 for t in combinations(hand, 3))
                for hand in combinations(all_cards(), size)
            )
            self.assertEqual(count_dead_starts(size), expected)

    def test_real_table_sizes(self):
        self.assertEqual(count_dead_starts(16), 3886)
        self.assertEqual(count_dead_starts(15), 19792)
        self.assertEqual(count_dead_starts(36), 0)

    def test_bad_sizes(self):
        for bad in (-1, 37, 1.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_dead_starts(bad)


if __name__ == "__main__":
    unittest.main()
