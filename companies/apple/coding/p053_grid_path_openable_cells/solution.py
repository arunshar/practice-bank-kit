"""p053: shortest grid path when blocked cells can open."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

Grid = Sequence[Sequence[int]]
Cell = tuple[int, int]

UNREACHABLE = -1


def shortest_steps(
    grid: Grid, start: Cell, target: Cell, diagonal: bool = False
) -> int:
    """Return the fewest moves from start to target over open cells.

    The grid holds 0 for an open cell and 1 for a blocked cell. A move goes up,
    down, left or right, and also to the four corner cells when diagonal is True.
    Return UNREACHABLE when no route exists or when either end is blocked.
    Raise ValueError for a malformed grid or a cell outside it.
    """
    board = _Board(grid, diagonal)
    source, goal = board.index(start), board.index(target)
    blocked = bytearray(board.blocked)  # a private copy that also marks visits
    if blocked[source] or blocked[goal]:
        return UNREACHABLE

    # Each pass of the outer loop handles every cell at one exact distance.
    level = [source]
    blocked[source] = 1
    steps = 0
    while level:
        if blocked[goal]:  # the goal was marked, so it is in this level
            return steps
        next_level = []
        for cell in level:
            for offset in board.offsets:
                neighbor = cell + offset
                if not blocked[neighbor]:
                    blocked[neighbor] = 1  # mark on entry, so it enters once
                    next_level.append(neighbor)
        level = next_level
        steps += 1
    return UNREACHABLE


def shortest_steps_from_text(text: str) -> int:
    """Return the four-direction answer for one query written as text.

    The first line holds m and n, the next m lines hold the rows, and the last
    line holds sr, sc, tr and tc. The 0 and 1 marks of a row may be packed
    together or separated by spaces. Blank lines are ignored.
    Raise ValueError when the text does not have this form.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("the input is empty")
    row_count, column_count = _parse_integers(lines[0], 2)
    if row_count < 1 or column_count < 1:
        raise ValueError("m and n must be at least 1")
    if len(lines) != row_count + 2:
        raise ValueError("expected a size line, m rows and a query line")
    grid = []
    for line in lines[1:-1]:
        marks = "".join(line.split())
        if len(marks) != column_count or set(marks) - {"0", "1"}:
            raise ValueError("each row needs exactly n marks, all 0 or 1")
        grid.append([1 if mark == "1" else 0 for mark in marks])
    sr, sc, tr, tc = _parse_integers(lines[-1], 4)
    return shortest_steps(grid, (sr, sc), (tr, tc))


def shortest_steps_with_clearing(
    grid: Grid,
    start: Cell,
    target: Cell,
    max_clears: int,
    diagonal: bool = False,
) -> int:
    """Return the fewest moves when the route may open up to max_clears cells.

    Every blocked cell on the route costs one clear, and that includes a blocked
    start or target. Clearing takes no move. Return UNREACHABLE when the limit is
    too small for any route. Raise ValueError for a bad grid, cell or limit.
    """
    if type(max_clears) is not int or max_clears < 0:
        raise ValueError("max_clears must be an integer of at least 0")
    board = _Board(grid, diagonal)
    source, goal = board.index(start), board.index(target)
    blocked = board.blocked

    # No route can beat the distance on an empty grid. If the limit pays for the
    # worst case along such a route, that distance is the answer.
    row_gap = abs(start[0] - target[0])
    column_gap = abs(start[1] - target[1])
    direct = max(row_gap, column_gap) if diagonal else row_gap + column_gap
    worst_cost = blocked[source] + blocked[goal] + max(direct - 1, 0)
    if max_clears >= worst_cost:
        return direct
    if blocked[source] > max_clears:
        return UNREACHABLE

    # fewest_used[cell] is the smallest number of clears of any arrival so far.
    # Arrivals come in order of moves, so a later one helps only if it used less.
    never = max_clears + 1
    fewest_used = [never] * len(blocked)
    fewest_used[source] = blocked[source]
    level = [(source, blocked[source])]
    steps = 0
    while level:
        next_level = []
        for cell, used in level:
            if cell == goal:
                return steps
            for offset in board.offsets:
                neighbor = cell + offset
                if board.is_border(neighbor):
                    continue
                total = used + blocked[neighbor]
                if total < fewest_used[neighbor]:  # also enforces the limit
                    fewest_used[neighbor] = total
                    next_level.append((neighbor, total))
        level = next_level
        steps += 1
    return UNREACHABLE


