"""Chess pieces whose movement rules plug in behind one interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional

Square = tuple[int, int]  # (row, col), both counted from 0


class Side(Enum):
    """The two players."""

    WHITE = "white"
    BLACK = "black"

    @property
    def other(self) -> "Side":
        """Return the opponent of this side."""
        return Side.BLACK if self is Side.WHITE else Side.WHITE


class Status(Enum):
    """The state of a game, seen from the side to move."""

    ACTIVE = "active"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"


@dataclass(frozen=True)
class Piece:
    """A piece value: the name of its kind and the side that owns it."""

    kind: str
    side: Side


class Board:
    """A rectangular board that holds at most one piece per square."""

    def __init__(self, rows: int = 8, cols: int = 8) -> None:
        """Create an empty board. Raise ValueError if a size is below 1."""
        if rows < 1 or cols < 1:
            raise ValueError("a board needs at least one row and one column")
        self.rows = rows
        self.cols = cols
        self._pieces: dict[Square, Piece] = {}

    def contains(self, square: Square) -> bool:
        """Return True if the square lies on the board."""
        row, col = square
        return 0 <= row < self.rows and 0 <= col < self.cols

    def _require(self, square: Square) -> None:
        # Without this check a negative index could pass as a real square.
        if not self.contains(square):
            raise ValueError(f"square {square} is off the board")

    def piece_at(self, square: Square) -> Optional[Piece]:
        """Return the piece on the square, or None if it is empty.

        Raise ValueError if the square is off the board.
        """
        self._require(square)
        return self._pieces.get(square)

    def place(self, square: Square, piece: Piece) -> None:
        """Put a piece on an empty square.

        Raise ValueError if the square is off the board or occupied.
        """
        if self.piece_at(square) is not None:
            raise ValueError(f"square {square} is occupied")
        self._pieces[square] = piece

    def remove(self, square: Square) -> Piece:
        """Take the piece off the square and return it.

        Raise ValueError if the square is off the board or empty.
        """
        piece = self.piece_at(square)
        if piece is None:
            raise ValueError(f"square {square} is empty")
        del self._pieces[square]
        return piece

    def pieces(self, side: Side) -> list[tuple[Square, Piece]]:
        """Return (square, piece) pairs for one side, sorted by square."""
        return sorted(
            ((sq, p) for sq, p in self._pieces.items() if p.side is side),
            key=lambda item: item[0],
        )

    def copy(self) -> "Board":
        """Return an independent board with the same pieces."""
        clone = Board(self.rows, self.cols)
        clone._pieces = dict(self._pieces)
        return clone


# ---------------------------------------------------------------------------
# The plug-in interface
# ---------------------------------------------------------------------------


class MoveRule(ABC):
    """How one kind of piece moves. A rule must not change the board."""

    @abstractmethod
    def attacks(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return the board squares that a piece on origin threatens.

        The result does not depend on what stands on a threatened square, so
        it includes empty squares and squares that hold a friend.
        """

    def moves(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return the squares that a piece on origin may move to.

        By default these are the threatened squares that hold no friend. A
        kind that walks and captures differently overrides this method.
        """
        result = set()
        for square in self.attacks(board, origin, side):
            # A faulty square off the board stays in, so piece_moves reports it.
            occupant = board.piece_at(square) if board.contains(square) else None
            if occupant is None or occupant.side is not side:
                result.add(square)
        return result


def _checked_vectors(vectors: Iterable[Square]) -> tuple[Square, ...]:
    # Tuples make [0, 0] equal to (0, 0), which would otherwise slide forever.
    checked = tuple((dr, dc) for dr, dc in vectors)
    if not checked:
        raise ValueError("at least one vector is required")
    if (0, 0) in checked:
        raise ValueError("the vector (0, 0) does not move the piece")
    return checked


class StepRule(MoveRule):
    """A piece that goes straight to fixed offsets and ignores blockers."""

    def __init__(self, offsets: Iterable[Square]) -> None:
        """Store the (row, col) offsets.

        Raise ValueError if there are none or if one of them is (0, 0).
        """
        self._offsets = _checked_vectors(offsets)

    def attacks(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return each offset square that lies on the board."""
        row, col = origin
        targets = {(row + dr, col + dc) for dr, dc in self._offsets}
        return {square for square in targets if board.contains(square)}


class SlideRule(MoveRule):
    """A piece that repeats a direction until something blocks it."""

    def __init__(
        self, directions: Iterable[Square], max_steps: Optional[int] = None
    ) -> None:
        """Store the directions and the largest number of steps (None: no limit).

        Raise ValueError if there are no directions, if one of them is (0, 0),
        or if max_steps is below 1.
        """
        self._directions = _checked_vectors(directions)
        if max_steps is not None and max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self._max_steps = max_steps

    def attacks(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return the squares up to and including the first occupied one."""
        result = set()
        for dr, dc in self._directions:
            row, col = origin
            steps = 0
            while self._max_steps is None or steps < self._max_steps:
                row, col = row + dr, col + dc
                steps += 1
                if not board.contains((row, col)):
                    break
                result.add((row, col))
                if board.piece_at((row, col)) is not None:
                    break
        return result


class PawnRule(MoveRule):
    """A pawn: it walks straight ahead and captures diagonally ahead."""

    @staticmethod
    def _forward(side: Side) -> int:
        return 1 if side is Side.WHITE else -1

    def attacks(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return the one or two squares diagonally ahead."""
        row, col = origin
        ahead = row + self._forward(side)
        targets = {(ahead, col - 1), (ahead, col + 1)}
        return {square for square in targets if board.contains(square)}

    def moves(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return the empty squares ahead and the diagonal captures."""
        row, col = origin
        forward = self._forward(side)
        start_row = 1 if side is Side.WHITE else board.rows - 2
        result = set()
        for steps in range(1, 3 if row == start_row else 2):
            square = (row + forward * steps, col)
            if not board.contains(square) or board.piece_at(square) is not None:
                break
            result.add(square)
        for square in self.attacks(board, origin, side):
            occupant = board.piece_at(square)
            if occupant is not None and occupant.side is not side:
                result.add(square)
        return result


class CombinedRule(MoveRule):
    """A piece that may act under any one of several rules."""

    def __init__(self, rules: Iterable[MoveRule]) -> None:
        """Store the rules. Raise ValueError if there are none."""
        self._rules = tuple(rules)
        if not self._rules:
            raise ValueError("at least one rule is required")

    def attacks(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return every square that at least one of the rules threatens."""
        return {sq for r in self._rules for sq in r.attacks(board, origin, side)}

    def moves(self, board: Board, origin: Square, side: Side) -> set[Square]:
        """Return every square that at least one of the rules can move to."""
        return {sq for r in self._rules for sq in r.moves(board, origin, side)}


# ---------------------------------------------------------------------------
# The catalog: the only place that connects a name with a rule
# ---------------------------------------------------------------------------


class PieceCatalog:
    """The kinds of piece that a game knows."""

    def __init__(self) -> None:
        """Create an empty catalog."""
        self._rules: dict[str, MoveRule] = {}
        self._royal: set[str] = set()

    def register(self, kind: str, rule: MoveRule, royal: bool = False) -> None:
        """Add a kind. A royal kind must never be left under attack.

        Raise ValueError if the name is empty or taken, and TypeError if the
        rule is not a MoveRule.
        """
        if not kind:
            raise ValueError("a kind needs a name")
        if kind in self._rules:
            raise ValueError(f"kind {kind!r} is already registered")
        if not isinstance(rule, MoveRule):
            raise TypeError("rule must be a MoveRule instance")
        self._rules[kind] = rule
        if royal:
            self._royal.add(kind)

    def rule_for(self, kind: str) -> MoveRule:
        """Return the rule of a kind. Raise ValueError if it is unknown."""
        if kind not in self._rules:
            raise ValueError(f"unknown kind {kind!r}")
        return self._rules[kind]

    def is_royal(self, kind: str) -> bool:
        """Return True if the kind is royal. Raise ValueError if unknown."""
        self.rule_for(kind)
        return kind in self._royal


_STRAIGHT = ((1, 0), (-1, 0), (0, 1), (0, -1))
_DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))
_KNIGHT = ((1, 2), (1, -2), (-1, 2), (-1, -2), (2, 1), (2, -1), (-2, 1), (-2, -1))


def standard_catalog() -> PieceCatalog:
    """Return a new catalog with pawn, knight, bishop, rook, queen and king.

    Only the king is royal.
    """
    catalog = PieceCatalog()
    catalog.register("pawn", PawnRule())
    catalog.register("knight", StepRule(_KNIGHT))
    catalog.register("bishop", SlideRule(_DIAGONAL))
    catalog.register("rook", SlideRule(_STRAIGHT))
    catalog.register("queen", SlideRule(_STRAIGHT + _DIAGONAL))
    catalog.register("king", StepRule(_STRAIGHT + _DIAGONAL), royal=True)
    return catalog


def standard_board() -> Board:
    """Return a new 8 by 8 board with the usual starting position."""
    board = Board()
    back = ("rook", "knight", "bishop", "queen", "king", "bishop", "knight", "rook")
    for col, kind in enumerate(back):
        board.place((0, col), Piece(kind, Side.WHITE))
        board.place((1, col), Piece("pawn", Side.WHITE))
        board.place((6, col), Piece("pawn", Side.BLACK))
        board.place((7, col), Piece(kind, Side.BLACK))
    return board


def piece_moves(board: Board, catalog: PieceCatalog, origin: Square) -> set[Square]:
    """Return the squares that the piece on origin may move to.

    Turns and check are ignored. Raise ValueError if origin is off the board
    or empty, or if the kind is unknown. Raise RuntimeError if the rule returns
    a square that is off the board or that holds a friend.
    """
    piece = board.piece_at(origin)
    if piece is None:
        raise ValueError(f"square {origin} is empty")
    targets = set(catalog.rule_for(piece.kind).moves(board, origin, piece.side))
    for square in targets:
        if not board.contains(square):
            raise RuntimeError(f"rule of {piece.kind!r} left the board: {square}")
        occupant = board.piece_at(square)
        if occupant is not None and occupant.side is piece.side:
            raise RuntimeError(f"rule of {piece.kind!r} captures a friend: {square}")
    return targets


# ---------------------------------------------------------------------------
# Variant 2: turns, check, checkmate and stalemate
# ---------------------------------------------------------------------------


def _side_in_check(board: Board, catalog: PieceCatalog, side: Side) -> bool:
    royals = {sq for sq, p in board.pieces(side) if catalog.is_royal(p.kind)}
    if not royals:
        return False
    for origin, piece in board.pieces(side.other):
        threatened = set(catalog.rule_for(piece.kind).attacks(board, origin, piece.side))
        for square in threatened:
            if not board.contains(square):
                raise RuntimeError(f"rule of {piece.kind!r} left the board: {square}")
        if not royals.isdisjoint(threatened):
            return True
    return False


class Game:
    """A game in progress. It is the only owner of its board."""

    def __init__(
        self, board: Board, catalog: PieceCatalog, to_move: Side = Side.WHITE
    ) -> None:
        """Start from a copy of the board.

        Raise ValueError if a kind is unknown or if the side that is not to
        move is in check.
        """
        self._board = board.copy()
        self._catalog = catalog
        self.to_move = to_move
        for side in Side:
            for _, piece in self._board.pieces(side):
                catalog.rule_for(piece.kind)
        if self.in_check(to_move.other):
            raise ValueError("the side that just moved is in check")

    def piece_at(self, square: Square) -> Optional[Piece]:
        """Return the piece on the square, or None if it is empty.

        Raise ValueError if the square is off the board.
        """
        return self._board.piece_at(square)

    def in_check(self, side: Side) -> bool:
        """Return True if a royal piece of the side is under attack."""
        return _side_in_check(self._board, self._catalog, side)

    def moves_from(self, origin: Square) -> set[Square]:
        """Return the legal targets of the piece on origin.

        Return an empty set if origin is empty or holds an opponent's piece.
        Raise ValueError if origin is off the board.
        """
        piece = self._board.piece_at(origin)
        if piece is None or piece.side is not self.to_move:
            return set()
        legal = set()
        for target in piece_moves(self._board, self._catalog, origin):
            trial = self._board.copy()  # a trial never touches the real board
            self._apply(trial, origin, target)
            if not _side_in_check(trial, self._catalog, piece.side):
                legal.add(target)
        return legal

    def move(self, origin: Square, target: Square) -> Optional[Piece]:
        """Play a move, pass the turn, and return the captured piece or None.

        Raise ValueError and change nothing if the move is not legal.
        """
        if target not in self.moves_from(origin):
            raise ValueError(f"illegal move {origin} -> {target}")
        captured = self._apply(self._board, origin, target)
        self.to_move = self.to_move.other
        return captured

    def status(self) -> Status:
        """Return ACTIVE if the side to move has a legal move.

        Otherwise return CHECKMATE if it is in check and STALEMATE if not.
        """
        for origin, _ in self._board.pieces(self.to_move):
            if self.moves_from(origin):
                return Status.ACTIVE
        return Status.CHECKMATE if self.in_check(self.to_move) else Status.STALEMATE

    @staticmethod
    def _apply(board: Board, origin: Square, target: Square) -> Optional[Piece]:
        captured = board.remove(target) if board.piece_at(target) else None
        board.place(target, board.remove(origin))
        return captured
