import random
import unittest
from pathlib import Path

import solution
from solution import (
    Stroke,
    fewest_horizontal_strokes,
    min_paint_strokes,
    min_paint_strokes_limited,
    min_paint_strokes_short,
    paint_plan,
)

SOURCE = [2, 2, 1, 2, 1]
IS_REFERENCE = Path(solution.__file__).name == "solution.py"


def strokes_as_cells(heights, max_length, vertical=True):
    """Return every legal stroke as a bit mask of the cells that it paints."""
    bit, n = {}, len(heights)
    for i, height in enumerate(heights):
        for row in range(1, height + 1):
            bit[i, row] = 1 << len(bit)
    masks = set()
    if vertical:
        for i, height in enumerate(heights):
            masks.add(sum(bit[i, row] for row in range(1, height + 1)))
    for row in range(1, max(heights, default=0) + 1):
        for left in range(n):
            for right in range(left, min(n, left + max_length)):
                if all(heights[i] >= row for i in range(left, right + 1)):
                    masks.add(sum(bit[i, row] for i in range(left, right + 1)))
    return masks, (1 << len(bit)) - 1


def brute_cells(heights, max_length=99, vertical=True):
    """Search all sets of painted cells, one stroke at a time."""
    masks, full = strokes_as_cells(heights, max_length, vertical)
    reached, strokes = {0}, 0
    while full not in reached:
        reached = {cells | mask for cells in reached for mask in masks}
        strokes += 1
    return strokes


def brute_subsets(heights):
    """Choose the planks with a vertical stroke, then count the rows left in each run."""
    n, best = len(heights), len(heights)
    for chosen in range(1 << n):
        strokes = bin(chosen).count("1")
        for row in range(1, max(heights, default=0) + 1):
            needed = False
            for i in range(n + 1):
                if i == n or heights[i] < row:
                    strokes += needed
                    needed = False
                elif not chosen >> i & 1:
                    needed = True
        best = min(best, strokes)
    return best


def random_fence(rng, longest, tallest):
    return [rng.randint(0, tallest) for _ in range(rng.randint(0, longest))]


