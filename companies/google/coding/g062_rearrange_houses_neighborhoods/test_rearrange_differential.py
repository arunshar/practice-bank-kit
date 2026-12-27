"""Exhaustive search over every way to send each house number to distinct rows, on small inputs."""
from __future__ import annotations

import random
import unittest
from collections import Counter
from functools import lru_cache
from itertools import combinations

SEED = 20261211
RANDOM_LAYOUTS = 1500


def oracle_feasible(houses):
    """Try every choice of distinct rows for every house number and report whether one fills each row exactly."""
    caps = tuple(len(row) for row in houses)
    items = list(Counter(x for row in houses for x in row).items())

    @lru_cache(maxsize=None)
    def go(idx, left):
        if idx == len(items):
            return all(c == 0 for c in left)
        _, count = items[idx]
        for chosen in combinations(range(len(left)), count):
            if all(left[i] > 0 for i in chosen):
                nxt = list(left)
                for i in chosen:
                    nxt[i] -= 1
                if go(idx + 1, tuple(nxt)):
                    return True
        return False

    return go(0, caps)


def oracle_min_neighborhoods(values):
    """Try k = 0, 1, 2, ... groups and return the first k where some assignment has no repeat in any group."""
    # The search still tries every assignment. Visiting equal values together, most common first,
    # only changes the order of the search so that dead ends show up early and the test stays fast.
    values = [v for v, c in Counter(values).most_common() for _ in range(c)]

    def fits(k):
        groups = [set() for _ in range(k)]

        def place(idx):
            if idx == len(values):
                return True
            v = values[idx]
            tried_empty = False
            for g in groups:
                if v in g:
                    continue
                if not g:
                    if tried_empty:
                        continue
                    tried_empty = True
                g.add(v)
                if place(idx + 1):
                    return True
                g.discard(v)
            return False

        return place(0)

    k = 0
    while not fits(k):
        k += 1
    return k


def arrangement_problem(original, out, strict):
    """Return a reason string when `out` breaks the rules for `original`, or None when it is valid."""
    if not isinstance(out, list) or len(out) != len(original):
        return f"wrong row count {out!r}"
    for a, b in zip(original, out):
        if not isinstance(b, list) or len(b) != len(a):
            return f"row length changed {out!r}"
        for i in range(len(b) - 1):
            if strict and not b[i] < b[i + 1]:
                return f"row not strictly increasing {b!r}"
            if not strict and not b[i] <= b[i + 1]:
                return f"row not non-decreasing {b!r}"
    if Counter(x for r in original for x in r) != Counter(x for r in out for x in r):
        return f"house numbers not preserved {out!r}"
    return None


class RearrangeDifferential(unittest.TestCase):
    def check_houses(self, solution, houses):
        """Compare every houses-based function with the oracles and return how many comparisons ran."""
        snap = [list(r) for r in houses]
        expect = oracle_feasible(houses)
        checked = 0

        got = solution.is_feasible(houses)
        if got != expect:
            self.fail(f"is_feasible gave {got} expected {expect} seed {SEED} {houses!r}")
        checked += 1

        out = solution.rearrange(houses)
        if houses != snap:
            self.fail(f"rearrange mutated its input seed {SEED} {snap!r}")
        if out is houses:
            self.fail(f"rearrange returned the input object, not a copy, seed {SEED} {houses!r}")
        if expect:
            reason = arrangement_problem(houses, out, strict=True)
            if reason:
                self.fail(f"rearrange {reason} seed {SEED} {houses!r}")
        elif out != snap:
            self.fail(f"rearrange gave {out!r} for an impossible input, expected it unchanged, seed {SEED} {houses!r}")
        if solution.rearrange(houses) != out:
            self.fail(f"rearrange is not deterministic seed {SEED} {houses!r}")
        checked += 1

        if len({len(r) for r in houses}) <= 1:
            got = solution.is_feasible_equal_rows(houses)
            if got != expect:
                self.fail(f"is_feasible_equal_rows gave {got} expected {expect} seed {SEED} {houses!r}")
            checked += 1

        out = solution.rearrange_non_strict(houses)
        if houses != snap:
            self.fail(f"rearrange_non_strict mutated its input seed {SEED} {snap!r}")
        reason = arrangement_problem(houses, out, strict=False)
        if reason:
            self.fail(f"rearrange_non_strict {reason} seed {SEED} {houses!r}")
        checked += 1

        flat = [x for r in houses for x in r]
        got = solution.min_neighborhoods(flat)
        want = oracle_min_neighborhoods(flat)
        if got != want:
            self.fail(f"min_neighborhoods gave {got} expected {want} seed {SEED} {flat!r}")
        checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        big = 10**18
        samples = [
            [],
            [[]],
            [[], []],
            [[5]],
            [[3, 1, 2]],
            [[2, 2]],
            [[1, 2], [1, 3], [2, 3]],
            [[1, 1, 2], [2, 3, 3]],
            [[5, 5], [5]],
            [[1], [2], [1, 2, 3, 3]],
            [[7, 1], [7], [7, 2]],
            [[], [3], []],
            [[4, 4], [4, 1]],
            [[big, -big], [big, 0]],
            [[-big, -big], [-big]],
            [[-1, -1, -1], [-1], [-1]],
            [[9], [9, 1], [9, 2, 3, 4]],
            [[1], [2], [1, 3, 4]],
            [[1], [1], [2, 3, 1, 4], [2, 3]],
            [[1, 1], [2, 2]],
            [[1, 1], [1, 2]],
            [[0, 0], [0, 0], [0, 0]],
            [[2, 1], [1, 2], [], [3]],
        ]
        for houses in samples:
            checked += self.check_houses(solution, houses)

        for values, want in (
            ([], 0),
            (["a"], 1),
            (["a", "a", "b"], 2),
            ([(1, 2), (1, 2), (1, 2), None], 3),
            ([big, -big, big, big, -big], 3),
        ):
            got = solution.min_neighborhoods(values)
            if got != want or oracle_min_neighborhoods(values) != want:
                self.fail(f"min_neighborhoods gave {got} expected {want} seed {SEED} {values!r}")
            checked += 1

        pools = [
            [1, 2, 3],
            [-2, -1, 0, 0, 1],
            [0, 0, 0, 1, 2, 3, 4],
            [-big, 5, 5, 5, big],
            [1, 2, 3, 4, 5, 6, 7],
        ]
        # Keep going past 500 comparisons until enough distinct random layouts have run,
        # so the rarer infeasible shapes (counts fit, but a long row runs short) show up often.
        rounds = 0
        while checked < 500 or rounds < RANDOM_LAYOUTS:
            rounds += 1
            pool = rng.choice(pools)
            r = rng.randint(1, 6)
            if rng.random() < 0.3:
                length = rng.randint(0, 4)
                houses = [[rng.choice(pool) for _ in range(length)] for _ in range(r)]
            else:
                houses = [[rng.choice(pool) for _ in range(rng.randint(0, 4))] for _ in range(r)]
            checked += self.check_houses(solution, houses)

            values = [rng.choice(["x", "y", "z", -1, -1, 0, (2, 3)]) for _ in range(rng.randint(0, 7))]
            got = solution.min_neighborhoods(values)
            want = oracle_min_neighborhoods(values)
            if got != want:
                self.fail(f"min_neighborhoods gave {got} expected {want} seed {SEED} {values!r}")
            checked += 1


if __name__ == "__main__":
    unittest.main()
