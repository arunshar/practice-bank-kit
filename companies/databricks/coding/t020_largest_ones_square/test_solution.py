"""Tests for the largest square and rectangle of ones, and the variants."""

import random
import unittest

from solution import (
    count_squares,
    locate_maximal_rectangle,
    locate_maximal_square,
    maximal_rectangle,
    maximal_square,
    maximal_square_stream,
    maximal_square_with_zeros,
)

CLASSIC = ["10100", "10111", "11111", "10010"]
ALL_FUNCTIONS = [
    maximal_square,
    maximal_square_stream,
    locate_maximal_square,
    count_squares,
    maximal_rectangle,
    locate_maximal_rectangle,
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
            (CLASSIC, 4, 6),
            (["01", "10"], 1, 1),
            (["0"], 0, 0),
            (["111", "111", "111"], 9, 9),
            (["11111"], 1, 5),
            (["111", "101", "111"], 1, 3),
            (["110", "110", "110", "001"], 4, 6),
        ]
        for grid, square, rectangle in cases:
            with self.subTest(grid=grid):
                self.assertEqual(maximal_square(grid), square)
                self.assertEqual(maximal_rectangle(grid), rectangle)

    def test_rows_as_lists(self):
        self.assertEqual(maximal_square([list(row) for row in CLASSIC]), 4)

    def test_integer_cells_match_character_cells(self):
        numbers = [[int(cell) for cell in row] for row in CLASSIC]
        for index, function in enumerate(ALL_FUNCTIONS):
            with self.subTest(function=index):
                self.assertEqual(function(numbers), function(CLASSIC))
        self.assertEqual(maximal_square([[0, 1], [1, 0]]), 1)
        self.assertEqual(maximal_rectangle([[0, 0]]), 0)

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


class ShapeTests(unittest.TestCase):
    @staticmethod
    def bars(heights):
        """A grid whose bottom row stands under bars of the given heights."""
        top = max(heights)
        return ["".join("1" if h >= level else "0" for h in heights)
                for level in range(top, 0, -1)]

    def test_bar_shapes(self):
        cases = [
            ([2, 1, 2], 3, (1, 0, 1, 3)),
            ([1, 2, 3, 4, 5], 9, (2, 2, 3, 3)),
            ([5, 4, 3, 2, 1], 9, (2, 0, 3, 3)),
            ([3, 3, 1, 3, 3], 6, (0, 0, 3, 2)),
            ([2, 4, 2, 4, 2], 10, (2, 0, 2, 5)),
        ]
        for heights, area, box in cases:
            with self.subTest(heights=heights):
                grid = self.bars(heights)
                self.assertEqual(maximal_rectangle(grid), area)
                self.assertEqual(locate_maximal_rectangle(grid), box)

    def test_area_does_not_depend_on_orientation(self):
        rng = random.Random(20)
        for _ in range(100):
            grid = random_grid(rng, 15)
            turned = ["".join(column) for column in zip(*grid)]
            for other in (turned, grid[::-1], [row[::-1] for row in grid]):
                self.assertEqual(maximal_rectangle(other), maximal_rectangle(grid))
                self.assertEqual(count_squares(other), count_squares(grid))

    def test_stream_checks_a_late_row(self):
        with self.assertRaises(ValueError):
            maximal_square_stream(iter(["11", "11", "111"]))
        with self.assertRaises(ValueError):
            maximal_square_stream(iter(["11", "11", "1x"]))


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
                self.assertIsNone(locate_maximal_rectangle(grid))

    def test_bad_grids(self):
        bad = [
            ["11", "1"], ["1", "11"], ["", "1"], ["1", ""],
            ["12"], ["1 "], [[1, 2]], [[-1]], [[True]], [[False]], [[1.0]], [["11"]], [[""]], [[None]],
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
        # The best shape uses the lowest bar of a valley, and then a plateau.
        self.assertEqual(maximal_rectangle(["101", "111", "111"]), 6)
        self.assertEqual(maximal_rectangle(["0110", "1111", "1111"]), 8)

    def test_rectangle_location(self):
        self.assertEqual(locate_maximal_rectangle(CLASSIC), (1, 2, 2, 3))
        self.assertIsNone(locate_maximal_rectangle(["00", "00"]))
        self.assertEqual(locate_maximal_rectangle(["000", "001"]), (1, 2, 1, 1))

    def test_rectangle_location_ties(self):
        # Smallest top first, even when that box lies to the right.
        self.assertEqual(locate_maximal_rectangle(["01", "10"]), (0, 1, 1, 1))
        # Then the smallest left.
        self.assertEqual(locate_maximal_rectangle(["101"]), (0, 0, 1, 1))
        # Then the smallest height: 1 by 2 comes before 2 by 1.
        self.assertEqual(locate_maximal_rectangle(["11", "10"]), (0, 0, 1, 2))
        # A box with a smaller top wins even when it ends in a later row.
        grid = ["1000", "1011", "1000", "0000"]
        self.assertEqual(locate_maximal_rectangle(grid), (0, 0, 3, 1))
        grid = ["0010", "1110", "0010"]
        self.assertEqual(locate_maximal_rectangle(grid), (0, 2, 3, 1))

    def test_stream_reads_a_one_pass_iterator(self):
        self.assertEqual(maximal_square_stream(row for row in CLASSIC), 4)
        long_stream = ("1" * 5 for _ in range(20000))
        self.assertEqual(maximal_square_stream(long_stream), 25)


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
                self.assertEqual(locate_maximal_square(grid), where)
                self.assertEqual(count_squares(grid), len(squares))
                self.assertEqual(maximal_square_with_zeros(grid, max_zeros),
                                 loose * loose)
                self.assertEqual(maximal_rectangle(grid),
                                 max((r[2] * r[3] for r in full), default=0))
                best_box = min(full, key=lambda r: (-r[2] * r[3], r), default=None)
                self.assertEqual(locate_maximal_rectangle(grid),
                                 best_box[:4] if best_box else None)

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

    def test_last_column_does_not_reach_the_next_row(self):
        grid = ["00000001", "10000001", "11000000"]
        self.assertEqual(maximal_square(grid), 1)
        self.assertEqual(count_squares(grid), 5)


if __name__ == "__main__":
    unittest.main()
