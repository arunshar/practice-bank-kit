"""Tests for s082: number of islands."""

import copy
import random
import unittest

from solution import (
    Grouping,
    count_islands,
    count_islands_from_text,
    count_islands_with_grouping,
    counts_as_land_appears,
)


def cells(*rows):
    """Turn strings such as "101" into rows of one-character strings."""
    return [list(row) for row in rows]


def brute_force(grid):
    """Spread the smallest label over each island until nothing changes."""
    label = {
        (r, c): (r, c)
        for r, row in enumerate(grid)
        for c, cell in enumerate(row)
        if cell == "1"
    }
    changed = True
    while changed:
        changed = False
        for r, c in label:
            for other in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if other in label and label[other] < label[r, c]:
                    label[r, c] = label[other]
                    changed = True
    return len(set(label.values()))


class GridTests(unittest.TestCase):
    """Every case runs against both counting functions."""

    def check(self, grid, expected):
        for count in (count_islands, count_islands_with_grouping):
            with self.subTest(function=count.__name__):
                self.assertEqual(count(grid), expected)

    def test_source_example(self):
        self.check(cells("11110", "11010", "11000", "00000"), 1)

    def test_example_with_a_diagonal_chain(self):
        self.check(cells("1001", "0101", "0010"), 4)

    def test_several_shapes(self):
        self.check(cells("11001", "11001", "00100", "00011"), 4)

    def test_single_cell(self):
        self.check([["0"]], 0)
        self.check([["1"]], 1)

    def test_corner_contact_does_not_join(self):
        self.check(cells("10", "01"), 2)
        self.check(cells("01", "10"), 2)

    def test_one_row_and_one_column(self):
        self.check(cells("1011011"), 3)
        self.check(cells("1", "1", "0", "1"), 2)

    def test_row_end_does_not_join_next_row_start(self):
        self.check(cells("001", "100"), 2)

    def test_opposite_borders_do_not_join(self):
        self.check(cells("101"), 2)
        self.check(cells("1", "0", "1"), 2)

    def test_block_with_a_cycle(self):
        self.check(cells("111", "101", "111"), 1)

    def test_island_inside_a_lake(self):
        self.check(cells("11111", "10001", "10101", "10001", "11111"), 2)

    def test_arms_that_meet_late(self):
        self.check(cells("10101", "10101", "11111"), 1)
        self.check(cells("0001", "0101", "1111"), 1)

    def test_comb_that_only_the_last_row_joins(self):
        teeth = ["10" * 20 + "1"] * 30
        self.check(cells(*teeth), 21)
        self.check(cells(*teeth, "1" * 41), 1)
        self.check(cells("1" * 41, *teeth), 1)

    def test_empty_grids(self):
        self.check([], 0)
        self.check([[]], 0)

    def test_full_grid_at_the_size_limit(self):
        self.check([["1"] * 300 for _ in range(300)], 1)

    def test_checkerboard_at_the_size_limit(self):
        grid = [["1" if (r + c) % 2 == 0 else "0" for c in range(300)] for r in range(300)]
        self.check(grid, 45_000)

    def test_long_winding_island(self):
        grid = []
        for r in range(99):
            if r % 2 == 0:
                grid.append(["1"] * 100)
            else:
                row = ["0"] * 100
                row[99 if r % 4 == 1 else 0] = "1"
                grid.append(row)
        self.check(grid, 1)

    def test_spiral_island_with_a_separate_center(self):
        self.check(cells("1111111", "0000001", "1111101", "1000101", "1010101",
                         "1000001", "1111111"), 2)

    def test_rows_may_be_strings_or_tuples(self):
        self.check(("110", "001"), 2)
        self.check((("1", "0"), ("1", "1")), 1)

    def test_last_row_and_last_column_are_scanned(self):
        self.check(cells("000", "001"), 1)
        self.check(cells("001", "001", "110"), 2)

    def test_input_is_not_changed(self):
        grid = cells("110", "011")
        before = copy.deepcopy(grid)
        self.check(grid, 1)
        self.assertEqual(grid, before)

    def test_bad_grids(self):
        bad = [
            [["1", "0"], ["1"]],
            [["1"], ["1", "0"]],
            [[], ["1"]],
            [[1, 0]],
            [["2"]],
            [["11"]],
            [[""]],
            [["\u0661"]],  # A non-ASCII digit one.
            [["0", "0"], ["0", None]],
        ]
        for count in (count_islands, count_islands_with_grouping):
            for grid in bad:
                with self.subTest(function=count.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        count(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(600):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            density = rng.choice([0.3, 0.5, 0.6, 0.8])
            grid = [
                ["1" if rng.random() < density else "0" for _ in range(cols)]
                for _ in range(rows)
            ]
            self.check(grid, brute_force(grid))


class TextTests(unittest.TestCase):
    def test_source_example(self):
        text = "4 5\n11110\n11010\n11000\n00000\n"
        self.assertEqual(count_islands_from_text(text), 1)

    def test_rows_with_spaces(self):
        text = "3 4\n1 0 0 1\n0 1 0 1\n0 0 1 0"
        self.assertEqual(count_islands_from_text(text), 4)

    def test_mixed_spacing_and_line_endings(self):
        text = "\n 2   3 \r\n1 01\r\n\r\n\t0\t1 0 \r\n\r\n"
        self.assertEqual(count_islands_from_text(text), 3)

    def test_smallest_maps(self):
        self.assertEqual(count_islands_from_text("1 1\n0"), 0)
        self.assertEqual(count_islands_from_text("1 1\n1"), 1)

    def test_bad_text(self):
        bad = [
            "",
            " \n\n",
            "2\n1\n1",  # One number on the first line.
            "1 1 1\n1",  # Three numbers on the first line.
            "0 1",
            "1 0\n",
            "-1 1\n1",
            "+1 1\n1",
            "\u0661 1\n1",  # A non-ASCII digit one.
            "a 1\n1",
            "2 2\n10",  # Too few rows.
            "1 2\n10\n01",  # Too many rows.
            "1 2\n1",  # A short row.
            "1 2\n101",  # A long row.
            "2 2\n1\n101",  # The right total with uneven rows.
            "1 2\n12",
            "1 2\n1\u0661",
            "1 2\n1,0",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                count_islands_from_text(text)

    def test_random_against_brute_force(self):
        rng = random.Random(82)
        for _ in range(200):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            grid = [[rng.choice("01") for _ in range(cols)] for _ in range(rows)]
            lines = [rng.choice(["", " "]).join(row) for row in grid]
            text = "\n".join([f"{rows} {cols}", *lines])
            self.assertEqual(count_islands_from_text(text), brute_force(grid))


class GroupingTests(unittest.TestCase):
    def test_starts_with_single_items(self):
        groups = Grouping(4)
        self.assertEqual(groups.group_count, 4)
        self.assertEqual([groups.find(i) for i in range(4)], [0, 1, 2, 3])

    def test_union_result_and_count(self):
        groups = Grouping(5)
        self.assertIs(groups.union(0, 1), True)
        self.assertIs(groups.union(2, 3), True)
        self.assertIs(groups.union(1, 0), False)
        self.assertIs(groups.union(4, 4), False)
        self.assertEqual(groups.group_count, 3)
        self.assertIs(groups.union(1, 3), True)
        self.assertIs(groups.union(0, 2), False)
        self.assertEqual(groups.group_count, 2)
        self.assertEqual(len({groups.find(i) for i in range(4)}), 1)
        self.assertNotEqual(groups.find(4), groups.find(0))

    def test_empty(self):
        self.assertEqual(Grouping(0).group_count, 0)

    def test_bad_values(self):
        for size in (-1, 1.5, "3", None, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                Grouping(size)
        groups = Grouping(3)
        for item in (-1, 3, 1.0, "0", None, True):
            with self.subTest(item=item):
                with self.assertRaises(ValueError):
                    groups.find(item)
                with self.assertRaises(ValueError):
                    groups.union(0, item)
                with self.assertRaises(ValueError):
                    groups.union(item, 0)
        self.assertEqual(groups.group_count, 3)

    def test_long_chains_in_both_directions(self):
        size = 50_000
        for order in (range(size - 1), range(size - 2, -1, -1)):
            for flip in (False, True):
                groups = Grouping(size)
                for i in order:
                    pair = (i + 1, i) if flip else (i, i + 1)
                    self.assertTrue(groups.union(*pair))
                self.assertEqual(groups.group_count, 1)
                self.assertEqual(groups.find(0), groups.find(size - 1))

    def test_random_against_plain_sets(self):
        rng = random.Random(33)
        for _ in range(150):
            size = rng.randint(1, 12)
            groups = Grouping(size)
            plain = [{i} for i in range(size)]
            for _ in range(15):
                a, b = rng.randrange(size), rng.randrange(size)
                merged = plain[a] is not plain[b]
                self.assertIs(groups.union(a, b), merged)
                if merged:
                    joined = plain[a] | plain[b]
                    for item in joined:
                        plain[item] = joined
                self.assertEqual(groups.group_count, len({id(s) for s in plain}))
                for x in range(size):
                    self.assertIn(groups.find(x), plain[x])
                    for y in range(size):
                        self.assertEqual(
                            groups.find(x) == groups.find(y), plain[x] is plain[y]
                        )


class LandAppearsTests(unittest.TestCase):
    def test_example(self):
        positions = [(0, 0), (0, 1), (1, 2), (2, 1), (1, 1)]
        self.assertEqual(counts_as_land_appears(3, 3, positions), [1, 1, 2, 3, 1])

    def test_no_positions(self):
        self.assertEqual(counts_as_land_appears(2, 2, []), [])

    def test_repeated_position(self):
        self.assertEqual(
            counts_as_land_appears(1, 3, [(0, 0), (0, 0), (0, 2), (0, 0)]), [1, 1, 2, 2]
        )

    def test_one_cell_joins_four_islands(self):
        positions = [(0, 1), (1, 0), (1, 2), (2, 1), (1, 1)]
        self.assertEqual(counts_as_land_appears(3, 3, positions), [1, 2, 3, 4, 1])

    def test_closing_a_ring_and_filling_it_keeps_one_island(self):
        ring = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
        self.assertEqual(counts_as_land_appears(3, 3, ring + [(1, 1)]), [1] * 9)

    def test_row_end_does_not_join_next_row_start(self):
        self.assertEqual(counts_as_land_appears(2, 3, [(0, 2), (1, 0)]), [1, 2])

    def test_bad_values(self):
        for rows, cols in ((0, 1), (1, 0), (-1, 2), (1.0, 2), (True, 2)):
            with self.subTest(rows=rows, cols=cols), self.assertRaises(ValueError):
                counts_as_land_appears(rows, cols, [])
        for position in ((-1, 0), (0, -1), (2, 0), (0, 3), (0.0, 0), (0, True)):
            with self.subTest(position=position), self.assertRaises(ValueError):
                counts_as_land_appears(2, 3, [position])

    def test_random_against_brute_force(self):
        rng = random.Random(333)
        for _ in range(150):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            positions = [
                (rng.randrange(rows), rng.randrange(cols)) for _ in range(20)
            ]
            grid = [["0"] * cols for _ in range(rows)]
            expected = []
            for r, c in positions:
                grid[r][c] = "1"
                expected.append(brute_force(grid))
            self.assertEqual(counts_as_land_appears(rows, cols, positions), expected)


if __name__ == "__main__":
    unittest.main()
