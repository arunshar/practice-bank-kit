"""Apply one Othello move, plus three related helpers.

A board is a list of rows. Each cell is BLACK, WHITE or EMPTY.
A position is (row, column), counted from zero at the top left.
"""

from __future__ import annotations

from typing import Optional

BLACK = "B"
WHITE = "W"
EMPTY = "."

# The eight (row step, column step) pairs around a square.
_DIRECTIONS = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1), (0, 1),
    (1, -1), (1, 0), (1, 1),
)


def _opponent(player: str) -> str:
    return WHITE if player == BLACK else BLACK


def _check_player(player: str) -> None:
    # A tuple test is exact. A test against the string "BW" would accept "" and "BW".
    if player not in (BLACK, WHITE):
        raise ValueError(f"unknown player: {player!r}")


def _check_board(board: list[list[str]]) -> None:
    if not board or not board[0]:
        raise ValueError("the board needs at least one row and one column")
    width = len(board[0])
    for row in board:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if cell not in (BLACK, WHITE, EMPTY):
                raise ValueError(f"unknown cell value: {cell!r}")


def _check_position(position: tuple[int, int]) -> None:
    if not isinstance(position, (tuple, list)) or len(position) != 2:
        raise ValueError("the position must be a (row, column) pair")
    for value in position:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("the row and the column must be integers")


def _in_bounds(board: list[list[str]], row: int, col: int) -> bool:
    return 0 <= row < len(board) and 0 <= col < len(board[0])


def _find_captures(
    board: list[list[str]], row: int, col: int, player: str
) -> list[tuple[int, int]]:
    """Read-only scan. The inputs are already validated."""
    # The bounds test must come first, because board[-1] is a valid Python index.
    if not _in_bounds(board, row, col) or board[row][col] != EMPTY:
        return []

    opponent = _opponent(player)
    captures: list[tuple[int, int]] = []
    for d_row, d_col in _DIRECTIONS:
        run: list[tuple[int, int]] = []
        r, c = row + d_row, col + d_col
        while _in_bounds(board, r, c) and board[r][c] == opponent:
            run.append((r, c))
            r, c = r + d_row, c + d_col
        # Keep the run only if one of the player's own pieces closes it.
        # An empty run adds nothing, so an adjacent own piece needs no special case.
        if _in_bounds(board, r, c) and board[r][c] == player:
            captures.extend(run)
    return captures


def apply_move(
    board: list[list[str]], position: tuple[int, int], player: str
) -> list[list[str]]:
    """Return a new board that shows the position after the player's move.

    An illegal move (off the board, occupied square, or no capture) returns an
    unchanged copy. The input board is not modified. Malformed input raises
    ValueError.
    """
    _check_board(board)
    _check_player(player)
    _check_position(position)

    row, col = position
    result = [list(line) for line in board]
    captures = _find_captures(board, row, col, player)
    if captures:
        result[row][col] = player
        for r, c in captures:
            result[r][c] = player
    return result


def captured_squares(
    board: list[list[str]], position: tuple[int, int], player: str
) -> list[tuple[int, int]]:
    """Return the squares that the move would flip, sorted by row, then column.

    An illegal move returns an empty list. Malformed input raises ValueError.
    """
    _check_board(board)
    _check_player(player)
    _check_position(position)
    return sorted(_find_captures(board, position[0], position[1], player))


def legal_moves(board: list[list[str]], player: str) -> list[tuple[int, int]]:
    """Return every square where the player may move, sorted by row, then column.

    Malformed input raises ValueError.
    """
    _check_board(board)
    _check_player(player)
    return [
        (row, col)
        for row in range(len(board))
        for col in range(len(board[0]))
        if _find_captures(board, row, col, player)
    ]


def next_player(board: list[list[str]], last_player: str) -> Optional[str]:
    """Return the player who moves next after last_player has moved.

    The opponent moves if they have a legal move. Otherwise last_player moves
    again if they have one. Return None when neither player can move.
    Malformed input raises ValueError.
    """
    _check_player(last_player)
    for candidate in (_opponent(last_player), last_player):
        if legal_moves(board, candidate):
            return candidate
    return None
