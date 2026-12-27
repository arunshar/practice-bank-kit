import itertools
import random
import unittest

from solution import (
    MODULUS,
    can_assign,
    can_assign_without_drop_rule,
    count_assignments,
    fewest_drops,
    plan_commands,
    solve_text,
)

EXAMPLES = [
    ([(0, 0), (0, 1)], True),
    ([(0, 0), (0, 1), (1, 0), (1, 1)], False),
    ([(0, 0)], True),
    ([(0, 0), (0, 2)], True),
    ([(0, 0), (0, 1), (0, 2), (1, 3)], True),
    ([(0, 0), (0, 1), (1, -1), (1, 2)], False),
    ([(0, 0), (0, 1), (0, 2), (0, 3), (1, -1), (1, 4)], False),
]

FUNCTIONS = [
    can_assign,
    plan_commands,
    fewest_drops,
    count_assignments,
    can_assign_without_drop_rule,
]


def is_valid(cells, commands, drop_rule=True):
    """Check one command list straight from the statement."""
    if len(commands) != len(cells):
        return False
    starts = set(cells)
    final = []
    for (r, c), command in zip(cells, commands):
        if command == "drop":
            if drop_rule and any((r + 1, c + d) in starts for d in (-1, 0, 1)):
                return False
            final.append((r + 1, c))
        elif command == "stay":
            final.append((r, c))
        else:
            return False
    for (r1, c1), (r2, c2) in itertools.combinations(final, 2):
        if r1 == r2 and abs(c1 - c2) <= 1:
            return False
    return True


def all_valid(cells, drop_rule=True):
    return [
        choice
        for choice in itertools.product(("stay", "drop"), repeat=len(cells))
        if is_valid(cells, choice, drop_rule)
    ]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for cells, expected in EXAMPLES:
            with self.subTest(cells=cells):
                self.assertIs(can_assign(cells), expected)
                plan = plan_commands(cells)
                if expected:
                    self.assertTrue(is_valid(cells, plan))
                else:
                    self.assertIsNone(plan)
                    self.assertIsNone(fewest_drops(cells))
                    self.assertEqual(count_assignments(cells), 0)

    def test_input_order_does_not_matter(self):
        for cells, expected in EXAMPLES:
            self.assertIs(can_assign(cells[::-1]), expected)
        cells = [(0, 2), (1, 3), (0, 0), (0, 1)]
        self.assertTrue(is_valid(cells, plan_commands(cells)))

    def test_each_cell_below_blocks(self):
        for col in (-1, 0, 1):
            self.assertEqual(count_assignments([(0, 0), (1, col)]), 2)
        # A blocker two columns away blocks nothing.
        self.assertEqual(count_assignments([(0, 0), (1, 2)]), 4)
        self.assertEqual(count_assignments([(0, 0), (1, -2)]), 4)
        # One blocker on one side leaves the other drone of a pair free.
        self.assertTrue(can_assign([(0, 0), (0, 1), (1, -1)]))
        self.assertTrue(can_assign([(0, 0), (0, 1), (1, 2)]))

    def test_only_the_row_below_blocks(self):
        self.assertEqual(count_assignments([(0, 0), (2, 0)]), 4)
        self.assertTrue(can_assign([(1, 0), (1, 1), (0, 0)]))

    def test_blocked_drone_in_negative_rows_and_one_shot_input(self):
        cells = [(-5, -1), (-5, 0), (-4, 1)]  # only the right drone is blocked
        self.assertEqual(plan_commands(iter(cells)), ["drop", "stay", "stay"])
        self.assertEqual(count_assignments(c for c in cells), 2)

    def test_diagonal_staircase_forces_every_drone_to_stay(self):
        cells = [(i, i) for i in range(50)]
        self.assertEqual(plan_commands(cells), ["stay"] * 49 + ["stay"])
        self.assertEqual(count_assignments(cells), 2)

    def test_variants(self):
        self.assertEqual(fewest_drops([(0, 0)]), 0)
        self.assertEqual(fewest_drops([(0, 0), (0, 1), (0, 2)]), 1)
        self.assertEqual(count_assignments([(0, 0), (0, 1), (0, 2)]), 2)
        self.assertEqual(count_assignments([(0, 0)]), 2)
        # Every drone of the row is blocked, so no pattern works.
        cells = [(0, c) for c in range(3)] + [(1, 1)]
        self.assertFalse(can_assign(cells))
        cells = [(0, c) for c in range(5)] + [(1, 6)]
        self.assertEqual(fewest_drops(cells), 2)

    def test_count_is_reduced(self):
        cells = [(0, 3 * i) for i in range(40)]
        self.assertEqual(count_assignments(cells), pow(2, 40, MODULUS))

    def test_without_drop_rule(self):
        self.assertFalse(can_assign_without_drop_rule(EXAMPLES[1][0]))
        self.assertTrue(can_assign_without_drop_rule(EXAMPLES[5][0]))
        self.assertTrue(can_assign_without_drop_rule([(0, 0), (0, 1)]))


