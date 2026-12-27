"""Tests for g038. Run: practicebank test g038 --target solution"""

import itertools
import random
import unittest

from solution import (
    count_paths,
    count_paths_general,
    count_paths_matrix_power,
    count_paths_ordered_checkpoints,
    count_paths_with_checkpoints,
)

MOTZKIN = [1, 1, 2, 4, 9, 21, 51, 127, 323, 835, 2188, 5798]


def brute_paths(n, m, start_row=None, end_row=None):
    """Enumerate every full path by DFS. Each path is a tuple of rows, one per column."""
    start_row = n - 1 if start_row is None else start_row
    end_row = n - 1 if end_row is None else end_row
    out = []

    def dfs(path):
        if len(path) == m:
            if path[-1] == end_row:
                out.append(tuple(path))
            return
        r = path[-1]
        for dr in (-1, 0, 1):
            nr = r + dr
            if 0 <= nr < n:
                path.append(nr)
                dfs(path)
                path.pop()

    dfs([start_row])
    return out


def brute_count(n, m, checkpoints=(), ordered=False, start_row=None, end_row=None, blocked=()):
    total = 0
    blocked = set(blocked)
    for path in brute_paths(n, m, start_row, end_row):
        cells = [(r, c) for c, r in enumerate(path)]
        if any(cell in blocked for cell in cells):
            continue
        if ordered:
            # Find checkpoints as a subsequence of the visited cells.
            it = iter(cells)
            if all(cp in it for cp in checkpoints):
                total += 1
        else:
            cellset = set(cells)
            if all(cp in cellset for cp in checkpoints):
                total += 1
    return total


class TestBase(unittest.TestCase):
    def test_hand_examples(self):
        self.assertEqual(count_paths(2, 3), 2)
        self.assertEqual(count_paths(3, 3), 2)
        self.assertEqual(count_paths(3, 4), 4)
        self.assertEqual(count_paths(3, 5), 9)

    def test_single_row_only_straight_path(self):
        for m in (1, 2, 10, 500):
            self.assertEqual(count_paths(1, m), 1)

    def test_single_column(self):
        for n in (1, 2, 7):
            self.assertEqual(count_paths(n, 1), 1)

    def test_tall_grid_gives_motzkin(self):
        # With n >= ceil(m/2) rows the height cap never binds, so the count is Motzkin(m-1).
        for m in range(1, len(MOTZKIN) + 1):
            self.assertEqual(count_paths(m, m), MOTZKIN[m - 1])

    def test_invalid_dims(self):
        for n, m in ((0, 3), (3, 0), (-1, 2)):
            with self.assertRaises(ValueError):
                count_paths(n, m)

    def test_large_values_and_mod(self):
        big = count_paths(50, 200)
        self.assertGreater(big, 10 ** 50)
        mod = 10 ** 9 + 7
        self.assertEqual(count_paths(50, 200, mod), big % mod)

    def test_matrix_power_matches(self):
        for n in range(1, 6):
            for m in range(1, 12):
                self.assertEqual(count_paths_matrix_power(n, m), count_paths(n, m))
        mod = 998244353
        self.assertEqual(count_paths_matrix_power(4, 10 ** 6, mod), count_paths(4, 10 ** 6, mod))


class TestCheckpoints(unittest.TestCase):
    def test_empty_checkpoints_equals_base(self):
        self.assertEqual(count_paths_with_checkpoints(3, 5, []), count_paths(3, 5))
        self.assertEqual(count_paths_ordered_checkpoints(3, 5, []), count_paths(3, 5))

    def test_checkpoint_at_start_and_end(self):
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(2, 0), (2, 4)]), 9)

    def test_checkpoint_bad_start_column(self):
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(1, 0)]), 0)

    def test_two_checkpoints_same_column(self):
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(1, 2), (2, 2)]), 0)

    def test_duplicate_checkpoint_counts_once_unordered(self):
        self.assertEqual(
            count_paths_with_checkpoints(3, 5, [(1, 2), (1, 2)]),
            count_paths_with_checkpoints(3, 5, [(1, 2)]),
        )

    def test_hand_example_middle_checkpoint(self):
        # n=3, m=5, must pass (0, 2). Up twice then down twice is the only way: 1 path.
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(0, 2)]), 1)
        # Must pass (1, 2): 2 ways in, 2 ways out = 4.
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(1, 2)]), 4)

    def test_unreachable_checkpoint(self):
        # Row 0 at column 1 needs two rises in one move.
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(0, 1)]), 0)

    def test_ordered_wrong_order_is_zero(self):
        self.assertEqual(count_paths_ordered_checkpoints(3, 5, [(1, 3), (1, 1)]), 0)
        self.assertEqual(count_paths_with_checkpoints(3, 5, [(1, 3), (1, 1)]),
                         count_paths_ordered_checkpoints(3, 5, [(1, 1), (1, 3)]))

    def test_ordered_repeat_is_zero(self):
        self.assertEqual(count_paths_ordered_checkpoints(3, 5, [(1, 2), (1, 2)]), 0)

    def test_out_of_bounds_checkpoint_raises(self):
        with self.assertRaises(ValueError):
            count_paths_with_checkpoints(3, 5, [(3, 1)])
        with self.assertRaises(ValueError):
            count_paths_ordered_checkpoints(3, 5, [(0, 5)])

    def test_mod_with_checkpoints(self):
        cps = [(10, 50), (5, 120)]
        exact = count_paths_with_checkpoints(30, 200, cps)
        self.assertEqual(count_paths_with_checkpoints(30, 200, cps, 1000003), exact % 1000003)

    def test_differential_out_of_grid_after_column_clash(self):
        # Found by the seeded differential test: (2, 0) lies outside the 2 x 1 grid, so by hand the call must raise ValueError.
        with self.assertRaises(ValueError):
            count_paths_with_checkpoints(2, 1, [(0, 0), (1, 0), (2, 0)])


