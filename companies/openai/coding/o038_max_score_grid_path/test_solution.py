"""Tests for o038. Run with: practicebank test o038 --target solution"""

import random
import unittest

from solution import (
    MOD,
    best_path,
    best_score,
    best_score_exact_jumps,
    best_score_neighbor_bonus,
    count_best_paths,
    first_best_path,
)

# The board of the source, with p = 1 and K = 1.
SOURCE_BOARD = [[1, 2, 3, 4], [5, 6, 1, 2], [7, 8, 9, 1], [3, 2, 5, 6]]

EXAMPLE = [
    [1, 2, 3],
    [-5, -9, -4],
    [6, 0, 7],
    [-1, -8, -2],
    [4, 5, 9],
]
WIDE = (-1, 0, 1)


def all_paths(rows, cols, p, jump_offsets=(0,)):
    """Every legal path as (cells, number of jumps), with no jump budget."""
    finished = []
    stack = [([(0, p)], 0)]
    while stack:
        cells, jumps = stack.pop()
        r, c = cells[-1]
        if r == rows - 1:
            finished.append((cells, jumps))
            continue
        for d in (-1, 0, 1):
            if 0 <= c + d < cols:
                stack.append((cells + [(r + 1, c + d)], jumps))
        if r + 2 <= rows - 1:
            for d in jump_offsets:
                if 0 <= c + d < cols:
                    stack.append((cells + [(r + 2, c + d)], jumps + 1))
    return finished


def score_of(board, cells, X=0, Y=0, jump_earns_bonus=True):
    """Score a finished path from its list of visited values."""
    values = [board[r][c] for r, c in cells]
    linked = [jump_earns_bonus or b[0] - a[0] == 1 for a, b in zip(cells, cells[1:])]
    total = sum(values)
    for i in range(len(values) - 1):
        if linked[i] and values[i] == values[i + 1]:
            total += X
    for i in range(len(values) - 2):
        if linked[i] and linked[i + 1] and values[i] < values[i + 1] < values[i + 2]:
            total += Y
    return total


def neighbor_score(board, cells, bonus):
    total = 0
    for r, c in cells:
        total += board[r][c]
        for other_r in range(len(board)):
            for other_c in range(len(board[0])):
                touching = abs(other_r - r) + abs(other_c - c) == 1
                if touching and board[other_r][other_c] == board[r][c]:
                    total += bonus
    return total


class SourceExample(unittest.TestCase):
    def test_both_listed_paths_are_legal(self):
        legal = dict((tuple(cells), jumps) for cells, jumps in all_paths(4, 4, 1))
        self.assertEqual(legal[((0, 1), (1, 1), (2, 2), (3, 3))], 0)
        self.assertEqual(legal[((0, 1), (2, 1), (3, 2))], 1)

    def test_results(self):
        self.assertEqual(best_score(SOURCE_BOARD, 1, 1), 23)
        self.assertEqual(best_path(SOURCE_BOARD, 1, 1), [(0, 1), (1, 1), (2, 2), (3, 3)])
        self.assertEqual(count_best_paths(SOURCE_BOARD, 1, 1), 1)

    def test_rising_bonus(self):
        # The best path visits 2, 6, 9, 6 and holds one rising triple.
        self.assertEqual(best_score(SOURCE_BOARD, 1, 1, 0, 10), 33)

    def test_equal_bonus(self):
        # Now the pair of ones in the middle of 2, 1, 1, 6 is worth more.
        self.assertEqual(best_score(SOURCE_BOARD, 1, 1, 20, 10), 33)
        self.assertEqual(best_score(SOURCE_BOARD, 1, 1, 30, 10), 40)
        self.assertEqual(best_path(SOURCE_BOARD, 1, 1, 30, 10), [(0, 1), (1, 2), (2, 3), (3, 3)])

    def test_jump_from_row_n_minus_3_to_the_last_row(self):
        self.assertEqual(best_path([[0], [0], [-5], [0]], 0, 1), [(0, 0), (1, 0), (3, 0)])


