import random
import unittest

from solution import (
    count_inland_lakes,
    enclosed_water_area,
    enclosed_water_area_by_rows,
    enclosed_water_area_diagonal,
    inland_lake_areas,
    solve,
)

SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
CORNERS = ((1, 1), (1, -1), (-1, 1), (-1, -1))

TWO_PONDS = ["11111", "10101", "11111"]
RING_LAKE = ["11111", "10001", "10101", "10001", "11111"]
CORNER_CHAIN = ["0111", "1011", "1101", "1111"]


def one_shot(grid):
    """An iterator that can be read only once."""
    return (row for row in grid)


def brute_lakes(grid, steps):
    """Spread 'sea' and then lake labels by repeated full passes."""
    water = {(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == "0"}
    sea = {(r, c) for r, c in water
           if r in (0, len(grid) - 1) or c in (0, len(grid[0]) - 1)}
    changed = True
    while changed:
        changed = False
        for r, c in water - sea:
            if any((r + dr, c + dc) in sea for dr, dc in steps):
                sea.add((r, c))
                changed = True
    label = {cell: cell for cell in water - sea}
    changed = True
    while changed:
        changed = False
        for r, c in label:
            for dr, dc in steps:
                other = label.get((r + dr, c + dc))
                if other is not None and other < label[(r, c)]:
                    label[(r, c)] = other
                    changed = True
    values = list(label.values())
    return sorted((values.count(v) for v in set(values)), reverse=True)


class SourceExampleTests(unittest.TestCase):
    def test_source_example_as_raw_input(self):
        self.assertEqual(solve("3 3\n111\n101\n111\n"), 1)

    def test_source_example_as_grid(self):
        self.assertEqual(enclosed_water_area(["111", "101", "111"]), 1)


class BaseTests(unittest.TestCase):
    def test_table_examples(self):
        cases = [
            (TWO_PONDS, 2),
            (RING_LAKE, 8),
            (["101", "101", "111"], 0),
            (CORNER_CHAIN, 2),
            (["000", "000", "000"], 0),
        ]
        for grid, expected in cases:
            with self.subTest(grid=grid):
                self.assertEqual(enclosed_water_area(grid), expected)
                self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), expected)

    def test_each_edge_drains_a_channel(self):
        for grid in (["101", "101", "111"],      # top
                     ["111", "101", "101"],      # bottom
                     ["111", "001", "111"],      # left
                     ["111", "100", "111"]):     # right
            with self.subTest(grid=grid):
                self.assertEqual(enclosed_water_area(grid), 0)
                self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 0)

    def test_lake_beside_edge_water(self):
        # The lake at (2, 1) sits near edge water but shares no side with it.
        grid = ["1111", "1110", "1011", "1111"]
        self.assertEqual(enclosed_water_area(grid), 1)
        self.assertEqual(enclosed_water_area_diagonal(grid), 1)
        self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 1)

    def test_arms_that_join_late(self):
        grid = ["1111111", "1010101", "1010101", "1000001", "1111111"]
        self.assertEqual(enclosed_water_area(grid), 11)
        self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 11)
        self.assertEqual(count_inland_lakes(grid), 1)

    def test_one_arm_reaches_the_top_after_the_join(self):
        grid = ["1111101", "1010101", "1010101", "1000001", "1111111"]
        self.assertEqual(enclosed_water_area(grid), 0)
        self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 0)

    def test_thin_and_tiny_grids(self):
        for grid in (["0"], ["1"], ["000"], ["0", "0", "0"], ["101"], ["10", "01"],
                     ["111", "111"]):
            with self.subTest(grid=grid):
                self.assertEqual(enclosed_water_area(grid), 0)
                self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 0)

    def test_empty_grid(self):
        for grid in ([], [""], ["", ""]):
            with self.subTest(grid=grid):
                self.assertEqual(enclosed_water_area(grid), 0)
                self.assertEqual(enclosed_water_area_diagonal(grid), 0)
                self.assertEqual(inland_lake_areas(grid), [])
                self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 0)

    def test_input_is_not_changed(self):
        grid = list(RING_LAKE)
        enclosed_water_area(grid)
        inland_lake_areas(grid)
        self.assertEqual(grid, RING_LAKE)

    def test_bad_grids(self):
        bad = [["11", "1"], ["1", "11"], ["12"], ["1a"], ["1 "], ["\u0661"], ["\uff10"],
               [[1, 0]], ["11", 10], "111"]
        functions = (enclosed_water_area, enclosed_water_area_diagonal,
                     inland_lake_areas, count_inland_lakes, enclosed_water_area_by_rows)
        for grid in bad:
            for function in functions:
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_large_lake_needs_no_deep_recursion(self):
        n = 1000
        grid = ["1" * n] + ["1" + "0" * (n - 2) + "1"] * (n - 2) + ["1" * n]
        self.assertEqual(enclosed_water_area(grid), (n - 2) ** 2)
        self.assertEqual(inland_lake_areas(grid), [(n - 2) ** 2])
        # Here the large region is open sea.
        self.assertEqual(enclosed_water_area(["0" * n] * n), 0)

    def test_long_narrow_input_by_rows(self):
        rows = ["11111"] + ["10001"] * 5000 + ["11111"]
        self.assertEqual(enclosed_water_area_by_rows(one_shot(rows)), 15000)


