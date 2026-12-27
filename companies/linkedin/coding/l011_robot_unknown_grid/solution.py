"""l011: Robot path in an unknown grid.

The search never sees the grid. It learns about cells only through a robot object.
"""
from __future__ import annotations

import heapq
from collections import deque
from typing import Protocol

Cell = tuple[int, int]  # (row, column), where row grows downward and column grows to the right


class NoJumpRobot(Protocol):
    """A robot that uses the absolute directions "U", "D", "L" and "R" and cannot jump."""

    def can_move(self, direction: str) -> bool: ...
    def move(self, direction: str) -> bool: ...


class CompassRobot(Protocol):
    """A robot that uses the absolute directions "U", "D", "L" and "R" and can jump."""

    def can_move(self, direction: str) -> bool: ...
    def move(self, direction: str) -> bool: ...
    def move_to(self, r: int, c: int) -> None: ...


class TurningRobot(Protocol):
    """A robot that has a heading, tests and steps straight ahead, and can jump."""

    def turn_left(self) -> None: ...
    def turn_right(self) -> None: ...
    def wall_ahead(self) -> bool: ...
    def move_forward(self) -> bool: ...
    def move_to(self, r: int, c: int) -> None: ...


# Clockwise order, so probing all four sides costs a turning robot few turns.
_CLOCKWISE = "URDL"
_STEP = {"U": (-1, 0), "R": (0, 1), "D": (1, 0), "L": (0, -1)}
_OPPOSITE = {"U": "D", "R": "L", "D": "U", "L": "R"}


def _check_cell(name: str, cell: Cell) -> None:
    """Negative values are legal, because the origin of an unknown grid is arbitrary."""
    if not (isinstance(cell, tuple) and len(cell) == 2 and all(type(x) is int for x in cell)):
        raise ValueError(f"{name} must be a tuple of two integers, got {cell!r}")


def _neighbor(cell: Cell, direction: str) -> Cell:
    dr, dc = _STEP[direction]
    return cell[0] + dr, cell[1] + dc


def _must_move(robot: NoJumpRobot, direction: str) -> None:
    """Take a step that the robot already reported as free, and stop if reality disagrees."""
    if not robot.move(direction):
        raise RuntimeError("the robot was blocked on a passage it had reported as free")


def _rebuild(parent: dict[Cell, tuple[Cell, str]], start: Cell, target: Cell) -> list[str]:
    path: list[str] = []
    cell = target
    while cell != start:
        cell, direction = parent[cell]
        path.append(direction)
    path.reverse()
    return path


# ---------------------------------------------------------------- base problem

def shortest_path(robot: CompassRobot, start: Cell, target: Cell) -> list[str]:
    """Return a shortest list of moves from start to target, or [] if there is none."""
    # This is a breadth-first search that steps onto a cell only when it expands that cell.
    # The robot therefore stands still during the four probes and has nothing to undo.
    _check_cell("start", start)
    _check_cell("target", target)
    if start == target:
        return []

    parent: dict[Cell, tuple[Cell, str]] = {}
    seen = {start}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell != start:
            # The parent was expanded earlier, so the robot has stood there and may jump back.
            previous, direction = parent[cell]
            robot.move_to(*previous)
            _must_move(robot, direction)
        # Invariant: the robot is physically at `cell` for the whole loop below.
        for direction in _CLOCKWISE:
            nxt = _neighbor(cell, direction)
            if nxt in seen or not robot.can_move(direction):
                continue
            seen.add(nxt)
            parent[nxt] = (cell, direction)
            if nxt == target:
                return _rebuild(parent, start, target)
            queue.append(nxt)
    return []


# ---------------------------------------------------------------- variant: turning robot

class _CompassView:
    """Give a turning robot the absolute-direction interface, and track its heading."""

    def __init__(self, robot: TurningRobot, heading: str) -> None:
        self._robot = robot
        self._heading = _CLOCKWISE.index(heading)

    def _face(self, direction: str) -> None:
        wanted = _CLOCKWISE.index(direction)
        quarter_turns = (wanted - self._heading) % 4
        if quarter_turns == 3:
            self._robot.turn_left()
        else:
            for _ in range(quarter_turns):
                self._robot.turn_right()
        self._heading = wanted

    def can_move(self, direction: str) -> bool:
        self._face(direction)
        return not self._robot.wall_ahead()

    def move(self, direction: str) -> bool:
        self._face(direction)
        return self._robot.move_forward()

    def move_to(self, r: int, c: int) -> None:
        self._robot.move_to(r, c)  # the heading does not change (see Assumptions)


