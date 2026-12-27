"""Tests for a007. Only public names from solution are used."""

import copy
import random
import unittest

from solution import (
    min_steps,
    minutes_to_rot,
    nearest_warehouse_by_drop_off,
    total_delivery_distance,
)

INF = float("inf")


def relaxed_distances(open_cells, source):
    """Distances from source by repeated relaxation until nothing changes."""
    dist = {cell: INF for cell in open_cells}
    dist[source] = 0
    changed = True
    while changed:
        changed = False
        for r, c in open_cells:
            for near in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if dist.get(near, INF) + 1 < dist[r, c]:
                    dist[r, c] = dist[near] + 1
                    changed = True
    return dist


def brute_report(grid):
    """Drop-off -> (distance, warehouse) or None, one warehouse at a time."""
    cells = {(r, c): v for r, row in enumerate(grid) for c, v in enumerate(row)}
    open_cells = [cell for cell, v in cells.items() if v != "#"]
    tables = {
        cell: relaxed_distances(open_cells, cell) for cell, v in cells.items() if v == "W"
    }
    report = {}
    for cell, value in cells.items():
        if value == "D":
            options = [(t[cell], w) for w, t in tables.items() if t[cell] < INF]
            report[cell] = min(options) if options else None
    return report


def brute_total(grid):
    values = brute_report(grid).values()
    return -1 if None in values else sum(v[0] for v in values)


def brute_rot(grid):
    """Simulate minute by minute on full copies of the grid."""
    now = {(r, c): v for r, row in enumerate(grid) for c, v in enumerate(row)}
    minutes = 0
    while 1 in now.values():
        after = dict(now)
        for (r, c), v in now.items():
            near = ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
            if v == 1 and any(now.get(n) == 2 for n in near):
                after[r, c] = 2
        if after == now:
            return -1
        now, minutes = after, minutes + 1
    return minutes


def random_grid(rng, symbols, weights, limit=6):
    cols = rng.randint(1, limit)
    return [
        "".join(rng.choices(symbols, weights, k=cols)) for _ in range(rng.randint(1, limit))
    ]


def snake(size):
    """One corridor that visits every other row. Returns (grid, end cell, steps)."""
    rows = []
    for r in range(size):
        if r % 2 == 0:
            rows.append(["."] * size)
        else:
            wall = ["#"] * size
            wall[-1 if r % 4 == 1 else 0] = "."
            rows.append(wall)
    end = (size - 1, size - 1 if (size - 1) % 4 == 0 else 0)
    full_rows = (size + 1) // 2
    return rows, end, full_rows * (size - 1) + 2 * (full_rows - 1)


