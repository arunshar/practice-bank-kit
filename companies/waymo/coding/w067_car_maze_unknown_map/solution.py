"""w067: Car in a maze that reveals neighbors only on arrival."""

from __future__ import annotations

from collections import deque
from collections.abc import Hashable, Iterable
from typing import Protocol

Position = Hashable
Cell = tuple[int, int]  # (row, column), where the row grows downward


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


def _search(maze: MazeAPI, newest_first: bool, max_visits: int | None = None) -> list[Position] | None:
    start = maze.current_position()
    parent: dict[Position, Position | None] = {start: None}  # every position seen so far
    waiting = deque([start])
    visits = 0
    while waiting:
        if visits == max_visits:
            raise VisitLimitReached(f"{visits} positions visited, and the goal is not found")
        position = waiting.pop() if newest_first else waiting.popleft()
        visits += 1
        if maze.is_goal(position):
            path: list[Position] = [position]
            while path[-1] != start:
                path.append(parent[path[-1]])
            path.reverse()
            return path
        for neighbor in maze.neighbors(position):
            if neighbor not in parent:  # mark now, so each position waits only once
                parent[neighbor] = position
                waiting.append(neighbor)
    return None


def find_path(maze: MazeAPI) -> list[Position] | None:
    """Return positions from the start to a goal, without repeats, or None if there is no path."""
    return _search(maze, newest_first=True)


def find_shortest_path(maze: MazeAPI) -> list[Position] | None:
    """Variant 2: Return a path with the fewest steps, or None if there is no path."""
    return _search(maze, newest_first=False)


def find_path_within(maze: MazeAPI, max_visits: int) -> list[Position] | None:
    """Variant 3: Return a path that is found with at most max_visits visits.

    Return None when the whole reachable maze was visited and has no goal. Raise
    VisitLimitReached when more visits are needed, and ValueError for a bad limit.
    """
    if not isinstance(max_visits, int) or isinstance(max_visits, bool) or max_visits < 1:
        raise ValueError("max_visits must be an integer of at least 1")
    return _search(maze, newest_first=False, max_visits=max_visits)


_DIRECTION = {(-1, 0): "U", (1, 0): "D", (0, -1): "L", (0, 1): "R"}


def _drive(car: CarAPI, here: Cell, there: Cell) -> None:
    """Drive one cell, and stop if the car is not where this code believes it is."""
    car.move(_DIRECTION[(there[0] - here[0], there[1] - here[1])])
    if car.current_position() != there:
        raise RuntimeError(f"expected the car on {there}, but it is on {car.current_position()}")


def drive_to_goal(car: CarAPI) -> list[Cell] | None:
    """Variant 1: Return a path from the start to a goal and leave the car on that goal.

    Return None when no goal is reachable, and leave the car on the start. Raise
    RuntimeError when the car does not arrive where a move should take it.
    """
    start = car.current_position()
    if car.is_goal(start):
        return [start]
    seen = {start}
    trail = [start]  # the cells from the start to the car, without dead ends
    untried = [iter(car.neighbors(start))]  # one entry for each cell of the trail
    while True:
        cell = trail[-1]
        unseen = next((n for n in untried[-1] if n not in seen), None)
        if unseen is None:  # a dead end, so drive back one cell
            untried.pop()
            trail.pop()
            if not trail:
                return None
            _drive(car, cell, trail[-1])
            continue
        seen.add(unseen)
        _drive(car, cell, unseen)
        trail.append(unseen)
        if car.is_goal(unseen):
            return trail
        untried.append(iter(car.neighbors(unseen)))
