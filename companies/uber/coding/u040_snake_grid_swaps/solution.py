"""u040: sort a numbered grid into snake order with adjacent swaps.

A swap is a pair of values. The two values must sit in cells that share an edge
at the moment of the swap. No function here changes its input.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Sequence

Grid = Sequence[Sequence[int]]
Swap = tuple[int, int]

MAX_EXACT_SIZE = 3  # Largest side length that min_swap_count accepts.


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _check_rectangle(grid: Sequence[Sequence[Hashable]]) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError when the shape is wrong."""
    if not isinstance(grid, (list, tuple)) or not grid:
        raise ValueError("the grid must be a non-empty list of rows")
    if any(not isinstance(row, (list, tuple)) for row in grid):
        raise ValueError("every row must be a list or a tuple")
    width = len(grid[0])
    if width == 0 or any(len(row) != width for row in grid):
        raise ValueError("rows must be non-empty and have the same length")
    return len(grid), width


def _check_numbered_grid(grid: Grid) -> int:
    """Return n for a valid n by n grid of 1..n*n, or raise ValueError."""
    rows, columns = _check_rectangle(grid)
    if rows != columns:
        raise ValueError("the grid must be square")
    seen = [False] * (rows * rows + 1)
    for row in grid:
        for value in row:
            # type() rejects True, which would otherwise pass as the number 1.
            if type(value) is not int or not 1 <= value <= rows * rows:
                raise ValueError(f"value out of range: {value!r}")
            if seen[value]:
                raise ValueError(f"value appears twice: {value}")
            seen[value] = True
    return rows


def _snake_layout(n: int) -> list[list[int]]:
    """Return the n by n snake layout of 1..n*n for n >= 1.

    Even rows increase from left to right and odd rows from right to left.
    """
    layout = []
    for r in range(n):
        row = list(range(r * n + 1, (r + 1) * n + 1))
        layout.append(row if r % 2 == 0 else row[::-1])
    return layout


# ---------------------------------------------------------------------------
# Base problem and its text form
# ---------------------------------------------------------------------------

def snake_order_swaps(grid: Grid) -> list[Swap]:
    """Return adjacent swaps that bring the grid into snake order.

    The grid is n by n and holds each of 1..n*n once. Raise ValueError
    otherwise. The list does not have to be the shortest one.
    """
    return swaps_to_target(grid, _snake_layout(_check_numbered_grid(grid)))


def _parse_number(token: str) -> int:
    """Parse a number written with the ASCII digits only."""
    if any(ch not in "0123456789" for ch in token):
        raise ValueError(f"not a number: {token!r}")
    return int(token)


def snake_order_swaps_from_text(text: str) -> str:
    """Solve the text form of the problem.

    The input holds n and then n*n values, separated by whitespace. The output
    holds the number of swaps, and then one "a b" line for each swap. Raise
    ValueError when the input is malformed.
    """
    numbers = [_parse_number(token) for token in text.split()]
    if not numbers or numbers[0] < 1:
        raise ValueError("the first number must be n >= 1")
    n, values = numbers[0], numbers[1:]
    if len(values) != n * n:
        raise ValueError(f"expected {n * n} values, got {len(values)}")
    swaps = snake_order_swaps([values[i * n:(i + 1) * n] for i in range(n)])
    return "\n".join([str(len(swaps))] + [f"{a} {b}" for a, b in swaps])


# ---------------------------------------------------------------------------
# Variant: swaps only between neighbours along the snake
# ---------------------------------------------------------------------------

def snake_line_swaps(grid: Grid) -> list[Swap]:
    """Return the shortest list of swaps when only snake neighbours may swap.

    Two cells are snake neighbours when the snake visits one right after the
    other. Raise ValueError for an invalid grid.
    """
    _check_numbered_grid(grid)
    line: list[int] = []
    for r, row in enumerate(grid):
        line.extend(row if r % 2 == 0 else row[::-1])
    swaps: list[Swap] = []
    for end in range(1, len(line)):
        i = end
        # Each swap fixes exactly one pair that is out of order.
        while i > 0 and line[i - 1] > line[i]:
            swaps.append((line[i], line[i - 1]))
            line[i - 1], line[i] = line[i], line[i - 1]
            i -= 1
    return swaps


# ---------------------------------------------------------------------------
# Variant: any target layout. The base problem calls this function too.
# ---------------------------------------------------------------------------

def swaps_to_target(
    grid: Sequence[Sequence[Hashable]], target: Sequence[Sequence[Hashable]]
) -> list[tuple[Hashable, Hashable]]:
    """Return adjacent swaps that turn grid into target.

    Both are rectangles of the same shape that hold the same distinct values.
    Raise ValueError otherwise.
    """
    rows, columns = _check_rectangle(grid)
    if _check_rectangle(target) != (rows, columns):
        raise ValueError("the two layouts must have the same shape")

    # A flat list makes a step sideways an offset of 1 and a step up an
    # offset of `columns`.
    cells = [value for row in grid for value in row]
    where = {value: i for i, value in enumerate(cells)}
    wanted = {value for row in target for value in row}
    if len(where) != rows * columns or where.keys() != wanted:
        raise ValueError("both layouts must hold the same distinct values")

    swaps: list[tuple[Hashable, Hashable]] = []

    def slide(value: Hashable, start: int, stop: int, step: int) -> None:
        """Move value from start to stop, one swap for each step."""
        for i in range(start, stop, step):
            other = cells[i + step]
            swaps.append((value, other))
            cells[i] = other
            where[other] = i
        cells[stop] = value
        where[value] = stop

    # Fill the target row by row. Every cell before (r, c) is finished.
    for r in range(rows):
        for c in range(columns):
            value = target[r][c]
            row, column = divmod(where[value], columns)
            if column != c:
                # Sideways comes first. In a lower row nothing is finished. In
                # row r the value can only be to the right of c.
                begin = row * columns + column
                end = row * columns + c
                slide(value, begin, end, 1 if c > column else -1)
            if row != r:
                # Column c is unfinished from row r down.
                slide(value, row * columns + c, r * columns + c, -columns)
    return swaps


