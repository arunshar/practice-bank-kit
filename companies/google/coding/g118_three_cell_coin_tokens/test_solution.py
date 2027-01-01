import random
import unittest

from solution import (
    collecting_moves,
    max_coins,
    max_coins_any_step,
    max_coins_with_budget,
)

# (board, answer)
CASES = [
    ("T..C..C..", 2),  # source example
    ("T..T..C", 1),
    ("T..C..T..C", 2),
    ("TC..C", 0),
    ("C..T", 0),
    ("C..T..C", 1),
    ("TT.CC.C", 3),
    ("TTTCCC", 3),
    ("T.C", 0),
    ("T..C", 1),
    ("C..C..C", 0),
    ("T", 0),
    ("...", 0),
    ("", 0),
]


def explore(board, step=3, may_leave=False):
    """Play every game. Entry m is the most coins after at most m moves.

    A move onto a cell with another token is not legal. may_leave lets a token
    move past the end, where it disappears.
    """
    total = board.count("C")
    seen, level, best = {board}, [board], [0]
    while level:
        following = []
        for state in level:
            for i, cell in enumerate(state):
                if cell != "T":
                    continue
                target = i + step
                cells = list(state)
                cells[i] = "."
                if target < len(state):
                    if state[target] == "T":
                        continue
                    cells[target] = "T"
                elif not may_leave:
                    continue
                new = "".join(cells)
                if new not in seen:
                    seen.add(new)
                    following.append(new)
        if following:
            most = max(total - state.count("C") for state in following)
            best.append(max(best[-1], most))
        level = following
    return best


def play(test, board, moves, step=3):
    """Apply the moves, check that each one is legal, and return the coins."""
    cells, coins = list(board), 0
    for start in moves:
        test.assertEqual(cells[start], "T")
        test.assertLess(start + step, len(cells))
        test.assertNotEqual(cells[start + step], "T")
        coins += cells[start + step] == "C"
        cells[start], cells[start + step] = ".", "T"
    return coins


def random_board(rng, longest):
    weights = rng.choice([(4, 2, 4), (2, 2, 5), (2, 3, 3)])
    return "".join(rng.choices(".TC", weights, k=rng.randint(longest // 2, longest)))


class BaseTests(unittest.TestCase):
    def test_cases(self):
        for board, answer in CASES:
            with self.subTest(board=board):
                self.assertEqual(explore(board)[-1], answer)
                self.assertEqual(max_coins(board), answer)

    def test_bad_input(self):
        for board in ("T..X", "t..C", "T C", "T\n"):
            for function in (max_coins, collecting_moves):
                with self.subTest(board=board), self.assertRaises(ValueError):
                    function(board)
            with self.assertRaises(ValueError):
                max_coins_any_step(board, 2)
            with self.assertRaises(ValueError):
                max_coins_with_budget(board, 2)

    def test_tokens_that_wait_behind_other_tokens(self):
        for board, answer, moves in [
            ("T..T..T..C..C", 2, 2),
            ("T..C..T", 1, 1),
            ("T..C..T..C..T", 2, 2),
            ("T..T..C..T", 1, 1),
        ]:
            with self.subTest(board=board):
                self.assertEqual(explore(board)[-1], answer)
                self.assertEqual(max_coins(board), answer)
                self.assertEqual(len(collecting_moves(board)), moves)
                self.assertEqual(play(self, board, collecting_moves(board)), answer)

    def test_all_coins_in_one_lane(self):
        # Only the first of the three tokens can reach any coin.
        board = "TTT...C..C..C"
        self.assertEqual(max_coins(board), 3)
        self.assertEqual(collecting_moves(board), [0, 3, 6, 9])
        self.assertEqual([max_coins_with_budget(board, m) for m in range(6)],
                         [0, 0, 1, 2, 3, 3])

    def test_longest_board(self):
        self.assertEqual(max_coins("TTT" + "C" * 97), 97)
        self.assertEqual(max_coins("T" + "C" * 99), 33)
        self.assertEqual(max_coins("C" * 99 + "T"), 0)

    def test_random_against_every_game(self):
        rng = random.Random(118)
        for _ in range(500):
            board = random_board(rng, 14)
            expected = explore(board)[-1]
            self.assertEqual(max_coins(board), expected, board)
            self.assertEqual(explore(board, may_leave=True)[-1], expected, board)


class AnyStepTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(max_coins_any_step("TCCC", 1), 3)
        self.assertEqual(max_coins_any_step("TCCC", 2), 1)
        self.assertEqual(max_coins_any_step("TCCC", 4), 0)
        self.assertEqual(max_coins_any_step("TC", 10**18), 0)
        for bad in (0, -3, 1.0, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                max_coins_any_step("T..C", bad)

    def test_random_against_every_game(self):
        rng = random.Random(1180)
        for _ in range(300):
            board, step = random_board(rng, 12), rng.randint(1, 5)
            self.assertEqual(
                max_coins_any_step(board, step), explore(board, step)[-1], (board, step)
            )


class MovesTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(collecting_moves("T..C..C.."), [0, 3])
        self.assertEqual(collecting_moves("T..T..C"), [3])
        self.assertEqual(sorted(collecting_moves("T..C..T..C")), [0, 6])
        self.assertEqual(collecting_moves("C..T"), [])
        self.assertEqual(collecting_moves(""), [])

    def test_random_moves_are_legal_and_shortest(self):
        rng = random.Random(5)
        for _ in range(400):
            board = random_board(rng, 14)
            moves, best = collecting_moves(board), explore(board)
            self.assertEqual(play(self, board, moves), best[-1], board)
            self.assertEqual(len(moves), best.index(best[-1]), board)


class BudgetTests(unittest.TestCase):
    def test_small_cases(self):
        board = "T..C..C.."
        self.assertEqual([max_coins_with_budget(board, m) for m in range(4)], [0, 1, 2, 2])
        self.assertEqual(max_coins_with_budget(board, 10**18), 2)
        self.assertEqual(max_coins_with_budget("", 5), 0)
        self.assertEqual(max_coins_with_budget("...", 5), 0)

    def test_nearest_coin_first_is_not_enough(self):
        # Lane 0 has coins after 3 and 4 moves. Lane 1 has one after 2 moves.
        board = "TT.....C.C..C"
        self.assertEqual([max_coins_with_budget(board, m) for m in range(7)],
                         [0, 0, 1, 1, 2, 2, 3])
        self.assertEqual(explore(board), [0, 0, 1, 1, 2, 2, 3, 3])

    def test_one_coin_is_counted_once(self):
        # Lane 0 has a coin after 1 move, and lane 1 has one after 3 moves.
        board = "TT.C......C"
        self.assertEqual([max_coins_with_budget(board, m) for m in range(6)],
                         [0, 1, 1, 1, 2, 2])

    def test_bad_budget(self):
        for bad in (-1, 1.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                max_coins_with_budget("T..C", bad)

    def test_random_against_every_game(self):
        rng = random.Random(6)
        for _ in range(400):
            board = random_board(rng, 14)
            for moves, expected in enumerate(explore(board)):
                self.assertEqual(
                    max_coins_with_budget(board, moves), expected, (board, moves)
                )


if __name__ == "__main__":
    unittest.main()
