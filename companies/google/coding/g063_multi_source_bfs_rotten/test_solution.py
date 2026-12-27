"""Tests for g063. Brute forces live here so they stay independent of solution.py."""

import random
import unittest
from collections import deque

from solution import (
    DynamicNearestSource,
    multi_source_bfs,
    oranges_rotting,
    signal_time,
    signal_time_remove_one_blocker,
    taxi_distances,
)

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ---------------------------------------------------------------- brute forces
def bfs_from_one(rows, cols, src, blocked):
    """Single-source BFS, used once per source by the brute force."""
    dist = {src: 0}
    q = deque([src])
    while q:
        r, c = q.popleft()
        for dr, dc in DIRS:
            n = (r + dr, c + dc)
            if 0 <= n[0] < rows and 0 <= n[1] < cols and n not in blocked and n not in dist:
                dist[n] = dist[(r, c)] + 1
                q.append(n)
    return dist


def brute_nearest(rows, cols, sources, blocked):
    out = [[-1] * cols for _ in range(rows)]
    for s in sources:
        if s in blocked:
            continue
        for (r, c), d in bfs_from_one(rows, cols, s, blocked).items():
            if out[r][c] == -1 or d < out[r][c]:
                out[r][c] = d
    return out


def brute_rotting(grid):
    """Minute-by-minute simulation."""
    g = [list(row) for row in grid]
    minutes = 0
    while True:
        fresh = sum(row.count(1) for row in g)
        if fresh == 0:
            return minutes
        turn = []
        for r in range(len(g)):
            for c in range(len(g[0])):
                if g[r][c] == 1 and any(
                    0 <= r + dr < len(g) and 0 <= c + dc < len(g[0]) and g[r + dr][c + dc] == 2
                    for dr, dc in DIRS
                ):
                    turn.append((r, c))
        if not turn:
            return -1
        for r, c in turn:
            g[r][c] = 2
        minutes += 1


def brute_signal(grid):
    """Simulate signal spread step by step."""
    rows, cols = len(grid), len(grid[0]) if grid else 0
    targets = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "T"]
    if not targets:
        return 0
    lit = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "S"}
    t = 0
    while True:
        if all(x in lit for x in targets):
            return t
        new = set()
        for r, c in lit:
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "B" and (nr, nc) not in lit:
                    new.add((nr, nc))
        if not new:
            return -1
        lit |= new
        t += 1


def brute_remove_one(grid):
    best = brute_signal(grid)
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            if grid[r][c] == "B":
                g2 = [list(row) for row in grid]
                g2[r][c] = "."
                t = brute_signal(["".join(row) for row in g2])
                if t != -1 and (best == -1 or t < best):
                    best = t
    return best


# ---------------------------------------------------------------- tests
class TestRotting(unittest.TestCase):
    def test_record_example(self):
        self.assertEqual(oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]), 4)

    def test_unreachable_fresh(self):
        self.assertEqual(oranges_rotting([[2, 1, 1], [0, 1, 1], [1, 0, 1]]), -1)

    def test_no_fresh(self):
        self.assertEqual(oranges_rotting([[0, 2]]), 0)
        self.assertEqual(oranges_rotting([[0]]), 0)

    def test_empty(self):
        self.assertEqual(oranges_rotting([]), 0)
        self.assertEqual(oranges_rotting([[]]), 0)

    def test_fresh_but_no_rotten(self):
        self.assertEqual(oranges_rotting([[1]]), -1)

    def test_two_sources_tie(self):
        # The middle orange is equidistant from both rotten ends.
        self.assertEqual(oranges_rotting([[2, 1, 1, 1, 2]]), 2)

    def test_large_line(self):
        n = 5000
        self.assertEqual(oranges_rotting([[2] + [1] * (n - 1)]), n - 1)


class TestTaxi(unittest.TestCase):
    def test_small(self):
        grid = [
            [1, 0, 0],
            [0, -1, 0],
            [0, 0, 1],
        ]
        self.assertEqual(taxi_distances(grid), [[0, 1, 2], [1, -1, 1], [2, 1, 0]])

    def test_walled_off(self):
        self.assertEqual(taxi_distances([[1, -1, 0]]), [[0, -1, -1]])

    def test_no_taxi(self):
        self.assertEqual(taxi_distances([[0, 0]]), [[-1, -1]])

    def test_empty(self):
        self.assertEqual(taxi_distances([]), [])

    def test_single_taxi(self):
        self.assertEqual(taxi_distances([[1]]), [[0]])


