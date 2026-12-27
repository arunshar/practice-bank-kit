"""Tests for w018. They use only the public names of the solution module."""

import copy
import random
import unittest
import weakref

from solution import (
    count_by_direction,
    count_fertile_pyramids,
    count_from_rows,
    count_with_min_height,
    parse_land,
    solve,
)

SOURCE_TEXT = "2 4\n0 1 1 0\n1 1 1 1\n"

# (grid, upright, inverted)
CASES = [
    ([[0, 1, 1, 0], [1, 1, 1, 1]], 2, 0),  # the source example
    ([[1, 1, 1], [0, 1, 0]], 0, 1),
    ([[0, 0, 1, 0, 0], [0, 1, 1, 1, 0], [1, 1, 1, 1, 1]], 5, 1),
    ([[0, 1, 0], [1, 0, 1]], 0, 0),
    ([[1, 1], [1, 1], [1, 1]], 0, 0),
    ([[1]], 0, 0),
    ([[0]], 0, 0),
    ([[1, 1, 1, 1, 1]], 0, 0),
    ([[1], [1], [1]], 0, 0),
    ([[1, 1, 1], [1, 1, 1]], 1, 1),
    ([[1] * 5 for _ in range(3)], 7, 7),
    # Each lower corner of the base matters.
    ([[0, 1, 0], [0, 1, 1]], 0, 0),
    ([[0, 1, 0], [1, 1, 0]], 0, 0),
    # The apex itself must be fertile.
    ([[0, 0, 0], [1, 1, 1]], 0, 0),
    # A hole in the middle of the third row leaves only height 2 on top.
    ([[0, 0, 1, 0, 0], [0, 1, 1, 1, 0], [1, 1, 0, 1, 1]], 1, 0),
]


def brute(grid, min_height=2):
    """Check every cell of every candidate pyramid, straight from the rules."""
    m, n = len(grid), len(grid[0])
    counts = []
    for step in (1, -1):  # 1 grows downward (upright), -1 grows upward
        count = 0
        for r in range(m):
            for c in range(n):
                for height in range(min_height, m + 1):
                    cells = [
                        (r + step * k, x)
                        for k in range(height)
                        for x in range(c - k, c + k + 1)
                    ]
                    if all(
                        0 <= y < m and 0 <= x < n and grid[y][x] == 1
                        for y, x in cells
                    ):
                        count += 1
        counts.append(count)
    return tuple(counts)


def full_field_answer(m, n):
    """Each apex in a full field is limited only by the borders."""
    return 2 * sum(min(r, c, n - 1 - c) for r in range(m) for c in range(n))


class ExampleTests(unittest.TestCase):
    def test_cases_in_every_form(self):
        for grid, upright, inverted in CASES:
            with self.subTest(grid=grid):
                self.assertEqual(count_fertile_pyramids(grid), upright + inverted)
                self.assertEqual(count_by_direction(grid), (upright, inverted))
                self.assertEqual(count_from_rows(iter(grid)), upright + inverted)
                self.assertEqual(count_with_min_height(grid, 2), upright + inverted)

    def test_source_text(self):
        self.assertEqual(parse_land(SOURCE_TEXT), [[0, 1, 1, 0], [1, 1, 1, 1]])
        self.assertEqual(solve(SOURCE_TEXT), "2")

    def test_min_height(self):
        grid = [[0, 0, 1, 0, 0], [0, 1, 1, 1, 0], [1, 1, 1, 1, 1]]
        self.assertEqual(count_with_min_height(grid, 3), 1)
        self.assertEqual(count_with_min_height(grid, 4), 0)
        self.assertEqual(count_with_min_height([[1] * 5] * 3, 3), 2)

    def test_input_is_unchanged(self):
        grid = [[0, 1, 1, 0], [1, 1, 1, 1]]
        before = copy.deepcopy(grid)
        count_fertile_pyramids(grid)
        count_by_direction(grid)
        count_with_min_height(grid, 2)
        count_from_rows(grid)
        self.assertEqual(grid, before)

    def test_tuples_are_accepted(self):
        self.assertEqual(count_fertile_pyramids(((1, 1, 1), (0, 1, 0))), 1)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(500):
            m, n = rng.randint(1, 6), rng.randint(1, 9)
            density = rng.choice([0.5, 0.8, 0.9, 1.0])
            grid = [
                [1 if rng.random() < density else 0 for _ in range(n)]
                for _ in range(m)
            ]
            expected = brute(grid)
            self.assertEqual(count_by_direction(grid), expected, grid)
            self.assertEqual(count_fertile_pyramids(grid), sum(expected), grid)
            self.assertEqual(count_from_rows(iter(grid)), sum(expected), grid)
            limit = rng.randint(2, 4)
            self.assertEqual(
                count_with_min_height(grid, limit), sum(brute(grid, limit)), grid
            )

    def test_flipping_swaps_the_directions(self):
        rng = random.Random(2088)
        grid = [[int(rng.random() < 0.9) for _ in range(40)] for _ in range(30)]
        upright, inverted = count_by_direction(grid)
        self.assertEqual(count_by_direction(grid[::-1]), (inverted, upright))
        self.assertEqual(
            count_by_direction([row[::-1] for row in grid]), (upright, inverted)
        )


