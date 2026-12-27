"""Tests for g029. Run with: practicebank test g029 --target solution"""

import random
import unittest
from collections import deque
from typing import Dict, List, Optional, Sequence, Set, Tuple

from solution import (
    arrange_crops,
    arrange_two_squares,
    fill_along_path,
    garden_shape,
    render,
    snake_path,
    two_square_path,
)

Cell = Tuple[int, int]


def area_cells(grid: List[List[int]]) -> Set[Cell]:
    return {(r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v != 0}


def is_valid(grid: List[List[int]], counts: Sequence[int], area: Set[Cell]) -> bool:
    """Check that the grid covers `area` exactly, that counts match, and that each crop is connected."""
    if area_cells(grid) != area:
        return False
    by_crop: Dict[int, List[Cell]] = {}
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            if v:
                by_crop.setdefault(v, []).append((r, c))
    for crop, cnt in enumerate(counts, start=1):
        cells = by_crop.get(crop, [])
        if len(cells) != cnt:
            return False
        if cnt == 0:
            continue
        cellset = set(cells)
        seen = {cells[0]}
        q = deque([cells[0]])
        while q:
            r, c = q.popleft()
            for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if nb in cellset and nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        if len(seen) != cnt:
            return False
    return set(by_crop) <= set(range(1, len(counts) + 1))


def brute_force_exists(area: Set[Cell], counts: Sequence[int]) -> bool:
    """Backtracking: try every labelling of the area and test validity. Tiny inputs only."""
    cells = sorted(area)
    if not cells:
        return sum(counts) == 0
    rows = max(r for r, _ in cells) + 1
    cols = max(c for _, c in cells) + 1
    grid = [[0] * cols for _ in range(rows)]
    remaining = list(counts)

    def go(i: int) -> bool:
        if i == len(cells):
            return is_valid(grid, counts, area)
        r, c = cells[i]
        for k in range(len(remaining)):
            if remaining[k] > 0:
                remaining[k] -= 1
                grid[r][c] = k + 1
                if go(i + 1):
                    return True
                remaining[k] += 1
                grid[r][c] = 0
        return False

    return go(0)


def rect_area(n: int, m: int) -> Set[Cell]:
    return {(r, c) for r in range(n) for c in range(m)}


def random_counts(rng: random.Random, total: int, k: int) -> List[int]:
    cuts = sorted(rng.randint(0, total) for _ in range(k - 1))
    edges = [0] + cuts + [total]
    return [edges[i + 1] - edges[i] for i in range(k)]


class TestPaths(unittest.TestCase):
    def assert_hamiltonian(self, path: List[Cell], area: Set[Cell]) -> None:
        self.assertEqual(len(path), len(area))
        self.assertEqual(set(path), area)
        for (r1, c1), (r2, c2) in zip(path, path[1:]):
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)

    def test_snake_is_hamiltonian(self) -> None:
        for n in range(0, 6):
            for m in range(0, 6):
                self.assert_hamiltonian(snake_path(n, m), rect_area(n, m))

    def test_two_square_paths_are_hamiltonian(self) -> None:
        for n in range(0, 6):
            for m in range(0, 6):
                for layout in ("side", "stack"):
                    path, rows, cols = two_square_path(n, m, layout)
                    shape = garden_shape(n, m, layout)
                    self.assertEqual(len(shape), rows)
                    self.assertTrue(all(len(row) == cols for row in shape))
                    self.assert_hamiltonian(path, area_cells(shape))


class TestBase(unittest.TestCase):
    def test_small_example(self) -> None:
        counts = [5, 4, 3]
        grid = arrange_crops(3, 4, counts)
        self.assertTrue(is_valid(grid, counts, rect_area(3, 4)))
        self.assertEqual(grid, [[1, 1, 1, 1], [2, 2, 2, 1], [2, 3, 3, 3]])

    def test_single_crop(self) -> None:
        grid = arrange_crops(4, 5, [20])
        self.assertTrue(all(v == 1 for row in grid for v in row))

    def test_all_size_one(self) -> None:
        counts = [1] * 12
        self.assertTrue(is_valid(arrange_crops(3, 4, counts), counts, rect_area(3, 4)))

    def test_single_row_and_column(self) -> None:
        self.assertEqual(arrange_crops(1, 5, [2, 3]), [[1, 1, 2, 2, 2]])
        self.assertEqual(arrange_crops(4, 1, [1, 3]), [[1], [2], [2], [2]])

    def test_single_cell(self) -> None:
        self.assertEqual(arrange_crops(1, 1, [1]), [[1]])

    def test_empty_grid(self) -> None:
        self.assertEqual(arrange_crops(0, 0, []), [])
        self.assertEqual(arrange_crops(0, 3, [0]), [])

    def test_zero_count_crop(self) -> None:
        counts = [3, 0, 3]
        grid = arrange_crops(2, 3, counts)
        self.assertTrue(is_valid(grid, counts, rect_area(2, 3)))
        self.assertNotIn(2, {v for row in grid for v in row})

    def test_ties_equal_counts(self) -> None:
        counts = [4, 4, 4, 4]
        self.assertTrue(is_valid(arrange_crops(4, 4, counts), counts, rect_area(4, 4)))

    def test_large_grid(self) -> None:
        n, m = 300, 400
        counts = [1, n * m - 3, 2]
        grid = arrange_crops(n, m, counts)
        self.assertTrue(is_valid(grid, counts, rect_area(n, m)))

    def test_bad_counts(self) -> None:
        with self.assertRaises(ValueError):
            arrange_crops(2, 2, [1, 2])
        with self.assertRaises(ValueError):
            arrange_crops(2, 2, [5, -1])
        with self.assertRaises(ValueError):
            fill_along_path([(0, 0)], [2], 1, 1)


