"""Tests for a075. They import only public names from solution."""

import random
import unittest
from itertools import combinations, combinations_with_replacement

from solution import (
    min_cable_moves,
    min_cable_moves_from_text,
    plan_cable_moves,
    running_cable_moves,
)

EXAMPLES = [
    (4, [(0, 1), (0, 2), (1, 2)], 1),
    (6, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3)], 2),
    (6, [(0, 1), (0, 2), (0, 3), (1, 2)], -1),
    (1, [], 0),
    (2, [], -1),
    (3, [(0, 1), (0, 1)], 1),
    (4, [(0, 1), (1, 2), (2, 3)], 0),
]

INVALID = [
    (0, []),
    (-1, []),
    (True, []),
    (2.0, [(0, 1)]),
    (3, [(0, 1), (1, -1)]),
    (3, [(-1, 1), (1, 2)]),
    (3, [(0, 1), (1, 3)]),
    (3, [(3, 1), (1, 2)]),
    (3, [(0, 1), (2, 2)]),
    (3, [(0, 1), (1, 2.0)]),
    (3, [(0, 1), (True, 2)]),
    (9, [(0, 9)]),  # too few cables as well, but the bad label must win
]


def group_count(n, cables):
    """Count groups with a plain graph search."""
    neighbors = [[] for _ in range(n)]
    for u, v in cables:
        neighbors[u].append(v)
        neighbors[v].append(u)
    seen = [False] * n
    groups = 0
    for start in range(n):
        if seen[start]:
            continue
        groups += 1
        seen[start] = True
        stack = [start]
        while stack:
            for y in neighbors[stack.pop()]:
                if not seen[y]:
                    seen[y] = True
                    stack.append(y)
    return groups


def brute_force_table(n, m):
    """Map every layout of m cables on n computers to its true answer.

    A move can be undone by another move, so one breadth-first search that
    starts from all connected layouts gives every shortest distance.
    """
    pairs = list(combinations(range(n), 2))
    layouts = list(combinations_with_replacement(pairs, m))
    table = {c: 0 for c in layouts if group_count(n, c) == 1}
    frontier = list(table)
    while frontier:
        following = []
        for layout in frontier:
            for i in range(m):
                rest = layout[:i] + layout[i + 1:]
                for pair in pairs:
                    moved = tuple(sorted(rest + (pair,)))
                    if moved not in table:
                        table[moved] = table[layout] + 1
                        following.append(moved)
        frontier = following
    return {c: table.get(c, -1) for c in layouts}


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for n, cables, expected in EXAMPLES:
            with self.subTest(n=n, cables=cables):
                self.assertEqual(min_cable_moves(n, cables), expected)

    def test_exactly_enough_cables(self):
        # Five computers and four cables: a square plus one lone computer.
        square = [(0, 1), (1, 2), (2, 3), (3, 0)]
        self.assertEqual(min_cable_moves(5, square), 1)
        self.assertEqual(min_cable_moves(6, square), -1)

    def test_spare_cables_in_different_groups(self):
        triangles = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)]
        self.assertEqual(min_cable_moves(6, triangles), 1)
        self.assertEqual(min_cable_moves(7, triangles), 2)
        self.assertEqual(min_cable_moves(8, triangles), -1)

    def test_input_is_not_changed(self):
        cables = [(1, 2), (0, 1), (0, 2)]
        min_cable_moves(4, cables)
        plan_cable_moves(4, cables)
        running_cable_moves(4, cables)
        self.assertEqual(cables, [(1, 2), (0, 1), (0, 2)])

    def test_invalid_input(self):
        for function in (min_cable_moves, plan_cable_moves, running_cable_moves):
            for n, cables in INVALID:
                with self.subTest(function=function.__name__, n=n, cables=cables):
                    with self.assertRaises(ValueError):
                        function(n, cables)

    def test_every_small_layout_against_brute_force(self):
        for n in range(2, 5):
            for m in range(0, 5):
                for layout, expected in brute_force_table(n, m).items():
                    self.assertEqual(min_cable_moves(n, layout), expected, (n, layout))

    def test_random_against_brute_force(self):
        rng = random.Random(75)
        for n, m in [(5, 3), (5, 4), (5, 5), (6, 5)]:
            table = brute_force_table(n, m)
            pairs = list(combinations(range(n), 2))
            for _ in range(300):
                layout = tuple(sorted(rng.choice(pairs) for _ in range(m)))
                cables = [p if rng.random() < 0.5 else p[::-1] for p in layout]
                rng.shuffle(cables)
                self.assertEqual(min_cable_moves(n, cables), table[layout], (n, cables))

    def test_large_inputs(self):
        n = 200_000
        path = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(min_cable_moves(n, path), 0)
        self.assertEqual(min_cable_moves(n, path[::-1]), 0)
        self.assertEqual(min_cable_moves(n, path[:-1]), -1)
        self.assertEqual(min_cable_moves(n, [(0, 1)] * n), n - 2)


