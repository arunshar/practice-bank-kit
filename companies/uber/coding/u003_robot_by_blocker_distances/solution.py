"""Reference solution for u003: find robots by distances to the nearest blockers."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence

ROBOT = "O"
EMPTY = "E"
BLOCKER = "X"

Board = Sequence[Sequence[str]]


def _check_board(board: Board) -> tuple[int, int]:
    """Validate the board and return (rows, cols)."""
    if not board or not board[0]:
        raise ValueError("the board needs at least one row and one column")
    cols = len(board[0])
    for row in board:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if cell not in (ROBOT, EMPTY, BLOCKER):
                raise ValueError(f"unknown cell value: {cell!r}")
    return len(board), cols


def _check_query(distance: Sequence[int]) -> tuple[int, int, int, int]:
    """Validate the query and return it as a tuple."""
    if len(distance) != 4:
        raise ValueError("the query needs exactly four distances")
    for value in distance:
        # type() rejects bool, which is a subclass of int.
        if type(value) is not int or value < 0:
            raise ValueError("each distance must be a non-negative integer")
    left, top, bottom, right = distance
    return left, top, bottom, right


def _robot_signatures(
    board: Board, robots_block: bool = False
) -> list[tuple[int, int, tuple[int, int, int, int]]]:
    """Return (row, col, (left, top, bottom, right)) for each robot, row by row."""
    rows, cols = _check_board(board)
    stops = (BLOCKER, ROBOT) if robots_block else (BLOCKER,)

    left = [[0] * cols for _ in range(rows)]
    top = [[0] * cols for _ in range(rows)]
    bottom = [[0] * cols for _ in range(rows)]
    right = [[0] * cols for _ in range(rows)]

    # A neighbour that stops the view, or the edge, is 1 step away.
    # Otherwise the answer is one more than the neighbour's own answer.
    for r in range(rows):
        for c in range(cols):
            left[r][c] = 1 if c == 0 or board[r][c - 1] in stops else left[r][c - 1] + 1
            top[r][c] = 1 if r == 0 or board[r - 1][c] in stops else top[r - 1][c] + 1
    for r in range(rows - 1, -1, -1):
        for c in range(cols - 1, -1, -1):
            bottom[r][c] = (
                1 if r == rows - 1 or board[r + 1][c] in stops else bottom[r + 1][c] + 1
            )
            right[r][c] = (
                1 if c == cols - 1 or board[r][c + 1] in stops else right[r][c + 1] + 1
            )

    return [
        (r, c, (left[r][c], top[r][c], bottom[r][c], right[r][c]))
        for r in range(rows)
        for c in range(cols)
        if board[r][c] == ROBOT
    ]


def matching_robots(
    board: Board,
    distance: Sequence[int],
    count_blocker: bool = True,
    robots_block: bool = False,
) -> list[list[int]]:
    """Return [row, col] of every robot whose four distances equal the query.

    distance is [left, top, bottom, right], and the area outside the board is a blocker.
    With count_blocker=True an adjacent blocker is at distance 1, otherwise at distance 0.
    With robots_block=True another robot stops the view as a blocker does.
    Any order is accepted. Return [] when no robot matches.
    Raise ValueError for a bad board or a bad query.
    """
    query = _check_query(distance)
    if not count_blocker:
        # Leaving out the blocker cell lowers every distance by exactly 1.
        query = tuple(value + 1 for value in query)
    return [
        [r, c] for r, c, signature in _robot_signatures(board, robots_block) if signature == query
    ]


class RobotLocator:
    """Answer many distance queries about one fixed board (base distance rule)."""

    def __init__(self, board: Board) -> None:
        """Take the board as it is now. Raise ValueError for a bad board."""
        self._by_signature: dict[tuple[int, int, int, int], list[tuple[int, int]]] = {}
        for r, c, signature in _robot_signatures(board):
            self._by_signature.setdefault(signature, []).append((r, c))

    def find(self, distance: Sequence[int]) -> list[list[int]]:
        """Return [row, col] of every robot whose [left, top, bottom, right] equals distance.

        Any order is accepted. Return [] when no robot matches.
        Raise ValueError for a bad query.
        """
        return [[r, c] for r, c in self._by_signature.get(_check_query(distance), [])]


def _gaps(blocked: Sequence[int], position: int, size: int) -> tuple[int, int]:
    """Return the distances to the nearest stops before and after position on one line."""
    i = bisect_left(blocked, position)
    before = blocked[i - 1] if i > 0 else -1
    after = blocked[i] if i < len(blocked) else size
    return position - before, after - position


def matching_robots_sparse(
    rows: int,
    cols: int,
    robots: Sequence[Sequence[int]],
    blockers: Sequence[Sequence[int]],
    distance: Sequence[int],
) -> list[list[int]]:
    """Return [row, col] of every matching robot when only the occupied cells are listed.

    robots and blockers hold (row, col) positions, and every other cell is empty.
    The base distance rule applies. Any order is accepted. Return [] when no robot matches.
    Raise ValueError for a bad size, a bad query, a position outside the board,
    or a position that is listed twice.
    """
    if type(rows) is not int or type(cols) is not int or rows < 1 or cols < 1:
        raise ValueError("the board needs at least one row and one column")
    query = _check_query(distance)

    seen: set[tuple[int, int]] = set()
    for r, c in [*robots, *blockers]:
        if type(r) is not int or type(c) is not int or not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"position outside the board: {(r, c)!r}")
        if (r, c) in seen:
            raise ValueError(f"position listed twice: {(r, c)!r}")
        seen.add((r, c))

    cols_in_row: dict[int, list[int]] = {}
    rows_in_col: dict[int, list[int]] = {}
    for r, c in sorted((r, c) for r, c in blockers):
        # The sorted order makes every one of these lists increasing.
        cols_in_row.setdefault(r, []).append(c)
        rows_in_col.setdefault(c, []).append(r)

    result = []
    for r, c in sorted((r, c) for r, c in robots):
        left, right = _gaps(cols_in_row.get(r, []), c, cols)
        top, bottom = _gaps(rows_in_col.get(c, []), r, rows)
        if (left, top, bottom, right) == query:
            result.append([r, c])
    return result
