"""Random token boards with connected regions.

Regions are grown together from random seed cells. When the attempt budget runs
out, a snake path is cut into runs and then mixed, so a board is always returned.
"""

from __future__ import annotations

import random
from typing import Iterator, Optional, Sequence

Board = list[list[int]]
Cell = tuple[int, int]


def random_board(
    rows: int,
    cols: int,
    rng: Optional[random.Random] = None,
    max_attempts: int = 50,
) -> Board:
    """Return a random board on which tokens 1 to 4 fill equal connected regions."""
    _validate_dimensions(rows, cols)
    quota, remainder = divmod(rows * cols, 4)
    if remainder:
        raise ValueError("rows * cols must be divisible by 4")
    return random_board_with_quotas(rows, cols, [quota] * 4, rng, max_attempts)


def random_board_with_quotas(
    rows: int,
    cols: int,
    quotas: Sequence[int],
    rng: Optional[random.Random] = None,
    max_attempts: int = 50,
) -> Board:
    """Return a random board where token t fills quotas[t - 1] connected cells.

    Random growth is tried up to max_attempts times. After that, the board comes
    from a construction that works for every legal size.
    """
    _validate_request(rows, cols, quotas)
    if type(max_attempts) is not int or max_attempts < 0:
        raise ValueError("max_attempts must be a non-negative integer")
    if rng is None:
        rng = random.Random()

    attempts = 0
    while True:
        board = try_build_board(rows, cols, quotas, rng)
        if board is not None:
            return board
        attempts += 1
        if attempts >= max_attempts:
            break
    return _build_from_path(rows, cols, quotas, rng)


def try_build_board(
    rows: int, cols: int, quotas: Sequence[int], rng: random.Random
) -> Optional[Board]:
    """Make one random growth attempt. Return None when a region is walled off."""
    _validate_request(rows, cols, quotas)
    return _grow_regions(rows, cols, len(quotas), quotas, rng)


def random_board_free_sizes(
    rows: int,
    cols: int,
    token_count: int = 4,
    rng: Optional[random.Random] = None,
) -> Board:
    """Return a random board of connected, non-empty regions of any sizes."""
    _validate_dimensions(rows, cols)
    if not _is_positive_int(token_count):
        raise ValueError("token_count must be a positive integer")
    if token_count > rows * cols:
        raise ValueError("token_count must not exceed the number of cells")
    if rng is None:
        rng = random.Random()
    board = _grow_regions(rows, cols, token_count, None, rng)
    assert board is not None
    return board


def is_valid_board(board: Sequence[Sequence[int]], quotas: Sequence[int]) -> bool:
    """Return True when every token t fills quotas[t - 1] connected cells."""
    _validate_quotas(quotas)
    if not board or not board[0]:
        return False
    rows, cols = len(board), len(board[0])
    if any(len(row) != cols for row in board):
        return False

    regions: dict[int, set[Cell]] = {t: set() for t in range(1, len(quotas) + 1)}
    for r, row in enumerate(board):
        for c, token in enumerate(row):
            if not _is_positive_int(token) or token > len(quotas):
                return False
            regions[token].add((r, c))

    for token, region in regions.items():
        if len(region) != quotas[token - 1]:
            return False
        start = next(iter(region))
        reached = {start}
        stack = [start]
        while stack:
            r, c = stack.pop()
            for cell in _neighbors(r, c, rows, cols):
                if cell in region and cell not in reached:
                    reached.add(cell)
                    stack.append(cell)
        if len(reached) != len(region):
            return False
    return True


def attempt_success_rate(
    rows: int, cols: int, quotas: Sequence[int], trials: int, rng: random.Random
) -> float:
    """Return the fraction of independent growth attempts that finish."""
    if not _is_positive_int(trials):
        raise ValueError("trials must be a positive integer")
    successes = 0
    for _ in range(trials):
        if try_build_board(rows, cols, quotas, rng) is not None:
            successes += 1
    return successes / trials


def _is_positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _validate_dimensions(rows: int, cols: int) -> None:
    if not _is_positive_int(rows) or not _is_positive_int(cols):
        raise ValueError("rows and cols must be positive integers")


def _validate_quotas(quotas: Sequence[int]) -> None:
    if not quotas or not all(_is_positive_int(q) for q in quotas):
        raise ValueError("quotas must be a non-empty list of positive integers")


def _validate_request(rows: int, cols: int, quotas: Sequence[int]) -> None:
    _validate_dimensions(rows, cols)
    _validate_quotas(quotas)
    if sum(quotas) != rows * cols:
        raise ValueError("quotas must sum to rows * cols")


