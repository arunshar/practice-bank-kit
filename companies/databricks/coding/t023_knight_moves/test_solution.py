import random
import unittest

from solution import (
    knight_distance_table,
    min_knight_moves,
    min_knight_moves_blocked,
    min_knight_moves_huge_board,
    min_knight_moves_unbounded,
    shortest_knight_path,
)


def is_knight_step(a, b):
    return sorted((abs(a[0] - b[0]), abs(a[1] - b[1]))) == [1, 2]


def brute_table(n, start, blocked=()):
    """Relax every pair of cells until nothing changes. No queue is used."""
    cells = [(r, c) for r in range(n) for c in range(n) if (r, c) not in blocked]
    steps = [(a, b) for a in cells for b in cells if is_knight_step(a, b)]
    best = {start: 0} if start in cells else {}
    changed = True
    while changed:
        changed = False
        for a, b in steps:
            if a in best and best[a] + 1 < best.get(b, n * n + 1):
                best[b] = best[a] + 1
                changed = True
    return [[best.get((r, c), -1) for c in range(n)] for r in range(n)]


EXAMPLES = [
    (8, (0, 0), (1, 2), 1),
    (8, (0, 0), (7, 7), 6),
    (8, (3, 3), (3, 4), 3),
    (8, (3, 3), (4, 4), 2),
    (8, (0, 0), (1, 1), 4),
    (8, (5, 5), (5, 5), 0),
    (3, (0, 0), (2, 2), 4),
    (3, (0, 0), (1, 1), -1),
    (2, (0, 0), (1, 1), -1),
]


class TestBase(unittest.TestCase):
    def test_examples(self):
        for n, start, target, want in EXAMPLES:
            with self.subTest(n=n, start=start, target=target):
                self.assertEqual(min_knight_moves(n, start, target), want)

    def test_one_cell_board(self):
        self.assertEqual(min_knight_moves(1, (0, 0), (0, 0)), 0)

    def test_center_of_three_by_three_is_isolated(self):
        self.assertEqual(min_knight_moves(3, (1, 1), (1, 1)), 0)
        for r in range(3):
            for c in range(3):
                if (r, c) != (1, 1):
                    self.assertEqual(min_knight_moves(3, (1, 1), (r, c)), -1)
                    self.assertEqual(min_knight_moves(3, (r, c), (1, 1)), -1)

    def test_all_pairs_on_small_boards(self):
        for n in range(1, 6):
            for r in range(n):
                for c in range(n):
                    want = brute_table(n, (r, c))
                    for x in range(n):
                        for y in range(n):
                            got = min_knight_moves(n, (r, c), (x, y))
                            self.assertEqual(got, want[x][y], (n, r, c, x, y))

    def test_every_cell_is_reachable_from_size_four(self):
        for n in range(4, 12):
            self.assertNotIn(-1, sum(knight_distance_table(n, (0, 0)), []))

    def test_lists_are_accepted_and_unchanged(self):
        start, target = [0, 0], [7, 7]
        self.assertEqual(min_knight_moves(8, start, target), 6)
        self.assertEqual((start, target), ([0, 0], [7, 7]))

    def test_large_board(self):
        self.assertEqual(min_knight_moves(300, (0, 0), (299, 299)), 200)


class TestValidation(unittest.TestCase):
    def test_bad_size(self):
        for n in (0, -1, 8.0, "8", None, True):
            for call in (
                lambda: min_knight_moves(n, (0, 0), (0, 0)),
                lambda: shortest_knight_path(n, (0, 0), (0, 0)),
                lambda: min_knight_moves_blocked(n, (0, 0), (0, 0), []),
                lambda: knight_distance_table(n, (0, 0)),
                lambda: min_knight_moves_huge_board(n, (0, 0), (0, 0)),
            ):
                with self.subTest(n=n), self.assertRaises(ValueError):
                    call()

    def test_bad_cells(self):
        bad = [(-1, 0), (0, -1), (8, 0), (0, 8), (0,), (0, 0, 0),
               (0.0, 0), (True, 0), "00", None, 5]
        for cell in bad:
            for call in (
                lambda: min_knight_moves(8, cell, (0, 0)),
                lambda: min_knight_moves(8, (0, 0), cell),
                lambda: shortest_knight_path(8, cell, (0, 0)),
                lambda: shortest_knight_path(8, (0, 0), cell),
                lambda: min_knight_moves_blocked(8, cell, (0, 0), []),
                lambda: min_knight_moves_blocked(8, (0, 0), cell, []),
                lambda: min_knight_moves_blocked(8, (0, 0), (1, 1), [cell]),
                lambda: knight_distance_table(8, cell),
                lambda: min_knight_moves_huge_board(8, cell, (0, 0)),
                lambda: min_knight_moves_huge_board(8, (0, 0), cell),
            ):
                with self.subTest(cell=cell), self.assertRaises(ValueError):
                    call()

    def test_unbounded_rejects_non_pairs(self):
        for cell in ((0,), (0, 0, 0), (0.5, 0), (False, 0), "00", None):
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    min_knight_moves_unbounded(cell, (0, 0))
                with self.assertRaises(ValueError):
                    min_knight_moves_unbounded((0, 0), cell)