class TotalDistance(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(total_delivery_distance(["W..D", ".#..", "D..W"]), 4)
        self.assertEqual(total_delivery_distance(["WD#D"]), -1)
        self.assertEqual(total_delivery_distance(["W#D", "..."]), 4)
        self.assertEqual(total_delivery_distance(["WDD"]), 3)

    def test_nothing_to_deliver(self):
        for grid in (["."], ["#"], ["W"], ["W.", ".#"]):
            self.assertEqual(total_delivery_distance(grid), 0)

    def test_no_warehouse(self):
        self.assertEqual(total_delivery_distance(["D"]), -1)
        self.assertEqual(total_delivery_distance(["D..", "..D"]), -1)

    def test_touching(self):
        self.assertEqual(total_delivery_distance(["WD"]), 1)
        self.assertEqual(total_delivery_distance([".D.", "DWD", ".D."]), 4)

    def test_diagonal_is_not_a_step(self):
        self.assertEqual(total_delivery_distance(["W.", ".D"]), 2)
        self.assertEqual(total_delivery_distance(["W#", "#D"]), -1)

    def test_edges_do_not_wrap(self):
        self.assertEqual(total_delivery_distance(["W...D"]), 4)
        self.assertEqual(total_delivery_distance(["D...W"]), 4)
        self.assertEqual(total_delivery_distance(["W", ".", ".", "D"]), 3)
        self.assertEqual(total_delivery_distance(["W.#D"]), -1)

    def test_route_crosses_another_warehouse_or_drop_off(self):
        self.assertEqual(total_delivery_distance(["DWWD"]), 2)
        self.assertEqual(total_delivery_distance(["W", "D", "D", "D"]), 6)

    def test_equal_distance_counts_once(self):
        self.assertEqual(total_delivery_distance(["W.D.W"]), 2)

    def test_list_rows_and_input_unchanged(self):
        grid = [["W", ".", "D"], ["#", "D", "."]]
        before = copy.deepcopy(grid)
        self.assertEqual(total_delivery_distance(grid), 4)
        self.assertEqual(grid, before)

    def test_bad_grids(self):
        for grid in ([], [""], ["W.", "D"], ["W", "D."], ["WX"], ["wd"], ["W D"]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                total_delivery_distance(grid)

    def test_unusual_cell_values_are_bad_input(self):
        for value in (None, 0, "", "WD", ["W"], {"W"}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                total_delivery_distance([["W", value]])

    def test_one_enclosed_drop_off_spoils_the_total(self):
        grid = ["W.D..", "..###", "D.#D#", "..###"]
        self.assertEqual(total_delivery_distance(grid), -1)
        self.assertEqual(total_delivery_distance(grid[:2] + ["D.#.#", "..###"]), 4)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        unreachable = 0
        for _ in range(600):
            grid = random_grid(rng, "WD#.", (1, 2, 2, 4))
            want = brute_total(grid)
            unreachable += want == -1
            self.assertEqual(total_delivery_distance(grid), want, grid)
        self.assertTrue(50 < unreachable < 550)  # both outcomes are covered

    def test_long_corridor(self):
        rows, end, steps = snake(201)
        rows[0][0] = "W"
        rows[end[0]][end[1]] = "D"
        self.assertEqual(total_delivery_distance(rows), steps)

    def test_many_drop_offs(self):
        size = 250
        grid = ["W" + "D" * (size - 1)] + ["D" * size] * (size - 1)
        want = sum(r + c for r in range(size) for c in range(size))
        self.assertEqual(total_delivery_distance(grid), want)

    def test_many_warehouses(self):
        size = 250
        grid = ["W" * size] + ["D" * size] * (size - 1)
        self.assertEqual(total_delivery_distance(grid), size * size * (size - 1) // 2)


class MinSteps(unittest.TestCase):
    def test_example_and_small_cases(self):
        self.assertEqual(min_steps(["W#D", "..."], (0, 0), (0, 2)), 4)
        self.assertEqual(min_steps(["."], (0, 0), (0, 0)), 0)
        self.assertEqual(min_steps([".#."], (0, 0), (0, 2)), -1)
        self.assertEqual(min_steps(["....."], (0, 0), (0, 4)), 4)

    def test_blocked_ends(self):
        self.assertEqual(min_steps(["#."], (0, 0), (0, 1)), -1)
        self.assertEqual(min_steps([".#"], (0, 0), (0, 1)), -1)
        self.assertEqual(min_steps(["#"], (0, 0), (0, 0)), -1)

    def test_bad_positions(self):
        for bad in ((-1, 0), (0, -1), (2, 0), (0, 3)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_steps(["...", "..."], bad, (0, 0))
                with self.assertRaises(ValueError):
                    min_steps(["...", "..."], (0, 0), bad)

    def test_bad_grids(self):
        for grid in ([], [""], ["..", "."], ["?."]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                min_steps(grid, (0, 0), (0, 0))

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(400):
            grid = random_grid(rng, "WD#.", (1, 1, 3, 5))
            cells = [(r, c) for r in range(len(grid)) for c in range(len(grid[0]))]
            start, target = rng.choice(cells), rng.choice(cells)
            open_cells = [(r, c) for r, c in cells if grid[r][c] != "#"]
            want = -1
            if start in open_cells and target in open_cells:
                steps = relaxed_distances(open_cells, start)[target]
                want = -1 if steps == INF else steps
            self.assertEqual(min_steps(grid, start, target), want, (grid, start, target))

    def test_long_corridor(self):
        rows, end, steps = snake(201)
        self.assertEqual(min_steps(rows, (0, 0), end), steps)


class RottingOranges(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minutes_to_rot([[2, 1, 0], [1, 1, 1]]), 3)
        self.assertEqual(minutes_to_rot([[2, 0, 1]]), -1)

    def test_no_fresh_orange(self):
        self.assertEqual(minutes_to_rot([[0]]), 0)
        self.assertEqual(minutes_to_rot([[2, 2], [0, 2]]), 0)

    def test_only_fresh(self):
        self.assertEqual(minutes_to_rot([[1]]), -1)

    def test_two_starts_and_input_unchanged(self):
        grid = [[2, 1, 1, 1, 2]]
        self.assertEqual(minutes_to_rot(grid), 2)
        self.assertEqual(grid, [[2, 1, 1, 1, 2]])

    def test_bad_grids(self):
        for grid in ([], [[]], [[1, 2], [1]], [[3]], [[-1]], [["1"]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                minutes_to_rot(grid)

    def test_random_against_simulation(self):
        rng = random.Random(13)
        for _ in range(500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            grid = [rng.choices((0, 1, 2), (2, 6, 1), k=cols) for _ in range(rows)]
            self.assertEqual(minutes_to_rot(grid), brute_rot(grid), grid)


class PerDropOffReport(unittest.TestCase):
    def test_mixed_grid(self):
        self.assertEqual(
            nearest_warehouse_by_drop_off(["WD#D"]), {(0, 1): (1, (0, 0)), (0, 3): None}
        )

    def test_tie_prefers_smallest_row_then_column(self):
        self.assertEqual(nearest_warehouse_by_drop_off(["W.D.W"]), {(0, 2): (2, (0, 0))})
        self.assertEqual(
            nearest_warehouse_by_drop_off([".W", "WD"]), {(1, 1): (1, (0, 1))}
        )

    def test_no_drop_off_and_bad_grid(self):
        self.assertEqual(nearest_warehouse_by_drop_off(["W."]), {})
        for grid in ([], ["W.", "D"], ["Wx"]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                nearest_warehouse_by_drop_off(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(500):
            grid = random_grid(rng, "WD#.", (2, 2, 1, 5))
            self.assertEqual(nearest_warehouse_by_drop_off(grid), brute_report(grid), grid)


if __name__ == "__main__":
    unittest.main()
