"""f005: Connect Four, does this move win.

Only the four lines through the target cell can contain a new win. For each
line, the check scans a small window centered on the target and looks for a
long enough run of the player's pieces. The cost does not depend on the board
size, and the board is never modified.
"""

from __future__ import annotations

from typing import Sequence, TypeVar

Cell = TypeVar("Cell", str, int)

EMPTY = "."
PLAYERS = ("a", "b")
EMPTY_NUMBER = 0
PLAYER_NUMBERS = (1, 2)
WIN_LENGTH = 4

# Horizontal, vertical, down-right diagonal, down-left diagonal.
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _validate(board: Sequence[Sequence[Cell]], row: int, col: int,
              player: Cell, players: tuple[Cell, ...]) -> None:
    """Raise ValueError when the board, the player or the position is invalid."""
    if not board or not board[0]:
        raise ValueError("board must not be empty")
    if player not in players:
        raise ValueError(f"unknown player: {player!r}")
    if not (0 <= row < len(board) and 0 <= col < len(board[0])):
        raise ValueError(f"position ({row}, {col}) is outside the board")


def _holds(board: Sequence[Sequence[Cell]], row: int, col: int,
           player: Cell) -> bool:
    """Return True when the cell is on the board and holds the player's piece."""
    try:
        return board[row][col] == player
    except IndexError:
        return False


def _completes_line(board: Sequence[Sequence[Cell]], row: int, col: int,
                    player: Cell, length: int) -> bool:
    """Return True when a piece at (row, col) is on a run of `length` pieces.

    The target counts as the player's piece, whatever the board holds there.
    Every line of `length` cells through the target lies inside the window, and
    every run of that length inside the window contains the target.
    """
    for dr, dc in DIRECTIONS:
        run = 0
        for step in range(-(length - 1), length - 1):
            if step == 0 or _holds(board, row + step * dr, col + step * dc,
                                   player):
                run += 1
                if run >= length:
                    return True
            else:
                run = 0
    return False


def can_play_win(board: Sequence[Sequence[str]], x: int, y: int,
                 player: str) -> bool:
    """Return True when placing the player's piece at row x, column y wins.

    An occupied target is an invalid move and returns False. Invalid input
    raises ValueError.
    """
    return can_play_win_k(board, x, y, player, WIN_LENGTH)


def can_play_win_k(board: Sequence[Sequence[str]], x: int, y: int,
                   player: str, k: int) -> bool:
    """Return True when the move creates a line of at least k pieces.

    An occupied target is an invalid move and returns False. Invalid input,
    including k below 1, raises ValueError.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    _validate(board, x, y, player, PLAYERS)
    if board[x][y] != EMPTY:
        return False
    return _completes_line(board, x, y, player, k)


def did_player_connect_four(board: Sequence[Sequence[int]], row: int, col: int,
                            player: int) -> bool:
    """Return True when the piece just placed at (row, col) connects four.

    The board already contains the move. Invalid input, including a target that
    does not hold the player's piece, raises ValueError.
    """
    _validate(board, row, col, player, PLAYER_NUMBERS)
    if board[row][col] != player:
        raise ValueError("the target does not hold the player's piece")
    return _completes_line(board, row, col, player, WIN_LENGTH)


def would_player_connect_four(board: Sequence[Sequence[int]], row: int,
                              col: int, player: int) -> bool:
    """Return True when placing the player's piece at (row, col) connects four.

    The board does not contain the move yet. Invalid input, including an
    occupied target, raises ValueError.
    """
    _validate(board, row, col, player, PLAYER_NUMBERS)
    if board[row][col] != EMPTY_NUMBER:
        raise ValueError("the target is already occupied")
    return _completes_line(board, row, col, player, WIN_LENGTH)


def drop_wins(board: Sequence[Sequence[str]], y: int, player: str) -> bool:
    """Return True when a piece dropped into column y connects four.

    Row 0 is the top, and the piece rests on the highest piece in the column.
    A full column is an invalid move and returns False. Invalid input raises
    ValueError.
    """
    if not board or not board[0]:
        raise ValueError("board must not be empty")
    if not 0 <= y < len(board[0]):
        raise ValueError(f"column {y} is outside the board")
    landing = -1
    for row in range(len(board)):
        if board[row][y] != EMPTY:
            break
        landing = row
    if landing < 0:
        return False
    return _completes_line(board, landing, y, player, WIN_LENGTH)
