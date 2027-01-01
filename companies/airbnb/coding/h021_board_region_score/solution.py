"""Reference solution for h021: board score from connected areas and crowns."""
from __future__ import annotations

import string
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

Region = Tuple[str, int, int, int]  # (area type, cells, crowns, score)
Placement = Tuple[int, int, str]  # (row, column, tile)

_SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
_SIDES_AND_CORNERS = _SIDES + ((-1, -1), (-1, 1), (1, -1), (1, 1))
_DIGITS = "0123456789"  # str.isdigit would also accept other Unicode digits
# Characters that end a row of a written board, and characters that only separate tiles.
_LAYOUT = {ord(char): "\n" for char in "\r;]"} | {ord(char): " " for char in "\t,[\"'"}


def _parse_tile(tile: str) -> Tuple[str, int]:
    """Split a tile such as "G2" into ("G", 2)."""
    if not isinstance(tile, str) or len(tile) != 2 or tile[1] not in _DIGITS:
        raise ValueError("a tile must be one type character and one digit 0 to 9")
    return tile[0], int(tile[1])


def _parse_board(board: Sequence[Sequence[str]]) -> List[List[Tuple[str, int]]]:
    """Validate the whole board and return a parsed copy."""
    parsed = [[_parse_tile(tile) for tile in row] for row in board]
    if any(len(row) != len(parsed[0]) for row in parsed):
        raise ValueError("every row must have the same length")
    return parsed


def _regions(
    board: Sequence[Sequence[str]], steps: Sequence[Tuple[int, int]]
) -> Iterator[Region]:
    """Yield each region once, by first cell in row-major order."""
    tiles = _parse_board(board)
    rows = len(tiles)
    cols = len(tiles[0]) if tiles else 0
    seen = [bytearray(cols) for _ in range(rows)]
    for start_row in range(rows):
        for start_col in range(cols):
            if seen[start_row][start_col]:
                continue
            area_type = tiles[start_row][start_col][0]
            crowns = 0
            # The list is both the region and the work queue. A cell is marked
            # when it is added, so it is added exactly once.
            seen[start_row][start_col] = 1
            cells = [(start_row, start_col)]
            for row, col in cells:
                crowns += tiles[row][col][1]
                for d_row, d_col in steps:
                    r, c = row + d_row, col + d_col
                    if (
                        0 <= r < rows
                        and 0 <= c < cols
                        and not seen[r][c]
                        and tiles[r][c][0] == area_type
                    ):
                        seen[r][c] = 1
                        cells.append((r, c))
            yield area_type, len(cells), crowns, len(cells) * crowns


def board_score(board: Sequence[Sequence[str]]) -> int:
    """Return the sum over all regions of cells times crowns.

    A tile is one type character and one digit from 0 to 9. Cells of the same
    type are connected when they share a side. Return 0 for a board without
    cells. Raise ValueError for a bad tile or for rows of different lengths.
    Do not change the board.
    """
    return sum(score for _, _, _, score in _regions(board, _SIDES))


def region_report(board: Sequence[Sequence[str]]) -> List[Region]:
    """Return (area_type, cells, crowns, score) for every region.

    Order the regions by their first cell, reading row by row from the top left.
    The input rules are the same as for board_score.
    """
    return list(_regions(board, _SIDES))


def board_score_eight_way(board: Sequence[Sequence[str]]) -> int:
    """Return the board score when a shared corner also connects cells.

    The input rules are the same as for board_score.
    """
    return sum(score for _, _, _, score in _regions(board, _SIDES_AND_CORNERS))


def parse_board(text: str) -> List[List[str]]:
    """Return the rows of tiles that are written in text.

    A line break, a semicolon and a closing bracket end a row, and an empty row
    is skipped. Spaces, tabs, commas, quotes and opening brackets separate
    tiles, and tiles may also be written with nothing between them. A tile is
    one letter A to Z or a to z and one digit 0 to 9. Raise ValueError when text
    is not a string, holds anything else, or has rows of different lengths.
    """
    if not isinstance(text, str):
        raise ValueError("the board must be given as text")
    board: List[List[str]] = []
    for line in text.translate(_LAYOUT).split("\n"):
        row: List[str] = []
        for token in line.split(" "):
            for start in range(0, len(token), 2):
                tile = token[start : start + 2]
                if (
                    len(tile) != 2
                    or tile[0] not in string.ascii_letters
                    or tile[1] not in _DIGITS
                ):
                    raise ValueError(f"row {len(board) + 1}: cannot read {token!r}")
                row.append(tile)
        if not row:
            continue
        if board and len(row) != len(board[0]):
            raise ValueError(
                f"row {len(board) + 1} has {len(row)} tiles, expected {len(board[0])}"
            )
        board.append(row)
    return board


