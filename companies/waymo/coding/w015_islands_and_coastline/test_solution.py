"""Tests for w015. Run with: practicebank test w015 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    count_islands_and_coastline,
    count_islands_and_coastline_from_rows,
    island_coastlines,
    sea_coastline,
    solve_text,
)

SAMPLE = ["1100", "1001", "0011"]
RING = ["111", "101", "111"]
STEPS = ((0, 1), (0, -1), (1, 0), (-1, 0))


def brute_force(grid):
    """Return (per-island coastlines, sea coastline) by slow repeated passes."""
    m, n = len(grid), len(grid[0])
    land = [(r, c) for r in range(m) for c in range(n) if grid[r][c] == "1"]
    # Spread the smallest cell of each island until nothing changes.
    label = {cell: cell for cell in land}
    changed = True
    while changed:
        changed = False
        for r, c in land:
            for dr, dc in STEPS:
                other = label.get((r + dr, c + dc))
                if other is not None and other < label[(r, c)]:
                    label[(r, c)] = other
                    changed = True
    # Spread the sea in from a frame around the map until nothing changes.
    frame = [(r, c) for r in range(-1, m + 1) for c in range(-1, n + 1)]
    sea = {(r, c) for r, c in frame if r in (-1, m) or c in (-1, n)}
    changed = True
    while changed:
        changed = False
        for r, c in frame:
            if (r, c) in sea or (r, c) in label:
                continue
            if any((r + dr, c + dc) in sea for dr, dc in STEPS):
                sea.add((r, c))
                changed = True
    totals = {first: 0 for first in sorted(set(label.values()))}
    sea_total = 0
    for r, c in land:
        for dr, dc in STEPS:
            across = (r + dr, c + dc)
            totals[label[(r, c)]] += across not in label
            sea_total += across in sea
    return list(totals.values()), sea_total


def snake(rows, cols):
    """Return one winding path of land, one cell wide. rows must be odd."""
    grid = []
    for r in range(rows):
        if r % 2 == 0:
            grid.append("1" * cols)
        elif r % 4 == 1:
            grid.append("0" * (cols - 1) + "1")
        else:
            grid.append("1" + "0" * (cols - 1))
    return grid


class BaseProblem(unittest.TestCase):
    def check(self, grid, expected):
        self.assertEqual(tuple(count_islands_and_coastline(grid)), expected)
        self.assertEqual(
            tuple(count_islands_and_coastline_from_rows(iter(grid))), expected
        )

    def test_source_sample_with_corrected_answer(self):
        self.check(SAMPLE, (2, 16))

    def test_all_water(self):
        self.check(["000", "000"], (0, 0))

    def test_corner_contact_does_not_join(self):
        self.check(["10", "01"], (2, 8))
        self.check(["01", "10"], (2, 8))

    def test_lake_shore_counts(self):
        self.check(RING, (1, 16))

    def test_single_cells(self):
        self.check(["1"], (1, 4))
        self.check(["0"], (0, 0))

    def test_single_row_and_column(self):
        self.check(["1101"], (2, 10))
        self.check(["1", "1", "0", "1"], (2, 10))

    def test_opposite_edges_do_not_wrap(self):
        self.check(["101", "000", "101"], (4, 16))
        self.check(["001", "100"], (2, 8))

    def test_full_rectangle(self):
        self.check(["11111"] * 3, (1, 16))

    def test_arms_that_join_late(self):
        self.check(["10101", "10101", "11111"], (1, 24))
        self.check(["11111", "10101", "10101"], (1, 24))

    def test_island_inside_a_lake(self):
        grid = ["11111", "10001", "10101", "10001", "11111"]
        self.check(grid, (2, 36))

    def test_two_combs_that_interlock(self):
        # The second island reaches up beside the teeth of the first and never touches it.
        grid = ["1111111", "1010100", "1010101", "0000001", "1111111"]
        self.check(grid, (2, 48))

    def test_groups_that_join_twice(self):
        # Several vertical contacts link runs that are already one group. A counter
        # that drops at every contact would give a wrong island count.
        self.check(["1111", "1011", "1101", "1111"], (1, 24))

    def test_grid_is_not_changed(self):
        grid = list(SAMPLE)
        count_islands_and_coastline(grid)
        island_coastlines(grid)
        sea_coastline(grid)
        self.assertEqual(grid, SAMPLE)

    def test_tuple_of_rows(self):
        self.check(tuple(SAMPLE), (2, 16))


class PerIsland(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(island_coastlines(SAMPLE), [8, 8])

    def test_order_is_reading_order_of_first_cell(self):
        # First cells are (0, 2), (0, 4) and (1, 0).
        grid = ["00101", "10101", "00100"]
        self.assertEqual(island_coastlines(grid), [8, 6, 4])

    def test_no_land(self):
        self.assertEqual(island_coastlines(["00"]), [])


class SeaCoastline(unittest.TestCase):
    def test_no_lake_matches_base(self):
        self.assertEqual(sea_coastline(SAMPLE), 16)

    def test_lake_shore_is_left_out(self):
        self.assertEqual(sea_coastline(RING), 12)

    def test_open_bay_counts(self):
        self.assertEqual(sea_coastline(["111", "101", "101"]), 16)

    def test_corner_gap_does_not_open_a_lake(self):
        # The center meets the sea cell (0, 0) only at a corner.
        self.assertEqual(sea_coastline(["011", "101", "111"]), 12)

    def test_island_in_lake_adds_nothing(self):
        grid = ["11111", "10001", "10101", "10001", "11111"]
        self.assertEqual(sea_coastline(grid), 20)

    def test_small_grids(self):
        self.assertEqual(sea_coastline(["0"]), 0)
        self.assertEqual(sea_coastline(["1"]), 4)


class TextFormat(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(solve_text("3 4\n1100\n1001\n0011\n"), "2 16")

    def test_no_final_newline_and_extra_blanks(self):
        self.assertEqual(solve_text("\n 2 2 \r\n10\r\n\n 01 "), "2 8")

    def test_bad_text(self):
        bad = [
            "",
            "3\n111",
            "1 2 3\n11",
            "2 2\n10",
            "1 2\n10\n01",
            "1 3\n10",
            "2 2\n10\n011",
            "0 0",
            "0 2",
            "1 0\n1",
            "-1 2\n10",
            "a 2\n10",
            "\u0661 2\n10",  # Arabic-Indic digit one
            "1 2\n12",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)


class BadGrids(unittest.TestCase):
    def test_every_function_rejects_bad_grids(self):
        functions = (
            count_islands_and_coastline,
            island_coastlines,
            sea_coastline,
            count_islands_and_coastline_from_rows,
        )
        bad = [
            [],
            [""],
            ["", ""],
            ["10", "1"],
            ["1", "10"],
            ["1x"],
            ["1 0"],
            ["12"],
            ["\u0661\u0660"],
            [[1, 0]],
            ["10", None],
            "101",
        ]
        for function in functions:
            for grid in bad:
                with self.subTest(function=function.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid)


class RandomAndLarge(unittest.TestCase):
    def test_random_grids_match_brute_force(self):
        rng = random.Random(15)
        for trial in range(1500):
            m, n = rng.randint(1, 7), rng.randint(1, 7)
            density = rng.choice((0.3, 0.5, 0.65, 0.8))
            grid = [
                "".join("1" if rng.random() < density else "0" for _ in range(n))
                for _ in range(m)
            ]
            lengths, sea_total = brute_force(grid)
            pair = (len(lengths), sum(lengths))
            with self.subTest(grid=grid):
                self.assertEqual(island_coastlines(grid), lengths)
                self.assertEqual(tuple(count_islands_and_coastline(grid)), pair)
                self.assertEqual(
                    tuple(count_islands_and_coastline_from_rows(iter(grid))), pair
                )
                self.assertEqual(sea_coastline(grid), sea_total)
                self.assertEqual(solve_text("\n".join([f"{m} {n}", *grid])),
                                 f"{pair[0]} {pair[1]}")

    def test_largest_full_grid(self):
        self.assertEqual(
            tuple(count_islands_and_coastline(["1" * 1000] * 1000)), (1, 4000)
        )

    def test_long_winding_island(self):
        # A path of k cells has k - 1 shared sides, so its coastline is 2k + 2.
        grid = snake(301, 300)
        cells = sum(row.count("1") for row in grid)
        expected = (1, 2 * cells + 2)
        self.assertEqual(tuple(count_islands_and_coastline(grid)), expected)
        self.assertEqual(
            tuple(count_islands_and_coastline_from_rows(iter(grid))), expected
        )
        self.assertEqual(sea_coastline(grid), 2 * cells + 2)

    def test_row_stream_uses_little_memory(self):
        # 40,000 rows make 20,000 separate islands of two cells each.
        def rows():
            for r in range(40_000):
                yield "0110" if r % 2 == 0 else "0000"

        tracemalloc.start()
        try:
            result = count_islands_and_coastline_from_rows(rows())
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(tuple(result), (20_000, 120_000))
        self.assertLess(peak, 200_000)


if __name__ == "__main__":
    unittest.main()
