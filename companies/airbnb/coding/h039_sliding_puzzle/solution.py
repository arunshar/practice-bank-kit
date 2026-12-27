"""Sliding puzzle: fewest moves on a 2 by 3 board, plus four variants."""

from __future__ import annotations

import heapq
from collections import deque
from typing import Iterator, Optional, Sequence

Board = Sequence[Sequence[int]]

TARGET = ((1, 2, 3), (4, 5, 0))


def _read(board: Board) -> tuple[tuple[int, ...], int, int]:
    """Validate a board of any size. Return its cells row by row, rows, cols."""
    if not isinstance(board, (list, tuple)) or not all(
        isinstance(row, (list, tuple)) for row in board
    ):
        raise ValueError("the board must be a list of rows")
    rows = len(board)
    cols = len(board[0]) if rows else 0
    if rows == 0 or cols == 0:
        raise ValueError("the board needs at least one row and one column")
    if any(len(row) != cols for row in board):
        raise ValueError("every row must have the same length")
    cells = tuple(value for row in board for value in row)
    # type() is used because True and 1.0 would otherwise pass as the tile 1.
    if any(type(value) is not int for value in cells):
        raise ValueError("every cell must be an integer")
    if sorted(cells) != list(range(rows * cols)):
        raise ValueError("the board must hold each number from 0 up exactly once")
    return cells, rows, cols


def _read_2_by_3(board: Board) -> tuple[int, ...]:
    cells, rows, cols = _read(board)
    if (rows, cols) != (2, 3):
        raise ValueError("the board must have two rows and three columns")
    return cells


def _neighbors(rows: int, cols: int) -> list[list[int]]:
    """For each flat index, list the flat indices that share an edge with it."""
    result = []
    for index in range(rows * cols):
        row, col = divmod(index, cols)
        near = []
        if row > 0:
            near.append(index - cols)
        if col > 0:
            near.append(index - 1)
        if col < cols - 1:
            near.append(index + 1)
        if row < rows - 1:
            near.append(index + cols)
        result.append(near)
    return result


_TARGET_CELLS = tuple(value for row in TARGET for value in row)
_NEAR_2_BY_3 = _neighbors(2, 3)


def _next_states(state: tuple[int, ...]) -> Iterator[tuple[int, tuple[int, ...]]]:
    """Yield (moved tile, new state) for each legal move on a 2 by 3 board."""
    empty = state.index(0)
    for other in _NEAR_2_BY_3[empty]:
        cells = list(state)
        cells[empty], cells[other] = cells[other], cells[empty]
        yield state[other], tuple(cells)


def min_moves(board: Board) -> int:
    """Return the fewest moves from a 2 by 3 board to the goal, or -1.

    Raise ValueError when the board is not 2 by 3 or does not hold each number
    from 0 to 5 exactly once. The input board is not changed.
    """
    start = _read_2_by_3(board)
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        state, moves = queue.popleft()
        if state == _TARGET_CELLS:
            return moves
        for _, following in _next_states(state):
            if following not in seen:
                seen.add(following)  # Mark on entry, so no state is queued twice.
                queue.append((following, moves + 1))
    return -1


