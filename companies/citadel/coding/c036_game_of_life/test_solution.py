"""Tests for c036: Game of Life on fixed, sparse and infinite boards."""

import random
import unittest

from solution import (
    advance_in_place,
    live_cells_after,
    next_board,
    next_board_wrapped,
    next_live_cells,
    next_live_cells_bounded,
    next_packed_rows,
    next_rows,
)

MIXED = [
    [0, 1, 0, 0],
    [1, 1, 1, 0],
    [0, 0, 1, 1],
]
MIXED_NEXT = [
    [1, 1, 1, 0],
    [1, 0, 0, 1],
    [0, 0, 1, 1],
]
TOP_LINE = [
    [1, 1, 1],
    [0, 0, 0],
    [0, 0, 0],
]
TOP_LINE_NEXT = [
    [0, 1, 0],
    [0, 1, 0],
    [0, 0, 0],
]
GLIDER = {(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)}
BLOCK = {(0, 0), (0, 1), (1, 0), (1, 1)}

BAD_BOARDS = [
    [[0, 1], [0]],
    [[0], [0, 1]],
    [[], [0]],
    [[0, 2]],
    [[0, -1]],
    [[0, True]],
    [[0, 1.0]],
    [[0, "1"]],
    [[1, 1], [1, 3]],
]


def copy_of(board):
    return [list(row) for row in board]


def cells_of(board):
    return {(r, c) for r, row in enumerate(board) for c, v in enumerate(row) if v}


def board_of(cells, rows, cols):
    return [[1 if (r, c) in cells else 0 for c in range(cols)] for r in range(rows)]


def pack(board):
    return [sum(v << c for c, v in enumerate(row)) for row in board]


def advanced(board):
    """Run the in-place version on a copy, and check that it returns None."""
    work = copy_of(board)
    row_objects = list(work)
    outcome = advance_in_place(work)
    if outcome is not None:
        raise AssertionError("advance_in_place must return None")
    if len(work) != len(row_objects) or any(
        a is not b for a, b in zip(work, row_objects)
    ):
        raise AssertionError("advance_in_place must edit the existing rows")
    return work


def every_bounded_version(board, cols):
    """Return the next board from each function that uses the fixed board."""
    rows = len(board)
    packed = next_packed_rows(pack(board), cols)
    return {
        "next_board": next_board(copy_of(board)),
        "advance_in_place": advanced(board),
        "next_live_cells_bounded": board_of(
            next_live_cells_bounded(cells_of(board), rows, cols), rows, cols
        ),
        "next_rows": list(next_rows(iter(copy_of(board)))),
        "next_packed_rows": [[(row >> c) & 1 for c in range(cols)] for row in packed],
    }


def brute_step(cells, top, left, bottom, right):
    """Test every cell of a window by comparing it with every live cell."""
    result = set()
    for r in range(top, bottom + 1):
        for c in range(left, right + 1):
            near = 0
            for lr, lc in cells:
                if max(abs(lr - r), abs(lc - c)) == 1:
                    near += 1
            if near == 3 or (near == 2 and (r, c) in cells):
                result.add((r, c))
    return result


def brute_wrapped(board):
    """Surround the board with copies of itself and step the middle copy."""
    rows, cols = len(board), len(board[0])
    tiled = [[board[r % rows][c % cols] for c in range(3 * cols)] for r in range(3 * rows)]
    stepped = brute_step(cells_of(tiled), rows, cols, 2 * rows - 1, 2 * cols - 1)
    return board_of({(r - rows, c - cols) for r, c in stepped}, rows, cols)


