"""Match-3 board: list matches, clear and drop, and repeat until stable."""

from __future__ import annotations

import json
from typing import Iterator, List, Sequence, Tuple

Board = List[List[int]]
Match = Tuple[int, int, str, int]  # start row, start column, "V" or "H", length

MIN_RUN = 3  # the shortest stretch that counts as a match


def _check_board(board: Board) -> None:
    """Raise ValueError unless board is a rectangle of non-negative ints."""
    if not isinstance(board, list) or not all(isinstance(row, list) for row in board):
        raise ValueError("the board must be a list of lists")
    for row in board:
        if len(row) != len(board[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            # bool is a subclass of int, so an exact type check rejects it.
            if type(value) is not int or value < 0:
                raise ValueError(f"bad cell value: {value!r}")


def _runs(line: Sequence[int]) -> Iterator[Tuple[int, int]]:
    """Yield (start, length) for each maximal non-zero run of MIN_RUN or more."""
    start = 0
    while start < len(line):
        end = start + 1
        while end < len(line) and line[end] == line[start]:
            end += 1
        if line[start] != 0 and end - start >= MIN_RUN:
            yield start, end - start
        start = end  # the next run starts where this one stopped


def _play_round(board: Board) -> Tuple[Board, bool]:
    """Return (board after one round, whether any match was cleared)."""
    rows = len(board)
    cols = len(board[0]) if board else 0
    marked = [[False] * cols for _ in range(rows)]
    found = False

    # Mark first. The board does not change until both directions are scanned.
    for r, row in enumerate(board):
        for start, length in _runs(row):
            found = True
            for c in range(start, start + length):
                marked[r][c] = True
    for c, column in enumerate(zip(*board)):
        for start, length in _runs(column):
            found = True
            for r in range(start, start + length):
                marked[r][c] = True

    # Clear and drop together: copy the survivors of each column, bottom up.
    result = [[0] * cols for _ in range(rows)]
    for c in range(cols):
        write = rows - 1
        for r in range(rows - 1, -1, -1):
            if board[r][c] != 0 and not marked[r][c]:
                result[write][c] = board[r][c]
                write -= 1
    return result, found


def match_summary(grid: Board) -> List[Tuple[int, int]]:
    """Return (value, length) for every match on the grid.

    Row matches come first, by row and then left to right. Column matches
    follow, by column and then top to bottom. The value 0 never matches.
    Raise ValueError for a grid that is not a rectangle of non-negative ints.
    """
    _check_board(grid)
    summary = [(row[start], length) for row in grid for start, length in _runs(row)]
    for column in zip(*grid):
        summary.extend((column[start], length) for start, length in _runs(column))
    return summary


def find_matches(board: Board) -> List[Match]:
    """Return (row, col, direction, length) for every match on the board.

    The row and column are the first cell of the match, counted from 0. The
    direction is "V" for a column match and "H" for a row match. All "V"
    matches come first. Each group is ordered by start row, then start column.
    Raise ValueError for a board that is not a rectangle of non-negative ints.
    """
    _check_board(board)
    vertical = [
        (start, c, "V", length)
        for c, column in enumerate(zip(*board))
        for start, length in _runs(column)
    ]
    vertical.sort()  # the scan went column by column, and the order is by row
    horizontal = [
        (r, start, "H", length)
        for r, row in enumerate(board)
        for start, length in _runs(row)
    ]
    return vertical + horizontal


def crush_once(board: Board) -> Board:
    """Return a new board after exactly one clear and drop round.

    Every cell of every match on the given board becomes 0. The non-zero
    values of each column then fall to the bottom in their original order.
    The given board is not changed.
    Raise ValueError for a board that is not a rectangle of non-negative ints.
    """
    _check_board(board)
    return _play_round(board)[0]


def crush_until_stable(board: Board) -> Board:
    """Return a new board after playing rounds until no match is left.

    A board without a match is returned as an equal copy. The given board is
    not changed.
    Raise ValueError for a board that is not a rectangle of non-negative ints.
    """
    _check_board(board)
    current = [row[:] for row in board]
    while True:
        after, found = _play_round(current)
        if not found:
            return current
        current = after


def crush_until_stable_in_place(board: Board) -> None:
    """Play rounds on the given board until no match is left. Return None.

    The board ends equal to the result of crush_until_stable.
    Raise ValueError, and leave the board unchanged, when the board is not a
    rectangle of non-negative ints.
    """
    _check_board(board)
    rows = len(board)
    cols = len(board[0]) if board else 0

    def mark_line(r: int, c: int, dr: int, dc: int, size: int) -> bool:
        """Negate the cells of each match on one line. Report any match."""
        found = False
        start = 0
        while start < size:
            # abs() reads the original value of a cell that is already marked.
            value = abs(board[r + start * dr][c + start * dc])
            end = start + 1
            while end < size and abs(board[r + end * dr][c + end * dc]) == value:
                end += 1
            if value != 0 and end - start >= MIN_RUN:
                found = True
                for i in range(start, end):
                    board[r + i * dr][c + i * dc] = -value
            start = end
        return found

    while True:
        found = False
        for r in range(rows):
            found = mark_line(r, 0, 0, 1, cols) or found
        for c in range(cols):
            found = mark_line(0, c, 1, 0, rows) or found
        if not found:
            return
        for c in range(cols):
            write = rows - 1
            for r in range(rows - 1, -1, -1):
                if board[r][c] > 0:  # negative means matched, 0 means empty
                    board[write][c] = board[r][c]
                    write -= 1
            for r in range(write + 1):
                board[r][c] = 0


def match_report(text: str) -> str:
    """Return the JSON answer for a JSON request {"grid": [[...], ...]}.

    The answer is an object. "matches" holds [value, length] lists in the
    order of match_summary, and "grid" holds the board after one round.
    Raise ValueError for bad JSON, a missing grid or a bad grid.
    """
    try:
        request = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:
        raise ValueError("the JSON is nested too deeply") from None
    if not isinstance(request, dict) or "grid" not in request:
        raise ValueError('the input must be an object with a "grid" key')
    grid = request["grid"]
    return json.dumps({"matches": match_summary(grid), "grid": crush_once(grid)})


def _parse_number(token: str) -> int:
    """Read a non-negative integer written with ASCII digits only."""
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"bad number: {token!r}")
    return int(token)


def stabilize_text(text: str) -> str:
    """Return the stable board as text, one row per line.

    The input has a line "m n" and then m lines with n integers each. Values
    in the output are separated by one space, with no newline at the end.
    Raise ValueError when the counts or the numbers are wrong.
    """
    lines = [[_parse_number(t) for t in line.split()] for line in text.strip().splitlines()]
    if not lines or len(lines[0]) != 2:
        raise ValueError('the first line must be "m n"')
    (rows, cols), board = lines[0], lines[1:]
    if rows < 1 or cols < 1:
        raise ValueError("m and n must be at least 1")
    if len(board) != rows or any(len(row) != cols for row in board):
        raise ValueError("the board does not have the stated size")
    return "\n".join(" ".join(map(str, row)) for row in crush_until_stable(board))
