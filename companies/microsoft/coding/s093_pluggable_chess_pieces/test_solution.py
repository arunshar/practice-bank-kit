import random
import unittest

from solution import (
    Board,
    CombinedRule,
    Game,
    MoveRule,
    PawnRule,
    Piece,
    PieceCatalog,
    Side,
    SlideRule,
    Status,
    StepRule,
    piece_moves,
    standard_board,
    standard_catalog,
)

STRAIGHT = [(1, 0), (-1, 0), (0, 1), (0, -1)]
DIAGONAL = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
KNIGHT = [(1, 2), (1, -2), (-1, 2), (-1, -2), (2, 1), (2, -1), (-2, 1), (-2, -1)]
KINDS = ["pawn", "knight", "bishop", "rook", "queen", "king"]


def make_board(layout, rows=8, cols=8):
    """layout maps a square to (kind, "w" or "b")."""
    board = Board(rows, cols)
    for square, (kind, side) in layout.items():
        board.place(square, Piece(kind, Side.WHITE if side == "w" else Side.BLACK))
    return board


def moves(layout, origin, rows=8, cols=8, catalog=None):
    return piece_moves(
        make_board(layout, rows, cols), catalog or standard_catalog(), origin
    )


# --- An independent brute force that works on the plain layout dictionary ---


