"""Drop-disc board game (Connect-4 style) with a free board size and a free K.

Row 0 is the top row and column 0 is the left column. A cell holds a player's
one-character mark or EMPTY.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

EMPTY = "."

IN_PROGRESS = "IN_PROGRESS"
PLAYER_X_WINS = "PLAYER_X_WINS"
PLAYER_O_WINS = "PLAYER_O_WINS"
DRAW = "DRAW"

# One step along each of the four axes. The opposite step is the negation.
_AXES = ((0, 1), (1, 0), (1, 1), (1, -1))


class InvalidMoveError(ValueError):
    """Raised when a move breaks the rules. The game is left unchanged."""


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so True would otherwise pass as column 1.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_positive(name: str, value: object) -> None:
    if not _is_int(value) or value < 1:  # type: ignore[operator]
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


@dataclass(frozen=True)
class Player:
    """A player, identified by a one-character mark that is not EMPTY."""

    mark: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.mark, str)
            or len(self.mark) != 1
            or self.mark.isspace()
            or self.mark == EMPTY
        ):
            raise ValueError(f"invalid player mark: {self.mark!r}")


PLAYER_X = Player("X")
PLAYER_O = Player("O")


class Board:
    """The grid. It knows where discs land and which lines they form."""

    def __init__(self, rows: int, cols: int) -> None:
        """Create an empty board. A size that is not a positive integer raises ValueError."""
        _check_positive("rows", rows)
        _check_positive("cols", cols)
        self.rows = rows
        self.cols = cols
        self._grid: List[List[str]] = [[EMPTY] * cols for _ in range(rows)]
        self._filled = 0
        # Every cell of column c below row _next_row[c] is occupied. The cell at
        # that row may be occupied too when discs were placed without falling.
        self._next_row = [rows - 1] * cols

    def cell(self, row: int, column: int) -> str:
        """Return the mark at a cell, or EMPTY. A cell off the board raises InvalidMoveError."""
        self._check_cell(row, column)
        return self._grid[row][column]

    def drop(self, column: int, color: str) -> int:
        """Put a disc in the lowest empty cell of the column and return its row.

        A column that is full or off the board raises InvalidMoveError.
        """
        self._check_column(column)
        row = self._landing_row(column)
        if row < 0:
            raise InvalidMoveError(f"column {column} is full")
        self._put(row, column, color)
        return row

    def place(self, row: int, column: int, color: str) -> None:
        """Put a disc in exactly this cell.

        A cell that is occupied or off the board raises InvalidMoveError.
        """
        self._check_cell(row, column)
        if self._grid[row][column] != EMPTY:
            raise InvalidMoveError(f"cell ({row}, {column}) is occupied")
        self._put(row, column, color)

    def _remove(self, row: int, column: int) -> None:
        """Empty an occupied cell. The other discs do not move.

        A cell that is empty or off the board raises InvalidMoveError.
        """
        self._check_cell(row, column)
        if self._grid[row][column] == EMPTY:
            raise InvalidMoveError(f"cell ({row}, {column}) is already empty")
        self._grid[row][column] = EMPTY
        self._filled -= 1
        self._next_row[column] = max(self._next_row[column], row)

    def winning_run_through(self, row: int, column: int, k: int) -> bool:
        """Return True when the disc at this cell is part of k or more equal discs
        in a straight, unbroken line. An empty cell returns False.
        """
        self._check_cell(row, column)
        _check_positive("k", k)
        if self._grid[row][column] == EMPTY:
            return False
        for d_row, d_col in _AXES:
            # The disc itself counts once, here and nowhere else.
            run = 1
            run += self._count(row, column, d_row, d_col, k - 1)
            run += self._count(row, column, -d_row, -d_col, k - 1)
            if run >= k:
                return True
        return False

    def _flip_from(self, row: int, column: int) -> List[Tuple[int, int]]:
        """Recolor the discs that the disc at this cell captures.

        A straight run of discs of other colors is captured when it starts next
        to this disc and another disc of this color closes its far end. Return
        the recolored cells, sorted by row, then column. An empty cell raises
        InvalidMoveError.
        """
        self._check_cell(row, column)
        color = self._grid[row][column]
        if color == EMPTY:
            raise InvalidMoveError(f"cell ({row}, {column}) is empty")
        flipped: List[Tuple[int, int]] = []
        steps = _AXES + tuple((-a, -b) for a, b in _AXES)
        for d_row, d_col in steps:
            run: List[Tuple[int, int]] = []
            r, c = row + d_row, column + d_col
            while self._on_board(r, c) and self._grid[r][c] not in (EMPTY, color):
                run.append((r, c))
                r, c = r + d_row, c + d_col
            if self._on_board(r, c) and self._grid[r][c] == color:
                flipped.extend(run)
        # The eight rays share only the starting cell, so no ray sees another's flips.
        for r, c in flipped:
            self._grid[r][c] = color
        return sorted(flipped)

    def _open_columns(self) -> List[int]:
        """Return the columns that still have an empty cell, in increasing order."""
        return [c for c in range(self.cols) if self._landing_row(c) >= 0]

    def is_full(self) -> bool:
        """Return True when no cell is empty."""
        return self._filled == self.rows * self.cols

    def _copy(self) -> "Board":
        """Return an independent copy."""
        other = Board(self.rows, self.cols)
        other._grid = [line[:] for line in self._grid]
        other._filled = self._filled
        other._next_row = self._next_row[:]
        return other

    def render(self) -> List[str]:
        """Return one string per row, from the top row to the bottom row."""
        return ["".join(line) for line in self._grid]

    # Internal helpers.

    def _on_board(self, row: int, column: int) -> bool:
        return 0 <= row < self.rows and 0 <= column < self.cols

    def _check_column(self, column: int) -> None:
        # Without the lower bound, -1 would silently mean the last column.
        if not _is_int(column) or not 0 <= column < self.cols:
            raise InvalidMoveError(f"column {column!r} is not on the board")

    def _check_cell(self, row: int, column: int) -> None:
        self._check_column(column)
        if not _is_int(row) or not 0 <= row < self.rows:
            raise InvalidMoveError(f"row {row!r} is not on the board")

    def _landing_row(self, column: int) -> int:
        """Return the lowest empty row of the column, or -1 when it is full."""
        row = self._next_row[column]
        while row >= 0 and self._grid[row][column] != EMPTY:
            row -= 1
        self._next_row[column] = row
        return row

    def _put(self, row: int, column: int, color: str) -> None:
        Player(color)  # Reuse the mark check, so EMPTY is never written as a disc.
        self._grid[row][column] = color
        self._filled += 1

    def _count(self, row: int, column: int, d_row: int, d_col: int, limit: int) -> int:
        """Count equal discs beyond the cell in one direction, up to limit."""
        color = self._grid[row][column]
        count = 0
        r, c = row + d_row, column + d_col
        while count < limit and self._on_board(r, c) and self._grid[r][c] == color:
            count += 1
            r, c = r + d_row, c + d_col
        return count


class Game:
    """Turn order, win detection and game state on top of a Board."""

    def __init__(
        self,
        rows: int = 6,
        cols: int = 7,
        k: int = 4,
        players: Sequence[Player] = (PLAYER_X, PLAYER_O),
        gravity: bool = True,
        flip: bool = False,
    ) -> None:
        """Start a game. The first player in the sequence moves first.

        gravity=False puts each disc in the exact cell that the mover names.
        flip=True recolors captured discs after each move (see Board._flip_from).
        Bad sizes, a bad k, fewer than two players or a repeated player raise
        ValueError.
        """
        _check_positive("k", k)
        self.players = tuple(players)
        if not all(isinstance(p, Player) for p in self.players):
            raise ValueError("players must be Player objects")
        if len(self.players) < 2 or len(set(self.players)) != len(self.players):
            raise ValueError("a game needs at least two different players")
        self.board = Board(rows, cols)
        self.k = k
        self.gravity = gravity
        self.flip = flip
        self._turn = 0
        self._winner: Optional[Player] = None

    @property
    def current_player(self) -> Optional[Player]:
        """The player who moves next, or None when the game is over."""
        return self.players[self._turn] if self.state == IN_PROGRESS else None

    @property
    def winner(self) -> Optional[Player]:
        """The player who has won, or None."""
        return self._winner

    @property
    def state(self) -> str:
        """IN_PROGRESS, DRAW, or PLAYER_<mark>_WINS, such as PLAYER_X_WINS."""
        if self._winner is not None:
            return f"PLAYER_{self._winner.mark}_WINS"
        return DRAW if self.board.is_full() else IN_PROGRESS

    def play(self, column: int, row: Optional[int] = None) -> str:
        """Make a move for the current player and return the new state.

        The row is required without gravity and forbidden with gravity. A move
        that breaks the rules raises InvalidMoveError and changes nothing.
        """
        if self.state != IN_PROGRESS:
            raise InvalidMoveError(f"the game is over: {self.state}")
        if self.gravity != (row is None):
            raise InvalidMoveError("give a row exactly when gravity is off")
        player = self.players[self._turn]
        if row is None:
            row = self.board.drop(column, player.mark)
        else:
            self.board.place(row, column, player.mark)

        changed = [(row, column)]
        if self.flip:
            changed += self.board._flip_from(row, column)
        # Only a line through a changed cell can be new.
        if any(self.board.winning_run_through(r, c, self.k) for r, c in changed):
            self._winner = player
        self._turn = (self._turn + 1) % len(self.players)
        return self.state

    def make_move(self, player: Player, column: int, row: Optional[int] = None) -> str:
        """Make a move for the given player and return the new state.

        It follows the rules of play. A player who is not next to move also
        raises InvalidMoveError.
        """
        if self.state == IN_PROGRESS and player != self.players[self._turn]:
            raise InvalidMoveError(f"it is not the turn of {player!r}")
        return self.play(column, row)


def best_move(game: Game, depth: int) -> int:
    """Return the best column for the current player, looking depth moves ahead.

    Both sides are assumed to play their best. A win counts as good, a loss as
    bad, and any other position after depth moves as neutral. A faster win beats
    a slower win, and a slower loss beats a faster loss. Among equal columns the
    one closest to the center wins, and then the lower index. The game is not
    changed. A finished game, a depth below 1, or a game that does not have two
    players, gravity and plain rules raises ValueError. The search is recursive,
    so looking about 500 moves ahead exceeds the default recursion limit.
    """
    _check_positive("depth", depth)
    current = game.current_player
    if current is None:
        raise ValueError("the game is over")
    if len(game.players) != 2 or not game.gravity or game.flip:
        raise ValueError("only the standard two-player game is supported")

    board = game.board._copy()
    k = game.k
    me = current.mark
    other = next(p.mark for p in game.players if p != current)
    # Central columns lie on more lines, so trying them first cuts more branches.
    order = sorted(range(board.cols), key=lambda c: (abs(2 * c - (board.cols - 1)), c))

    def score_move(column: int, mover: str, waiting: str, left: int, alpha: int, beta: int) -> int:
        """Score one move for the mover. `left` counts moves, including this one."""
        row = board.drop(column, mover)
        if board.winning_run_through(row, column, k):
            score = left  # More moves left means that the win came sooner.
        elif left == 1 or board.is_full():
            score = 0
        else:
            # The opponent's best score, negated, is the mover's score.
            score = -search(waiting, mover, left - 1, -beta, -alpha)
        board._remove(row, column)
        return score

    def search(mover: str, waiting: str, left: int, alpha: int, beta: int) -> int:
        best = -(depth + 1)
        open_now = set(board._open_columns())
        for column in order:
            if column not in open_now:
                continue
            best = max(best, score_move(column, mover, waiting, left, alpha, beta))
            alpha = max(alpha, best)
            if alpha >= beta:
                break  # The opponent already has a better option elsewhere.
        return best

    low, high = -(depth + 1), depth + 1
    best_column, best_score = -1, low
    open_now = set(board._open_columns())
    for column in order:
        if column in open_now:
            score = score_move(column, me, other, depth, best_score, high)
            if score > best_score:
                best_column, best_score = column, score
    return best_column