class BaseTests(unittest.TestCase):
    def check(self, heights, answer):
        for solve in (min_paint_strokes, min_paint_strokes_short):
            with self.subTest(solve=solve.__name__, heights=heights):
                self.assertEqual(solve(heights), answer)

    def test_source_example(self):
        self.check(SOURCE, 3)

    def test_my_examples(self):
        self.check([5], 1)
        self.check([1, 1, 1, 1], 1)
        self.check([3, 3], 2)
        self.check([2, 0, 2], 2)
        self.check([1, 2, 3, 2, 1], 3)
        self.check([4, 1, 1, 1, 4], 3)

    def test_edges(self):
        self.check([], 0)
        self.check([0], 0)
        self.check([0, 0, 0], 0)
        self.check([0, 1, 0], 1)
        self.check([10**9], 1)
        self.check([10**9] * 3, 3)
        self.check([2, 2, 2], 2)
        self.check([3, 3, 3], 3)
        self.check([4, 4, 4], 3)

    def test_negative_height(self):
        calls = (
            min_paint_strokes,
            min_paint_strokes_short,
            paint_plan,
            fewest_horizontal_strokes,
            lambda heights: min_paint_strokes_limited(heights, 2),
        )
        for call in calls:
            with self.assertRaises(ValueError):
                call([1, -1])

    def test_random_against_subsets(self):
        rng = random.Random(141)
        for _ in range(250):
            heights = random_fence(rng, 8, 5)
            self.check(heights, brute_subsets(heights))

    def test_random_against_cells(self):
        rng = random.Random(142)
        for _ in range(120):
            heights = random_fence(rng, 4, 3)
            self.check(heights, brute_cells(heights))

    def test_mirror_and_large_shapes(self):
        rng = random.Random(143)
        heights = [rng.randint(0, 300) for _ in range(20_000)]
        self.assertEqual(min_paint_strokes(heights), min_paint_strokes(heights[::-1]))
        self.assertEqual(min_paint_strokes(heights), min_paint_strokes_short(heights))
        n = 100_000
        self.assertEqual(min_paint_strokes(range(1, n + 1)), n)
        self.assertEqual(min_paint_strokes(range(n, 0, -1)), n)
        self.assertEqual(min_paint_strokes([1, 2] * (n // 2)), n // 2 + 1)


class AdversarialTests(unittest.TestCase):
    def test_wide_steps_then_a_comb(self):
        # Full rows win on the wide steps, and vertical strokes win on the comb.
        steps = [height for height in range(1, 101) for _ in range(1000)]
        self.assertEqual(min_paint_strokes(steps), 100)
        self.assertEqual(min_paint_strokes(steps[::-1]), 100)
        self.assertEqual(min_paint_strokes(steps + [0] + [5, 1] * 4), 100 + 5)

    def test_a_stroke_ends_at_a_short_plank(self):
        # Row 2 cannot cross the middle plank, however long a stroke may be.
        for solve in (min_paint_strokes, lambda heights: min_paint_strokes_limited(heights, 5)):
            self.assertEqual(solve([2, 2, 1, 2, 2]), 3)
            self.assertEqual(solve([3, 1, 3, 1, 3]), 4)


class PlanTests(unittest.TestCase):
    def check_plan(self, heights):
        plan = paint_plan(heights)
        self.assertEqual(len(plan), min_paint_strokes(heights))
        painted = set()
        for kind, left, right, height in plan:
            self.assertTrue(1 <= left <= right <= len(heights))
            if kind == "vertical":
                self.assertEqual((left, height), (right, heights[left - 1]))
                painted |= {(left, row) for row in range(1, height + 1)}
            else:
                self.assertEqual(kind, "horizontal")
                self.assertTrue(all(heights[i - 1] >= height for i in range(left, right + 1)))
                painted |= {(i, height) for i in range(left, right + 1)}
        cells = {(i, row) for i, h in enumerate(heights, 1) for row in range(1, h + 1)}
        self.assertEqual(painted, cells)

    def test_small_plans(self):
        for heights in ([], [0], [2, 2], [3, 3, 3, 3], SOURCE):
            self.check_plan(heights)

    @unittest.skipUnless(IS_REFERENCE, "question.md allows any smallest plan")
    def test_source_plan(self):
        expected = [
            Stroke("horizontal", 1, 5, 1),
            Stroke("horizontal", 1, 2, 2),
            Stroke("vertical", 4, 4, 2),
        ]
        self.assertEqual(paint_plan(SOURCE), expected)

    @unittest.skipUnless(IS_REFERENCE, "question.md allows any smallest plan")
    def test_tie_uses_vertical_strokes(self):
        self.assertEqual([s.kind for s in paint_plan([2, 2])], ["vertical"] * 2)

    def test_random_plans(self):
        rng = random.Random(144)
        for _ in range(400):
            self.check_plan(random_fence(rng, 12, 6))
        self.check_plan(list(range(1, 400)) + list(range(400, 0, -1)))

    def test_deep_plan(self):
        self.assertEqual(len(paint_plan(range(1, 50_001))), 50_000)


class LimitedTests(unittest.TestCase):
    def test_my_examples(self):
        self.assertEqual(min_paint_strokes_limited([1] * 5, 2), 3)
        self.assertEqual(min_paint_strokes_limited(SOURCE, 5), 3)
        self.assertEqual(min_paint_strokes_limited(SOURCE, 4), 4)
        self.assertEqual(min_paint_strokes_limited([2] * 7, 3), 5)

    def test_edges(self):
        self.assertEqual(min_paint_strokes_limited([], 1), 0)
        self.assertEqual(min_paint_strokes_limited([0, 0], 1), 0)
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                min_paint_strokes_limited([1], bad)

    def test_length_one_and_no_real_limit(self):
        rng = random.Random(145)
        for _ in range(150):
            heights = random_fence(rng, 9, 4)
            tall = sum(height > 0 for height in heights)
            self.assertEqual(min_paint_strokes_limited(heights, 1), tall)
            wide = max(1, len(heights))
            self.assertEqual(min_paint_strokes_limited(heights, wide), min_paint_strokes(heights))

    def test_flat_fence_formula(self):
        for n in range(1, 13):
            for height in range(1, 6):
                for width in range(1, n + 2):
                    full, rest = divmod(n, width)
                    expected = min(n, full * height + min(rest, height))
                    self.assertEqual(min_paint_strokes_limited([height] * n, width), expected)

    def test_random_against_cells(self):
        rng = random.Random(146)
        for _ in range(150):
            heights = random_fence(rng, 5, 3) if rng.random() < 0.3 else random_fence(rng, 4, 3)
            width = rng.randint(1, 4)
            self.assertEqual(min_paint_strokes_limited(heights, width), brute_cells(heights, width))


class HorizontalOnlyTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fewest_horizontal_strokes(SOURCE), 3)
        self.assertEqual(fewest_horizontal_strokes([5]), 5)
        self.assertEqual(fewest_horizontal_strokes([]), 0)
        self.assertEqual(fewest_horizontal_strokes([3, 1, 2]), 4)

    def test_random_against_cells(self):
        rng = random.Random(147)
        for _ in range(60):
            heights = random_fence(rng, 4, 3)
            self.assertEqual(fewest_horizontal_strokes(heights), brute_cells(heights, 99, False))


if __name__ == "__main__":
    unittest.main()