class TestPath(unittest.TestCase):
    def check(self, n, start, target, moves):
        path = shortest_knight_path(n, start, target)
        if moves == -1:
            self.assertIsNone(path)
            return
        self.assertEqual(len(path), moves + 1)
        self.assertEqual((path[0], path[-1]), (start, target))
        for cell in path:
            self.assertTrue(0 <= cell[0] < n and 0 <= cell[1] < n)
        for a, b in zip(path, path[1:]):
            self.assertTrue(is_knight_step(a, b), (a, b))

    def test_examples(self):
        for n, start, target, want in EXAMPLES:
            with self.subTest(n=n, start=start, target=target):
                self.check(n, start, target, want)

    def test_random(self):
        rng = random.Random(23)
        for _ in range(60):
            n = rng.randint(1, 7)
            s = (rng.randrange(n), rng.randrange(n))
            t = (rng.randrange(n), rng.randrange(n))
            self.check(n, s, t, brute_table(n, s)[t[0]][t[1]])


class TestBlocked(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_knight_moves_blocked(3, (0, 0), (2, 1), [(2, 1)]), -1)
        self.assertEqual(min_knight_moves_blocked(3, (0, 0), (2, 2), [(1, 2)]), 4)

    def test_both_ways_closed(self):
        blocked = [(1, 2), (2, 1)]
        self.assertEqual(min_knight_moves_blocked(8, (0, 0), (7, 7), blocked), -1)

    def test_detour_is_longer(self):
        # The short way around is closed, so the knight goes the long way.
        self.assertEqual(min_knight_moves_blocked(3, (0, 0), (2, 0), []), 2)
        self.assertEqual(min_knight_moves_blocked(3, (0, 0), (2, 0), [(1, 2)]), 6)

    def test_jumps_over_blocked_cells(self):
        wall = [(0, 1), (1, 0), (1, 1)]
        self.assertEqual(min_knight_moves_blocked(8, (0, 0), (1, 2), wall), 1)

    def test_blocked_start_or_target(self):
        self.assertEqual(min_knight_moves_blocked(8, (0, 0), (1, 2), [(0, 0)]), -1)
        self.assertEqual(min_knight_moves_blocked(8, (0, 0), (0, 0), [(0, 0)]), -1)

    def test_repeats_generators_and_input_safety(self):
        blocked = [[1, 2], [1, 2]]
        self.assertEqual(min_knight_moves_blocked(3, (0, 0), (2, 2), blocked), 4)
        self.assertEqual(blocked, [[1, 2], [1, 2]])
        lazy = (cell for cell in [(1, 2), (2, 1)])
        self.assertEqual(min_knight_moves_blocked(3, (0, 0), (2, 2), lazy), -1)

    def test_random(self):
        rng = random.Random(2023)
        for _ in range(300):
            n = rng.randint(1, 6)
            cells = [(r, c) for r in range(n) for c in range(n)]
            blocked = set(rng.sample(cells, rng.randint(0, n * n // 2)))
            s, t = rng.choice(cells), rng.choice(cells)
            want = brute_table(n, s, blocked)[t[0]][t[1]]
            got = min_knight_moves_blocked(n, s, t, sorted(blocked))
            self.assertEqual(got, want, (n, s, t, blocked))


class TestTable(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            knight_distance_table(3, (0, 0)), [[0, 3, 2], [3, -1, 1], [2, 1, 4]]
        )

    def test_against_brute_force(self):
        for n in range(1, 8):
            for start in {(0, 0), (n // 2, n // 2), (0, n - 1), (n - 1, n // 2)}:
                self.assertEqual(knight_distance_table(n, start), brute_table(n, start))


class TestUnbounded(unittest.TestCase):
    def test_small_values(self):
        for target, want in [((0, 0), 0), ((1, 0), 3), ((1, 1), 2), ((2, 2), 4),
                             ((2, 0), 2), ((-1, -2), 1), ((0, -1), 3), ((-2, 2), 4)]:
            with self.subTest(target=target):
                self.assertEqual(min_knight_moves_unbounded((0, 0), target), want)

    def test_window_far_from_the_edges(self):
        # A route to a cell within 12 needs far less room than 30 extra cells.
        size, mid = 85, 42
        table = knight_distance_table(size, (mid, mid))
        for dr in range(-12, 13):
            for dc in range(-12, 13):
                got = min_knight_moves_unbounded((5, -7), (5 + dr, dc - 7))
                self.assertEqual(got, table[mid + dr][mid + dc], (dr, dc))

    def test_very_large_values(self):
        big = 10**18
        self.assertEqual(min_knight_moves_unbounded((0, 0), (0, 2 * big)), big)
        self.assertEqual(min_knight_moves_unbounded((-big, big), (big, -big)),
                         (4 * big + 2) // 3)
        # A float cannot hold this odd value, so float division would be wrong.
        self.assertEqual(min_knight_moves_unbounded((0, 0), (0, big - 5)),
                         5 * 10**17 - 1)


class TestHugeBoard(unittest.TestCase):
    def test_examples(self):
        for n, start, target, want in EXAMPLES:
            with self.subTest(n=n, start=start, target=target):
                self.assertEqual(min_knight_moves_huge_board(n, start, target), want)

    def test_all_pairs_match_the_table(self):
        for n in range(1, 11):
            for r in range(n):
                for c in range(n):
                    table = knight_distance_table(n, (r, c))
                    got = [[min_knight_moves_huge_board(n, (r, c), (x, y))
                            for y in range(n)] for x in range(n)]
                    self.assertEqual(got, table, (n, r, c))

    def test_ten_to_the_eighteen(self):
        n = 10**18
        last = n - 1
        f = min_knight_moves_huge_board
        self.assertEqual(f(n, (0, 0), (last, last)), 666666666666666666)
        self.assertEqual(f(n, (0, 0), (0, last)), 5 * 10**17 + 1)
        self.assertEqual(f(n, (last, last), (last - 1, last - 1)), 4)
        self.assertEqual(f(n, (last - 1, 1), (last, 0)), 4)
        self.assertEqual(f(n, (0, 1), (1, 2)), 2)


class TestAdversarial(unittest.TestCase):
    """Added in review: properties, tight corners and walls around a cell."""

    def test_formula_symmetry_and_parity_on_mid_size_boards(self):
        rng = random.Random(230)
        for _ in range(150):
            n = rng.randint(11, 40)
            s = (rng.randrange(n), rng.randrange(n))
            t = (rng.randrange(n), rng.randrange(n))
            got = min_knight_moves(n, s, t)
            self.assertEqual(got, min_knight_moves(n, t, s), (n, s, t))
            self.assertEqual(got, min_knight_moves_huge_board(n, s, t), (n, s, t))
            mirrored = min_knight_moves(n, (s[0], n - 1 - s[1]), (t[0], n - 1 - t[1]))
            self.assertEqual(got, mirrored, (n, s, t))
            self.assertEqual((got - sum(s) - sum(t)) % 2, 0, (n, s, t))

    def test_target_with_every_entry_blocked(self):
        around = [(r, c) for r in range(9) for c in range(9)
                  if is_knight_step((r, c), (4, 4))]
        self.assertEqual(len(around), 8)
        self.assertEqual(min_knight_moves_blocked(9, (0, 0), (4, 4), around), -1)
        for gap in around:
            left = [cell for cell in around if cell != gap]
            want = brute_table(9, (0, 0), left)[4][4]
            self.assertNotEqual(want, -1)
            got = min_knight_moves_blocked(9, (0, 0), (4, 4), left)
            self.assertEqual(got, want)

    def test_route_from_an_isolated_or_single_cell(self):
        self.assertEqual(shortest_knight_path(1, (0, 0), (0, 0)), [(0, 0)])
        self.assertEqual(shortest_knight_path(3, [1, 1], [1, 1]), [(1, 1)])
        self.assertIsNone(shortest_knight_path(3, (1, 1), (0, 0)))


if __name__ == "__main__":
    unittest.main()
