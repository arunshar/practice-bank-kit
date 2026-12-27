"""Tests for g002. Run: practicebank test g002 --target solution"""

import random
import sys
import unittest

from solution import (
    IslandCounter,
    UnionFind,
    count_lakes,
    island_size_at,
    largest_island,
    num_islands,
    num_islands_streaming,
    num_islands_uf,
    parse_image,
    region_at,
)


# ----------------------------- brute force ---------------------------------
def brute_labels(grid, target, diagonal):
    """Label components by repeated relaxation (no BFS, no union-find)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    label = {}
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == target:
                label[(r, c)] = r * cols + c
    changed = True
    while changed:
        changed = False
        for (r, c) in list(label):
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if (dr, dc) == (0, 0):
                        continue
                    if not diagonal and dr != 0 and dc != 0:
                        continue
                    nb = (r + dr, c + dc)
                    if nb in label and label[nb] < label[(r, c)]:
                        label[(r, c)] = label[nb]
                        changed = True
    return label


def brute_count(grid, diagonal=False, land=1):
    return len(set(brute_labels(grid, land, diagonal).values()))


def brute_lakes(grid, water=0):
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    label = brute_labels(grid, water, False)
    open_sea = {label[(r, c)] for (r, c) in label
                if r in (0, rows - 1) or c in (0, cols - 1)}
    return len(set(label.values()) - open_sea)


def random_grid(rng, rows, cols, p):
    return [[1 if rng.random() < p else 0 for _ in range(cols)] for _ in range(rows)]


# ------------------------------- tests -------------------------------------
class TestExamples(unittest.TestCase):
    def test_example_two_blocks(self):
        g = [[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 1, 1], [0, 0, 1, 1]]
        self.assertEqual(num_islands(g), 2)
        self.assertEqual(num_islands_uf(g), 2)

    def test_example_streaming(self):
        self.assertEqual(num_islands_streaming(2, 2, [[0, 0], [0, 1], [1, 1]]),
                         [1, 1, 1])

    def test_example_diagonal_1(self):
        g = [[1, 1, 0], [0, 1, 0], [0, 0, 1]]
        self.assertEqual(num_islands(g, diagonal=True), 1)
        self.assertEqual(num_islands_uf(g, diagonal=True), 1)
        self.assertEqual(num_islands(g), 2)

    def test_example_diagonal_2(self):
        g = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        self.assertEqual(num_islands(g, diagonal=True), 1)
        self.assertEqual(num_islands_uf(g, diagonal=True), 1)
        self.assertEqual(num_islands(g), 3)


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        for f in (num_islands, num_islands_uf, count_lakes):
            self.assertEqual(f([]), 0)
            self.assertEqual(f([[]]), 0)
        self.assertIsNone(largest_island([]))

    def test_single(self):
        self.assertEqual(num_islands([[1]]), 1)
        self.assertEqual(num_islands([[0]]), 0)
        self.assertEqual(num_islands_uf([[1]]), 1)
        self.assertEqual(num_islands_uf([[0]]), 0)

    def test_all_water_and_all_land(self):
        self.assertEqual(num_islands([[0] * 5 for _ in range(4)]), 0)
        self.assertEqual(num_islands([[1] * 5 for _ in range(4)]), 1)
        self.assertIsNone(largest_island([[0, 0]]))

    def test_checkerboard(self):
        g = [[(r + c) % 2 for c in range(6)] for r in range(6)]
        self.assertEqual(num_islands(g), 18)
        self.assertEqual(num_islands(g, diagonal=True), 1)
        self.assertEqual(num_islands_uf(g, diagonal=True), 1)

    def test_single_row_and_column(self):
        self.assertEqual(num_islands([[1, 0, 1, 1, 0, 1]]), 3)
        self.assertEqual(num_islands([[1], [0], [1], [1]]), 2)

    def test_input_not_mutated(self):
        g = [[1, 1, 0], [0, 1, 1]]
        snapshot = [row[:] for row in g]
        num_islands(g)
        num_islands_uf(g)
        count_lakes(g)
        self.assertEqual(g, snapshot)

    def test_large_no_recursion_error(self):
        n = 1000
        g = [[1] * n for _ in range(n)]
        limit = sys.getrecursionlimit()
        self.assertEqual(num_islands(g), 1)
        self.assertEqual(sys.getrecursionlimit(), limit)

    def test_large_snake_diagonal(self):
        # A long diagonal staircase is one island only under 8-way connectivity.
        n = 300
        g = [[1 if r == c else 0 for c in range(n)] for r in range(n)]
        self.assertEqual(num_islands(g, diagonal=True), 1)
        self.assertEqual(num_islands_uf(g, diagonal=True), 1)
        self.assertEqual(num_islands(g), n)


class TestUnionFind(unittest.TestCase):
    def test_basic(self):
        uf = UnionFind(5)
        self.assertTrue(uf.union(0, 1))
        self.assertFalse(uf.union(1, 0))
        self.assertTrue(uf.union(3, 4))
        self.assertEqual(uf.sets, 3)
        self.assertEqual(uf.find(0), uf.find(1))
        self.assertNotEqual(uf.find(0), uf.find(3))


class TestStreaming(unittest.TestCase):
    def test_duplicate_add(self):
        c = IslandCounter(3, 3)
        self.assertEqual(c.add_land(0, 0), 1)
        self.assertEqual(c.add_land(0, 0), 1)
        self.assertEqual(c.add_land(2, 2), 2)
        self.assertEqual(c.add_land(1, 1), 3)
        self.assertEqual(c.add_land(0, 1), 2)
        self.assertEqual(c.add_land(1, 2), 1)

    def test_merge_four_islands_at_once(self):
        c = IslandCounter(3, 3)
        for p in [(0, 1), (1, 0), (1, 2), (2, 1)]:
            c.add_land(*p)
        self.assertEqual(c.count, 4)
        self.assertEqual(c.add_land(1, 1), 1)

    def test_diagonal_streaming(self):
        self.assertEqual(num_islands_streaming(3, 3, [[0, 0], [1, 1], [2, 2]],
                                               diagonal=True), [1, 1, 1])
        self.assertEqual(num_islands_streaming(3, 3, [[0, 0], [1, 1], [2, 2]]),
                         [1, 2, 3])

    def test_out_of_bounds(self):
        c = IslandCounter(2, 2)
        with self.assertRaises(ValueError):
            c.add_land(2, 0)
        with self.assertRaises(ValueError):
            c.add_land(-1, 0)

    def test_empty_sequence(self):
        self.assertEqual(num_islands_streaming(4, 4, []), [])


class TestLakes(unittest.TestCase):
    def test_one_lake(self):
        g = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        self.assertEqual(count_lakes(g), 1)

    def test_border_water_is_not_lake(self):
        g = [[1, 1, 1], [1, 0, 0], [1, 1, 1]]
        self.assertEqual(count_lakes(g), 0)

    def test_two_lakes_and_one_big_lake(self):
        g = [
            [1, 1, 1, 1, 1, 1, 1],
            [1, 0, 1, 0, 0, 0, 1],
            [1, 1, 1, 0, 1, 0, 1],
            [1, 1, 1, 1, 1, 1, 1],
        ]
        self.assertEqual(count_lakes(g), 2)

    def test_diagonal_leak_under_4way(self):
        # The center water touches the open corner only diagonally.
        g = [[0, 1, 1], [1, 0, 1], [1, 1, 1]]
        self.assertEqual(count_lakes(g), 1)
        self.assertEqual(count_lakes(g, diagonal_water=True), 0)

    def test_no_land(self):
        self.assertEqual(count_lakes([[0, 0], [0, 0]]), 0)


class TestSatellite(unittest.TestCase):
    IMG = parse_image([
        "XX..X",
        "X...X",
        "..X..",
        "XX..X",
    ])

    def test_count_with_x(self):
        self.assertEqual(num_islands(self.IMG, land="X"), 5)
        self.assertEqual(num_islands_uf(self.IMG, land="X"), 5)

    def test_region_at(self):
        self.assertEqual(island_size_at(self.IMG, 0, 0), 3)
        self.assertEqual(region_at(self.IMG, 0, 4), {(0, 4), (1, 4)})
        self.assertEqual(island_size_at(self.IMG, 0, 2), 0)
        self.assertEqual(island_size_at(self.IMG, 2, 2), 1)

    def test_region_at_diagonal(self):
        # Cell (2,2) reaches (3,1) only through a diagonal, which pulls in (3,0).
        self.assertEqual(island_size_at(self.IMG, 2, 2, diagonal=True), 3)

    def test_out_of_bounds(self):
        with self.assertRaises(ValueError):
            region_at(self.IMG, 10, 0)


class TestRandomized(unittest.TestCase):
    def test_static_against_brute(self):
        rng = random.Random(20261211)
        for _ in range(300):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            g = random_grid(rng, rows, cols, rng.choice([0.2, 0.45, 0.7]))
            for diag in (False, True):
                want = brute_count(g, diag)
                self.assertEqual(num_islands(g, diagonal=diag), want)
                self.assertEqual(num_islands_uf(g, diagonal=diag), want)

    def test_streaming_against_brute(self):
        rng = random.Random(7)
        for _ in range(60):
            m, n = rng.randint(1, 6), rng.randint(1, 6)
            positions = [[rng.randrange(m), rng.randrange(n)]
                         for _ in range(rng.randint(0, m * n + 3))]
            for diag in (False, True):
                got = num_islands_streaming(m, n, positions, diagonal=diag)
                grid = [[0] * n for _ in range(m)]
                want = []
                for r, c in positions:
                    grid[r][c] = 1
                    want.append(brute_count(grid, diag))
                self.assertEqual(got, want)

    def test_lakes_against_brute(self):
        rng = random.Random(99)
        for _ in range(300):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            g = random_grid(rng, rows, cols, rng.choice([0.5, 0.7, 0.85]))
            self.assertEqual(count_lakes(g), brute_lakes(g))

    def test_largest_against_brute(self):
        rng = random.Random(3)
        for _ in range(150):
            g = random_grid(rng, rng.randint(1, 7), rng.randint(1, 7), 0.5)
            labels = brute_labels(g, 1, False)
            sizes = {}
            for v in labels.values():
                sizes[v] = sizes.get(v, 0) + 1
            want = max(sizes.values()) if sizes else None
            self.assertEqual(largest_island(g), want)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review: nesting, boundaries and large inputs."""

    def test_island_inside_lake_is_one_lake(self):
        grid = [
            [1, 1, 1, 1, 1],
            [1, 0, 0, 0, 1],
            [1, 0, 1, 0, 1],
            [1, 0, 0, 0, 1],
            [1, 1, 1, 1, 1],
        ]
        self.assertEqual(count_lakes(grid), 1)
        self.assertEqual(num_islands(grid), 2)
        self.assertEqual(num_islands_uf(grid), 2)

    def test_one_by_one_streaming(self):
        self.assertEqual(num_islands_streaming(1, 1, [[0, 0], [0, 0]]), [1, 1])

    def test_large_uf_and_streaming(self):
        n = 400
        grid = [[(r + c) % 2 for c in range(n)] for r in range(n)]
        self.assertEqual(num_islands_uf(grid), n * n // 2)
        self.assertEqual(num_islands_uf(grid, diagonal=True), 1)
        positions = [[r, c] for r in range(n) for c in range(n)]
        self.assertEqual(num_islands_streaming(n, n, positions)[-1], 1)


if __name__ == "__main__":
    unittest.main()
