"""f003: distance from every desk to its nearest bathroom, and the variants."""

from collections import deque
from heapq import heapify, heappop, heappush
from typing import Any, Deque, Dict, Iterator, List, Optional, Sequence, Tuple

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

Cell = Tuple[int, int]


# ---------------------------------------------------------------------------
# Input checks and small helpers
# ---------------------------------------------------------------------------


def _check_grid(grid: Sequence[Sequence[Any]], allowed: Tuple[Any, ...]) -> None:
    """Raise ValueError unless grid is rectangular and holds allowed values."""
    for row in grid:
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            # The type is compared too, because False == 0 and True == 1.
            if type(value) is not type(allowed[0]) or value not in allowed:
                raise ValueError(f"unexpected cell value: {value!r}")


def _neighbors(grid: Sequence[Sequence[Any]], row: int, col: int) -> Iterator[Cell]:
    """Yield the side neighbors that lie inside the grid."""
    if row > 0:
        yield row - 1, col
    if row + 1 < len(grid):
        yield row + 1, col
    if col > 0:
        yield row, col - 1
    if col + 1 < len(grid[0]):
        yield row, col + 1


def _cells_with(grid: Sequence[Sequence[Any]], wanted: Any) -> List[Cell]:
    """Return the cells that hold wanted, row by row."""
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == wanted
    ]


def _distances_to_desks(
    grid: Sequence[Sequence[str]], desks_block: bool
) -> Dict[Cell, int]:
    """Search outward from all bathrooms at once. The grid is already valid."""
    distance = [[-1] * len(row) for row in grid]  # -1 means "not reached"
    queue: Deque[Cell] = deque(_cells_with(grid, BATHROOM))
    for row, col in queue:
        distance[row][col] = 0
    while queue:
        row, col = queue.popleft()
        if desks_block and grid[row][col] == DESK:
            continue  # The desk has its answer, but nobody walks through it.
        for r, c in _neighbors(grid, row, col):
            if grid[r][c] != BLOCKED and distance[r][c] == -1:
                distance[r][c] = distance[row][col] + 1
                queue.append((r, c))
    return {(r, c): distance[r][c] for r, c in _cells_with(grid, DESK)}


# ---------------------------------------------------------------------------
# Base problem and grid variants
# ---------------------------------------------------------------------------


def desk_distances(grid: Sequence[Sequence[str]]) -> Dict[Cell, int]:
    """Return {(row, col): steps to the nearest bathroom} for every desk.

    Cells are BATHROOM, DESK or OPEN, and every cell can be walked on.
    The value is -1 when the grid has no bathroom. The input does not change.
    Raise ValueError when the grid is not valid.
    """
    _check_grid(grid, (BATHROOM, DESK, OPEN))
    return _distances_to_desks(grid, desks_block=False)


def desk_distances_with_obstacles(
    grid: Sequence[Sequence[str]], desks_block: bool = False
) -> Dict[Cell, int]:
    """Return the same mapping as desk_distances when cells can be BLOCKED.

    Nobody can enter a BLOCKED cell. When desks_block is true, a trip may
    start at a desk but may not pass through any other desk.
    The value is -1 for a desk that cannot reach a bathroom.
    Raise ValueError when the grid is not valid.
    """
    _check_grid(grid, (BATHROOM, DESK, OPEN, BLOCKED))
    return _distances_to_desks(grid, desks_block)


def overwrite_with_distances(grid: List[List[Any]]) -> None:
    """Replace every cell by its number of steps to the nearest bathroom.

    Cells are BATHROOM, DESK or OPEN, and every cell can be walked on.
    Every cell becomes -1 when the grid has no bathroom.
    Raise ValueError, and change nothing, when the grid is not valid.
    """
    _check_grid(grid, (BATHROOM, DESK, OPEN))
    if not grid or not grid[0]:
        return
    rows, cols = len(grid), len(grid[0])
    far = rows + cols  # A real distance is at most rows + cols - 2.
    # Pass 1 brings in distances from above and from the left.
    for r in range(rows):
        for c in range(cols):
            best = 0 if grid[r][c] == BATHROOM else far
            if r > 0:
                best = min(best, grid[r - 1][c] + 1)
            if c > 0:
                best = min(best, grid[r][c - 1] + 1)
            grid[r][c] = best
    # Pass 2 brings in distances from below and from the right.
    for r in range(rows - 1, -1, -1):
        for c in range(cols - 1, -1, -1):
            if r + 1 < rows:
                grid[r][c] = min(grid[r][c], grid[r + 1][c] + 1)
            if c + 1 < cols:
                grid[r][c] = min(grid[r][c], grid[r][c + 1] + 1)
    if grid[0][0] >= far:  # One cell is far only when there is no bathroom.
        for row in grid:
            for c in range(cols):  # A new list here would need O(cols) memory.
                row[c] = -1


