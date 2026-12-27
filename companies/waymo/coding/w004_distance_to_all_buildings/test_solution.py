"""Tests for w004. Run with: practicebank test w004 --target solution"""
import copy
import random
import unittest

from solution import (best_house_cells, shortest_total_distance,
                      shortest_total_distance_open)


def brute_totals(grid):
    """Walk outward from every empty cell and keep those that touch all buildings."""
    cells = {(r, c): v for r, row in enumerate(grid) for c, v in enumerate(row)}
    buildings = {p for p, v in cells.items() if v == 1}
    out = {}
    for house in sorted(p for p, v in cells.items() if v == 0):
        dist = {house: 0}
        layer = [house]
        while layer:
            following = []
            for r, c in layer:
                for p in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if p in cells and p not in dist and cells[p] != 2:
                        dist[p] = dist[(r, c)] + 1
                        if cells[p] == 0:  # a building ends the route
                            following.append(p)
            layer = following
        if buildings <= dist.keys():
            out[house] = sum(dist[b] for b in buildings)
    return out


def brute_open(grid):
    cells = [(r, c, v) for r, row in enumerate(grid) for c, v in enumerate(row)]
    return min((sum(abs(r - a) + abs(c - b) for a, b, w in cells if w == 1)
                for r, c, v in cells if v == 0), default=-1)


def random_grid(rng, max_side, weights):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    return [rng.choices((0, 1, 2), weights, k=cols) for _ in range(rows)]


class Examples(unittest.TestCase):
    def test_example_1_two_buildings(self):
        self.assertEqual(shortest_total_distance([[1, 0, 0], [0, 0, 0], [0, 0, 1]]), 4)

    def test_example_2_walled_off_cell(self):
        self.assertEqual(shortest_total_distance([[0, 1, 0, 0, 1]]), 3)

    def test_example_3_split_map(self):
        self.assertEqual(shortest_total_distance([[1, 0, 2], [0, 2, 0], [2, 0, 1]]), -1)

    def test_example_4_detour(self):
        self.assertEqual(shortest_total_distance([[1, 2, 1], [0, 2, 0], [0, 0, 0]]), 6)

    def test_example_5_enclosed_building(self):
        self.assertEqual(shortest_total_distance([[1, 1], [0, 1]]), -1)


