"""Reference solution for f094: a board with drops, group removal and falling pieces."""
from __future__ import annotations

EMPTY = "0"


def _check_color(color: str) -> None:
    if not isinstance(color, str) or len(color) != 1 or not color.isalpha():
        raise ValueError(f"a color is exactly one letter, not {color!r}")


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class GridGame:
    """A board of `rows` by `cols` cells. Row 0 is the top. "0" marks an empty cell.

    Every method that returns a grid returns a new copy of it.
    """

    def __init__(self, rows: int, cols: int) -> None:
        """Create an empty board. Raise ValueError unless both sizes are at least 1."""
        if not (_is_int(rows) and _is_int(cols)) or rows < 1 or cols < 1:
            raise ValueError("rows and cols must be integers of at least 1")
        self._rows = rows
        self._cols = cols
        self._cells = [[EMPTY] * cols for _ in range(rows)]
        # For each column: the lowest empty row, or -1 when the column is full.
        self._free = [rows - 1] * cols

    @classmethod
    def from_rows(cls, board: list[list[str]]) -> GridGame:
        """Create a game that holds a copy of `board`. Raise ValueError for a bad board."""
        if (
            not isinstance(board, (list, tuple))
            or not board
            or not all(isinstance(row, (list, tuple)) for row in board)
            or not board[0]
            or any(len(row) != len(board[0]) for row in board)
        ):
            raise ValueError("the board must be a non-empty rectangle of rows")
        for row in board:
            for cell in row:
                if cell != EMPTY:
                    _check_color(cell)
        game = cls(len(board), len(board[0]))
        game._cells = [list(row) for row in board]
        game._find_free_rows()
        return game

    def grid(self) -> list[list[str]]:
        """Return a copy of the board."""
        return [row[:] for row in self._cells]

    def drop(self, color: str, col: int) -> list[list[str]]:
        """Put `color` in the lowest empty row of column `col` and return the board.

        Raise ValueError for a bad color, a column outside the board or a full column.
        """
        _check_color(color)
        if not _is_int(col) or not 0 <= col < self._cols:
            raise ValueError(f"column {col!r} is outside 0..{self._cols - 1}")
        row = self._free[col]
        if row < 0:
            raise ValueError(f"column {col} is full")
        self._cells[row][col] = color
        self._free[col] = self._next_empty(col, row)
        return self.grid()

    def remove_duplicate(self) -> list[list[str]]:
        """Empty every group of 2 or more touching same-color pieces and return the board.

        Pieces touch up, down, left and right. No piece moves.
        """
        seen: set[tuple[int, int]] = set()
        for r in range(self._rows):
            for c in range(self._cols):
                if self._cells[r][c] != EMPTY and (r, c) not in seen:
                    group = self._group(r, c, seen)
                    if len(group) >= 2:
                        for x, y in group:
                            self._cells[x][y] = EMPTY
        self._find_free_rows()
        return self.grid()

    def apply_gravity(self) -> list[list[str]]:
        """Let every piece fall as far as it can, keeping column order. Return the board."""
        cells = self._cells
        for c in range(self._cols):
            write = self._rows - 1
            for r in range(self._rows - 1, -1, -1):
                if cells[r][c] != EMPTY:
                    color = cells[r][c]
                    cells[r][c] = EMPTY
                    cells[write][c] = color
                    write -= 1
            self._free[c] = write
        return self.grid()

    def remove_duplicate_and_fall(self) -> list[list[str]]:
        """Remove the current groups once, then let the pieces fall. Return the board."""
        self.remove_duplicate()
        return self.apply_gravity()

    def remove_until_stable(self) -> list[list[str]]:
        """Remove groups and let pieces fall until no group is left. Return the board.

        The pieces are left fallen, even when the board had no group at the start.
        """
        while True:
            before = self.grid()
            after = self.remove_duplicate_and_fall()
            if after == before:
                return after

    def _group(self, r: int, c: int, seen: set[tuple[int, int]]) -> list[tuple[int, int]]:
        """Collect the group of (r, c) with a list as an explicit stack."""
        color = self._cells[r][c]
        seen.add((r, c))
        group = [(r, c)]
        stack = [(r, c)]
        while stack:
            x, y = stack.pop()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (
                    0 <= nx < self._rows
                    and 0 <= ny < self._cols
                    and (nx, ny) not in seen
                    and self._cells[nx][ny] == color
                ):
                    seen.add((nx, ny))
                    group.append((nx, ny))
                    stack.append((nx, ny))
        return group

    def _next_empty(self, col: int, row: int) -> int:
        """Return the first empty row at `row` or above it, or -1."""
        while row >= 0 and self._cells[row][col] != EMPTY:
            row -= 1
        return row

    def _find_free_rows(self) -> None:
        self._free = [self._next_empty(c, self._rows - 1) for c in range(self._cols)]