class InputTests(unittest.TestCase):
    def test_empty(self):
        self.assertTrue(can_assign([]))
        self.assertEqual(plan_commands([]), [])
        self.assertEqual(fewest_drops([]), 0)
        self.assertEqual(count_assignments([]), 1)
        self.assertTrue(can_assign_without_drop_rule([]))

    def test_bad_cells(self):
        bad = [
            [(0, 0), (0, 0)],
            [(0,)],
            [(0, 1, 2)],
            [(0.0, 1)],
            [(True, 1)],
            [("0", 1)],
            [5],
        ]
        for function in FUNCTIONS:
            for cells in bad:
                with self.subTest(function=function.__name__, cells=cells):
                    with self.assertRaises(ValueError):
                        function(cells)

    def test_text_form(self):
        self.assertEqual(solve_text("2\n0 0\n0 1\n"), "True")
        self.assertEqual(solve_text("4\n0 0\n0 1\n1 0\n1 1"), "False")
        self.assertEqual(solve_text("1\n-5 -7\n\n"), "True")
        self.assertEqual(solve_text("0\n"), "True")

    def test_bad_text(self):
        for text in (
            "",
            "2\n0 0",
            "1\n0 0\n0 1",
            "1 1\n0 0",
            "1\n0",
            "1\n0 0 0",
            "1\n+1 0",
            "1\n- 0",
            "1\n1_0 0",
            "1\n\u0663 0",
            "1\n\u00b2 0",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class RandomTests(unittest.TestCase):
    def check(self, cells):
        valid = all_valid(cells)
        self.assertIs(can_assign(cells), bool(valid), cells)
        self.assertEqual(count_assignments(cells), len(valid), cells)
        plan = plan_commands(cells)
        if valid:
            self.assertTrue(is_valid(cells, plan), cells)
            self.assertEqual(
                fewest_drops(cells), min(v.count("drop") for v in valid), cells
            )
        else:
            self.assertIsNone(plan, cells)
            self.assertIsNone(fewest_drops(cells), cells)
        self.assertIs(
            can_assign_without_drop_rule(cells),
            bool(all_valid(cells, drop_rule=False)),
            cells,
        )

    def test_against_brute_force(self):
        rng = random.Random(53)
        for rows, cols in ((3, 4), (2, 7), (1, 9), (4, 3)):
            grid = [(r - 1, c - 2) for r in range(rows) for c in range(cols)]
            for _ in range(400):
                self.check(rng.sample(grid, rng.randint(1, min(8, len(grid)))))


class LargeTests(unittest.TestCase):
    def test_one_long_row(self):
        cells = [(10**9, c) for c in range(100_000)]
        self.assertTrue(can_assign(cells))
        self.assertEqual(fewest_drops(cells), 50_000)
        self.assertEqual(count_assignments(cells), 2)
        self.assertTrue(can_assign_without_drop_rule(cells))

    def test_one_long_column(self):
        # Deep chains must not hit the recursion limit.
        cells = [(r, -(10**9)) for r in range(100_000)]
        self.assertTrue(can_assign(cells))
        self.assertEqual(count_assignments(cells), 2)
        self.assertTrue(can_assign_without_drop_rule(cells))


if __name__ == "__main__":
    unittest.main()
