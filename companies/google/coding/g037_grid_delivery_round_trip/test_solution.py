"""Tests for g037. Run: practicebank test g037 --target solution"""

import random
import unittest
from collections import deque

from solution import (
    astar_distance,
    find_points,
    min_one_way,
    min_round_trip,
    min_round_trip_weighted,
    min_round_trip_with_order,
    parse_input,
    solve_text,
)


def brute_state_bfs(grid, return_to_start=True):
    """Independent brute force: BFS over (cell, visited-mask) states."""
    rows, cols = len(grid), len(grid[0])
    start = None
    idx = {}
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "S":
                start = (r, c)
            elif grid[r][c] == "D":
                idx[(r, c)] = len(idx)
    full = (1 << len(idx)) - 1
    if full == 0:
        return 0
    seen = {(start, 0)}
    q = deque([(start, 0, 0)])
    while q:
        (r, c), mask, d = q.popleft()
        if mask == full and (not return_to_start or (r, c) == start):
            return d
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                nm = mask | (1 << idx[(nr, nc)]) if (nr, nc) in idx else mask
                if ((nr, nc), nm) not in seen:
                    seen.add(((nr, nc), nm))
                    q.append(((nr, nc), nm, d + 1))
    return -1


def random_grid(rng, rows, cols, n_d, wall_p):
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    g = [["#" if rng.random() < wall_p else "." for _ in range(cols)] for _ in range(rows)]
    sr, sc = cells[0]
    g[sr][sc] = "S"
    for r, c in cells[1 : 1 + n_d]:
        g[r][c] = "D"
    return ["".join(row) for row in g]


class TestExamples(unittest.TestCase):
    # The source record gives no worked examples, so these are constructed.
    def test_single_delivery_open(self):
        self.assertEqual(min_round_trip(["S.D", "..."]), 4)

    def test_detour_around_wall(self):
        self.assertEqual(min_round_trip(["S#D", ".#.", "..."]), 12)

    def test_unreachable(self):
        self.assertEqual(min_round_trip(["S#D"]), -1)

    def test_no_deliveries(self):
        self.assertEqual(min_round_trip(["S.."]), 0)

    def test_two_sides(self):
        self.assertEqual(min_round_trip(["D.S.D"]), 8)
        self.assertEqual(min_one_way(["D.S.D"]), 6)

    def test_text_format(self):
        self.assertEqual(solve_text("3 3\nS#D\n.#.\n...\n"), 12)
        self.assertEqual(parse_input("1 3\nS.D"), ["S.D"])


class TestEdges(unittest.TestCase):
    def test_single_cell(self):
        self.assertEqual(min_round_trip(["S"]), 0)
        self.assertEqual(min_one_way(["S"]), 0)

    def test_adjacent_delivery(self):
        self.assertEqual(min_round_trip(["SD"]), 2)

    def test_one_of_many_unreachable(self):
        self.assertEqual(min_round_trip(["D.S#D"]), -1)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            find_points(["..D"])
        with self.assertRaises(ValueError):
            find_points(["S.S"])
        with self.assertRaises(ValueError):
            parse_input("2 3\nS.D")

    def test_ties_order(self):
        # Two symmetric deliveries: either order costs the same.
        cost, order = min_round_trip_with_order(["D.S.D"])
        self.assertEqual(cost, 8)
        self.assertEqual(sorted(order), [(0, 0), (0, 4)])

    def test_order_unreachable_and_empty(self):
        self.assertEqual(min_round_trip_with_order(["S#D"]), (-1, []))
        self.assertEqual(min_round_trip_with_order(["S"]), (0, []))

    def test_large_grid_nine_deliveries(self):
        n = 100
        rows = [["."] * n for _ in range(n)]
        rows[0][0] = "S"
        # All nine deliveries sit on the border, so walking the border is optimal.
        border = [(0, 99), (99, 0), (99, 99), (0, 50), (99, 50), (50, 0), (50, 99), (0, 25), (99, 75)]
        for r, c in border:
            rows[r][c] = "D"
        grid = ["".join(r) for r in rows]
        # Any tour must reach column 99 and row 99 and come back: at least 2*(99+99) = 396.
        self.assertEqual(min_round_trip(grid), 396)
        self.assertEqual(min_round_trip(grid, use_astar=True), 396)

    def test_large_grid_interior_bfs_equals_astar(self):
        n = 100
        rows = [["."] * n for _ in range(n)]
        rows[0][0] = "S"
        for r, c in [(0, 99), (99, 0), (99, 99), (50, 50), (10, 90), (90, 10), (25, 75), (75, 25), (49, 0)]:
            rows[r][c] = "D"
        for r in range(1, 99):
            rows[r][60] = "#"  # a long wall with gaps at rows 0 and 99
        grid = ["".join(r) for r in rows]
        self.assertEqual(min_round_trip(grid), min_round_trip(grid, use_astar=True))
        self.assertGreater(min_round_trip(grid), 396)

    def test_astar_matches_bfs_point(self):
        grid = ["S#....", ".#.##.", "...#D."]
        self.assertEqual(astar_distance(grid, (0, 0), (2, 4)), 12)
        self.assertEqual(astar_distance(grid, (0, 0), (0, 0)), 0)
        self.assertEqual(astar_distance(["S#D"], (0, 0), (0, 2)), -1)

    def test_weighted_unit_equals_base(self):
        grid = ["S#D", ".#.", "..."]
        self.assertEqual(min_round_trip_weighted(grid, lambda ch: 1), 12)

    def test_weighted_costly_cells(self):
        # Entering D costs 5, entering S costs 1: S->D->S costs 5 + 1.
        self.assertEqual(min_round_trip_weighted(["SD"], lambda ch: 5 if ch == "D" else 1), 6)