def fill_gate_distances(rooms: List[List[int]]) -> None:
    """Replace each EMPTY_ROOM with its number of steps to the nearest GATE.

    Nobody can enter a WALL. Rooms that cannot reach a gate stay EMPTY_ROOM.
    The grid changes in place. Raise ValueError, and change nothing, when the
    grid is not valid.
    """
    _check_grid(rooms, (WALL, GATE, EMPTY_ROOM))
    queue: Deque[Cell] = deque(_cells_with(rooms, GATE))
    while queue:
        row, col = queue.popleft()
        for r, c in _neighbors(rooms, row, col):
            # EMPTY_ROOM also means "not visited yet".
            if rooms[r][c] == EMPTY_ROOM:
                rooms[r][c] = rooms[row][col] + 1
                queue.append((r, c))


def shortest_path(
    grid: Sequence[Sequence[int]], start: Cell, target: Cell
) -> List[Cell]:
    """Return the cells of one shortest path from start to target.

    The grid holds 0 (free) and 1 (blocked). The list includes both ends, so
    the number of steps is its length minus 1. Return [] when no path exists,
    which includes a blocked start or target.
    Raise ValueError when the grid is not valid or a cell lies outside it.
    """
    _check_grid(grid, (0, 1))
    for row, col in (start, target):
        if not (0 <= row < len(grid) and 0 <= col < len(grid[row])):
            raise ValueError("start and target must lie inside the grid")
    start, target = (start[0], start[1]), (target[0], target[1])
    if grid[start[0]][start[1]] == 1 or grid[target[0]][target[1]] == 1:
        return []
    # Searching from the target makes each link point towards the target.
    next_cell: Dict[Cell, Optional[Cell]] = {target: None}
    queue: Deque[Cell] = deque([target])
    while queue and start not in next_cell:
        cell = queue.popleft()
        for near in _neighbors(grid, *cell):
            if grid[near[0]][near[1]] == 0 and near not in next_cell:
                next_cell[near] = cell
                queue.append(near)
    if start not in next_cell:
        return []
    path: List[Cell] = []
    at: Optional[Cell] = start
    while at is not None:
        path.append(at)
        at = next_cell[at]
    return path


# ---------------------------------------------------------------------------
# One-dimensional variants
# ---------------------------------------------------------------------------


def closest_person_cake(cells: Sequence[int]) -> int:
    """Return the smallest index distance between any PERSON and any CAKE.

    Return -1 when there is no person or no cake.
    Raise ValueError when a value is not NOBODY, PERSON or CAKE.
    """
    _check_grid([cells], (NOBODY, PERSON, CAKE))
    best = -1
    last = {PERSON: -1, CAKE: -1}
    for index, value in enumerate(cells):
        if value == NOBODY:
            continue
        last[value] = index
        other = last[CAKE if value == PERSON else PERSON]
        if other != -1 and (best == -1 or index - other < best):
            best = index - other
    return best


def nearest_opposite_distances(cells: Sequence[int]) -> List[Optional[int]]:
    """Return, per index, the distance to the nearest cell of the other kind.

    A PERSON looks for a CAKE and a CAKE looks for a PERSON. A NOBODY cell
    gives None. A person or a cake with no opposite anywhere gives -1.
    Raise ValueError when a value is not NOBODY, PERSON or CAKE.
    """
    _check_grid([cells], (NOBODY, PERSON, CAKE))
    to_person = nearest_target_distances(cells, PERSON)
    to_cake = nearest_target_distances(cells, CAKE)
    choice = {PERSON: to_cake, CAKE: to_person}
    return [
        None if value == NOBODY else choice[value][index]
        for index, value in enumerate(cells)
    ]


def nearest_target_distances(values: Sequence[Any], target: Any) -> List[int]:
    """Return, per index, the distance to the nearest value equal to target.

    A target has distance 0. Every entry is -1 when there is no target.
    """
    result = [-1] * len(values)
    last = -1  # nearest target on the left
    for index, value in enumerate(values):
        if value == target:
            last = index
        if last != -1:
            result[index] = index - last
    last = -1  # nearest target on the right
    for index in range(len(values) - 1, -1, -1):
        if values[index] == target:
            last = index
        if last != -1 and (result[index] == -1 or last - index < result[index]):
            result[index] = last - index
    return result


class NearestTargetStream:
    """Report distances to the nearest target while the values still arrive.

    Every reported answer is a pair (index, distance) and is never revised.
    Answers come out in index order, each as soon as no future value can
    change it.
    """

    def __init__(self, target: Any) -> None:
        """Start an empty stream that looks for values equal to target."""
        self._target = target
        self._count = 0  # number of values received
        self._last = -1  # index of the latest target, or -1
        self._next = 0  # first index without a reported answer
        self._finished = False

    def push(self, value: Any) -> List[Tuple[int, int]]:
        """Add the next value and return the answers that just became final.

        Raise ValueError when finish was already called.
        """
        if self._finished:
            raise ValueError("the stream is already finished")
        index = self._count
        self._count += 1
        ready: List[Tuple[int, int]] = []
        if value == self._target:
            # Everything up to this target now has both of its candidates.
            while self._next <= index:
                distance = index - self._next
                if self._last != -1:
                    distance = min(distance, self._next - self._last)
                ready.append((self._next, distance))
                self._next += 1
            self._last = index
        elif self._last != -1:
            # The earliest possible new target is at index self._count.
            while (
                self._next < self._count
                and self._next - self._last <= self._count - self._next
            ):
                ready.append((self._next, self._next - self._last))
                self._next += 1
        return ready

    def finish(self) -> List[Tuple[int, int]]:
        """End the stream and return the answers that were still open.

        The distance is -1 when the stream had no target.
        Raise ValueError when finish was already called.
        """
        if self._finished:
            raise ValueError("the stream is already finished")
        self._finished = True
        ready = [
            (index, -1 if self._last == -1 else index - self._last)
            for index in range(self._next, self._count)
        ]
        self._next = self._count
        return ready