class FixedBoardTests(unittest.TestCase):
    def check_all(self, board, expected, cols):
        for name, got in every_bounded_version(board, cols).items():
            with self.subTest(function=name, board=board):
                self.assertEqual(got, expected)
        # board_of and the unpacking above hide cells outside the board, so
        # compare the raw results as well.
        with self.subTest(function="raw results", board=board):
            self.assertEqual(
                next_live_cells_bounded(cells_of(board), len(board), cols),
                cells_of(expected),
            )
            self.assertEqual(next_packed_rows(pack(board), cols), pack(expected))

    def test_mixed_example(self):
        self.check_all(MIXED, MIXED_NEXT, 4)

    def test_top_line_example_loses_the_cell_outside(self):
        self.check_all(TOP_LINE, TOP_LINE_NEXT, 3)

    def test_every_neighbour_count_for_a_live_and_a_dead_centre(self):
        ring = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)]
        for alive in (0, 1):
            for mask in range(256):
                cells = {ring[i] for i in range(8) if mask >> i & 1}
                count = len(cells)
                if alive:
                    cells.add((1, 1))
                want = 1 if count == 3 or (alive and count == 2) else 0
                for name, got in every_bounded_version(board_of(cells, 3, 3), 3).items():
                    self.assertEqual(got[1][1], want, (name, alive, mask))

    def test_single_cell_boards(self):
        self.check_all([[0]], [[0]], 1)
        self.check_all([[1]], [[0]], 1)

    def test_single_row_and_single_column(self):
        self.check_all([[1, 1, 1, 1]], [[0, 1, 1, 0]], 4)
        self.check_all([[1], [1], [1], [1]], [[0], [1], [1], [0]], 1)

    def test_corners_do_not_touch_each_other(self):
        self.check_all([[1, 0, 1], [0, 0, 0], [1, 0, 1]], [[0] * 3 for _ in range(3)], 3)

    def test_births_past_each_of_the_four_edges_are_dropped(self):
        line = [[0, 0, 0], [0, 0, 0], [1, 1, 1]]
        want = [[0, 0, 0], [0, 1, 0], [0, 1, 0]]
        for _ in range(4):
            self.check_all(line, want, 3)
            line = [list(row) for row in zip(*line[::-1])]  # rotate both boards
            want = [list(row) for row in zip(*want[::-1])]

    def test_boards_without_cells(self):
        self.check_all([], [], 0)
        self.check_all([[], []], [[], []], 0)

    def test_new_board_leaves_the_input_alone(self):
        board = copy_of(MIXED)
        result = next_board(board)
        self.assertEqual(board, MIXED)
        result[0][0] = 7
        self.assertEqual(board, MIXED)

    def test_in_place_can_run_many_times(self):
        board = [[0] * 5, [0] * 5, [0, 1, 1, 1, 0], [0] * 5, [0] * 5]
        start = copy_of(board)
        advance_in_place(board)
        self.assertEqual(cells_of(board), {(1, 2), (2, 2), (3, 2)})
        advance_in_place(board)
        self.assertEqual(board, start)

    def test_bad_boards(self):
        for bad in BAD_BOARDS:
            for function in (next_board, next_board_wrapped):
                with self.subTest(function=function.__name__, board=bad):
                    with self.assertRaises(ValueError):
                        function(copy_of(bad))
            with self.subTest(function="advance_in_place", board=bad):
                work = copy_of(bad)
                with self.assertRaises(ValueError):
                    advance_in_place(work)
                self.assertEqual(work, bad)
            with self.subTest(function="next_rows", board=bad):
                with self.assertRaises(ValueError):
                    list(next_rows(iter(copy_of(bad))))

    def test_random_boards_against_brute_force(self):
        rng = random.Random(36)
        for _ in range(400):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            density = rng.choice((0.1, 0.35, 0.6, 0.95))
            board = [
                [1 if rng.random() < density else 0 for _ in range(cols)]
                for _ in range(rows)
            ]
            want = board_of(
                brute_step(cells_of(board), 0, 0, rows - 1, cols - 1), rows, cols
            )
            self.check_all(board, want, cols)


