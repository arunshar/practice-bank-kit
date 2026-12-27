"""Direct step-by-step simulation and repeated relaxation sweeps, checked against every g063 function on small grids."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
RANDOM_ROUNDS = 300

STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def oracle_distances(rows, cols, sources, blocked):
    """Sweep the whole grid again and again, lowering each open cell to its best neighbor plus one, until nothing changes."""
    dist = [[-1] * cols for _ in range(rows)]
    for r, c in sources:
        if (r, c) not in blocked:
            dist[r][c] = 0
    changed = True
    while changed:
        changed = False
        for r in range(rows):
            for c in range(cols):
                if (r, c) in blocked:
                    continue
                for dr, dc in STEPS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols and dist[nr][nc] != -1:
                        cand = dist[nr][nc] + 1
                        if dist[r][c] == -1 or cand < dist[r][c]:
                            dist[r][c] = cand
                            changed = True
    return dist


def oracle_rotting(grid):
    """Play the oranges minute by minute on a copy of the grid."""
    g = [list(row) for row in grid]
    rows = len(g)
    minutes = 0
    while True:
        if not any(1 in row for row in g):
            return minutes
        spoil = []
        for r in range(rows):
            for c in range(len(g[r])):
                if g[r][c] != 1:
                    continue
                for dr, dc in STEPS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < len(g[nr]) and g[nr][nc] == 2:
                        spoil.append((r, c))
                        break
        if not spoil:
            return -1
        for r, c in spoil:
            g[r][c] = 2
        minutes += 1


def oracle_taxi(grid):
    """Taxis are the sources, walls are blocked, and relaxation sweeps give each distance."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    sources = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 1]
    blocked = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == -1}
    return oracle_distances(rows, cols, sources, blocked)


