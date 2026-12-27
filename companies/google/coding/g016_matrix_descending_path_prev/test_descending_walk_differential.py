"""List every legal walk of a small grid one cell at a time and compare length, walk and count."""
from __future__ import annotations

import random
import unittest

SEED = 20261211

STEPS_4 = [(-1, 0), (0, -1), (0, 1), (1, 0)]
STEPS_8 = STEPS_4 + [(-1, -1), (-1, 1), (1, -1), (1, 1)]
RULE_NAMES = ("either", "current", "both")


def step_ok(rule, prev_value, cur_value, next_value):
    """The step test from question.md, written with max and min of the two looked-at values."""
    if prev_value is None or rule == "current":
        return next_value < cur_value
    if rule == "either":
        return next_value < max(prev_value, cur_value)
    return next_value < min(prev_value, cur_value)


def all_walks(grid, diagonal, rule):
    """Every legal walk as a tuple of (row, col) cells, found by extending walks with a work list."""
    if not grid or not grid[0]:
        return []
    rows, cols = len(grid), len(grid[0])
    steps = STEPS_8 if diagonal else STEPS_4
    done = []
    todo = [((r, c),) for r in range(rows) for c in range(cols)]
    while todo:
        walk = todo.pop()
        done.append(walk)
        r, c = walk[-1]
        prev_value = grid[walk[-2][0]][walk[-2][1]] if len(walk) >= 2 else None
        for dr, dc in steps:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and step_ok(rule, prev_value, grid[r][c], grid[nr][nc]):
                todo.append(walk + ((nr, nc),))
    return done


def oracle(grid, diagonal, rule):
    """Return (longest length, set of longest walks, number of walks)."""
    walks = all_walks(grid, diagonal, rule)
    best = max((len(w) for w in walks), default=0)
    longest = {w for w in walks if len(w) == best}
    return best, longest, len(walks)


def random_grid(rng):
    rows, cols = rng.choice([(1, 1), (1, 3), (1, 5), (2, 2), (2, 3), (3, 1), (3, 3), (2, 4), (4, 1), (3, 4)])
    kind = rng.random()
    if kind < 0.15:
        pool = [-(10**18), -1, 0, 10**18 - 1, 10**18, 10**30]
        return [[rng.choice(pool) for _ in range(cols)] for _ in range(rows)]
    lo = rng.choice([-4, -1, 0])
    hi = lo + rng.choice([1, 2, 4, 8])
    return [[rng.randint(lo, hi) for _ in range(cols)] for _ in range(rows)]


class DescendingWalkDifferential(unittest.TestCase):
    def compare(self, solution, grid, diagonal, rule, mod, use_defaults):
        """Check all three public functions on one input. Returns the number of comparisons."""
        best, longest, count = oracle(grid, diagonal, rule)
        label = f"seed {SEED} {(grid, diagonal, rule, mod)!r}"
        if use_defaults:
            got_len = solution.longest_descending_path(grid)
            got_cells = solution.longest_descending_path_cells(grid)
            got_count = solution.count_descending_paths(grid)
        else:
            got_len = solution.longest_descending_path(grid, diagonal, rule)
            got_cells = solution.longest_descending_path_cells(grid, diagonal=diagonal, rule=rule)
            got_count = solution.count_descending_paths(grid, diagonal, rule, mod)
        if got_len != best:
            self.fail(f"longest length {got_len} != {best} {label}")
        if not isinstance(got_cells, list) or tuple(map(tuple, got_cells)) not in (longest or {()}):
            self.fail(f"walk {got_cells!r} is not a longest legal walk {label}")
        if got_count != count % mod:
            self.fail(f"walk count {got_count} != {count % mod} {label}")
        return 3

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        default_mod = 10**9 + 7
        self.assertEqual(solution.MOD, default_mod)

        # Sanity check of the oracle itself against the worked examples in question.md.
        table = [
            ([[5, 3], [1, 4]], False, 4),
            ([[9, 1, 8, 2, 7]], False, 6),
            ([[5, 3, 4]], False, 4),
            ([[3, 9], [9, 1]], False, 2),
            ([[3, 9], [9, 1]], True, 4),
            ([[2, 2], [2, 2]], False, 1),
            ([[7]], False, 1),
            ([], False, 0),
        ]
        for grid, diagonal, want in table:
            self.assertEqual(oracle(grid, diagonal, "either")[0], want, (grid, diagonal))
        self.assertEqual(oracle([[5, 3], [1, 4]], False, "current")[0], 2)
        self.assertEqual(oracle([[9, 1, 8, 2, 7]], False, "current")[0], 2)

        samples = [
            [],
            [[]],
            [[], []],
            [[7]],
            [[-7]],
            [[2, 2], [2, 2]],
            [[5, 3], [1, 4]],
            [[9, 1, 8, 2, 7]],
            [[5, 3, 4]],
            [[3, 9], [9, 1]],
            [[5, 0], [0, 4]],
            [[5, 3, 4], [1, 2, 0]],
            [[3, 3, 3], [3, 1, 3]],
            [[4], [1], [3], [0]],
            [[-1, -5], [-3, -2]],
            [[10**18, -(10**18), 10**18 - 1]],
            [[10**30, 10**30 - 1], [-(10**30), 10**30 - 2]],
            [[6, 5, 4, 3, 2, 1]],
        ]
        mods = [default_mod, 2, 5]
        for grid in samples:
            checked += self.compare(solution, grid, False, "either", default_mod, True)
            for diagonal in (False, True):
                for rule in RULE_NAMES:
                    mods.append(mods.pop(0))
                    checked += self.compare(solution, grid, diagonal, rule, mods[0], False)

        for grid in ([[1]], [[3, 1], [2, 0]]):
            with self.assertRaises(ValueError):
                solution.longest_descending_path(grid, rule="nope")
            checked += 1

        # The hand-picked samples above make about 380 comparisons, so the random loop runs on to
        # 1000 to give it a few hundred random grids of its own.
        while checked < 1000:
            grid = random_grid(rng)
            if rng.random() < 0.25:
                checked += self.compare(solution, grid, False, "either", default_mod, True)
                continue
            diagonal = rng.random() < 0.5
            rule = rng.choice(RULE_NAMES)
            mod = rng.choice([default_mod, default_mod, 1, 2, 3, 7, 97])
            checked += self.compare(solution, grid, diagonal, rule, mod, False)


if __name__ == "__main__":
    unittest.main()
