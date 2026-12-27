"""Tests for u004. The 3 by 3 example comes from the source, and the rest are our own."""
import itertools
import random
import tracemalloc
import unittest

from solution import (
    IslandMap,
    largest_island_sizes,
    num_islands,
    num_islands2,
    rounds_to_infect,
    solve_text,
)

SOURCE = [[0, 0], [0, 1], [1, 2], [2, 1]]
RING = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]


def brute_sizes(land):
    """Sizes of all islands, found by searching the whole set of land again."""
    left, sizes = set(land), []
    while left:
        todo, size = [left.pop()], 0
        while todo:
            r, c = todo.pop()
            size += 1
            for cell in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if cell in left:
                    left.remove(cell)
                    todo.append(cell)
        sizes.append(size)
    return sizes


def brute(positions):
    """(counts, largest sizes) after each prefix of the positions."""
    counts, largest = [], []
    for i in range(len(positions)):
        sizes = brute_sizes({tuple(p) for p in positions[: i + 1]})
        counts.append(len(sizes))
        largest.append(max(sizes))
    return counts, largest


def brute_rounds(grid):
    """Replay every round on a full copy of the grid."""
    now, rounds = [list(row) for row in grid], 0
    while True:
        nxt = [row[:] for row in now]
        for r, row in enumerate(now):
            for c, cell in enumerate(row):
                near = [now[x][y] for x, y in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                        if 0 <= x < len(now) and 0 <= y < len(row)]
                if cell == 1 and 2 in near:
                    nxt[r][c] = 2
        if nxt == now:
            return -1 if any(1 in row for row in now) else rounds
        now, rounds = nxt, rounds + 1


class CountTests(unittest.TestCase):
    def check(self, m, n, positions, counts, largest):
        self.assertEqual(num_islands2(m, n, positions), counts)
        self.assertEqual(largest_island_sizes(m, n, positions), largest)

    def test_source_example(self):
        self.check(3, 3, SOURCE, [1, 1, 2, 3], [1, 2, 2, 2])

    def test_center_joins_three_islands(self):
        self.check(3, 3, SOURCE + [[1, 1]], [1, 1, 2, 3, 1], [1, 2, 2, 2, 5])

    def test_center_joins_four_islands(self):
        self.check(3, 3, [(0, 1), (1, 0), (1, 2), (2, 1), (1, 1)], [1, 2, 3, 4, 1], [1, 1, 1, 1, 5])

    def test_no_positions(self):
        self.check(2, 2, [], [], [])

    def test_repeated_positions(self):
        self.check(1, 3, [(0, 0), (0, 0), (0, 2), (0, 1), (0, 1), (0, 0)],
                   [1, 1, 2, 1, 1, 1], [1, 1, 1, 3, 3, 3])

    def test_one_cell_map(self):
        self.check(1, 1, [(0, 0), (0, 0)], [1, 1], [1, 1])

    def test_corner_touch_does_not_join(self):
        self.check(2, 2, [(0, 0), (1, 1)], [1, 2], [1, 1])
        self.check(2, 2, [(0, 1), (1, 0)], [1, 2], [1, 1])

    def test_row_end_does_not_touch_the_next_row_start(self):
        self.check(3, 3, [(0, 2), (1, 0)], [1, 2], [1, 1])
        self.check(3, 3, [(1, 0), (0, 2)], [1, 2], [1, 1])

    def test_opposite_borders_do_not_touch(self):
        self.check(3, 3, [(0, 0), (0, 2), (2, 0), (2, 2)], [1, 2, 3, 4], [1, 1, 1, 1])

    def test_corners_that_join_later(self):
        self.check(2, 3, [(0, 0), (0, 2), (1, 2), (1, 0), (1, 1)], [1, 2, 2, 2, 1], [1, 1, 2, 2, 5])

    def test_closing_a_ring_lowers_nothing(self):
        self.check(3, 3, RING, [1] * 8, [1, 2, 3, 4, 5, 6, 7, 8])
        self.check(3, 3, RING + [(1, 1)], [1] * 9, [1, 2, 3, 4, 5, 6, 7, 8, 9])

    def test_one_cell_closes_a_ring_and_joins_another_island(self):
        # The last cell touches the C-shaped island twice and the single cell once.
        shape = [(0, 1), (0, 0), (1, 0), (2, 0), (2, 1)]
        self.check(3, 3, shape + [(1, 2), (1, 1)], [1, 1, 1, 1, 1, 2, 1], [1, 2, 3, 4, 5, 5, 7])

    def test_two_large_islands_join_through_their_ends(self):
        n = 50
        top, low = [(0, c) for c in range(n)], [(2, c) for c in range(n)]
        counts, sizes = [1] * n + [2] * n + [1], list(range(1, n + 1)) + [n] * n + [2 * n + 1]
        self.check(3, n, top + low + [(1, n - 1)], counts, sizes)

    def test_older_island_can_stay_the_largest(self):
        self.check(1, 7, [(0, 0), (0, 1), (0, 2), (0, 4), (0, 5)], [1, 1, 1, 2, 2], [1, 2, 3, 3, 3])

    def test_tall_and_wide_maps(self):
        self.check(4, 1, [(0, 0), (2, 0), (3, 0), (1, 0)], [1, 2, 2, 1], [1, 1, 2, 4])
        self.check(1, 4, [(0, 0), (0, 2), (0, 3), (0, 1)], [1, 2, 2, 1], [1, 1, 2, 4])

    def test_every_order_on_a_small_map(self):
        cells = [(r, c) for r in range(2) for c in range(3)]
        for order in itertools.permutations(cells):
            self.check(2, 3, order, *brute(order))

    def test_random_against_brute_force(self):
        rng = random.Random(305)
        for _ in range(1500):
            m, n = rng.randint(1, 6), rng.randint(1, 6)
            positions = [(rng.randrange(m), rng.randrange(n)) for _ in range(rng.randint(0, 30))]
            self.check(m, n, positions, *brute(positions))

    def test_any_iterable_and_input_unchanged(self):
        self.assertEqual(num_islands2(3, 3, iter(SOURCE)), [1, 1, 2, 3])
        positions = [[0, 0], [0, 1]]
        num_islands2(1, 2, positions)
        self.assertEqual(positions, [[0, 0], [0, 1]])