class TestTwoSquares(unittest.TestCase):
    def test_record_shape_side(self) -> None:
        # Record example: N=2, M=3, side by side and aligned at the top.
        self.assertEqual(render(garden_shape(2, 3, "side")), ["11222", "11222", "  222"])

    def test_record_shape_stack(self) -> None:
        # Record example: the 2 by 2 square sits on top of the 3 by 3 square.
        self.assertEqual(render(garden_shape(2, 3, "stack")), ["11", "11", "222", "222", "222"])

    def test_crop_crosses_the_seam(self) -> None:
        counts = [2, 5, 6]  # crop 2 straddles the two gardens
        for layout in ("side", "stack"):
            grid = arrange_two_squares(2, 3, counts, layout)
            self.assertTrue(is_valid(grid, counts, area_cells(garden_shape(2, 3, layout))))

    def test_larger_first_square(self) -> None:
        counts = [7, 7, 7, 8]
        for layout in ("side", "stack"):
            grid = arrange_two_squares(5, 2, counts, layout)
            self.assertTrue(is_valid(grid, counts, area_cells(garden_shape(5, 2, layout))))

    def test_bad_layout(self) -> None:
        with self.assertRaises(ValueError):
            arrange_two_squares(1, 1, [2], "diagonal")
        with self.assertRaises(ValueError):
            arrange_two_squares(1, 1, [3])


class TestRandomized(unittest.TestCase):
    def test_random_rectangles_large(self) -> None:
        rng = random.Random(29)
        for _ in range(300):
            n, m = rng.randint(1, 12), rng.randint(1, 12)
            k = rng.randint(1, min(8, n * m))
            counts = random_counts(rng, n * m, k)
            self.assertTrue(is_valid(arrange_crops(n, m, counts), counts, rect_area(n, m)))

    def test_random_two_squares_large(self) -> None:
        rng = random.Random(2029)
        for _ in range(300):
            n, m = rng.randint(0, 8), rng.randint(0, 8)
            layout = rng.choice(["side", "stack"])
            total = n * n + m * m
            k = rng.randint(1, max(1, min(6, total)))
            counts = random_counts(rng, total, k)
            grid = arrange_two_squares(n, m, counts, layout)
            self.assertTrue(is_valid(grid, counts, area_cells(garden_shape(n, m, layout))))

    def test_agrees_with_brute_force_on_tiny_inputs(self) -> None:
        # The brute force decides whether any valid layout exists. The constructive
        # solver must succeed exactly when the brute force does, which is always here.
        rng = random.Random(7)
        for _ in range(60):
            if rng.random() < 0.5:
                n, m = rng.randint(1, 3), rng.randint(1, 3)
                area = rect_area(n, m)
                k = rng.randint(1, 3)
                counts = random_counts(rng, len(area), k)
                grid: Optional[List[List[int]]] = arrange_crops(n, m, counts)
            else:
                n, m = rng.randint(1, 2), rng.randint(1, 2)
                layout = rng.choice(["side", "stack"])
                area = area_cells(garden_shape(n, m, layout))
                k = rng.randint(1, 3)
                counts = random_counts(rng, len(area), k)
                grid = arrange_two_squares(n, m, counts, layout)
            expected = brute_force_exists(area, counts)
            self.assertEqual(expected, grid is not None and is_valid(grid, counts, area))


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review pass."""

    def test_degenerate_squares_and_zero_runs(self) -> None:
        # One garden of size 0 leaves a plain square, and 1 by 1 gardens still join.
        for n, m in [(0, 3), (3, 0), (1, 1), (1, 4), (4, 1), (0, 0)]:
            for layout in ("side", "stack"):
                total = n * n + m * m
                counts = [0, total, 0] if total else [0, 0]
                grid = arrange_two_squares(n, m, counts, layout)
                path, _, _ = two_square_path(n, m, layout)
                self.assertTrue(is_valid(grid, counts, set(path)))

    def test_many_interleaved_zero_counts_large(self) -> None:
        rng = random.Random(29)
        n, m = 120, 170
        counts: List[int] = []
        left = n * m
        while left:
            counts.append(0)
            c = min(left, rng.randint(1, 400))
            counts.append(c)
            left -= c
        counts.append(0)
        grid = arrange_crops(n, m, counts)
        self.assertTrue(is_valid(grid, counts, rect_area(n, m)))
        with self.assertRaises(ValueError):
            arrange_crops(2, 2, [5, -1])


if __name__ == "__main__":
    unittest.main()
