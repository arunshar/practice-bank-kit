"""Tests for u020: count islands in a grid, with variants and follow-ups."""

import itertools
import random
import tracemalloc
import unittest

from solution import (
    IslandStream,
    largest_island_sizes,
    num_islands,
    num_islands2,
    num_islands_from_cells,
    num_islands_from_text,
    num_islands_second_method,
    spread_rounds,
)

SOURCE_EXAMPLE = ["11000", "11000", "00100", "00011"]
U_SHAPE = ["101", "101", "111"]
RING = ["111", "101", "111"]
WHOLE_GRID_FUNCTIONS = (num_islands, num_islands_second_method)


def island_sizes(cells):
    """Brute force: merge every group that touches the new cell. Return the sizes."""
    groups = []
    for r, c in cells:
        if any((r, c) in group for group in groups):
            continue
        near = {(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)}
        merged, rest = {(r, c)}, []
        for group in groups:
            if near & group:
                merged |= group
            else:
                rest.append(group)
        groups = rest + [merged]
    return [len(group) for group in groups]


def land_of(grid):
    return [(r, c) for r, row in enumerate(grid) for c, cell in enumerate(row) if cell == "1"]


def brute_count(grid):
    return len(island_sizes(land_of(grid)))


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
        trace.append(stream.count())
    return trace


def brute_rounds(grid):
    """Copy the whole grid once per round and stop when nothing changes."""
    rounds = 0
    while True:
        after = [list(row) for row in grid]
        for r, row in enumerate(grid):
            for c, cell in enumerate(row):
                if cell != 1:
                    continue
                for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if 0 <= nr < len(grid) and 0 <= nc < len(row) and grid[nr][nc] == 2:
                        after[r][c] = 2
        if after == grid:
            return -1 if any(1 in row for row in grid) else rounds
        grid = after
        rounds += 1


