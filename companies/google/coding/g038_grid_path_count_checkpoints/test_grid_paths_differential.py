"""List every walk through a small grid one row step at a time and count the walks that meet each rule."""
from __future__ import annotations

import random
import unittest

SEED = 20261211

PRIMES = (2, 3, 5, 7, 11, 13, 1000003)

_WALKS = {}


def all_walks(n, m, start_row):
    """Every row sequence of length m that starts at start_row and changes row by at most one per column."""
    key = (n, m, start_row)
    if key not in _WALKS:
        out = []

        def walk(rows):
            if len(rows) == m:
                out.append(tuple(rows))
                return
            last = rows[-1]
            for nxt in (last - 1, last, last + 1):
                if 0 <= nxt < n:
                    rows.append(nxt)
                    walk(rows)
                    rows.pop()

        walk([start_row])
        _WALKS[key] = out
    return _WALKS[key]


def in_order(cells, checkpoints):
    """True when checkpoints appear in cells as a subsequence, each one matched by its own visit."""
    pos = 0
    for cp in checkpoints:
        while pos < len(cells) and cells[pos] != cp:
            pos += 1
        if pos == len(cells):
            return False
        pos += 1
    return True


def oracle(n, m, start_row=None, end_row=None, blocked=(), checkpoints=(), ordered=False, mod=None):
    """Count the listed walks that end at end_row, avoid blocked cells and meet the checkpoints."""
    start_row = n - 1 if start_row is None else start_row
    end_row = n - 1 if end_row is None else end_row
    blocked = set(blocked)
    checkpoints = list(checkpoints)
    total = 0
    for rows in all_walks(n, m, start_row):
        if rows[-1] != end_row:
            continue
        cells = [(r, c) for c, r in enumerate(rows)]
        if any(cell in blocked for cell in cells):
            continue
        if ordered:
            if not in_order(cells, checkpoints):
                continue
        elif not set(checkpoints) <= set(cells):
            continue
        total += 1
    return total % mod if mod is not None else total


class GridPathsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(got, want, label, case):
            if got != want:
                self.fail(f"{label} got {got} want {want} seed {SEED} {case!r}")

        # Non-positive sizes raise ValueError in every entry point.
        for n, m in ((0, 3), (3, 0), (-1, 2), (2, -4), (0, 0)):
            for label, call in (
                ("count_paths", lambda: solution.count_paths(n, m)),
                ("matrix_power", lambda: solution.count_paths_matrix_power(n, m)),
                ("checkpoints", lambda: solution.count_paths_with_checkpoints(n, m, [])),
                ("ordered", lambda: solution.count_paths_ordered_checkpoints(n, m, [])),
                ("general", lambda: solution.count_paths_general(n, m, 0, 0)),
            ):
                with self.assertRaises(ValueError, msg=f"{label} seed {SEED} {(n, m)!r}"):
                    call()
                checked += 1

        # A checkpoint outside the grid raises ValueError, even beside valid ones.
        # question.md states this rule without exceptions, so it also holds when two
        # in-grid checkpoints share a column, whatever order the list has.
        bad_lists = [
            (2, 1, [(0, 0), (1, 0), (2, 0)]),
            (2, 1, [(2, 0), (0, 0), (1, 0)]),
            (3, 5, [(1, 2), (2, 2), (0, 7)]),
            (3, 5, [(3, 1)]),
            (3, 5, [(0, 5)]),
            (3, 5, [(-1, 2)]),
            (3, 5, [(1, -1)]),
            (3, 5, [(1, 1), (2, 9)]),
            (3, 5, [(4, 4), (1, 1)]),
            (1, 1, [(0, 1)]),
            (2, 3, [(1, 2), (1, 2), (2, 0)]),
        ]
        for n, m, cps in bad_lists:
            with self.assertRaises(ValueError, msg=f"checkpoints seed {SEED} {(n, m, cps)!r}"):
                solution.count_paths_with_checkpoints(n, m, cps)
            with self.assertRaises(ValueError, msg=f"ordered seed {SEED} {(n, m, cps)!r}"):
                solution.count_paths_ordered_checkpoints(n, m, cps)
            with self.assertRaises(ValueError, msg=f"general seed {SEED} {(n, m, cps)!r}"):
                solution.count_paths_general(n, m, n - 1, n - 1, checkpoints=cps)
            checked += 3

        # Hand-picked shapes: one row, one column, the question's examples and a 10 by 10 grid.
        for n, m in ((1, 1), (1, 2), (1, 9), (5, 1), (2, 2), (2, 3), (3, 3), (3, 4), (3, 5), (10, 10)):
            want = oracle(n, m)
            same(solution.count_paths(n, m), want, "count_paths", (n, m))
            same(solution.count_paths_matrix_power(n, m), want, "matrix_power", (n, m))
            same(solution.count_paths_with_checkpoints(n, m, []), want, "checkpoints", (n, m, []))
            same(solution.count_paths_ordered_checkpoints(n, m, []), want, "ordered", (n, m, []))
            same(solution.count_paths_general(n, m, n - 1, n - 1), want, "general", (n, m))
            for p in (2, 7):
                same(solution.count_paths(n, m, p), want % p, "count_paths mod", (n, m, p))
                same(solution.count_paths_matrix_power(n, m, p), want % p, "matrix_power mod", (n, m, p))
            checked += 9
        self.assertEqual(oracle(10, 10), 835)
        self.assertEqual(oracle(3, 5), 9)

        # Hand-picked checkpoint lists: start and end cells, column 0 off the start row,
        # one column twice, duplicates, a reversed order and an unreachable cell.
        cp_cases = [
            (3, 5, [(2, 0), (2, 4)]),
            (3, 5, [(1, 0)]),
            (3, 5, [(1, 2), (2, 2)]),
            (3, 5, [(1, 2), (1, 2)]),
            (3, 5, [(0, 2)]),
            (3, 5, [(1, 3), (1, 1)]),
            (3, 5, [(1, 1), (1, 3)]),
            (3, 5, [(0, 1)]),
            (3, 7, [(1, 2), (0, 3), (2, 5)]),
            (3, 7, [(2, 5), (0, 3), (1, 2)]),
            (3, 4, [(1, 3)]),
            (1, 4, [(0, 0), (0, 3), (0, 1)]),
            (4, 1, [(3, 0), (3, 0)]),
            (4, 1, [(2, 0)]),
        ]
        for n, m, cps in cp_cases:
            same(solution.count_paths_with_checkpoints(n, m, cps), oracle(n, m, checkpoints=cps),
                 "checkpoints", (n, m, cps))
            same(solution.count_paths_ordered_checkpoints(n, m, cps),
                 oracle(n, m, checkpoints=cps, ordered=True), "ordered", (n, m, cps))
            same(solution.count_paths_general(n, m, n - 1, n - 1, checkpoints=cps),
                 oracle(n, m, checkpoints=cps), "general", (n, m, cps))
            checked += 3
        # The unordered version takes any iterable, so a one-pass generator must work too.
        cps = [(1, 2), (2, 4), (1, 1)]
        same(solution.count_paths_with_checkpoints(3, 5, (c for c in cps)), oracle(3, 5, checkpoints=cps),
             "checkpoints generator", (3, 5, cps))
        same(solution.count_paths_general(3, 5, 2, 2, blocked=(c for c in [(0, 2)]), checkpoints=(c for c in cps)),
             oracle(3, 5, blocked=[(0, 2)], checkpoints=cps), "general generator", (3, 5, cps))
        checked += 2

        # Hand-picked general cases: blocked start, blocked end, blocked checkpoint, other rows.
        gen_cases = [
            (3, 4, 2, 2, [(2, 0)], []),
            (3, 4, 2, 2, [(2, 3)], []),
            (3, 4, 2, 2, [(1, 2)], [(1, 2)]),
            (3, 3, 0, 2, [], []),
            (3, 3, 2, 0, [], []),
            (3, 1, 1, 1, [], []),
            (3, 1, 0, 2, [], []),
            (4, 5, 0, 3, [(1, 1), (2, 2)], []),
            (2, 4, 0, 0, [(0, 1), (1, 1)], []),
            (1, 3, 0, 0, [(0, 1)], [(0, 2)]),
        ]
        for n, m, s, e, blocked, cps in gen_cases:
            case = (n, m, s, e, blocked, cps)
            same(solution.count_paths_general(n, m, s, e, blocked=blocked, checkpoints=cps),
                 oracle(n, m, s, e, blocked, cps), "general", case)
            checked += 1

        # Wide grids with one or two rows have closed forms: 1 path, and 2^(m-2) paths for m >= 2.
        for m in (2, 3, 60, 10 ** 6, 10 ** 18):
            for p in (13, 1000003):
                same(solution.count_paths_matrix_power(1, m, p), 1 % p, "matrix_power one row", (1, m, p))
                same(solution.count_paths_matrix_power(2, m, p), pow(2, m - 2, p), "matrix_power two rows", (2, m, p))
                checked += 2
        for m in (2, 5, 300):
            same(solution.count_paths(2, m), 2 ** (m - 2), "count_paths two rows", (2, m))
            same(solution.count_paths(1, m, 7), 1, "count_paths one row", (1, m))
            checked += 2

        # Random small grids, with checkpoints often taken from a real walk so answers are often nonzero.
        rounds = 0
        while checked < 500 or rounds < 300:
            rounds += 1
            n = rng.randint(1, 4)
            m = rng.randint(1, 7)
            cells = [(r, c) for r in range(n) for c in range(m)]
            mod = rng.choice((None, None, None) + PRIMES)
            k = rng.randint(0, 4)
            if rng.random() < 0.5:
                walk = rng.choice(all_walks(n, m, n - 1))
                on_walk = [(r, c) for c, r in enumerate(walk)]
                cps = [rng.choice(on_walk) for _ in range(k)]
            else:
                cps = [rng.choice(cells) for _ in range(k)]
            if rng.random() < 0.5:
                cps.sort(key=lambda cell: cell[1])
            case = (n, m, cps, mod)

            same(solution.count_paths(n, m, mod), oracle(n, m, mod=mod), "count_paths", (n, m, mod))
            same(solution.count_paths_matrix_power(n, m, mod), oracle(n, m, mod=mod), "matrix_power", (n, m, mod))
            same(solution.count_paths_with_checkpoints(n, m, list(cps), mod),
                 oracle(n, m, checkpoints=cps, mod=mod), "checkpoints", case)
            same(solution.count_paths_ordered_checkpoints(n, m, list(cps), mod),
                 oracle(n, m, checkpoints=cps, ordered=True, mod=mod), "ordered", case)

            s, e = rng.randrange(n), rng.randrange(n)
            blocked = rng.sample(cells, rng.randint(0, min(3, len(cells))))
            if cps and rng.random() < 0.2:
                blocked.append(rng.choice(cps))
            gcase = (n, m, s, e, blocked, cps, mod)
            same(solution.count_paths_general(n, m, s, e, blocked=list(blocked), checkpoints=list(cps), mod=mod),
                 oracle(n, m, s, e, blocked, cps, mod=mod), "general", gcase)
            checked += 5


if __name__ == "__main__":
    unittest.main()
