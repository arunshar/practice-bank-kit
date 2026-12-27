import random
import unittest

from solution import (
    canonical_code,
    from_signed64,
    legal_moves,
    move,
    move_code,
    move_with_score,
    pack,
    shift_line,
    to_signed64,
    unpack,
)

WORDS = ["left", "right", "up", "down"]
TOP = 2 ** 64 - 1

START = [[2, 0, 2, 4], [2, 4, 0, 4], [0, 0, 8, 2], [8, 0, 0, 0]]
AFTER = {
    "left": [[4, 4, 0, 0], [2, 8, 0, 0], [8, 2, 0, 0], [8, 0, 0, 0]],
    "right": [[0, 0, 4, 4], [0, 0, 2, 8], [0, 0, 8, 2], [0, 0, 0, 8]],
    "up": [[4, 4, 2, 8], [8, 0, 8, 2], [0, 0, 0, 0], [0, 0, 0, 0]],
    "down": [[0, 0, 0, 0], [0, 0, 0, 0], [4, 0, 2, 8], [8, 4, 8, 2]],
}
EMPTY = [[0] * 4 for _ in range(4)]
STUCK = [[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 2]]


def brute_move(board, direction):
    """Walk each tile one cell at a time, starting with those near the wall."""
    grid = [list(row) for row in board]
    merged = [[False] * 4 for _ in range(4)]
    dr, dc = {"left": (0, -1), "right": (0, 1),
              "up": (-1, 0), "down": (1, 0)}[direction]
    cells = [(r, c) for r in range(4) for c in range(4)]
    cells.sort(key=lambda rc: -(rc[0] * dr + rc[1] * dc))
    points = 0
    for r, c in cells:
        while grid[r][c]:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < 4 and 0 <= nc < 4):
                break
            if grid[nr][nc] == 0:
                grid[nr][nc], grid[r][c] = grid[r][c], 0
                r, c = nr, nc
                continue
            if grid[nr][nc] == grid[r][c] and not merged[nr][nc]:
                grid[nr][nc] *= 2
                grid[r][c] = 0
                merged[nr][nc] = True
                points += grid[nr][nc]
            break
    return grid, points


def random_board(rng, largest):
    """Use few distinct values, so that merges are common."""
    low = rng.randint(1, largest)
    high = min(largest, low + rng.randint(0, 3))
    empty = rng.random()
    return [[0 if rng.random() < empty else 2 ** rng.randint(low, high)
             for _ in range(4)] for _ in range(4)]


def symmetries(board):
    n = range(4)
    return [
        [[board[r][c] for c in n] for r in n],
        [[board[r][3 - c] for c in n] for r in n],
        [[board[3 - r][c] for c in n] for r in n],
        [[board[3 - r][3 - c] for c in n] for r in n],
        [[board[c][r] for c in n] for r in n],
        [[board[c][3 - r] for c in n] for r in n],
        [[board[3 - c][r] for c in n] for r in n],
        [[board[3 - c][3 - r] for c in n] for r in n],
    ]


