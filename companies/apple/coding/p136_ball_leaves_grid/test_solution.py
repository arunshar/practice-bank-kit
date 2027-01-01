"""Tests for p136. Run with: practicebank test p136 --target solution"""

import itertools
import random
import unittest

from solution import (
    MOD,
    count_exit_paths,
    count_exit_paths_everywhere,
    count_exit_paths_huge_limit,
    count_exit_paths_with_walls,
)

EXAMPLES = [
    ((2, 2, 2, 0, 0), 6),
    ((1, 3, 3, 0, 1), 12),
    ((1, 1, 5, 0, 0), 4),
    ((3, 3, 1, 1, 1), 0),
    ((3, 3, 2, 1, 1), 4),
    ((4, 4, 0, 0, 0), 0),
]


def brute_force(m, n, max_move, row, column, walls=()):
    """Follow every sequence of exactly max_move directions, and collect the exits.

    Two sequences that leave at the same point of the same prefix are one path.
    """
    exits = set()
    for moves in itertools.product("UDLR", repeat=max_move):
        r, c = row, column
        for used, move in enumerate(moves, 1):
            r += {"U": -1, "D": 1}.get(move, 0)
            c += {"L": -1, "R": 1}.get(move, 0)
            if not (0 <= r < m and 0 <= c < n):
                exits.add(moves[:used])
                break
            if (r, c) in walls:
                break
    return len(exits)


def exact_table(m, n, max_move, row, column):
    """The exact number of paths with no modulus, one exit cell at a time."""
    layer, total = {(row, column): 1}, 0
    for _ in range(max_move):
        new = {}
        for (r, c), count in layer.items():
            total += count * ((r == 0) + (r == m - 1) + (c == 0) + (c == n - 1))
            for cell in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if 0 <= cell[0] < m and 0 <= cell[1] < n:
                    new[cell] = new.get(cell, 0) + count
        layer = new
    return total


def small_cases():
    for m, n in [(1, 1), (1, 2), (2, 1), (1, 4), (3, 1), (2, 2), (2, 3), (3, 3), (4, 3)]:
        for row in range(m):
            for column in range(n):
                for max_move in range(6):
                    yield m, n, max_move, row, column


