"""Nearest bathroom for every desk on an office grid, with the related variants.

The grid problems use breadth-first search or a two-pass sweep. The line problems
use linear scans, and the matching problems use a table or a heap.

Functions with a fixed set of cell values raise ValueError when the input is not valid.
"""
from __future__ import annotations

import heapq
from collections import deque
from typing import Any, Iterator, Optional, Sequence

BATHROOM = "B"
DESK = "D"
OPEN = "_"
BLOCKED = "#"

WALL = -1
GATE = 0
EMPTY_ROOM = 2**31 - 1

NOBODY = 0
PERSON = 1
CAKE = 2

Cell = tuple[int, int]

_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


# --- shared helpers --------------------------------------------------------


def _validate(grid: Sequence[Sequence[Any]], allowed: tuple[Any, ...]) -> None:
    """Raise ValueError unless grid is rectangular and holds only allowed values."""
    kind = type(allowed[0])
    for row in grid:
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            # bool is a subclass of int, so the exact type is compared.
            if type(value) is not kind or value not in allowed:
                raise ValueError(f"unexpected cell value: {value!r}")


def _validate_line(cells: Sequence[int]) -> None:
    """Raise ValueError unless every cell is NOBODY, PERSON or CAKE."""
    _validate([cells], (NOBODY, PERSON, CAKE))


def _neighbors(grid: Sequence[Sequence[Any]], cell: Cell) -> Iterator[Cell]:
    """Yield the side neighbors of cell that lie inside the grid."""
    for dr, dc in _STEPS:
        r, c = cell[0] + dr, cell[1] + dc
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]):
            yield r, c


def _find(grid: Sequence[Sequence[Any]], wanted: Any) -> list[Cell]:
    """Return every cell that holds wanted, in row-major order."""
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == wanted
    ]


# --- grid problems ---------------------------------------------------------


def _search_from_bathrooms(
    grid: Sequence[Sequence[str]], desks_block: bool
) -> dict[Cell, int]:
    """Run one breadth-first search that starts from all bathrooms together."""
    distance: dict[Cell, int] = {cell: 0 for cell in _find(grid, BATHROOM)}
    queue = deque(distance)
    while queue:
        cell = queue.popleft()
        if desks_block and grid[cell[0]][cell[1]] == DESK:
            continue
        for near in _neighbors(grid, cell):
            if near not in distance and grid[near[0]][near[1]] != BLOCKED:
                distance[near] = distance[cell] + 1
                queue.append(near)
    return {desk: distance.get(desk, -1) for desk in _find(grid, DESK)}


def desk_distances(grid: Sequence[Sequence[str]]) -> dict[Cell, int]:
    """Map each desk to its number of steps to the nearest bathroom.

    The value is -1 when the grid has no bathroom.
    """
    _validate(grid, (BATHROOM, DESK, OPEN))
    return _search_from_bathrooms(grid, desks_block=False)


def desk_distances_with_obstacles(
    grid: Sequence[Sequence[str]], desks_block: bool = False
) -> dict[Cell, int]:
    """Like desk_distances, but BLOCKED cells cannot be entered.

    With desks_block, a trip may start at a desk but not pass through another one.
    The value is -1 for a desk that cannot reach a bathroom.
    """
    _validate(grid, (BATHROOM, DESK, OPEN, BLOCKED))
    return _search_from_bathrooms(grid, desks_block)


def overwrite_with_distances(grid: list[list[Any]]) -> None:
    """Replace every cell in place with its distance to the nearest bathroom.

    Two sweeps carry the distances, so only O(1) extra memory is needed.
    Every cell becomes -1 when the grid has no bathroom.
    """
    _validate(grid, (BATHROOM, DESK, OPEN))
    if not grid or not grid[0]:
        return
    rows, cols = len(grid), len(grid[0])
    unreached = rows + cols

    for r in range(rows):
        for c in range(cols):
            value = 0 if grid[r][c] == BATHROOM else unreached
            if r > 0:
                value = min(value, grid[r - 1][c] + 1)
            if c > 0:
                value = min(value, grid[r][c - 1] + 1)
            grid[r][c] = value

    for r in reversed(range(rows)):
        for c in reversed(range(cols)):
            if r < rows - 1:
                grid[r][c] = min(grid[r][c], grid[r + 1][c] + 1)
            if c < cols - 1:
                grid[r][c] = min(grid[r][c], grid[r][c + 1] + 1)

    if grid[0][0] >= unreached:
        for row in grid:
            for c in range(cols):
                row[c] = -1


