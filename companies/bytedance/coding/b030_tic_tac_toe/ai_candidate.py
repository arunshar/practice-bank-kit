"""Tic-tac-toe on an n by n board: end-of-game checks and a move-based game class.

game_over scans a raw board in O(n^2) time. game_over_after_move reads only the lines
through the last move, so it runs in O(n) time. TicTacToe keeps one running total for each
line, so every move is checked in O(1) time. no_line_can_be_won detects an early draw, and
wins_k_in_row handles the version of the game where k marks in a row win.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

Cell = Optional[str]
Board = Sequence[Sequence[Cell]]
MARKS = ("X", "O")
EMPTY_VALUES = (None, "", " ")
DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))


def _board_size(board: Board) -> int:
    """Return n for an n by n board and reject every other shape."""
    n = len(board)
    if n < 1 or any(len(row) != n for row in board):
        raise ValueError("the board must be square and must not be empty")
    return n


def _require_int(name: str, value: int, low: int, high: int) -> None:
    """Reject a value that is not a plain integer between low and high, both included."""
    if type(value) is not int or value < low or value > high:
        raise ValueError(f"{name} must be an integer between {low} and {high}")


def _count_empty(board: Board) -> int:
    """Count the empty cells and reject any cell that holds an unknown mark."""
    empty = 0
    for row in board:
        for cell in row:
            if cell in EMPTY_VALUES:
                empty += 1
            elif cell not in MARKS:
                raise ValueError(f"unknown mark: {cell!r}")
    return empty


def _lines(board: Board, n: int) -> List[List[Cell]]:
    """Return every row, every column and both main diagonals."""
    rows = [list(row) for row in board]
    columns = [list(column) for column in zip(*board)]
    main_diagonal = [board[i][i] for i in range(n)]
    anti_diagonal = [board[i][n - 1 - i] for i in range(n)]
    return rows + columns + [main_diagonal, anti_diagonal]


def _mark_at(board: Board, n: int, row: int, col: int) -> str:
    """Return the mark at (row, col) and reject a bad index or a cell without a mark."""
    _require_int("row", row, 0, n - 1)
    _require_int("col", col, 0, n - 1)
    mark = board[row][col]
    if mark not in MARKS:
        raise ValueError("the last move must be on a cell that holds a mark")
    return mark


def game_over(board: Board) -> bool:
    """Return True when a player owns a full line or when the board is full."""
    n = _board_size(board)
    if _count_empty(board) == 0:
        return True
    return any(line.count(mark) == n for line in _lines(board, n) for mark in MARKS)


def game_over_after_move(board: Board, row: int, col: int, filled: int) -> bool:
    """Return True when the mark at (row, col) ended the game.

    filled is the number of marks on the board, and it includes the last move.
    """
    n = _board_size(board)
    mark = _mark_at(board, n, row, col)
    _require_int("filled", filled, 1, n * n)
    if filled == n * n:
        return True

    in_row = all(board[row][i] == mark for i in range(n))
    in_column = all(board[i][col] == mark for i in range(n))
    in_main = row == col and all(board[i][i] == mark for i in range(n))
    in_anti = row + col == n - 1 and all(board[i][n - 1 - i] == mark for i in range(n))
    return in_row or in_column or in_main or in_anti


class TicTacToe:
    """A game for players 1 and 2 on an n by n board.

    Player 1 adds +1 to the total of each line through a cell, and player 2 adds -1.
    A player owns a line when its total reaches +n or -n.
    """

    def __init__(self, n: int) -> None:
        if type(n) is not int or n < 1:
            raise ValueError("n must be a positive integer")
        self.n = n
        self.winner = 0
        self._row_totals = [0] * n
        self._col_totals = [0] * n
        self._main_total = 0
        self._anti_total = 0
        self._history: List[Tuple[int, int, int]] = []

    def move(self, row: int, col: int, player: int) -> int:
        """Place a mark in O(1) time and return the winner, or 0 if there is none yet."""
        _require_int("row", row, 0, self.n - 1)
        _require_int("col", col, 0, self.n - 1)
        _require_int("player", player, 1, 2)
        if self.is_over():
            raise ValueError("the game is over")
        if any((r, c) == (row, col) for r, c, _ in self._history):
            raise ValueError("the cell is already taken")

        self._history.append((row, col, player))
        self._update_totals(row, col, 1 if player == 1 else -1)
        target = self.n if player == 1 else -self.n
        if target in (
            self._row_totals[row],
            self._col_totals[col],
            self._main_total,
            self._anti_total,
        ):
            self.winner = player
        return self.winner

    def is_over(self) -> bool:
        """Return True after a win or a draw."""
        return self.winner != 0 or len(self._history) == self.n * self.n

    def undo(self) -> Tuple[int, int, int]:
        """Take back the last move and return it as (row, col, player)."""
        if not self._history:
            raise ValueError("there is no move to undo")
        row, col, player = self._history.pop()
        self._update_totals(row, col, -1 if player == 1 else 1)
        self.winner = 0
        return row, col, player

    def _update_totals(self, row: int, col: int, step: int) -> None:
        """Add step to the total of each line through (row, col)."""
        self._row_totals[row] += step
        self._col_totals[col] += step
        if row == col:
            self._main_total += step
        elif row + col == self.n - 1:
            self._anti_total += step


def no_line_can_be_won(board: Board) -> bool:
    """Return True when every line already holds both marks."""
    n = _board_size(board)
    _count_empty(board)
    return all(all(mark in line for mark in MARKS) for line in _lines(board, n))


def wins_k_in_row(board: Board, row: int, col: int, k: int) -> bool:
    """Return True when the last move at (row, col) makes k or more marks in a row."""
    n = _board_size(board)
    mark = _mark_at(board, n, row, col)
    _require_int("k", k, 1, n)
    for dr, dc in DIRECTIONS:
        run = 1
        r, c = row + dr, col + dc
        while run < k and 0 <= r < n and 0 <= c < n and board[r][c] == mark:
            run += 1
            r, c = r + dr, c + dc
        if run == k:
            return True
    return False
