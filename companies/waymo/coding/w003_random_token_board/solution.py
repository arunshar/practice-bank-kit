"""w003: random board with four connected token regions.

A board is a list of rows. Each cell holds a token label from 1 to k.
Regions connect through up, down, left and right moves only.
"""

from __future__ import annotations

import random
from typing import Iterator, Optional, Sequence

Board = list[list[int]]


def random_board(
    rows: int,
    cols: int,
    rng: Optional[random.Random] = None,
    max_attempts: int = 50,
) -> Board:
    """Return a random rows x cols board of tokens 1 to 4.

    Each token fills exactly rows * cols / 4 cells, and its cells are connected.
    Raise ValueError when a dimension is not a positive integer or when
    rows * cols is not divisible by 4. rng supplies all randomness, and None
    means a freshly seeded generator. max_attempts has the same meaning as in
    random_board_with_quotas.
    """
    _check_dimensions(rows, cols)
    if rows * cols % 4 != 0:
        raise ValueError("rows * cols must be divisible by 4")
    return random_board_with_quotas(
        rows, cols, [rows * cols // 4] * 4, rng, max_attempts
    )


def random_board_with_quotas(
    rows: int,
    cols: int,
    quotas: Sequence[int],
    rng: Optional[random.Random] = None,
    max_attempts: int = 50,
) -> Board:
    """Return a random board where token t fills quotas[t - 1] connected cells.

    max_attempts limits the calls to try_build_board. A valid board must be
    returned for every legal input, even when all attempts fail or when
    max_attempts is 0. Raise ValueError for a bad dimension, for an empty list
    of quotas, for a quota that is not a positive integer, for quotas that do
    not sum to rows * cols, or for a max_attempts that is negative or is not an
    integer.
    """
    _check_dimensions(rows, cols)
    _check_quotas(quotas)
    if sum(quotas) != rows * cols:
        raise ValueError("quotas must sum to rows * cols")
    # type() refuses False and 0.0, which both compare equal to 0.
    if type(max_attempts) is not int or max_attempts < 0:
        raise ValueError("max_attempts must be zero or a positive integer")
    rng = rng or random.Random()
    for _ in range(max_attempts):
        board = try_build_board(rows, cols, quotas, rng)
        if board is not None:
            return board
    return _always_valid_board(rows, cols, quotas, rng)


def try_build_board(
    rows: int, cols: int, quotas: Sequence[int], rng: random.Random
) -> Optional[Board]:
    """Make one independent random attempt at a board with the given quotas.

    Return the finished board, or None when this attempt cannot be completed.
    Raise ValueError for the same bad dimensions and quotas as
    random_board_with_quotas.
    """
    _check_dimensions(rows, cols)
    _check_quotas(quotas)
    if sum(quotas) != rows * cols:
        raise ValueError("quotas must sum to rows * cols")
    return _grow(rows, cols, quotas, rng)


def random_board_free_sizes(
    rows: int,
    cols: int,
    token_count: int = 4,
    rng: Optional[random.Random] = None,
) -> Board:
    """Return a random board of connected regions whose sizes are not fixed.

    Every token from 1 to token_count fills at least one cell. Raise ValueError
    for a bad dimension, for a token_count that is not a positive integer, or
    when there are more tokens than cells.
    """
    _check_dimensions(rows, cols)
    if not _is_positive_int(token_count):
        raise ValueError("token_count must be a positive integer")
    if token_count > rows * cols:
        raise ValueError("there are more tokens than cells")
    # A quota that no token can exceed is the same as having no quota.
    no_limit = [rows * cols] * token_count
    board = _grow(rows, cols, no_limit, rng or random.Random())
    assert board is not None  # The grid is connected, so growth fills it.
    return board


def is_valid_board(board: Sequence[Sequence[int]], quotas: Sequence[int]) -> bool:
    """Return True when token t fills exactly quotas[t - 1] connected cells.

    Return False for an empty board, for rows of different lengths, and for any
    label outside 1 to len(quotas). Raise ValueError when quotas is empty or
    holds a value that is not a positive integer.
    """
    _check_quotas(quotas)
    if not board or not board[0]:
        return False
    rows, cols = len(board), len(board[0])
    if any(len(row) != cols for row in board):
        return False
    counts = [0] * (len(quotas) + 1)
    first_cell: dict[int, tuple[int, int]] = {}
    for r in range(rows):
        for c in range(cols):
            token = board[r][c]
            if not _is_positive_int(token) or token > len(quotas):
                return False
            counts[token] += 1
            first_cell.setdefault(token, (r, c))
    if counts[1:] != list(quotas):
        return False
    # One flood fill per token must reach every cell of that token.
    seen = [[False] * cols for _ in range(rows)]
    for token, (r, c) in first_cell.items():
        seen[r][c] = True
        stack = [(r, c)]
        reached = 0
        while stack:
            r, c = stack.pop()
            reached += 1
            for nr, nc in _neighbors(r, c, rows, cols):
                if not seen[nr][nc] and board[nr][nc] == token:
                    seen[nr][nc] = True
                    stack.append((nr, nc))
        if reached != counts[token]:
            return False
    return True


def attempt_success_rate(
    rows: int, cols: int, quotas: Sequence[int], trials: int, rng: random.Random
) -> float:
    """Return the fraction of trials calls to try_build_board that give a board.

    Raise ValueError when trials is not a positive integer.
    """
    if not _is_positive_int(trials):
        raise ValueError("trials must be a positive integer")
    wins = sum(
        try_build_board(rows, cols, quotas, rng) is not None for _ in range(trials)
    )
    return wins / trials


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _is_positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _check_dimensions(rows: int, cols: int) -> None:
    if not _is_positive_int(rows) or not _is_positive_int(cols):
        raise ValueError("rows and cols must be positive integers")


def _check_quotas(quotas: Sequence[int]) -> None:
    if len(quotas) == 0 or not all(_is_positive_int(q) for q in quotas):
        raise ValueError("quotas must be a non-empty list of positive integers")


def _neighbors(r: int, c: int, rows: int, cols: int) -> Iterator[tuple[int, int]]:
    if r > 0:
        yield r - 1, c
    if r + 1 < rows:
        yield r + 1, c
    if c > 0:
        yield r, c - 1
    if c + 1 < cols:
        yield r, c + 1


def _swap_pop(items: list, index: int):
    """Remove and return items[index] in O(1). The order of items may change."""
    items[index], items[-1] = items[-1], items[index]
    return items.pop()


def _grow(
    rows: int, cols: int, quotas: Sequence[int], rng: random.Random
) -> Optional[Board]:
    """Grow all regions together from random seeds. Return None when blocked.

    open_cells[t] holds the cells of token t that may still have a free
    neighbor. Each step claims one free cell, or drops one exhausted cell, or
    retires one token, so an attempt takes O(rows * cols + k) steps.
    """
    k = len(quotas)
    board = [[0] * cols for _ in range(rows)]
    seeds = rng.sample(range(rows * cols), k)
    open_cells: list[list[tuple[int, int]]] = [[] for _ in range(k + 1)]
    size = [0] * (k + 1)
    for token, index in enumerate(seeds, start=1):
        r, c = divmod(index, cols)
        board[r][c] = token
        open_cells[token].append((r, c))
        size[token] = 1
    free = rows * cols - k
    active = [t for t in range(1, k + 1) if size[t] < quotas[t - 1]]
    has_limit = sum(quotas) == rows * cols  # False only for free sizes.

    while free > 0:
        if not active:
            return None
        slot = rng.randrange(len(active))
        token = active[slot]
        cells = open_cells[token]
        if not cells:
            if has_limit:
                return None  # This token is below quota and walled off.
            _swap_pop(active, slot)
            continue
        pick = rng.randrange(len(cells))
        r, c = cells[pick]
        options = [
            (nr, nc) for nr, nc in _neighbors(r, c, rows, cols) if board[nr][nc] == 0
        ]
        if not options:
            _swap_pop(cells, pick)  # A claimed cell never becomes free again.
            continue
        nr, nc = rng.choice(options)
        board[nr][nc] = token
        cells.append((nr, nc))  # (r, c) stays, because it may have more options.
        size[token] += 1
        free -= 1
        if size[token] == quotas[token - 1]:
            _swap_pop(active, slot)
    return board


def _always_valid_board(
    rows: int, cols: int, quotas: Sequence[int], rng: random.Random
) -> Board:
    """Cut a row-by-row snake path into runs, then remix pairs of regions.

    The snake path visits every cell and consecutive cells touch, so each run is
    connected. Every remix step keeps the board valid, so this cannot fail.
    """
    k = len(quotas)
    order = list(range(1, k + 1))
    rng.shuffle(order)
    # Walk along the rows or along the columns at random for extra variety.
    if rng.random() < 0.5:
        path = [
            (r, c if r % 2 == 0 else cols - 1 - c)
            for r in range(rows)
            for c in range(cols)
        ]
    else:
        path = [
            (r if c % 2 == 0 else rows - 1 - r, c)
            for c in range(cols)
            for r in range(rows)
        ]
    board = [[0] * cols for _ in range(rows)]
    cells: list[list[tuple[int, int]]] = [[] for _ in range(k + 1)]
    start = 0
    for token in order:
        cells[token] = path[start : start + quotas[token - 1]]
        start += quotas[token - 1]
        for r, c in cells[token]:
            board[r][c] = token
    if k > 1:
        for _ in range(10 * k):
            _remix_pair(board, cells, quotas, rng)
    return board


def _remix_pair(
    board: Board,
    cells: list[list[tuple[int, int]]],
    quotas: Sequence[int],
    rng: random.Random,
) -> None:
    """Merge two touching regions and split them again along a random tree."""
    rows, cols = len(board), len(board[0])
    a = rng.randrange(1, len(cells))
    touching = sorted(
        {board[nr][nc] for r, c in cells[a] for nr, nc in _neighbors(r, c, rows, cols)}
        - {a}
    )
    b = rng.choice(touching)
    # Build a random spanning tree of the union, one frontier edge at a time. Random
    # picks give bushy trees. Newest-first picks give long, winding trees, which
    # have a cut of the right size far more often.
    newest_first = rng.random() < 0.5
    root = rng.choice(cells[a])
    parent: dict[tuple[int, int], Optional[tuple[int, int]]] = {}
    frontier: list[tuple[tuple[int, int], Optional[tuple[int, int]]]] = [(root, None)]
    while frontier:
        if newest_first:
            cell, source = frontier.pop()
        else:
            cell, source = _swap_pop(frontier, rng.randrange(len(frontier)))
        if cell in parent:
            continue
        parent[cell] = source
        nearby = list(_neighbors(cell[0], cell[1], rows, cols))
        rng.shuffle(nearby)
        for nr, nc in nearby:
            if board[nr][nc] in (a, b) and (nr, nc) not in parent:
                frontier.append(((nr, nc), cell))
    # A parent is inserted before its children, so reverse order sums subtrees.
    below = dict.fromkeys(parent, 1)
    for cell in reversed(list(parent)):
        source = parent[cell]
        if source is not None:
            below[source] += below[cell]
    # Cutting the edge above a cell splits the tree into two connected parts.
    cuts = [
        (cell, token)
        for cell in parent
        for token in (a, b)
        if parent[cell] is not None and below[cell] == quotas[token - 1]
    ]
    if not cuts:
        return  # This tree has no cut of the right size. Keep the old regions.
    cut_cell, inside = rng.choice(cuts)
    outside = b if inside == a else a
    label = {cut_cell: inside}
    for cell in parent:  # Parents come first, so labels flow down the tree.
        if cell != cut_cell:
            source = parent[cell]
            label[cell] = outside if source is None else label[source]
    cells[a] = [cell for cell in parent if label[cell] == a]
    cells[b] = [cell for cell in parent if label[cell] == b]
    for (r, c), token in label.items():
        board[r][c] = token
