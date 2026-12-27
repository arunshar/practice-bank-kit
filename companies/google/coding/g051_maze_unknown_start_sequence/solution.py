"""g051: Maze navigation from an unknown start cell.

The state of the search is a belief state: the set of cells where the walker
might still be. Each set is stored as a bitmask over the walkable non-exit cells.
A breadth-first search over these masks finds a shortest command sequence that
sends every possible start to the exit.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

MOVES: Tuple[Tuple[str, int, int], ...] = (
    ("U", -1, 0),
    ("D", 1, 0),
    ("L", 0, -1),
    ("R", 0, 1),
)

Cell = Tuple[int, int]


def parse_maze(text: str) -> List[str]:
    """Parse the practice-page input format: 'H W' then H rows."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    h, w = map(int, lines[0].split())
    rows = lines[1 : 1 + h]
    if len(rows) != h or any(len(r) != w for r in rows):
        raise ValueError("maze rows do not match the stated size")
    return rows


def _step(grid: Sequence[str], r: int, c: int, dr: int, dc: int) -> Cell:
    """Move one cell. A wall or the maze edge leaves the position unchanged."""
    nr, nc = r + dr, c + dc
    if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]) and grid[nr][nc] != "#":
        return nr, nc
    return r, c


class BeliefMaze:
    """Precomputed transition tables for belief-state search.

    Cells: every walkable cell that is not an exit gets one bit.
    For each move, the image of a whole set is the OR of per-cell images,
    and positions that land on an exit vanish (they have escaped).
    The OR is computed eight bits at a time with lookup tables, so one
    transition costs about n/8 table reads.
    """

    def __init__(self, grid: Sequence[str]) -> None:
        self.grid = list(grid)
        self.cells: List[Cell] = [
            (r, c)
            for r, row in enumerate(grid)
            for c, ch in enumerate(row)
            if ch == "."
        ]
        self.index: Dict[Cell, int] = {cell: i for i, cell in enumerate(self.cells)}
        self.n = len(self.cells)
        # image[d][i] = bitmask of where cell i goes under move d (0 if it escapes).
        self.image: List[List[int]] = []
        for _, dr, dc in MOVES:
            row_img = []
            for r, c in self.cells:
                nr, nc = _step(grid, r, c, dr, dc)
                row_img.append(0 if grid[nr][nc] == "E" else 1 << self.index[(nr, nc)])
            self.image.append(row_img)
        # Byte-chunk tables: tables[d][k][b] = OR of images of the bits of b in chunk k.
        self.chunks = (self.n + 7) // 8
        self.tables: List[List[List[int]]] = []
        for d in range(len(MOVES)):
            per_dir = []
            for k in range(self.chunks):
                tbl = [0] * 256
                for b in range(1, 256):
                    low = b & -b
                    bit = low.bit_length() - 1
                    i = 8 * k + bit
                    tbl[b] = tbl[b ^ low] | (self.image[d][i] if i < self.n else 0)
                per_dir.append(tbl)
            self.tables.append(per_dir)

    @property
    def full_mask(self) -> int:
        return (1 << self.n) - 1

    def apply(self, mask: int, d: int) -> int:
        """Image of the belief set `mask` under move index d."""
        out = 0
        tables = self.tables[d]
        k = 0
        while mask:
            out |= tables[k][mask & 0xFF]
            mask >>= 8
            k += 1
        return out

    def mask_of(self, cells: Iterable[Cell]) -> int:
        m = 0
        for cell in cells:
            if cell in self.index:  # exit cells are already escaped
                m |= 1 << self.index[cell]
            elif self.grid[cell[0]][cell[1]] != "E":
                raise ValueError(f"start {cell} is not walkable")
        return m

    def bfs(self, start: int, goal_size: int) -> Optional[str]:
        """Shortest sequence from `start` to any mask with popcount <= goal_size."""
        if bin(start).count("1") <= goal_size:
            return ""
        parent: Dict[int, Tuple[int, int]] = {start: (-1, -1)}
        queue = deque([start])
        while queue:
            mask = queue.popleft()
            for d in range(len(MOVES)):
                nxt = self.apply(mask, d)
                if nxt in parent:
                    continue
                parent[nxt] = (mask, d)
                if bin(nxt).count("1") <= goal_size:
                    out = []
                    cur = nxt
                    while parent[cur][0] != -1:
                        prev, dd = parent[cur]
                        out.append(MOVES[dd][0])
                        cur = prev
                    return "".join(reversed(out))
                queue.append(nxt)
        return None