class ShiftLineTest(unittest.TestCase):
    def test_question_examples(self):
        for line, want in [
            ([2, 0, 2, 4], [4, 4, 0, 0]),
            ([2, 2, 2, 2], [4, 4, 0, 0]),
            ([2, 2, 2, 0], [4, 2, 0, 0]),
            ([4, 2, 2, 0], [4, 4, 0, 0]),
            ([2, 4, 2, 4], [2, 4, 2, 4]),
        ]:
            with self.subTest(line=line):
                self.assertEqual(shift_line(line), want)

    def test_merged_tile_does_not_merge_again(self):
        self.assertEqual(shift_line([2, 2, 4, 0]), [4, 4, 0, 0])
        self.assertEqual(shift_line([4, 4, 8, 16]), [8, 8, 16, 0])

    def test_merge_across_gaps_but_not_across_a_tile(self):
        self.assertEqual(shift_line([2, 0, 0, 2]), [4, 0, 0, 0])
        self.assertEqual(shift_line([2, 4, 0, 2]), [2, 4, 2, 0])

    def test_other_lengths(self):
        self.assertEqual(shift_line([]), [])
        self.assertEqual(shift_line([0]), [0])
        self.assertEqual(shift_line([2]), [2])
        self.assertEqual(shift_line([2, 2, 2, 2, 2]), [4, 4, 2, 0, 0])

    def test_large_tiles_and_input_unchanged(self):
        line = [32768, 0, 32768, 2]
        self.assertEqual(shift_line(line), [65536, 2, 0, 0])
        self.assertEqual(line, [32768, 0, 32768, 2])

    def test_bad_cells(self):
        for bad in (1, 3, 6, -2, -1, True, False, 2.0, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                shift_line([2, bad, 0, 0])


class MoveTest(unittest.TestCase):
    def test_question_example(self):
        for word in WORDS:
            with self.subTest(word=word):
                self.assertEqual(move(START, word), AFTER[word])

    def test_tie_goes_to_the_wall(self):
        row = [[2, 2, 2, 0], [0] * 4, [0] * 4, [0] * 4]
        self.assertEqual(move(row, "left")[0], [4, 2, 0, 0])
        self.assertEqual(move(row, "right")[0], [0, 0, 2, 4])

    def test_input_unchanged_and_result_is_new(self):
        board = [list(row) for row in STUCK]
        result = move(board, "left")
        self.assertEqual(result, STUCK)
        result[0][0] = 0
        self.assertEqual(board, STUCK)

    def test_bad_boards(self):
        bad_boards = [
            [], [[]] * 4, [[0] * 4] * 3, [[0] * 4] * 5,
            [[0] * 4] * 3 + [[0] * 3], [[0] * 4] * 3 + [[0] * 5],
            [[0] * 4] * 3 + [[0, 0, 0, 1]], [[0] * 4] * 3 + [[0, 0, 0, -2]],
        ]
        for board in bad_boards:
            for call in (lambda b: move(b, "left"), legal_moves, pack,
                         canonical_code,
                         lambda b: move_with_score(b, "up")):
                with self.subTest(board=board), self.assertRaises(ValueError):
                    call(board)

    def test_bad_directions(self):
        for word in ("", "Left", "l", "north", None, 0, -1):
            with self.subTest(word=word):
                with self.assertRaises(ValueError):
                    move(START, word)
                with self.assertRaises(ValueError):
                    move_with_score(START, word)
                with self.assertRaises(ValueError):
                    move_code(0, word)

    def test_random_against_brute_force(self):
        rng = random.Random(2048)
        for _ in range(3000):
            board = random_board(rng, 17)
            copy = [list(row) for row in board]
            for word in WORDS:
                want, points = brute_move(board, word)
                self.assertEqual(move(board, word), want)
                self.assertEqual(move_with_score(board, word), (want, points))
            self.assertEqual(board, copy)
            self.assertEqual(
                legal_moves(board),
                [w for w in WORDS if brute_move(board, w)[0] != board])


class ScoreAndLegalMovesTest(unittest.TestCase):
    def test_score(self):
        self.assertEqual(move_with_score(START, "left"), (AFTER["left"], 12))
        self.assertEqual(move_with_score(START, "up"), (AFTER["up"], 12))
        self.assertEqual(move_with_score(STUCK, "up"), (STUCK, 0))
        full = [[2] * 4 for _ in range(4)]
        self.assertEqual(move_with_score(full, "down")[1], 32)

    def test_legal_moves(self):
        self.assertEqual(legal_moves(START), WORDS)
        self.assertEqual(legal_moves(EMPTY), [])
        self.assertEqual(legal_moves(STUCK), [])
        corner = [[2, 0, 0, 0], [0] * 4, [0] * 4, [0] * 4]
        self.assertEqual(legal_moves(corner), ["right", "down"])
        last_pair = [list(row) for row in STUCK]
        last_pair[3] = [4, 2, 4, 4]
        self.assertEqual(legal_moves(last_pair), WORDS)
        last_pair[3] = [4, 2, 8, 8]
        self.assertEqual(legal_moves(last_pair), ["left", "right"])

    def test_legal_moves_accepts_tuples(self):
        self.assertEqual(legal_moves(tuple(tuple(r) for r in STUCK)), [])


class CodeTest(unittest.TestCase):
    def test_round_trip(self):
        full = [[32768] * 4 for _ in range(4)]
        ladder = [[0, 2, 4, 8], [16, 32, 64, 128],
                  [256, 512, 1024, 2048], [4096, 8192, 16384, 32768]]
        for board in (START, EMPTY, STUCK, full, ladder):
            code = pack(board)
            self.assertTrue(0 <= code <= TOP)
            self.assertEqual(unpack(code), board)

    def test_one_cell_boards_get_distinct_codes(self):
        codes = {pack(EMPTY)}
        for r in range(4):
            for c in range(4):
                for k in range(1, 16):
                    board = [[0] * 4 for _ in range(4)]
                    board[r][c] = 2 ** k
                    codes.add(pack(board))
                    self.assertEqual(unpack(pack(board)), board)
        self.assertEqual(len(codes), 1 + 16 * 15)

    def test_tile_limit(self):
        board = [[0] * 4 for _ in range(4)]
        for value in (65536, 131072):
            board[3][3] = value
            with self.assertRaises(ValueError):
                pack(board)
            with self.assertRaises(ValueError):
                canonical_code(board)

    def test_bad_codes(self):
        for bad in (-1, TOP + 1, 1.0, True, None, "0"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    unpack(bad)
                with self.assertRaises(ValueError):
                    move_code(bad, "left")
                with self.assertRaises(ValueError):
                    to_signed64(bad)

    def test_every_integer_is_a_board(self):
        # There are 16**16 = 2**64 valid boards, so any correct code uses
        # each integer in the range exactly once.
        rng = random.Random(64)
        for code in [0, 1, TOP, 2 ** 63] + [rng.getrandbits(64)
                                            for _ in range(3000)]:
            self.assertEqual(pack(unpack(code)), code)


class MoveCodeTest(unittest.TestCase):
    def test_question_example(self):
        for word in WORDS:
            self.assertEqual(unpack(move_code(pack(START), word)), AFTER[word])

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        overflows = 0
        for _ in range(4000):
            board = random_board(rng, 15)
            code = pack(board)
            for word in WORDS:
                want = brute_move(board, word)[0]
                if max(map(max, want)) > 32768:
                    overflows += 1
                    with self.assertRaises(ValueError):
                        move_code(code, word)
                else:
                    self.assertEqual(unpack(move_code(code, word)), want)
        self.assertGreater(overflows, 0)

    def test_many_single_rows_in_every_direction(self):
        def line(row):
            return [2 ** e if e else 0 for e in
                    (row >> 12, row >> 8 & 15, row >> 4 & 15, row & 15)]

        for row in range(0, 1 << 16, 7):  # 7 is odd, so all digits occur
            cells = line(row)
            want = shift_line(cells)
            back = shift_line(cells[::-1])[::-1]
            code = pack([[0] * 4, cells, [0] * 4, [0] * 4])  # the second row of the board
            column = pack([[0, 0, v, 0] for v in cells])
            if max(want) > 32768:
                for word, value in (("left", code), ("right", code),
                                    ("up", column), ("down", column)):
                    with self.assertRaises(ValueError):
                        move_code(value, word)
                continue
            self.assertEqual(unpack(move_code(code, "left"))[1], want)
            self.assertEqual(unpack(move_code(code, "right"))[1], back)
            self.assertEqual(
                [r[2] for r in unpack(move_code(column, "up"))], want)
            self.assertEqual(
                [r[2] for r in unpack(move_code(column, "down"))], back)

    def test_largest_merge(self):
        board = [[16384, 16384, 0, 0], [0] * 4, [0] * 4, [0] * 4]
        self.assertEqual(unpack(move_code(pack(board), "right"))[0],
                         [0, 0, 0, 32768])
        board[0] = [32768, 32768, 0, 0]
        for word in ("left", "right"):
            with self.assertRaises(ValueError):
                move_code(pack(board), word)
        self.assertEqual(unpack(move_code(pack(board), "down"))[3],
                         [32768, 32768, 0, 0])


class SignedTest(unittest.TestCase):
    def test_edges(self):
        for code, signed in [(0, 0), (1, 1), (2 ** 63 - 1, 2 ** 63 - 1),
                             (2 ** 63, -(2 ** 63)), (TOP, -1)]:
            self.assertEqual(to_signed64(code), signed)
            self.assertEqual(from_signed64(signed), code)

    def test_bad_values(self):
        for bad in (2 ** 63, -(2 ** 63) - 1, 0.0, False, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                from_signed64(bad)


class CanonicalTest(unittest.TestCase):
    def test_random_symmetries(self):
        rng = random.Random(8)
        for _ in range(400):
            board = random_board(rng, 15)
            family = symmetries(board)
            code = canonical_code(board)
            self.assertEqual({canonical_code(b) for b in family}, {code})
            self.assertIn(unpack(code), family)

    def test_full_board_that_equals_its_own_mirror(self):
        full = [[32768] * 4 for _ in range(4)]
        self.assertEqual(unpack(canonical_code(full)), full)
        self.assertEqual(unpack(canonical_code(EMPTY)), EMPTY)

    def test_unrelated_boards_differ(self):
        corner = [[2, 0, 0, 0], [0] * 4, [0] * 4, [0] * 4]
        edge = [[0, 2, 0, 0], [0] * 4, [0] * 4, [0] * 4]
        self.assertNotEqual(canonical_code(corner), canonical_code(edge))


if __name__ == "__main__":
    unittest.main()
