"""State model of a tic-tac-toe board of any size, without the browser."""
from __future__ import annotations

EMPTY = ""
PLAYERS: tuple[str, str] = ("X", "O")


def _check_whole(value: int, low: int, high: int | None, name: str) -> None:
    """Raise ValueError unless value is a plain int in the range.

    Python would read index -1 from the end of a list, so the range check matters.
    """
    if type(value) is not int or value < low or (high is not None and value > high):
        raise ValueError(f"bad {name}: {value!r}")


class TicTacToeBoard:
    """A size x size board that two players fill in turns. X starts."""

    def __init__(self, size: int = 3) -> None:
        _check_whole(size, 1, None, "size")
        self._start(size)

    def _start(self, size: int) -> None:
        """Begin an empty game. Subclasses add their own state here."""
        self._size = size
        self._cells = [[EMPTY] * size for _ in range(size)]
        self._turn = 0  # an index into PLAYERS

    def _check_cell(self, row: int, col: int) -> None:
        _check_whole(row, 0, self._size - 1, "row")
        _check_whole(col, 0, self._size - 1, "column")

    def size(self) -> int:
        """Return the number of rows, which is also the number of columns."""
        return self._size

    def cell(self, row: int, col: int) -> str:
        """Return "X", "O" or "" for one cell. Raise ValueError outside the board."""
        self._check_cell(row, col)
        return self._cells[row][col]

    def rows(self) -> list[list[str]]:
        """Return all cells from top to bottom. Changing the result must not change the board."""
        return [row[:] for row in self._cells]

    def current_player(self) -> str:
        """Return the player who places the next mark, "X" or "O"."""
        return PLAYERS[self._turn]

    def status_text(self) -> str:
        """Return the line that the page shows, such as "Current player: X"."""
        return f"Current player: {self.current_player()}"

    def click(self, row: int, col: int) -> bool:
        """Return True when the click placed a mark, and False when it changed nothing.

        Raise ValueError outside the board.
        """
        self._check_cell(row, col)
        if self._cells[row][col] != EMPTY:
            return False
        # The mark and the turn change together, or neither of them changes.
        self._cells[row][col] = PLAYERS[self._turn]
        self._turn = 1 - self._turn
        return True

    def set_size(self, size: int) -> None:
        """Start an empty game with a new size. The present size changes nothing.

        Raise ValueError for a bad size, and keep the old game in that case.
        """
        _check_whole(size, 1, None, "size")
        if size != self._size:
            self._start(size)


# Variant 1: wins and draws ----------------------------------------------------

class WinningBoard(TicTacToeBoard):
    """A board on which to_win equal marks in a straight line win the game.

    When to_win is None, a player needs size marks, whatever the size is.
    """

    def __init__(self, size: int = 3, to_win: int | None = None) -> None:
        self._to_win = to_win
        self._check_rule(size)
        super().__init__(size)

    def _check_rule(self, size: int) -> None:
        _check_whole(size, 1, None, "size")
        if self._to_win is not None:
            _check_whole(self._to_win, 1, size, "to_win")

    def _start(self, size: int) -> None:
        super()._start(size)
        self._winner = EMPTY
        self._filled = 0

    def winner(self) -> str:
        """Return "X" or "O" after a win, and "" otherwise."""
        return self._winner

    def is_over(self) -> bool:
        """Return True after a win or when no cell is empty."""
        return self._winner != EMPTY or self._filled == self._size * self._size

    def current_player(self) -> str:
        """Return the player who places the next mark, or "" when the game is over."""
        return EMPTY if self.is_over() else super().current_player()

    def status_text(self) -> str:
        """Return "Winner: X", "Winner: O", "Draw" or the text of the plain board."""
        if self._winner != EMPTY:
            return f"Winner: {self._winner}"
        return "Draw" if self.is_over() else super().status_text()

    def click(self, row: int, col: int) -> bool:
        """Return True when the click placed a mark. After the end, no click does.

        Raise ValueError outside the board, even after the end.
        """
        self._check_cell(row, col)
        if self.is_over() or not super().click(row, col):
            return False
        self._filled += 1
        if self._completes_line(row, col):
            self._winner = self._cells[row][col]
        return True

    def set_size(self, size: int) -> None:
        """Start an empty game with a new size. The present size changes nothing.

        Raise ValueError for a bad size or when to_win no longer fits.
        """
        self._check_rule(size)
        super().set_size(size)

    def _completes_line(self, row: int, col: int) -> bool:
        """Only lines through the new mark can be new, so look no further."""
        need = self._size if self._to_win is None else self._to_win
        mark = self._cells[row][col]
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            run = 1
            for sign in (1, -1):  # walk both ways from the new mark
                r, c = row + sign * dr, col + sign * dc
                while (run < need and 0 <= r < self._size and 0 <= c < self._size
                       and self._cells[r][c] == mark):
                    run += 1
                    r, c = r + sign * dr, c + sign * dc
            if run >= need:
                return True
        return False


# Variant 2: undo, redo and reset ----------------------------------------------

class HistoryBoard(TicTacToeBoard):
    """A plain board that can also step back, step forward and start again."""

    def _start(self, size: int) -> None:
        super()._start(size)
        self._done: list[tuple[int, int]] = []
        self._undone: list[tuple[int, int]] = []

    def click(self, row: int, col: int) -> bool:
        """Return True when the click placed a mark, and False when it changed nothing.

        A placed mark removes every move that redo could have replayed.
        """
        if not super().click(row, col):
            return False
        self._done.append((row, col))
        self._undone.clear()
        return True

    def undo(self) -> bool:
        """Take back the last mark. Return False when there is none."""
        if not self._done:
            return False
        row, col = self._done.pop()
        self._undone.append((row, col))
        self._cells[row][col] = EMPTY
        self._turn = 1 - self._turn
        return True

    def redo(self) -> bool:
        """Place the last mark that undo took back. Return False when there is none."""
        if not self._undone:
            return False
        row, col = self._undone.pop()
        super().click(row, col)  # the plain click, so the other undone moves survive
        self._done.append((row, col))
        return True

    def reset(self) -> None:
        """Start an empty game of the same size. Undo and redo then have nothing to do."""
        self._start(self._size)