def shortest_escape_sequence(
    grid: Sequence[str], starts: Optional[Iterable[Cell]] = None
) -> Optional[str]:
    """Base problem (and the known-subset variant when `starts` is given).

    Returns a shortest command string that sends every start to an exit,
    or None when no such sequence exists. Any number of 'E' cells is allowed.
    """
    bm = BeliefMaze(grid)
    start = bm.full_mask if starts is None else bm.mask_of(starts)
    return bm.bfs(start, 0)


def solve(text: str) -> str:
    """Practice-page wrapper: returns the sequence, or '-1'."""
    ans = shortest_escape_sequence(parse_maze(text))
    return "-1" if ans is None else ans


def simulate(grid: Sequence[str], start: Cell, seq: str) -> bool:
    """True when a walker from `start` touches an exit while following `seq`."""
    r, c = start
    if grid[r][c] == "E":
        return True
    delta = {name: (dr, dc) for name, dr, dc in MOVES}
    for ch in seq:
        r, c = _step(grid, r, c, *delta[ch])
        if grid[r][c] == "E":
            return True
    return False


def is_valid_sequence(grid: Sequence[str], seq: str) -> bool:
    """True when `seq` rescues every '.' cell."""
    return all(
        simulate(grid, (r, c), seq)
        for r, row in enumerate(grid)
        for c, ch in enumerate(row)
        if ch == "."
    )


def is_escapable(grid: Sequence[str]) -> bool:
    """Feasibility test in O(HW): every '.' must share a component with some exit."""
    h, w = len(grid), len(grid[0]) if grid else 0
    seen = set()
    queue = deque((r, c) for r in range(h) for c in range(w) if grid[r][c] == "E")
    seen.update(queue)
    while queue:
        r, c = queue.popleft()
        for _, dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#" and (nr, nc) not in seen:
                seen.add((nr, nc))
                queue.append((nr, nc))
    return all(
        (r, c) in seen for r in range(h) for c in range(w) if grid[r][c] == "."
    )


def greedy_escape_sequence(grid: Sequence[str]) -> Optional[str]:
    """Follow-up for big mazes: polynomial, always valid, not always shortest.

    Pick any position still in the belief set, append a shortest single-walker
    path from that position to an exit, apply it to the whole set, and repeat.
    Each round removes at least one position, so there are at most n rounds,
    each costing one BFS plus a simulation of the set.
    """
    if not is_escapable(grid):
        return None
    h, w = len(grid), len(grid[0])
    positions = {(r, c) for r in range(h) for c in range(w) if grid[r][c] == "."}
    delta = {name: (dr, dc) for name, dr, dc in MOVES}
    out: List[str] = []
    while positions:
        src = min(positions)  # deterministic choice
        path = _single_path_to_exit(grid, src)
        assert path is not None  # guaranteed by is_escapable
        for ch in path:
            nxt = set()
            for r, c in positions:
                nr, nc = _step(grid, r, c, *delta[ch])
                if grid[nr][nc] != "E":
                    nxt.add((nr, nc))
            positions = nxt
        out.append(path)
    return "".join(out)


def _single_path_to_exit(grid: Sequence[str], src: Cell) -> Optional[str]:
    parent: Dict[Cell, Tuple[Optional[Cell], str]] = {src: (None, "")}
    queue = deque([src])
    while queue:
        cur = queue.popleft()
        if grid[cur[0]][cur[1]] == "E":
            out = []
            while parent[cur][0] is not None:
                prev, ch = parent[cur]
                out.append(ch)
                cur = prev  # type: ignore[assignment]
            return "".join(reversed(out))
        for name, dr, dc in MOVES:
            nxt = _step(grid, cur[0], cur[1], dr, dc)
            if nxt not in parent:
                parent[nxt] = (cur, name)
                queue.append(nxt)
    return None


def shortest_synchronizing_sequence(grid: Sequence[str]) -> Optional[str]:
    """Variant: no exit is used. Find a shortest sequence after which every
    start sits on the same cell (a synchronizing word). 'E' counts as floor.
    Returns None when the walkable cells can never be merged.
    """
    floor = [row.replace("E", ".") for row in grid]
    bm = BeliefMaze(floor)
    if bm.n == 0:
        return ""
    return bm.bfs(bm.full_mask, 1)


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
