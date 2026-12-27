"""u025: Random 3x9 Bingo board generator, plus the variants of this bank entry."""

from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import product
from math import comb, perm
from typing import Optional

Board = list[list[int]]

BLANK = 0


@dataclass(frozen=True)
class BoardRules:
    """The rules of one kind of board. The defaults describe the 3x9 board.

    rows, columns: the size of the board.
    numbers_per_row: how many cells of each row hold a number.
    values_per_column: column c draws from c * values_per_column + 1
        up to (c + 1) * values_per_column, both ends included.
    min_per_column: the smallest count of numbers allowed in any column.
    sorted_columns: when True, numbers increase from top to bottom.

    Raises ValueError when a field is not an integer in range, or when no
    board can satisfy the rules.
    """

    rows: int = 3
    columns: int = 9
    numbers_per_row: int = 5
    values_per_column: int = 10
    min_per_column: int = 0
    sorted_columns: bool = False

    def __post_init__(self) -> None:
        for name in ("rows", "columns", "numbers_per_row", "values_per_column"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if type(self.min_per_column) is not int or self.min_per_column < 0:
            raise ValueError("min_per_column must be a non-negative integer")
        if type(self.sorted_columns) is not bool:
            raise ValueError("sorted_columns must be True or False")
        if self.numbers_per_row > self.columns:
            raise ValueError("a row cannot hold more numbers than cells")
        if self.rows > self.values_per_column:
            raise ValueError("a full column would run out of distinct values")
        if self.min_per_column > self.rows:
            raise ValueError("a column cannot hold more numbers than rows")
        if self.min_per_column * self.columns > self.rows * self.numbers_per_row:
            raise ValueError("the rows hold too few numbers for min_per_column")


def is_valid_board(board: object, rules: BoardRules = BoardRules()) -> bool:
    """Return True when the board obeys every rule, and False otherwise."""
    if not isinstance(board, list) or len(board) != rules.rows:
        return False
    for row in board:
        if not isinstance(row, list) or len(row) != rules.columns:
            return False
        if any(type(value) is not int for value in row):
            return False
        if sum(value != BLANK for value in row) != rules.numbers_per_row:
            return False
    for column in range(rules.columns):
        numbers = [row[column] for row in board if row[column] != BLANK]
        low = column * rules.values_per_column + 1
        high = (column + 1) * rules.values_per_column
        if any(not low <= value <= high for value in numbers):
            return False
        if len(set(numbers)) != len(numbers):
            return False
        if len(numbers) < rules.min_per_column:
            return False
        if rules.sorted_columns and numbers != sorted(numbers):
            return False
    return True


class BingoBoardGenerator:
    """Makes random boards that follow one set of rules."""

    def __init__(
        self,
        rules: BoardRules = BoardRules(),
        rng: Optional[random.Random] = None,
    ) -> None:
        """Keep the rules and the source of randomness.

        Two generators with equal rules and equally seeded sources return the
        same boards for the same calls. A missing source gets a fresh one.
        """
        if not isinstance(rules, BoardRules):
            raise ValueError("rules must be a BoardRules object")
        self._rules = rules
        self._rng = rng if rng is not None else random.Random()
        # One table for each weighting, built on first use.
        self._tables: dict[bool, list[dict[tuple[int, ...], int]]] = {}

    def generate(self) -> Board:
        """Return a new random valid board, with 0 in every blank cell.

        Every allowed placement of the blanks is equally likely.
        """
        if self._rules.min_per_column == 0:
            layout = self._layout_cell_by_cell()
        else:
            layout = self._layout_by_counting(weigh_values=False)
        return self._fill_values(layout)

    def generate_uniform(self) -> Board:
        """Return a new random board. Every valid board is equally likely."""
        return self._fill_values(self._layout_by_counting(weigh_values=True))

    def count_boards(self) -> int:
        """Return how many different valid boards exist under the rules."""
        return self._table(weigh_values=True)[-1][self._full_need()]

    def generate_sheet(self) -> list[Board]:
        """Return a list of valid boards that uses every number exactly once.

        The default rules give 6 boards that share the numbers 1 to 90.
        Raises ValueError when the numbers do not divide evenly into boards,
        or when min_per_column is not 0.
        """
        rules = self._rules
        if rules.min_per_column != 0:
            raise ValueError("a sheet does not support min_per_column")
        total = rules.columns * rules.values_per_column
        board_count, rest = divmod(total, rules.rows * rules.numbers_per_row)
        if rest:
            raise ValueError("the numbers do not divide evenly into boards")

        sheet = [self._empty(BLANK) for _ in range(board_count)]
        need = [rules.numbers_per_row] * (board_count * rules.rows)
        for column in range(rules.columns):
            columns_left = rules.columns - column
            # A row that needs a number in every remaining column is forced.
            forced = [r for r, n in enumerate(need) if n == columns_left]
            free = [r for r, n in enumerate(need) if 0 < n < columns_left]
            extra = rules.values_per_column - len(forced)
            chosen = forced + self._rng.sample(free, extra)
            values = self._draw(column, len(chosen))
            for row, value in zip(chosen, values):
                need[row] -= 1
                sheet[row // rules.rows][row % rules.rows][column] = value
        if rules.sorted_columns:
            for board in sheet:
                self._sort_columns(board)
        return sheet

    # ----- choosing which cells hold numbers -----

    def _layout_cell_by_cell(self) -> list[list[bool]]:
        rules = self._rules
        layout = self._empty(False)
        for row in layout:
            need = rules.numbers_per_row
            for column in range(rules.columns):
                cells_left = rules.columns - column
                # Chance need / cells_left: 0 when need is 0, and 1 when every
                # remaining cell must hold a number.
                if self._rng.randrange(cells_left) < need:
                    row[column] = True
                    need -= 1
        return layout

    def _layout_by_counting(self, weigh_values: bool) -> list[list[bool]]:
        rules = self._rules
        table = self._table(weigh_values)
        layout = self._empty(False)
        need = self._full_need()
        for column in range(rules.columns):
            completions = table[rules.columns - column - 1]
            ticket = self._rng.randrange(table[rules.columns - column][need])
            for pattern, weight in self._patterns(weigh_values):
                after = tuple(n - p for n, p in zip(need, pattern))
                share = weight * completions.get(after, 0)
                if ticket < share:
                    break
                ticket -= share
            for row, bit in enumerate(pattern):
                layout[row][column] = bit == 1
            need = after
        return layout

    def _patterns(self, weigh_values: bool) -> list[tuple[tuple[int, ...], int]]:
        """List each allowed column pattern with its weight."""
        rules = self._rules
        ways = comb if rules.sorted_columns else perm
        return [
            (bits, ways(rules.values_per_column, sum(bits)) if weigh_values else 1)
            for bits in product((0, 1), repeat=rules.rows)
            if sum(bits) >= rules.min_per_column
        ]

    def _table(self, weigh_values: bool) -> list[dict[tuple[int, ...], int]]:
        """table[k][need] is the weighted number of ways to fill k columns so
        that row r receives exactly need[r] numbers in them."""
        if weigh_values not in self._tables:
            rules = self._rules
            patterns = self._patterns(weigh_values)
            table = [{(0,) * rules.rows: 1}]
            for _ in range(rules.columns):
                level: dict[tuple[int, ...], int] = {}
                for need, ways in table[-1].items():
                    for pattern, weight in patterns:
                        more = tuple(n + p for n, p in zip(need, pattern))
                        if max(more) <= rules.numbers_per_row:
                            level[more] = level.get(more, 0) + ways * weight
                table.append(level)
            self._tables[weigh_values] = table
        return self._tables[weigh_values]

    # ----- choosing the numbers -----

    def _fill_values(self, layout: list[list[bool]]) -> Board:
        board = self._empty(BLANK)
        for column in range(self._rules.columns):
            rows = [r for r in range(self._rules.rows) if layout[r][column]]
            for row, value in zip(rows, self._draw(column, len(rows))):
                board[row][column] = value
        if self._rules.sorted_columns:
            self._sort_columns(board)
        return board

    def _draw(self, column: int, count: int) -> list[int]:
        """Draw distinct values of one column in random order."""
        size = self._rules.values_per_column
        return self._rng.sample(range(column * size + 1, (column + 1) * size + 1), count)

    def _sort_columns(self, board: Board) -> None:
        for column in range(self._rules.columns):
            rows = [r for r in range(self._rules.rows) if board[r][column] != BLANK]
            for row, value in zip(rows, sorted(board[r][column] for r in rows)):
                board[row][column] = value

    def _empty(self, value) -> list[list]:
        return [[value] * self._rules.columns for _ in range(self._rules.rows)]

    def _full_need(self) -> tuple[int, ...]:
        return (self._rules.numbers_per_row,) * self._rules.rows
