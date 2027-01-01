"""Tests for g135. They import only public names from the module solution."""

import random
import unittest

from solution import (COLORS, START, BabylonGame, best_move, can_place, can_win, mover_wins,
                      play_out)


def slow_moves(stacks):
    """Spell out the rule for every ordered pair of positions."""
    found = []
    for source, above in enumerate(stacks):
        for target, below in enumerate(stacks):
            if source == target:
                continue
            if len(above) == len(below):
                found.append((source, target))
            elif above[-1] == below[-1]:
                found.append((source, target))
    return found


def slow_after(stacks, source, target):
    """Return the board after a move, with the full tile sequences."""
    board = []
    for position, stack in enumerate(stacks):
        if position == target:
            board.append(stack + stacks[source])
        elif position != source:
            board.append(stack)
    return tuple(board)


def slow_can_win(stacks):
    """Try every line of play on the real board, and remember nothing."""
    return any(not slow_can_win(slow_after(stacks, *move)) for move in slow_moves(stacks))


def random_board(rng, tiles):
    """Cut random tiles into stacks. The board need not come from a real game."""
    board = []
    while tiles:
        height = rng.randint(1, min(tiles, 3))
        board.append("".join(rng.choices(COLORS, k=height)))
        tiles -= height
    return tuple(board)


class RuleTests(unittest.TestCase):
    def test_either_condition_is_enough(self):
        self.assertTrue(can_place("Y", "Y"))  # same height and same color
        self.assertTrue(can_place("YW", "GB"))  # same height only
        self.assertTrue(can_place("YW", "W"))  # same top color only
        self.assertFalse(can_place("YW", "Y"))  # the bottom color does not count
        self.assertFalse(can_place("YW", "G"))

    def test_start(self):
        game = BabylonGame()
        self.assertEqual(game.stacks, tuple("YYYWWWGGGBBB"))
        self.assertEqual(START, game.stacks)
        self.assertEqual(len(game.legal_moves()), 132)
        self.assertEqual((game.player, game.is_over(), game.winner()), (0, False, None))

    def test_source_opening_move(self):
        game = BabylonGame()
        game.play(0, 1)
        self.assertEqual(game.stacks, ("YY",) + tuple("YWWWGGGBBB"))
        self.assertEqual(sorted(map(len, game.stacks)), [1] * 10 + [2])
        self.assertEqual(game.player, 1)

    def test_new_top_color_comes_from_the_source(self):
        game = BabylonGame(["YW", "G", "GB"])
        game.play(0, 2)
        self.assertEqual(game.stacks, ("G", "GBYW"))
        # The heights are 1 and 4, and the tops are G and W.
        self.assertEqual(game.legal_moves(), [])

    def test_positions_after_a_move(self):
        game = BabylonGame(["Y", "W", "G", "B"])
        game.play(3, 1)  # the source is after the target
        self.assertEqual(game.stacks, ("Y", "WB", "G"))
        game.play(0, 2)  # the source is before the target
        self.assertEqual(game.stacks, ("WB", "GY"))

    def test_legal_moves_by_hand(self):
        game = BabylonGame(["YW", "W", "G", "GGG"])
        self.assertEqual(game.legal_moves(), [(0, 1), (1, 0), (1, 2), (2, 1), (2, 3), (3, 2)])

    def test_end_of_a_game(self):
        game = BabylonGame(["Y", "Y", "W"])
        game.play(0, 1)
        self.assertEqual(game.stacks, ("YY", "W"))
        self.assertTrue(game.is_over())
        self.assertEqual(game.winner(), 0)
        with self.assertRaises(ValueError):
            game.play(0, 1)

    def test_over_before_the_first_move(self):
        for board in (["Y"], ["YY", "W"], ["Y", "WW", "GGG", "BBBB"]):
            with self.subTest(board=board):
                game = BabylonGame(board)
                self.assertTrue(game.is_over())
                self.assertEqual(game.winner(), 1)

    def test_illegal_moves_change_nothing(self):
        game = BabylonGame(["YW", "G", "GB"])
        for move in ((0, 1), (1, 0), (1, 2), (0, 0), (0, 3), (3, 0), (-1, 0), (0, -1),
                     (True, 2), (0, 2.0), ("0", 2), (None, 2)):
            with self.subTest(move=move), self.assertRaises(ValueError):
                game.play(*move)
        self.assertEqual((game.stacks, game.player), (("YW", "G", "GB"), 0))

    def test_bad_boards(self):
        for board in ([], [""], ["Y", ""], ["R"], ["Yw"], [1], [None], [("Y",)]):
            for function in (BabylonGame, can_win, best_move):
                with self.subTest(board=board, function=function), self.assertRaises(ValueError):
                    function(board)

    def test_caller_keeps_its_own_list(self):
        board = ["Y", "Y", "W"]
        game = BabylonGame(board)
        game.play(0, 1)
        self.assertEqual(board, ["Y", "Y", "W"])


