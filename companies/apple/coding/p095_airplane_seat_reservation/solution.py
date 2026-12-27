"""Airplane seat reservation: a Python model of the C API in airplane.c."""
from __future__ import annotations

MAX_ROWS = 99   # a 4-byte label buffer holds two digits, a letter and the zero byte
MAX_SEATS = 26
SEAT_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_DIGITS = "0123456789"


def _check_range(name: str, number: int, low: int, high: int) -> None:
    if isinstance(number, bool) or not isinstance(number, int) or not low <= number <= high:
        raise ValueError(f"{name} must be an integer from {low} to {high}, got {number!r}")


class Airplane:
    """The seats of one airplane."""

    def __init__(self, rows: int, columns: int, aisle1: int, aisle2: int,
                 aisle_columns: bool = False) -> None:
        """Create an empty airplane, or raise ValueError for bad dimensions."""
        _check_range("rows", rows, 1, MAX_ROWS)
        _check_range("seats", columns, 1, MAX_SEATS)
        # An aisle drawn after seat k needs k < seats. An aisle column may be the last one.
        highest = columns if aisle_columns else columns - 1
        _check_range("aisle1", aisle1, 0, highest)
        _check_range("aisle2", aisle2, 0, highest)
        aisles = {aisle1, aisle2} - {0}
        self._rows = rows
        self._columns = columns
        # Column indices that hold no seat, and column indices followed by a drawn aisle.
        self._blocked = {a - 1 for a in aisles} if aisle_columns else set()
        self._gaps = set() if aisle_columns else {a - 1 for a in aisles}
        if len(self._blocked) == columns:
            raise ValueError("the airplane has no seats")
        # One byte per position, row by row. A blocked position counts as taken,
        # so the seat finders need no special case for it.
        self._taken = bytearray(rows * columns)
        for column in self._blocked:
            for row in range(rows):
                self._taken[row * columns + column] = 1
        self._free = rows * (columns - len(self._blocked))
        self._first = 0  # every position before this index is taken
        self._freed = False

    def is_taken(self, row: int, letter: str) -> bool:
        """Return True if the seat at this 1-based row and letter is reserved."""
        _require_live(self)
        _check_range("row", row, 1, self._rows)
        column = self._column_of(letter)
        if column is None:
            raise ValueError(f"{letter!r} is not a seat letter")
        return bool(self._taken[(row - 1) * self._columns + column])

    def free_seats(self) -> int:
        """Return the number of free seats."""
        _require_live(self)
        return self._free

    def _column_of(self, letter: str) -> int | None:
        if not isinstance(letter, str) or len(letter) != 1:
            return None
        column = SEAT_LETTERS.find(letter)
        if not 0 <= column < self._columns or column in self._blocked:
            return None
        return column

    def _parse(self, seat: str) -> tuple[int, int] | None:
        """Turn a label into zero-based (row, column), or None when it is not a seat."""
        if not isinstance(seat, str) or not 2 <= len(seat) <= 3:
            return None
        digits, letter = seat[:-1], seat[-1]
        if digits[0] == "0" or any(ch not in _DIGITS for ch in digits):
            return None
        row = int(digits)  # at least 1, since there is no leading zero
        column = self._column_of(letter)
        if column is None or row > self._rows:
            return None
        return row - 1, column

    def _take(self, index: int) -> str:
        self._taken[index] = 1
        self._free -= 1
        row, column = divmod(index, self._columns)
        return f"{row + 1}{SEAT_LETTERS[column]}"


def _require_live(plane: Airplane) -> None:
    if plane._freed:
        raise ValueError("the airplane was already freed")


def create_airplane(rows: int, seats: int, aisle1: int, aisle2: int) -> Airplane:
    """Return a new empty airplane."""
    return Airplane(rows, seats, aisle1, aisle2)


def create_airplane_with_aisle_columns(rows: int, columns: int,
                                       aisle1: int, aisle2: int) -> Airplane:
    """Variant A: Return a new empty airplane whose aisles use up letter positions."""
    return Airplane(rows, columns, aisle1, aisle2, aisle_columns=True)


def format_airplane(plane: Airplane | None) -> str:
    """Return the printed form of the airplane, or an empty string for None."""
    if plane is None:
        return ""
    _require_live(plane)
    width = plane._columns

    def line(prefix: str, cells: list[str]) -> str:
        parts = [prefix]
        for column, cell in enumerate(cells):
            parts.append(" " + ("|" if column in plane._blocked else cell))
            if column in plane._gaps:
                parts.append(" |")
        return "".join(parts) + "\n"

    lines = [line("  ", list(SEAT_LETTERS[:width]))]
    for row in range(plane._rows):
        cells = ["X" if plane._taken[row * width + c] else "." for c in range(width)]
        lines.append(line(f"{row + 1:2d}", cells))
    return "".join(lines)


def print_airplane(plane: Airplane | None) -> None:
    """Return nothing and print the airplane."""
    print(format_airplane(plane), end="")


def free_airplane(plane: Airplane | None) -> None:
    """Return nothing and release the airplane, or raise ValueError on a second release."""
    if plane is None:
        return
    _require_live(plane)
    plane._freed = True
    plane._taken = bytearray()


def reserve_and_report(plane: Airplane | None, seat: str, can_move: int) -> str | None:
    """Variant B: Return the label of the reserved seat, or None on failure."""
    if plane is None:
        return None
    _require_live(plane)
    wanted = plane._parse(seat)
    if wanted is None or plane._free == 0:
        return None
    index = wanted[0] * plane._columns + wanted[1]
    if not plane._taken[index]:
        return plane._take(index)
    if not can_move:
        return None
    # Nothing is ever cancelled, so this index only moves forward over all calls.
    while plane._taken[plane._first]:
        plane._first += 1
    return plane._take(plane._first)


def reserve_seat(plane: Airplane | None, seat: str, can_move: int) -> int:
    """Return 0 if a seat was reserved and -1 otherwise."""
    return -1 if reserve_and_report(plane, seat, can_move) is None else 0


def reserve_nearest_seat(plane: Airplane | None, seat: str, can_move: int) -> str | None:
    """Variant C: Return the label of the reserved seat, or None on failure."""
    if plane is None:
        return None
    _require_live(plane)
    wanted = plane._parse(seat)
    if wanted is None or plane._free == 0:
        return None
    row, column = wanted
    width = plane._columns
    if not plane._taken[row * width + column]:
        return plane._take(row * width + column)
    if not can_move:
        return None
    # Visit candidates in the exact preference sequence, so the first free one wins.
    for row_step in range(plane._rows):
        near_rows = sorted({row - row_step, row + row_step})
        for column_step in range(width):
            for r in near_rows:
                for c in sorted({column - column_step, column + column_step}):
                    # The range test matters: a negative index would wrap around.
                    if 0 <= r < plane._rows and 0 <= c < width and not plane._taken[r * width + c]:
                        return plane._take(r * width + c)
    return None  # not reached while the free count is correct
