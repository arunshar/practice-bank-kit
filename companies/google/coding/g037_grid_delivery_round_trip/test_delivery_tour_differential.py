"""All-pairs relaxation over every open cell plus a search over every delivery order, compared against every public API."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
INF = float("inf")
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def oracle_points(grid):
    """Scan the grid in row-major order for the single S and every D."""
    starts = []
    deliveries = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "S":
                starts.append((r, c))
            elif ch == "D":
                deliveries.append((r, c))
    if len(starts) != 1:
        raise ValueError("the grid needs exactly one S")
    return starts[0], deliveries


def oracle_all_pairs(grid, enter_cost):
    """Floyd-Warshall over every open cell, where a move costs enter_cost of the cell it enters."""
    cells = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch != "#"]
    index = {cell: i for i, cell in enumerate(cells)}
    n = len(cells)
    d = [[INF] * n for _ in range(n)]
    for i, (r, c) in enumerate(cells):
        d[i][i] = 0
        for dr, dc in STEPS:
            j = index.get((r + dr, c + dc))
            if j is not None:
                d[i][j] = enter_cost(grid[r + dr][c + dc])
    for k in range(n):
        dk = d[k]
        for i in range(n):
            dik = d[i][k]
            if dik == INF:
                continue
            di = d[i]
            for j in range(n):
                through = dik + dk[j]
                if through < di[j]:
                    di[j] = through

    def dist(a, b):
        return d[index[a]][index[b]]

    return dist


def oracle_tour(dist, start, deliveries, return_home):
    """Try every order of the deliveries, cutting a branch once its partial cost reaches the best total."""
    k = len(deliveries)
    used = [False] * k
    best = INF

    def walk(at, count, cost):
        nonlocal best
        if cost >= best:
            return
        if count == k:
            total = cost + (dist(at, start) if return_home else 0)
            if total < best:
                best = total
            return
        for i in range(k):
            if not used[i]:
                used[i] = True
                walk(deliveries[i], count + 1, cost + dist(at, deliveries[i]))
                used[i] = False

    walk(start, 0, 0)
    return -1 if best == INF else best


def order_cost(dist, start, order):
    """Cost of walking S, then the given deliveries in order, then back to S."""
    total = 0
    at = start
    for cell in order:
        total += dist(at, cell)
        at = cell
    return total + dist(at, start)


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def wall_dist_factory(wall_col, gap_row):
    """Distance on an open grid split by one wall column with at most one gap.

    Points on the same side are joined by a monotone path, so their distance is
    Manhattan. Points on opposite sides must cross the single gap cell, and the
    two legs to and from it are again monotone. With no gap they never meet.
    """

    def dist(a, b):
        if (a[1] < wall_col) == (b[1] < wall_col):
            return manhattan(a, b)
        if gap_row is None:
            return INF
        return abs(a[0] - gap_row) + abs(gap_row - b[0]) + abs(a[1] - b[1])

    return dist


def build_big(rows, cols, start, deliveries, wall_col=None, gap_row=None):
    g = [["."] * cols for _ in range(rows)]
    if wall_col is not None:
        for r in range(rows):
            if r != gap_row:
                g[r][wall_col] = "#"
    g[start[0]][start[1]] = "S"
    for r, c in deliveries:
        g[r][c] = "D"
    return ["".join(row) for row in g]


def random_grid(rng):
    rows, cols = rng.randint(1, 6), rng.randint(1, 6)
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    wall_p = rng.choice([0.0, 0.0, 0.2, 0.3, 0.45])
    g = [["#" if rng.random() < wall_p else "." for _ in range(cols)] for _ in range(rows)]
    n_d = rng.randint(0, min(7, rows * cols - 1))
    sr, sc = cells[0]
    g[sr][sc] = "S"
    for r, c in cells[1:1 + n_d]:
        g[r][c] = "D"
    return ["".join(row) for row in g]


def add_terrain(rng, grid):
    """Turn some open '.' cells into mud 'm' or traffic 't' for the weighted variant."""
    out = []
    for row in grid:
        out.append("".join(rng.choice(".mt") if ch == "." else ch for ch in row))
    return out


def unit(_ch):
    return 1


class DeliveryTourDifferential(unittest.TestCase):
    def check_grid(self, solution, grid, dist=None, astar_too=True, label="grid"):
        """Compare every unweighted API on one grid. Returns the number of comparisons."""
        checked = 0
        start, deliveries = oracle_points(grid)
        if dist is None:
            dist = oracle_all_pairs(grid, unit)
        round_trip = oracle_tour(dist, start, deliveries, True)
        one_way = oracle_tour(dist, start, deliveries, False)

        # question.md does not fix the order of the D list, so it is compared as a sorted list.
        got_points = solution.find_points(grid)
        if (len(got_points) != 2 or got_points[0] != start
                or sorted(got_points[1]) != sorted(deliveries)):
            self.fail(f"find_points {label} got {got_points!r} want {(start, deliveries)!r} seed {SEED} {grid!r}")
        checked += 1
        got = solution.min_round_trip(grid)
        if got != round_trip:
            self.fail(f"min_round_trip {label} got {got} want {round_trip} seed {SEED} {grid!r}")
        checked += 1
        if astar_too:
            got = solution.min_round_trip(grid, use_astar=True)
            if got != round_trip:
                self.fail(f"min_round_trip astar {label} got {got} want {round_trip} seed {SEED} {grid!r}")
            checked += 1
        got = solution.min_one_way(grid)
        if got != one_way:
            self.fail(f"min_one_way {label} got {got} want {one_way} seed {SEED} {grid!r}")
        checked += 1

        cost, order = solution.min_round_trip_with_order(grid)
        if cost != round_trip:
            self.fail(f"with_order cost {label} got {cost} want {round_trip} seed {SEED} {grid!r}")
        if cost == -1:
            if order != []:
                self.fail(f"with_order impossible must give [] {label} seed {SEED} {grid!r}")
        else:
            if len(order) != len(deliveries) or sorted(order) != sorted(deliveries):
                self.fail(f"with_order not a permutation {label} {order!r} seed {SEED} {grid!r}")
            if order_cost(dist, start, order) != cost:
                self.fail(f"with_order route cost differs {label} {order!r} seed {SEED} {grid!r}")
        checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # Hand-picked grids: open, walled detour, unreachable, no deliveries,
        # two-sided ties, enclosed start, a column, crowded deliveries, nine deliveries.
        samples = [
            ["S"],
            ["SD"],
            ["S.D", "..."],
            ["S#D", ".#.", "..."],
            ["S#D"],
            ["S.."],
            ["D.S.D"],
            ["D.S#D"],
            ["###", "#S#", "###"],
            ["####D", "#S#..", "###.."],
            ["S", ".", "D"],
            ["DDD", "DSD", "DDD"],
            ["DDDD", "DSD.", "DDD."],
            ["S....", "####.", "D....", ".####", "....."],
            ["S.#D", "..#.", "D...", "#D#D"],
            ["D#D", "#S#", "D#D"],
            ["S.D.", "#..#", "D..D"],
        ]
        expected_rt = {("S.D", "..."): 4, ("S#D", ".#.", "..."): 12, ("S#D",): -1,
                       ("S..",): 0, ("D.S.D",): 8, ("SD",): 2, ("S",): 0}
        for grid in samples:
            want = expected_rt.get(tuple(grid))
            if want is not None:
                start, deliveries = oracle_points(grid)
                oracle_value = oracle_tour(oracle_all_pairs(grid, unit), start, deliveries, True)
                self.assertEqual(oracle_value, want, f"oracle self-check {grid!r}")
            checked += self.check_grid(solution, grid, label="sample")
        self.assertEqual(solution.min_one_way(["D.S.D"]), 6)
        checked += 1

        # Ties: both orders of D.S.D cost 8, so either order is acceptable.
        cost, order = solution.min_round_trip_with_order(["D.S.D"])
        self.assertEqual((cost, sorted(order)), (8, [(0, 0), (0, 4)]))
        checked += 1

        # Documented errors: no S or more than one S raises ValueError everywhere.
        for bad in (["..D"], ["S.S"], ["D#.", "...", "..."], ["S..", "..S"]):
            with self.assertRaises(ValueError):
                oracle_points(bad)
            for name, call in (
                ("find_points", lambda g: solution.find_points(g)),
                ("min_round_trip", lambda g: solution.min_round_trip(g)),
                ("min_one_way", lambda g: solution.min_one_way(g)),
                ("min_round_trip_with_order", lambda g: solution.min_round_trip_with_order(g)),
                ("min_round_trip_weighted", lambda g: solution.min_round_trip_weighted(g, unit)),
            ):
                with self.assertRaises(ValueError, msg=f"{name} seed {SEED} {bad!r}"):
                    call(bad)
                checked += 1

        # Text format: good texts parse to their rows, size mismatches raise ValueError.
        self.assertEqual(solution.parse_input("1 3\nS.D"), ["S.D"])
        self.assertEqual(solution.solve_text("3 3\nS#D\n.#.\n...\n"), 12)
        checked += 2
        for bad_text in ("2 3\nS.D", "1 3\nS.", "2 2\nS.\n...", "3 2\nS.\n.D\n"):
            with self.assertRaises(ValueError, msg=f"parse_input seed {SEED} {bad_text!r}"):
                solution.parse_input(bad_text)
            checked += 1

        # A* point distances: same cell, unreachable, and a walled detour.
        for grid, src, dst, want in (
            (["S#...."], (0, 0), (0, 0), 0),
            (["S#D"], (0, 0), (0, 2), -1),
            (["S#....", ".#.##.", "...#D."], (0, 0), (2, 4), 12),
        ):
            dist = oracle_all_pairs(grid, unit)
            oracle_value = dist(src, dst)
            self.assertEqual(-1 if oracle_value == INF else oracle_value, want)
            self.assertEqual(solution.astar_distance(grid, src, dst), want, (grid, src, dst))
            checked += 1

        # Weighted samples: unit costs match the base answer, and entering S is charged.
        self.assertEqual(solution.min_round_trip_weighted(["S#D", ".#.", "..."], unit), 12)
        self.assertEqual(solution.min_round_trip_weighted(["SD"], lambda ch: 5 if ch == "D" else 1), 6)
        self.assertEqual(solution.min_round_trip_weighted(["S"], lambda ch: 7), 0)
        self.assertEqual(solution.min_round_trip_weighted(["S#D"], unit), -1)
        checked += 4

        # Largest allowed size: 100 by 100 with nine deliveries and one wall column.
        # The wall at column 60 has a single gap at row 37, so distances have a closed form.
        big_ds = [(0, 99), (99, 99), (99, 0), (50, 50), (10, 90), (90, 10), (37, 61), (5, 59), (80, 75)]
        big = build_big(100, 100, (0, 0), big_ds, wall_col=60, gap_row=37)
        checked += self.check_grid(solution, big, dist=wall_dist_factory(60, 37),
                                   astar_too=False, label="big wall")
        # The same wall with no gap cuts off the right side.
        sealed = build_big(100, 100, (40, 20), [(10, 10), (70, 80)], wall_col=60, gap_row=None)
        checked += self.check_grid(solution, sealed, dist=wall_dist_factory(60, None),
                                   astar_too=False, label="big sealed")
        # A fully open 100 by 100 grid, where every distance is Manhattan.
        open_ds = [(0, 99), (99, 0), (99, 99), (0, 50), (99, 50), (50, 0), (50, 99), (0, 25), (99, 75)]
        checked += self.check_grid(solution, build_big(100, 100, (0, 0), open_ds), dist=manhattan,
                                   astar_too=False, label="big open")
        # One long open row with nine deliveries on both sides of S.
        row_ds = [(0, c) for c in (0, 3, 17, 42, 60, 77, 88, 95, 99)]
        checked += self.check_grid(solution, build_big(1, 100, (0, 50), row_ds), dist=manhattan,
                                   label="long row")

        while checked < 1500:
            grid = random_grid(rng)
            dist = oracle_all_pairs(grid, unit)
            checked += self.check_grid(solution, grid, dist=dist, label="random")

            text = f"{len(grid)} {len(grid[0])}\n" + "\n".join(grid) + rng.choice(["", "\n"])
            if solution.parse_input(text) != grid:
                self.fail(f"parse_input seed {SEED} {text!r}")
            start, deliveries = oracle_points(grid)
            want = oracle_tour(dist, start, deliveries, True)
            got = solution.solve_text(text)
            if got != want:
                self.fail(f"solve_text got {got} want {want} seed {SEED} {text!r}")
            checked += 2

            open_cells = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch != "#"]
            for _ in range(2):
                src, dst = rng.choice(open_cells), rng.choice(open_cells)
                want = dist(src, dst)
                want = -1 if want == INF else want
                got = solution.astar_distance(grid, src, dst)
                if got != want:
                    self.fail(f"astar_distance got {got} want {want} seed {SEED} {(grid, src, dst)!r}")
                checked += 1

            terrain = add_terrain(rng, grid)
            costs = {ch: rng.randint(1, 5) for ch in "SD.mt"}
            wdist = oracle_all_pairs(terrain, lambda ch: costs[ch])
            want = oracle_tour(wdist, start, deliveries, True)
            got = solution.min_round_trip_weighted(terrain, lambda ch: costs[ch])
            if got != want:
                self.fail(f"weighted got {got} want {want} seed {SEED} {(terrain, costs)!r}")
            checked += 1


if __name__ == "__main__":
    unittest.main()