class UndoTests(unittest.TestCase):
    def test_undo(self):
        game = BabylonGame(["Y", "Y", "W"])
        game.play(0, 1)
        game.undo()
        self.assertEqual((game.stacks, game.player, game.winner()), (("Y", "Y", "W"), 0, None))
        with self.assertRaises(ValueError):
            game.undo()

    def test_undo_after_a_refused_move(self):
        game = BabylonGame(["Y", "W", "G", "G"])
        game.play(3, 0)  # the board is YG, W, G
        with self.assertRaises(ValueError):
            game.play(1, 0)
        game.undo()
        self.assertEqual((game.stacks, game.player), (("Y", "W", "G", "G"), 0))

    def test_undo_a_whole_random_game(self):
        rng = random.Random(9)
        for _ in range(100):
            game, boards = BabylonGame(), []
            while not game.is_over():
                boards.append(game.stacks)
                game.play(*rng.choice(game.legal_moves()))
            while boards:
                game.undo()
                self.assertEqual(game.stacks, boards.pop())
            self.assertEqual(game.player, 0)


class WholeGameTests(unittest.TestCase):
    def test_random_games_keep_the_rules(self):
        rng = random.Random(135)
        lengths = set()
        for _ in range(300):
            game, board, turns = BabylonGame(), START, 0
            while slow_moves(board):
                self.assertFalse(game.is_over())
                self.assertIsNone(game.winner())
                self.assertEqual(game.player, turns % 2)
                self.assertEqual(game.legal_moves(), slow_moves(board))
                move = rng.choice(game.legal_moves())
                game.play(*move)
                board = slow_after(board, *move)
                turns += 1
                self.assertEqual(game.stacks, board)
                self.assertEqual(sorted("".join(board)), sorted("".join(START)))
            self.assertTrue(game.is_over())
            self.assertEqual(game.winner(), (turns - 1) % 2)
            self.assertEqual(turns, 12 - len(board))
            lengths.add(turns)
        self.assertLessEqual(lengths, {8, 9, 10, 11})
        self.assertGreater(len(lengths), 1)

    def test_over_exactly_when_no_move_is_left(self):
        rng = random.Random(4)
        outcomes = set()
        for _ in range(2000):
            board = random_board(rng, rng.randint(1, 8))
            game = BabylonGame(board)
            self.assertEqual(game.is_over(), not slow_moves(board), board)
            self.assertEqual(game.legal_moves(), slow_moves(board), board)
            outcomes.add(game.is_over())
        self.assertEqual(outcomes, {True, False})

    def test_play_out(self):
        game = play_out(lambda stacks, moves: moves[0], lambda stacks, moves: moves[-1],
                        ["Y", "W", "G", "G"])
        # Player 0 makes WY. Player 1 puts the last G on the other G.
        # Player 0 then joins the two stacks of height 2.
        self.assertEqual(game.stacks, ("GGWY",))
        self.assertEqual(game.winner(), 0)

    def test_play_out_rejects_an_illegal_choice(self):
        with self.assertRaises(ValueError):
            play_out(lambda stacks, moves: (0, 0), lambda stacks, moves: moves[0])


class BestPlayTests(unittest.TestCase):
    def test_small_boards(self):
        for board, winning in ((["Y"], False), (["Y", "W"], True), (["Y", "Y", "W"], True),
                               (["YY", "W"], False), (["Y", "W", "G"], True)):
            with self.subTest(board=board):
                self.assertIs(can_win(board), winning)
        self.assertEqual(best_move(["Y", "Y", "W"]), (0, 1))
        self.assertIsNone(best_move(["YY", "W"]))

    def test_second_player_wins_from_the_start(self):
        self.assertFalse(can_win(START))
        self.assertIsNone(best_move(START))

    def test_perfect_second_player_beats_random_players(self):
        rng = random.Random(12)

        def anyone(stacks, moves):
            return rng.choice(moves)

        def perfect(stacks, moves):
            return best_move(stacks)

        for _ in range(40):
            self.assertEqual(play_out(anyone, perfect).winner(), 1)

    def test_against_full_search(self):
        rng = random.Random(66)
        seen = set()
        for _ in range(400):
            board = random_board(rng, rng.randint(1, 6))
            expected = slow_can_win(board)
            seen.add(expected)
            self.assertIs(can_win(board), expected, board)
            move = best_move(board)
            good = [m for m in slow_moves(board) if not slow_can_win(slow_after(board, *m))]
            self.assertEqual(move, good[0] if good else None, board)
        self.assertEqual(seen, {True, False})

    def test_board_order_and_color_names_do_not_matter(self):
        rng = random.Random(35)
        for _ in range(150):
            board = random_board(rng, rng.randint(2, 9))
            names = str.maketrans(COLORS, "".join(rng.sample(COLORS, 4)))
            other = [stack.translate(names) for stack in rng.sample(board, len(board))]
            self.assertIs(can_win(board), can_win(other), (board, other))

    def test_generic_search_on_another_game(self):
        # Take 1, 2 or 3 coins. The player who cannot move loses at multiples of 4.
        def options(coins):
            return [coins - k for k in (1, 2, 3) if k <= coins]

        for coins in range(60):
            self.assertIs(mover_wins(coins, options), coins % 4 != 0)

    def test_generic_search_on_this_game(self):
        rng = random.Random(7)
        for _ in range(60):
            board = random_board(rng, rng.randint(1, 7))
            after = mover_wins(board, lambda b: [slow_after(b, *m) for m in slow_moves(b)])
            self.assertIs(after, can_win(board), board)

    def test_generic_search_at_the_stated_length(self):
        def options(left):
            return [left - 1] if left else []

        self.assertIs(mover_wins(500, options), False)
        self.assertIs(mover_wins(499, options), True)


if __name__ == "__main__":
    unittest.main()
