"""u120: fewest knight moves from (0, 0) to a target on a board without edges."""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence

Square = tuple[int, int]

_MOVES: tuple[Square, ...] = (
    (1, 2), (2, 1), (2, -1), (1, -2),
    (-1, -2), (-2, -1), (-2, 1), (-1, 2),
)


def _as_square(square: Sequence[int]) -> Square:
    """Check that the argument is a pair of integers and return it as a tuple."""
    if not isinstance(square, (tuple, list)) or len(square) != 2:
        raise ValueError("a square must be a pair of integers")
    for part in square:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(part, bool) or not isinstance(part, int):
            raise ValueError("coordinates must be integers")
    return square[0], square[1]


def min_knight_moves(x: int, y: int) -> int:
    """Return the fewest knight moves from (0, 0) to (x, y).

    Raise ValueError when a coordinate is not an integer.
    """
    x, y = _as_square((x, y))
    # The board looks the same after a mirror image, so solve for x, y >= 0.
    target = (abs(x), abs(y))
    if target == (0, 0):
        return 0
    seen = {(0, 0)}
    queue = deque([(0, 0, 0)])
    while queue:
        row, col, moves = queue.popleft()
        for d_row, d_col in _MOVES:
            nxt = (row + d_row, col + d_col)
            # Some shortest route never goes below -1. With a bound of 0, the
            # target (1, 1) would wrongly take 4 moves.
            if nxt[0] < -1 or nxt[1] < -1 or nxt in seen:
                continue
            if nxt == target:
                return moves + 1
            seen.add(nxt)  # mark on entry, so a square is queued only once
            queue.append((nxt[0], nxt[1], moves + 1))
    raise AssertionError("a knight can reach every square of an open board")


def min_knight_moves_with_blocked(
    x: int, y: int, blocked: Iterable[Sequence[int]]
) -> int:
    """Return the fewest moves when the knight may not land on blocked squares.

    It may jump over them. Return -1 when no route exists, or when (0, 0) or
    (x, y) is blocked. Raise ValueError for a square that is not a pair of integers.
    """
    start, target = (0, 0), _as_square((x, y))
    walls = {_as_square(square) for square in blocked}
    if start in walls or target in walls:
        return -1
    if start == target:
        return 0
    # Grow one circle around each end. All squares within `done` moves in total
    # have been seen, and the two circles have not met yet.
    seen, other_seen = {start}, {target}
    frontier, other_frontier = [start], [target]
    done = 0
    while frontier and other_frontier:
        if len(frontier) > len(other_frontier):
            seen, other_seen = other_seen, seen
            frontier, other_frontier = other_frontier, frontier
        done += 1
        grown: list[Square] = []
        for row, col in frontier:
            for d_row, d_col in _MOVES:
                nxt = (row + d_row, col + d_col)
                if nxt in seen or nxt in walls:
                    continue
                if nxt in other_seen:
                    return done
                seen.add(nxt)
                grown.append(nxt)
        frontier = grown
    return -1  # one end is shut in, and its whole region has been seen


def min_knight_moves_huge(x: int, y: int) -> int:
    """Return the same value as min_knight_moves, for coordinates of any size.

    Raise ValueError when a coordinate is not an integer.
    """
    x, y = _as_square((x, y))
    long, short = sorted((abs(x), abs(y)), reverse=True)
    if (long, short) == (1, 0):
        return 3
    if (long, short) == (2, 2):
        return 4
    # One move covers at most 2 squares on an axis and 3 in total. Integer
    # ceilings keep the result exact for very large values.
    moves = max((long + 1) // 2, (long + short + 2) // 3)
    # Each move changes the color of the square, so the parity is forced.
    return moves + (moves - long - short) % 2


def shortest_knight_route(x: int, y: int) -> list[Square]:
    """Return the squares of one shortest route, from (0, 0) to (x, y) inclusive.

    Any shortest route is valid. Raise ValueError when a coordinate is not an integer.
    """
    x, y = _as_square((x, y))
    row, col = 0, 0
    route = [(row, col)]
    for left in range(min_knight_moves_huge(x, y) - 1, -1, -1):
        # Some move always brings the target one move closer.
        for d_row, d_col in _MOVES:
            if min_knight_moves_huge(x - row - d_row, y - col - d_col) == left:
                row, col = row + d_row, col + d_col
                break
        route.append((row, col))
    return route
