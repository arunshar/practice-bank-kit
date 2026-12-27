"""g063: Rotten oranges and multi-source BFS (taxis), with a signal-propagation variant.

Every function here uses multi-source breadth-first search (BFS). All sources go
into the queue at distance 0, and the search grows outward one layer per time unit.
"""

from __future__ import annotations

from collections import deque
from typing import Deque, Iterable, List, Sequence, Set, Tuple

Cell = Tuple[int, int]
DIRS: Tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
INF = -1  # marker for "not reached" in distance grids


# ---------------------------------------------------------------------------
# Generic engine
# ---------------------------------------------------------------------------
def multi_source_bfs(
    rows: int,
    cols: int,
    sources: Iterable[Cell],
    blocked: Set[Cell],
) -> List[List[int]]:
    """Return the distance from each cell to its nearest source.

    Unreached cells and blocked cells get -1. Sources get 0.
    Time and space are O(rows * cols).
    """
    dist = [[INF] * cols for _ in range(rows)]
    queue: Deque[Cell] = deque()
    for r, c in sources:
        if (r, c) not in blocked and dist[r][c] == INF:
            dist[r][c] = 0
            queue.append((r, c))
    while queue:
        r, c = queue.popleft()
        nd = dist[r][c] + 1
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and dist[nr][nc] == INF
                and (nr, nc) not in blocked
            ):
                dist[nr][nc] = nd
                queue.append((nr, nc))
    return dist


# ---------------------------------------------------------------------------
# Base problem 1: rotting oranges (0 empty, 1 fresh, 2 rotten)
# ---------------------------------------------------------------------------
def oranges_rotting(grid: Sequence[Sequence[int]]) -> int:
    """Minutes until no fresh orange remains, or -1 if some fresh orange never rots.

    Empty cells (0) block the spread. Returns 0 when there is no fresh orange.
    """
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    queue: Deque[Cell] = deque()
    fresh = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 2:
                queue.append((r, c))
            elif grid[r][c] == 1:
                fresh += 1
    if fresh == 0:
        return 0
    seen = [[grid[r][c] == 2 for c in range(cols)] for r in range(rows)]
    minutes = 0
    # Process one whole layer per minute, so the layer count is the answer.
    while queue and fresh:
        minutes += 1
        for _ in range(len(queue)):
            r, c = queue.popleft()
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc] and grid[nr][nc] == 1:
                    seen[nr][nc] = True
                    fresh -= 1
                    queue.append((nr, nc))
    return minutes if fresh == 0 else -1


# ---------------------------------------------------------------------------
# Base problem 2: taxi form (1 taxi, 0 road, -1 wall)
# ---------------------------------------------------------------------------
def taxi_distances(grid: Sequence[Sequence[int]]) -> List[List[int]]:
    """Distance from every road cell to the nearest taxi.

    Taxi cells get 0. Walls and road cells no taxi can reach get -1.
    """
    if not grid or not grid[0]:
        return []
    rows, cols = len(grid), len(grid[0])
    sources = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 1]
    blocked = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == -1}
    return multi_source_bfs(rows, cols, sources, blocked)


# ---------------------------------------------------------------------------
# Variant: signal propagation ('S' source, 'B' blocker, '.' empty, 'T' target)
# ---------------------------------------------------------------------------
def _parse(grid: Sequence[str]) -> Tuple[int, int, List[Cell], Set[Cell], List[Cell]]:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    sources: List[Cell] = []
    blockers: Set[Cell] = set()
    targets: List[Cell] = []
    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c]
            if ch == "S":
                sources.append((r, c))
            elif ch == "B":
                blockers.add((r, c))
            elif ch == "T":
                targets.append((r, c))
    return rows, cols, sources, blockers, targets


def _finish_time(dist: List[List[int]], targets: List[Cell]) -> int:
    """Largest source distance over the targets, or -1 if any target is unreached."""
    worst = 0
    for r, c in targets:
        if dist[r][c] == INF:
            return -1
        worst = max(worst, dist[r][c])
    return worst


def signal_time(grid: Sequence[str]) -> int:
    """Smallest time when every target holds a signal, or -1 if one never does."""
    rows, cols, sources, blockers, targets = _parse(grid)
    if not targets:
        return 0
    dist = multi_source_bfs(rows, cols, sources, blockers)
    return _finish_time(dist, targets)


def signal_time_remove_one_blocker(grid: Sequence[str]) -> int:
    """Follow-up 2: open at most one blocker so that all targets fill fastest.

    One opened blocker is shared by every target. The function tries no removal
    plus each useful blocker, and a blocker is useful only when it touches a cell
    the signal already reaches. Time O((B' + 1) * R * C), space O(R * C).
    """
    rows, cols, sources, blockers, targets = _parse(grid)
    if not targets:
        return 0
    base = multi_source_bfs(rows, cols, sources, blockers)
    best = _finish_time(base, targets)
    for b in blockers:
        br, bc = b
        touches = any(
            0 <= br + dr < rows
            and 0 <= bc + dc < cols
            and base[br + dr][bc + dc] != INF
            for dr, dc in DIRS
        )
        if not touches:
            continue  # opening it cannot change any distance
        blockers.discard(b)
        t = _finish_time(multi_source_bfs(rows, cols, sources, blockers), targets)
        blockers.add(b)  # restore before the next trial
        if t != -1 and (best == -1 or t < best):
            best = t
    return best


# ---------------------------------------------------------------------------
# Follow-up 1: sources that appear or disappear over time
# ---------------------------------------------------------------------------
class DynamicNearestSource:
    """Nearest-source distances under source changes.

    Adding a source is incremental: a BFS from the new source relaxes only the
    cells whose distance improves. Removing a source marks the field stale, and
    the next query rebuilds it with one full multi-source BFS.
    """

    def __init__(self, rows: int, cols: int, blocked: Iterable[Cell] = ()) -> None:
        self.rows = rows
        self.cols = cols
        self.blocked: Set[Cell] = set(blocked)
        self.sources: Set[Cell] = set()
        self._dist = multi_source_bfs(rows, cols, [], self.blocked)
        self._stale = False

    def add_source(self, cell: Cell) -> None:
        if cell in self.blocked or cell in self.sources:
            return
        self.sources.add(cell)
        if self._stale:
            return  # the next query rebuilds everything anyway
        r, c = cell
        self._dist[r][c] = 0
        queue: Deque[Cell] = deque([cell])
        while queue:
            r, c = queue.popleft()
            nd = self._dist[r][c] + 1
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < self.rows and 0 <= nc < self.cols):
                    continue
                if (nr, nc) in self.blocked:
                    continue
                cur = self._dist[nr][nc]
                if cur == INF or nd < cur:
                    self._dist[nr][nc] = nd
                    queue.append((nr, nc))

    def remove_source(self, cell: Cell) -> None:
        if cell in self.sources:
            self.sources.discard(cell)
            self._stale = True

    def distance(self, cell: Cell) -> int:
        if self._stale:
            self._dist = multi_source_bfs(self.rows, self.cols, self.sources, self.blocked)
            self._stale = False
        r, c = cell
        return self._dist[r][c]

    def grid(self) -> List[List[int]]:
        if self._stale:
            self._dist = multi_source_bfs(self.rows, self.cols, self.sources, self.blocked)
            self._stale = False
        return [row[:] for row in self._dist]

