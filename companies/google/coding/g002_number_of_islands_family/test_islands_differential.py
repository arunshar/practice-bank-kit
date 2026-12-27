"""Brute-force flood-fill checks for the island family."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _dirs(diagonal):
    base = ((1, 0), (-1, 0), (0, 1), (0, -1))
    if not diagonal:
        return base
    return base + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _flood(grid, target, diagonal):
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    seen = [[False] * cols for _ in range(rows)]
    regions = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != target or seen[r][c]:
                continue
            stack = [(r, c)]
            seen[r][c] = True
            cells = []
            while stack:
                cr, cc = stack.pop()
                cells.append((cr, cc))
                for dr, dc in _dirs(diagonal):
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc] and grid[nr][nc] == target:
                        seen[nr][nc] = True
                        stack.append((nr, nc))
            regions.append(cells)
    return regions


def oracle_islands(grid, land=1, diagonal=False):
    if not grid or not grid[0]:
        return 0
    return len(_flood(grid, land, diagonal))


def oracle_lakes(grid, water=0, diagonal=False):
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    lakes = 0
    for cells in _flood(grid, water, diagonal):
        if any(r == 0 or c == 0 or r == rows - 1 or c == cols - 1 for r, c in cells):
            continue
        lakes += 1
    return lakes


def oracle_largest(grid, land=1, diagonal=False):
    if not grid or not grid[0]:
        return None
    regions = _flood(grid, land, diagonal)
    if not regions:
        return None
    return max(len(cells) for cells in regions)


def oracle_stream(m, n, positions, diagonal=False):
    grid = [[0] * n for _ in range(m)]
    out = []
    seen = set()
    for r, c in positions:
        if (r, c) not in seen:
            seen.add((r, c))
            grid[r][c] = 1
        out.append(oracle_islands(grid, 1, diagonal))
    return out


class IslandsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        explicit = [
            [],
            [[]],
            [[0]],
            [[1]],
            [[1, 0], [0, 1]],
            [[1, 1], [1, 1]],
        ]
        for grid in explicit:
            self.assertEqual(solution.num_islands(grid), oracle_islands(grid))
            self.assertEqual(solution.count_lakes(grid), oracle_lakes(grid))
            self.assertEqual(solution.largest_island(grid), oracle_largest(grid))
            checked += 3
        while checked < 500:
            rows = rng.randint(0, 4)
            cols = rng.randint(0, 4)
            diagonal = rng.choice((False, True))
            if rows == 0 or cols == 0:
                grid = [] if rows == 0 else [[] for _ in range(rows)]
            else:
                grid = [[rng.choice((0, 1, 1)) for _ in range(cols)] for _ in range(rows)]
            if solution.num_islands(grid, diagonal=diagonal) != oracle_islands(grid, diagonal=diagonal):
                self.fail(f"num_islands seed {SEED} {grid} diagonal {diagonal}")
            if solution.num_islands_uf(grid, diagonal=diagonal) != oracle_islands(grid, diagonal=diagonal):
                self.fail(f"num_islands_uf seed {SEED} {grid} diagonal {diagonal}")
            if solution.count_lakes(grid, diagonal_water=diagonal) != oracle_lakes(grid, diagonal=diagonal):
                self.fail(f"count_lakes seed {SEED} {grid} diagonal {diagonal}")
            if solution.largest_island(grid, diagonal=diagonal) != oracle_largest(grid, diagonal=diagonal):
                self.fail(f"largest_island seed {SEED} {grid} diagonal {diagonal}")
            if rows and cols:
                positions = [(rng.randrange(rows), rng.randrange(cols)) for _ in range(rng.randint(0, 6))]
                got = solution.num_islands_streaming(rows, cols, positions, diagonal)
                want = oracle_stream(rows, cols, positions, diagonal)
                if got != want:
                    self.fail(f"streaming seed {SEED} {(rows, cols, positions, diagonal)}")
                r, c = rng.randrange(rows), rng.randrange(cols)
                region = solution.region_at(
                    [["X" if cell else "." for cell in row] for row in grid], r, c, "X", diagonal
                )
                picture = [["X" if cell else "." for cell in row] for row in grid]
                if picture[r][c] != "X":
                    self.assertEqual(region, set())
                else:
                    self.assertIn((r, c), region)
                    self.assertEqual(len(region), solution.island_size_at(picture, r, c, "X", diagonal))
            checked += 5


if __name__ == "__main__":
    unittest.main()