class BaseTest(unittest.TestCase):
    def test_examples(self):
        for arguments, expected in EXAMPLES:
            with self.subTest(arguments=arguments):
                self.assertEqual(count_exit_paths(*arguments), expected)

    def test_small_grids_against_every_move_sequence(self):
        rng = random.Random(136)
        for case in rng.sample(list(small_cases()), 130):
            with self.subTest(case=case):
                self.assertEqual(count_exit_paths(*case), brute_force(*case))

    def test_small_grids_against_exact_table(self):
        for case in small_cases():
            self.assertEqual(count_exit_paths(*case), exact_table(*case), case)

    def test_rows_and_columns_are_not_mixed_up(self):
        self.assertEqual(count_exit_paths(1, 3, 1, 0, 0), 3)
        self.assertEqual(count_exit_paths(3, 1, 1, 0, 0), 3)
        self.assertEqual(count_exit_paths(1, 3, 1, 0, 2), 3)

    def test_results_above_the_modulus(self):
        for case in [(3, 3, 30, 1, 1), (5, 4, 50, 2, 3), (2, 3, 50, 0, 1)]:
            exact = exact_table(*case)
            with self.subTest(case=case):
                self.assertGreater(exact, MOD)
                self.assertEqual(count_exit_paths(*case), exact % MOD)

    def test_largest_allowed_input(self):
        case = (50, 50, 50, 25, 25)
        self.assertEqual(count_exit_paths(*case), exact_table(*case) % MOD)
        self.assertEqual(count_exit_paths(50, 50, 24, 25, 25), 0)
        self.assertEqual(count_exit_paths(50, 50, 25, 25, 25), 2)

    def test_bad_arguments(self):
        bad = [(0, 1, 1, 0, 0), (1, 0, 1, 0, 0), (1, 1, -1, 0, 0), (2, 2, 1, 2, 0),
               (2, 2, 1, 0, 2), (2, 2, 1, -1, 0), (2, 2, 1, 0, -1), (2.0, 2, 1, 0, 0),
               (2, 2, True, 0, 0), (2, 2, 1, None, 0)]
        for arguments in bad:
            for function in (count_exit_paths, count_exit_paths_huge_limit):
                with self.subTest(arguments=arguments, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(*arguments)


class EverywhereTest(unittest.TestCase):
    def test_known_table(self):
        self.assertEqual(count_exit_paths_everywhere(2, 2, 2), [[6, 6], [6, 6]])
        self.assertEqual(count_exit_paths_everywhere(1, 3, 1), [[3, 2, 3]])
        self.assertEqual(count_exit_paths_everywhere(2, 3, 0), [[0] * 3, [0] * 3])

    def test_matches_exact_table_for_each_cell(self):
        for m, n, max_move in [(1, 1, 4), (3, 5, 7), (4, 2, 40), (6, 6, 12)]:
            expected = [[exact_table(m, n, max_move, r, c) % MOD for c in range(n)]
                        for r in range(m)]
            with self.subTest(m=m, n=n, max_move=max_move):
                self.assertEqual(count_exit_paths_everywhere(m, n, max_move), expected)

    def test_bad_arguments(self):
        for arguments in [(0, 1, 1), (1, 0, 1), (1, 1, -1), (1, True, 1)]:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                count_exit_paths_everywhere(*arguments)


class WallsTest(unittest.TestCase):
    def test_no_walls_matches_base(self):
        for m, n, max_move, row, column in small_cases():
            self.assertEqual(
                count_exit_paths_with_walls(["." * n] * m, max_move, row, column),
                count_exit_paths(m, n, max_move, row, column))

    def test_closed_room_and_one_door(self):
        self.assertEqual(count_exit_paths_with_walls(["###", "#.#", "###"], 50, 1, 1), 0)
        self.assertEqual(count_exit_paths_with_walls(["#.#", "#.#", "###"], 2, 1, 1), 1)
        self.assertEqual(count_exit_paths_with_walls(["#.#", "#.#", "###"], 1, 1, 1), 0)

    def test_random_against_every_move_sequence(self):
        rng = random.Random(576)
        for _ in range(80):
            m, n = rng.randint(1, 4), rng.randint(1, 4)
            row, column = rng.randrange(m), rng.randrange(n)
            walls = {(r, c) for r in range(m) for c in range(n)
                     if rng.random() < 0.3 and (r, c) != (row, column)}
            grid = ["".join("#" if (r, c) in walls else "." for c in range(n))
                    for r in range(m)]
            max_move = rng.randint(0, 5)
            self.assertEqual(
                count_exit_paths_with_walls(grid, max_move, row, column),
                brute_force(m, n, max_move, row, column, walls), (grid, max_move))

    def test_results_above_the_modulus(self):
        self.assertEqual(count_exit_paths_with_walls(["....."] * 5, 50, 2, 3),
                         exact_table(5, 5, 50, 2, 3) % MOD)

    def test_bad_grids(self):
        bad = [([], 1, 0, 0), ([""], 1, 0, 0), (["..", "."], 1, 0, 0),
               (["x."], 1, 0, 1), (["#."], 1, 0, 0), ([".."], 1, 0, 2),
               ([".."], -1, 0, 0)]
        for arguments in bad:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                count_exit_paths_with_walls(*arguments)


class HugeLimitTest(unittest.TestCase):
    def test_examples(self):
        for arguments, expected in EXAMPLES:
            with self.subTest(arguments=arguments):
                self.assertEqual(count_exit_paths_huge_limit(*arguments), expected)

    def test_matches_base_for_many_limits(self):
        for m, n, row, column in [(1, 2, 0, 1), (2, 3, 1, 0), (3, 3, 1, 1)]:
            for max_move in [*range(0, 18), 31, 32, 33, 100]:
                self.assertEqual(
                    count_exit_paths_huge_limit(m, n, max_move, row, column),
                    count_exit_paths(m, n, max_move, row, column))

    def test_closed_form_on_two_cells(self):
        # Each move stays inside in 1 way and leaves in 3 ways, so k moves give 3k.
        self.assertEqual(count_exit_paths_huge_limit(1, 2, 10**18, 0, 0),
                         3 * 10**18 % MOD)

    def test_closed_form_on_a_square_of_four(self):
        # Each move has 2 ways to stay and 2 ways to leave, so k moves give
        # 2 + 4 + ... + 2**k, which is 2**(k + 1) - 2.
        k = 10**18
        self.assertEqual(count_exit_paths_huge_limit(2, 2, k, 1, 0),
                         (pow(2, k + 1, MOD) - 2) % MOD)

    def test_sixteen_cells(self):
        self.assertEqual(count_exit_paths_huge_limit(4, 4, 200, 1, 2),
                         count_exit_paths(4, 4, 200, 1, 2))

class AdversarialTest(unittest.TestCase):
    def test_modulus_has_the_value_of_the_question(self):
        # The other tests import MOD, so a wrong constant would pass them.
        self.assertEqual(count_exit_paths(50, 50, 50, 25, 25), 276775132)
        self.assertEqual(count_exit_paths(2, 2, 40, 0, 0), (2**41 - 2) % 1_000_000_007)
        self.assertEqual(count_exit_paths_everywhere(2, 2, 40),
                         [[(2**41 - 2) % 1_000_000_007] * 2] * 2)

    def test_exchanging_rows_and_columns_changes_nothing(self):
        rng = random.Random(1360)
        for _ in range(300):
            m, n = rng.randint(1, 7), rng.randint(1, 7)
            row, column, max_move = rng.randrange(m), rng.randrange(n), rng.randint(0, 20)
            grid = [["#" if rng.random() < 0.3 else "." for _ in range(n)] for _ in range(m)]
            grid[row][column] = "."
            turned = ["".join(line) for line in zip(*grid)]
            rows = ["".join(line) for line in grid]
            self.assertEqual(
                count_exit_paths_with_walls(rows, max_move, row, column),
                count_exit_paths_with_walls(turned, max_move, column, row))
            self.assertEqual(count_exit_paths(m, n, max_move, row, column),
                             count_exit_paths(n, m, max_move, column, row))


if __name__ == "__main__":
    unittest.main()
