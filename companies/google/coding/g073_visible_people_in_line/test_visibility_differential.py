"""Checks every pair of people by scanning the heights strictly between them and counting who sees whom."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211
DIRECTIONS = ("both", "front", "back")


def sees_main(h, a, b):
    """Main rule: nobody strictly between a and b is taller than both of them."""
    lo, hi = min(a, b), max(a, b)
    tallest_of_pair = max(h[a], h[b])
    return all(h[k] <= tallest_of_pair for k in range(lo + 1, hi))


def sees_classic(h, a, b):
    """Classic rule: everybody strictly between a and b is shorter than both of them."""
    lo, hi = min(a, b), max(a, b)
    shorter_of_pair = min(h[a], h[b])
    return all(h[k] < shorter_of_pair for k in range(lo + 1, hi))


def oracle_counts(h, rule, direction="both"):
    n = len(h)
    out = []
    for i in range(n):
        if direction == "front":
            others = range(0, i)
        elif direction == "back":
            others = range(i + 1, n)
        else:
            others = [j for j in range(n) if j != i]
        out.append(sum(1 for j in others if rule(h, i, j)))
    return out


def oracle_last(h, rule):
    if not h:
        return 0
    last = len(h) - 1
    return sum(1 for j in range(last) if rule(h, last, j))


def oracle_pairs(h):
    return sum(1 for a, b in itertools.combinations(range(len(h)), 2) if sees_main(h, a, b))


def oracle_watcher(h):
    """After each arrival, count the people in front that the newcomer sees, using only the prefix so far."""
    out = []
    for i in range(len(h)):
        prefix = h[: i + 1]
        out.append(sum(1 for j in range(i) if sees_main(prefix, i, j)))
    return out


def random_heights(rng):
    n = rng.randint(0, 12)
    style = rng.randrange(5)
    if style == 0:
        return [rng.randint(-3, 3) for _ in range(n)]
    if style == 1:
        h = []
        while len(h) < n:
            h.extend([rng.randint(0, 4)] * rng.randint(1, 4))
        return h[:n]
    if style == 2:
        return [rng.randint(-50, 50) for _ in range(n)]
    if style == 3:
        big = 10**18
        return [rng.choice([-big, -1, 0, 1, big - 1, big, 10**30]) for _ in range(n)]
    return [rng.randint(1, 3) for _ in range(n)]


class VisibilityDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def compare(h):
            nonlocal checked
            for d in DIRECTIONS:
                got = solution.visible_counts(list(h), d)
                if got != oracle_counts(h, sees_main, d):
                    self.fail(f"visible_counts {d} seed {SEED} {h!r} got {got!r}")
                got = solution.visible_counts_classic(list(h), d)
                if got != oracle_counts(h, sees_classic, d):
                    self.fail(f"visible_counts_classic {d} seed {SEED} {h!r} got {got!r}")
                checked += 2
            got = solution.visible_counts(list(h))
            if got != oracle_counts(h, sees_main):
                self.fail(f"visible_counts default seed {SEED} {h!r} got {got!r}")
            got = solution.visible_counts_classic(list(h))
            if got != oracle_counts(h, sees_classic):
                self.fail(f"visible_counts_classic default seed {SEED} {h!r} got {got!r}")
            got = solution.last_person_visible(list(h))
            if got != oracle_last(h, sees_main):
                self.fail(f"last_person_visible seed {SEED} {h!r} got {got!r}")
            got = solution.last_person_visible_classic(list(h))
            if got != oracle_last(h, sees_classic):
                self.fail(f"last_person_visible_classic seed {SEED} {h!r} got {got!r}")
            got = solution.total_visible_pairs(list(h))
            if got != oracle_pairs(h):
                self.fail(f"total_visible_pairs seed {SEED} {h!r} got {got!r}")
            watcher = solution.LineWatcher()
            got = [watcher.add(x) for x in h]
            if got != oracle_watcher(h):
                self.fail(f"LineWatcher seed {SEED} {h!r} got {got!r}")
            checked += 6

        samples = [
            [],
            [7],
            [0],
            [-4],
            [3, 9],
            [9, 3],
            [4, 4],
            [4] * 6,
            [5, 9, 5, 5],
            [3, 8, 3],
            [3, 8, 8, 3],
            [1, 10, 6, 7, 9, 8, 2, 4, 3, 5],
            list(range(1, 8)),
            list(range(7, 0, -1)),
            [-1, -5, -1, -5, -1],
            [0, 0, -1, 0, 0],
            [2, 1, 2, 1, 2, 1, 2],
            [10**18, -(10**18), 10**18 - 1, 0],
            [10**30, 10**30, -(10**30), 10**30],
            [1, 3, 2, 3, 1],
        ]
        for h in samples:
            compare(h)
        # The contract names the lowercase strings only. It says nothing about case folding,
        # so every bad value here is a word that no reading of the contract accepts.
        for bad in ("sideways", "up", "", "middle"):
            with self.assertRaises(ValueError):
                solution.visible_counts([1, 2], bad)
            with self.assertRaises(ValueError):
                solution.visible_counts_classic([1, 2], bad)
            checked += 2
        random_lines = 0
        while checked < 500 or random_lines < 500:
            compare(random_heights(rng))
            random_lines += 1
        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