def brute_clear(layout, a, b):
    """True if every square strictly between a and b on a line is empty."""
    dr, dc = b[0] - a[0], b[1] - a[1]
    n = max(abs(dr), abs(dc))
    return all(
        (a[0] + dr // n * i, a[1] + dc // n * i) not in layout for i in range(1, n)
    )


def brute_attacks(layout, a, b):
    """True if the piece on a threatens square b."""
    kind, side = layout[a]
    dr, dc = b[0] - a[0], b[1] - a[1]
    if (dr, dc) == (0, 0):
        return False
    straight = dr == 0 or dc == 0
    diagonal = abs(dr) == abs(dc)
    if kind == "pawn":
        return dr == (1 if side == "w" else -1) and abs(dc) == 1
    if kind == "knight":
        return sorted((abs(dr), abs(dc))) == [1, 2]
    if kind == "king":
        return max(abs(dr), abs(dc)) == 1
    allowed = {"rook": straight, "bishop": diagonal, "queen": straight or diagonal}
    return allowed[kind] and brute_clear(layout, a, b)


def brute_can_move(layout, a, b, rows):
    kind, side = layout[a]
    if b in layout and layout[b][1] == side:
        return False
    if kind == "pawn" and b not in layout:
        step = 1 if side == "w" else -1
        start = 1 if side == "w" else rows - 2
        if a[1] != b[1]:
            return False
        if b[0] - a[0] == step:
            return True
        middle = (a[0] + step, a[1])
        return a[0] == start and b[0] - a[0] == 2 * step and middle not in layout
    return brute_attacks(layout, a, b)


def brute_in_check(layout, side):
    kings = [sq for sq, p in layout.items() if p == ("king", side)]
    enemies = [sq for sq, p in layout.items() if p[1] != side]
    return any(brute_attacks(layout, e, k) for e in enemies for k in kings)


def brute_legal(layout, a, rows, cols):
    result = set()
    for r in range(rows):
        for c in range(cols):
            if brute_can_move(layout, a, (r, c), rows):
                after = dict(layout)
                after[(r, c)] = after.pop(a)
                if not brute_in_check(after, layout[a][1]):
                    result.add((r, c))
    return result


class CannonRule(MoveRule):
    """A plug-in that lives outside the library."""

    def _rays(self, board, origin):
        for dr, dc in STRAIGHT:
            ray, square = [], (origin[0] + dr, origin[1] + dc)
            while board.contains(square):
                ray.append(square)
                square = (square[0] + dr, square[1] + dc)
            yield ray

    def attacks(self, board, origin, side):
        result = set()
        for ray in self._rays(board, origin):
            seen = 0
            for square in ray:
                if seen == 1:
                    result.add(square)
                if board.piece_at(square) is not None:
                    seen += 1
        return result

    def moves(self, board, origin, side):
        result = set()
        for ray in self._rays(board, origin):
            for square in ray:
                if board.piece_at(square) is not None:
                    break
                result.add(square)
        for square in self.attacks(board, origin, side):
            piece = board.piece_at(square)
            if piece is not None and piece.side is not side:
                result.add(square)
        return result


class FixedRule(MoveRule):
    """A faulty plug-in that returns whatever it was given."""

    def __init__(self, squares):
        self.squares = squares

    def attacks(self, board, origin, side):
        return set(self.squares)

    def moves(self, board, origin, side):
        return set(self.squares)


class TestExamples(unittest.TestCase):
    def test_example_1_rook(self):
        layout = {(0, 0): ("rook", "w"), (0, 3): ("pawn", "w"), (2, 0): ("pawn", "b")}
        self.assertEqual(moves(layout, (0, 0)), {(0, 1), (0, 2), (1, 0), (2, 0)})

    def test_example_2_knight_jumps(self):
        got = piece_moves(standard_board(), standard_catalog(), (0, 1))
        self.assertEqual(got, {(2, 0), (2, 2)})

    def test_example_3_pawn(self):
        board = make_board({(1, 4): ("pawn", "w"), (2, 5): ("knight", "b")})
        rule = PawnRule()
        self.assertEqual(rule.attacks(board, (1, 4), Side.WHITE), {(2, 3), (2, 5)})
        self.assertEqual(
            rule.moves(board, (1, 4), Side.WHITE), {(2, 4), (3, 4), (2, 5)}
        )

    def test_example_4_new_kind(self):
        catalog = standard_catalog()
        catalog.register(
            "archbishop", CombinedRule([SlideRule(DIAGONAL), StepRule(KNIGHT)])
        )
        layout = {(0, 0): ("archbishop", "w"), (2, 2): ("pawn", "w")}
        self.assertEqual(
            moves(layout, (0, 0), catalog=catalog), {(1, 1), (1, 2), (2, 1)}
        )


class TestBoardAndCatalog(unittest.TestCase):
    def test_bad_sizes(self):
        for rows, cols in [(0, 8), (8, 0), (-1, 3)]:
            with self.assertRaises(ValueError):
                Board(rows, cols)

    def test_off_board_squares(self):
        board = Board(2, 3)
        for square in [(-1, 0), (0, -1), (2, 0), (0, 3)]:
            self.assertFalse(board.contains(square))
            with self.assertRaises(ValueError):
                board.piece_at(square)
            with self.assertRaises(ValueError):
                board.place(square, Piece("rook", Side.WHITE))
            with self.assertRaises(ValueError):
                board.remove(square)
        self.assertTrue(board.contains((1, 2)))

    def test_place_remove_and_list(self):
        board = Board()
        rook, pawn = Piece("rook", Side.WHITE), Piece("pawn", Side.WHITE)
        board.place((3, 3), rook)
        board.place((1, 5), pawn)
        with self.assertRaises(ValueError):
            board.place((3, 3), pawn)
        self.assertEqual(board.pieces(Side.WHITE), [((1, 5), pawn), ((3, 3), rook)])
        self.assertEqual(board.pieces(Side.BLACK), [])
        self.assertEqual(board.remove((3, 3)), rook)
        self.assertIsNone(board.piece_at((3, 3)))
        with self.assertRaises(ValueError):
            board.remove((3, 3))

    def test_copy_is_independent(self):
        board = make_board({(0, 0): ("rook", "w")})
        clone = board.copy()
        clone.remove((0, 0))
        self.assertEqual(board.piece_at((0, 0)), Piece("rook", Side.WHITE))

    def test_catalog_errors(self):
        catalog = standard_catalog()
        with self.assertRaises(ValueError):
            catalog.register("rook", StepRule([(1, 0)]))
        with self.assertRaises(ValueError):
            catalog.register("", StepRule([(1, 0)]))
        with self.assertRaises(TypeError):
            catalog.register("ghost", object())
        with self.assertRaises(ValueError):
            catalog.rule_for("ghost")
        with self.assertRaises(ValueError):
            catalog.is_royal("ghost")

    def test_only_king_is_royal(self):
        catalog = standard_catalog()
        self.assertEqual([k for k in KINDS if catalog.is_royal(k)], ["king"])

    def test_catalogs_do_not_share_state(self):
        standard_catalog().register("wazir", StepRule(STRAIGHT))
        with self.assertRaises(ValueError):
            standard_catalog().rule_for("wazir")


class TestRules(unittest.TestCase):
    def test_interface_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            MoveRule()

    def test_bad_rule_arguments(self):
        for build in (
            lambda: StepRule([]),
            lambda: StepRule([(1, 0), (0, 0)]),
            lambda: SlideRule([]),
            lambda: SlideRule([(0, 0)]),
            lambda: SlideRule([[0, 0]]),
            lambda: StepRule([[1, 0], [0, 0]]),
            lambda: SlideRule(STRAIGHT, max_steps=0),
            lambda: CombinedRule([]),
        ):
            with self.assertRaises(ValueError):
                build()

    def test_slide_limit(self):
        board = Board()
        got = SlideRule([(0, 1)], max_steps=2).attacks(board, (0, 0), Side.WHITE)
        self.assertEqual(got, {(0, 1), (0, 2)})

    def test_long_steps_and_slides(self):
        board = make_board({(0, 0): ("x", "w"), (0, 4): ("pawn", "b")}, 1, 8)
        # Steps of three jump over the pawn, and one of them would leave the board.
        self.assertEqual(
            SlideRule([(0, 3)]).attacks(board, (0, 0), Side.WHITE), {(0, 3), (0, 6)}
        )
        long_board = Board(1, 5000)
        self.assertEqual(
            len(SlideRule(STRAIGHT).moves(long_board, (0, 0), Side.WHITE)), 4999
        )

    def test_attacks_include_a_friend_but_moves_do_not(self):
        board = make_board({(0, 0): ("rook", "w"), (0, 1): ("pawn", "w")})
        rule = SlideRule([(0, 1)])
        self.assertEqual(rule.attacks(board, (0, 0), Side.WHITE), {(0, 1)})
        self.assertEqual(rule.moves(board, (0, 0), Side.WHITE), set())

    def test_pawn_blocked(self):
        self.assertEqual(
            moves({(1, 0): ("pawn", "w"), (2, 0): ("rook", "b")}, (1, 0)), set()
        )
        self.assertEqual(
            moves({(1, 0): ("pawn", "w"), (3, 0): ("rook", "b")}, (1, 0)), {(2, 0)}
        )

    def test_pawn_directions_and_rows(self):
        self.assertEqual(moves({(6, 0): ("pawn", "b")}, (6, 0)), {(5, 0), (4, 0)})
        self.assertEqual(moves({(5, 0): ("pawn", "b")}, (5, 0)), {(4, 0)})
        self.assertEqual(moves({(2, 0): ("pawn", "w")}, (2, 0)), {(3, 0)})
        self.assertEqual(moves({(7, 0): ("pawn", "w")}, (7, 0)), set())
        self.assertEqual(moves({(0, 0): ("pawn", "b")}, (0, 0)), set())

    def test_pawn_start_row_follows_board_size(self):
        got = moves({(8, 0): ("pawn", "b")}, (8, 0), rows=10, cols=10)
        self.assertEqual(got, {(7, 0), (6, 0)})

    def test_single_square_board(self):
        for kind in KINDS:
            self.assertEqual(moves({(0, 0): (kind, "w")}, (0, 0), 1, 1), set())

    def test_combined_keeps_the_moves_of_each_part(self):
        # A pawn part walks and captures differently, and that must survive.
        board = make_board({(1, 1): ("mix", "w")})
        rule = CombinedRule([PawnRule(), StepRule([(0, 1)])])
        self.assertEqual(rule.moves(board, (1, 1), Side.WHITE), {(2, 1), (3, 1), (1, 2)})
        self.assertEqual(
            rule.attacks(board, (1, 1), Side.WHITE), {(2, 0), (2, 2), (1, 2)}
        )

    def test_piece_moves_errors(self):
        with self.assertRaises(ValueError):
            moves({}, (0, 0))
        with self.assertRaises(ValueError):
            moves({}, (-1, 0))
        with self.assertRaises(ValueError):
            moves({(0, 0): ("ghost", "w")}, (0, 0))


class TestPlugIns(unittest.TestCase):
    def test_cannon_from_outside(self):
        catalog = standard_catalog()
        catalog.register("cannon", CannonRule())
        layout = {
            (0, 0): ("cannon", "w"),
            (0, 2): ("pawn", "w"),
            (0, 5): ("rook", "b"),
            (0, 7): ("rook", "b"),
            (3, 0): ("rook", "b"),
        }
        self.assertEqual(
            moves(layout, (0, 0), catalog=catalog), {(0, 1), (0, 5), (1, 0), (2, 0)}
        )

    def test_cannon_gives_check_in_a_game(self):
        catalog = standard_catalog()
        catalog.register("cannon", CannonRule())
        layout = {
            (0, 0): ("king", "w"),
            (0, 7): ("cannon", "b"),
            (0, 4): ("rook", "w"),
            (7, 7): ("king", "b"),
        }
        game = Game(make_board(layout), catalog)
        self.assertTrue(game.in_check(Side.WHITE))
        # The rook may leave the row or take the cannon. It may not stay between.
        self.assertEqual(
            game.moves_from((0, 4)), {(r, 4) for r in range(1, 8)} | {(0, 7)}
        )

    def test_faulty_plug_in_is_reported(self):
        for bad in [(-1, 0), (0, 8), (1, 1), (0, 0)]:
            catalog = standard_catalog()
            catalog.register("faulty", FixedRule([bad]))
            layout = {(0, 0): ("faulty", "w"), (1, 1): ("pawn", "w")}
            with self.assertRaises(RuntimeError):
                moves(layout, (0, 0), catalog=catalog)

    def test_rule_with_only_attacks_is_checked_too(self):
        class OnlyAttacks(MoveRule):
            def __init__(self, squares):
                self.squares = squares

            def attacks(self, board, origin, side):
                return (square for square in self.squares)  # not a set

        for bad in [(-1, 0), (0, 8), (9, 9)]:
            catalog = standard_catalog()
            catalog.register("faulty", OnlyAttacks([(0, 1), bad]))
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                moves({(0, 0): ("faulty", "w")}, (0, 0), catalog=catalog)
        catalog = standard_catalog()
        catalog.register("sniper", OnlyAttacks([(0, 0), (4, 4)]))
        layout = {(0, 0): ("king", "w"), (7, 7): ("sniper", "b")}
        self.assertTrue(Game(make_board(layout), catalog).in_check(Side.WHITE))

    def test_faulty_attack_is_reported(self):
        catalog = standard_catalog()
        catalog.register("faulty", FixedRule([(9, 9)]))
        layout = {(0, 0): ("king", "w"), (5, 5): ("faulty", "b")}
        with self.assertRaises(RuntimeError):
            Game(make_board(layout), catalog).in_check(Side.WHITE)


class TestGame(unittest.TestCase):
    def game(self, layout, to_move=Side.WHITE):
        return Game(make_board(layout), standard_catalog(), to_move)

    def test_turns_captures_and_illegal_moves(self):
        game = Game(standard_board(), standard_catalog())
        self.assertEqual(game.moves_from((6, 0)), set())
        self.assertEqual(game.moves_from((4, 4)), set())
        for origin, target in [((6, 0), (5, 0)), ((0, 0), (3, 0)), ((4, 4), (5, 4))]:
            with self.assertRaises(ValueError):
                game.move(origin, target)
        self.assertIs(game.to_move, Side.WHITE)
        self.assertIsNone(game.move((1, 4), (3, 4)))
        self.assertIs(game.to_move, Side.BLACK)
        self.assertIsNone(game.move((6, 3), (4, 3)))
        self.assertEqual(game.move((3, 4), (4, 3)), Piece("pawn", Side.BLACK))
        self.assertIsNone(game.piece_at((3, 4)))
        self.assertEqual(game.piece_at((4, 3)), Piece("pawn", Side.WHITE))

    def test_off_board_origin(self):
        game = Game(standard_board(), standard_catalog())
        with self.assertRaises(ValueError):
            game.moves_from((-1, 0))
        with self.assertRaises(ValueError):
            game.piece_at((8, 0))

    def test_game_owns_its_board(self):
        board = standard_board()
        game = Game(board, standard_catalog())
        board.remove((0, 0))
        self.assertEqual(game.piece_at((0, 0)), Piece("rook", Side.WHITE))
        game.move((1, 0), (2, 0))
        self.assertIsNotNone(board.piece_at((1, 0)))

    def test_pinned_piece(self):
        game = self.game(
            {(0, 4): ("king", "w"), (1, 4): ("bishop", "w"), (7, 4): ("rook", "b")}
        )
        self.assertEqual(game.moves_from((1, 4)), set())

    def test_king_avoids_empty_square_attacked_by_pawn(self):
        # The pawn could not walk to (1, 3), and it still controls that square.
        game = self.game({(0, 4): ("king", "w"), (2, 4): ("pawn", "b")})
        self.assertEqual(game.moves_from((0, 4)), {(0, 3), (0, 5), (1, 4)})

    def test_king_may_not_take_a_guarded_piece(self):
        game = self.game(
            {(0, 0): ("king", "w"), (1, 1): ("queen", "b"), (7, 7): ("bishop", "b")}
        )
        self.assertEqual(game.moves_from((0, 0)), set())
        self.assertIs(game.status(), Status.CHECKMATE)

    def test_fools_mate(self):
        game = Game(standard_board(), standard_catalog())
        for origin, target in [
            ((1, 5), (2, 5)),
            ((6, 4), (4, 4)),
            ((1, 6), (3, 6)),
        ]:
            game.move(origin, target)
            self.assertIs(game.status(), Status.ACTIVE)
        game.move((7, 3), (3, 7))
        self.assertTrue(game.in_check(Side.WHITE))
        self.assertIs(game.status(), Status.CHECKMATE)

    def test_check_that_can_be_answered_is_active(self):
        game = self.game({(0, 0): ("king", "w"), (0, 7): ("rook", "b")})
        self.assertTrue(game.in_check(Side.WHITE))
        self.assertIs(game.status(), Status.ACTIVE)

    def test_stalemate(self):
        game = self.game(
            {(7, 0): ("king", "b"), (5, 1): ("queen", "w"), (0, 0): ("king", "w")},
            Side.BLACK,
        )
        self.assertFalse(game.in_check(Side.BLACK))
        self.assertIs(game.status(), Status.STALEMATE)
        self.assertIs(self.game({}).status(), Status.STALEMATE)

    def test_no_royal_piece_and_two_royal_pieces(self):
        layout = {(0, 0): ("rook", "w"), (0, 7): ("rook", "b")}
        self.assertFalse(self.game(layout).in_check(Side.WHITE))
        layout = {
            (0, 0): ("king", "w"),
            (5, 5): ("king", "w"),
            (5, 7): ("rook", "b"),
        }
        game = self.game(layout)
        self.assertTrue(game.in_check(Side.WHITE))
        self.assertEqual(game.moves_from((0, 0)), set())

    def test_invalid_starting_positions(self):
        with self.assertRaises(ValueError):
            self.game({(0, 0): ("king", "b"), (0, 7): ("rook", "w")})
        with self.assertRaises(ValueError):
            self.game({(0, 0): ("ghost", "w")})

    def test_known_move_counts(self):
        # Published counts from the starting position: 20, 400 and 8902 lines.
        # Castling and en passant cannot occur within these three moves.
        catalog = standard_catalog()

        def count(board, side, depth):
            game = Game(board, catalog, side)
            total = 0
            for origin, _ in board.pieces(side):
                targets = game.moves_from(origin)
                if depth == 1:
                    total += len(targets)
                    continue
                for target in targets:
                    after = board.copy()
                    if after.piece_at(target) is not None:
                        after.remove(target)
                    after.place(target, after.remove(origin))
                    total += count(after, side.other, depth - 1)
            return total

        for depth, expected in [(1, 20), (2, 400), (3, 8902)]:
            self.assertEqual(count(standard_board(), Side.WHITE, depth), expected)


class TestRandom(unittest.TestCase):
    def random_layout(self, rng, rows, cols):
        squares = [(r, c) for r in range(rows) for c in range(cols)]
        chosen = rng.sample(squares, rng.randint(1, min(12, len(squares))))
        return {sq: (rng.choice(KINDS), rng.choice("wb")) for sq in chosen}

    def test_against_brute_force(self):
        rng = random.Random(93)
        catalog = standard_catalog()
        games = 0
        for _ in range(500):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            layout = self.random_layout(rng, rows, cols)
            board = make_board(layout, rows, cols)
            for origin in layout:
                expected = {
                    (r, c)
                    for r in range(rows)
                    for c in range(cols)
                    if brute_can_move(layout, origin, (r, c), rows)
                }
                self.assertEqual(
                    piece_moves(board, catalog, origin), expected, (layout, origin)
                )
            if brute_in_check(layout, "b"):
                with self.assertRaises(ValueError):
                    Game(board, catalog)
                continue
            games += 1
            game = Game(board, catalog)
            self.assertEqual(game.in_check(Side.WHITE), brute_in_check(layout, "w"))
            any_move = False
            for origin, (_, side) in layout.items():
                legal = brute_legal(layout, origin, rows, cols) if side == "w" else set()
                any_move = any_move or bool(legal)
                self.assertEqual(game.moves_from(origin), legal, (layout, origin))
            if any_move:
                expected_status = Status.ACTIVE
            elif brute_in_check(layout, "w"):
                expected_status = Status.CHECKMATE
            else:
                expected_status = Status.STALEMATE
            self.assertIs(game.status(), expected_status)
        self.assertGreater(games, 100)


if __name__ == "__main__":
    unittest.main()