def shortest_path_turning(robot: TurningRobot, start: Cell, heading: str,
                          target: Cell) -> list[str]:
    """Return a shortest list of moves "U", "D", "L", "R" for a robot that starts at `heading`."""
    if heading not in ("U", "R", "D", "L"):
        raise ValueError(f"heading must be one of U, R, D, L, got {heading!r}")
    return shortest_path(_CompassView(robot, heading), start, target)


# ---------------------------------------------------------------- variant: mouse in a maze

def shortest_path_guided(robot: CompassRobot, start: Cell, target: Cell) -> list[str]:
    """Return a shortest list of moves, and use the target position to visit fewer cells."""
    # This is A* with the Manhattan distance to the target as the estimate.
    _check_cell("start", start)
    _check_cell("target", target)
    if start == target:
        return []

    def estimate(cell: Cell) -> int:
        return abs(cell[0] - target[0]) + abs(cell[1] - target[1])

    parent: dict[Cell, tuple[Cell, str]] = {}
    steps = {start: 0}
    expanded: set[Cell] = set()
    # Entries are (steps + estimate, estimate, cell). The second field breaks ties
    # in favor of the cell that is closer to the target.
    heap = [(estimate(start), estimate(start), start)]
    while heap:
        _, _, cell = heapq.heappop(heap)
        if cell in expanded:
            continue  # an older and worse entry
        expanded.add(cell)
        if cell != start:
            previous, direction = parent[cell]
            robot.move_to(*previous)
            _must_move(robot, direction)
        for direction in _CLOCKWISE:
            nxt = _neighbor(cell, direction)
            new_steps = steps[cell] + 1
            if new_steps >= steps.get(nxt, new_steps + 1) or not robot.can_move(direction):
                continue
            steps[nxt] = new_steps
            parent[nxt] = (cell, direction)
            if nxt == target:
                # The estimate at `cell` is exactly 1, so this path costs the popped
                # priority, and that is a lower bound on every path (see solution.md).
                return _rebuild(parent, start, target)
            heapq.heappush(heap, (new_steps + estimate(nxt), estimate(nxt), nxt))
    return []


# ---------------------------------------------------------------- extra: no jump at all

class _MapRobot:
    """A simulated robot that moves on a finished map, where jumps are free again."""

    def __init__(self, passages: dict[Cell, set[str]], start: Cell) -> None:
        self._passages = passages
        self._cell = start

    def can_move(self, direction: str) -> bool:
        return direction in self._passages[self._cell]

    def move(self, direction: str) -> bool:
        if not self.can_move(direction):
            return False
        self._cell = _neighbor(self._cell, direction)
        return True

    def move_to(self, r: int, c: int) -> None:
        self._cell = (r, c)


def _survey(robot: NoJumpRobot, start: Cell) -> dict[Cell, set[str]]:
    """Visit every reachable cell by depth-first search and undo each step physically."""
    passages: dict[Cell, set[str]] = {start: set()}
    untried = {start: list(_CLOCKWISE)}
    trail: list[str] = []  # directions from start to the current cell (an explicit stack)
    cell = start
    while True:
        if untried[cell]:
            direction = untried[cell].pop()
            if not robot.can_move(direction):
                continue
            passages[cell].add(direction)
            nxt = _neighbor(cell, direction)
            if nxt in passages:
                continue
            _must_move(robot, direction)
            passages[nxt] = set()
            untried[nxt] = list(_CLOCKWISE)
            trail.append(direction)
            cell = nxt
        elif trail:
            back = _OPPOSITE[trail.pop()]
            _must_move(robot, back)
            cell = _neighbor(cell, back)
        else:
            return passages


def shortest_path_no_jump(robot: NoJumpRobot, start: Cell, target: Cell) -> list[str]:
    """Return a shortest list of moves when the robot has no jump operation."""
    _check_cell("start", start)
    _check_cell("target", target)
    if start == target:
        return []
    return shortest_path(_MapRobot(_survey(robot, start), start), start, target)
