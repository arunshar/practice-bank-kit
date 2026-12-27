"""Tests for the largest square of ones and its variants."""

import itertools
import random
import unittest

from solution import (
    count_squares,
    largest_bounded_square,
    locate_maximal_square,
    maximal_rectangle,
    maximal_square,
    maximal_square_stream,
    maximal_square_text,
    maximal_square_with_zeros,
)

CLASSIC = ["10100", "10111", "11111", "10010"]
ALL_FUNCTIONS = [
    maximal_square,
    maximal_square_stream,
    locate_maximal_square,
    count_squares,
    maximal_rectangle,
    lambda grid: maximal_square_with_zeros(grid, 0),
]


def brute_rectangles(grid):
    """Yield (top, left, height, width, zeros) for every rectangle."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for top in range(rows):
        for left in range(cols):
            for height in range(1, rows - top + 1):
                for width in range(1, cols - left + 1):
                    zeros = sum(
                        grid[r][c] == "0"
                        for r in range(top, top + height)
                        for c in range(left, left + width)
                    )
                    yield top, left, height, width, zeros


def random_grid(rng, max_side=6):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    density = rng.choice([0.3, 0.6, 0.8, 0.95])
    return ["".join("1" if rng.random() < density else "0" for _ in range(cols))
            for _ in range(rows)]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            (CLASSIC, 4),
            (["00", "00"], 0),
            (["01", "10"], 1),
            (["0"], 0),
            (["111", "111", "111"], 9),
            (["11111"], 1),
            (["111", "101", "111"], 1),
        ]
        for grid, expected in cases:
            with self.subTest(grid=grid):
                self.assertEqual(maximal_square(grid), expected)

    def test_rows_as_lists(self):
        self.assertEqual(maximal_square([list(row) for row in CLASSIC]), 4)

    def test_single_cell_and_single_column(self):
        self.assertEqual(maximal_square(["1"]), 1)
        self.assertEqual(maximal_square(["1", "1", "1"]), 1)

    def test_square_in_each_corner(self):
        for grid in (["1100", "1100", "0000"], ["0011", "0011", "0000"],
                     ["0000", "1100", "1100"], ["0000", "0011", "0011"]):
            with self.subTest(grid=grid):
                self.assertEqual(maximal_square(grid), 4)

    def test_one_missing_cell_on_each_side(self):
        # A 3 by 3 block with one corner missing still holds a 2 by 2 square.
        for grid in (["011", "111", "111"], ["110", "111", "111"],
                     ["111", "111", "011"], ["111", "111", "110"]):
            with self.subTest(grid=grid):
                self.assertEqual(maximal_square(grid), 4)

    def test_wide_and_tall(self):
        self.assertEqual(maximal_square(["1" * 7] * 3), 9)
        self.assertEqual(maximal_square(["111"] * 7), 9)

    def test_input_is_not_changed(self):
        grid = [list(row) for row in CLASSIC]
        for function in ALL_FUNCTIONS:
            function(grid)
        self.assertEqual(grid, [list(row) for row in CLASSIC])

    def test_large_grid(self):
        grid = ["1" * 300] * 300
        self.assertEqual(maximal_square(grid), 90000)
        self.assertEqual(maximal_rectangle(grid), 90000)
        self.assertEqual(maximal_square_with_zeros(grid, 0), 90000)


class ValidationTests(unittest.TestCase):
    def test_empty_grids(self):
        for grid in ([], [""], ["", ""], [[]]):
            with self.subTest(grid=grid):
                self.assertEqual(maximal_square(grid), 0)
                self.assertEqual(maximal_square_stream(iter(grid)), 0)
                self.assertIsNone(locate_maximal_square(grid))
                self.assertEqual(count_squares(grid), 0)
                self.assertEqual(maximal_square_with_zeros(grid, 3), 0)
                self.assertEqual(maximal_rectangle(grid), 0)

    def test_bad_grids(self):
        bad = [
            ["11", "1"], ["1", "11"], ["", "1"], ["1", ""],
            ["12"], ["1 "], [[1, 0]], [[True]], [["11"]], [[""]], [[None]],
            ["\u0661"],  # a non-ASCII digit one
        ]
        for grid in bad:
            for index, function in enumerate(ALL_FUNCTIONS):
                with self.subTest(grid=grid, function=index):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_bad_max_zeros(self):
        for value in (-1, True, False, 1.0, "1", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    maximal_square_with_zeros(["1"], value)


class VariantTests(unittest.TestCase):
    def test_location(self):
        self.assertEqual(locate_maximal_square(CLASSIC), (1, 2, 2))
        self.assertIsNone(locate_maximal_square(["00", "00"]))
        self.assertEqual(locate_maximal_square(["000", "001"]), (1, 2, 1))

    def test_location_ties(self):
        self.assertEqual(locate_maximal_square(["01", "10"]), (0, 1, 1))
        self.assertEqual(locate_maximal_square(["111", "111"]), (0, 0, 2))
        # The upper square lies to the right of the lower one.
        grid = ["0011", "0011", "1100", "1100"]
        self.assertEqual(locate_maximal_square(grid), (0, 2, 2))

    def test_count(self):
        self.assertEqual(count_squares(CLASSIC), 15)
        self.assertEqual(count_squares(["111", "111", "111"]), 14)
        self.assertEqual(count_squares(["00"]), 0)

    def test_allowed_zeros(self):
        self.assertEqual(maximal_square_with_zeros(CLASSIC, 0), 4)
        self.assertEqual(maximal_square_with_zeros(CLASSIC, 1), 4)
        self.assertEqual(maximal_square_with_zeros(CLASSIC, 2), 9)
        self.assertEqual(maximal_square_with_zeros(["00", "00"], 0), 0)
        self.assertEqual(maximal_square_with_zeros(["00", "00"], 3), 1)
        self.assertEqual(maximal_square_with_zeros(["00", "00"], 4), 4)
        self.assertEqual(maximal_square_with_zeros(["00", "00"], 99), 4)

    def test_rectangle(self):
        self.assertEqual(maximal_rectangle(CLASSIC), 6)
        self.assertEqual(maximal_rectangle(["11111"]), 5)
        self.assertEqual(maximal_rectangle(["1", "1", "0", "1"]), 2)
        self.assertEqual(maximal_rectangle(["0"]), 0)

    def test_stream_reads_a_one_pass_iterator(self):
        self.assertEqual(maximal_square_stream(row for row in CLASSIC), 4)
        long_stream = ("1" * 5 for _ in range(20000))
        self.assertEqual(maximal_square_stream(long_stream), 25)


class TextTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(
            maximal_square_text("4 5\n10100\n10111\n11111\n10010"), 4)
        self.assertEqual(maximal_square_text("2 2\n00\n00"), 0)

    def test_extra_white_space(self):
        self.assertEqual(maximal_square_text("\n 2  3 \r\n110\r\n\n110\r\n"), 4)

    def test_smallest_grid(self):
        self.assertEqual(maximal_square_text("1 1\n1"), 1)

    def test_bad_text(self):
        bad = [
            "", "2", "1 1", "2 2\n11", "2 2\n11\n11\n11", "2 2\n11\n1",
            "2 2\n111\n111", "0 0", "0 1", "1 0", "-1 1\n1", "a 1\n1",
            "1 1\n2", "\u0661 1\n1", "1 \u0661\n1", "+1 1\n1", "1_0 1\n1",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    maximal_square_text(text)


class BoundedSquareTests(unittest.TestCase):
    GRID = [[1, 2, 9], [2, 3, 8], [7, 3, 2]]

    def test_examples_and_inclusive_limit(self):
        for limit, area in [(0, 1), (1, 1), (2, 4), (7, 4), (8, 9), (99, 9)]:
            with self.subTest(limit=limit):
                self.assertEqual(largest_bounded_square(self.GRID, limit), area)

    def test_zero_limit_needs_equal_values(self):
        self.assertEqual(largest_bounded_square([[5, 5, 1], [5, 5, 1]], 0), 4)
        self.assertEqual(largest_bounded_square([[0, 0], [0, 0]], 0), 4)

    def test_negative_values(self):
        self.assertEqual(largest_bounded_square([[-3, -1], [0, -2]], 3), 4)
        self.assertEqual(largest_bounded_square([[-3, -1], [0, -2]], 2), 1)

    def test_shapes(self):
        self.assertEqual(largest_bounded_square([], 1), 0)
        self.assertEqual(largest_bounded_square([[]], 1), 0)
        self.assertEqual(largest_bounded_square([[7]], 0), 1)
        self.assertEqual(largest_bounded_square([[1, 1, 1, 1]], 0), 1)
        self.assertEqual(largest_bounded_square([[4] * 7] * 3, 0), 9)
        self.assertEqual(largest_bounded_square([[4] * 3] * 7, 0), 9)

    def test_bad_input(self):
        for grid in ([[1, 2], [3]], [[], [1]], [[True]], [[1.0]], [["1"]], [[None]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    largest_bounded_square(grid, 1)
        for limit in (-1, True, 1.0, "1", None):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    largest_bounded_square([[1]], limit)
                with self.assertRaises(ValueError):
                    largest_bounded_square([], limit)

    def test_input_is_not_changed(self):
        grid = [list(row) for row in self.GRID]
        largest_bounded_square(grid, 2)
        self.assertEqual(grid, self.GRID)

    def test_full_size_grid(self):
        # The value grows by one per step right or down, so a square of side s
        # has spread 2 * (s - 1).
        grid = [[row + col for col in range(300)] for row in range(300)]
        self.assertEqual(largest_bounded_square(grid, 199), 10000)
        self.assertEqual(largest_bounded_square(grid, 200), 101 * 101)

    def test_against_brute_force(self):
        def brute(grid, limit):
            best = 0
            for top in range(len(grid)):
                for left in range(len(grid[0])):
                    for side in range(1, min(len(grid) - top, len(grid[0]) - left) + 1):
                        cells = [cell for row in grid[top:top + side]
                                 for cell in row[left:left + side]]
                        if max(cells) - min(cells) <= limit:
                            best = max(best, side * side)
            return best

        rng = random.Random(60)
        for _ in range(600):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            spread = rng.choice([1, 3, 10])
            grid = [[rng.randint(-spread, spread) for _ in range(cols)]
                    for _ in range(rows)]
            limit = rng.randint(0, 2 * spread)
            with self.subTest(grid=grid, limit=limit):
                self.assertEqual(largest_bounded_square(grid, limit),
                                 brute(grid, limit))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(135)
        for _ in range(500):
            grid = random_grid(rng)
            max_zeros = rng.randint(0, 5)
            rectangles = list(brute_rectangles(grid))
            full = [r for r in rectangles if r[4] == 0]
            squares = [r for r in full if r[2] == r[3]]
            side = max((r[2] for r in squares), default=0)
            where = min(((r[0], r[1], side) for r in squares if r[2] == side),
                        default=None)
            loose = max((r[2] for r in rectangles
                         if r[2] == r[3] and r[4] <= max_zeros), default=0)
            with self.subTest(grid=grid, max_zeros=max_zeros):
                self.assertEqual(maximal_square(grid), side * side)
                self.assertEqual(maximal_square_stream(iter(grid)), side * side)
                text = f"{len(grid)} {len(grid[0])}\n" + "\n".join(grid)
                self.assertEqual(maximal_square_text(text), side * side)
                self.assertEqual(locate_maximal_square(grid), where)
                self.assertEqual(count_squares(grid), len(squares))
                self.assertEqual(maximal_square_with_zeros(grid, max_zeros),
                                 loose * loose)
                self.assertEqual(maximal_rectangle(grid),
                                 max((r[2] * r[3] for r in full), default=0))

    def test_larger_shapes_against_a_direct_search(self):
        def direct(grid, limit):
            """Try sides from large to small and count the zeros of each square."""
            rows, cols = len(grid), len(grid[0])
            for side in range(min(rows, cols), 0, -1):
                for top in range(rows - side + 1):
                    for left in range(cols - side + 1):
                        block = [row[left:left + side] for row in grid[top:top + side]]
                        if sum(line.count("0") for line in block) <= limit:
                            return side * side
            return 0

        rng = random.Random(221)
        for _ in range(200):
            rows, cols = rng.choice([(3, 14), (14, 3), (11, 12), (12, 10)])
            grid = ["".join(rng.choices("01", (1, 12), k=cols)) for _ in range(rows)]
            limit = rng.randint(0, 9)
            with self.subTest(grid=grid, limit=limit):
                self.assertEqual(maximal_square(grid), direct(grid, 0))
                self.assertEqual(maximal_square_with_zeros(grid, limit), direct(grid, limit))
                flipped = ["".join(column) for column in zip(*grid)]
                self.assertEqual(maximal_square(flipped), direct(grid, 0))

    def test_every_grid_up_to_3_by_4(self):
        for cells in itertools.product("01", repeat=12):
            line = "".join(cells)
            grid = [line[:4], line[4:8], line[8:]]
            full = [r for r in brute_rectangles(grid) if r[4] == 0]
            squares = [r for r in full if r[2] == r[3]]
            side = max((r[2] for r in squares), default=0)
            self.assertEqual(maximal_square(grid), side * side, grid)
            self.assertEqual(maximal_square_with_zeros(grid, 0), side * side, grid)
            self.assertEqual(count_squares(grid), len(squares), grid)
            self.assertEqual(maximal_rectangle(grid),
                             max((r[2] * r[3] for r in full), default=0), grid)

    def test_one_zero_moves_through_a_full_grid(self):
        # The largest square avoids the zero, so its place decides the answer.
        for row in range(9):
            for col in range(9):
                grid = [["1"] * 9 for _ in range(9)]
                grid[row][col] = "0"
                side = max(row, 8 - row, col, 8 - col)
                self.assertEqual(maximal_square(grid), side * side)
                self.assertEqual(maximal_square_with_zeros(grid, 1), 81)
                numbers = [[int(cell) for cell in line] for line in grid]
                self.assertEqual(largest_bounded_square(numbers, 0), side * side)

    def test_last_column_does_not_reach_the_next_row(self):
        grid = ["00000001", "10000001", "11000000"]
        self.assertEqual(maximal_square(grid), 1)
        self.assertEqual(count_squares(grid), 5)


if __name__ == "__main__":
    unittest.main()