def nearest_cake_from(cells: Sequence[int], start: int) -> int:
    """Return the distance from index start to the nearest cell that holds 1.

    Here 1 marks a cake and 0 marks an empty cell. Return -1 without a cake.
    Raise ValueError when start is out of range or a value is not 0 or 1.
    """
    _check_grid([cells], (0, 1))
    if not 0 <= start < len(cells):
        raise ValueError("start is out of range")
    for distance in range(len(cells)):
        left, right = start - distance, start + distance
        if left >= 0 and cells[left] == 1:
            return distance
        if right < len(cells) and cells[right] == 1:
            return distance
    return -1


# ---------------------------------------------------------------------------
# Matching people with cakes
# ---------------------------------------------------------------------------


def best_assignment(cells: Sequence[int]) -> Optional[Dict[int, int]]:
    """Return {person index: cake index} with the smallest total distance.

    Every person gets a different cake. Return None when there are more
    people than cakes. When several assignments have the same total, list the
    cakes in order of person index and choose the smallest list.
    Raise ValueError when a value is not NOBODY, PERSON or CAKE.
    """
    _check_grid([cells], (NOBODY, PERSON, CAKE))
    people = [i for i, value in enumerate(cells) if value == PERSON]
    cakes = [i for i, value in enumerate(cells) if value == CAKE]
    if len(people) > len(cakes):
        return None
    # cost[i][j] is the least total for the first i people and first j cakes.
    infinity = float("inf")
    cost: List[List[float]] = [[0] * (len(cakes) + 1)]
    for i, person in enumerate(people, start=1):
        line: List[float] = [infinity] * (len(cakes) + 1)
        for j in range(i, len(cakes) + 1):
            take = cost[i - 1][j - 1] + abs(person - cakes[j - 1])
            line[j] = min(line[j - 1], take)
        cost.append(line)
    # Walk back. Skipping a cake whenever that is free picks smaller indices.
    result: Dict[int, int] = {}
    j = len(cakes)
    for i in range(len(people), 0, -1):
        while cost[i][j] == cost[i][j - 1]:
            j -= 1
        result[people[i - 1]] = cakes[j - 1]
        j -= 1
    return dict(sorted(result.items()))


def assigned_cake(cells: Sequence[int], person: int) -> int:
    """Return the cake index that best_assignment gives to one person.

    person is an index into cells. Return -1 when there are more people than
    cakes. Raise ValueError when cells is not valid, or when person is out of
    range or does not hold a PERSON.
    """
    _check_grid([cells], (NOBODY, PERSON, CAKE))
    if not 0 <= person < len(cells) or cells[person] != PERSON:
        raise ValueError("person must be the index of a person")
    assignment = best_assignment(cells)
    return -1 if assignment is None else assignment[person]


def closest_pairs_first(cells: Sequence[int]) -> List[Tuple[int, int]]:
    """Return (person, cake) pairs, taking the closest remaining pair each time.

    Both members of a pair leave the line, and the rest keep their indices.
    Stop when no person or no cake is left. On a tie, take the smaller person
    index, then the smaller cake index.
    Raise ValueError when a value is not NOBODY, PERSON or CAKE.
    """
    _check_grid([cells], (NOBODY, PERSON, CAKE))
    spots = [i for i, value in enumerate(cells) if value != NOBODY]
    # before and after link each remaining spot to its remaining neighbors.
    before = {b: a for a, b in zip(spots, spots[1:])}
    after = {a: b for a, b in zip(spots, spots[1:])}

    def entry(a: int, b: int) -> Tuple[int, int, int]:
        person, cake = (a, b) if cells[a] == PERSON else (b, a)
        return b - a, person, cake

    heap = [entry(a, b) for a, b in zip(spots, spots[1:]) if cells[a] != cells[b]]
    heapify(heap)
    gone = set()
    pairs: List[Tuple[int, int]] = []
    while heap:
        _, person, cake = heappop(heap)
        if person in gone or cake in gone:
            continue  # An old entry, because one member already left.
        pairs.append((person, cake))
        gone.update((person, cake))
        left = before.get(min(person, cake))
        right = after.get(max(person, cake))
        # The two outer neighbors now stand next to each other.
        if left is not None:
            if right is None:
                del after[left]
            else:
                after[left] = right
        if right is not None:
            if left is None:
                del before[right]
            else:
                before[right] = left
        if left is not None and right is not None and cells[left] != cells[right]:
            heappush(heap, entry(left, right))
    return pairs
