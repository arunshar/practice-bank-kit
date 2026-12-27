"""Tests for a014: islands count, largest area and a stream of rows."""

import itertools
import random
import tracemalloc
import unittest

from solution import (
    IslandStream,
    count_and_largest_area,
    count_islands,
    count_islands_from_text,
    largest_island_area,
)

EXAMPLE_1 = ["11000", "11000", "00100", "00011"]
U_SHAPE = ["101", "101", "111"]


def brute(grid):
    """Keep a list of cell sets and merge every set that touches the new cell."""
    groups = []
    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            if cell != "1":
                continue
            merged = {(r, c)}
            rest = []
            for group in groups:
                if (r - 1, c) in group or (r, c - 1) in group:
                    merged |= group
                else:
                    rest.append(group)
            groups = rest + [merged]
    return len(groups), max((len(g) for g in groups), default=0)


def random_grid(rng, max_side):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    density = rng.choice([0.2, 0.5, 0.6, 0.8])
    return [
        "".join("1" if rng.random() < density else "0" for _ in range(cols))
        for _ in range(rows)
    ]


def serpentine(rows, cols):
    """One path that covers every second row and turns at alternating ends."""
    out = []
    for r in range(rows):
        if r % 2 == 0:
            out.append("1" * cols)
        elif r % 4 == 1:
            out.append("0" * (cols - 1) + "1")
        else:
            out.append("1" + "0" * (cols - 1))
    return out


def stream_trace(grid):
    stream = IslandStream(len(grid[0]))
    trace = []
    for row in grid:
        stream.add_row(row)
        trace.append((stream.count(), stream.largest_area()))
    return trace