def parse_board(text: str) -> list[list[int]]:
    """Return the 2 by 3 board written as two lines of three integers.

    Lines that hold only whitespace are ignored. Raise ValueError for any other
    shape, for a token that is not one of the digits 0 to 5, or for a repeat.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    # A direct comparison rejects "+1", "01" and digits from other scripts.
    if any(token not in ("0", "1", "2", "3", "4", "5") for line in lines for token in line):
        raise ValueError("every token must be a digit from 0 to 5")
    board = [[int(token) for token in line] for line in lines]
    _read_2_by_3(board)
    return board


def shortest_tile_moves(board: Board) -> Optional[list[int]]:
    """Return the tiles to slide, in order, for one shortest solution.

    Return an empty list for a solved 2 by 3 board and None when TARGET cannot
    be reached. Any shortest solution is accepted. Raise ValueError as
    min_moves does.
    """
    start = _read_2_by_3(board)
    # Each state remembers the state before it and the tile that moved.
    came_from: dict[tuple[int, ...], Optional[tuple[tuple[int, ...], int]]] = {start: None}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        if state == _TARGET_CELLS:
            tiles = []
            step = came_from[state]
            while step is not None:
                previous, tile = step
                tiles.append(tile)
                step = came_from[previous]
            return tiles[::-1]
        for tile, following in _next_states(state):
            if following not in came_from:
                came_from[following] = (state, tile)
                queue.append(following)
    return None


def all_min_moves() -> dict[tuple[int, ...], int]:
    """Return the fewest moves to the goal for every 2 by 3 board that can reach it.

    Each key is the six numbers of a board, read row by row. Boards that cannot
    reach TARGET are left out.
    """
    # Moves can be undone, so distances from the target equal distances to it.
    moves = {_TARGET_CELLS: 0}
    queue = deque([_TARGET_CELLS])
    while queue:
        state = queue.popleft()
        for _, following in _next_states(state):
            if following not in moves:
                moves[following] = moves[state] + 1
                queue.append(following)
    return moves


def is_solvable(board: Board) -> bool:
    """Return whether a board of any size can reach its solved order.

    The solved order is 1, 2, 3 and so on, row by row, with 0 in the last cell.
    Raise ValueError when the board is empty or ragged, or when it does not hold
    each number from 0 to rows * cols - 1 exactly once.
    """
    cells, rows, cols = _read(board)
    tiles = [value for value in cells if value != 0]
    if rows == 1 or cols == 1:
        # Tiles on a line can never pass each other.
        return tiles == sorted(tiles)
    inversions = sum(
        tiles[i] > tiles[j] for i in range(len(tiles)) for j in range(i + 1, len(tiles))
    )
    if cols % 2 == 1:
        return inversions % 2 == 0
    rows_below_empty = rows - 1 - cells.index(0) // cols
    return (inversions + rows_below_empty) % 2 == 0


def min_moves_any_size(board: Board) -> int:
    """Return the fewest moves to the solved order for a board of any size, or -1.

    The solved order and the ValueError rules are the same as in is_solvable.
    """
    start, rows, cols = _read(board)
    if not is_solvable(board):
        return -1
    size = rows * cols
    goal = tuple(range(1, size)) + (0,)
    near = _neighbors(rows, cols)

    def steps_home(tile: int, index: int) -> int:
        """Grid distance from an index to the home cell of a tile."""
        row, col = divmod(index, cols)
        home_row, home_col = divmod(tile - 1, cols)
        return abs(row - home_row) + abs(col - home_col)

    estimate = sum(steps_home(tile, i) for i, tile in enumerate(start) if tile != 0)
    best = {start: 0}
    # Entries are (moves + estimate, estimate, state). The smaller estimate wins ties.
    heap = [(estimate, estimate, start)]
    while heap:
        total, estimate, state = heapq.heappop(heap)
        moves = total - estimate
        if state == goal:
            return moves
        if moves > best[state]:
            continue  # A shorter route to this state was already found.
        empty = state.index(0)
        for other in near[empty]:
            tile = state[other]
            cells = list(state)
            cells[empty], cells[other] = tile, 0
            following = tuple(cells)
            if moves + 1 < best.get(following, moves + 2):
                best[following] = moves + 1
                # Only one tile moved, so only its distance changes.
                new_estimate = estimate - steps_home(tile, other) + steps_home(tile, empty)
                heapq.heappush(heap, (moves + 1 + new_estimate, new_estimate, following))
    raise AssertionError("a solvable board must reach the goal")


if __name__ == "__main__":
    import sys

    print(min_moves(parse_board(sys.stdin.read())))
