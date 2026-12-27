"""Shortest robot routes in a grid that is discovered one probe at a time.

`shortest_path` is a breadth-first search over cells that the robot reveals. The
turning robot reuses it through an adapter, the guided version is A* with the
Manhattan distance, and the no-jump version maps the area first.
"""
from __future__ import annotations

import heapq
from collections import deque
from itertools import count
from typing import Protocol

Cell = tuple[int, int]


class NoJumpRobot(Protocol):
    """A robot with absolute directions that can only probe and step."""

    def can_move(self, direction: str) -> bool: ...
    def move(self, direction: str) -> bool: ...


class CompassRobot(NoJumpRobot, Protocol):
    """A robot with absolute directions that can also jump to explored cells."""

    def move_to(self, r: int, c: int) -> None: ...


class TurningRobot(Protocol):
    """A robot that has a heading and acts only straight ahead."""

    def turn_left(self) -> None: ...
    def turn_right(self) -> None: ...
    def wall_ahead(self) -> bool: ...
    def move_forward(self) -> bool: ...
    def move_to(self, r: int, c: int) -> None: ...


DIRECTIONS = "URDL"  # clockwise
DELTAS = {"U": (-1, 0), "R": (0, 1), "D": (1, 0), "L": (0, -1)}
REVERSE = {"U": "D", "R": "L", "D": "U", "L": "R"}


def _validate_cell(name: str, cell: Cell) -> None:
    if not isinstance(cell, tuple) or len(cell) != 2 or any(type(x) is not int for x in cell):
        raise ValueError(f"{name} must be a tuple of two integers, got {cell!r}")


def _step(cell: Cell, direction: str) -> Cell:
    dr, dc = DELTAS[direction]
    return cell[0] + dr, cell[1] + dc


def _advance(robot: NoJumpRobot, direction: str) -> None:
    """Take one step and raise if the robot did not actually move."""
    if not robot.move(direction):
        raise RuntimeError(f"expected a free step {direction!r}, but the robot was blocked")


def _build_path(parent: dict[Cell, tuple[Cell, str]], start: Cell, target: Cell) -> list[str]:
    path: list[str] = []
    cell = target
    while cell != start:
        cell, direction = parent[cell]
        path.append(direction)
    return path[::-1]


def shortest_path(robot: CompassRobot, start: Cell, target: Cell) -> list[str]:
    """Return a shortest list of moves from start to target, or [] if there is none."""
    _validate_cell("start", start)
    _validate_cell("target", target)
    if start == target:
        return []

    parent: dict[Cell, tuple[Cell, str]] = {}
    visited = {start}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell != start:
            previous, direction = parent[cell]
            robot.move_to(*previous)
            _advance(robot, direction)
        for direction in DIRECTIONS:
            neighbor = _step(cell, direction)
            if neighbor in visited:
                continue
            visited.add(neighbor)
            if not robot.can_move(direction):
                continue
            parent[neighbor] = (cell, direction)
            if neighbor == target:
                return _build_path(parent, start, target)
            queue.append(neighbor)
    return []


class _HeadingAdapter:
    """Expose absolute directions on top of a robot that turns."""

    def __init__(self, robot: TurningRobot, heading: str) -> None:
        self._robot = robot
        self._heading = DIRECTIONS.index(heading)

    def _face(self, direction: str) -> None:
        wanted = DIRECTIONS.index(direction)
        turns = (wanted - self._heading) % 4
        if turns == 3:
            self._robot.turn_left()
        else:
            for _ in range(turns):
                self._robot.turn_right()
        self._heading = wanted

    def can_move(self, direction: str) -> bool:
        self._face(direction)
        return not self._robot.wall_ahead()

    def move(self, direction: str) -> bool:
        self._face(direction)
        return self._robot.move_forward()

    def move_to(self, r: int, c: int) -> None:
        self._robot.move_to(r, c)


def shortest_path_turning(robot: TurningRobot, start: Cell, heading: str,
                          target: Cell) -> list[str]:
    """Return a shortest list of absolute moves for a robot that starts at `heading`."""
    if heading not in DIRECTIONS:
        raise ValueError(f"heading must be one of U, R, D, L, got {heading!r}")
    return shortest_path(_HeadingAdapter(robot, heading), start, target)


def shortest_path_guided(robot: CompassRobot, start: Cell, target: Cell) -> list[str]:
    """Return a shortest list of moves, using A* to steer the search toward the target."""
    _validate_cell("start", start)
    _validate_cell("target", target)
    if start == target:
        return []

    def heuristic(cell: Cell) -> int:
        return abs(cell[0] - target[0]) + abs(cell[1] - target[1])

    parent: dict[Cell, tuple[Cell, str]] = {}
    cost = {start: 0}
    closed: set[Cell] = set()
    order = count()
    heap = [(heuristic(start), next(order), start)]
    while heap:
        _, _, cell = heapq.heappop(heap)
        if cell in closed:
            continue
        closed.add(cell)
        if cell != start:
            previous, direction = parent[cell]
            robot.move_to(*previous)
            _advance(robot, direction)
        new_cost = cost[cell] + 1
        for direction in DIRECTIONS:
            neighbor = _step(cell, direction)
            if neighbor in cost and cost[neighbor] <= new_cost:
                continue
            if not robot.can_move(direction):
                continue
            cost[neighbor] = new_cost
            parent[neighbor] = (cell, direction)
            if neighbor == target:
                return _build_path(parent, start, target)
            heapq.heappush(heap, (new_cost + heuristic(neighbor), next(order), neighbor))
    return []


class _MappedRobot:
    """Replay a finished map through the robot interface."""

    def __init__(self, exits: dict[Cell, set[str]], start: Cell) -> None:
        self._exits = exits
        self._cell = start

    def can_move(self, direction: str) -> bool:
        return direction in self._exits[self._cell]

    def move(self, direction: str) -> bool:
        if not self.can_move(direction):
            return False
        self._cell = _step(self._cell, direction)
        return True

    def move_to(self, r: int, c: int) -> None:
        self._cell = (r, c)


def _explore(robot: NoJumpRobot, start: Cell) -> dict[Cell, set[str]]:
    """Map every reachable cell with an iterative depth-first walk."""
    exits: dict[Cell, set[str]] = {start: set()}
    pending = {start: list(DIRECTIONS)}
    trail: list[str] = []
    cell = start
    while pending[cell] or trail:
        if not pending[cell]:
            back = REVERSE[trail.pop()]
            _advance(robot, back)
            cell = _step(cell, back)
            continue
        direction = pending[cell].pop()
        if not robot.can_move(direction):
            continue
        exits[cell].add(direction)
        neighbor = _step(cell, direction)
        if neighbor in exits:
            continue
        _advance(robot, direction)
        exits[neighbor] = set()
        pending[neighbor] = list(DIRECTIONS)
        trail.append(direction)
        cell = neighbor
    return exits


def shortest_path_no_jump(robot: NoJumpRobot, start: Cell, target: Cell) -> list[str]:
    """Return a shortest list of moves when the robot has no jump operation."""
    _validate_cell("start", start)
    _validate_cell("target", target)
    if start == target:
        return []
    return shortest_path(_MappedRobot(_explore(robot, start), start), start, target)
