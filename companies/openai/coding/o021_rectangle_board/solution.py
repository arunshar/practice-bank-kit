"""Rectangle boards that count coverage and can take changes back."""

from __future__ import annotations

_Rect = tuple[int, int, int, int]
# One changed id: (rect_id, rectangle before, rectangle after).
# None stands for "not on the board".
_Edit = tuple[str, "_Rect | None", "_Rect | None"]


def _check_int(value: int, name: str) -> None:
    """Reject anything that is not a plain integer, including booleans."""
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _normalize(a1: int, b1: int, a2: int, b2: int) -> _Rect:
    """Order two opposite corners as (low a, low b, high a, high b)."""
    return min(a1, a2), min(b1, b2), max(a1, a2), max(b1, b2)


class PlaneBoard:
    """A board of closed rectangles on the integer plane."""

    def __init__(self) -> None:
        # Invariant: exactly the active rectangles, oldest first.
        self._active: list[_Rect] = []

    def add(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Place the rectangle with these opposite corners, in any order.

        Raise ValueError if a coordinate is not an integer.
        """
        for value in (x1, y1, x2, y2):
            _check_int(value, "coordinate")
        self._active.append(_normalize(x1, y1, x2, y2))

    def count(self, x: int, y: int) -> int:
        """Return how many rectangles on the board cover (x, y), borders included.

        Raise ValueError if a coordinate is not an integer.
        """
        _check_int(x, "coordinate")
        _check_int(y, "coordinate")
        return sum(
            left <= x <= right and bottom <= y <= top
            for left, bottom, right, top in self._active
        )

    def undo(self) -> bool:
        """Take back the latest add still in effect.

        Return True, or False if there is nothing to take back.
        """
        if not self._active:
            return False
        self._active.pop()
        return True


def _parse_int(token: str) -> int:
    """Parse an optional minus sign and ASCII digits, and nothing else."""
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def run_commands(text: str) -> list[int]:
    """Run the ADD, COUNT and UNDO commands in text on an empty plane board.

    The first line holds the number of commands. Return the answers of the
    COUNT commands in order. Raise ValueError if the text is malformed.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 1:
        raise ValueError("the first line must hold the number of commands")
    if _parse_int(lines[0][0]) != len(lines) - 1 or len(lines) == 1:
        raise ValueError("the number of commands is wrong")

    board = PlaneBoard()
    answers: list[int] = []
    for name, *raw in lines[1:]:
        args = [_parse_int(token) for token in raw]
        if name == "ADD" and len(args) == 4:
            board.add(*args)
        elif name == "COUNT" and len(args) == 2:
            answers.append(board.count(*args))
        elif name == "UNDO" and not args:
            board.undo()
        else:
            raise ValueError(f"bad command: {' '.join([name, *raw])}")
    return answers


class GridBoard:
    """A grid of cells that holds rectangles with ids."""

    def __init__(self, rows: int, cols: int) -> None:
        """Create an empty board. Raise ValueError unless both sizes are positive integers."""
        _check_int(rows, "rows")
        _check_int(cols, "cols")
        if rows < 1 or cols < 1:
            raise ValueError("the grid needs at least one row and one column")
        self._rows = rows
        self._cols = cols
        self._rects: dict[str, _Rect] = {}
        # Invariant: _cover[r][c] is the number of rectangles in _rects over (r, c).
        self._cover = [[0] * cols for _ in range(rows)]
        # One entry per successful change. A batch is one entry with many edits.
        self._history: list[list[_Edit]] = []

    # ----- queries -----

    def count_at(self, row: int, col: int) -> int:
        """Return how many rectangles cover the cell.

        Raise ValueError if the cell is outside the grid.
        """
        self._check_cell(row, col)
        return self._cover[row][col]

    def get(self, rect_id: str) -> tuple[int, int, int, int] | None:
        """Return (top, left, bottom, right) for the id, or None if it is absent."""
        self._check_id(rect_id)
        return self._rects.get(rect_id)

    # ----- changes -----

    def add(self, rect_id: str, r1: int, c1: int, r2: int, c2: int) -> None:
        """Place a rectangle with these opposite corner cells, in any order.

        If the id is already on the board, the new rectangle replaces the old one.
        Raise ValueError if an argument is invalid.
        """
        rect = self._check_rect(rect_id, r1, c1, r2, c2)
        self._commit([(rect_id, self._rects.get(rect_id), rect)])

    def remove(self, rect_id: str) -> bool:
        """Take the rectangle with this id off the board.

        Return True, or False without any change if the id is not on the board.
        """
        self._check_id(rect_id)
        if rect_id not in self._rects:
            return False
        self._commit([(rect_id, self._rects[rect_id], None)])
        return True

    def remove_at(self, row: int, col: int) -> set[str]:
        """Remove every rectangle that covers the cell, as one change.

        Return the removed ids. An empty set means that nothing changed.
        Raise ValueError if the cell is outside the grid.
        """
        self._check_cell(row, col)
        edits: list[_Edit] = [
            (rect_id, rect, None)
            for rect_id, rect in self._rects.items()
            if rect[0] <= row <= rect[2] and rect[1] <= col <= rect[3]
        ]
        if edits:  # An empty batch must not use up an undo.
            self._commit(edits)
        return {rect_id for rect_id, _, _ in edits}

    def undo(self) -> bool:
        """Take back the last successful change that is still in effect.

        Return True, or False if there is nothing to take back.
        """
        if not self._history:
            return False
        for rect_id, before, after in reversed(self._history.pop()):
            self._set(rect_id, after, before)
        return True

    # ----- internals -----

    def _commit(self, edits: list[_Edit]) -> None:
        """Apply the edits and record them as one change."""
        for rect_id, before, after in edits:
            self._set(rect_id, before, after)
        self._history.append(edits)

    def _set(self, rect_id: str, old: _Rect | None, new: _Rect | None) -> None:
        """Move one id from old to new. This is the only code that mutates state."""
        if old is not None:
            self._paint(old, -1)
            del self._rects[rect_id]
        if new is not None:
            self._paint(new, 1)
            self._rects[rect_id] = new

    def _paint(self, rect: _Rect, delta: int) -> None:
        """Add delta to the counter of every cell in rect."""
        top, left, bottom, right = rect
        for row in range(top, bottom + 1):
            counters = self._cover[row]
            for col in range(left, right + 1):
                counters[col] += delta

    def _check_id(self, rect_id: str) -> None:
        if not isinstance(rect_id, str):
            raise ValueError(f"an id must be a string, got {rect_id!r}")

    def _check_cell(self, row: int, col: int) -> None:
        _check_int(row, "row")
        _check_int(col, "column")
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError(f"cell ({row}, {col}) is outside the grid")

    def _check_rect(self, rect_id: str, r1: int, c1: int, r2: int, c2: int) -> _Rect:
        self._check_id(rect_id)
        self._check_cell(r1, c1)
        self._check_cell(r2, c2)
        return _normalize(r1, c1, r2, c2)


class SeparateReplaceBoard(GridBoard):
    """Variant: a grid whose add refuses an id that is already on the board."""

    def add(self, rect_id: str, r1: int, c1: int, r2: int, c2: int) -> bool:
        """Place a new rectangle.

        Return True, or False without any change if the id is on the board.
        Raise ValueError if an argument is invalid.
        """
        self._check_rect(rect_id, r1, c1, r2, c2)
        if rect_id in self._rects:
            return False
        super().add(rect_id, r1, c1, r2, c2)
        return True

    def replace(self, rect_id: str, r1: int, c1: int, r2: int, c2: int) -> bool:
        """Give an existing id a new rectangle.

        Return True, or False without any change if the id is not on the board.
        Raise ValueError if an argument is invalid.
        """
        self._check_rect(rect_id, r1, c1, r2, c2)
        if rect_id not in self._rects:
            return False
        super().add(rect_id, r1, c1, r2, c2)
        return True