# ---------------------------------------------------------------------------
# Variant: a list with a proven length bound
# ---------------------------------------------------------------------------

def snake_order_swaps_bounded(grid: Grid) -> list[Swap]:
    """Return adjacent swaps that bring the grid into snake order.

    The list is at most four times as long as the shortest possible list.
    Raise ValueError for an invalid grid.
    """
    n = _check_numbered_grid(grid)
    cells = [value for row in grid for value in row]
    home = [0] * (n * n + 1)
    for i, value in enumerate(v for row in _snake_layout(n) for v in row):
        home[value] = i

    def distance(i: int, j: int) -> int:
        """Return the number of steps between two cells."""
        return abs(i // n - j // n) + abs(i % n - j % n)

    def next_cell(i: int) -> int:
        """Return a neighbour of i that is closer to the home of its value.

        When two neighbours qualify, prefer the one whose own value gains more
        from moving into cell i.
        """
        goal = home[cells[i]]
        down, right = goal // n - i // n, goal % n - i % n
        options = []
        if down:
            options.append(i + n if down > 0 else i - n)
        if right:
            options.append(i + 1 if right > 0 else i - 1)
        if len(options) == 1:
            return options[0]

        def change(j: int) -> int:
            other_goal = home[cells[j]]
            return distance(i, other_goal) - distance(j, other_goal)

        return min(options, key=change)

    swaps: list[Swap] = []

    def swap(i: int, j: int) -> None:
        swaps.append((cells[i], cells[j]))
        cells[i], cells[j] = cells[j], cells[i]

    on_path = [-1] * (n * n)  # Position of a cell in path, or -1.
    for start in range(n * n):
        # Each cell on the path points at the cell its value wants next.
        path = [start]
        on_path[start] = 0
        while True:
            top = path[-1]
            if home[cells[top]] == top:
                if len(path) == 1:
                    break
                # Dead end at a finished value. Push it back by one step.
                path.pop()
                on_path[top] = -1
                swap(path[-1], top)
                continue
            following = next_cell(top)
            first = on_path[following]
            if first < 0:
                on_path[following] = len(path)
                path.append(following)
                continue
            # A closed loop of k cells: k - 1 swaps move all k values forward.
            for k in range(len(path) - 1, first, -1):
                swap(path[k - 1], path[k])
                on_path[path[k]] = -1
            del path[first + 1:]
        on_path[start] = -1
    return swaps


# ---------------------------------------------------------------------------
# Variant: the exact minimum on a tiny grid
# ---------------------------------------------------------------------------

def min_swap_count(grid: Grid) -> int:
    """Return the smallest number of adjacent swaps that gives snake order.

    Raise ValueError for an invalid grid or when n is above MAX_EXACT_SIZE.
    """
    n = _check_numbered_grid(grid)
    if n > MAX_EXACT_SIZE:
        raise ValueError(f"n must be at most {MAX_EXACT_SIZE}")
    edges = [(i, i + 1) for i in range(n * n) if i % n != n - 1]
    edges += [(i, i + n) for i in range(n * n - n)]
    start = tuple(v for row in grid for v in row)
    goal = tuple(v for row in _snake_layout(n) for v in row)
    if start == goal:
        return 0
    # Search from both ends and always grow the smaller frontier.
    near, far = {start}, {goal}
    seen_near, seen_far = {start}, {goal}
    steps = 0
    while True:
        if len(near) > len(far):
            near, far = far, near
            seen_near, seen_far = seen_far, seen_near
        steps += 1
        grown = set()
        for state in near:
            for i, j in edges:
                moved = list(state)
                moved[i], moved[j] = moved[j], moved[i]
                key = tuple(moved)
                if key in far:
                    return steps
                if key not in seen_near:
                    seen_near.add(key)
                    grown.add(key)
        near = grown


# ---------------------------------------------------------------------------
# Variant: a checker
# ---------------------------------------------------------------------------

def apply_swaps(grid: Grid, swaps: Iterable[Swap]) -> list[list[int]]:
    """Return the grid after the swaps are applied in order.

    Raise ValueError when a value is missing from the grid or when the two
    values of a swap do not share an edge at that moment.
    """
    _check_numbered_grid(grid)
    board = [list(row) for row in grid]
    where = {v: (r, c) for r, row in enumerate(board) for c, v in enumerate(row)}
    for a, b in swaps:
        if a not in where or b not in where:
            raise ValueError(f"unknown value in swap ({a}, {b})")
        (ra, ca), (rb, cb) = where[a], where[b]
        if abs(ra - rb) + abs(ca - cb) != 1:
            raise ValueError(f"{a} and {b} are not adjacent")
        board[ra][ca], board[rb][cb] = b, a
        where[a], where[b] = (rb, cb), (ra, ca)
    return board
