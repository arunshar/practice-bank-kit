"""Tests for w054. They import only public names from the solution module."""

import random
import unittest

from solution import SquareRegionTracker, count_all_squares, count_square_regions


def grid(*rows):
    """Turn a picture into a cell map. A dot is an empty cell."""
    return {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."}


def block(x0, y0, side, color="A"):
    return {(x0 + i, y0 + j): color for i in range(side) for j in range(side)}


def brute_blocks(cells):
    """Every one-color block as (color, set of its cells), by direct checking."""
    for (x, y), color in cells.items():
        side = 1
        while True:
            square = {(x + i, y + j) for i in range(side) for j in range(side)}
            if any(cells.get(c) != color for c in square):
                break
            yield color, square
            side += 1


def brute_regions(cells):
    """A block is a whole region when no same-color cell touches it from outside."""
    total = 0
    for color, square in brute_blocks(cells):
        outside = {
            (x + dx, y + dy)
            for x, y in square
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        } - square
        total += all(cells.get(c) != color for c in outside)
    return total


# picture, square regions, all squares
EXAMPLES = [
    (("AA", "AA"), 1, 5),
    (("AA", "A."), 0, 3),
    (("AAA", "AAA"), 0, 8),
    (("AAA", "A.A", "AAA"), 0, 8),
    (("AAA", "ABA", "AAA"), 1, 9),
    (("A.", ".A"), 2, 2),
    (("AABB", "AABB", "CDDD"), 3, 14),
    (("AAA", "AAA", "AAA"), 1, 14),
]


class CountTests(unittest.TestCase):
    def test_examples(self):
        for rows, regions, every in EXAMPLES:
            with self.subTest(rows=rows):
                self.assertEqual(count_square_regions(grid(*rows)), regions)
                self.assertEqual(count_all_squares(grid(*rows)), every)

    def test_map_form_of_first_example(self):
        cells = {(0, 0): "A", (1, 0): "A", (0, 1): "A", (1, 1): "A"}
        self.assertEqual(count_square_regions(cells), 1)

    def test_empty(self):
        self.assertEqual(count_square_regions({}), 0)
        self.assertEqual(count_all_squares({}), 0)

    def test_sparse_and_negative_coordinates(self):
        far = {(0, 0): "A", (10**12, -(10**12)): "B"}
        self.assertEqual(count_square_regions(far), 2)
        self.assertEqual(count_all_squares(far), 2)
        self.assertEqual(count_square_regions(block(-7, -3, 3)), 1)
        self.assertEqual(count_all_squares(block(-7, -3, 3)), 14)

    def test_square_box_with_a_gap_is_not_a_square(self):
        self.assertEqual(count_square_regions(grid("AAA", "AA.", "AAA")), 0)

    def test_colors_are_case_sensitive_and_not_limited(self):
        self.assertEqual(count_square_regions(grid("Aa")), 2)
        self.assertEqual(count_square_regions({(0, 0): "teal", (1, 0): "teal"}), 0)

    def test_one_extra_neighbor_spoils_the_square(self):
        for extra in ((-1, 0), (2, 1), (0, -1), (1, 2)):
            cells = block(0, 0, 2)
            cells[extra] = "A"
            with self.subTest(extra=extra):
                self.assertEqual(count_square_regions(cells), 0)

    def test_long_region_does_not_recurse(self):
        line = {(i, 0): "A" for i in range(20000)}
        self.assertEqual(count_square_regions(line), 0)
        self.assertEqual(count_all_squares(line), 20000)

    def test_large_block(self):
        self.assertEqual(count_square_regions(block(0, 0, 100)), 1)
        self.assertEqual(count_all_squares(block(0, 0, 100)), 100 * 101 * 201 // 6)

    def test_input_unchanged(self):
        cells = grid("AA", "AB")
        before = dict(cells)
        count_square_regions(cells)
        count_all_squares(cells)
        self.assertEqual(cells, before)

    def test_invalid_input(self):
        bad = [
            {(0,): "A"},
            {(0, 0, 0): "A"},
            {(0.0, 0): "A"},
            {(True, 0): "A"},
            {"00": "A"},
            {(0, 0): ""},
            {(0, 0): None},
            {(0, 0): 1},
        ]
        for cells in bad:
            for func in (count_square_regions, count_all_squares):
                with self.subTest(cells=cells, func=func.__name__):
                    with self.assertRaises(ValueError):
                        func(cells)


class TrackerTests(unittest.TestCase):
    def test_growing_square(self):
        tracker = SquareRegionTracker()
        self.assertEqual(tracker.count(), 0)
        seen = []
        for x, y in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0)):
            tracker.add(x, y, "A")
            seen.append(tracker.count())
        self.assertEqual(seen, [1, 0, 0, 1, 0])

    def test_merge_of_two_squares(self):
        tracker = SquareRegionTracker()
        tracker.add(0, 0, "A")
        tracker.add(2, 0, "A")
        self.assertEqual(tracker.count(), 2)
        tracker.add(1, 0, "A")
        self.assertEqual(tracker.count(), 0)

    def test_repeat_and_recolor(self):
        tracker = SquareRegionTracker()
        tracker.add(-5, -5, "A")
        tracker.add(-5, -5, "A")
        self.assertEqual(tracker.count(), 1)
        with self.assertRaises(ValueError):
            tracker.add(-5, -5, "B")
        self.assertEqual(tracker.count(), 1)

    def test_invalid_add_leaves_state(self):
        tracker = SquareRegionTracker()
        for args in ((0.5, 0, "A"), (0, False, "A"), (0, 0, "")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                tracker.add(*args)
        self.assertEqual(tracker.count(), 0)


class AdversarialTests(unittest.TestCase):
    def test_ring_then_center(self):
        tracker = SquareRegionTracker()
        for x in range(3):
            for y in range(3):
                if (x, y) != (1, 1):
                    tracker.add(x, y, "A")
        self.assertEqual(tracker.count(), 0)
        tracker.add(1, 1, "A")  # four neighbors, all already in one group
        self.assertEqual(tracker.count(), 1)

    def test_checkerboard(self):
        cells = {(x, y): "AB"[(x + y) % 2] for x in range(-9, 9) for y in range(-9, 9)}
        self.assertEqual(count_square_regions(cells), 324)
        self.assertEqual(count_all_squares(cells), 324)

    def test_long_dependency_chain_in_any_insert_order(self):
        cells = {(i, j): "A" for i in range(20000) for j in range(2)}
        backwards = dict(reversed(list(cells.items())))
        for each in (cells, backwards):
            self.assertEqual(count_all_squares(each), 40000 + 19999)
            self.assertEqual(count_square_regions(each), 0)

    def test_block_across_zero_far_from_origin(self):
        cells = block(-1, -1, 2)
        cells.update(block(-(10**20), 10**20, 3, "B"))
        self.assertEqual(count_square_regions(cells), 2)
        self.assertEqual(count_all_squares(cells), 5 + 14)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(54)
        for trial in range(1500):
            width, height = rng.randint(1, 6), rng.randint(1, 6)
            colors = "ABC"[: rng.randint(1, 3)]
            fill = rng.random()
            cells = {
                (x - 2, y - 2): rng.choice(colors)
                for x in range(width)
                for y in range(height)
                if rng.random() < fill
            }
            with self.subTest(trial=trial, cells=cells):
                self.assertEqual(count_square_regions(cells), brute_regions(cells))
                self.assertEqual(count_all_squares(cells), sum(1 for _ in brute_blocks(cells)))
                order = list(cells)
                rng.shuffle(order)
                tracker = SquareRegionTracker()
                added = {}
                for cell in order:
                    tracker.add(*cell, cells[cell])
                    added[cell] = cells[cell]
                    self.assertEqual(tracker.count(), brute_regions(added))


if __name__ == "__main__":
    unittest.main()