def oracle_signal(grid):
    """Grow the lit set one time unit at a time until every target is lit or nothing new lights up."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    targets = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "T"]
    if not targets:
        return 0
    lit = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "S"}
    t = 0
    while True:
        if all(x in lit for x in targets):
            return t
        fresh = set()
        for r, c in lit:
            for dr, dc in STEPS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "B" and (nr, nc) not in lit:
                    fresh.add((nr, nc))
        if not fresh:
            return -1
        lit |= fresh
        t += 1


def oracle_remove_one(grid):
    """Try no removal and then every single blocker turned into an empty cell, and keep the best feasible time."""
    best = oracle_signal(grid)
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch != "B":
                continue
            trial = list(grid)
            trial[r] = row[:c] + "." + row[c + 1:]
            t = oracle_signal(trial)
            if t != -1 and (best == -1 or t < best):
                best = t
    return best


class ModelField:
    """A set of live sources on a fixed grid, recomputed from scratch on every query."""

    def __init__(self, rows, cols, blocked):
        self.rows, self.cols = rows, cols
        self.blocked = set(blocked)
        self.live = set()

    def add_source(self, cell):
        if cell not in self.blocked:
            self.live.add(cell)

    def remove_source(self, cell):
        self.live.discard(cell)

    def grid(self):
        return oracle_distances(self.rows, self.cols, self.live, self.blocked)


def random_shape(rng):
    return rng.randint(1, 6), rng.randint(1, 6)


class NearestSourceDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def check(name, got, want, inp):
            if got != want:
                self.fail(f"{name} seed {SEED} {inp!r}: got {got!r}, want {want!r}")

        # ------------------------------------------------ hand-picked edge samples
        orange_samples = [
            [],
            [[]],
            [[0]],
            [[1]],
            [[2]],
            [[0, 2]],
            [[1, 1]],
            [[2, 1, 1], [1, 1, 0], [0, 1, 1]],
            [[2, 1, 1], [0, 1, 1], [1, 0, 1]],
            [[2, 1, 1, 1, 2]],
            [[2, 2], [2, 2]],
            [[1, 0, 2]],
            [[2, 1, 1], [1, 0, 1], [1, 1, 1]],
            [[1] * 9, [0] * 8 + [1], [1] * 9, [1] + [0] * 8, [1] * 9],
            [[2] + [1] * 299],
        ]
        orange_samples[13][0][0] = 2
        for g in orange_samples:
            check("rotting", solution.oranges_rotting([list(row) for row in g]), oracle_rotting(g), g)
            checked += 1

        taxi_samples = [
            [],
            [[1]],
            [[0]],
            [[-1]],
            [[0, 0]],
            [[1, -1, 0]],
            [[1, 0, 0], [0, -1, 0], [0, 0, 1]],
            [[1, 1], [1, 1]],
            [[0, -1, 0], [-1, 1, -1], [0, -1, 0]],
            [[1, 0, 0, 0, 1]],
        ]
        big = [[0] * 25 for _ in range(25)]
        for r in range(1, 24, 2):
            for c in range(25):
                if (r // 2) % 2 == 0 and c != 24:
                    big[r][c] = -1
                if (r // 2) % 2 == 1 and c != 0:
                    big[r][c] = -1
        big[0][0] = 1
        big[24][24] = 1
        taxi_samples.append(big)
        for g in taxi_samples:
            check("taxi", solution.taxi_distances([list(row) for row in g]), oracle_taxi(g), g)
            checked += 1

        bfs_samples = [
            (1, 1, [(0, 0)], set()),
            (1, 1, [], set()),
            (1, 1, [(0, 0)], {(0, 0)}),
            (2, 3, [(0, 0), (0, 0)], set()),
            (2, 3, [(0, 0), (1, 2)], set()),
            (3, 3, [(0, 0), (2, 2)], {(1, 1)}),
            (3, 3, [(0, 0)], {(0, 1), (1, 0)}),
            (3, 3, [(0, 0)], {(1, 1)}),
            (3, 3, [(1, 1)], {(0, 1), (1, 0), (1, 2), (2, 1)}),
            (2, 2, [], {(0, 0), (1, 1)}),
            (1, 6, [(0, 0), (0, 5)], {(0, 2)}),
        ]
        for rows, cols, sources, blocked in bfs_samples:
            inp = (rows, cols, sources, blocked)
            got = solution.multi_source_bfs(rows, cols, list(sources), set(blocked))
            check("multi_source_bfs", got, oracle_distances(rows, cols, sources, blocked), inp)
            checked += 1

        signal_samples = [
            ["S"],
            ["T"],
            ["B"],
            ["."],
            ["ST"],
            ["S..T"],
            ["SBT"],
            ["SBBT"],
            ["S.BT"],
            ["S.B"],
            ["..T"],
            ["SB"],
            ["TBSBT"],
            ["T.S..T", "BBBB.B", "T....."],
            ["S...T", "BBB.B", "T...."],
            ["SBT", "BBB", "TBS"],
            ["S" + "." * 198 + "T"],
        ]
        for g in signal_samples:
            check("signal", solution.signal_time(list(g)), oracle_signal(g), g)
            check("remove_one", solution.signal_time_remove_one_blocker(list(g)), oracle_remove_one(g), g)
            checked += 2

        # A fixed script for the dynamic field: duplicate adds, a wall add, removing a non-source, re-adding.
        d = solution.DynamicNearestSource(1, 5)
        m = ModelField(1, 5, ())
        script = [("add", (0, 0)), ("add", (0, 4)), ("add", (0, 4)), ("remove", (0, 4)),
                  ("remove", (0, 2)), ("add", (0, 4)), ("remove", (0, 0)), ("remove", (0, 4))]
        check("dynamic grid", d.grid(), m.grid(), ("start", 1, 5))
        checked += 1
        for op, cell in script:
            getattr(d, f"{op}_source")(cell)
            getattr(m, f"{op}_source")(cell)
            want = m.grid()
            check("dynamic grid", d.grid(), want, (op, cell))
            check("dynamic distance", [d.distance((0, c)) for c in range(5)], want[0], (op, cell))
            checked += 2
        walls = [(0, 1), (1, 1)]
        d = solution.DynamicNearestSource(3, 3, list(walls))
        m = ModelField(3, 3, walls)
        for op, cell in [("add", (0, 1)), ("add", (0, 0)), ("add", (2, 2)), ("remove", (0, 0))]:
            getattr(d, f"{op}_source")(cell)
            getattr(m, f"{op}_source")(cell)
            want = m.grid()
            check("dynamic walls grid", d.grid(), want, (walls, op, cell))
            got = [[d.distance((r, c)) for c in range(3)] for r in range(3)]
            check("dynamic walls distance", got, want, (walls, op, cell))
            checked += 2
        # Each batch makes several changes before one query. This checks a change that arrives
        # while the field still waits to be rebuilt after an earlier removal.
        d = solution.DynamicNearestSource(1, 6)
        m = ModelField(1, 6, ())
        batches = [
            [("add", (0, 0)), ("add", (0, 5))],
            [("remove", (0, 5)), ("add", (0, 3))],
            [("remove", (0, 0)), ("remove", (0, 3)), ("add", (0, 1))],
            [("add", (0, 4)), ("remove", (0, 4)), ("add", (0, 4)), ("remove", (0, 1))],
            [("remove", (0, 4)), ("add", (0, 2)), ("add", (0, 2))],
        ]
        for batch in batches:
            for op, cell in batch:
                getattr(d, f"{op}_source")(cell)
                getattr(m, f"{op}_source")(cell)
            want = m.grid()
            check("dynamic batch distance", [d.distance((0, c)) for c in range(6)], want[0], batch)
            check("dynamic batch grid", d.grid(), want, batch)
            checked += 2

        # ------------------------------------------------ random small inputs
        rounds = 0
        while checked < 500 or rounds < RANDOM_ROUNDS:
            rounds += 1
            rows, cols = random_shape(rng)
            og = [[rng.choice([0, 1, 1, 2]) for _ in range(cols)] for _ in range(rows)]
            if solution.oranges_rotting([list(row) for row in og]) != oracle_rotting(og):
                self.fail(f"rotting seed {SEED} {og!r}")

            tg = [[rng.choice([-1, 0, 0, 0, 1]) for _ in range(cols)] for _ in range(rows)]
            if solution.taxi_distances([list(row) for row in tg]) != oracle_taxi(tg):
                self.fail(f"taxi seed {SEED} {tg!r}")

            cells = [(r, c) for r in range(rows) for c in range(cols)]
            blocked = {x for x in cells if rng.random() < 0.25}
            sources = [rng.choice(cells) for _ in range(rng.randint(0, 3))]
            got = solution.multi_source_bfs(rows, cols, list(sources), set(blocked))
            if got != oracle_distances(rows, cols, sources, blocked):
                self.fail(f"multi_source_bfs seed {SEED} {(rows, cols, sources, blocked)!r}")

            sg = ["".join(rng.choice("SBB..TT.") for _ in range(cols)) for _ in range(rows)]
            if solution.signal_time(list(sg)) != oracle_signal(sg):
                self.fail(f"signal seed {SEED} {sg!r}")
            if solution.signal_time_remove_one_blocker(list(sg)) != oracle_remove_one(sg):
                self.fail(f"remove_one seed {SEED} {sg!r}")
            checked += 5

            walls = sorted(x for x in cells if rng.random() < 0.2)
            d = solution.DynamicNearestSource(rows, cols, list(walls))
            m = ModelField(rows, cols, walls)
            ops = []
            n_ops = rng.randint(1, 6)
            for j in range(n_ops):
                cell = rng.choice(cells)
                op = "add" if rng.random() < 0.6 else "remove"
                ops.append((op, cell))
                getattr(d, f"{op}_source")(cell)
                getattr(m, f"{op}_source")(cell)
                if j < n_ops - 1 and rng.random() < 0.4:
                    continue  # Query later, after more changes pile up. The last change is always queried.
                want = m.grid()
                inp = (rows, cols, walls, ops)
                if rng.random() < 0.5:
                    if d.grid() != want:
                        self.fail(f"dynamic grid seed {SEED} {inp!r}")
                else:
                    q = rng.choice(cells)
                    if d.distance(q) != want[q[0]][q[1]]:
                        self.fail(f"dynamic distance seed {SEED} {(inp, q)!r}")
                checked += 1


if __name__ == "__main__":
    unittest.main()
