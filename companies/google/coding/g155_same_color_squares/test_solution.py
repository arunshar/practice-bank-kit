import random
import unittest

from solution import (
    count_same_color_rectangles,
    count_same_color_squares,
    counts_by_side,
    largest_same_color_square,
)


def one_color(grid, top, left, height, width):
    """Check every cell of one block directly."""
    color = grid[top][left]
    return all(grid[r][c] == color for r in range(top, top + height) for c in range(left, left + width))


def brute_by_side(grid):
    """Try every position and every side."""
    rows, cols = len(grid), len(grid[0]) if grid else 0
    counts = []
    for side in range(1, min(rows, cols) + 1):
        found = sum(
            one_color(grid, top, left, side, side)
            for top in range(rows - side + 1)
            for left in range(cols - side + 1)
        )
        if not found:
            break
        counts.append(found)
    return counts


def brute_rectangles(grid):
    """Try every position, every height and every width."""
    rows, cols = len(grid), len(grid[0]) if grid else 0
    return sum(
        one_color(grid, top, left, height, width)
        for top in range(rows)
        for left in range(cols)
        for height in range(1, rows - top + 1)
        for width in range(1, cols - left + 1)
    )


def random_grid(rng, longest):
    """Return a small grid. Most cells share one color, so large blocks are common."""
    rows, cols = rng.randint(1, longest), rng.randint(1, longest)
    colors = "RGB"[: rng.randint(1, 3)]
    noise = rng.choice([0.05, 0.2, 1.0])
    return ["".join(rng.choice(colors) if rng.random() < noise else "R" for _ in range(cols)) for _ in range(rows)]


class SquareTests(unittest.TestCase):
    def check(self, grid, by_side):
        with self.subTest(grid=grid):
            self.assertEqual(count_same_color_squares(grid), sum(by_side))
            self.assertEqual(largest_same_color_square(grid), len(by_side))
            self.assertEqual(counts_by_side(grid), by_side)

    def test_question_examples(self):
        self.check(["RRB", "RRB", "BBB"], [9, 1])
        self.check(["GGG", "GGG", "GGG"], [9, 4, 1])
        self.check(["RB", "BR"], [4])
        self.check(["BR", "RR"], [4])
        self.check(["AAAA"], [4])

    def test_empty_and_thin_grids(self):
        self.check([], [])
        self.check([[]], [])
        self.check([[], []], [])
        self.check(["R"], [1])
        self.check(["R", "R", "R"], [3])

    def test_one_odd_cell_in_each_corner_of_a_block(self):
        for grid in (["BR", "RR"], ["RB", "RR"], ["RR", "BR"], ["RR", "RB"]):
            self.check(grid, [4])

    def test_block_next_to_another_color(self):
        # The corner cell differs from a large block that touches it.
        self.check(["RRR", "RRR", "RRB"], [9, 3])
        self.check(["BRR", "RRR", "RRR"], [9, 3])
        # Two blocks of different colors do not join.
        self.check(["RRBB", "RRBB"], [8, 2])

    def test_squares_on_every_border(self):
        self.check(["RRGG", "RRGG", "BBYY", "BBYY"], [16, 4])

    def test_colors_may_be_integers_with_zero(self):
        self.check([[0, 0, 7], [0, 0, 7]], [6, 1])

    def test_rows_may_arrive_one_at_a_time(self):
        grid = ["RRRB", "RRRB", "RRRB"]
        self.assertEqual(count_same_color_squares(iter(grid)), 17)
        self.assertEqual(largest_same_color_square(iter(grid)), 3)
        self.assertEqual(counts_by_side(iter(grid)), [12, 4, 1])
        self.assertEqual(count_same_color_rectangles(iter(grid)), 42)

    def test_uneven_rows(self):
        calls = (
            count_same_color_squares,
            largest_same_color_square,
            counts_by_side,
            count_same_color_rectangles,
        )
        for call in calls:
            for grid in (["RR", "R"], ["R", "RR"], ["", "R"]):
                with self.subTest(call=call.__name__, grid=grid), self.assertRaises(ValueError):
                    call(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(155)
        for _ in range(600):
            grid = random_grid(rng, 7)
            self.check(grid, brute_by_side(grid))

    def test_transpose_gives_the_same_counts(self):
        rng = random.Random(156)
        for _ in range(100):
            grid = random_grid(rng, 15)
            self.assertEqual(counts_by_side(grid), counts_by_side(list(zip(*grid))))

    def test_large_one_color_grid(self):
        rows, cols = 300, 400
        expected = [(rows - k) * (cols - k) for k in range(rows)]
        self.check([[1] * cols] * rows, expected)


class RectangleTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_same_color_rectangles(["RRB", "RRB", "BBB"]), 20)
        self.assertEqual(count_same_color_rectangles(["RB", "BR"]), 4)
        self.assertEqual(count_same_color_rectangles([]), 0)
        self.assertEqual(count_same_color_rectangles([[]]), 0)

    def test_one_color_grid_formula(self):
        for rows, cols in ((1, 5), (4, 1), (6, 9), (200, 300)):
            expected = rows * (rows + 1) // 2 * (cols * (cols + 1) // 2)
            self.assertEqual(count_same_color_rectangles(["R" * cols] * rows), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(157)
        for _ in range(400):
            grid = random_grid(rng, 6)
            self.assertEqual(count_same_color_rectangles(grid), brute_rectangles(grid), grid)


if __name__ == "__main__":
    unittest.main()
