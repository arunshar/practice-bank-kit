"""Enumerate every straight same-color segment and flood regions by label merging, on small grids."""
from __future__ import annotations

import random
import unittest

SEED = 20261211

# Direction vectors from start cell to end cell, in the documented tie order.
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _shape(grid):
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    return rows, cols


def all_segments(grid):
    """List (length, start, end, direction index, color) for every straight one-color segment.

    The end cell is the later cell in row-major order. A single cell counts as a
    segment of length 1 with direction index 0.
    """
    rows, cols = _shape(grid)
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    out = []
    for s in cells:
        for e in cells:
            if e < s:
                continue
            dr, dc = e[0] - s[0], e[1] - s[1]
            if dr == 0 and dc == 0:
                out.append((1, s, e, 0, grid[s[0]][s[1]]))
                continue
            k = None
            for idx, (ur, uc) in enumerate(DIRECTIONS):
                steps = max(abs(dr), abs(dc))
                if (ur * steps, uc * steps) == (dr, dc):
                    k = idx
                    break
            if k is None:
                continue
            steps = max(abs(dr), abs(dc))
            ur, uc = DIRECTIONS[k]
            path = [(s[0] + i * ur, s[1] + i * uc) for i in range(steps + 1)]
            color = grid[s[0]][s[1]]
            if all(grid[x][y] == color for x, y in path):
                out.append((steps + 1, s, e, k, color))
    return out


def oracle_longest(grid):
    if any(len(row) != len(grid[0]) for row in grid):
        raise ValueError("ragged")
    segs = all_segments(grid)
    return max((s[0] for s in segs), default=0)


def oracle_endpoints(grid):
    segs = all_segments(grid)
    if not segs:
        return 0, None, None
    best = max(s[0] for s in segs)
    # First end cell in row-major order, then directions in the documented order.
    length, start, end, _, _ = min((s for s in segs if s[0] == best), key=lambda s: (s[2], s[3]))
    return length, start, end


def oracle_per_color(grid):
    out = {}
    for length, _, _, _, color in all_segments(grid):
        out[color] = max(out.get(color, 0), length)
    return out


def oracle_region(grid, diagonal):
    rows, cols = _shape(grid)
    if rows == 0 or cols == 0:
        return 0
    steps = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    if diagonal:
        steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    label = {(r, c): r * cols + c for r in range(rows) for c in range(cols)}
    changed = True
    while changed:
        changed = False
        for (r, c) in list(label):
            for dr, dc in steps:
                q = (r + dr, c + dc)
                if q in label and grid[q[0]][q[1]] == grid[r][c] and label[q] < label[(r, c)]:
                    label[(r, c)] = label[q]
                    changed = True
    counts = {}
    for v in label.values():
        counts[v] = counts.get(v, 0) + 1
    return max(counts.values())


def oracle_parse(lines):
    out = []
    for line in lines:
        tokens, cur = [], ""
        for ch in line:
            if ch.isspace():
                if cur:
                    tokens.append(cur)
                    cur = ""
            else:
                cur += ch
        if cur:
            tokens.append(cur)
        out.append(tokens)
    return out


class SameColorLineDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def compare(grid, absent):
            nonlocal checked
            got = solution.longest_line(grid)
            if got != oracle_longest(grid):
                self.fail(f"longest_line seed {SEED} {grid!r} got {got!r}")
            got = solution.longest_line_streaming(row for row in grid)
            if got != oracle_longest(grid):
                self.fail(f"streaming seed {SEED} {grid!r} got {got!r}")
            got = solution.longest_line_with_endpoints(grid)
            if got != oracle_endpoints(grid):
                self.fail(f"endpoints seed {SEED} {grid!r} got {got!r} want {oracle_endpoints(grid)!r}")
            per = oracle_per_color(grid)
            got = solution.longest_line_per_color(grid)
            if got != per:
                self.fail(f"per_color seed {SEED} {grid!r} got {got!r}")
            for color in list(per)[:3] + [absent]:
                got = solution.longest_line_of_color(grid, color)
                if got != per.get(color, 0):
                    self.fail(f"of_color seed {SEED} {(grid, color)!r} got {got!r}")
                checked += 1
            for diag in (False, True):
                got = solution.largest_connected_region(grid, diag)
                if got != oracle_region(grid, diag):
                    self.fail(f"region seed {SEED} {(grid, diag)!r} got {got!r}")
                checked += 1
            checked += 4

        samples = [
            ([], "Y"),
            ([[]], "Y"),
            ([[], []], "Y"),
            ([["R"]], "Y"),
            ([[None]], "Y"),
            ([[-1, -1, -1]], 0),
            ([[5], [5], [5], [2]], 9),
            ([list("RRGGG")], "Y"),
            ([[x] for x in "RGGGGR"], "Y"),
            ([list("RRRG"), list("RRBB"), list("GRRR"), list("BGBR")], "Y"),
            ([list("GGB"), list("GBG"), list("BGR")], "Y"),
            ([["R", "R", "G", "G"]], "Y"),
            ([[(r + c) % 2 for c in range(5)] for r in range(5)], 7),
            ([[(r + c) % 2 for c in range(6)] for r in range(3)], 7),
            ([[7] * 6 for _ in range(4)], 0),
            (("RRG", "RGG", "GGR"), "Y"),
            (((1, 1, 2), (2, 2, 1), (3, 3, 3)), 4),
            ([[rng.randrange(2) for _ in range(12)] for _ in range(9)], 5),
            # Two longest lines share one end cell, so the direction order decides.
            ([list("XaR"), list("bcR"), list("RRR")], "Y"),
            ([list("RaR"), list("bRR"), list("cdR")], "Y"),
            ([list("RabcR"), list("dReRf"), list("ghRij")], "Y"),
            ([list("abRcR"), list("deRRf"), list("ghRij")], "Y"),
            # The 8-connected R region has 4 cells, and the cell (1, 1) joins it only
            # through the diagonal step up-left from (2, 2).
            ([list("abcR"), list("dReR"), list("fgRh")], "Y"),
        ]
        for grid, absent in samples:
            compare(grid, absent)

        ragged = [[[1, 2], [1]], [[1], [1, 2]], [[], [1]], [[1], [], [1]], [["R", "G"], ["R"]]]
        for grid in ragged:
            with self.assertRaises(ValueError, msg=f"longest_line seed {SEED} {grid!r}"):
                solution.longest_line(grid)
            with self.assertRaises(ValueError, msg=f"streaming seed {SEED} {grid!r}"):
                solution.longest_line_streaming(row for row in grid)
            checked += 2

        lines = ["R R R G", "  R\tG  B ", "", "   ", "a  bb\tccc", "1 2 3", "x"]
        if solution.parse_rows(lines) != oracle_parse(lines):
            self.fail(f"parse_rows seed {SEED} {lines!r}")
        checked += 1

        palettes = [[0, 1], [-2, 0, 3], ["R", "G", "B"], ["R"], [None, "x"]]
        # Run at least 500 random grids. A few dozen grids reached 500 comparisons but
        # missed bugs that need a rare shape, such as an 8-connected region that the
        # search can enter only through one up-left diagonal step.
        grids = 0
        while grids < 500 or checked < 500:
            if rng.random() < 0.05:
                widths = [rng.randint(0, 4) for _ in range(rng.randint(2, 4))]
                if len(set(widths)) > 1:
                    grid = [[rng.randrange(2) for _ in range(w)] for w in widths]
                    with self.assertRaises(ValueError, msg=f"longest_line seed {SEED} {grid!r}"):
                        solution.longest_line(grid)
                    with self.assertRaises(ValueError, msg=f"streaming seed {SEED} {grid!r}"):
                        solution.longest_line_streaming(row for row in grid)
                    checked += 2
                continue
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            palette = rng.choice(palettes)
            grid = [[rng.choice(palette) for _ in range(cols)] for _ in range(rows)]
            if rng.random() < 0.2:
                grid = tuple(tuple(row) for row in grid)
            compare(grid, "absent")
            grids += 1

        lines = [" ".join(rng.choice(["R", "G", "BB"]) for _ in range(rng.randint(0, 4))) for _ in range(5)]
        if solution.parse_rows(lines) != oracle_parse(lines):
            self.fail(f"parse_rows seed {SEED} {lines!r}")


if __name__ == "__main__":
    unittest.main()
