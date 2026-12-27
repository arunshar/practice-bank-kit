"""Moves of the game 2048 and a 64-bit code for its board."""

from __future__ import annotations

from collections.abc import Sequence

Board = list[list[int]]

DIRECTIONS = ("left", "right", "up", "down")

_SIZE = 4
_MAX_EXPONENT = 15          # 2**15 = 32768 is the largest tile that fits
_MASK64 = (1 << 64) - 1


# ---------------------------------------------------------------- validation

def _check_tile(value: object) -> None:
    # "type(...) is int" also rejects booleans, which are a subclass of int.
    if type(value) is not int:
        raise ValueError(f"a cell must be an integer, got {value!r}")
    if value != 0 and (value < 2 or value & (value - 1)):
        raise ValueError(f"a cell must be 0 or a power of two >= 2, got {value}")


def _check_board(board: Sequence[Sequence[int]]) -> None:
    if len(board) != _SIZE or any(len(row) != _SIZE for row in board):
        raise ValueError("the board must have 4 rows and 4 columns")
    for row in board:
        for value in row:
            _check_tile(value)


def _check_direction(direction: str) -> None:
    if direction not in DIRECTIONS:
        raise ValueError(f"unknown direction {direction!r}")


def _check_code(code: int) -> None:
    if type(code) is not int or not 0 <= code <= _MASK64:
        raise ValueError("a code must be an integer from 0 to 2**64 - 1")


# ------------------------------------------------------------ part 1: shift

def _slide(line: Sequence[int]) -> tuple[list[int], int]:
    """Shift a checked line toward index 0. Return the line and its points."""
    result: list[int] = []
    points = 0
    waiting = 0                     # last tile, if it may still merge, else 0
    for value in line:
        if value == 0:
            continue
        if value == waiting:
            result[-1] = 2 * value  # merge into the tile already placed
            points += 2 * value
            waiting = 0             # a merged tile may not merge again
        else:
            result.append(value)
            waiting = value
    result.extend([0] * (len(line) - len(result)))
    return result, points


def shift_line(line: Sequence[int]) -> list[int]:
    """Return the line after a shift toward index 0, with the same length.

    Raise ValueError when a cell is not 0 or a power of two that is >= 2.
    """
    for value in line:
        _check_tile(value)
    return _slide(line)[0]


def _transpose(board: Sequence[Sequence[int]]) -> Board:
    return [list(column) for column in zip(*board)]


def _mirror(board: Sequence[Sequence[int]]) -> Board:
    return [list(row[::-1]) for row in board]


def move(board: Sequence[Sequence[int]], direction: str) -> Board:
    """Return the new board after the move. The input stays unchanged.

    Raise ValueError for a bad board or an unknown direction.
    """
    return move_with_score(board, direction)[0]


def move_with_score(
    board: Sequence[Sequence[int]], direction: str
) -> tuple[Board, int]:
    """Return the board after the move and the points that the move scores.

    Each merge scores the value of the new tile. The input stays unchanged.
    Raise ValueError for a bad board or an unknown direction.
    """
    _check_board(board)
    _check_direction(direction)

    # Turn the board so that the wall is on the left, shift, and turn back.
    vertical = direction in ("up", "down")
    far_wall = direction in ("right", "down")
    lines = _transpose(board) if vertical else [list(row) for row in board]
    if far_wall:
        lines = _mirror(lines)

    points = 0
    for index, line in enumerate(lines):
        lines[index], gained = _slide(line)
        points += gained

    if far_wall:
        lines = _mirror(lines)
    return (_transpose(lines) if vertical else lines), points


def legal_moves(board: Sequence[Sequence[int]]) -> list[str]:
    """Return the directions that change the board, in DIRECTIONS order.

    Raise ValueError for a bad board.
    """
    _check_board(board)
    before = [list(row) for row in board]
    return [d for d in DIRECTIONS if move(board, d) != before]


# ------------------------------------------------------------- part 2: code
#
# Each cell becomes a 4-bit number: 0 for empty, k for the tile 2**k.
# The top left cell is in the highest 4 bits, so the 16 hexadecimal digits
# of the code read like the board, row by row.

def pack(board: Sequence[Sequence[int]]) -> int:
    """Return the integer from 0 to 2**64 - 1 that stands for the board.

    Raise ValueError for a bad board or a tile above 32768.
    """
    _check_board(board)
    code = 0
    for row in board:
        for value in row:
            exponent = value.bit_length() - 1 if value else 0
            if exponent > _MAX_EXPONENT:
                raise ValueError(f"tile {value} is above 32768")
            code = (code << 4) | exponent
    return code