class AdversarialTests(unittest.TestCase):
    def test_one_barren_cell_at_every_position(self):
        # One hole must remove exactly the pyramids that contain it.
        for r in range(6):
            for c in range(11):
                grid = [[1] * 11 for _ in range(6)]
                grid[r][c] = 0
                with self.subTest(r=r, c=c):
                    self.assertEqual(count_by_direction(grid), brute(grid))
                    self.assertEqual(count_from_rows(iter(grid)), sum(brute(grid)))

    def test_single_tall_pyramid(self):
        # The upright count has a closed form: apexes at depth k, 2k + 1 per row.
        height = 30
        width = 2 * height - 1
        grid = [
            [1 if abs(c - height + 1) <= r else 0 for c in range(width)]
            for r in range(height)
        ]
        upright = sum((2 * k + 1) * (height - 1 - k) for k in range(height))
        self.assertEqual(count_by_direction(grid)[0], upright)
        self.assertEqual(count_by_direction(grid[::-1])[1], upright)
        self.assertEqual(count_from_rows(grid), sum(count_by_direction(grid)))
        self.assertEqual(count_with_min_height(grid, height), 1)
        self.assertEqual(count_with_min_height(grid, height + 1), 0)

    def test_tall_fields_against_brute_force(self):
        rng = random.Random(181)
        for _ in range(60):
            m, n = rng.randint(7, 12), rng.randint(3, 7)
            grid = [[int(rng.random() < 0.93) for _ in range(n)] for _ in range(m)]
            self.assertEqual(count_by_direction(grid), brute(grid), grid)
            self.assertEqual(count_from_rows(iter(grid)), sum(brute(grid)), grid)


class LargeTests(unittest.TestCase):
    def test_full_field_at_the_limits(self):
        grid = [[1] * 1000 for _ in range(1000)]
        self.assertEqual(count_fertile_pyramids(grid), full_field_answer(1000, 1000))

    def test_full_row_stream_at_the_limits(self):
        rows = ([1] * 1000 for _ in range(1000))
        self.assertEqual(count_from_rows(rows), full_field_answer(1000, 1000))

    def test_row_stream_is_not_stored(self):
        class Row(list):
            """A list that can be weakly referenced."""

        seen = []
        most_alive = 0

        def produce():
            nonlocal most_alive
            for _ in range(60):
                row = Row([1] * 7)
                seen.append(weakref.ref(row))
                yield row
                del row
                alive = sum(ref() is not None for ref in seen)
                most_alive = max(most_alive, alive)

        self.assertEqual(count_from_rows(produce()), full_field_answer(60, 7))
        self.assertLessEqual(most_alive, 5)

    def test_long_thin_fields(self):
        self.assertEqual(count_fertile_pyramids([[1] * 3] * 5000), 2 * 4999)
        self.assertEqual(count_fertile_pyramids([[1] * 5000] * 2), 2 * 4998)


class ValidationTests(unittest.TestCase):
    def test_bad_grids(self):
        bad = [
            [],
            [[]],
            [[], []],
            [[1, 0], [1]],
            [[1], [1, 0]],
            [[1, 2]],
            [[-1, 1]],
            [[True, 1]],
            [[1.0, 1]],
            [["1", 1]],
            [[None]],
        ]
        for grid in bad:
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    count_fertile_pyramids(grid)
                with self.assertRaises(ValueError):
                    count_by_direction(grid)
                with self.assertRaises(ValueError):
                    count_with_min_height(grid, 2)
                with self.assertRaises(ValueError):
                    count_from_rows(iter(grid))

    def test_bad_min_height(self):
        for value in (1, 0, -3, 2.0, True, "2", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    count_with_min_height([[1, 1, 1], [1, 1, 1]], value)

    def test_blank_lines_are_skipped(self):
        self.assertEqual(parse_land("\n1 2\n\n 1  0 \n\n"), [[1, 0]])

    def test_bad_text(self):
        bad = [
            "",
            "  \n",
            "2\n1\n1\n",
            "1 1 1\n1\n",
            "0 1\n",
            "1 0\n",
            "-1 1\n1\n",
            "+1 1\n1\n",
            "a 1\n1\n",
            "\u0661 1\n1\n",  # an Arabic-Indic digit one
            "\u00b2 1\n1\n1\n",  # a superscript two
            "2 1\n1\n",
            "1 1\n1\n1\n",
            "1 2\n1\n",
            "1 2\n1 1 1\n",
            "1 1\n2\n",
            "1 1\n-1\n",
            "1 1\n01\n",
            "1 1\n\u0661\n",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_land(text)
                with self.assertRaises(ValueError):
                    solve(text)


if __name__ == "__main__":
    unittest.main()