def fill_gate_distances(rooms: list[list[int]]) -> None:
    """Replace each EMPTY_ROOM in place with its distance to the nearest GATE.

    Rooms that cannot reach a gate keep the value EMPTY_ROOM.
    """
    _validate(rooms, (WALL, GATE, EMPTY_ROOM))
    queue = deque(_find(rooms, GATE))
    while queue:
        cell = queue.popleft()
        for r, c in _neighbors(rooms, cell):
            if rooms[r][c] == EMPTY_ROOM:
                rooms[r][c] = rooms[cell[0]][cell[1]] + 1
                queue.append((r, c))


def shortest_path(
    grid: Sequence[Sequence[int]], start: Cell, target: Cell
) -> list[Cell]:
    """Return the cells of one shortest path, including both ends.

    The grid holds 0 (free) and 1 (blocked). The result is [] when there is no path.
    Breadth-first search explores the grid layer by layer, so the time is O(rows * cols).
    """
    _validate(grid, (0, 1))
    for row, col in (start, target):
        if not (0 <= row < len(grid) and 0 <= col < len(grid[0])):
            raise ValueError("start and target must lie inside the grid")
    start, target = tuple(start), tuple(target)
    if grid[start[0]][start[1]] == 1 or grid[target[0]][target[1]] == 1:
        return []

    parent: dict[Cell, Optional[Cell]] = {start: None}
    visited: set[Cell] = set()
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == target:
            break
        visited.add(cell)
        for near in _neighbors(grid, cell):
            if near not in visited and grid[near[0]][near[1]] == 0:
                parent[near] = cell
                queue.append(near)
    if target not in parent:
        return []

    path: list[Cell] = []
    step: Optional[Cell] = target
    while step is not None:
        path.append(step)
        step = parent[step]
    return path[::-1]


# --- line problems ---------------------------------------------------------


def closest_person_cake(cells: Sequence[int]) -> int:
    """Return the smallest distance between a person and a cake, or -1."""
    _validate_line(cells)
    best: Optional[int] = None
    latest: dict[int, int] = {}
    for index, value in enumerate(cells):
        if value == NOBODY:
            continue
        latest[value] = index
        other = latest.get(CAKE if value == PERSON else PERSON)
        if other is not None and (best is None or index - other < best):
            best = index - other
    return -1 if best is None else best


def nearest_target_distances(values: Sequence[Any], target: Any) -> list[int]:
    """Return, for each position, the distance to the nearest target, or -1."""
    result = [-1] * len(values)
    for order in (range(len(values)), reversed(range(len(values)))):
        latest: Optional[int] = None
        for index in order:
            if values[index] == target:
                latest = index
            if latest is None:
                continue
            distance = abs(index - latest)
            if result[index] == -1 or distance < result[index]:
                result[index] = distance
    return result


def nearest_opposite_distances(cells: Sequence[int]) -> list[Optional[int]]:
    """Return each person's distance to a cake and each cake's distance to a person.

    An empty cell gives None. A person or cake without any opposite gives -1.
    """
    _validate_line(cells)
    to_person = nearest_target_distances(cells, PERSON)
    to_cake = nearest_target_distances(cells, CAKE)
    result: list[Optional[int]] = []
    for index, value in enumerate(cells):
        if value == PERSON:
            result.append(to_cake[index])
        elif value == CAKE:
            result.append(to_person[index])
        else:
            result.append(None)
    return result


class NearestTargetStream:
    """Report final distances to the nearest target while values still arrive.

    Answers are (index, distance) pairs in index order. Each one is reported as soon
    as no future value can change it, and it is never revised.
    """

    def __init__(self, target: Any) -> None:
        self._target = target
        self._size = 0
        self._latest: Optional[int] = None
        self._pending = 0
        self._closed = False

    def _require_open(self) -> None:
        if self._closed:
            raise ValueError("the stream is already finished")

    def push(self, value: Any) -> list[tuple[int, int]]:
        """Add the next value and return the answers that just became final."""
        self._require_open()
        index = self._size
        self._size += 1
        ready: list[tuple[int, int]] = []

        if value == self._target:
            for i in range(self._pending, index + 1):
                distance = index - i
                if self._latest is not None:
                    distance = min(distance, i - self._latest)
                ready.append((i, distance))
            self._latest = index
            self._pending = index + 1
        elif self._latest is not None:
            # The next target can arrive at index self._size at the earliest.
            while self._pending - self._latest < self._size - self._pending:
                ready.append((self._pending, self._pending - self._latest))
                self._pending += 1
        return ready

    def finish(self) -> list[tuple[int, int]]:
        """Close the stream and return the answers that were still open."""
        self._require_open()
        self._closed = True
        return [
            (i, -1 if self._latest is None else i - self._latest)
            for i in range(self._pending, self._size)
        ]