class BatchTests(unittest.TestCase):
    CASES = [
        (EXAMPLE_1, 3, 4),
        (["10", "01"], 2, 1),
        (["01", "10"], 2, 1),
        (U_SHAPE, 1, 7),
        (["000", "000"], 0, 0),
        (["1"], 1, 1),
        (["0"], 0, 0),
        (["11011"], 2, 2),
        (["1", "0", "1", "1"], 2, 2),
        (["111", "101", "111"], 1, 8),
        # The map does not wrap from one edge to the other.
        (["101", "000", "101"], 4, 1),
        (["100", "001"], 2, 1),
        # The largest island can come first, in the middle or last.
        (["1110100"], 2, 3),
        (["1011101"], 3, 3),
        (["1001110"], 2, 3),
    ]

    def test_cases(self):
        for grid, count, area in self.CASES:
            with self.subTest(grid=grid):
                self.assertEqual(count_islands(grid), count)
                self.assertEqual(largest_island_area(grid), area)
                self.assertEqual(count_and_largest_area(grid), (count, area))

    def test_no_rows(self):
        self.assertEqual(count_islands([]), 0)
        self.assertEqual(largest_island_area([]), 0)
        self.assertEqual(count_and_largest_area([]), (0, 0))

    def test_grid_is_not_modified(self):
        grid = [list(row) for row in EXAMPLE_1]
        self.assertEqual(count_and_largest_area(grid), (3, 4))
        self.assertEqual(count_islands(grid), 3)
        self.assertEqual(largest_island_area(grid), 4)
        self.assertEqual(grid, [list(row) for row in EXAMPLE_1])

    def test_bad_grids(self):
        bad = ["", "101", [""], ["", ""], ["10", "1"], ["1", "10"], ["12"], ["1 "],
               ["1\u0661"], [[1, 0]], [["10", "1"]], [["", "1"]]]
        for grid in bad:
            for function in (count_islands, largest_island_area, count_and_largest_area):
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_large_maps(self):
        self.assertEqual(count_and_largest_area(["1" * 300] * 300), (1, 90000))
        path = serpentine(299, 300)
        area = sum(row.count("1") for row in path)
        self.assertEqual(count_and_largest_area(path), (1, area))
        board = [("10" * 150 if r % 2 else "01" * 150) for r in range(300)]
        self.assertEqual(count_and_largest_area(board), (45000, 1))

    def test_random_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(1500):
            grid = random_grid(rng, 8)
            expected = brute(grid)
            self.assertEqual(count_and_largest_area(grid), expected, grid)
            self.assertEqual(count_islands(grid), expected[0], grid)
            self.assertEqual(largest_island_area(grid), expected[1], grid)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_islands_from_text("4 5\n11000\n11000\n00100\n00011\n"), 3)

    def test_spacing_is_forgiven(self):
        self.assertEqual(count_islands_from_text("\n 2 3 \r\n101 \r\n 101\r\n\n"), 2)

    def test_bad_text(self):
        bad = ["", "  \n", "1\n1", "1 1 1\n1", "0 0", "0 1\n", "1 0\n", "-1 1\n1",
               "+1 1\n1", "1 x\n1", "\u0661 1\n1", "1 \u00b2\n11", "2 1\n1", "1 1\n1\n1",
               "1 2\n1", "1 1\n10", "1 1\n2", "2 1\n1\n\n1"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    count_islands_from_text(text)


class StreamTests(unittest.TestCase):
    def test_before_the_first_row(self):
        stream = IslandStream(3)
        self.assertEqual((stream.count(), stream.largest_area()), (0, 0))

    def test_traces(self):
        cases = [
            (EXAMPLE_1, [(1, 2), (1, 4), (2, 4), (3, 4)]),
            # The arms join only in the last row.
            (U_SHAPE, [(2, 1), (2, 2), (1, 7)]),
            # A ring touches itself again, and that must not lower the count twice.
            (["111", "101", "111"], [(1, 3), (1, 5), (1, 8)]),
            # A finished island stays in the count and in the largest area.
            (["111", "000", "100"], [(1, 3), (1, 3), (2, 3)]),
            # Three arms join in one row.
            (["10101", "11111"], [(3, 1), (1, 8)]),
            # One island above two separate runs keeps them together.
            (["111", "101", "101"], [(1, 3), (1, 5), (1, 7)]),
            (["10", "01"], [(1, 1), (2, 1)]),
            (["01", "10"], [(1, 1), (2, 1)]),
            (["0", "1", "1", "0", "1"], [(0, 0), (1, 1), (1, 2), (1, 2), (2, 2)]),
        ]
        for grid, expected in cases:
            with self.subTest(grid=grid):
                self.assertEqual(stream_trace(grid), expected)

    def test_bad_width(self):
        for width in (0, -1, 1.0, "3", None, True):
            with self.subTest(width=width):
                with self.assertRaises(ValueError):
                    IslandStream(width)

    def test_bad_row_changes_nothing(self):
        stream = IslandStream(3)
        stream.add_row("101")
        for row in ("", "11", "1111", "11x", "11\u0661", [1, 1, 1]):
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    stream.add_row(row)
                self.assertEqual((stream.count(), stream.largest_area()), (2, 1))
        stream.add_row("111")
        self.assertEqual((stream.count(), stream.largest_area()), (1, 5))

    def test_caller_may_reuse_the_row_buffer(self):
        stream = IslandStream(3)
        buffer = list("101")
        stream.add_row(buffer)
        self.assertEqual(buffer, list("101"))
        buffer[:] = "010"
        stream.add_row(buffer)
        self.assertEqual((stream.count(), stream.largest_area()), (3, 1))

    def test_two_streams_are_independent(self):
        first, second = IslandStream(2), IslandStream(2)
        first.add_row("11")
        self.assertEqual((second.count(), second.largest_area()), (0, 0))

    def test_every_prefix_against_brute_force(self):
        rng = random.Random(1414)
        for _ in range(800):
            grid = random_grid(rng, 9)
            expected = [brute(grid[: r + 1]) for r in range(len(grid))]
            self.assertEqual(stream_trace(grid), expected, grid)

    def test_every_small_map(self):
        for rows, cols in ((3, 4), (4, 3)):
            for cells in itertools.product("01", repeat=rows * cols):
                text = "".join(cells)
                grid = [text[r * cols:(r + 1) * cols] for r in range(rows)]
                expected = brute(grid)
                self.assertEqual(count_and_largest_area(grid), expected, grid)
                self.assertEqual(stream_trace(grid)[-1], expected, grid)

    def test_nested_rings_and_late_joins(self):
        rings = ["1111111", "1000001", "1011101", "1010101", "1011101", "1000001", "1111111"]
        self.assertEqual(count_and_largest_area(rings), (2, 24))
        self.assertEqual(
            stream_trace(rings), [(1, 7), (1, 9), (2, 11), (2, 13), (2, 15), (2, 17), (2, 24)])

    def test_wide_rows_match_the_batch_answer(self):
        rng = random.Random(41)
        for density in (0.55, 0.6, 0.65):
            grid = [
                "".join("1" if rng.random() < density else "0" for _ in range(200))
                for _ in range(60)
            ]
            self.assertEqual(stream_trace(grid)[-1], count_and_largest_area(grid))

    def test_memory_does_not_grow_with_the_number_of_rows(self):
        width, rows = 200, 1500
        stream = IslandStream(width)
        tracemalloc.start()
        try:
            for r in range(20):
                stream.add_row(("01" if r % 2 else "10") * (width // 2))
            before = tracemalloc.get_traced_memory()[0]
            for r in range(20, rows):
                stream.add_row(("01" if r % 2 else "10") * (width // 2))
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertEqual((stream.count(), stream.largest_area()), (rows * width // 2, 1))
        # Storing the rows alone would take more than 300,000 bytes.
        self.assertLess(grown, 60_000)


if __name__ == "__main__":
    unittest.main()