class EdgeCases(unittest.TestCase):
    def test_touching_house_is_at_distance_one(self):
        self.assertEqual(shortest_total_distance([[1, 0]]), 1)
        self.assertEqual(shortest_total_distance([[0], [1]]), 1)

    def test_diagonal_is_not_a_step(self):
        self.assertEqual(shortest_total_distance([[1, 2], [2, 0]]), -1)

    def test_no_empty_cell(self):
        for grid in ([[1]], [[2]], [[1, 2], [2, 1]]):
            self.assertEqual(shortest_total_distance(grid), -1)

    def test_no_buildings(self):
        self.assertEqual(shortest_total_distance([[2, 0]]), 0)

    def test_routes_do_not_wrap_around_the_border(self):
        self.assertEqual(shortest_total_distance([[1, 2, 0]]), -1)
        self.assertEqual(shortest_total_distance([[1], [2], [0]]), -1)

    def test_routes_do_not_cross_buildings(self):
        self.assertEqual(shortest_total_distance([[0, 1, 1, 0]]), -1)

    def test_last_building_unreachable(self):
        self.assertEqual(shortest_total_distance([[1, 0, 1, 2, 1]]), -1)

    def test_house_between_four_buildings(self):
        self.assertEqual(shortest_total_distance([[2, 1, 2], [1, 0, 1], [2, 1, 2]]), 4)

    def test_lowest_partial_sum_does_not_win(self):
        # The top left cell touches two buildings but never reaches the third one.
        grid = [[0, 1, 0, 0, 0],
                [1, 2, 0, 2, 1],
                [0, 0, 0, 2, 2]]
        self.assertEqual(shortest_total_distance(grid), 9)
        self.assertEqual(best_house_cells(grid), [(0, 2)])

    def test_building_order_does_not_matter(self):
        # The first building in reading order sees both sides, and the last one sees only one.
        grid = [[0, 0, 1, 0, 0],
                [0, 2, 2, 2, 1]]
        flipped = [row[::-1] for row in grid[::-1]]
        self.assertEqual(shortest_total_distance(grid), 3)
        self.assertEqual(shortest_total_distance(flipped), 3)

    def test_input_is_unchanged(self):
        grid = [[1, 0, 2], [0, 0, 1]]
        before = copy.deepcopy(grid)
        shortest_total_distance(grid)
        best_house_cells(grid)
        shortest_total_distance_open(grid)
        self.assertEqual(grid, before)

    def test_bad_grids(self):
        bad = ([], [[]], [[0, 1], [0]], [[0], [0, 1]], [[0, -1]], [[0, 3]],
               [[0, "1"]], [[0, None]], [[0, True]], [[0, 1.0]])
        for solve in (shortest_total_distance, best_house_cells, shortest_total_distance_open):
            for grid in bad:
                with self.subTest(solve=solve.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        solve(grid)


class Variants(unittest.TestCase):
    def test_best_cells_lists_all_ties(self):
        self.assertEqual(best_house_cells([[0, 1, 0, 0, 1]]), [(0, 2), (0, 3)])
        self.assertEqual(best_house_cells([[1, 0, 0], [0, 0, 0], [0, 0, 1]]),
                         [(0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1)])

    def test_best_cells_after_detour(self):
        self.assertEqual(best_house_cells([[1, 2, 1], [0, 2, 0], [0, 0, 0]]),
                         [(1, 0), (1, 2), (2, 0), (2, 1), (2, 2)])

    def test_best_cells_single_winner(self):
        self.assertEqual(best_house_cells([[2, 1, 0], [1, 0, 0], [0, 0, 0]]), [(1, 1)])

    def test_best_cells_without_answer_or_buildings(self):
        self.assertEqual(best_house_cells([[1, 2, 0]]), [])
        self.assertEqual(best_house_cells([[0, 2, 0]]), [(0, 0), (0, 2)])

    def test_open_routes_cross_everything(self):
        self.assertEqual(shortest_total_distance_open([[1, 2, 0]]), 2)
        self.assertEqual(shortest_total_distance_open([[1, 1], [0, 1]]), 4)

    def test_open_edges(self):
        self.assertEqual(shortest_total_distance_open([[1, 2]]), -1)
        self.assertEqual(shortest_total_distance_open([[2, 0]]), 0)


class RandomAndLarge(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(4)
        solved = failed = 0
        for trial in range(2500):
            weights = rng.choice(((8, 1, 1), (5, 2, 2), (3, 3, 1), (6, 1, 3)))
            grid = random_grid(rng, 6, weights)
            totals = brute_totals(grid)
            best = min(totals.values(), default=-1)
            solved += best > 0
            failed += best == -1
            with self.subTest(grid=grid):
                self.assertEqual(shortest_total_distance(grid), best)
                self.assertEqual(best_house_cells(grid),
                                 [p for p, v in totals.items() if v == best])
                self.assertEqual(shortest_total_distance_open(grid), brute_open(grid))
        # The sample must exercise both outcomes.
        self.assertGreater(solved, 300)
        self.assertGreater(failed, 300)

    def test_long_corridor(self):
        n = 20000
        self.assertEqual(shortest_total_distance([[1] + [0] * n + [1]]), n + 1)

    def test_large_open_grid(self):
        side = 100
        grid = [[0] * side for _ in range(side)]
        rng = random.Random(17)
        for spot in rng.sample(range(side * side), 20):
            grid[spot // side][spot % side] = 1
        # Isolated buildings may still force small detours, so compare with a bound.
        answer = shortest_total_distance(grid)
        self.assertGreaterEqual(answer, shortest_total_distance_open(grid))


if __name__ == "__main__":
    unittest.main()
