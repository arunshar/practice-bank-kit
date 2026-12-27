import random
import unittest
from collections import Counter
from itertools import combinations

from solution import (
    board_from_mines,
    format_board,
    generate_board,
    generate_board_with_safe_cells,
    is_valid_board,
    sample_distinct,
    sparse_counts,
)


def rows(text):
    return [line.split() for line in text.strip().splitlines()]


def mines_of(board):
    return frozenset(
        (r, c) for r, row in enumerate(board) for c, cell in enumerate(row) if cell == "*"
    )


def brute_board(m, n, mines):
    """Compare every cell with every mine."""
    mines = set(mines)
    board = []
    for r in range(m):
        line = []
        for c in range(n):
            if (r, c) in mines:
                line.append("*")
            else:
                line.append(str(sum(max(abs(r - a), abs(c - b)) == 1 for a, b in mines)))
        board.append(line)
    return board


BAD_SIZES = [(0, 3), (3, 0), (-1, 3), (3, -1), (True, 3), (3, 2.0), ("3", 3), (None, 3)]


class BoardFromMines(unittest.TestCase):
    def test_example_1_corrected(self):
        self.assertEqual(
            board_from_mines(3, 4, [(0, 0), (2, 0)]),
            rows("* 1 0 0\n2 2 0 0\n* 1 0 0"),
        )

    def test_example_2_eight(self):
        ring = [(r, c) for r in range(3) for c in range(3) if (r, c) != (1, 1)]
        self.assertEqual(board_from_mines(3, 3, ring), rows("* * *\n* 8 *\n* * *"))

    def test_example_3_no_mines(self):
        self.assertEqual(board_from_mines(2, 3, []), rows("0 0 0\n0 0 0"))

    def test_example_4_one_row(self):
        self.assertEqual(board_from_mines(1, 5, [(0, 1), (0, 3)]), [list("1*2*1")])

    def test_one_column_and_no_wrap(self):
        self.assertEqual(board_from_mines(4, 1, [(0, 0)]), [["*"], ["1"], ["0"], ["0"]])
        self.assertEqual(board_from_mines(3, 3, [(0, 0)]), rows("* 1 0\n1 1 0\n0 0 0"))

    def test_rows_are_separate_lists(self):
        board = board_from_mines(2, 2, [])
        board[0][0] = "x"
        self.assertEqual(board[1][0], "0")

    def test_accepts_any_iterable(self):
        self.assertEqual(board_from_mines(1, 2, iter([(0, 1)])), [["1", "*"]])

    def test_bad_input(self):
        for m, n in BAD_SIZES:
            with self.subTest(m=m, n=n), self.assertRaises(ValueError):
                board_from_mines(m, n, [])
        for mines in (
            [(-1, 0)], [(0, -1)], [(2, 0)], [(0, 3)], [(0, 0), (0, 0)],
            [(0,)], [5], [(True, 0)], [(0, 1.0)],
        ):
            with self.subTest(mines=mines), self.assertRaises(ValueError):
                board_from_mines(2, 3, mines)

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(500):
            m, n = rng.randint(1, 7), rng.randint(1, 7)
            cells = [(r, c) for r in range(m) for c in range(n)]
            mines = rng.sample(cells, rng.randint(0, len(cells)))
            self.assertEqual(board_from_mines(m, n, mines), brute_board(m, n, mines))


