"""Match-3 board engine: list matches, clear and drop tiles, and settle a board.

All functions share one run scanner, so rows and columns follow the same rules.
A round takes O(m * n) time for a board with m rows and n columns.
"""

from __future__ import annotations

import json
from typing import Iterator, List, Sequence, Tuple

Board = List[List[int]]
Match = Tuple[int, int, str, int]  # start row, start column, "V" or "H", length

MIN_MATCH = 3


def _validate(board: Board) -> None:
    """Raise ValueError unless board is a rectangle of non-negative ints."""
    if not isinstance(board, list) or not all(isinstance(row, list) for row in board):
        raise ValueError("board must be a list of lists")
    if any(len(row) != len(board[0]) for row in board):
        raise ValueError("all rows must have the same length")
    for row in board:
        for value in row:
            if type(value) is not int or value < 0:
                raise ValueError(f"invalid cell value: {value!r}")


def _scan_line(line: Sequence[int]) -> Iterator[Tuple[int, int]]:
    """Yield (start, length) for every match in one row or column."""
    start = 0
    for i in range(1, len(line) + 1):
        if i == len(line) or line[i] != line[start]:
            if line[start] != 0 and i - start >= MIN_MATCH:
                yield start, i - start
            start = i


def _matched_cells(board: Board) -> List[Tuple[int, int]]:
    """Return the (row, col) position of every cell that belongs to a match."""
    cells: List[Tuple[int, int]] = []
    for r, row in enumerate(board):
        for start, length in _scan_line(row):
            cells.extend((r, c) for c in range(start, start + length))
    for c, column in enumerate(zip(*board)):
        for start, length in _scan_line(column):
            cells.extend((r, c) for r in range(start, start + length))
    return cells


def _next_board(board: Board) -> Board:
    """Clear all matched cells at once, then let each column fall."""
    rows = len(board)
    cols = len(board[0]) if board else 0
    matched = _matched_cells(board)
    result = [[0] * cols for _ in range(rows)]
    for c in range(cols):
        kept = [
            board[r][c]
            for r in range(rows)
            if board[r][c] != 0 and (r, c) not in matched
        ]
        top = rows - len(kept)
        for offset, value in enumerate(kept):
            result[top + offset][c] = value
    return result


def match_summary(grid: Board) -> List[Tuple[int, int]]:
    """Return (value, length) for each match, rows first and then columns."""
    _validate(grid)
    summary: List[Tuple[int, int]] = []
    for row in grid:
        summary.extend((row[start], length) for start, length in _scan_line(row))
    for column in zip(*grid):
        summary.extend((column[start], length) for start, length in _scan_line(column))
    return summary


def find_matches(board: Board) -> List[Match]:
    """Return (row, col, direction, length) for each match, "V" before "H"."""
    _validate(board)
    matches: List[Match] = []
    for c, column in enumerate(zip(*board)):
        for start, length in _scan_line(column):
            matches.append((start, c, "V", length))
    for r, row in enumerate(board):
        for start, length in _scan_line(row):
            matches.append((r, start, "H", length))
    return matches


def crush_once(board: Board) -> Board:
    """Play exactly one round and return the new board."""
    _validate(board)
    return _next_board(board)


def crush_until_stable(board: Board) -> Board:
    """Play rounds until the board is stable and return the final board."""
    _validate(board)
    current = [row[:] for row in board]
    while True:
        following = _next_board(current)
        if following == current:
            return current
        current = following


def crush_until_stable_in_place(board: Board) -> None:
    """Play rounds on the given board itself, using O(1) extra space.

    A matched cell is stored as its negative value until the drop step.
    """
    _validate(board)
    rows = len(board)
    cols = len(board[0]) if board else 0

    def mark(r: int, c: int, dr: int, dc: int, size: int) -> bool:
        """Negate the matched cells on one line and report whether any exist."""
        marked = False
        start = 0
        for i in range(1, size + 1):
            value = abs(board[r + start * dr][c + start * dc])
            if i < size and abs(board[r + i * dr][c + i * dc]) == value:
                continue
            if value != 0 and i - start >= MIN_MATCH:
                marked = True
                for k in range(start, i):
                    board[r + k * dr][c + k * dc] = -value
            start = i
        return marked

    while True:
        any_match = False
        for r in range(rows):
            any_match |= mark(r, 0, 0, 1, cols)
        for c in range(cols):
            any_match |= mark(0, c, 1, 0, rows)
        if not any_match:
            return
        for c in range(cols):
            write = rows - 1
            for r in range(rows - 1, -1, -1):
                if board[r][c] > 0:
                    board[write][c] = board[r][c]
                    write -= 1
            for r in range(write, -1, -1):
                board[r][c] = 0


def match_report(text: str) -> str:
    """Answer a JSON request {"grid": [[...], ...]} with a JSON object."""
    try:
        request = json.loads(text)
    except RecursionError:
        raise ValueError("JSON is nested too deeply") from None
    if not isinstance(request, dict) or "grid" not in request:
        raise ValueError('expected an object with a "grid" key')
    grid = request["grid"]
    return json.dumps({"matches": match_summary(grid), "grid": crush_once(grid)})


def _to_int(token: str) -> int:
    """Parse a non-negative integer made of ASCII digits."""
    if not (token.isascii() and token.isdigit()):
        raise ValueError(f"invalid number: {token!r}")
    return int(token)


def stabilize_text(text: str) -> str:
    """Read "m n" and m rows of n integers, and return the stable board as text."""
    lines = [[_to_int(token) for token in line.split()] for line in text.strip().splitlines()]
    if not lines or len(lines[0]) != 2:
        raise ValueError('the first line must be "m n"')
    rows, cols = lines[0]
    board = lines[1:]
    if rows < 1 or cols < 1:
        raise ValueError("m and n must be at least 1")
    if len(board) != rows or any(len(row) != cols for row in board):
        raise ValueError("the board does not match the stated size")
    return "\n".join(" ".join(map(str, row)) for row in crush_until_stable(board))