class TestRandomized(unittest.TestCase):
    def test_against_state_bfs(self):
        rng = random.Random(37)
        for _ in range(300):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            n_d = rng.randint(0, min(5, rows * cols - 1))
            grid = random_grid(rng, rows, cols, n_d, rng.choice([0.0, 0.2, 0.35]))
            self.assertEqual(min_round_trip(grid), brute_state_bfs(grid, True), grid)
            self.assertEqual(min_round_trip(grid, use_astar=True), brute_state_bfs(grid, True), grid)
            self.assertEqual(min_one_way(grid), brute_state_bfs(grid, False), grid)
            cost, order = min_round_trip_with_order(grid)
            self.assertEqual(cost, brute_state_bfs(grid, True), grid)
            if cost > 0:
                self.assertEqual(len(order), n_d)



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def _weighted_brute(self, grid, cost):
        import heapq
        rows, cols = len(grid), len(grid[0])
        start = None
        idx = {}
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == "S":
                    start = (r, c)
                elif grid[r][c] == "D":
                    idx[(r, c)] = len(idx)
        full = (1 << len(idx)) - 1
        best = {(start, 0): 0}
        heap = [(0, start, 0)]
        while heap:
            d, cell, mask = heapq.heappop(heap)
            if d > best.get((cell, mask), float("inf")):
                continue
            if mask == full and cell == start:
                return d
            r, c = cell
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                    nm = mask | (1 << idx[(nr, nc)]) if (nr, nc) in idx else mask
                    nd = d + cost(grid[nr][nc])
                    if nd < best.get(((nr, nc), nm), float("inf")):
                        best[((nr, nc), nm)] = nd
                        heapq.heappush(heap, (nd, (nr, nc), nm))
        return -1

    def test_weighted_asymmetric_against_brute(self):
        # Entering cost makes leg costs asymmetric, so check against a state Dijkstra.
        rng = random.Random(7)
        costs = {".": 1, "S": 1, "D": 1, "m": 5, "t": 3}
        for _ in range(60):
            rows, cols = rng.randint(1, 4), rng.randint(1, 4)
            cells = [rng.choice(".#mtD.") for _ in range(rows * cols)]
            cells[rng.randrange(rows * cols)] = "S"
            grid = ["".join(cells[r * cols:(r + 1) * cols]) for r in range(rows)]
            self.assertEqual(
                min_round_trip_weighted(grid, lambda ch: costs[ch]),
                self._weighted_brute(grid, lambda ch: costs[ch]),
                grid,
            )

    def test_enclosed_start(self):
        self.assertEqual(min_round_trip(["###", "#S#", "###"]), 0)
        self.assertEqual(min_round_trip(["####D", "#S#..", "###.."]), -1)

    def test_snake_maze(self):
        grid = ["S....", "####.", "D....", ".####", "....."]
        self.assertEqual(min_round_trip(grid), 2 * 10)
        self.assertEqual(min_round_trip(grid), brute_state_bfs(grid))

    def test_order_matches_cost(self):
        rng = random.Random(11)
        for _ in range(40):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            cells = [rng.choice("..#D") for _ in range(rows * cols)]
            cells[rng.randrange(rows * cols)] = "S"
            grid = ["".join(cells[r * cols:(r + 1) * cols]) for r in range(rows)]
            cost, order = min_round_trip_with_order(grid)
            self.assertEqual(cost, min_round_trip(grid))
            _, ds = find_points(grid)
            if cost >= 0:
                self.assertEqual(sorted(order), sorted(ds))

if __name__ == "__main__":
    unittest.main()
