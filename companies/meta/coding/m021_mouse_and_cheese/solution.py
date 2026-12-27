"""m021: mouse and cheese on a grid, with a visible grid or a hidden maze."""

from __future__ import annotations

import heapq
from typing import Iterator, Optional, Protocol, Sequence

Grid = Sequence[Sequence[Optional[int]]]
Cell = tuple[int, int]

_STEP: dict[str, Cell] = {"D": (1, 0), "R": (0, 1), "U": (-1, 0), "L": (0, -1)}
_OPPOSITE: dict[str, str] = {"D": "U", "U": "D", "R": "L", "L": "R"}


class Mouse(Protocol):
    """A mouse in a hidden grid. A direction is "U", "D", "L" or "R"."""

    def can_move(self, direction: str) -> bool:
        """Return whether the mouse can step that way. The mouse stays in place."""
        ...

    def move(self, direction: str) -> int:
        """Take the step and return the reward found in the cell entered."""
        ...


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
        for value in row:
            if value is not None and not _is_plain_int(value):
                raise ValueError("a cell must be an integer or None")
    return len(grid), cols


def _larger(a: Optional[int], b: Optional[int]) -> Optional[int]:
    """Return the larger total, where None means that no path exists."""
    if a is None:
        return b
    if b is None:
        return a
    return max(a, b)


def max_reward(grid: Grid) -> Optional[int]:
    """Return the largest total on a right/down path between the two corners.

    The path runs from the top-left cell to the bottom-right cell, and both
    count. None in the grid is a wall. Return None when no path exists.
    Raise ValueError for a malformed grid.
    """
    _, cols = _check_grid(grid)
    # best[c] is the best total of a path that ends at column c of the current
    # row. Before the update it still holds the value for the row above.
    best: list[Optional[int]] = [None] * cols
    for r, row in enumerate(grid):
        for c, reward in enumerate(row):
            if reward is None:
                best[c] = None
            elif r == 0 and c == 0:
                best[c] = reward
            else:
                from_left = best[c - 1] if c > 0 else None
                arriving = _larger(best[c], from_left)
                best[c] = None if arriving is None else arriving + reward
    return best[-1]


def best_moves(grid: Grid) -> Optional[str]:
    """Return the moves of a best right/down path as a string of "D" and "R".

    When several paths tie, compare them at the first step where they differ
    and return the one that goes down there. Return None when no path exists.
    Raise ValueError for a malformed grid.
    """
    rows, cols = _check_grid(grid)
    # suffix[r][c] is the best total from (r, c) to the goal. The extra row and
    # column of None stand for the area outside the grid.
    suffix: list[list[Optional[int]]] = [[None] * (cols + 1) for _ in range(rows + 1)]
    for r in range(rows - 1, -1, -1):
        for c in range(cols - 1, -1, -1):
            reward = grid[r][c]
            if reward is None:
                continue
            if r == rows - 1 and c == cols - 1:
                suffix[r][c] = reward
                continue
            onward = _larger(suffix[r + 1][c], suffix[r][c + 1])
            if onward is not None:
                suffix[r][c] = onward + reward
    if suffix[0][0] is None:
        return None

    # Working from the goal lets this forward walk apply the tie rule directly.
    moves: list[str] = []
    r = c = 0
    while (r, c) != (rows - 1, cols - 1):
        down, right = suffix[r + 1][c], suffix[r][c + 1]
        if down is not None and (right is None or down >= right):
            moves.append("D")
            r += 1
        else:
            moves.append("R")
            c += 1
    return "".join(moves)


