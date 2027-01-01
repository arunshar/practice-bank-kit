"""Tests for w068. They import only public names from the solution module."""

import random
import unittest

from solution import (
    min_knight_moves_by_search,
    min_moves,
    min_moves_blocked,
    min_moves_unbounded,
    shortest_route,
    solve,
)

PIECES = ("knight", "king", "rook", "bishop", "queen")


def legal(piece, a, b, rows, cols, blocked=frozenset()):
    """Decide whether one move leads from a to b, straight from the rules of chess."""
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    if a == b or b in blocked or not (0 <= b[0] < rows and 0 <= b[1] < cols):
        return False
    if piece == "knight":
        return {dr, dc} == {1, 2}
    if piece == "king":
        return max(dr, dc) == 1
    straight, diagonal = dr == 0 or dc == 0, dr == dc
    allowed = {"rook": straight, "bishop": diagonal, "queen": straight or diagonal}[piece]
    if not allowed:
        return False
    length = max(dr, dc)
    between = {
        (a[0] + (b[0] - a[0]) // length * i, a[1] + (b[1] - a[1]) // length * i)
        for i in range(1, length)
    }
    return not between & blocked


def brute_table(rows, cols, source, piece, blocked=frozenset()):
    """Fewest moves to every square, by growing the reached set one move at a time."""
    squares = [(r, c) for r in range(rows) for c in range(cols)]
    if source in blocked:
        return {}
    known, layer, moves = {source: 0}, [source], 0
    while layer:
        moves += 1
        layer = [
            s for s in squares
            if s not in known and any(legal(piece, a, s, rows, cols, blocked) for a in layer)
        ]
        known.update(dict.fromkeys(layer, moves))
    return known


# rows, cols, source, target, piece, answer
EXAMPLES = [
    (8, 8, (0, 0), (1, 2), "knight", 1),
    (8, 8, (0, 0), (7, 7), "knight", 6),
    (8, 8, (0, 0), (1, 1), "knight", 4),
    (3, 3, (0, 0), (1, 1), "knight", -1),
    (8, 8, (0, 0), (7, 5), "king", 7),
    (8, 8, (0, 0), (7, 5), "rook", 2),
    (8, 8, (0, 0), (7, 7), "bishop", 1),
    (8, 8, (0, 0), (0, 1), "bishop", -1),
    (2, 5, (0, 0), (0, 4), "bishop", 4),
    (8, 8, (0, 0), (1, 2), "queen", 2),
    (8, 8, (5, 5), (5, 5), "rook", 0),
]


class BoardTests(unittest.TestCase):
    def test_examples(self):
        for rows, cols, source, target, piece, answer in EXAMPLES:
            with self.subTest(piece=piece, source=source, target=target):
                self.assertEqual(min_moves(rows, cols, source, target, piece), answer)
        self.assertEqual(min_moves(8, 8, (0, 0), (7, 7)), 6)

    def test_blocked_examples(self):
        self.assertEqual(min_moves_blocked(3, 3, (0, 0), (0, 2), [(0, 1)], "rook"), 3)
        self.assertEqual(min_moves_blocked(3, 3, (0, 0), (2, 1), [(1, 0), (1, 1), (0, 1)]), 1)
        self.assertEqual(min_moves_blocked(3, 3, (0, 0), (2, 2), [(0, 1), (1, 0), (1, 1)], "queen"), -1)
        self.assertEqual(min_moves_blocked(3, 3, (0, 0), (0, 0), [(0, 0)]), -1)
        self.assertEqual(min_moves_blocked(3, 3, (0, 0), (2, 1), [(2, 1), (2, 1)]), -1)
        self.assertEqual(min_moves_blocked(8, 8, [0, 0], [7, 7], []), 6)

    def test_random_boards_against_brute_force(self):
        rng = random.Random(68)
        for _ in range(250):
            rows, cols = rng.randrange(1, 7), rng.randrange(1, 7)
            squares = [(r, c) for r in range(rows) for c in range(cols)]
            blocked = frozenset(s for s in squares if rng.random() < rng.choice((0, 0.2, 0.4)))
            piece, source = rng.choice(PIECES), rng.choice(squares)
            table = brute_table(rows, cols, source, piece, blocked)
            for target in squares:
                want = -1 if target in blocked else table.get(target, -1)
                got = min_moves_blocked(rows, cols, source, target, list(blocked), piece)
                self.assertEqual(got, want, (rows, cols, source, target, piece, blocked))

    def test_routes(self):
        rng = random.Random(3)
        for _ in range(400):
            rows, cols = rng.randrange(1, 8), rng.randrange(1, 8)
            source, target = ((rng.randrange(rows), rng.randrange(cols)) for _ in range(2))
            piece = rng.choice(PIECES)
            moves = min_moves(rows, cols, source, target, piece)
            route = shortest_route(rows, cols, source, target, piece)
            if moves == -1:
                self.assertIsNone(route)
                continue
            self.assertEqual((route[0], route[-1], len(route)), (source, target, moves + 1))
            self.assertTrue(all(legal(piece, a, b, rows, cols) for a, b in zip(route, route[1:])))

    def test_bad_input(self):
        bad = [
            (0, 8, (0, 0), (0, 0), "king"), (8, 0, (0, 0), (0, 0), "king"),
            (8.0, 8, (0, 0), (0, 0), "king"), (True, 8, (0, 0), (0, 0), "king"),
            (8, 8, (-1, 0), (0, 0), "king"), (8, 8, (0, 0), (8, 0), "king"),
            (8, 8, (0, 0), (0, 8), "king"), (8, 8, (0, 0, 0), (0, 0), "king"),
            (8, 8, (0, 0), (0, True), "king"), (8, 8, (0, 0), "00", "king"),
            (8, 8, (0, 0), (0, 0), "pawn"), (8, 8, (0, 0), (0, 0), None),
        ]
        for arguments in bad:
            for function in (min_moves, shortest_route):
                with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                    function(*arguments)
        for blocked in ([(8, 0)], [(0, -1)], [5]):
            with self.assertRaises(ValueError):
                min_moves_blocked(8, 8, (0, 0), (1, 1), blocked)

    def test_rook_in_a_long_maze_of_walls(self):
        # Every second column is a wall with one gap, at the top and the bottom in turn.
        size = 201
        blocked = [
            (r, c) for c in range(1, size, 2) for r in range(size) if r != (0 if c % 4 == 1 else size - 1)
        ]
        corner, goal = (size - 1, 0), (size - 1, size - 1)
        # Each of the 100 walls costs one move along the column and one through the gap.
        self.assertEqual(min_moves_blocked(size, size, corner, goal, blocked, "rook"), 200)


class UnboundedTests(unittest.TestCase):
    def test_examples(self):
        for source, target, piece, answer in [
            ((0, 0), (1, 1), "knight", 2), ((0, 0), (0, 1), "knight", 3), ((0, 0), (2, 2), "knight", 4),
            ((-5, 7), (-5, 7), "knight", 0), ((0, 0), (10**18, 10**18), "knight", 666666666666666668),
            ((0, 0), (-(10**18), 3), "king", 10**18), ((0, 0), (10**18, 3), "rook", 2),
            ((0, 0), (10**18, 0), "rook", 1), ((0, 0), (10**18, 1), "bishop", -1),
            ((0, 0), (10**18, 2), "bishop", 2), ((4, 4), (9, -1), "queen", 1),
        ]:
            with self.subTest(target=target, piece=piece):
                self.assertEqual(min_moves_unbounded(source, target, piece), answer)

    def test_formulas_against_brute_force_on_a_wide_board(self):
        for piece in PIECES:
            table = brute_table(25, 25, (12, 12), piece)
            for dr in range(-4, 5):
                for dc in range(-4, 5):
                    want = table.get((12 + dr, 12 + dc), -1)
                    self.assertEqual(min_moves_unbounded((0, 0), (dr, dc), piece), want, (piece, dr, dc))

    def test_knight_formula_against_search(self):
        for a in range(0, 25):
            for b in range(-3, a + 1):
                want = min_moves(61, 61, (16, 16), (16 + a, 16 + b))
                self.assertEqual(min_moves_unbounded((0, 0), (a, b)), want)
                self.assertEqual(min_knight_moves_by_search((3, -3), (3 - a, b - 3)), want)

    def test_bad_input(self):
        for arguments in (((0, 0), (0.5, 0)), ((0,), (0, 0)), ((0, 0), (1, 1), "pawn")):
            with self.assertRaises(ValueError):
                min_moves_unbounded(*arguments)
        with self.assertRaises(ValueError):
            min_knight_moves_by_search((0, 0), None)


class TextTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(solve("8 8 knight\n0 0 7 7\n"), "6")
        self.assertEqual(solve("3 3 rook\n0 0 0 2\n0 1\n"), "3")
        self.assertEqual(solve("\n3 3 knight\n\n0 0 1 1"), "-1")

    def test_bad_text(self):
        for text in ("", "8 8 knight", "8 8\n0 0 7 7", "8 8 knight\n0 0 7", "8 8 knight\n0 0 7 x",
                     "8 8 knight\n0 0 7 7\n1", "8 8 pawn\n0 0 7 7", "8 8 knight\n0 0 7 8",
                     "\u0668 8 knight\n0 0 7 7", "8 1_0 knight\n0 0 7 7"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class AdversarialTests(unittest.TestCase):
    def test_bishop_on_a_narrow_board(self):
        # On two rows each move covers one column, so the answer grows with the board.
        self.assertEqual(min_moves(2, 300, (0, 0), (1, 299), "bishop"), 299)
        self.assertEqual(min_moves(2, 300, (0, 0), (0, 299), "bishop"), -1)
        self.assertEqual(len(shortest_route(2, 300, (0, 0), (0, 298), "bishop")), 299)
        self.assertEqual(min_moves(1, 300, (0, 0), (0, 299), "bishop"), -1)

    def test_closed_ring_stops_all_pieces_except_the_knight(self):
        ring = [(r, c) for r in range(3, 6) for c in range(3, 6) if (r, c) != (4, 4)]
        for piece in PIECES:
            want = brute_table(9, 9, (4, 4), piece, frozenset(ring)).get((0, 0), -1)
            self.assertEqual(min_moves_blocked(9, 9, (4, 4), (0, 0), ring, piece), want)
            self.assertEqual(min_moves_blocked(9, 9, (0, 0), (4, 4), ring, piece), want)
            self.assertEqual(want > 0, piece == "knight")


if __name__ == "__main__":
    unittest.main()