class GenerateBoard(unittest.TestCase):
    def test_every_size_and_count(self):
        for m in range(1, 5):
            for n in range(1, 5):
                for k in range(m * n + 1):
                    board = generate_board(m, n, k, seed=k)
                    mines = mines_of(board)
                    self.assertEqual(len(mines), k)
                    self.assertEqual(board, brute_board(m, n, mines))

    def test_same_seed_same_board(self):
        self.assertEqual(generate_board(9, 9, 10, seed=5), generate_board(9, 9, 10, seed=5))
        self.assertEqual(generate_board(9, 9, 10, seed=0), generate_board(9, 9, 10, seed=0))

    def test_boards_vary(self):
        self.assertGreater(len({mines_of(generate_board(9, 9, 10, seed=s)) for s in range(20)}), 1)
        self.assertGreater(len({mines_of(generate_board(9, 9, 10)) for _ in range(20)}), 1)

    def test_shared_random_state_is_untouched(self):
        random.seed(1)
        before = random.getstate()
        generate_board(5, 5, 5, seed=3)
        generate_board(5, 5, 5)
        self.assertEqual(random.getstate(), before)

    def test_every_mine_set_is_equally_likely(self):
        # 15 sets, 6000 draws: mean 400, standard deviation about 19.3.
        cells = [(r, c) for r in range(2) for c in range(3)]
        seen = Counter(mines_of(generate_board(2, 3, 2, seed=s)) for s in range(6000))
        for pair in combinations(cells, 2):
            self.assertAlmostEqual(seen[frozenset(pair)], 400, delta=116)

    def test_largest_board(self):
        for k in (0, 1, 8000, 39999, 40000):
            board = generate_board(200, 200, k, seed=1)
            self.assertEqual((len(board), {len(row) for row in board}), (200, {200}))
            self.assertEqual(len(mines_of(board)), k)

    def test_bad_input(self):
        for m, n in BAD_SIZES:
            with self.subTest(m=m, n=n), self.assertRaises(ValueError):
                generate_board(m, n, 0)
        for k in (-1, 7, True, 1.0, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                generate_board(2, 3, k)
        for seed in ("a", 1.5, True):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                generate_board(2, 3, 1, seed=seed)


class FormatBoard(unittest.TestCase):
    def test_format(self):
        self.assertEqual(
            format_board([["*", "1", "0"], ["1", "1", "0"]]), "* 1 0\n1 1 0"
        )
        self.assertEqual(format_board([["0"]]), "0")


class SampleDistinct(unittest.TestCase):
    def test_edges(self):
        rng = random.Random(1)
        self.assertEqual(sample_distinct(0, 0, rng), set())
        self.assertEqual(sample_distinct(5, 0, rng), set())
        self.assertEqual(sample_distinct(5, 5, rng), {0, 1, 2, 3, 4})
        self.assertEqual(sample_distinct(1, 1, rng), {0})

    def test_only_randrange_is_used(self):
        class Limited:
            def __init__(self):
                self._rng = random.Random(3)

            def randrange(self, *args):
                return self._rng.randrange(*args)

        self.assertEqual(len(sample_distinct(50, 20, Limited())), 20)

    def test_equally_likely(self):
        # 10 sets, 6000 draws: mean 600, standard deviation about 23.2.
        for count in (2, 3):
            rng = random.Random(7)
            seen = Counter(frozenset(sample_distinct(5, count, rng)) for _ in range(6000))
            for group in combinations(range(5), count):
                self.assertAlmostEqual(seen[frozenset(group)], 600, delta=140)

    def test_huge_range(self):
        values = sample_distinct(10**18, 100, random.Random(2))
        self.assertEqual(len(values), 100)
        self.assertTrue(all(0 <= v < 10**18 for v in values))

    def test_bad_input(self):
        for total, count in ((3, 4), (-1, 0), (3, -1), (True, 0), (3, 1.0)):
            with self.subTest(total=total, count=count), self.assertRaises(ValueError):
                sample_distinct(total, count, random.Random(0))


class SafeCells(unittest.TestCase):
    def test_safe_cells_stay_free(self):
        safe = [(0, 0), (0, 1), (1, 0), (1, 1), (0, 0)]
        for seed in range(100):
            board = generate_board_with_safe_cells(3, 4, 5, safe, seed=seed)
            mines = mines_of(board)
            self.assertEqual(len(mines), 5)
            self.assertFalse(mines & set(safe))
            self.assertEqual(board, brute_board(3, 4, mines))

    def test_all_other_cells_filled(self):
        self.assertEqual(generate_board_with_safe_cells(2, 2, 3, [(1, 1)]), rows("* *\n* 3"))
        self.assertEqual(generate_board_with_safe_cells(1, 1, 0, [(0, 0)]), [["0"]])

    def test_equally_likely(self):
        # 10 sets on the 5 cells that are left.
        left = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2)]
        seen = Counter(
            mines_of(generate_board_with_safe_cells(2, 3, 2, [(1, 1)], seed=s))
            for s in range(6000)
        )
        for pair in combinations(left, 2):
            self.assertAlmostEqual(seen[frozenset(pair)], 600, delta=140)

    def test_bad_input(self):
        for k, safe in ((4, [(0, 0)]), (-1, []), (1, [(2, 0)]), (1, [(0, -1)])):
            with self.subTest(k=k, safe=safe), self.assertRaises(ValueError):
                generate_board_with_safe_cells(2, 2, k, safe)