def fewest_clears(
    grid: Grid, start: Cell, target: Cell, diagonal: bool = False
) -> int:
    """Return the smallest number of blocked cells to open so a route exists.

    The number of moves does not matter here. A blocked start or target counts.
    Raise ValueError for a malformed grid or a cell outside it.
    """
    board = _Board(grid, diagonal)
    source, goal = board.index(start), board.index(target)
    blocked = board.blocked
    unknown = len(blocked) + 1
    cost = [unknown] * len(blocked)
    cost[source] = blocked[source]
    # Entering an open cell costs 0 and goes to the front of the queue. Entering
    # a blocked cell costs 1 and goes to the back, so the queue stays sorted.
    queue = deque([(blocked[source], source)])
    while queue:
        paid, cell = queue.popleft()
        if cell == goal:
            return paid
        if paid > cost[cell]:
            continue  # a cheaper entry for this cell was already handled
        for offset in board.offsets:
            neighbor = cell + offset
            if board.is_border(neighbor):
                continue
            total = paid + blocked[neighbor]
            if total < cost[neighbor]:
                cost[neighbor] = total
                if blocked[neighbor]:
                    queue.append((total, neighbor))
                else:
                    queue.appendleft((total, neighbor))
    raise AssertionError("every cell of a grid is reachable with enough clears")


class OpeningGrid:
    """A grid with a fixed start whose blocked cells open over time."""

    def __init__(self, grid: Grid, start: Cell, diagonal: bool = False) -> None:
        """Store a private copy of the grid and the fixed start cell.

        Raise ValueError for a malformed grid or a start outside it.
        """
        self._board = _Board(grid, diagonal)
        self._source = self._board.index(start)
        self._far = len(self._board.blocked) + 1  # larger than any real distance
        self._steps = [self._far] * len(self._board.blocked)
        if not self._board.blocked[self._source]:
            self._steps[self._source] = 0
            self._spread(self._source)

    def open_cell(self, cell: Cell) -> bool:
        """Open one cell for good.

        Return True if the cell was blocked and False if it was already open.
        Raise ValueError for a cell outside the grid.
        """
        index = self._board.index(cell)
        if not self._board.blocked[index]:
            return False
        self._board.blocked[index] = 0
        if index == self._source:
            best = 0
        else:
            # Border and blocked cells hold _far, so they never win the minimum.
            best = 1 + min(self._steps[index + o] for o in self._board.offsets)
        if best < self._far:
            self._steps[index] = best
            self._spread(index)
        return True

    def steps_to(self, target: Cell) -> int:
        """Return the fewest moves from the start to target on the current grid.

        Return UNREACHABLE when no route exists or when either end is blocked.
        Raise ValueError for a cell outside the grid.
        """
        steps = self._steps[self._board.index(target)]
        return steps if steps < self._far else UNREACHABLE

    def _spread(self, origin: int) -> None:
        """Push improved distances outward and stop where nothing improves."""
        blocked, steps = self._board.blocked, self._steps
        queue = deque([origin])
        while queue:
            cell = queue.popleft()
            candidate = steps[cell] + 1
            for offset in self._board.offsets:
                neighbor = cell + offset
                if not blocked[neighbor] and candidate < steps[neighbor]:
                    steps[neighbor] = candidate
                    queue.append(neighbor)


class _Board:
    """A validated flat copy of the grid with a blocked border around it.

    The border removes every bounds check from the plain search. A neighbor is
    one integer addition away.
    """

    def __init__(self, grid: Grid, diagonal: bool) -> None:
        if not isinstance(grid, (list, tuple)) or not grid:
            raise ValueError("the grid must be a non-empty list of rows")
        if not all(isinstance(row, (list, tuple)) for row in grid):
            raise ValueError("every row must be a list or a tuple")
        if len(grid[0]) == 0:
            raise ValueError("the grid needs at least one column")
        self.rows, self.columns = len(grid), len(grid[0])
        self._width = self.columns + 2
        self.blocked = bytearray(b"\x01" * self._width)
        for row in grid:
            if len(row) != self.columns:
                raise ValueError("all rows must have the same length")
            if any(type(value) is not int or value not in (0, 1) for value in row):
                raise ValueError("every cell must be the integer 0 or 1")
            self.blocked += b"\x01" + bytes(row) + b"\x01"
        self.blocked += b"\x01" * self._width
        self.offsets = [-self._width, self._width, -1, 1]
        if diagonal:
            self.offsets += [
                -self._width - 1, -self._width + 1,
                self._width - 1, self._width + 1,
            ]

    def index(self, cell: Cell) -> int:
        """Return the flat index of a (row, column) pair, or raise ValueError."""
        if (
            not isinstance(cell, (tuple, list))
            or len(cell) != 2
            or any(type(part) is not int for part in cell)
        ):
            raise ValueError("a cell is a pair of integers")
        row, column = cell
        if not (0 <= row < self.rows and 0 <= column < self.columns):
            raise ValueError(f"cell {cell} is outside the grid")
        return (row + 1) * self._width + column + 1

    def is_border(self, index: int) -> bool:
        """Tell whether a flat index lies on the added border."""
        row, column = divmod(index, self._width)
        return not (1 <= row <= self.rows and 1 <= column <= self.columns)


def _parse_integers(line: str, count: int) -> list[int]:
    """Read exactly count non-negative integers written in ASCII digits."""
    parts = line.split()
    if len(parts) != count or any(set(p) - set("0123456789") for p in parts):
        raise ValueError(f"expected {count} non-negative integers")
    return [int(part) for part in parts]