class WholeGridTests(unittest.TestCase):
    CASES = [
        (SOURCE_EXAMPLE, 3),
        (["10", "01"], 2),
        (["01", "10"], 2),
        (U_SHAPE, 1),
        (["000", "000"], 0),
        (["1"], 1),
        (["0"], 0),
        (["11011"], 2),
        (["1", "0", "1", "1"], 2),
        (RING, 1),
        # The map does not wrap from one edge to the other.
        (["101", "000", "101"], 4),
        # The end of one row does not touch the start of the next row.
        (["001", "100"], 2),
        ([], 0),
        ([[]], 0),
        (["", ""], 0),
    ]

    def test_cases(self):
        for function in WHOLE_GRID_FUNCTIONS:
            for grid, count in self.CASES:
                with self.subTest(function=function.__name__, grid=grid):
                    self.assertEqual(function(grid), count)

    def test_grid_is_not_modified(self):
        for function in WHOLE_GRID_FUNCTIONS:
            grid = [list(row) for row in SOURCE_EXAMPLE]
            self.assertEqual(function(grid), 3)
            self.assertEqual(grid, [list(row) for row in SOURCE_EXAMPLE])

    def test_bad_grids(self):
        bad = ["", "101", ["10", "1"], ["1", "10"], ["", "1"], ["12"], ["1 "],
               ["1\u0661"], [[1, 0]], [["10", "1"]], [["", "1"]]]
        for grid in bad:
            for function in WHOLE_GRID_FUNCTIONS:
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_large_maps(self):
        board = [("10" * 150 if r % 2 else "01" * 150) for r in range(300)]
        for function in WHOLE_GRID_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(["1" * 300] * 300), 1)
                self.assertEqual(function(serpentine(299, 300)), 1)
                self.assertEqual(function(board), 45000)

    def test_nested_rings(self):
        # Ring k holds the cells at distance k from the border. Even rings are land.
        side = 21
        grid = [
            "".join(
                "10"[min(r, c, side - 1 - r, side - 1 - c) % 2] for c in range(side)
            )
            for r in range(side)
        ]
        for function in WHOLE_GRID_FUNCTIONS:
            self.assertEqual(function(grid), 6)
        trace = stream_trace(grid)
        self.assertEqual((trace[-1], max(trace)), (6, 6))

    def test_every_small_map(self):
        for rows, cols in ((3, 4), (4, 3)):
            for cells in itertools.product("01", repeat=rows * cols):
                text = "".join(cells)
                grid = [text[r * cols:(r + 1) * cols] for r in range(rows)]
                expected = brute_count(grid)
                self.assertEqual(num_islands(grid), expected, grid)
                self.assertEqual(num_islands_second_method(grid), expected, grid)
                self.assertEqual(num_islands_from_cells(land_of(grid)), expected, grid)
                self.assertEqual(stream_trace(grid)[-1], expected, grid)

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(1000):
            grid = random_grid(rng, 8)
            expected = brute_count(grid)
            self.assertEqual(num_islands(grid), expected, grid)
            self.assertEqual(num_islands_second_method(grid), expected, grid)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(num_islands_from_text("4 5\n11000\n11000\n00100\n00011\n"), 3)

    def test_spacing_is_forgiven(self):
        self.assertEqual(num_islands_from_text("\n 2 3 \r\n101 \r\n 101\r\n\n"), 2)

    def test_bad_text(self):
        bad = ["", "  \n", "1\n1", "1 1 1\n1", "0 0", "0 1\n", "1 0\n", "-1 1\n1",
               "+1 1\n1", "1 x\n1", "\u0661 1\n1", "1 \u00b2\n11", "2 1\n1", "1 1\n1\n1",
               "1 2\n1", "1 1\n10", "1 1\n2", "2 1\n1\n\n1"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    num_islands_from_text(text)


class AddedLandTests(unittest.TestCase):
    CASES = [
        # The example from question.md, with a repeated cell in the middle.
        (3, 3, [[0, 0], [0, 2], [2, 1], [0, 1], [0, 0], [1, 1]],
         [1, 2, 3, 2, 2, 1], [1, 1, 1, 3, 3, 5]),
        (2, 2, [], [], []),
        (1, 1, [[0, 0], [0, 0]], [1, 1], [1, 1]),
        # One cell joins four islands.
        (3, 3, [[0, 1], [1, 0], [1, 2], [2, 1], [1, 1]], [1, 2, 3, 4, 1], [1, 1, 1, 1, 5]),
        # The last cell closes a ring, so two of its neighbors are the same island.
        (3, 3, [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [2, 1], [2, 0], [1, 0]],
         [1] * 8, [1, 2, 3, 4, 5, 6, 7, 8]),
        # The end of one row does not touch the start of the next row.
        (2, 3, [[0, 2], [1, 0]], [1, 2], [1, 1]),
        (2, 3, [[1, 0], [0, 2]], [1, 2], [1, 1]),
        # Corner touches do not connect.
        (2, 2, [[0, 0], [1, 1]], [1, 2], [1, 1]),
        # Tall and wide grids of width or height 1.
        (3, 1, [[0, 0], [2, 0], [1, 0]], [1, 2, 1], [1, 1, 3]),
        (1, 3, [[0, 0], [0, 2], [0, 1]], [1, 2, 1], [1, 1, 3]),
        # A small island that grows later does not lower the largest size.
        (1, 6, [[0, 0], [0, 1], [0, 2], [0, 5], [0, 4]], [1, 1, 1, 2, 2], [1, 2, 3, 3, 3]),
    ]

    def test_cases(self):
        for m, n, positions, counts, sizes in self.CASES:
            with self.subTest(m=m, n=n, positions=positions):
                self.assertEqual(num_islands2(m, n, positions), counts)
                self.assertEqual(largest_island_sizes(m, n, positions), sizes)

    def test_random_against_brute_force(self):
        rng = random.Random(305)
        for _ in range(500):
            m, n = rng.randint(1, 6), rng.randint(1, 6)
            positions = [
                [rng.randrange(m), rng.randrange(n)] for _ in range(rng.randint(0, 25))
            ]
            sizes = [island_sizes(positions[: i + 1]) for i in range(len(positions))]
            self.assertEqual(num_islands2(m, n, positions), [len(s) for s in sizes])
            self.assertEqual(largest_island_sizes(m, n, positions), [max(s) for s in sizes])

    def test_bad_input(self):
        bad = [
            (0, 3, []), (3, 0, []), (-1, 3, []), (True, 3, []), (2.0, 3, []), ("2", 3, []),
            (2, 3, [[-1, 0]]), (2, 3, [[0, -1]]), (2, 3, [[2, 0]]), (2, 3, [[0, 3]]),
            (2, 3, [[0]]), (2, 3, [[0, 1, 2]]), (2, 3, [[0.0, 1]]), (2, 3, [[True, 0]]),
            (2, 3, [[0, 0], [5, 5]]), (2, 3, [7]), (2, 3, [None]), (2, 3, ["01"]),
        ]
        for args in bad:
            for function in (num_islands2, largest_island_sizes):
                with self.subTest(args=args, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(*args)

    def test_source_limits(self):
        positions = [[r, c] for r in range(100) for c in range(100)]
        random.Random(1).shuffle(positions)
        self.assertEqual(num_islands2(100, 100, positions)[-1], 1)
        self.assertEqual(largest_island_sizes(100, 100, positions)[-1], 10_000)
        line = [[0, c] for c in range(10_000)]
        self.assertEqual(num_islands2(1, 10_000, line), [1] * 10_000)


class SpreadTests(unittest.TestCase):
    CASES = [
        ([[2, 1, 1], [0, 1, 0], [1, 1, 1]], 4),
        ([[2, 0, 1]], -1),
        ([[2, 1, 0, 1]], -1),
        ([[0, 2]], 0),
        ([[0, 0]], 0),
        ([[1]], -1),
        ([[2]], 0),
        ([[2, 1]], 1),
        # Two starting cells work at the same time.
        ([[2, 1, 1, 1, 2]], 2),
        ([[2, 0], [0, 1]], -1),
        ([], 0),
        ([[]], 0),
    ]

    def test_cases(self):
        for grid, rounds in self.CASES:
            with self.subTest(grid=grid):
                before = [list(row) for row in grid]
                self.assertEqual(spread_rounds(grid), rounds)
                self.assertEqual(grid, before)

    def test_bad_input(self):
        for grid in ([[1, 2], [1]], [[3]], [[-1]], [["1"]], [[True]], [[1.0]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    spread_rounds(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(994)
        for _ in range(800):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            weights = rng.choice([(1, 6, 1), (3, 6, 1), (1, 8, 0.3)])
            grid = [rng.choices([0, 1, 2], weights, k=cols) for _ in range(rows)]
            self.assertEqual(spread_rounds(grid), brute_rounds(grid), grid)

    def test_long_corridor(self):
        self.assertEqual(spread_rounds([[2] + [1] * 5000]), 5000)


class LandListTests(unittest.TestCase):
    def test_cases(self):
        far = 10**12
        cases = [
            ([], 0),
            ([(0, 0)], 1),
            ([(0, 0), (0, 0)], 1),
            ([(0, 0), (1, 1)], 2),
            ([(far, far), (far, far + 1), (0, 0)], 2),
            (land_of(SOURCE_EXAMPLE), 3),
            (land_of(RING), 1),
        ]
        for cells, count in cases:
            with self.subTest(cells=cells):
                self.assertEqual(num_islands_from_cells(cells), count)
                self.assertEqual(num_islands_from_cells([list(cell) for cell in cells]), count)

    def test_bad_cells(self):
        for cell in ((-1, 0), (0, -1), (0,), (0, 1, 2), (0.0, 1), (True, 0), "01", 7, None):
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    num_islands_from_cells([(0, 0), cell])

    def test_long_path(self):
        self.assertEqual(num_islands_from_cells((0, c) for c in range(50_000)), 1)


class StreamTests(unittest.TestCase):
    def test_before_the_first_row(self):
        self.assertEqual(IslandStream(3).count(), 0)

    def test_traces(self):
        cases = [
            (SOURCE_EXAMPLE, [1, 1, 2, 3]),
            # The arms join only in the last row.
            (U_SHAPE, [2, 2, 1]),
            # A ring touches itself again, and that must not lower the count twice.
            (RING, [1, 1, 1]),
            # A finished island stays in the count.
            (["111", "000", "100"], [1, 1, 2]),
            # Three arms join in one row.
            (["10101", "11111"], [3, 1]),
            # One island above two separate runs keeps them together.
            (["111", "101", "101"], [1, 1, 1]),
            (["10", "01"], [1, 2]),
            (["01", "10"], [1, 2]),
            (["0", "1", "1", "0", "1"], [0, 1, 1, 1, 2]),
            (["1111111", "1000001", "1011101", "1010101", "1011101", "1000001", "1111111"],
             [1, 1, 2, 2, 2, 2, 2]),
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
                self.assertEqual(stream.count(), 2)
        stream.add_row("111")
        self.assertEqual(stream.count(), 1)

    def test_caller_may_reuse_the_row_buffer(self):
        stream = IslandStream(3)
        buffer = list("101")
        stream.add_row(buffer)
        self.assertEqual(buffer, list("101"))
        buffer[:] = "010"
        stream.add_row(buffer)
        self.assertEqual(stream.count(), 3)

    def test_two_streams_are_independent(self):
        first, second = IslandStream(2), IslandStream(2)
        first.add_row("11")
        self.assertEqual((first.count(), second.count()), (1, 0))

    def test_every_prefix_against_brute_force(self):
        rng = random.Random(2020)
        for _ in range(600):
            grid = random_grid(rng, 9)
            expected = [brute_count(grid[: r + 1]) for r in range(len(grid))]
            self.assertEqual(stream_trace(grid), expected, grid)

    def test_wide_rows_match_the_whole_grid_answer(self):
        rng = random.Random(41)
        for density in (0.55, 0.6, 0.65):
            grid = [
                "".join("1" if rng.random() < density else "0" for _ in range(200))
                for _ in range(60)
            ]
            self.assertEqual(stream_trace(grid)[-1], num_islands(grid))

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
        self.assertEqual(stream.count(), rows * width // 2)
        # Storing the rows alone would take more than 300,000 bytes.
        self.assertLess(grown, 60_000)


if __name__ == "__main__":
    unittest.main()