def _neighbors(r: int, c: int, rows: int, cols: int) -> Iterator[Cell]:
    for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
        if 0 <= nr < rows and 0 <= nc < cols:
            yield nr, nc


def _pop_random(items: list, rng: random.Random):
    """Remove and return a random item in O(1) by swapping it with the last one."""
    index = rng.randrange(len(items))
    items[index], items[-1] = items[-1], items[index]
    return items.pop()


def _grow_regions(
    rows: int,
    cols: int,
    token_count: int,
    quotas: Optional[Sequence[int]],
    rng: random.Random,
) -> Optional[Board]:
    """Grow one region per token from random seeds. quotas=None means no limits."""
    board = [[0] * cols for _ in range(rows)]
    open_cells: dict[int, list[Cell]] = {}
    seeds = rng.sample(range(rows * cols), token_count)
    for token, index in enumerate(seeds, start=1):
        r, c = divmod(index, cols)
        board[r][c] = token
        open_cells[token] = [(r, c)]

    sizes = [1] * (token_count + 1)
    active = [
        t for t in range(1, token_count + 1) if quotas is None or quotas[t - 1] > 1
    ]
    unclaimed = rows * cols - token_count
    while unclaimed:
        token = _pop_random(active, rng)
        cells = open_cells[token]
        if not cells:
            if quotas is not None:
                return None
            continue
        cell = _pop_random(cells, rng)
        free = [
            (nr, nc) for nr, nc in _neighbors(*cell, rows, cols) if board[nr][nc] == 0
        ]
        if free:
            nr, nc = rng.choice(free)
            board[nr][nc] = token
            cells += [cell, (nr, nc)]
            sizes[token] += 1
            unclaimed -= 1
        if quotas is None or sizes[token] < quotas[token - 1]:
            active.append(token)
    return board


def _build_from_path(
    rows: int, cols: int, quotas: Sequence[int], rng: random.Random
) -> Board:
    """Cut a path through the whole board into runs, then mix pairs of regions."""
    if rng.random() < 0.5:
        path = [
            (r, c if r % 2 == 0 else cols - 1 - c)
            for r in range(rows)
            for c in range(cols)
        ]
    else:
        path = [(r, c) for c in range(cols) for r in range(rows)]

    tokens = list(range(1, len(quotas) + 1))
    rng.shuffle(tokens)
    board = [[0] * cols for _ in range(rows)]
    start = 0
    for token in tokens:
        end = start + quotas[token - 1]
        for r, c in path[start:end]:
            board[r][c] = token
        start = end

    if len(quotas) > 1:
        for _ in range(10 * len(quotas)):
            _mix_pair(board, quotas, rng)
    return board


def _mix_pair(board: Board, quotas: Sequence[int], rng: random.Random) -> None:
    """Merge two touching regions and split them along a random spanning tree."""
    rows, cols = len(board), len(board[0])
    r, c = rng.randrange(rows), rng.randrange(cols)
    first = board[r][c]
    region = [(i, j) for i in range(rows) for j in range(cols) if board[i][j] == first]
    touching = {board[i][j] for cell in region for i, j in _neighbors(*cell, rows, cols)}
    second = rng.choice(sorted(touching - {first}))

    parent: dict[Cell, Optional[Cell]] = {}
    frontier: list[tuple[Cell, Optional[Cell]]] = [((r, c), None)]
    depth_first = rng.random() < 0.5
    while frontier:
        cell, source = frontier.pop() if depth_first else _pop_random(frontier, rng)
        if cell in parent:
            continue
        parent[cell] = source
        nearby = [
            (i, j)
            for i, j in _neighbors(*cell, rows, cols)
            if board[i][j] in (first, second) and (i, j) not in parent
        ]
        rng.shuffle(nearby)
        frontier.extend((step, cell) for step in nearby)

    subtree = dict.fromkeys(parent, 1)
    for cell in reversed(list(parent)):
        source = parent[cell]
        if source is not None:
            subtree[source] += subtree[cell]

    targets = (quotas[first - 1], quotas[second - 1])
    cuts = [
        cell
        for cell, source in parent.items()
        if source is not None and subtree[cell] in targets
    ]
    if not cuts:
        return
    cut = rng.choice(cuts)
    inside, outside = rng.sample((first, second), 2)
    labels: dict[Cell, int] = {}
    for cell, source in parent.items():
        if cell == cut:
            labels[cell] = inside
        else:
            labels[cell] = outside if source is None else labels[source]
    for (i, j), token in labels.items():
        board[i][j] = token
