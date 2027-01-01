"""Path search for a car in a maze that is revealed one position at a time.

`find_path` walks the revealed positions with an explicit stack. `find_shortest_path`
and `find_path_within` share a layer-by-layer search, and `drive_to_goal` moves a real
car and drives back out of dead ends.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Hashable, Iterable
from typing import Protocol

Position = Hashable
Cell = tuple[int, int]

DIRECTIONS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


class MazeAPI(Protocol):
    """A maze that answers questions only about the start and about revealed positions."""

    def current_position(self) -> Position: ...
    def neighbors(self, position: Position) -> Iterable[Position]: ...
    def is_goal(self, position: Position) -> bool: ...


class CarAPI(Protocol):
    """A car that answers questions only about the cell on which it stands."""

    def current_position(self) -> Cell: ...
    def neighbors(self, position: Cell) -> Iterable[Cell]: ...
    def is_goal(self, position: Cell) -> bool: ...
    def move(self, direction: str) -> None: ...


class VisitLimitReached(Exception):
    """The search used all allowed visits, and unvisited positions remain."""


def _build_path(parent: dict, goal: Position) -> list[Position]:
    path = []
    position = goal
    while position is not None:
        path.append(position)
        position = parent[position]
    return path[::-1]


def find_path(maze: MazeAPI) -> list[Position] | None:
    """Return positions from the start to a goal, or None if there is no path."""
    start = maze.current_position()
    parent = {start: None}
    stack = [start]
    while stack:
        position = stack.pop()
        if maze.is_goal(position):
            return _build_path(parent, position)
        for neighbor in maze.neighbors(position):
            if neighbor not in parent:
                parent[neighbor] = position
                stack.append(neighbor)
    return None


def _layered_search(maze: MazeAPI, max_visits: int | None) -> list[Position] | None:
    """Breadth-first search that visits every position at most once."""
    start = maze.current_position()
    parent = {start: None}
    visited = set()
    queue = deque([start])
    while queue:
        position = queue.popleft()
        if position in visited:
            continue
        visited.add(position)
        if max_visits is not None and len(visited) >= max_visits:
            raise VisitLimitReached(f"stopped after {len(visited)} visits")
        if maze.is_goal(position):
            return _build_path(parent, position)
        for neighbor in maze.neighbors(position):
            if neighbor not in visited:
                parent[neighbor] = position
                queue.append(neighbor)
    return None


def find_shortest_path(maze: MazeAPI) -> list[Position] | None:
    """Return a path with the fewest steps, or None if there is no path."""
    return _layered_search(maze, None)


def find_path_within(maze: MazeAPI, max_visits: int) -> list[Position] | None:
    """Return a path that is found with at most max_visits visits."""
    if not isinstance(max_visits, int) or isinstance(max_visits, bool) or max_visits < 1:
        raise ValueError("max_visits must be an integer of at least 1")
    return _layered_search(maze, max_visits)


def _direction(here: Cell, there: Cell) -> str:
    step = (there[0] - here[0], there[1] - here[1])
    return next(name for name, delta in DIRECTIONS.items() if delta == step)


def _drive(car: CarAPI, here: Cell, there: Cell) -> None:
    """Move the car one cell and check that it arrived."""
    car.move(_direction(here, there))
    if car.current_position() != there:
        raise RuntimeError(f"the car did not reach {there}")


def drive_to_goal(car: CarAPI) -> list[Cell] | None:
    """Return a path from the start to a goal and leave the car on that goal."""
    cell = car.current_position()
    route = [cell]
    if car.is_goal(cell):
        return route
    visited = {cell}
    came_from = {cell: None}
    options = {cell: list(car.neighbors(cell))}
    while True:
        while options[cell] and options[cell][-1] in visited:
            options[cell].pop()
        if options[cell]:
            target = options[cell].pop()
            visited.add(target)
            came_from[target] = cell
        else:
            target = came_from[cell]
            if target is None:
                return None
        _drive(car, cell, target)
        route.append(target)
        if car.is_goal(target):
            return route
        cell = target
        if cell not in options:
            options[cell] = list(car.neighbors(cell))
