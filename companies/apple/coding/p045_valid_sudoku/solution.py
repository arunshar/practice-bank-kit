"""Check a partly filled Sudoku board, with three variants."""

from collections import defaultdict
from typing import Dict, List, Sequence, Set, Tuple

EMPTY = "."

_SIZE = 9
_BOX = 3
_DIGITS = frozenset("123456789")


def _box_index(row: int, col: int) -> int:
    """Number the 3 by 3 boxes 0 to 8, left to right and then down."""
    return (row // _BOX) * _BOX + col // _BOX


def _require_digit(cell: object) -> None:
    # A frozenset lookup also refuses "" and "12", which `in "123456789"` accepts.
    if not isinstance(cell, str) or cell not in _DIGITS:
        raise ValueError(f"not a digit from '1' to '9': {cell!r}")


def _has_shape(board: object, side: int) -> bool:
    """Return True for a sequence of `side` sequences of `side` cells."""
    return (
        isinstance(board, Sequence)
        and len(board) == side
        and all(isinstance(row, Sequence) and len(row) == side for row in board)
    )


def _require_board(board: Sequence[Sequence[str]]) -> None:
    if not _has_shape(board, _SIZE):
        raise ValueError("the board must have 9 rows and 9 columns")
    for row in board:
        for cell in row:
            if cell != EMPTY:
                _require_digit(cell)


def is_valid_board(board: Sequence[Sequence[str]]) -> bool:
    """Return True when no digit repeats in any row, column or 3 by 3 box.

    Cells are '1' to '9', or EMPTY. Empty cells are ignored. Raise ValueError
    for a board that is not 9 by 9 or that holds any other cell.
    """
    _require_board(board)
    rows: List[Set[str]] = [set() for _ in range(_SIZE)]
    cols: List[Set[str]] = [set() for _ in range(_SIZE)]
    boxes: List[Set[str]] = [set() for _ in range(_SIZE)]
    for r, row in enumerate(board):
        for c, digit in enumerate(row):
            if digit == EMPTY:
                continue
            units = (rows[r], cols[c], boxes[_box_index(r, c)])
            if any(digit in unit for unit in units):
                return False
            for unit in units:
                unit.add(digit)
    return True


def find_conflicts(board: Sequence[Sequence[str]]) -> List[Tuple[int, int]]:
    """Return every (row, col) whose digit repeats in its row, column or box.

    The pairs are in increasing order, and the list is empty for a legal
    board. Raise ValueError for the same bad boards as is_valid_board.
    """
    _require_board(board)
    # Key: (kind of unit, index of unit, digit). Value: the cells holding it.
    holders: Dict[Tuple[str, int, str], List[Tuple[int, int]]] = defaultdict(list)
    for r, row in enumerate(board):
        for c, digit in enumerate(row):
            if digit != EMPTY:
                holders["row", r, digit].append((r, c))
                holders["col", c, digit].append((r, c))
                holders["box", _box_index(r, c), digit].append((r, c))
    clashing = {cell for cells in holders.values() if len(cells) > 1 for cell in cells}
    return sorted(clashing)


def is_valid_general_board(
    board: Sequence[Sequence[int]], box_rows: int, box_cols: int
) -> bool:
    """Return True when no value repeats in any row, column or box.

    Each box has box_rows rows and box_cols columns, and the board side is
    n = box_rows * box_cols. Cells are 0 (empty) or 1 to n. Raise ValueError
    for a box side below 1, a wrong shape or any other cell.
    """
    if type(box_rows) is not int or type(box_cols) is not int:
        raise ValueError("box sides must be integers")
    if box_rows < 1 or box_cols < 1:
        raise ValueError("box sides must be at least 1")
    n = box_rows * box_cols
    if not _has_shape(board, n):
        raise ValueError(f"the board must have {n} rows and {n} columns")
    for row in board:
        for value in row:
            if type(value) is not int or not 0 <= value <= n:
                raise ValueError(f"not an integer from 0 to {n}: {value!r}")

    # Bit v of a mask is 1 when the unit already holds the value v.
    rows, cols, boxes = [0] * n, [0] * n, [0] * n
    for r, row in enumerate(board):
        for c, value in enumerate(row):
            if value == 0:
                continue
            # One band holds n / box_cols boxes, which equals box_rows.
            b = (r // box_rows) * box_rows + c // box_cols
            bit = 1 << value
            if (rows[r] | cols[c] | boxes[b]) & bit:
                return False
            rows[r] |= bit
            cols[c] |= bit
            boxes[b] |= bit
    return True


class LiveBoard:
    """A 9 by 9 board that starts empty and never breaks the rules."""

    def __init__(self) -> None:
        """Start with 81 empty cells."""
        self._cells = [[EMPTY] * _SIZE for _ in range(_SIZE)]
        self._rows: List[Set[str]] = [set() for _ in range(_SIZE)]
        self._cols: List[Set[str]] = [set() for _ in range(_SIZE)]
        self._boxes: List[Set[str]] = [set() for _ in range(_SIZE)]

    def _units(self, row: int, col: int) -> Tuple[Set[str], Set[str], Set[str]]:
        return self._rows[row], self._cols[col], self._boxes[_box_index(row, col)]

    @staticmethod
    def _require_position(row: int, col: int) -> None:
        for index in (row, col):
            if type(index) is not int or not 0 <= index < _SIZE:
                raise ValueError(f"not an index from 0 to 8: {index!r}")

    def place(self, row: int, col: int, digit: str) -> bool:
        """Write the digit and return True if the board stays legal.

        Otherwise change nothing and return False. A digit already in the
        cell is replaced and does not count against the new one. Raise
        ValueError for a bad position or digit.
        """
        self._require_position(row, col)
        _require_digit(digit)
        # The same digit in the same cell would look like a clash with itself.
        if self._cells[row][col] == digit:
            return True
        if any(digit in unit for unit in self._units(row, col)):
            return False
        self.clear(row, col)
        self._cells[row][col] = digit
        for unit in self._units(row, col):
            unit.add(digit)
        return True

    def clear(self, row: int, col: int) -> None:
        """Empty the cell. Raise ValueError for a bad position."""
        self._require_position(row, col)
        old = self._cells[row][col]
        if old != EMPTY:
            for unit in self._units(row, col):
                unit.remove(old)
            self._cells[row][col] = EMPTY

    def rows(self) -> List[List[str]]:
        """Return a copy of the board as nine lists of nine cells."""
        return [list(row) for row in self._cells]