class BaseProblem(unittest.TestCase):
    def test_example_2(self):
        self.assertEqual([best_score(EXAMPLE, 1, k) for k in (0, 1, 2)], [12, 14, 14])

    def test_example_3_single_row(self):
        board = [[4, -7, 6]]
        for X, Y in ((0, 0), (5, 5)):
            self.assertEqual(best_score(board, 1, 3, X, Y), -7)
            self.assertEqual(best_path(board, 1, 3, X, Y), [(0, 1)])
            self.assertEqual(count_best_paths(board, 1, 3, X, Y), 1)

    def test_example_4_jump_cannot_leave_the_board(self):
        self.assertEqual(best_score([[1], [-5]], 0, 1), -4)

    def test_jump_skips_the_middle_cell(self):
        self.assertEqual(best_score([[1], [-5], [2]], 0, 0), -2)
        self.assertEqual(best_score([[1], [-5], [2]], 0, 1), 3)

    def test_jump_budget_is_respected(self):
        column = [[0], [-1], [0], [-10], [0], [-100], [0]]
        self.assertEqual([best_score(column, 0, k) for k in range(5)], [-111, -11, -1, 0, 0])

    def test_a_second_jump_can_gain_more_than_the_first(self):
        # The gain per jump is not monotone, so a fixed price per jump fails here.
        board = [[-1, 1], [-2, -1], [1, 3], [-2, -3], [3, 1]]
        self.assertEqual([best_score(board, 0, k) for k in (0, 1, 2)], [2, 2, 3])

    def test_no_wrap_around(self):
        # Column 2 is not a neighbor of column 0.
        self.assertEqual(best_score([[0, 0, 0], [1, 2, 99]], 0, 0), 2)
        self.assertEqual(best_score([[0, 0, 0], [99, 2, 1]], 2, 0), 2)

    def test_all_negative(self):
        self.assertEqual(best_score([[-3, -1], [-4, -2]], 0, 0), -5)

    def test_huge_budget_and_deep_board(self):
        column = [[1 if r % 2 == 0 else -1] for r in range(3001)]
        self.assertEqual(best_score([[0]] * 5, 0, 10**12), 0)
        self.assertEqual(best_score(column, 0, 0), 1)
        self.assertEqual(best_score(column, 0, 3), 4)
        self.assertEqual(len(best_path(column, 0, 3)), 2998)

    def test_board_is_not_changed(self):
        board = [row[:] for row in EXAMPLE]
        best_score(board, 1, 1, 5, 5)
        best_path(board, 1, 1, 5, 5)
        best_score_neighbor_bonus(board, 1, 1, 5)
        self.assertEqual(board, EXAMPLE)

    def test_parameter_names(self):
        self.assertEqual(best_score(board=[[1], [1], [2], [3]], p=0, K=0, X=10, Y=100), 117)


class PathAndCount(unittest.TestCase):
    def test_path_example(self):
        self.assertEqual(best_path(EXAMPLE, 1, 1), [(0, 1), (1, 2), (2, 2), (4, 2)])

    def test_first_path_tie_rule(self):
        zeros = [[0, 0, 0]] * 3
        # A step comes before a jump, and left comes before right.
        self.assertEqual(first_best_path(zeros, 1, 1), [(0, 1), (1, 0), (2, 0)])
        # The order in which the offsets are listed has no effect.
        gap = [[0, 0, 0], [-9, -9, -9], [0, 0, 0]]
        self.assertEqual(first_best_path(gap, 1, 1, 0, 0, (1, 0, -1)), [(0, 1), (2, 0)])

    def test_count_example(self):
        zeros = [[0, 0]] * 3
        self.assertEqual(count_best_paths(zeros, 0, 0), 4)
        self.assertEqual(count_best_paths(zeros, 0, 1), 5)

    def test_unused_jumps_do_not_duplicate_paths(self):
        self.assertEqual(count_best_paths([[1]] * 5, 0, 0), 1)
        # Without a bonus, skipping a cell of value 1 always loses.
        self.assertEqual(count_best_paths([[1]] * 5, 0, 2), 1)

    def test_count_uses_the_modulus(self):
        self.assertEqual(MOD, 10**9 + 7)
        self.assertEqual(count_best_paths([[0, 0]] * 41, 0, 0), 2**40 % (10**9 + 7))

    def test_scores_are_not_reduced(self):
        self.assertEqual(best_score([[10**12], [10**12]], 0, 0), 2 * 10**12)
        # These two scores are equal only modulo MOD.
        self.assertEqual(count_best_paths([[0, 0], [5, 5 + MOD]], 0, 0), 1)


