"""Mouse and cheese: collect the most reward between two corners of a grid.

Visible grids use dynamic programming over the cells. Hidden grids use an
iterative depth-first search that walks the real mouse and always brings it
back to the start.
"""

from __future__ import annotations

from typing import Iterator, Optional, Protocol, Sequence

Grid = Sequence[Sequence[Optional[int]]]
Cell = tuple[int, int]

_STEP: dict[str, Cell] = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
_OPPOSITE: dict[str, str] = {"U": "D", "D": "U", "L": "R", "R": "L"}

# Total of a cell that no path can use.
_UNREACHABLE = -10**9


class Mouse(Protocol):
    """A mouse in a hidden grid. A direction is "U", "D", "L" or "R"."""

    def can_move(self, direction: str) -> bool:
        """Return whether the mouse can step that way. The mouse stays in place."""
        ...

    def move(self, direction: str) -> int:
        """Take the step and return the reward found in the cell entered."""
        ...


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_grid(grid: Grid) -> tuple[int, int]:
    """Validate the grid and return its number of rows and columns."""
    if len(grid) == 0 or len(grid[0]) == 0:
        raise ValueError("the grid needs at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        if any(value is not None and not _is_plain_int(value) for value in row):
            raise ValueError("a cell must be an integer or None")
    return len(grid), cols


def max_reward(grid: Grid) -> Optional[int]:
    """Return the largest total on a right/down path between the two corners.

    Both corners count. Return None when no path exists. Raise ValueError for
    a malformed grid. This takes O(rows * cols) time and O(cols) memory.
    """
    _, cols = _check_grid(grid)
    best = [_UNREACHABLE] * cols
    for r, row in enumerate(grid):
        for c, reward in enumerate(row):
            if reward is None:
                best[c] = _UNREACHABLE
            elif r == 0 and c == 0:
                best[c] = reward
            else:
                arriving = max(best[c], best[c - 1]) if c > 0 else best[c]
                if arriving == _UNREACHABLE:
                    best[c] = _UNREACHABLE
                else:
                    best[c] = arriving + reward
    return None if best[-1] == _UNREACHABLE else best[-1]


def best_moves(grid: Grid) -> Optional[str]:
    """Return the moves of a best right/down path as a string of "D" and "R".

    When several paths tie, compare them at the first step where they differ
    and return the one that goes down there. Return None when no path exists.
    Raise ValueError for a malformed grid.
    """
    rows, cols = _check_grid(grid)
    # best[r + 1][c + 1] is the best total of a path from the start to (r, c).
    # Row 0 and column 0 stand for the area outside the grid.
    best = [[_UNREACHABLE] * (cols + 1) for _ in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            reward = grid[r][c]
            if reward is None:
                continue
            if r == 0 and c == 0:
                best[1][1] = reward
                continue
            arriving = max(best[r][c + 1], best[r + 1][c])
            if arriving != _UNREACHABLE:
                best[r + 1][c + 1] = arriving + reward
    if best[rows][cols] == _UNREACHABLE:
        return None

    # Walk back from the cheese to the start and collect the moves.
    moves: list[str] = []
    r, c = rows - 1, cols - 1
    while (r, c) != (0, 0):
        above, left = best[r][c + 1], best[r + 1][c]
        if above >= left:
            moves.append("D")
            r -= 1
        else:
            moves.append("R")
            c -= 1
    return "".join(reversed(moves))


def max_reward_hidden(mouse: Mouse, rows: int, cols: int) -> Optional[int]:
    """Return the best right/down total between the corners of a hidden grid.

    The mouse starts in the top-left cell, which counts as 0. Return None when
    no path exists. The mouse is back at the start when the function returns.
    Raise ValueError for a bad size.
    """
    if not _is_plain_int(rows) or not _is_plain_int(cols) or rows < 1 or cols < 1:
        raise ValueError("rows and cols must be integers of at least 1")
    goal: Cell = (rows - 1, cols - 1)
    reward: dict[Cell, int] = {(0, 0): 0}
    onward: dict[Cell, int] = {}  # best total after a cell, up to the goal
    best: dict[Cell, int] = {}  # finished cells, including their own reward
    # Each entry is a cell, its untried directions and the move that led there.
    stack: list[tuple[Cell, Iterator[str], Optional[str]]] = [((0, 0), iter("RD"), None)]
    onward[(0, 0)] = 0 if goal == (0, 0) else _UNREACHABLE

    while stack:
        cell, untried, came_by = stack[-1]
        direction = next(untried, None) if cell != goal else None
        if direction is None:
            stack.pop()
            if onward[cell] == _UNREACHABLE:
                best[cell] = _UNREACHABLE
            else:
                best[cell] = onward[cell] + reward[cell]
            if came_by is not None:
                mouse.move(_OPPOSITE[came_by])
                parent = stack[-1][0]
                onward[parent] = max(onward[parent], best[cell])
            continue

        nxt = (cell[0] + _STEP[direction][0], cell[1] + _STEP[direction][1])
        if nxt[0] >= rows or nxt[1] >= cols:
            continue
        if nxt in best:
            onward[cell] = max(onward[cell], best[nxt])
        elif mouse.can_move(direction):
            reward[nxt] = mouse.move(direction)
            onward[nxt] = 0 if nxt == goal else _UNREACHABLE
            stack.append((nxt, iter("RD"), direction))
    return None if best[(0, 0)] == _UNREACHABLE else best[(0, 0)]


def collect_all_hidden(mouse: Mouse) -> int:
    """Return the sum of the rewards of all cells that the mouse can reach.

    The mouse may use all four directions, and the grid size is unknown. The
    start cell counts as 0. The mouse is back at the start when the function
    returns.
    """
    here: Cell = (0, 0)  # position relative to the start
    visited: set[Cell] = {here}
    stack: list[tuple[Iterator[str], Optional[str]]] = [(iter(_STEP), None)]
    total = 0
    while stack:
        untried, came_by = stack[-1]
        direction = next(untried, None)
        if direction is None:
            stack.pop()
            if came_by is not None:
                back = _OPPOSITE[came_by]
                mouse.move(back)
                here = (here[0] + _STEP[back][0], here[1] + _STEP[back][1])
            continue
        nxt = (here[0] + _STEP[direction][0], here[1] + _STEP[direction][1])
        if nxt not in visited and mouse.can_move(direction):
            total += mouse.move(direction)
            visited.add(nxt)
            here = nxt
            stack.append((iter(_STEP), direction))
    return total


def max_reward_any_direction(grid: Grid) -> Optional[int]:
    """Return the largest corner-to-corner total with moves in four directions.

    The path enters each cell at most once, and both corners count. Return None
    when no path exists. The search is exponential, so only small grids are
    expected. Raise ValueError for a malformed grid.
    """
    rows, cols = _check_grid(grid)
    start = grid[0][0]
    if start is None or grid[-1][-1] is None:
        return None
    goal: Cell = (rows - 1, cols - 1)
    best = _UNREACHABLE
    on_route: set[Cell] = {(0, 0)}
    # Each entry is a cell, the total up to it and its untried steps.
    stack: list[tuple[Cell, int, Iterator[Cell]]] = [((0, 0), start, iter(_STEP.values()))]
    while stack:
        (r, c), total, untried = stack[-1]
        if (r, c) == goal:
            best = max(best, total)
            step = None
        else:
            step = next(untried, None)
        if step is None:
            stack.pop()
            on_route.remove((r, c))
            continue
        nr, nc = r + step[0], c + step[1]
        if not (0 <= nr < rows and 0 <= nc < cols) or (nr, nc) in on_route:
            continue
        reward = grid[nr][nc]
        if reward is not None:
            on_route.add((nr, nc))
            stack.append(((nr, nc), total + reward, iter(_STEP.values())))
    return None if best == _UNREACHABLE else best


class CheeseMouse(Protocol):
    """A mouse in an unknown maze. A direction is "U", "D", "L" or "R"."""

    def can_move(self, direction: str) -> bool:
        """Return whether the mouse can step that way. The mouse stays in place."""
        ...

    def move(self, direction: str) -> None:
        """Take one step in that direction."""
        ...

    def is_cheese(self) -> bool:
        """Return whether the mouse stands on the cheese."""
        ...


class TurningMouse(Protocol):
    """A mouse in an unknown maze that faces one way and can only walk ahead."""

    def can_move(self) -> bool:
        """Return whether the cell ahead can be entered."""
        ...

    def move(self) -> None:
        """Step one cell ahead. The facing direction does not change."""
        ...

    def turn_left(self) -> None:
        """Turn 90 degrees to the left without stepping."""
        ...

    def turn_right(self) -> None:
        """Turn 90 degrees to the right without stepping."""
        ...

    def is_cheese(self) -> bool:
        """Return whether the mouse stands on the cheese."""
        ...


def find_cheese(mouse: CheeseMouse) -> bool:
    """Return True if the mouse can reach the cheese, and False otherwise.

    The maze is unknown and finite. The mouse is back at its starting cell when
    the function returns, whether or not it found the cheese.
    """
    here: Cell = (0, 0)  # position relative to the start
    visited: set[Cell] = {here}
    pending: list[Iterator[str]] = [iter(_STEP)]
    came_by: list[str] = []  # the moves from the start to the mouse
    found = mouse.is_cheese()
    while pending and not found:
        for direction in pending[-1]:
            nxt = (here[0] + _STEP[direction][0], here[1] + _STEP[direction][1])
            if nxt not in visited and mouse.can_move(direction):
                mouse.move(direction)
                visited.add(nxt)
                here = nxt
                pending.append(iter(_STEP))
                came_by.append(direction)
                found = mouse.is_cheese()
                break
        else:  # no direction is left here, so step back
            pending.pop()
            if came_by:
                back = _OPPOSITE[came_by.pop()]
                mouse.move(back)
                here = (here[0] + _STEP[back][0], here[1] + _STEP[back][1])
    while came_by:  # the cheese was found, so retrace the route
        mouse.move(_OPPOSITE[came_by.pop()])
    return found


def find_cheese_turning(mouse: TurningMouse) -> bool:
    """Return True if a mouse that faces one way can reach the cheese.

    The maze is unknown and finite. When the function returns, the mouse is back
    at its starting cell and faces the same way as at the start.
    """
    # Headings in clockwise order, relative to the way the mouse first faces.
    ahead: tuple[Cell, ...] = ((-1, 0), (0, 1), (1, 0), (0, -1))

    def step_back() -> None:
        """Return to the previous cell and keep the current facing direction."""
        mouse.turn_right()
        mouse.turn_right()
        mouse.move()
        mouse.turn_right()
        mouse.turn_right()

    here: Cell = (0, 0)
    heading = 0
    visited: set[Cell] = {here}
    turns = [0]  # for each cell on the route, how many headings are finished
    came_by: list[int] = []  # the heading of each step on the route
    found = mouse.is_cheese()
    while not found:
        if turns[-1] < 4:
            dr, dc = ahead[heading]
            nxt = (here[0] + dr, here[1] + dc)
            if nxt not in visited and mouse.can_move():
                mouse.move()
                visited.add(nxt)
                here = nxt
                came_by.append(heading)
                turns.append(0)
                found = mouse.is_cheese()
                continue
        else:
            # Four right turns restored the heading that led into this cell.
            if not came_by:
                return False
            turns.pop()
            step_back()
            dr, dc = ahead[came_by.pop()]
            here = (here[0] - dr, here[1] - dc)
        mouse.turn_right()
        heading = (heading + 1) % 4
        turns[-1] += 1

    # The cheese was found. Undo the turns made in each cell, then step back.
    while True:
        for _ in range(turns.pop()):
            mouse.turn_left()
        if not came_by:
            return True
        came_by.pop()
        step_back()


def min_cost_any_direction(grid: Grid) -> Optional[int]:
    """Return the smallest corner-to-corner total with four move directions.

    Each open cell holds a cost of at least 0, None is a wall, and both corners
    count. Return None when no path exists. Raise ValueError for a malformed
    grid or a negative cost.
    """
    import heapq

    rows, cols = _check_grid(grid)
    if any(value is not None and value < 0 for row in grid for value in row):
        raise ValueError("costs must not be negative")
    first = grid[0][0]
    if first is None:
        return None
    goal = (rows - 1, cols - 1)
    best: dict[Cell, int] = {(0, 0): first}
    heap: list[tuple[int, int, int]] = [(first, 0, 0)]
    while heap:
        total, r, c = heapq.heappop(heap)
        if (r, c) == goal:
            return total
        if total > best[(r, c)]:
            continue  # an older, more expensive entry
        for dr, dc in _STEP.values():
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            cost = grid[nr][nc]
            if cost is None:
                continue
            candidate = total + cost
            if (nr, nc) not in best or candidate < best[(nr, nc)]:
                best[(nr, nc)] = candidate
                heapq.heappush(heap, (candidate, nr, nc))
    return None
