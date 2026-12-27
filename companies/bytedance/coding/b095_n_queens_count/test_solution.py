"""Tests for b095 (N-Queens II). Run: practicebank test b095 --target solution"""
import random
import unittest
from itertools import combinations, permutations

from solution import (
    count_queens,
    count_queens_blocked,
    count_queens_iterative,
    count_queens_symmetric,
    list_placements,
)

# The standard counts for n = 1 to 9. The brute forces below confirm n = 1 to 7.
KNOWN = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92, 9: 352}

BAD_SIZES = [0, -1, -8, 2.0, "4", None, True]


def attacks(first, second):
    """True when two different cells share a row, a column or a diagonal at any distance."""
    (row_a, column_a), (row_b, column_b) = first, second
    return (
        row_a == row_b
        or column_a == column_b
        or abs(row_a - row_b) == abs(column_a - column_b)
    )


def is_peaceful(cells):
    return not any(attacks(a, b) for a, b in combinations(cells, 2))


def brute_all_cells(n):
    """Try every set of n cells. This assumes nothing about rows."""
    cells = [(row, column) for row in range(n) for column in range(n)]
    return sum(is_peaceful(chosen) for chosen in combinations(cells, n))


def brute_placements(n, blocked=()):
    """Try every order of columns, one queen per row, in lexicographic order."""
    banned = set(blocked)
    found = []
    for columns in permutations(range(n)):
        cells = list(enumerate(columns))
        if banned.isdisjoint(cells) and is_peaceful(cells):
            found.append(list(columns))
    return found


class CountTests(unittest.TestCase):
    counters = (count_queens, count_queens_symmetric, count_queens_iterative)

    def check_all(self, n, expected):
        for counter in self.counters:
            with self.subTest(counter=counter.__name__, n=n):
                self.assertEqual(counter(n), expected)

    def test_examples(self):
        for n in (1, 2, 3, 4, 5, 6, 8):
            self.check_all(n, KNOWN[n])

    def test_whole_standard_range(self):
        for n, expected in KNOWN.items():
            self.check_all(n, expected)

    def test_one_past_the_standard_range(self):
        self.check_all(10, 724)

    def test_against_every_set_of_cells(self):
        for n in range(1, 6):
            self.check_all(n, brute_all_cells(n))

    def test_against_permutations(self):
        for n in range(1, 8):
            self.check_all(n, len(brute_placements(n)))

    def test_repeated_calls_keep_no_state(self):
        for n in (4, 6, 4, 1, 5):
            self.check_all(n, KNOWN[n])

    def test_bad_sizes(self):
        for counter in self.counters:
            for n in BAD_SIZES:
                with self.subTest(counter=counter.__name__, n=n):
                    with self.assertRaises(ValueError):
                        counter(n)


class ListTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list_placements(1), [[0]])
        self.assertEqual(list_placements(2), [])
        self.assertEqual(list_placements(3), [])
        self.assertEqual(list_placements(4), [[1, 3, 0, 2], [2, 0, 3, 1]])

    def test_same_boards_and_order_as_brute_force(self):
        for n in range(1, 8):
            with self.subTest(n=n):
                self.assertEqual(list_placements(n), brute_placements(n))

    def test_length_matches_the_count(self):
        self.assertEqual(len(list_placements(8)), 92)

    def test_placements_are_separate_lists(self):
        placements = list_placements(4)
        placements[0][0] = 99
        self.assertEqual(placements[1], [2, 0, 3, 1])
        self.assertEqual(list_placements(4), [[1, 3, 0, 2], [2, 0, 3, 1]])

    def test_bad_sizes(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                list_placements(n)


class BlockedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_queens_blocked(4, []), 2)
        self.assertEqual(count_queens_blocked(4, [(0, 0)]), 2)
        self.assertEqual(count_queens_blocked(4, [(0, 1)]), 1)
        self.assertEqual(count_queens_blocked(4, [(0, 1), (0, 2)]), 0)
        self.assertEqual(count_queens_blocked(1, [(0, 0)]), 0)

    def test_blocked_cell_does_not_stop_an_attack(self):
        # If the cell (1, 1) shielded queens along its diagonals, the count would be 12.
        self.assertEqual(count_queens_blocked(6, [(1, 1)]), 4)

    def test_no_blocked_cell_equals_base_problem(self):
        for n, expected in KNOWN.items():
            with self.subTest(n=n):
                self.assertEqual(count_queens_blocked(n, []), expected)

    def test_duplicates_and_generators(self):
        self.assertEqual(count_queens_blocked(4, [(0, 1), (0, 1)]), 1)
        self.assertEqual(count_queens_blocked(4, (cell for cell in [(3, 3), (0, 1)])), 1)

    def test_each_single_cell(self):
        # This catches a mask that is off by one. A swap of row and column gives the same
        # count, because flipping the board over its main diagonal keeps every attack.
        for n in (4, 5, 6):
            for row in range(n):
                for column in range(n):
                    with self.subTest(n=n, row=row, column=column):
                        self.assertEqual(
                            count_queens_blocked(n, [(row, column)]),
                            len(brute_placements(n, [(row, column)])),
                        )

    def test_random_against_brute_force(self):
        rng = random.Random(95)
        for _ in range(250):
            n = rng.randint(1, 6)
            cells = [(row, column) for row in range(n) for column in range(n)]
            blocked = rng.sample(cells, rng.randint(0, min(len(cells), 2 * n)))
            with self.subTest(n=n, blocked=blocked):
                self.assertEqual(
                    count_queens_blocked(n, blocked), len(brute_placements(n, blocked))
                )

    def test_bad_cells(self):
        bad = [(-1, 0), (0, -1), (4, 0), (0, 4), (1.0, 0), (0, "1"), (True, 0), (0, False)]
        for cell in bad:
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                count_queens_blocked(4, [cell])

    def test_bad_cell_after_good_cells(self):
        with self.assertRaises(ValueError):
            count_queens_blocked(4, [(0, 0), (3, 3), (4, 4)])

    def test_bad_sizes(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                count_queens_blocked(n, [])


class AdversarialTests(unittest.TestCase):
    def test_two_past_the_standard_range(self):
        # An odd size above 9 uses the middle column of the symmetric version.
        for counter in CountTests.counters:
            with self.subTest(counter=counter.__name__):
                self.assertEqual(counter(11), 2680)

    def test_only_one_placement_left_open(self):
        # Block every cell outside one placement. Exactly that one must remain.
        n = 6
        for columns in list_placements(n):
            open_cells = set(enumerate(columns))
            blocked = [(row, column) for row in range(n) for column in range(n)
                       if (row, column) not in open_cells]
            with self.subTest(columns=columns):
                self.assertEqual(count_queens_blocked(n, blocked), 1)
                for cell in open_cells:
                    self.assertEqual(count_queens_blocked(n, blocked + [cell]), 0)

    def test_a_fully_blocked_line_leaves_nothing(self):
        n = 5
        for line in range(n):
            row = [(line, column) for column in range(n)]
            column = [(r, line) for r in range(n)]
            with self.subTest(line=line):
                self.assertEqual(count_queens_blocked(n, row), 0)
                self.assertEqual(count_queens_blocked(n, column), 0)


if __name__ == "__main__":
    unittest.main()
