"""Tests for q005. They import only from the module `solution`."""

import random
import unittest
from itertools import combinations_with_replacement

from solution import (
    max_safe_steps_from_text,
    max_safe_steps_grid,
    max_safe_steps_many,
    max_safe_steps_unprotected,
    solution,
)


def brute_force(num_rows, num_cols, row, col, lasers, walls=()):
    """Mark every cell of the board, then walk from the start (1-based)."""
    blocked = set(walls)
    for r in range(1, num_rows + 1):
        for c in range(1, num_cols + 1):
            if any(r == lr or c == lc for lr, lc in lasers):
                blocked.add((r, c))
    best = 0
    for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        steps = 0
        while True:
            r, c = row + dr * (steps + 1), col + dc * (steps + 1)
            if r < 1 or r > num_rows or c < 1 or c > num_cols or (r, c) in blocked:
                break
            steps += 1
        best = max(best, steps)
    return best


class TestSolution(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solution(8, 8, 5, 3, [[1, 6], [2, 8]]), 3)

    def test_own_examples(self):
        self.assertEqual(solution(4, 7, 2, 3, []), 4)
        self.assertEqual(solution(6, 6, 3, 3, [[3, 6]]), 3)
        self.assertEqual(solution(5, 5, 3, 3, [[3, 3]]), 0)
        self.assertEqual(solution(1, 1, 1, 1, []), 0)

    def test_each_direction_can_win_without_lasers(self):
        self.assertEqual(solution(9, 1, 8, 1, []), 7)  # up
        self.assertEqual(solution(9, 1, 2, 1, []), 7)  # down
        self.assertEqual(solution(1, 9, 1, 8, []), 7)  # left
        self.assertEqual(solution(1, 9, 1, 2, []), 7)  # right

    def test_each_direction_can_win_with_a_line(self):
        # The laser blocks the axis across the move and stops the move early.
        self.assertEqual(solution(9, 2, 8, 1, [[2, 2]]), 5)  # up
        self.assertEqual(solution(9, 2, 2, 1, [[8, 2]]), 5)  # down
        self.assertEqual(solution(2, 9, 1, 8, [[2, 2]]), 5)  # left
        self.assertEqual(solution(2, 9, 1, 2, [[2, 8]]), 5)  # right

    def test_adjacent_lines_on_all_sides(self):
        self.assertEqual(solution(5, 5, 3, 3, [[2, 2], [4, 4]]), 0)

    def test_line_on_the_board_edge(self):
        self.assertEqual(solution(5, 5, 3, 3, [[1, 1], [5, 5]]), 1)

    def test_nearest_line_wins_in_any_order(self):
        lasers = [[1, 1], [4, 4], [2, 2]]
        for order in (lasers, lasers[::-1]):
            self.assertEqual(solution(10, 10, 7, 7, order), 3)
        lasers = [[10, 10], [5, 5], [8, 8]]
        for order in (lasers, lasers[::-1]):
            self.assertEqual(solution(10, 10, 1, 1, order), 3)

    def test_unsafe_start_row_blocks_only_horizontal(self):
        self.assertEqual(solution(3, 50, 2, 25, [[2, 1]]), 1)

    def test_unsafe_start_column_blocks_only_vertical(self):
        self.assertEqual(solution(50, 3, 25, 2, [[1, 2]]), 1)

    def test_start_row_and_column_unsafe_from_two_lasers(self):
        self.assertEqual(solution(9, 9, 5, 5, [[5, 9], [9, 5]]), 0)

    def test_covering_laser_gives_no_limit_on_its_own_line(self):
        # A laser on the start row must not move the limits for up and down.
        self.assertEqual(solution(9, 9, 5, 5, [[5, 2]]), 4)
        self.assertEqual(solution(9, 9, 5, 5, [[2, 5]]), 4)
        self.assertEqual(solution(9, 9, 5, 5, [[5, 2], [7, 1], [1, 9]]), 3)

    def test_duplicates_do_not_matter(self):
        self.assertEqual(solution(8, 8, 5, 3, [[1, 6], [1, 6], [2, 8]]), 3)

    def test_huge_board(self):
        n = 10**12
        self.assertEqual(solution(n, n, 1, 1, [[n, n]]), n - 2)

    def test_input_is_not_changed(self):
        lasers = [[1, 6], [2, 8]]
        solution(8, 8, 5, 3, lasers)
        self.assertEqual(lasers, [[1, 6], [2, 8]])

    def test_bad_input(self):
        bad = [
            (0, 5, 1, 1, []), (5, 0, 1, 1, []), (-1, 5, 1, 1, []),
            (5, 5, 0, 1, []), (5, 5, 6, 1, []), (5, 5, 1, 0, []),
            (5, 5, 1, 6, []), (5, 5, -1, 1, []),
            (5, 5, 1, 1, [[0, 1]]), (5, 5, 1, 1, [[6, 1]]),
            (5, 5, 1, 1, [[1, 0]]), (5, 5, 1, 1, [[1, 6]]),
            (5, 5, 1, 1, [[2, 2], [-1, 3]]),
            (5, 5, 1, 1, [[1]]), (5, 5, 1, 1, [[1, 2, 3]]),
        ]
        for args in bad:
            for function in (solution, max_safe_steps_unprotected):
                with self.subTest(args=args, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(*args)

    def test_every_small_board_with_up_to_two_lasers(self):
        for rows in range(1, 5):
            for cols in range(1, 5):
                cells = [(r, c) for r in range(1, rows + 1)
                         for c in range(1, cols + 1)]
                for count in range(3):
                    for lasers in combinations_with_replacement(cells, count):
                        for r, c in cells:
                            self.assertEqual(
                                solution(rows, cols, r, c, lasers),
                                brute_force(rows, cols, r, c, lasers),
                                (rows, cols, r, c, lasers),
                            )

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(1500):
            rows, cols = rng.randint(1, 12), rng.randint(1, 12)
            lasers = [[rng.randint(1, rows), rng.randint(1, cols)]
                      for _ in range(rng.randint(0, 5))]
            r, c = rng.randint(1, rows), rng.randint(1, cols)
            self.assertEqual(solution(rows, cols, r, c, lasers),
                             brute_force(rows, cols, r, c, lasers),
                             (rows, cols, r, c, lasers))


class TestUnprotected(unittest.TestCase):
    def test_safe_start_matches_the_base_problem(self):
        self.assertEqual(max_safe_steps_unprotected(8, 8, 5, 3, [[1, 6], [2, 8]]), 3)

    def test_unsafe_row_or_column_gives_zero(self):
        self.assertEqual(max_safe_steps_unprotected(6, 6, 3, 3, [[3, 6]]), 0)
        self.assertEqual(max_safe_steps_unprotected(6, 6, 3, 3, [[6, 3]]), 0)
        self.assertEqual(max_safe_steps_unprotected(6, 6, 3, 3, [[3, 3]]), 0)

    def test_a_later_bad_laser_is_still_rejected(self):
        with self.assertRaises(ValueError):
            max_safe_steps_unprotected(6, 6, 3, 3, [[3, 6], [7, 1]])

    def test_random(self):
        rng = random.Random(6)
        for _ in range(500):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            lasers = [[rng.randint(1, rows), rng.randint(1, cols)]
                      for _ in range(rng.randint(0, 3))]
            r, c = rng.randint(1, rows), rng.randint(1, cols)
            covered = any(r == lr or c == lc for lr, lc in lasers)
            expected = 0 if covered else brute_force(rows, cols, r, c, lasers)
            self.assertEqual(
                max_safe_steps_unprotected(rows, cols, r, c, lasers), expected)


class TestGrid(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(max_safe_steps_grid([".....", "..S..", "....."]), 2)
        self.assertEqual(
            max_safe_steps_grid([".....", ".S#..", "..L..", "....."]), 1)

    def test_single_cell(self):
        self.assertEqual(max_safe_steps_grid(["S"]), 0)

    def test_wall_stops_the_robot(self):
        self.assertEqual(max_safe_steps_grid(["S..#..."]), 2)
        self.assertEqual(max_safe_steps_grid(["...#..S"]), 2)

    def test_wall_does_not_stop_a_beam(self):
        self.assertEqual(max_safe_steps_grid(["S...", "...#", "...L"]), 2)
        self.assertEqual(max_safe_steps_grid(["S.#L"]), 0)

    def test_protected_start(self):
        self.assertEqual(max_safe_steps_grid(["....", "S..L", "...."]), 1)

    def test_bad_grids(self):
        for grid in ([], [""], ["..."], ["S.S"], ["S.", "."], ["S?"], ["s."],
                     ["S.", "S."]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    max_safe_steps_grid(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1000):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            cells = [rng.choices(".#L", (12, 2, 1), k=cols) for _ in range(rows)]
            r, c = rng.randrange(rows), rng.randrange(cols)
            cells[r][c] = "S"
            grid = ["".join(row) for row in cells]
            found = {"#": [], "L": []}
            for i in range(rows):
                for j in range(cols):
                    if grid[i][j] in found:
                        found[grid[i][j]].append((i + 1, j + 1))
            self.assertEqual(
                max_safe_steps_grid(grid),
                brute_force(rows, cols, r + 1, c + 1, found["L"], found["#"]),
                grid)

    def test_largest_grid(self):
        grid = ["." * 2000 for _ in range(1999)] + ["S" + "." * 1999]
        self.assertEqual(max_safe_steps_grid(grid), 1999)


class TestText(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(max_safe_steps_from_text("3 5\n.....\n..S..\n.....\n"), 2)
        self.assertEqual(
            max_safe_steps_from_text("4 5\n.....\n.S#..\n..L..\n....."), 1)

    def test_spacing_around_the_lines(self):
        self.assertEqual(max_safe_steps_from_text("\n 1  3 \r\nS.. \r\n\n"), 2)

    def test_bad_text(self):
        for text in ("", "3", "0 0", "1 x\nS", "-1 1\nS", "2 1\nS", "1 1\nS\n.",
                     "1 2\nS", "\u0661 1\nS", "1 1\n.", "2 1\nS .", "1\n2\nS.",
                     "1 2 S.", "1 2\nS ", "2 1\nS\n\n.", "1 1 1\nS"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    max_safe_steps_from_text(text)


class TestMany(unittest.TestCase):
    def test_source_board(self):
        self.assertEqual(
            max_safe_steps_many(8, 8, [[1, 6], [2, 8]], [[5, 3], [1, 1], [2, 8]]),
            [3, 0, 0])

    def test_no_starts_and_no_lasers(self):
        self.assertEqual(max_safe_steps_many(3, 3, [], []), [])
        self.assertEqual(max_safe_steps_many(3, 4, [], [[1, 1], [2, 2]]), [3, 2])

    def test_bad_input(self):
        for args in ((0, 3, [], []), (3, 3, [[0, 1]], []), (3, 3, [], [[1, 4]]),
                     (3, 3, [], [[0, 1]])):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    max_safe_steps_many(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(150):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            lasers = [[rng.randint(1, rows), rng.randint(1, cols)]
                      for _ in range(rng.randint(0, 4))]
            starts = [(r, c) for r in range(1, rows + 1) for c in range(1, cols + 1)]
            self.assertEqual(
                max_safe_steps_many(rows, cols, lasers, starts),
                [brute_force(rows, cols, r, c, lasers) for r, c in starts])


if __name__ == "__main__":
    unittest.main()
