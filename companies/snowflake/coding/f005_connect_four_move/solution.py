"""f005: Connect Four, does this move win.

Rows are numbered from the top and columns from the left, both from 0.
"""

from __future__ import annotations

from typing import Sequence, TypeVar

Cell = TypeVar("Cell", str, int)

EMPTY = "."
PLAYERS = ("a", "b")
EMPTY_NUMBER = 0
PLAYER_NUMBERS = (1, 2)
WIN_LENGTH = 4

# One vector per axis. The opposite direction is the negated vector.
_AXES = ((0, 1), (1, 0), (1, 1), (1, -1))


def _check_input(board: Sequence[Sequence[Cell]], row: int, col: int,
                 player: Cell, players: tuple[Cell, ...]) -> None:
    """Raise ValueError for an empty board, a bad position or a bad player."""
    if not board or not board[0]:
        raise ValueError("the board must have at least one cell")
    if player not in players:
        raise ValueError(f"unknown player: {player!r}")
    if not (0 <= row < len(board) and 0 <= col < len(board[0])):
        raise ValueError(f"position ({row}, {col}) is outside the board")


def _run_through(board: Sequence[Sequence[Cell]], row: int, col: int,
                 player: Cell, needed: int) -> bool:
    """Treat (row, col) as the player's piece and look for `needed` in a line.

    The target cell is never read, so the same helper serves boards from
    before the move and from after it, and nothing has to be written.
    """
    rows, cols = len(board), len(board[0])
    for dr, dc in _AXES:
        count = 1  # the piece at the target
        for sign in (1, -1):
            r, c = row + sign * dr, col + sign * dc
            # The count test stops the walk as soon as the line is long enough.
            while (count < needed and 0 <= r < rows and 0 <= c < cols
                   and board[r][c] == player):
                count += 1
                r += sign * dr
                c += sign * dc
        if count >= needed:
            return True
    return False


def can_play_win(board: Sequence[Sequence[str]], x: int, y: int,
                 player: str) -> bool:
    """Return True when placing player's piece at row x, column y wins.

    Return False when the move does not win or the cell is occupied.
    Raise ValueError for an empty board, an unknown player or a position
    outside the board. The board is not changed.
    """
    return can_play_win_k(board, x, y, player, WIN_LENGTH)


def can_play_win_k(board: Sequence[Sequence[str]], x: int, y: int,
                   player: str, k: int) -> bool:
    """Return what can_play_win returns when a win needs k pieces in a line.

    Raise ValueError when k is less than 1, and for the same bad input as
    can_play_win. The board is not changed.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    _check_input(board, x, y, player, PLAYERS)
    if board[x][y] != EMPTY:
        return False
    return _run_through(board, x, y, player, k)


def did_player_connect_four(board: Sequence[Sequence[int]], row: int, col: int,
                            player: int) -> bool:
    """Return True when the piece at (row, col) is on a line of four or more.

    The board already contains the move. Raise ValueError when the cell does
    not hold the player's piece, and for an empty board, an unknown player or
    a position outside the board. The board is not changed.
    """
    _check_input(board, row, col, player, PLAYER_NUMBERS)
    if board[row][col] != player:
        raise ValueError("the board does not contain this move")
    return _run_through(board, row, col, player, WIN_LENGTH)


def would_player_connect_four(board: Sequence[Sequence[int]], row: int,
                              col: int, player: int) -> bool:
    """Return True when placing player's piece at (row, col) wins.

    The board does not contain the move yet. Raise ValueError when the cell is
    not empty, and for an empty board, an unknown player or a position outside
    the board. The board is not changed.
    """
    _check_input(board, row, col, player, PLAYER_NUMBERS)
    if board[row][col] != EMPTY_NUMBER:
        raise ValueError("the cell is already occupied")
    return _run_through(board, row, col, player, WIN_LENGTH)


def drop_wins(board: Sequence[Sequence[str]], y: int, player: str) -> bool:
    """Return True when a piece dropped into column y wins.

    Row 0 is the top. The piece comes to rest directly above the highest piece
    in the column, or in the bottom row when the column is empty. Return False
    when the column is full. Raise ValueError for an empty board, an unknown
    player or a column outside the board. The board is not changed.
    """
    _check_input(board, 0, y, player, PLAYERS)
    landing = -1
    while landing + 1 < len(board) and board[landing + 1][y] == EMPTY:
        landing += 1
    if landing < 0:
        return False
    return _run_through(board, landing, y, player, WIN_LENGTH)