class LimitTests(unittest.TestCase):
    def test_huge_map_needs_little_memory(self):
        side = 100_000
        positions = [(0, 0), (side - 1, side - 1), (side - 1, side - 2), (0, side - 1), (1, 0)]
        tracemalloc.start()
        try:
            self.assertEqual(num_islands2(side, side, positions), [1, 2, 2, 3, 3])
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 100_000)

    def test_long_path_of_200000_cells(self):
        k = 200_000
        for cells in (range(k), range(k - 1, -1, -1)):
            line = [(0, c) for c in cells]
            self.assertEqual(num_islands2(1, k, line), [1] * k)
        # Every second cell first, and then the gaps between them.
        order = [(0, c) for c in range(0, k, 2)] + [(0, c) for c in range(1, k, 2)]
        half = k // 2
        expected = list(range(1, half + 1)) + list(range(half - 1, 0, -1)) + [1]
        self.assertEqual(num_islands2(1, k, order), expected)


class BadInputTests(unittest.TestCase):
    def test_bad_map_sizes(self):
        for size in (0, -1, 2.0, "3", None, True):
            for m, n in ((size, 2), (2, size)):
                with self.subTest(m=m, n=n):
                    with self.assertRaises(ValueError):
                        num_islands2(m, n, [])
                    with self.assertRaises(ValueError):
                        IslandMap(m, n)

    def test_bad_positions(self):
        for bad in ((-1, 0), (0, -1), (2, 0), (0, 3), (0,), (0, 0, 0), 5, None, (0.0, 0), ("0", 0),
                    (0, None), (True, 0), (0, False)):
            for run in (num_islands2, largest_island_sizes):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        run(2, 3, [(0, 0), bad])