def unpack(code: int) -> Board:
    """Return the board that the integer stands for.

    Raise ValueError when code is not an integer from 0 to 2**64 - 1.
    """
    _check_code(code)
    cells = []
    for shift in range(60, -4, -4):
        exponent = (code >> shift) & 0xF
        cells.append(1 << exponent if exponent else 0)
    return [cells[i:i + _SIZE] for i in range(0, _SIZE * _SIZE, _SIZE)]


# ----------------------------------------------- variant 3: move on the code

_OVERFLOW = -1                  # marks a row whose merge would make 65536
_left_table: list[int] = []     # filled on first use: 65536 entries
_right_table: list[int] = []


def _reverse_row(row: int) -> int:
    return (
        (row & 0x000F) << 12 | (row & 0x00F0) << 4
        | (row & 0x0F00) >> 4 | (row & 0xF000) >> 12
    )


def _build_tables() -> None:
    left = []
    for row in range(1 << 16):
        exponents = [(row >> shift) & 0xF for shift in (12, 8, 4, 0)]
        shifted, _ = _slide([1 << e if e else 0 for e in exponents])
        packed = 0
        for value in shifted:
            exponent = value.bit_length() - 1 if value else 0
            if exponent > _MAX_EXPONENT:
                packed = _OVERFLOW
                break
            packed = (packed << 4) | exponent
        left.append(packed)
    right = []
    for row in range(1 << 16):
        result = left[_reverse_row(row)]
        right.append(_OVERFLOW if result == _OVERFLOW else _reverse_row(result))
    # Store complete tables only, and the left one last, because move_code tests
    # it. An interrupted or repeated build then cannot leave a broken table.
    _right_table[:] = right
    _left_table[:] = left


def _transpose_code(code: int) -> int:
    """Swap rows and columns: first inside 2x2 blocks, then the blocks."""
    code = (
        (code & 0xF0F00F0FF0F00F0F)
        | (code & 0x0000F0F00000F0F0) << 12
        | (code & 0x0F0F00000F0F0000) >> 12
    )
    return (
        (code & 0xFF00FF0000FF00FF)
        | (code & 0x00FF00FF00000000) >> 24
        | (code & 0x00000000FF00FF00) << 24
    )


def move_code(code: int, direction: str) -> int:
    """Return the integer of the board after the move.

    The result equals pack(move(unpack(code), direction)).
    Raise ValueError for a bad code, an unknown direction, or a move that
    makes a tile above 32768.
    """
    _check_code(code)
    _check_direction(direction)
    if not _left_table:
        _build_tables()
    table = _left_table if direction in ("left", "up") else _right_table
    vertical = direction in ("up", "down")
    if vertical:
        code = _transpose_code(code)
    result = 0
    for shift in (48, 32, 16, 0):
        row = table[(code >> shift) & 0xFFFF]
        if row == _OVERFLOW:
            raise ValueError("the move makes a tile above 32768")
        result |= row << shift
    return _transpose_code(result) if vertical else result


# ------------------------------------------------- variant 4: signed storage

def to_signed64(code: int) -> int:
    """Return the signed 64-bit value that has the same 64 bits as code.

    Raise ValueError when code is not an integer from 0 to 2**64 - 1.
    """
    _check_code(code)
    return code - (1 << 64) if code >> 63 else code


def from_signed64(value: int) -> int:
    """Return the integer from 0 to 2**64 - 1 with the same bits as value.

    Raise ValueError when value is not an integer from -2**63 to 2**63 - 1.
    """
    if type(value) is not int or not -(1 << 63) <= value < (1 << 63):
        raise ValueError("a signed value must be from -2**63 to 2**63 - 1")
    return value & _MASK64


# ----------------------------------------- variant 5: one code per symmetry

def canonical_code(board: Sequence[Sequence[int]]) -> int:
    """Return one integer shared by all 8 rotations and reflections.

    The integer is the code of one of those 8 boards.
    Raise ValueError for a bad board or a tile above 32768.
    """
    _check_board(board)
    current = [list(row) for row in board]
    codes = []
    for _ in range(4):
        codes.append(pack(current))
        codes.append(pack(_mirror(current)))
        current = _mirror(_transpose(current))      # rotate by 90 degrees
    return min(codes)