class IsValidBoard(unittest.TestCase):
    def test_source_example_breaks_its_own_rule(self):
        self.assertFalse(is_valid_board(rows("* 1 0 0\n2 2 1 0\n* 1 0 0")))
        self.assertTrue(is_valid_board(rows("* 1 0 0\n2 2 0 0\n* 1 0 0")))

    def test_small_boards(self):
        self.assertTrue(is_valid_board([["0"]]))
        self.assertTrue(is_valid_board([["*"]]))
        self.assertFalse(is_valid_board([["1"]]))
        self.assertTrue(is_valid_board(("*1", "11")))

    def test_unknown_cells(self):
        for cell in ("x", "", " ", "\u0661", "01", 1, None):
            with self.subTest(cell=cell):
                self.assertFalse(is_valid_board([["*", cell]]))

    def test_one_changed_cell_is_found(self):
        rng = random.Random(8)
        for _ in range(200):
            m, n = rng.randint(1, 5), rng.randint(1, 5)
            cells = [(r, c) for r in range(m) for c in range(n)]
            board = brute_board(m, n, rng.sample(cells, rng.randint(0, len(cells) - 1)))
            self.assertTrue(is_valid_board(board))
            r, c = rng.choice([(r, c) for r, c in cells if board[r][c] != "*"])
            board[r][c] = rng.choice([d for d in "012345678" if d != board[r][c]])
            self.assertFalse(is_valid_board(board))

    def test_bad_shape(self):
        for board in ([], [[]], [["0"], ["0", "0"]], [["0", "0"], ["0"]]):
            with self.subTest(board=board), self.assertRaises(ValueError):
                is_valid_board(board)


class SparseCounts(unittest.TestCase):
    def test_small(self):
        self.assertEqual(sparse_counts(2, 2, []), {})
        self.assertEqual(sparse_counts(1, 4, [(0, 0), (0, 1)]), {(0, 2): 1})

    def test_huge(self):
        big = 10**9
        self.assertEqual(
            sparse_counts(big, big, [(big - 1, big - 1), (big - 1, big - 3)]),
            {
                (big - 2, big - 1): 1, (big - 2, big - 2): 2, (big - 1, big - 2): 2,
                (big - 2, big - 3): 1, (big - 2, big - 4): 1, (big - 1, big - 4): 1,
            },
        )

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(300):
            m, n = rng.randint(1, 6), rng.randint(1, 6)
            cells = [(r, c) for r in range(m) for c in range(n)]
            mines = rng.sample(cells, rng.randint(0, len(cells)))
            board = brute_board(m, n, mines)
            want = {(r, c): int(board[r][c]) for r, c in cells if board[r][c] not in "*0"}
            self.assertEqual(sparse_counts(m, n, mines), want)

    def test_bad_input(self):
        for m, n, mines in ((0, 1, []), (2, 2, [(2, 0)]), (2, 2, [(0, -1)]), (2, 2, [(0, 0)] * 2)):
            with self.subTest(mines=mines), self.assertRaises(ValueError):
                sparse_counts(m, n, mines)


class AdversarialTests(unittest.TestCase):
    def test_thin_boards(self):
        for m, n in ((1, 200), (200, 1)):
            for k in (0, 1, 100, 199, 200):
                board = generate_board(m, n, k, seed=k)
                mines = mines_of(board)
                self.assertEqual(len(mines), k)
                self.assertEqual(board, brute_board(m, n, mines))

    def test_every_cell_can_hold_a_mine(self):
        # A wrong divisor or a sampler that skips one end fails here.
        seen = {next(iter(mines_of(generate_board(2, 5, 1, seed=s)))) for s in range(300)}
        self.assertEqual(seen, {(r, c) for r in range(2) for c in range(5)})

    def test_all_cells_safe(self):
        cells = [(r, c) for r in range(2) for c in range(3)]
        board = generate_board_with_safe_cells(2, 3, 0, iter(cells))
        self.assertEqual(board, [["0"] * 3] * 2)
        with self.assertRaises(ValueError):
            generate_board_with_safe_cells(2, 3, 1, cells)

    def test_sparse_counts_keep_an_eight(self):
        ring = [(r, c) for r in (4, 5, 6) for c in (4, 5, 6) if (r, c) != (5, 5)]
        self.assertEqual(sparse_counts(10**9, 10**9, ring)[(5, 5)], 8)


if __name__ == "__main__":
    unittest.main()