def max_reward_hidden(mouse: Mouse, rows: int, cols: int) -> Optional[int]:
    """Return the best right/down total between the corners of a hidden grid.

    The mouse starts in the top-left cell of a grid with the given size. The
    start cell counts as 0. Return None when no path exists. The mouse is back
    at the start when the function returns. Raise ValueError for a bad size.
    """
    if not _is_plain_int(rows) or not _is_plain_int(cols) or rows < 1 or cols < 1:
        raise ValueError("rows and cols must be integers of at least 1")
    goal = (rows - 1, cols - 1)
    forward = ("D", "R")
    # The first entry to a cell is the only one that surely pays its reward.
    reward: dict[Cell, int] = {(0, 0): 0}
    tried: dict[Cell, int] = {(0, 0): 0}  # how many directions were tried
    exits: dict[Cell, list[Cell]] = {(0, 0): []}
    best: dict[Cell, Optional[int]] = {}
    route: list[Cell] = [(0, 0)]  # cells from the start to the mouse
    came_by: list[str] = []  # the moves between those cells

    while route:
        cell = route[-1]
        if cell != goal and tried[cell] < len(forward):
            direction = forward[tried[cell]]
            tried[cell] += 1
            nxt = (cell[0] + _STEP[direction][0], cell[1] + _STEP[direction][1])
            if nxt[0] >= rows or nxt[1] >= cols or not mouse.can_move(direction):
                continue
            exits[cell].append(nxt)
            if nxt not in reward:
                reward[nxt] = mouse.move(direction)
                tried[nxt] = 0
                exits[nxt] = []
                route.append(nxt)
                came_by.append(direction)
            continue

        # Every cell after this one is finished, so its answer is final.
        onward: Optional[int] = 0 if cell == goal else None
        for nxt in exits[cell]:
            onward = _larger(onward, best[nxt])
        best[cell] = None if onward is None else onward + reward[cell]
        route.pop()
        if came_by:
            mouse.move(_OPPOSITE[came_by.pop()])
    return best[(0, 0)]


def collect_all_hidden(mouse: Mouse) -> int:
    """Return the sum of the rewards of all cells that the mouse can reach.

    The mouse may use all four directions, and the grid size is unknown. The
    start cell counts as 0. The mouse is back at the start when the function
    returns.
    """
    here: Cell = (0, 0)  # position relative to the start
    visited: set[Cell] = {here}
    pending: list[Iterator[str]] = [iter(_STEP)]
    came_by: list[str] = []
    total = 0
    while pending:
        for direction in pending[-1]:
            nxt = (here[0] + _STEP[direction][0], here[1] + _STEP[direction][1])
            if nxt not in visited and mouse.can_move(direction):
                total += mouse.move(direction)
                visited.add(nxt)
                here = nxt
                pending.append(iter(_STEP))
                came_by.append(direction)
                break
        else:  # no direction is left here, so step back
            pending.pop()
            if came_by:
                back = _OPPOSITE[came_by.pop()]
                mouse.move(back)
                here = (here[0] + _STEP[back][0], here[1] + _STEP[back][1])
    return total


def max_reward_any_direction(grid: Grid) -> Optional[int]:
    """Return the largest corner-to-corner total with moves in four directions.

    The path enters each cell at most once, and both corners count. Return None
    when no path exists. Only small grids are expected. Raise ValueError for a
    malformed grid.
    """
    rows, cols = _check_grid(grid)
    start_reward = grid[0][0]
    if start_reward is None or grid[-1][-1] is None:
        return None
    goal = (rows - 1, cols - 1)
    best: Optional[int] = None
    total = start_reward
    # Sum of the positive rewards of the cells that are not on the route. No way
    # onward can add more than this, which gives an upper bound for pruning.
    unused_gain = sum(v for row in grid for v in row if v is not None and v > 0)
    unused_gain -= max(start_reward, 0)
    route: list[Cell] = [(0, 0)]
    on_route: set[Cell] = {(0, 0)}
    pending: list[Iterator[Cell]] = [iter(_STEP.values())]
    while route:
        r, c = route[-1]
        if (r, c) == goal:
            best = _larger(best, total)
        elif best is None or total + unused_gain > best:
            advanced = False
            for dr, dc in pending[-1]:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols) or (nr, nc) in on_route:
                    continue
                reward = grid[nr][nc]
                if reward is None:
                    continue
                total += reward
                unused_gain -= max(reward, 0)
                route.append((nr, nc))
                on_route.add((nr, nc))
                pending.append(iter(_STEP.values()))
                advanced = True
                break
            if advanced:
                continue
        # Leave this cell and free it for other paths.
        route.pop()
        pending.pop()
        on_route.remove((r, c))
        leaving = grid[r][c]
        assert leaving is not None
        total -= leaving
        unused_gain += max(leaving, 0)
    return best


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