class Bonuses(unittest.TestCase):
    def test_equal_pair_example(self):
        board = [[1, 0], [5, 1], [0, 1]]
        self.assertEqual(best_score(board, 0, 0), 7)
        self.assertEqual(best_score(board, 0, 0, 10), 23)
        self.assertEqual(best_path(board, 0, 0, 10), [(0, 0), (1, 1), (2, 1)])

    def test_each_pair_and_each_triple_counts(self):
        self.assertEqual(best_score([[2], [2], [2]], 0, 0, 10, 100), 26)
        self.assertEqual(best_score([[1], [2], [3], [4]], 0, 0, 10, 100), 210)

    def test_rising_must_be_strict_and_needs_three_cells(self):
        self.assertEqual(best_score([[1], [2], [2]], 0, 0, 0, 100), 5)
        self.assertEqual(best_score([[1], [1], [2]], 0, 0, 0, 100), 4)
        self.assertEqual(best_score([[1], [2]], 0, 0, 0, 100), 3)
        self.assertEqual(best_score([[3], [2], [1]], 0, 0, 0, 100), 6)
        self.assertEqual(best_score([[1], [1], [2], [3]], 0, 0, 10, 100), 117)

    def test_a_jump_links_its_two_cells(self):
        self.assertEqual(best_score([[1], [-5], [1]], 0, 1, 3), 5)
        self.assertEqual(best_score([[1], [-5], [2], [3]], 0, 1, 0, 100), 106)
        self.assertEqual(best_score([[1], [2], [-5], [3]], 0, 1, 0, 100), 106)
        self.assertEqual(best_score([[1], [-5], [2], [-5], [3]], 0, 2, 0, 100), 106)

    def test_steps_only_variant(self):
        def score(column, K, X, Y):
            return best_score([[v] for v in column], 0, K, X, Y, jump_earns_bonus=False)

        self.assertEqual(score([1, -5, 1], 1, 3, 0), 2)
        self.assertEqual(score([1, -200, 2, 3], 1, 0, 100), 6)
        self.assertEqual(score([1, 2, -200, 3], 1, 0, 100), 6)
        # After the jump, a new triple starts from nothing.
        self.assertEqual(score([1, -200, 2, 3, 4], 1, 0, 100), 110)

    def test_the_bonus_can_make_a_worse_start_better(self):
        # Without Y the path takes 5. With Y it climbs 1, 2, 3.
        board = [[1, 0], [5, 2], [0, 3]]
        self.assertEqual(best_path(board, 0, 0), [(0, 0), (1, 0), (2, 1)])
        self.assertEqual(best_path(board, 0, 0, 0, 4), [(0, 0), (1, 1), (2, 1)])

    def test_the_last_move_matters_and_not_only_the_cell(self):
        # Both middle cells lead to the 5, but only one of them is a rise.
        board = [[3, 3], [4, 3], [5, 0]]
        self.assertEqual(best_path(board, 0, 0, 0, 10), [(0, 0), (1, 0), (2, 0)])
        self.assertEqual(best_path(board, 0, 0, 20, 10), [(0, 0), (1, 1), (2, 0)])

    def test_same_cell_reached_by_a_step_and_by_a_jump(self):
        # The step path arrives at 20 with the larger sum, but only the jump path
        # arrives by a rise and can earn Y on the last move.
        column = [[10], [30], [20], [25]]
        self.assertEqual(best_score(column, 0, 1, 0, 20), 85)
        self.assertEqual(best_score(column, 0, 1, 0, 40), 95)
        self.assertEqual(best_path(column, 0, 1, 0, 40), [(0, 0), (2, 0), (3, 0)])
        self.assertEqual(count_best_paths(column, 0, 1, 0, 30), 2)

    def test_count_with_bonuses(self):
        # The paths 1, 1, 0 and 1, 2, 0 tie when X is 1. Each has two end cells.
        board = [[1, 0], [1, 2], [0, 0]]
        self.assertEqual([count_best_paths(board, 0, 0, X) for X in (0, 1, 2)], [2, 4, 2])
        self.assertEqual([best_score(board, 0, 0, X) for X in (0, 1, 2)], [3, 3, 4])

    def test_negative_bonuses(self):
        self.assertEqual(best_score([[1, 0], [1, 0]], 0, 0, -10), 1)
        self.assertEqual(best_score([[1, 0], [2, 1], [3, 3]], 0, 0, 0, -10), 5)