class LiveCellTests(unittest.TestCase):
    def test_top_line_example_keeps_the_cell_above(self):
        line = {(0, 0), (0, 1), (0, 2)}
        self.assertEqual(next_live_cells(line), {(-1, 1), (0, 1), (1, 1)})
        self.assertEqual(next_live_cells_bounded(line, 3, 3), {(0, 1), (1, 1)})

    def test_empty(self):
        self.assertEqual(next_live_cells([]), set())
        self.assertEqual(next_live_cells_bounded([], 0, 0), set())
        self.assertEqual(live_cells_after([], 10), set())

    def test_result_is_a_set_and_input_is_unchanged(self):
        live = set(GLIDER)
        self.assertIsInstance(next_live_cells(live), set)
        next_live_cells_bounded(live, 3, 3)
        live_cells_after(live, 3)
        self.assertEqual(live, GLIDER)
        still = live_cells_after(live, 0)
        self.assertEqual(still, GLIDER)
        still.clear()
        self.assertEqual(live, GLIDER)

    def test_repeated_cells_count_once(self):
        self.assertEqual(next_live_cells([(0, 0), (0, 0), (0, 1)]), set())
        self.assertEqual(live_cells_after([(5, 5), (5, 5)], 0), {(5, 5)})

    def test_any_iterable_works(self):
        self.assertEqual(next_live_cells(iter(sorted(BLOCK))), BLOCK)
        self.assertEqual(next_live_cells_bounded(iter(sorted(BLOCK)), 2, 2), BLOCK)
        self.assertEqual(live_cells_after(iter(sorted(BLOCK)), 5), BLOCK)

    def test_glider_moves_across_zero(self):
        self.assertEqual(
            live_cells_after(GLIDER, 4), {(r + 1, c + 1) for r, c in GLIDER}
        )
        start = {(r - 10, c - 10) for r, c in GLIDER}
        self.assertEqual(
            live_cells_after(start, 80), {(r + 20, c + 20) for r, c in start}
        )

    def test_far_apart_groups(self):
        far = 10**12
        live = BLOCK | {(far + r, -far + c) for r, c in BLOCK}
        self.assertEqual(live_cells_after(live, 3), live)
        near_corner = {(far - 2 + r, far - 2 + c) for r, c in BLOCK}
        self.assertEqual(next_live_cells_bounded(near_corner, far, far), near_corner)

    def test_generation_count(self):
        line = {(0, -1), (0, 0), (0, 1)}
        turned = {(-1, 0), (0, 0), (1, 0)}
        self.assertEqual(live_cells_after(line, 1), turned)
        self.assertEqual(live_cells_after(line, 2), line)
        self.assertEqual(live_cells_after({(0, 0)}, 10**9), set())

    def test_bad_cells(self):
        bad_cells = [(1,), (1, 2, 3), (1.0, 2), (True, 0), ("1", 2), [1, 2], 5, None]
        for bad in bad_cells:
            with self.subTest(cell=bad):
                with self.assertRaises(ValueError):
                    next_live_cells([bad])
                with self.assertRaises(ValueError):
                    next_live_cells_bounded([bad], 9, 9)
                with self.assertRaises(ValueError):
                    live_cells_after([bad], 0)

    def test_cells_outside_the_board(self):
        for bad in [(-1, 0), (0, -1), (3, 0), (0, 4)]:
            with self.subTest(cell=bad):
                with self.assertRaises(ValueError):
                    next_live_cells_bounded([bad], 3, 4)
        self.assertEqual(next_live_cells_bounded([(2, 3)], 3, 4), set())

    def test_bad_sizes_and_generations(self):
        for bad in (-1, 1.0, True, "3", None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    next_live_cells_bounded([], bad, 3)
                with self.assertRaises(ValueError):
                    next_live_cells_bounded([], 3, bad)
                with self.assertRaises(ValueError):
                    live_cells_after([], bad)

    def test_random_cells_against_brute_force(self):
        rng = random.Random(361)
        for _ in range(200):
            live = {
                (rng.randint(-4, 3), rng.randint(-4, 3))
                for _ in range(rng.randint(0, 30))
            }
            first = brute_step(live, -5, -5, 4, 4)
            second = brute_step(first, -6, -6, 5, 5)
            self.assertEqual(next_live_cells(live), first)
            self.assertEqual(live_cells_after(live, 2), second)


class WrappedTests(unittest.TestCase):
    def test_top_line_example(self):
        self.assertEqual(next_board_wrapped(TOP_LINE), [[1, 1, 1]] * 3)

    def test_glider_returns_home(self):
        start = board_of(GLIDER, 6, 6)
        board = start
        for _ in range(24):
            board = next_board_wrapped(board)
        self.assertEqual(board, start)
        self.assertEqual(start, board_of(GLIDER, 6, 6))

    def test_tiny_boards_count_all_eight_positions(self):
        self.assertEqual(next_board_wrapped([[1]]), [[0]])
        self.assertEqual(next_board_wrapped([[1, 0, 0]]), [[1, 1, 1]])
        self.assertEqual(next_board_wrapped([]), [])
        self.assertEqual(next_board_wrapped([[], []]), [[], []])

    def test_random_against_brute_force(self):
        rng = random.Random(362)
        for _ in range(300):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            board = [[rng.randint(0, 1) for _ in range(cols)] for _ in range(rows)]
            self.assertEqual(next_board_wrapped(board), brute_wrapped(board))


class RowStreamTests(unittest.TestCase):
    def test_rows_come_out_as_soon_as_possible(self):
        reads = []

        def source():
            for i, row in enumerate(MIXED):
                reads.append(i)
                yield list(row)

        stream = next_rows(source())
        self.assertEqual(next(stream), MIXED_NEXT[0])
        self.assertEqual(reads, [0, 1])
        self.assertEqual(next(stream), MIXED_NEXT[1])
        self.assertEqual(reads, [0, 1, 2])
        self.assertEqual(list(stream), [MIXED_NEXT[2]])

    def test_bad_row_raises_only_when_it_is_read(self):
        stream = next_rows(iter([[1, 1], [1, 1], [0, 2]]))
        self.assertEqual(next(stream), [1, 1])
        with self.assertRaises(ValueError):
            next(stream)

    def test_source_may_reuse_one_buffer(self):
        def source():
            buffer = [0] * 4
            for row in MIXED:
                buffer[:] = row
                yield buffer

        self.assertEqual(list(next_rows(source())), MIXED_NEXT)


class PackedRowTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(next_packed_rows([2, 7, 12], 4), [7, 9, 12])

    def test_input_unchanged(self):
        rows = [2, 7, 12]
        next_packed_rows(rows, 4)
        self.assertEqual(rows, [2, 7, 12])

    def test_wide_board_matches_live_cells(self):
        rng = random.Random(363)
        rows = [rng.getrandbits(200) for _ in range(20)]
        live = {(r, c) for r in range(20) for c in range(200) if rows[r] >> c & 1}
        want = next_live_cells_bounded(live, 20, 200)
        got = next_packed_rows(rows, 200)
        self.assertEqual(
            {(r, c) for r in range(20) for c in range(201) if got[r] >> c & 1}, want
        )

    def test_bad_input(self):
        for rows, width in [([4], 2), ([-1], 2), ([True], 2), ([1.0], 2), ([1], 0),
                            ([0], -1), ([0], True), ([0], 2.0)]:
            with self.subTest(rows=rows, width=width):
                with self.assertRaises(ValueError):
                    next_packed_rows(rows, width)
        self.assertEqual(next_packed_rows([3, 3], 2), [3, 3])


if __name__ == "__main__":
    unittest.main()