class TestSignal(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(signal_time(["S..T"]), 3)

    def test_blocked_target(self):
        self.assertEqual(signal_time(["SBT"]), -1)

    def test_no_targets(self):
        self.assertEqual(signal_time(["S.B"]), 0)

    def test_no_sources(self):
        self.assertEqual(signal_time(["..T"]), -1)

    def test_max_over_targets(self):
        grid = ["T.S..T", "BBBB.B", "T....."]
        self.assertEqual(signal_time(grid), brute_signal(grid))
        self.assertEqual(signal_time(grid), 8)

    def test_remove_one(self):
        self.assertEqual(signal_time_remove_one_blocker(["SBT"]), 2)
        self.assertEqual(signal_time_remove_one_blocker(["SBBT"]), -1)
        self.assertEqual(signal_time_remove_one_blocker(["T.S..T", "BBBB.B", "T....."]), 4)

    def test_remove_one_shared(self):
        # Two walled-off targets need two different blockers, so one removal fails.
        self.assertEqual(signal_time_remove_one_blocker(["TBSBT"]), -1)

    def test_remove_one_no_targets(self):
        self.assertEqual(signal_time_remove_one_blocker(["SB"]), 0)


class TestDynamic(unittest.TestCase):
    def test_add_and_remove(self):
        d = DynamicNearestSource(1, 5)
        self.assertEqual(d.distance((0, 4)), -1)
        d.add_source((0, 0))
        self.assertEqual(d.distance((0, 4)), 4)
        d.add_source((0, 4))
        self.assertEqual(d.distance((0, 3)), 1)
        d.remove_source((0, 4))
        self.assertEqual(d.distance((0, 3)), 3)


class TestRandomized(unittest.TestCase):
    def test_against_brute(self):
        rng = random.Random(63)
        for _ in range(300):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            og = [[rng.choice([0, 1, 1, 2]) for _ in range(cols)] for _ in range(rows)]
            self.assertEqual(oranges_rotting(og), brute_rotting(og))

            cells = [(r, c) for r in range(rows) for c in range(cols)]
            blocked = {x for x in cells if rng.random() < 0.25}
            sources = [x for x in cells if rng.random() < 0.15]
            self.assertEqual(
                multi_source_bfs(rows, cols, sources, blocked),
                brute_nearest(rows, cols, sources, blocked),
            )

            sg = [
                "".join(rng.choice("SBB...TT") if rng.random() < 0.6 else "." for _ in range(cols))
                for _ in range(rows)
            ]
            self.assertEqual(signal_time(sg), brute_signal(sg))
            self.assertEqual(signal_time_remove_one_blocker(sg), brute_remove_one(sg))

    def test_dynamic_against_rebuild(self):
        rng = random.Random(7)
        for _ in range(50):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            cells = [(r, c) for r in range(rows) for c in range(cols)]
            blocked = {x for x in cells if rng.random() < 0.2}
            d = DynamicNearestSource(rows, cols, blocked)
            live = set()
            for _ in range(15):
                x = rng.choice(cells)
                if rng.random() < 0.65:
                    d.add_source(x)
                    if x not in blocked:
                        live.add(x)
                else:
                    d.remove_source(x)
                    live.discard(x)
                self.assertEqual(d.grid(), brute_nearest(rows, cols, live, blocked))


class TestAdversarial(unittest.TestCase):
    def test_snake_grid_rotting(self):
        # A long winding corridor: the answer equals the corridor length minus one.
        g = [[1] * 9, [0] * 8 + [1], [1] * 9, [1] + [0] * 8, [1] * 9]
        g[0][0] = 2
        fresh_cells = sum(row.count(1) for row in g)
        self.assertEqual(oranges_rotting(g), brute_rotting(g))
        self.assertEqual(oranges_rotting(g), fresh_cells)

    def test_remove_blocker_that_target_touches_but_signal_does_not(self):
        # The blocker next to T touches no reached cell, so skipping it is safe.
        self.assertEqual(signal_time_remove_one_blocker(["SBBT"]), -1)
        self.assertEqual(signal_time_remove_one_blocker(["S.BT"]), 3)

    def test_removal_never_worse_than_base(self):
        grid = ["S...T", "BBB.B", "T...."]
        self.assertLessEqual(signal_time_remove_one_blocker(grid), signal_time(grid))
        self.assertEqual(signal_time_remove_one_blocker(grid), brute_remove_one(grid))

    def test_large_open_grid(self):
        n = 400
        grid = [[0] * n for _ in range(n)]
        grid[0][0] = 1
        grid[n - 1][n - 1] = 1
        d = taxi_distances(grid)
        self.assertEqual(d[0][n - 1], n - 1)
        # The center (200, 200) is 400 steps from (0, 0) and 398 from (399, 399).
        self.assertEqual(d[n // 2][n // 2], 398)

if __name__ == "__main__":
    unittest.main()
