"""w065: State model of a Battleship board with markers and ship status, without the browser."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import NamedTuple

Cell = tuple[int, int]

EMPTY, RED, WHITE = "empty", "red", "white"
_NEXT = {EMPTY: RED, RED: WHITE, WHITE: EMPTY}
_LETTER = {EMPTY: ".", RED: "R", WHITE: "W"}
_MARKER = {letter: marker for marker, letter in _LETTER.items()}


class Ship(NamedTuple):
    """A ship with its name and the (row, column) pairs that it covers."""

    ship_id: str
    cells: tuple[Cell, ...]

    @property
    def length(self) -> int:
        """Return the number of cells that the ship covers."""
        return len(self.cells)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class BattleshipBoard:
    """A board whose cells cycle through empty, red and white. Ships never change."""

    def __init__(self, rows: int, cols: int, ships: Iterable[Ship]) -> None:
        """Start with empty cells. Raise ValueError for a bad size or a bad fleet."""
        if not (_is_int(rows) and _is_int(cols) and rows >= 1 and cols >= 1):
            raise ValueError("rows and cols must be integers of at least 1")
        self._rows, self._cols = rows, cols
        self._markers = [[EMPTY] * cols for _ in range(rows)]
        fleet: list[Ship] = []
        names: set[str] = set()
        taken: set[Cell] = set()
        for ship_id, cells in ships:
            if not isinstance(ship_id, str) or not ship_id or ship_id in names:
                raise ValueError(f"a ship id must be a new non-empty string: {ship_id!r}")
            if not cells:
                raise ValueError(f"ship {ship_id!r} covers no cell")
            names.add(ship_id)
            for row, col in cells:
                self._check_cell(row, col)
                if (row, col) in taken:
                    raise ValueError(f"cell {(row, col)} is used twice")
                taken.add((row, col))
            fleet.append(Ship(ship_id, tuple((row, col) for row, col in cells)))
        self._ships = tuple(fleet)

    def _check_cell(self, row: int, col: int) -> None:
        # Python would read index -1 from the end of a list, so the range check matters.
        if not (_is_int(row) and _is_int(col) and 0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError(f"cell {(row, col)!r} is outside the board")

    def click(self, row: int, col: int) -> str:
        """Return the new marker of the clicked cell. Raise ValueError outside the board."""
        self._check_cell(row, col)
        self._markers[row][col] = _NEXT[self._markers[row][col]]
        return self._markers[row][col]

    def marker(self, row: int, col: int) -> str:
        """Return "empty", "red" or "white". Raise ValueError outside the board."""
        self._check_cell(row, col)
        return self._markers[row][col]

    def markers(self) -> list[list[str]]:
        """Return all markers from top to bottom. Changing the result must not change the board."""
        return [row[:] for row in self._markers]

    def ship_status(self) -> dict[str, str]:
        """Return "sunk" or "alive" for each ship id, in the order of the fleet."""
        return {
            ship_id: "sunk" if all(self._markers[r][c] == RED for r, c in cells) else "alive"
            for ship_id, cells in self._ships
        }

    def status_text(self) -> str:
        """Return the line that the page shows, such as "Ships sunk: 1 of 5"."""
        sunk = sum(state == "sunk" for state in self.ship_status().values())
        return f"Ships sunk: {sunk} of {len(self._ships)}"


class FiringBoard(BattleshipBoard):
    """Variant 1: a click is a shot, and the ships decide which marker appears."""

    def __init__(self, rows: int, cols: int, ships: Iterable[Ship]) -> None:
        """Start with empty cells. Raise ValueError for a bad size or a bad fleet."""
        super().__init__(rows, cols, ships)
        self._ship_cells = {cell for ship in self._ships for cell in ship.cells}
        self._left = len(self._ship_cells)  # ship cells that are not red yet

    def click(self, row: int, col: int) -> str:
        """Return the marker of the cell after the shot. A second shot at a cell changes nothing.

        After the last ship is sunk, no click changes anything.
        """
        self._check_cell(row, col)
        if self._markers[row][col] == EMPTY and not self.is_over():
            hit = (row, col) in self._ship_cells
            self._markers[row][col] = RED if hit else WHITE
            self._left -= hit
        return self._markers[row][col]

    def is_over(self) -> bool:
        """Return True when there is at least one ship and all ships are sunk."""
        return bool(self._ships) and self._left == 0


class LargeFleetBoard(BattleshipBoard):
    """Variant 2: the same board, which also reports the ship that the last click changed."""

    def __init__(self, rows: int, cols: int, ships: Iterable[Ship]) -> None:
        """Start with empty cells. Raise ValueError for a bad size or a bad fleet."""
        super().__init__(rows, cols, ships)
        self._owner = {cell: i for i, ship in enumerate(self._ships) for cell in ship.cells}
        self._missing = [ship.length for ship in self._ships]  # cells that are not red
        self._sunk = 0
        self._changed: str | None = None

    def click(self, row: int, col: int) -> str:
        """Return the new marker of the clicked cell. Raise ValueError outside the board."""
        self._check_cell(row, col)
        was_red = self._markers[row][col] == RED
        marker = super().click(row, col)
        self._changed = None
        ship = self._owner.get((row, col))
        if ship is not None and was_red != (marker == RED):
            was_sunk = self._missing[ship] == 0
            self._missing[ship] += 1 if was_red else -1
            if was_sunk != (self._missing[ship] == 0):
                self._sunk += -1 if was_sunk else 1
                self._changed = self._ships[ship].ship_id
        return marker

    def changed_ship(self) -> str | None:
        """Return the id of the ship that the last click sank or revived, or None."""
        return self._changed

    def ship_status(self) -> dict[str, str]:
        """Return "sunk" or "alive" for each ship id, in the order of the fleet."""
        return {
            ship.ship_id: "alive" if missing else "sunk"
            for ship, missing in zip(self._ships, self._missing)
        }

    def status_text(self) -> str:
        """Return the line that the page shows, such as "Ships sunk: 1 of 5"."""
        return f"Ships sunk: {self._sunk} of {len(self._ships)}"


class SavedBoard(BattleshipBoard):
    """Variant 3: a board whose markers can be stored as text and read back."""

    def save(self) -> str:
        """Return text that holds all markers. Ships are not part of it."""
        lines = ["".join(_LETTER[marker] for marker in row) for row in self._markers]
        return json.dumps({"version": 1, "markers": lines})

    def restore(self, text: str) -> bool:
        """Return True after the saved markers replaced the present ones.

        Return False and change nothing when the text is damaged or has another size.
        """
        try:
            data = json.loads(text)
        except (ValueError, TypeError, RecursionError):
            return False
        if not isinstance(data, dict) or data.get("version") != 1:
            return False
        lines = data.get("markers")
        if not isinstance(lines, list) or len(lines) != self._rows:
            return False
        for line in lines:
            if not isinstance(line, str) or len(line) != self._cols or set(line) - set(_MARKER):
                return False
        self._markers = [[_MARKER[letter] for letter in line] for line in lines]
        return True
