"""Exhaustive planting search on tiny fields, a flood-fill checker for every crop, and direct cell models of the helpers."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211


def _neighbours(cell):
    r, c = cell
    return ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))


def oracle_connected(cells):
    """True when the cells form one 4-connected group (an empty set counts as connected)."""
    cells = set(cells)
    if not cells:
        return True
    start = min(cells)
    seen = {start}
    stack = [start]
    while stack:
        for nb in _neighbours(stack.pop()):
            if nb in cells and nb not in seen:
                seen.add(nb)
                stack.append(nb)
    return len(seen) == len(cells)


def oracle_counts_ok(counts, total):
    return all(c >= 0 for c in counts) and sum(counts) == total


def oracle_snake(n, m):
    """The documented cell order of snake_path: even rows left to right, odd rows right to left."""
    out = []
    for r in range(n):
        cols = list(range(m))
        if r % 2 == 1:
            cols.reverse()
        out.extend((r, c) for c in cols)
    return out


def oracle_fill(path, counts, rows, cols):
    """Label path cells in order, counts[0] cells with 1, then counts[1] cells with 2, and so on."""
    if not oracle_counts_ok(counts, len(path)):
        raise ValueError("bad counts")
    grid = [[0] * cols for _ in range(rows)]
    labels = [crop for crop, cnt in enumerate(counts, start=1) for _ in range(cnt)]
    for (r, c), label in zip(path, labels):
        grid[r][c] = label
    return grid


def oracle_two_square_area(n, m, layout):
    """Cells of garden A, cells of garden B, and the bounding box size, read from question.md."""
    a = {(r, c) for r in range(n) for c in range(n)}
    if layout == "side":
        b = {(r, n + c) for r in range(m) for c in range(m)}
        rows, cols = max(n, m), n + m
    else:
        b = {(n + r, c) for r in range(m) for c in range(m)}
        rows, cols = n + m, max(n, m)
    return a, b, rows, cols


def oracle_shape(n, m, layout):
    a, b, rows, cols = oracle_two_square_area(n, m, layout)
    grid = [[0] * cols for _ in range(rows)]
    for r, c in a:
        grid[r][c] = 1
    for r, c in b:
        grid[r][c] = 2
    return grid


def oracle_render(grid):
    # question.md example 4 and test_solution show stacked rows as "11", so trailing blanks are dropped.
    return ["".join(" " if v == 0 else str(v) for v in row).rstrip(" ") for row in grid]


def oracle_layout_problem(grid, area, rows, cols, counts):
    """Return None when grid plants exactly `area` with every crop connected, else a reason."""
    if not isinstance(grid, list) or len(grid) != rows:
        return "wrong number of rows"
    if any(not isinstance(row, list) or len(row) != cols for row in grid):
        return "wrong number of columns"
    by_crop = {}
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            if (r, c) not in area:
                if v != 0:
                    return f"label {v!r} outside the area at {(r, c)}"
                continue
            if not isinstance(v, int) or not 1 <= v <= len(counts):
                return f"bad label {v!r} at {(r, c)}"
            by_crop.setdefault(v, set()).add((r, c))
    for crop, cnt in enumerate(counts, start=1):
        cells = by_crop.get(crop, set())
        if len(cells) != cnt:
            return f"crop {crop} has {len(cells)} cells, wants {cnt}"
        if not oracle_connected(cells):
            return f"crop {crop} is split"
    return None


def oracle_exists(area, counts):
    """Exhaustive search: try every connected cell set for each crop in turn."""
    if not oracle_counts_ok(counts, len(area)):
        return False
    sizes = [c for c in counts if c > 0]

    def go(left, i):
        if i == len(sizes):
            return not left
        for pick in itertools.combinations(sorted(left), sizes[i]):
            if oracle_connected(pick) and go(left - set(pick), i + 1):
                return True
        return False

    return go(frozenset(area), 0)


def oracle_has_hamiltonian_path(area):
    """Depth-first search over every start cell for a walk that visits each cell once."""
    if not area:
        return True

    def dfs(cell, seen):
        if len(seen) == len(area):
            return True
        for nb in _neighbours(cell):
            if nb in area and nb not in seen:
                seen.add(nb)
                if dfs(nb, seen):
                    return True
                seen.remove(nb)
        return False

    return any(dfs(s, {s}) for s in sorted(area))


def path_problem(path, area):
    if len(path) != len(area):
        return f"path has {len(path)} cells, area has {len(area)}"
    if set(path) != area:
        return "path does not cover the area exactly"
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return f"step {(r1, c1)} to {(r2, c2)} is not an edge step"
    return None


def make_counts(rng, total):
    if total == 0 and rng.random() < 0.3:
        return []
    k = rng.randint(1, 5)
    cuts = sorted(rng.randint(0, total) for _ in range(k - 1))
    edges = [0] + cuts + [total]
    return [edges[i + 1] - edges[i] for i in range(k)]


def spoil(rng, counts):
    """Make the counts invalid: either the sum is off by one, or a negative count hides in a matching sum."""
    counts = list(counts) or [0]
    i = rng.randrange(len(counts))
    if rng.random() < 0.5:
        if counts[i] > 0 and rng.random() < 0.5:
            counts[i] -= 1
        else:
            counts[i] += 1
    else:
        counts[i] += 1
        counts.insert(rng.randrange(len(counts) + 1), -1)
    return counts


def outcome(fn, *args):
    try:
        return "ok", fn(*args)
    except ValueError:
        return "ValueError", None


class CropsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def check_snake(n, m):
            got = solution.snake_path(n, m)
            if list(got) != oracle_snake(n, m):
                self.fail(f"snake_path seed {SEED} {(n, m)!r}: got {got!r}")

        def check_fill(path, counts, rows, cols):
            try:
                want = ("ok", oracle_fill(path, counts, rows, cols))
            except ValueError:
                want = ("ValueError", None)
            got = outcome(solution.fill_along_path, list(path), list(counts), rows, cols)
            if got != want:
                self.fail(f"fill_along_path seed {SEED} {(path, counts, rows, cols)!r}: got {got!r}, want {want!r}")

        def check_rect(n, m, counts):
            args = (n, m, list(counts))
            got = outcome(solution.arrange_crops, n, m, list(counts))
            if not oracle_counts_ok(counts, n * m):
                if got[0] != "ValueError":
                    self.fail(f"arrange_crops seed {SEED} {args!r}: expected ValueError, got {got!r}")
                return
            if got[0] != "ok":
                self.fail(f"arrange_crops seed {SEED} {args!r}: raised ValueError on valid counts")
            grid = got[1]
            if n == 0 or m == 0:
                # question.md: an empty field gives an empty layout.
                if not isinstance(grid, list) or len(grid) not in (0, n) or any(len(row) for row in grid):
                    self.fail(f"arrange_crops seed {SEED} {args!r}: empty field gave {grid!r}")
                return
            area = {(r, c) for r in range(n) for c in range(m)}
            problem = oracle_layout_problem(grid, area, n, m, counts)
            if len(area) <= 10:
                if oracle_exists(area, counts) != (problem is None):
                    self.fail(f"arrange_crops seed {SEED} {args!r}: brute force disagrees ({problem}) {grid!r}")
            elif problem is not None:
                self.fail(f"arrange_crops seed {SEED} {args!r}: {problem} {grid!r}")

        def check_shape(n, m, layout):
            got = solution.garden_shape(n, m, layout)
            if got != oracle_shape(n, m, layout):
                self.fail(f"garden_shape seed {SEED} {(n, m, layout)!r}: got {got!r}")

        def check_two_path(n, m, layout):
            path, rows, cols = solution.two_square_path(n, m, layout)
            a, b, want_rows, want_cols = oracle_two_square_area(n, m, layout)
            if (rows, cols) != (want_rows, want_cols):
                self.fail(f"two_square_path seed {SEED} {(n, m, layout)!r}: box {(rows, cols)} wants {(want_rows, want_cols)}")
            area = a | b
            problem = path_problem(list(path), area)
            if len(area) <= 10:
                if oracle_has_hamiltonian_path(area) != (problem is None):
                    self.fail(f"two_square_path seed {SEED} {(n, m, layout)!r}: brute force disagrees ({problem}) {path!r}")
            elif problem is not None:
                self.fail(f"two_square_path seed {SEED} {(n, m, layout)!r}: {problem} {path!r}")

        def check_two(n, m, counts, layout):
            args = (n, m, list(counts), layout)
            if layout is None:
                got = outcome(solution.arrange_two_squares, n, m, list(counts))
                layout = "side"
            else:
                got = outcome(solution.arrange_two_squares, n, m, list(counts), layout)
            if layout not in ("side", "stack"):
                if got[0] != "ValueError":
                    self.fail(f"arrange_two_squares seed {SEED} {args!r}: bad layout gave {got!r}")
                return
            a, b, rows, cols = oracle_two_square_area(n, m, layout)
            area = a | b
            if not oracle_counts_ok(counts, len(area)):
                if got[0] != "ValueError":
                    self.fail(f"arrange_two_squares seed {SEED} {args!r}: expected ValueError, got {got!r}")
                return
            if got[0] != "ok":
                self.fail(f"arrange_two_squares seed {SEED} {args!r}: raised ValueError on valid counts")
            problem = oracle_layout_problem(got[1], area, rows, cols, counts)
            if len(area) <= 10:
                if oracle_exists(area, counts) != (problem is None):
                    self.fail(f"arrange_two_squares seed {SEED} {args!r}: brute force disagrees ({problem}) {got[1]!r}")
            elif problem is not None:
                self.fail(f"arrange_two_squares seed {SEED} {args!r}: {problem} {got[1]!r}")

        def check_render(grid):
            got = solution.render([list(row) for row in grid])
            if list(got) != oracle_render(grid):
                self.fail(f"render seed {SEED} {grid!r}: got {got!r}")

        # Hand-picked edge samples.
        for n in range(0, 5):
            for m in range(0, 5):
                check_snake(n, m)
                checked += 1
                for layout in ("side", "stack"):
                    check_shape(n, m, layout)
                    check_two_path(n, m, layout)
                    checked += 2
        fill_samples = [
            ([], [], 0, 0),
            ([], [0, 0], 0, 0),
            ([], [], 2, 0),
            ([(0, 0)], [1], 1, 1),
            ([(0, 0)], [2], 1, 1),
            ([(0, 0)], [2, -1], 1, 1),
            ([(1, 1), (0, 0), (0, 1)], [0, 2, 0, 1, 0], 2, 3),
            ([(0, 2), (0, 0)], [1], 1, 3),
            ([(0, 0), (0, 1), (0, 2)], [-1, 4], 1, 3),
        ]
        for path, counts, rows, cols in fill_samples:
            check_fill(path, counts, rows, cols)
            checked += 1
        rect_samples = [
            (0, 0, []),
            (0, 0, [0, 0]),
            (0, 3, [0]),
            (3, 0, [0]),
            (0, 0, [1]),
            (1, 1, [1]),
            (1, 1, [0, 1, 0]),
            (1, 1, [-1, 2]),
            (1, 5, [2, 3]),
            (4, 1, [1, 3]),
            (3, 4, [5, 4, 3]),
            (2, 3, [3, 0, 3]),
            (3, 3, [1] * 9),
            (2, 5, [5, 5]),
            (2, 5, [1, 8, 1]),
            (2, 2, [1, 2]),
            (2, 2, [5, -1]),
            (2, 2, []),
            (3, 4, [1] * 12),
            (4, 4, [4, 4, 4, 4]),
            (40, 50, [1, 40 * 50 - 3, 2]),
            (31, 17, [0, 100, 0, 200, 227, 0]),
        ]
        for n, m, counts in rect_samples:
            check_rect(n, m, counts)
            checked += 1
        two_samples = [
            (2, 3, [13], "side"),
            (2, 3, [2, 5, 6], "side"),
            (2, 3, [2, 5, 6], "stack"),
            (2, 3, [4, 9], "side"),
            (2, 3, [4, 9], "stack"),
            (1, 1, [1, 1], "side"),
            (1, 1, [1, 1], "stack"),
            (1, 1, [2], None),
            (1, 1, [3], None),
            (1, 1, [2], "diagonal"),
            (0, 0, [], "side"),
            (0, 3, [0, 9, 0], "stack"),
            (3, 0, [0, 9, 0], "side"),
            (1, 3, [5, 5], "side"),
            (3, 1, [5, 5], "stack"),
            (5, 2, [7, 7, 7, 8], "side"),
            (5, 2, [7, 7, 7, 8], "stack"),
            (2, 2, [1, -1, 8], "side"),
            (12, 9, [100, 1, 124], "side"),
            (12, 9, [100, 1, 124], "stack"),
        ]
        for n, m, counts, layout in two_samples:
            check_two(n, m, counts, layout)
            checked += 1
        for grid in ([], [[]], [[0]], [[1, 0, 2]], [[0, 0], [9, 3]]):
            check_render(grid)
            checked += 1
        for n, m, layout in ((2, 3, "side"), (2, 3, "stack"), (3, 1, "side")):
            check_render(oracle_shape(n, m, layout))
            checked += 1

        # Random small inputs.
        while checked < 500:
            check_snake(rng.randint(0, 7), rng.randint(0, 7))

            rows, cols = rng.randint(0, 4), rng.randint(0, 4)
            box = [(r, c) for r in range(rows) for c in range(cols)]
            path = rng.sample(box, rng.randint(0, len(box)))
            counts = make_counts(rng, len(path))
            if rng.random() < 0.2:
                counts = spoil(rng, counts)
            check_fill(path, counts, rows, cols)

            if rng.random() < 0.7:
                n, m = rng.randint(0, 4), rng.randint(0, 4)
            else:
                n, m = rng.randint(1, 9), rng.randint(1, 9)
            counts = make_counts(rng, n * m)
            if rng.random() < 0.15:
                counts = spoil(rng, counts)
            check_rect(n, m, counts)

            n, m = rng.randint(0, 5), rng.randint(0, 5)
            layout = rng.choice(["side", "stack"])
            check_shape(n, m, layout)
            check_two_path(n, m, layout)

            n, m = rng.randint(0, 4), rng.randint(0, 4)
            layout = rng.choice(["side", "stack", "side", "stack", None, "diagonal"])
            counts = make_counts(rng, n * n + m * m)
            if rng.random() < 0.15:
                counts = spoil(rng, counts)
            check_two(n, m, counts, layout)

            grid = [[rng.randint(0, 9) for _ in range(rng.randint(0, 4))] for _ in range(rng.randint(0, 3))]
            check_render(grid)
            checked += 7


if __name__ == "__main__":
    unittest.main()
