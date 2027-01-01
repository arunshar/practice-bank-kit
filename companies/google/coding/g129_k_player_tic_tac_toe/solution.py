"""g129: tic-tac-toe for several players, where three marks in a row win."""

from typing import Dict, Optional, Tuple

Cell = Tuple[int, int]

IN_PROGRESS = "In progress"
GAME_OVER = "Game Over"

_AXES = ((0, 1), (1, 0), (1, 1), (1, -1))  # row, column, main diagonal, anti-diagonal


def _check_int(name: str, value: object, low: int, high: Optional[int] = None) -> None:
    # bool is a subclass of int. A negative index is refused here as well.
    if type(value) is not int or value < low or (high is not None and value > high):
        limit = f"at least {low}" if high is None else f"from {low} to {high}"
        raise ValueError(f"{name} must be an integer {limit}")


class TicTacToe:
    """A game for players 1 to `players`, who take turns on a square board."""

    def __init__(self, players: int, size: int, target: int = 3, exact: bool = False) -> None:
        """Start an empty game on a size x size board.

        A player wins with at least `target` connected marks. With exact=True,
        the connected line must hold exactly `target` marks.
        Raise ValueError unless players >= 2, size >= 1 and target >= 2.
        """
        _check_int("players", players, 2)
        _check_int("size", size, 1)
        _check_int("target", target, 2)
        self._players, self._size = players, size
        self._target, self._exact = target, bool(exact)
        self._marks: Dict[Cell, int] = {}  # only the played cells
        self._next = 1
        self._winner: Optional[int] = None

    def move(self, row: int, col: int) -> str:
        """Put the next player's mark on an empty cell and return the game status.

        The status is "Player P won", GAME_OVER for a full board without a
        winner, or IN_PROGRESS. Raise ValueError when the game has ended or the
        cell is not an empty cell of the board, and then change nothing.
        """
        if self.is_over():
            raise ValueError("the game has ended")
        if self.mark_at(row, col) is not None:
            raise ValueError("the cell is taken")
        player = self._next
        self._marks[row, col] = player
        # The win check comes first, because the last free cell can also win.
        if self._wins_at(row, col, player):
            self._winner = player
            return f"Player {player} won"
        self._next = player % self._players + 1
        return GAME_OVER if self.is_over() else IN_PROGRESS

    def is_over(self) -> bool:
        """Return True after a win or when no cell is empty."""
        return self._winner is not None or len(self._marks) == self._size ** 2

    def winner(self) -> Optional[int]:
        """Return the number of the player who has won, or None."""
        return self._winner

    def next_player(self) -> Optional[int]:
        """Return the number of the player whose turn it is, or None after the end."""
        return None if self.is_over() else self._next

    def mark_at(self, row: int, col: int) -> Optional[int]:
        """Return the player whose mark is in the cell, or None for an empty cell.

        Raise ValueError for a cell outside the board.
        """
        _check_int("row", row, 0, self._size - 1)
        _check_int("col", col, 0, self._size - 1)
        return self._marks.get((row, col))

    def _wins_at(self, row: int, col: int, player: int) -> bool:
        """Check the four lines through the new mark."""
        for dr, dc in _AXES:
            run = 1  # the new mark itself
            for step in (1, -1):  # the new mark can join two shorter lines
                r, c = row + step * dr, col + step * dc
                # A cell outside the board is never in the dictionary. The count
                # may stop above the target, because both rules are settled then.
                while run <= self._target and self._marks.get((r, c)) == player:
                    run += 1
                    r, c = r + step * dr, c + step * dc
            if run == self._target or (run > self._target and not self._exact):
                return True
        return False

    def can_still_be_won(self) -> bool:
        """Return True when some order of legal moves from here leads to a win.

        Return False after the game has ended.
        """
        if self.is_over():
            return False
        empty = self._size ** 2 - len(self._marks)
        return any(
            self._line_can_win((row, col), axis, empty)
            for row in range(self._size)
            for col in range(self._size)
            for axis in _AXES
        )

    def _line_can_win(self, start: Cell, axis: Cell, empty: int) -> bool:
        """Check the `target` cells that begin at `start` and follow `axis`."""
        (row, col), (dr, dc) = start, axis
        last_row, last_col = row + (self._target - 1) * dr, col + (self._target - 1) * dc
        if last_row >= self._size or not 0 <= last_col < self._size:
            return False
        cells = [(row + i * dr, col + i * dc) for i in range(self._target)]
        owners = {self._marks[cell] for cell in cells if cell in self._marks}
        if len(owners) > 1:
            return False  # marks are never removed, so this line is dead
        missing = sum(cell not in self._marks for cell in cells)
        beside = [(row - dr, col - dc), (last_row + dr, last_col + dc)]
        # Any player may still take a line that is completely empty.
        for player in owners or range(1, self._players + 1):
            if self._exact and any(self._marks.get(cell) == player for cell in beside):
                continue  # the finished line would be too long
            wait = (player - self._next) % self._players
            # This many moves pass until the player has placed the missing marks.
            if wait + (missing - 1) * self._players + 1 <= empty:
                return True
        return False
