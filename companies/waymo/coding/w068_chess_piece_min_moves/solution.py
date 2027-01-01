"""w068: Fewest moves for a chess piece on a fixed board."""

from __future__ import annotations

import re
import sys
from collections import deque
from collections.abc import Callable, Iterable

Square = tuple[int, int]

_STRAIGHT = ((1, 0), (-1, 0), (0, 1), (0, -1))
_DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))
_LEAPS = ((1, 2), (1, -2), (-1, 2), (-1, -2), (2, 1), (2, -1), (-2, 1), (-2, -1))

# For each piece: its steps, and whether it may repeat a step within one move.
_PIECES = {
    "knight": (_LEAPS, False),
    "king": (_STRAIGHT + _DIAGONAL, False),
    "rook": (_STRAIGHT, True),
    "bishop": (_DIAGONAL, True),
    "queen": (_STRAIGHT + _DIAGONAL, True),
}


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _as_square(square: object) -> Square:
    if not (isinstance(square, (tuple, list)) and len(square) == 2 and all(map(_is_int, square))):
        raise ValueError(f"a square must be a pair of integers, got {square!r}")
    return square[0], square[1]


def _check_piece(piece: str) -> None:
    if not isinstance(piece, str) or piece not in _PIECES:
        raise ValueError(f"unknown piece {piece!r}")


def _explore(
    start: Square, goal: Square, piece: str, is_open: Callable[[int, int], bool]
) -> dict[Square, tuple[int, Square | None]]:
    """Breadth-first search until the goal is met.

    Each square that was met maps to its number of moves and the square before it.
    """
    steps, slides = _PIECES[piece]
    found: dict[Square, tuple[int, Square | None]] = {start: (0, None)}
    queue = deque([start])
    while queue and goal not in found:
        square = queue.popleft()
        moves = found[square][0]
        for d_row, d_col in steps:
            row, col = square[0] + d_row, square[1] + d_col
            while is_open(row, col):
                if (row, col) not in found:
                    found[row, col] = (moves + 1, square)
                    queue.append((row, col))
                elif found[row, col][0] <= moves:
                    break  # that square covers the rest of this line at least as well
                if not slides:
                    break
                row, col = row + d_row, col + d_col
    return found


def _search_board(
    rows: int, cols: int, source: object, target: object, piece: str, blocked: Iterable[object] = ()
) -> tuple[Square, dict[Square, tuple[int, Square | None]]]:
    """Check the input. Return the target and what the search found."""
    if not (_is_int(rows) and _is_int(cols) and rows >= 1 and cols >= 1):
        raise ValueError("rows and cols must be integers of at least 1")
    _check_piece(piece)
    start, goal = _as_square(source), _as_square(target)
    closed = {_as_square(square) for square in blocked}
    for row, col in (start, goal, *closed):
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"square {(row, col)} is off the board")
    if start in closed or goal in closed:
        return goal, {}

    def is_open(row: int, col: int) -> bool:
        return 0 <= row < rows and 0 <= col < cols and (row, col) not in closed

    return goal, _explore(start, goal, piece, is_open)


def min_moves(rows: int, cols: int, source: Square, target: Square, piece: str = "knight") -> int:
    """Return the fewest moves from source to target, or -1 when no moves lead there.

    Raise ValueError for a bad size, an unknown piece or a square off the board.
    """
    goal, found = _search_board(rows, cols, source, target, piece)
    return found[goal][0] if goal in found else -1


def min_moves_blocked(
    rows: int,
    cols: int,
    source: Square,
    target: Square,
    blocked: Iterable[Square],
    piece: str = "knight",
) -> int:
    """Variant 1: Return the fewest moves when the piece may not enter blocked squares, or -1.

    A knight jumps over blocked squares. Every other piece stops in front of them.
    """
    goal, found = _search_board(rows, cols, source, target, piece, blocked)
    return found[goal][0] if goal in found else -1


def shortest_route(
    rows: int, cols: int, source: Square, target: Square, piece: str = "knight"
) -> list[Square] | None:
    """Variant 2: Return the squares of one route with the fewest moves, or None."""
    goal, found = _search_board(rows, cols, source, target, piece)
    if goal not in found:
        return None
    route: list[Square] = []
    square: Square | None = goal
    while square is not None:
        route.append(square)
        square = found[square][1]
    route.reverse()
    return route


def min_moves_unbounded(source: Square, target: Square, piece: str = "knight") -> int:
    """Variant 3: Return the fewest moves on a board without edges, or -1.

    Coordinates may be negative and very large.
    """
    _check_piece(piece)
    (r1, c1), (r2, c2) = _as_square(source), _as_square(target)
    short, long = sorted((abs(r1 - r2), abs(c1 - c2)))
    if long == 0:
        return 0
    if piece == "king":
        return long
    if piece == "knight":
        if (short, long) == (0, 1):
            return 3
        if (short, long) == (2, 2):
            return 4
        # One move covers at most 2 squares on one axis and 3 in total.
        least = max((long + 1) // 2, (short + long + 2) // 3)
        # Each move changes the color of the square, so the parity is fixed.
        return least + (least + short + long) % 2
    if piece == "bishop" and (short + long) % 2:
        return -1
    one_move = (piece != "bishop" and short == 0) or (piece != "rook" and short == long)
    return 1 if one_move else 2


def min_knight_moves_by_search(source: Square, target: Square) -> int:
    """Variant 4: Return the fewest knight moves on a board without edges, without a formula."""
    start, goal = _as_square(source), _as_square(target)
    margin = 2  # solution.md explains why a shortest route fits in this box
    (low_r, high_r), (low_c, high_c) = (sorted(pair) for pair in zip(start, goal))

    def is_open(row: int, col: int) -> bool:
        return (
            low_r - margin <= row <= high_r + margin and low_c - margin <= col <= high_c + margin
        )

    return _explore(start, goal, "knight", is_open)[goal][0]


def solve(text: str) -> str:
    """Return the answer for one case in text form, as question.md describes it."""
    lines = [line.split() for line in text.splitlines() if line.strip()]

    def numbers(words: list[str], count: int) -> list[int]:
        if len(words) != count or not all(re.fullmatch(r"-?[0-9]+", word) for word in words):
            raise ValueError(f"expected {count} integers, got {words}")
        return [int(word) for word in words]

    if len(lines) < 2 or len(lines[0]) != 3:
        raise ValueError("expected a line 'rows cols piece' and a line with two squares")
    rows, cols = numbers(lines[0][:2], 2)
    r1, c1, r2, c2 = numbers(lines[1], 4)
    blocked = [(r, c) for r, c in (numbers(line, 2) for line in lines[2:])]
    return str(min_moves_blocked(rows, cols, (r1, c1), (r2, c2), blocked, lines[0][2]))


def main() -> None:
    """Read one case from standard input and print the answer."""
    print(solve(sys.stdin.read()))


if __name__ == "__main__":
    main()