class TestGeneral(unittest.TestCase):
    def test_general_defaults_match_base(self):
        self.assertEqual(count_paths_general(4, 6, 3, 3), count_paths(4, 6))

    def test_blocked_start(self):
        self.assertEqual(count_paths_general(3, 4, 2, 2, blocked=[(2, 0)]), 0)

    def test_blocked_checkpoint(self):
        self.assertEqual(count_paths_general(3, 4, 2, 2, blocked=[(1, 2)], checkpoints=[(1, 2)]), 0)

    def test_other_rows(self):
        self.assertEqual(count_paths_general(3, 3, 0, 2), 1)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(300):
            n = rng.randint(1, 4)
            m = rng.randint(1, 7)
            cells = [(r, c) for r in range(n) for c in range(m)]
            k = rng.randint(0, 3)
            cps = [rng.choice(cells) for _ in range(k)]
            self.assertEqual(count_paths(n, m), brute_count(n, m))
            self.assertEqual(count_paths_with_checkpoints(n, m, cps), brute_count(n, m, cps))
            # Brute force treats a repeated cell as needing two visits, which is impossible.
            self.assertEqual(
                count_paths_ordered_checkpoints(n, m, cps),
                brute_count(n, m, cps, ordered=True),
            )
            s, e = rng.randrange(n), rng.randrange(n)
            blocked = rng.sample(cells, rng.randint(0, min(3, len(cells))))
            self.assertEqual(
                count_paths_general(n, m, s, e, blocked=blocked, checkpoints=cps),
                brute_count(n, m, cps, start_row=s, end_row=e, blocked=blocked),
            )

    def test_all_single_checkpoints_sum(self):
        # Every path visits exactly one cell per column, so summing over a column's rows
        # of the single-checkpoint counts gives the base count.
        for n, m in itertools.product(range(1, 5), range(1, 7)):
            base = count_paths(n, m)
            for c in range(m):
                self.assertEqual(sum(count_paths_with_checkpoints(n, m, [(r, c)]) for r in range(n)), base)



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_overflow_boundaries_documented(self):
        # Tall grids give Motzkin numbers. These are the overflow points the notes cite.
        self.assertLessEqual(count_paths(26, 24), 2**31 - 1)
        self.assertGreater(count_paths(27, 25), 2**31 - 1)
        self.assertLessEqual(count_paths(47, 45), 2**63 - 1)
        self.assertGreater(count_paths(48, 46), 2**63 - 1)

    def test_wide_short_grid_large_m(self):
        # n = 2 gives 2^(m-2) paths for m >= 2, and the matrix power must agree under a modulus.
        mod = 10**9 + 7
        self.assertEqual(count_paths(2, 2000, mod), pow(2, 1998, mod))
        self.assertEqual(count_paths_matrix_power(2, 10**18, mod), pow(2, 10**18 - 2, mod))

    def test_ordered_equals_unordered_when_sorted(self):
        cps = [(1, 2), (0, 3), (2, 5)]
        self.assertEqual(
            count_paths_ordered_checkpoints(3, 7, cps),
            count_paths_with_checkpoints(3, 7, list(reversed(cps))),
        )
        self.assertEqual(count_paths_ordered_checkpoints(3, 7, list(reversed(cps))), 0)

    def test_checkpoint_column_zero_and_last(self):
        self.assertEqual(count_paths_with_checkpoints(3, 4, [(2, 0), (2, 3)]), 4)
        self.assertEqual(count_paths_with_checkpoints(3, 4, [(1, 3)]), 0)

if __name__ == "__main__":
    unittest.main()