class TextTests(unittest.TestCase):
    def test_examples(self):
        for n, cables, expected in EXAMPLES:
            lines = [f"{n} {len(cables)}"] + [f"{u} {v}" for u, v in cables]
            self.assertEqual(min_cable_moves_from_text("\n".join(lines) + "\n"), expected)

    def test_bad_text(self):
        bad = [
            "", "4", "2 1\n0", "2 1\n0 1\n0 1", "2 -1", "2 1\n0 x",
            "2 1\n0 \u0661", "2 1\n0 1_0", "2 1\n0 1.0", "2 1\n0 -1", "0 0",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    min_cable_moves_from_text(text)


class PlanTests(unittest.TestCase):
    def check(self, n, cables):
        expected = min_cable_moves(n, cables)
        plan = plan_cable_moves(n, cables)
        if expected == -1:
            self.assertIsNone(plan)
            return
        self.assertEqual(len(plan), expected)
        current = list(cables)
        for index, (a, b) in plan:
            self.assertTrue(0 <= index < len(cables))
            self.assertTrue(0 <= a < n and 0 <= b < n and a != b)
            current[index] = (a, b)
        self.assertEqual(group_count(n, current), 1)

    def test_examples(self):
        for n, cables, _ in EXAMPLES:
            self.check(n, cables)
        self.assertEqual(plan_cable_moves(1, []), [])
        self.assertIsNone(plan_cable_moves(2, []))

    def test_random_plans_connect_everything(self):
        rng = random.Random(7)
        for _ in range(500):
            n = rng.randint(2, 12)
            m = rng.randint(0, 16)
            self.check(n, [tuple(rng.sample(range(n), 2)) for _ in range(m)])


class RunningTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(running_cable_moves(1, []), [0])
        self.assertEqual(running_cable_moves(3, []), [-1])
        self.assertEqual(
            running_cable_moves(4, [(0, 1), (0, 2), (1, 2), (2, 3)]), [-1, -1, -1, 1, 0]
        )

    def test_random_prefixes(self):
        rng = random.Random(11)
        for _ in range(300):
            n = rng.randint(2, 9)
            cables = [tuple(rng.sample(range(n), 2)) for _ in range(rng.randint(0, 14))]
            expected = [
                group_count(n, cables[:i]) - 1 if i >= n - 1 else -1
                for i in range(len(cables) + 1)
            ]
            self.assertEqual(running_cable_moves(n, cables), expected)

    def test_known_failures_by_reversal(self):
        rng = random.Random(13)
        for _ in range(200):
            n = rng.randint(2, 8)
            cables = [tuple(rng.sample(range(n), 2)) for _ in range(rng.randint(1, 12))]
            order = rng.sample(range(len(cables)), rng.randint(1, len(cables)))
            left = [c for i, c in enumerate(cables) if i not in order]
            answers = running_cable_moves(n, left + [cables[i] for i in reversed(order)])
            after_failures = answers[len(left):-1][::-1]
            expected = [
                min_cable_moves(n, [c for i, c in enumerate(cables) if i not in order[:f]])
                for f in range(1, len(order) + 1)
            ]
            self.assertEqual(after_failures, expected)


class AdversarialTests(unittest.TestCase):
    def test_spare_cables_only_outside_the_group_of_computer_0(self):
        cables = [(3, 2), (2, 1), (1, 3), (3, 1)]
        self.assertEqual(min_cable_moves(5, cables), 2)
        plan = plan_cable_moves(5, cables)
        self.assertEqual(len(plan), 2)
        for index, pair in plan:
            cables[index] = pair
        self.assertEqual(group_count(5, cables), 1)

    def test_digits_from_other_scripts_and_signs_are_rejected(self):
        for token in ("\uff11", "\u00b9", "\u0967", "+1", "1e0", "0x1", "--1"):
            with self.subTest(token=token):
                with self.assertRaises(ValueError):
                    min_cable_moves_from_text(f"2 1\n0 {token}")

    def test_text_with_no_cables(self):
        self.assertEqual(min_cable_moves_from_text("1 0"), 0)
        self.assertEqual(min_cable_moves_from_text("2 0\n"), -1)

    def test_groups_merged_in_pairs(self):
        # Equal groups meet at every level, so the parent links get deep.
        n = 1 << 14
        cables = []
        step = 1
        while step < n:
            cables += [(i, i + step) for i in range(0, n, 2 * step)]
            step *= 2
        self.assertEqual(min_cable_moves(n, cables), 0)
        self.assertEqual(plan_cable_moves(n, cables), [])
        self.assertEqual(min_cable_moves(n + 1, cables + [(n - 1, 0)]), 1)


if __name__ == "__main__":
    unittest.main()