class Variants(unittest.TestCase):
    def test_wider_jumps(self):
        self.assertEqual(best_score(EXAMPLE, 1, 1, jump_offsets=WIDE), 16)
        self.assertEqual(best_score(EXAMPLE, 1, 2, jump_offsets=WIDE), 18)

    def test_empty_offsets_mean_no_jump(self):
        self.assertEqual(best_score(EXAMPLE, 1, 2, jump_offsets=()), 12)

    def test_exact_jumps(self):
        results = [best_score_exact_jumps(EXAMPLE, 1, k) for k in range(4)]
        self.assertEqual(results, [12, 14, 7, None])
        self.assertEqual(best_score_exact_jumps([[3]], 0, 0), 3)
        self.assertIsNone(best_score_exact_jumps([[3], [4]], 0, 1))

    def test_exact_jumps_with_scores_that_look_like_marks(self):
        # Real scores of 0 and -1 must not be taken for "no path".
        self.assertEqual(best_score_exact_jumps([[0], [9], [0]], 0, 1), 0)
        self.assertEqual(best_score_exact_jumps([[-1], [9], [0]], 0, 1), -1)
        self.assertEqual(best_score_exact_jumps([[0], [9], [0], [9], [0]], 0, 2), 0)
        self.assertIsNone(best_score_exact_jumps([[0], [9], [0], [9]], 0, 2))

    def test_jump_offsets_outside_the_board_are_ignored(self):
        board = [[0, 0], [-9, -9], [5, 7]]
        self.assertEqual(best_score(board, 0, 1, 0, 0, (-1, 5)), -2)
        self.assertEqual(best_score(board, 0, 1, 0, 0, (-1, 1)), 7)
        self.assertEqual(best_path(board, 0, 1, 0, 0, (5, 1)), [(0, 0), (2, 1)])

    def test_neighbor_bonus(self):
        self.assertEqual(best_score_neighbor_bonus([[2, 2], [2, 0]], 0, 0, 1), 7)
        self.assertEqual(best_score([[2, 2], [2, 0]], 0, 0, 1), 5)


class InvalidInput(unittest.TestCase):
    def calls(self, board, p, K):
        return [
            lambda: best_score(board, p, K),
            lambda: best_path(board, p, K),
            lambda: first_best_path(board, p, K),
            lambda: count_best_paths(board, p, K),
            lambda: best_score_exact_jumps(board, p, K),
            lambda: best_score_neighbor_bonus(board, p, K, 1),
        ]

    def test_bad_board_column_or_budget(self):
        cases = [
            ([], 0, 0),
            ([[]], 0, 0),
            ([[1, 2], [3]], 0, 0),
            ([[1, 2.5]], 0, 0),
            ([[1, True]], 0, 0),
            ([[1, 2]], -1, 0),
            ([[1, 2]], 2, 0),
            ([[1, 2]], "0", 0),
            ([[1, 2]], 0, -1),
            ([[1, 2]], 0, 1.0),
        ]
        for case in cases:
            for number, call in enumerate(self.calls(*case)):
                with self.subTest(case=case, function=number):
                    self.assertRaises(ValueError, call)

    def test_bad_bonus_or_offsets(self):
        for function in (best_score, best_path, first_best_path, count_best_paths):
            with self.subTest(function=function.__name__):
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0.5)
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0, True)
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0, 0, (0, 0))
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0, 0, (0.5,))
        self.assertRaises(ValueError, best_score_neighbor_bonus, [[1]], 0, 0, None)


class AgainstBruteForce(unittest.TestCase):
    def test_random_boards(self):
        rng = random.Random(38)
        for _ in range(900):
            rows, cols = rng.randint(1, 6), rng.randint(1, 4)
            spread = rng.choice((1, 2, 9))  # A small spread makes many ties.
            board = [
                [rng.randint(-spread, spread) for _ in range(cols)] for _ in range(rows)
            ]
            p = rng.randrange(cols)
            K = rng.randint(0, 4)
            X, Y = rng.choice((0, 0, 1, 3, -2)), rng.choice((0, 0, 1, 4, -3))
            offsets = rng.choice(((0,), (0,), WIDE, (1, -2), ()))
            earns = rng.random() < 0.7
            args = (board, p, K, X, Y, offsets, earns)
            with self.subTest(args=args):
                legal = [
                    cells for cells, jumps in all_paths(rows, cols, p, offsets) if jumps <= K
                ]
                scores = [score_of(board, cells, X, Y, earns) for cells in legal]
                top = max(scores)
                best = [cells for cells, score in zip(legal, scores) if score == top]
                self.assertEqual(best_score(*args), top)
                self.assertIn(best_path(*args), best)
                self.assertEqual(first_best_path(*args), min(best))
                self.assertEqual(count_best_paths(*args), len(best))

                straight = all_paths(rows, cols, p)
                exact = [score_of(board, cells) for cells, jumps in straight if jumps == K]
                self.assertEqual(
                    best_score_exact_jumps(board, p, K), max(exact, default=None)
                )
                self.assertEqual(
                    best_score_neighbor_bonus(board, p, K, X),
                    max(neighbor_score(board, cells, X) for cells, j in straight if j <= K),
                )


if __name__ == "__main__":
    unittest.main()