def nearest_cake_from(cells: Sequence[int], start: int) -> int:
    """Return the distance from start to the nearest cell that holds 1, or -1."""
    _validate([cells], (0, 1))
    if not 0 <= start < len(cells):
        raise ValueError("start is out of range")
    for distance in range(len(cells)):
        for index in (start - distance, start + distance):
            if 0 <= index < len(cells) and cells[index] == 1:
                return distance
    return -1


# --- matching people with cakes --------------------------------------------


def best_assignment(cells: Sequence[int]) -> Optional[dict[int, int]]:
    """Give every person a different cake with the smallest total distance.

    Return {person index: cake index}, or None when there are too few cakes.
    An optimal assignment on a line never crosses, so a table over the sorted
    people and cakes is enough.
    """
    _validate_line(cells)
    people = [i for i, value in enumerate(cells) if value == PERSON]
    cakes = [i for i, value in enumerate(cells) if value == CAKE]
    if len(people) > len(cakes):
        return None

    # cost[i][j] is the least total for the first i people and the first j cakes.
    infinity = float("inf")
    cost = [[infinity] * (len(cakes) + 1) for _ in range(len(people) + 1)]
    cost[0] = [0] * (len(cakes) + 1)
    for i, person in enumerate(people, start=1):
        for j in range(i, len(cakes) + 1):
            take = cost[i - 1][j - 1] + abs(person - cakes[j - 1])
            cost[i][j] = min(cost[i][j - 1], take)

    chosen: dict[int, int] = {}
    i, j = len(people), len(cakes)
    while i > 0:
        person, cake = people[i - 1], cakes[j - 1]
        if cost[i][j] == cost[i - 1][j - 1] + abs(person - cake):
            chosen[person] = cake
            i -= 1
        j -= 1
    return dict(sorted(chosen.items()))


def assigned_cake(cells: Sequence[int], person: int) -> int:
    """Return the cake that best_assignment gives to person, or -1 without enough cakes."""
    _validate_line(cells)
    if not 0 <= person < len(cells) or cells[person] != PERSON:
        raise ValueError("person must be the index of a person")
    assignment = best_assignment(cells)
    return -1 if assignment is None else assignment[person]


def closest_pairs_first(cells: Sequence[int]) -> list[tuple[int, int]]:
    """Repeatedly pair the closest remaining person and cake.

    Return the (person, cake) pairs in the order in which they are taken. Ties go to
    the smaller person index and then to the smaller cake index. The closest pair is
    always adjacent among the remaining spots, so a heap of adjacent pairs is enough.
    """
    _validate_line(cells)
    spots = [i for i, value in enumerate(cells) if value != NOBODY]
    left_of: dict[int, Optional[int]] = {}
    right_of: dict[int, Optional[int]] = {}
    for k, spot in enumerate(spots):
        left_of[spot] = spots[k - 1] if k > 0 else None
        right_of[spot] = spots[k + 1] if k + 1 < len(spots) else None

    heap: list[tuple[int, int, int]] = []

    def offer(a: Optional[int], b: Optional[int]) -> None:
        if a is None or b is None or cells[a] == cells[b]:
            return
        person, cake = (a, b) if cells[a] == PERSON else (b, a)
        heapq.heappush(heap, (b - a, person, cake))

    for a, b in zip(spots, spots[1:]):
        offer(a, b)

    taken: set[int] = set()
    pairs: list[tuple[int, int]] = []
    while heap:
        _, person, cake = heapq.heappop(heap)
        if person in taken or cake in taken:
            continue
        pairs.append((person, cake))
        taken.update((person, cake))
        left = left_of[min(person, cake)]
        right = right_of[max(person, cake)]
        if left is not None:
            right_of[left] = right
        if right is not None:
            left_of[right] = left
        offer(left, right)
    return pairs