class RawInputTests(unittest.TestCase):
    def test_blank_lines_and_spaces_are_ignored(self):
        self.assertEqual(solve("\n 3 3 \r\n111\r\n101\r\n111\r\n\n"), 1)

    def test_rows_before_columns(self):
        self.assertEqual(solve("3 5\n11111\n10101\n11111"), 2)

    def test_bad_input(self):
        bad = ["", "3", "0 3", "3 0", "-1 3\n111", "1 -3\n111", "+1 3\n111", "1.0 3\n111",
               "\u0663 3\n111\n101\n111", "2 3\n111", "1 3\n111\n111", "1 4\n111",
               "1 3\n1x1", "5 3\n111\n101\n111"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)


class VariantTests(unittest.TestCase):
    def test_count_and_areas(self):
        self.assertEqual(count_inland_lakes(TWO_PONDS), 2)
        self.assertEqual(count_inland_lakes(RING_LAKE), 1)
        grid = ["1111111", "1011001", "1111001", "1111111"]
        self.assertEqual(inland_lake_areas(grid), [4, 1])
        self.assertEqual(inland_lake_areas(["000"]), [])

    def test_diagonal(self):
        self.assertEqual(enclosed_water_area_diagonal(CORNER_CHAIN), 0)
        self.assertEqual(enclosed_water_area_diagonal(["111", "101", "111"]), 1)
        # A leak through each of the four corners of the grid.
        for grid in (["011", "101", "111"], ["110", "101", "111"],
                     ["111", "101", "011"], ["111", "101", "110"]):
            with self.subTest(grid=grid):
                self.assertEqual(enclosed_water_area(grid), 1)
                self.assertEqual(enclosed_water_area_diagonal(grid), 0)


class AdversarialTests(unittest.TestCase):
    def test_each_row_needs_its_own_line(self):
        for text in ("3 1 1 0 1", "3 3\n111 101 111", "3\n3\n111\n101\n111",
                     "3 3 111\n101\n111"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_missing_row_value(self):
        with self.assertRaises(ValueError):
            enclosed_water_area([None])

    def test_two_lakes_split_by_a_late_wall(self):
        # One arm of the left group reaches the last row, the right one does not.
        grid = ["11111", "10101", "10111", "10111"]
        self.assertEqual(enclosed_water_area(grid), 1)
        self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), 1)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(93)
        nonzero = 0
        for _ in range(1500):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            share = rng.choice((0.3, 0.5, 0.65, 0.8))
            grid = ["".join("1" if rng.random() < share else "0" for _ in range(cols))
                    for _ in range(rows)]
            areas = brute_lakes(grid, SIDES)
            nonzero += bool(areas)
            self.assertEqual(enclosed_water_area(grid), sum(areas), grid)
            self.assertEqual(enclosed_water_area_by_rows(one_shot(grid)), sum(areas), grid)
            self.assertEqual(inland_lake_areas(grid), areas, grid)
            self.assertEqual(count_inland_lakes(grid), len(areas), grid)
            self.assertEqual(enclosed_water_area_diagonal(grid),
                             sum(brute_lakes(grid, SIDES + CORNERS)), grid)
        self.assertGreater(nonzero, 300)


if __name__ == "__main__":
    unittest.main()
