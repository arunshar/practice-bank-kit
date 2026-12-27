"""Tests for p094. Run: practicebank test p094 --target solution"""

import random
import threading
import unittest

from solution import LiveImage, min_area


def scan_box(cells):
    """Box around a collection of (row, col) pairs, or None."""
    if not cells:
        return None
    rows = [r for r, _ in cells]
    cols = [c for _, c in cells]
    return min(rows), max(rows), min(cols), max(cols)


def random_region(rng, rows, cols):
    """Grow one connected region and return its set of cells."""
    region = {(rng.randrange(rows), rng.randrange(cols))}
    for _ in range(rng.randint(0, rows * cols)):
        r, c = rng.choice(sorted(region))
        dr, dc = rng.choice([(0, 1), (1, 0), (0, -1), (-1, 0)])
        if 0 <= r + dr < rows and 0 <= c + dc < cols:
            region.add((r + dr, c + dc))
    return region


def draw(region, rows, cols):
    return ["".join("1" if (r, c) in region else "0" for c in range(cols))
            for r in range(rows)]


class CountingRow:
    """A row that counts how many of its cells are read."""

    reads = 0

    def __init__(self, text):
        self.text = text

    def __len__(self):
        return len(self.text)

    def __getitem__(self, index):
        CountingRow.reads += 1
        return self.text[index]


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(min_area(["0010", "0110", "0100"], 0, 2), 6)

    def test_example_2(self):
        self.assertEqual(min_area(["000", "010", "000"], 1, 1), 1)

    def test_example_3_hole(self):
        self.assertEqual(min_area(["111", "101", "111"], 2, 0), 9)


class EdgeTests(unittest.TestCase):
    def test_single_cell(self):
        self.assertEqual(min_area(["1"], 0, 0), 1)

    def test_one_row_and_one_column(self):
        self.assertEqual(min_area(["0011100"], 0, 4), 3)
        self.assertEqual(min_area(["0", "1", "1", "0"], 1, 0), 2)

    def test_region_touches_every_border(self):
        self.assertEqual(min_area(["010", "111", "010"], 1, 1), 9)

    def test_rows_as_lists(self):
        self.assertEqual(min_area([["0", "1"], ["0", "1"]], 1, 1), 2)

    def test_bad_input(self):
        for image, row, col in (([], 0, 0), ([""], 0, 0), (["01"], 0, 0),
                                (["01"], 0, 2), (["01"], 1, 1),
                                (["01"], 0, -1), (["01"], -1, 1)):
            with self.subTest(image=image, row=row, col=col):
                with self.assertRaises(ValueError):
                    min_area(image, row, col)


class RandomTests(unittest.TestCase):
    def test_against_full_scan_from_every_black_cell(self):
        rng = random.Random(302)
        for _ in range(400):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            region = random_region(rng, rows, cols)
            image = draw(region, rows, cols)
            top, bottom, left, right = scan_box(region)
            expected = (bottom - top + 1) * (right - left + 1)
            for r, c in region:
                self.assertEqual(min_area(image, r, c), expected, image)


class CostTests(unittest.TestCase):
    def test_reads_few_cells_of_a_large_grid(self):
        size = 2000
        # A plus sign: one long row and one long column that cross.
        line = "0" * 100 + "1" * 1500 + "0" * 400
        dot = "0" * 900 + "1" + "0" * 1099
        blank = "0" * size
        image = [CountingRow(line if r == 700 else dot if 50 <= r < 1800 else blank)
                 for r in range(size)]
        CountingRow.reads = 0
        self.assertEqual(min_area(image, 700, 900), 1750 * 1500)
        self.assertLess(CountingRow.reads, size * size * 3 // 100)


class LiveImageTests(unittest.TestCase):
    def test_grow_shrink_and_empty(self):
        live = LiveImage(4, 5)
        self.assertIsNone(live.bounding_box())
        live.set_pixel(1, 1, True)
        self.assertEqual(live.bounding_box(), (1, 1, 1, 1))
        live.set_pixel(3, 4, True)
        self.assertEqual(live.bounding_box(), (1, 3, 1, 4))
        live.set_pixel(1, 1, False)
        self.assertEqual(live.bounding_box(), (3, 3, 4, 4))
        live.set_pixel(3, 4, False)
        self.assertIsNone(live.bounding_box())

    def test_repeated_color_changes_nothing(self):
        live = LiveImage(2, 2)
        live.set_pixel(0, 0, False)
        self.assertIsNone(live.bounding_box())
        live.set_pixel(0, 0, True)
        live.set_pixel(0, 0, True)
        live.set_pixel(0, 0, False)
        self.assertIsNone(live.bounding_box())

    def test_bad_sizes_and_positions(self):
        for size in ((0, 1), (1, 0), (-1, 3)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                LiveImage(*size)
        live = LiveImage(2, 3)
        for cell in ((2, 0), (0, 3), (-1, 0), (0, -1)):
            with self.subTest(cell=cell), self.assertRaises(IndexError):
                live.set_pixel(*cell, True)

    def test_random_changes_against_scan(self):
        rng = random.Random(94)
        for _ in range(100):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            live, black = LiveImage(rows, cols), set()
            for _ in range(80):
                cell = rng.randrange(rows), rng.randrange(cols)
                color = rng.random() < 0.45
                live.set_pixel(*cell, color)
                (black.add if color else black.discard)(cell)
                self.assertEqual(live.bounding_box(), scan_box(black))

    def test_threads(self):
        live = LiveImage(8, 40)
        # The corners stay black, so every correct snapshot is the full box.
        live.set_pixel(0, 0, True)
        live.set_pixel(7, 39, True)
        stop, bad, errors = threading.Event(), [], []

        def read():
            while not stop.is_set():
                box = live.bounding_box()
                if box != (0, 7, 0, 39):
                    bad.append(box)
                    return

        def write(row):
            try:
                for _ in range(30):
                    for c in range(1, 39):
                        live.set_pixel(row, c, True)
                    for c in range(1, 39):
                        live.set_pixel(row, c, False)
            except Exception as exc:  # reported in the main thread
                errors.append(exc)

        readers = [threading.Thread(target=read) for _ in range(2)]
        writers = [threading.Thread(target=write, args=(r,)) for r in range(8)]
        for t in readers + writers:
            t.start()
        for t in writers:
            t.join()
        stop.set()
        for t in readers:
            t.join()
        self.assertEqual((bad, errors), ([], []))
        # Every count must have returned to zero apart from the corners.
        live.set_pixel(0, 0, False)
        self.assertEqual(live.bounding_box(), (7, 7, 39, 39))
        live.set_pixel(7, 39, False)
        self.assertIsNone(live.bounding_box())


if __name__ == "__main__":
    unittest.main()