class _Groups:
    """Union-find that keeps cells, crowns and the running total of all scores."""

    def __init__(self, total: int = 0) -> None:
        self.parent: List[int] = []
        self.cells: List[int] = []
        self.crowns: List[int] = []
        self.total = total

    def add(self, cells: int, crowns: int) -> int:
        """Add a group without touching the total, and return its id."""
        self.parent.append(len(self.parent))
        self.cells.append(cells)
        self.crowns.append(crowns)
        return len(self.parent) - 1

    def add_tile(self, crowns: int) -> int:
        """Add a region of one cell, which scores 1 * crowns."""
        self.total += crowns
        return self.add(1, crowns)

    def find(self, node: int) -> int:
        while self.parent[node] != node:
            self.parent[node] = self.parent[self.parent[node]]  # path halving
            node = self.parent[node]
        return node

    def union(self, a: int, b: int) -> None:
        a, b = self.find(a), self.find(b)
        if a == b:
            return
        if self.cells[a] < self.cells[b]:
            a, b = b, a
        # (n1 + n2)(k1 + k2) - n1*k1 - n2*k2 = n1*k2 + n2*k1
        self.total += self.cells[a] * self.crowns[b] + self.cells[b] * self.crowns[a]
        self.parent[b] = a
        self.cells[a] += self.cells[b]
        self.crowns[a] += self.crowns[b]


def board_score_from_rows(rows: Iterable[Sequence[str]]) -> int:
    """Return the board score of a board whose rows arrive in order.

    The iterable can be read only once, and the full board must not be stored.
    Raise ValueError on reaching a bad tile or a row of a different length.
    Return 0 when there are no rows.
    """
    width: Optional[int] = None
    above_types: List[str] = []
    above_ids: List[int] = []
    groups = _Groups()
    for row in rows:
        tiles = [_parse_tile(tile) for tile in row]
        if width is None:
            width = len(tiles)
        elif len(tiles) != width:
            raise ValueError("every row must have the same length")

        types = [area_type for area_type, _ in tiles]
        ids: List[int] = []
        for col, (area_type, crowns) in enumerate(tiles):
            group = groups.add_tile(crowns)
            ids.append(group)
            if above_types and above_types[col] == area_type:
                groups.union(group, above_ids[col])
            if col > 0 and types[col - 1] == area_type:
                groups.union(group, ids[col - 1])

        # Keep only the groups that reach this row, and renumber them from 0.
        # No later cell can touch the others, and the total already has them.
        kept = _Groups(groups.total)
        new_id: Dict[int, int] = {}
        for col, group in enumerate(ids):
            root = groups.find(group)
            if root not in new_id:
                new_id[root] = kept.add(groups.cells[root], groups.crowns[root])
            ids[col] = new_id[root]
        groups, above_types, above_ids = kept, types, ids
    return groups.total


def scores_after_placements(
    rows: int, cols: int, placements: Iterable[Placement]
) -> List[int]:
    """Return the board score after each tile is placed on an empty board.

    Each placement is (row, col, tile). Empty cells score nothing. Raise
    ValueError for a negative board size, a position outside the board, a cell
    that is already filled, or a bad tile.
    """
    if rows < 0 or cols < 0:
        raise ValueError("the board size must not be negative")
    placed: Dict[Tuple[int, int], Tuple[str, int]] = {}  # cell -> (type, group)
    groups = _Groups()
    scores: List[int] = []
    for row, col, tile in placements:
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError("position is outside the board")
        if (row, col) in placed:
            raise ValueError("cell is already filled")
        area_type, crowns = _parse_tile(tile)
        group = groups.add_tile(crowns)
        placed[(row, col)] = (area_type, group)
        for d_row, d_col in _SIDES:
            neighbor = placed.get((row + d_row, col + d_col))
            if neighbor is not None and neighbor[0] == area_type:
                groups.union(group, neighbor[1])
        scores.append(groups.total)
    return scores
