"""Find robots by their distances to the nearest blockers.

The dense functions sweep every row and column once in each direction, so they run in
O(rows * cols) time. The sparse function stores only the occupied cells and uses binary search.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterator, Sequence

ROBOT = "O"
EMPTY = "E"
BLOCKER = "X"

Board = Sequence[Sequence[str]]
Signature = tuple[int, int, int, int]


def _validate_board(board: Board) -> None:
    """Raise ValueError unless the board is a non-empty rectangle of known cells."""
    if not board or not board[0]:
        raise ValueError("the board must have at least one row and one column")
    width = len(board[0])
    for row in board:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if cell not in (ROBOT, EMPTY, BLOCKER):
                raise ValueError(f"unknown cell value: {cell!r}")


def _validate_query(distance: Sequence[int]) -> Signature:
    """Return the query as a (left, top, bottom, right) tuple, or raise ValueError."""
    if len(distance) != 4:
        raise ValueError("the query must have exactly four distances")
    for value in distance:
        if type(value) is not int or value < 0:
            raise ValueError("each distance must be a non-negative integer")
    left, top, bottom, right = distance
    return left, top, bottom, right


def _distances_behind(
    line: Sequence[str], count_blocker: bool, robots_block: bool
) -> list[int]:
    """Return, for each cell of the line, the distance back to the nearest stop."""
    adjacent = 1 if count_blocker else 0
    result = []
    current = adjacent
    for cell in line:
        result.append(current)
        if cell == BLOCKER:
            current = adjacent
        elif robots_block and cell == ROBOT:
            current = 1
        else:
            current += 1
    return result


def _distances_both_ways(
    line: Sequence[str], count_blocker: bool, robots_block: bool
) -> tuple[list[int], list[int]]:
    """Return the backward and the forward distances for each cell of the line."""
    behind = _distances_behind(line, count_blocker, robots_block)
    ahead = _distances_behind(line[::-1], count_blocker, robots_block)[::-1]
    return behind, ahead


def _robots_with_distances(
    board: Board, count_blocker: bool = True, robots_block: bool = False
) -> Iterator[tuple[int, int, Signature]]:
    """Yield (row, col, (left, top, bottom, right)) for each robot in reading order."""
    _validate_board(board)
    by_row = [_distances_both_ways(row, count_blocker, robots_block) for row in board]
    by_col = [
        _distances_both_ways(column, count_blocker, robots_block) for column in zip(*board)
    ]
    for r, row in enumerate(board):
        left, right = by_row[r]
        for c, cell in enumerate(row):
            if cell == ROBOT:
                top, bottom = by_col[c]
                yield r, c, (left[c], top[r], bottom[r], right[c])


def matching_robots(
    board: Board,
    distance: Sequence[int],
    count_blocker: bool = True,
    robots_block: bool = False,
) -> list[list[int]]:
    """Return [row, col] of every robot whose four distances equal the query.

    distance is [left, top, bottom, right], and the area outside the board is a blocker.
    With count_blocker=False the blocker cell itself is left out of each distance.
    With robots_block=True another robot stops the view as a blocker does.
    Raise ValueError for a bad board or a bad query.
    """
    query = _validate_query(distance)
    return [
        [r, c]
        for r, c, signature in _robots_with_distances(board, count_blocker, robots_block)
        if signature == query
    ]


class RobotLocator:
    """Answer many distance queries about one fixed board."""

    def __init__(self, board: Board) -> None:
        """Index the robots of the board by their four distances."""
        self._index: dict[Signature, list[list[int]]] = defaultdict(list)
        for r, c, signature in _robots_with_distances(board):
            self._index[signature].append([r, c])

    def find(self, distance: Sequence[int]) -> list[list[int]]:
        """Return a new list with [row, col] of every robot that matches the query."""
        return list(self._index.get(_validate_query(distance), []))


def _nearest_stops(stops: Sequence[int], position: int, size: int) -> tuple[int, int]:
    """Return the distances from position to the nearest stop before and after it."""
    i = bisect_left(stops, position)
    before = stops[i - 1] if i > 0 else -1
    after = stops[i] if i < len(stops) else size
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
    Raise ValueError for a bad size, a bad query, a position outside the board,
    or a position that is listed twice.
    """
    if type(rows) is not int or type(cols) is not int or rows < 1 or cols < 1:
        raise ValueError("the board must have at least one row and one column")
    query = _validate_query(distance)

    occupied: set[tuple[int, int]] = set()
    for r, c in [*robots, *blockers]:
        if type(r) is not int or type(c) is not int or not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"position outside the board: {(r, c)!r}")
        if (r, c) in occupied:
            raise ValueError(f"position listed twice: {(r, c)!r}")
        occupied.add((r, c))

    blocker_cols: dict[int, list[int]] = defaultdict(list)
    blocker_rows: dict[int, list[int]] = defaultdict(list)
    for r, c in blockers:
        blocker_cols[r].append(c)
        blocker_rows[c].append(r)

    matches = []
    for r, c in sorted((r, c) for r, c in robots):
        left, right = _nearest_stops(blocker_cols.get(r, []), c, cols)
        top, bottom = _nearest_stops(blocker_rows.get(c, []), r, rows)
        if (left, top, bottom, right) == query:
            matches.append([r, c])
    return matches