class IslandMapTests(unittest.TestCase):
    def test_step_by_step(self):
        island_map = IslandMap(3, 3)
        self.assertEqual((island_map.count(), island_map.largest()), (0, 0))
        self.assertEqual([island_map.add_land(r, c) for r, c in SOURCE], [1, 1, 2, 3])
        self.assertEqual((island_map.count(), island_map.largest()), (3, 2))

    def test_bad_cell_changes_nothing(self):
        island_map = IslandMap(2, 2)
        island_map.add_land(0, 0)
        for r, c in ((-1, 0), (0, -1), (2, 0), (0, 2), (0, 1.0)):
            with self.assertRaises(ValueError):
                island_map.add_land(r, c)
            self.assertEqual((island_map.count(), island_map.largest()), (1, 1))
        self.assertEqual(island_map.add_land(0, 1), 1)
        self.assertEqual(island_map.largest(), 2)

    def test_two_maps_are_independent(self):
        first, second = IslandMap(2, 2), IslandMap(2, 2)
        first.add_land(0, 0)
        self.assertEqual((second.count(), second.largest()), (0, 0))


class TextTests(unittest.TestCase):
    def test_source_example_in_both_layouts(self):
        self.assertEqual(solve_text("3 3 4\n0 0\n0 1\n1 2\n2 1\n"), "1 1 2 3")
        self.assertEqual(solve_text("3 3\n4\n0 0\n0 1\n1 2\n2 1\n"), "1 1 2 3")

    def test_zero_operations(self):
        self.assertEqual(solve_text("3 3 0"), "")

    def test_bad_text(self):
        for text in ("", "3 3", "3 3 1", "3 3 1\n0", "3 3 1\n0 0 0", "3 3 0\n0 0", "0 3 0",
                     "3 3 1\n-1 0", "3 3 1\n+1 0", "3 3 1\n3 0", "3 3 1\n0 x",
                     "\u0663 3 0", "3 \u00b2 0", "3 3 1\n0 1_0"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class FinishedGridTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(num_islands(["11000", "11000", "00100", "00011"]), 3)
        self.assertEqual(num_islands([["1", "0"], ["0", "1"]]), 2)
        self.assertEqual(num_islands(["111", "101", "111"]), 1)
        self.assertEqual(num_islands(["000"]), 0)
        self.assertEqual(num_islands([]), 0)

    def test_bad_grids(self):
        for grid in ("11", [""], ["1", "11"], ["11", "1"], [[1, 0]], ["12"], ["1\u0661"]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    num_islands(grid)

    def test_random(self):
        rng = random.Random(200)
        for _ in range(500):
            m, n = rng.randint(1, 7), rng.randint(1, 7)
            grid = [[rng.choice("01") for _ in range(n)] for _ in range(m)]
            before = [row[:] for row in grid]
            land = {(r, c) for r in range(m) for c in range(n) if grid[r][c] == "1"}
            self.assertEqual(num_islands(grid), len(brute_sizes(land)), grid)
            self.assertEqual(grid, before)


class SpreadTests(unittest.TestCase):
    def test_examples(self):
        for grid, expected in (
            ([[2, 1, 1], [0, 1, 0], [0, 1, 1]], 4),
            ([[2, 1, 1, 1, 2]], 2),
            ([[2, 0, 1]], -1),
            ([[2, 0], [0, 1]], -1),
            ([[1]], -1),
            ([[2]], 0),
            ([[0, 0]], 0),
            ([], 0),
            ([[]], 0),
        ):
            with self.subTest(grid=grid):
                self.assertEqual(rounds_to_infect(grid), expected)

    def test_bad_grids(self):
        for grid in ([[1, 2], [1]], [[3]], [[-1]], [["1"]], [[True]], [[1.0]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    rounds_to_infect(grid)

    def test_random(self):
        rng = random.Random(994)
        for _ in range(500):
            m, n = rng.randint(1, 6), rng.randint(1, 6)
            grid = [[rng.choice((0, 1, 1, 1, 2)) for _ in range(n)] for _ in range(m)]
            before = [row[:] for row in grid]
            self.assertEqual(rounds_to_infect(grid), brute_rounds(grid), grid)
            self.assertEqual(grid, before)


if __name__ == "__main__":
    unittest.main()
