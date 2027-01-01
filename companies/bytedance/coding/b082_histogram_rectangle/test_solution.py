import itertools
import random
import unittest

from solution import (
    largest_rectangle_area,
    largest_rectangle_area_brute,
    largest_rectangle_bounds,
    largest_rectangle_in_matrix,
    largest_rectangle_weighted,
)

AREA_VERSIONS = (largest_rectangle_area, largest_rectangle_area_brute)

EXAMPLES = [
    ([3, 1, 4, 5, 4, 2], 12),
    ([6, 2, 6, 2, 6], 10),
    ([1, 2, 3, 4, 5], 9),
    ([2, 2, 2], 6),
    ([4, 0, 4], 4),
    ([], 0),
    ([2, 1, 2], 3),  # source input with a stated result
    ([2, 1, 5, 6, 2, 3], 10),  # source input, and the brute force gives the result
]


def all_rectangles(heights, widths=None):
    """Every (area, start, end, height) with a positive area, straight from the definition."""
    widths = [1] * len(heights) if widths is None else widths
    found = []
    for start in range(len(heights)):
        for end in range(start + 1, len(heights) + 1):
            height = min(heights[start:end])
            area = height * sum(widths[start:end])
            if area > 0:
                found.append((area, start, end, height))
    return found


def reference_area(heights, widths=None):
    return max((r[0] for r in all_rectangles(heights, widths)), default=0)


def reference_bounds(heights):
    found = all_rectangles(heights)
    if not found:
        return (0, 0, 0, 0)
    return min(found, key=lambda r: (-r[0], r[1], r[2]))


def reference_matrix(matrix):
    best = 0
    rows = len(matrix)
    columns = len(matrix[0]) if matrix else 0
    for top in range(rows):
        for bottom in range(top + 1, rows + 1):
            for left in range(columns):
                for right in range(left + 1, columns + 1):
                    if all(matrix[r][c] == 1 for r in range(top, bottom) for c in range(left, right)):
                        best = max(best, (bottom - top) * (right - left))
    return best


class CountingInt(int):
    """An int that counts order comparisons, so the speed test needs no clock."""

    count = 0

    def __lt__(self, other):
        CountingInt.count += 1
        return int(self) < int(other)

    def __le__(self, other):
        CountingInt.count += 1
        return int(self) <= int(other)

    def __gt__(self, other):
        CountingInt.count += 1
        return int(self) > int(other)

    def __ge__(self, other):
        CountingInt.count += 1
        return int(self) >= int(other)


class BaseProblemTests(unittest.TestCase):
    def test_examples(self):
        for solve in AREA_VERSIONS:
            for heights, expected in EXAMPLES:
                with self.subTest(solve=solve.__name__, heights=heights):
                    self.assertEqual(solve(heights), expected)

    def test_single_bar(self):
        for solve in AREA_VERSIONS:
            self.assertEqual(solve([7]), 7)
            self.assertEqual(solve([0]), 0)

    def test_zero_heights_block_a_rectangle(self):
        for solve in AREA_VERSIONS:
            self.assertEqual(solve([0, 0, 0]), 0)
            self.assertEqual(solve([0, 3, 3, 0, 5, 0]), 6)
            self.assertEqual(solve([2, 2, 0, 2, 2, 2]), 6)

    def test_monotone_and_valley_shapes(self):
        for solve in AREA_VERSIONS:
            self.assertEqual(solve([5, 4, 3, 2, 1]), 9)
            self.assertEqual(solve([3, 2, 1, 2, 3]), 5)
            self.assertEqual(solve([1, 3, 3, 3, 1]), 9)

    def test_equal_bars_separated_by_taller_ones(self):
        for solve in AREA_VERSIONS:
            self.assertEqual(solve([2, 5, 2, 5, 2]), 10)

    def test_negative_height_raises_anywhere(self):
        for solve in AREA_VERSIONS:
            for heights in ([-1], [-1, 2], [2, -1, 2], [2, 3, -1]):
                with self.subTest(solve=solve.__name__, heights=heights):
                    with self.assertRaises(ValueError):
                        solve(heights)

    def test_input_is_not_changed(self):
        heights = [3, 1, 4, 5, 4, 2]
        largest_rectangle_area(heights)
        largest_rectangle_bounds(heights)
        self.assertEqual(heights, [3, 1, 4, 5, 4, 2])

    def test_accepts_a_tuple(self):
        self.assertEqual(largest_rectangle_area((3, 1, 4, 5, 4, 2)), 12)

    def test_random_against_reference(self):
        rng = random.Random(82)
        for _ in range(3000):
            heights = [rng.randint(0, rng.choice((1, 3, 9))) for _ in range(rng.randint(0, 10))]
            expected = reference_area(heights)
            for solve in AREA_VERSIONS:
                self.assertEqual(solve(heights), expected, (solve.__name__, heights))

    def test_comparisons_grow_linearly(self):
        n = 3000
        shapes = {
            "increasing": range(n),
            "decreasing": range(n, 0, -1),
            "flat": [5] * n,
            "sawtooth": [i % 50 for i in range(n)],
        }
        for name, shape in shapes.items():
            with self.subTest(shape=name):
                heights = [CountingInt(h) for h in shape]
                CountingInt.count = 0
                largest_rectangle_area(heights)
                self.assertLessEqual(CountingInt.count, 20 * n)

    def test_large_inputs(self):
        n = 100000
        self.assertEqual(largest_rectangle_area([10000] * n), 10000 * n)
        # Height h spans n - h + 1 bars, so the best product is (n / 2) * (n / 2 + 1).
        self.assertEqual(largest_rectangle_area(list(range(1, n + 1))), 50000 * 50001)


class BoundsVariantTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(largest_rectangle_bounds([3, 1, 4, 5, 4, 2]), (12, 2, 5, 4))

    def test_tie_takes_smallest_start(self):
        self.assertEqual(largest_rectangle_bounds([4, 0, 4]), (4, 0, 1, 4))
        # Height 1 over both bars ties with height 2 over bar 1.
        self.assertEqual(largest_rectangle_bounds([1, 2]), (2, 0, 2, 1))

    def test_tie_with_same_start_takes_smallest_end(self):
        self.assertEqual(largest_rectangle_bounds([2, 1]), (2, 0, 1, 2))

    def test_zero_area(self):
        for heights in ([], [0], [0, 0, 0]):
            self.assertEqual(largest_rectangle_bounds(heights), (0, 0, 0, 0))

    def test_equal_bars_report_the_full_run(self):
        self.assertEqual(largest_rectangle_bounds([0, 3, 3, 3]), (9, 1, 4, 3))

    def test_negative_height_raises(self):
        with self.assertRaises(ValueError):
            largest_rectangle_bounds([1, -2])

    def test_random_against_reference(self):
        rng = random.Random(83)
        for _ in range(3000):
            heights = [rng.randint(0, 5) for _ in range(rng.randint(0, 9))]
            self.assertEqual(largest_rectangle_bounds(heights), reference_bounds(heights), heights)


class WeightedVariantTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(largest_rectangle_weighted([2, 3, 1], [4, 1, 10]), 15)

    def test_unit_widths_match_the_base_problem(self):
        for heights, expected in EXAMPLES:
            self.assertEqual(largest_rectangle_weighted(heights, [1] * len(heights)), expected)

    def test_bad_input_raises(self):
        for heights, widths in (
            ([1, 2], [1]),
            ([1], [1, 1]),
            ([], [1]),
            ([1, 2], [1, 0]),
            ([1, 2], [-1, 1]),
            ([1, -2], [1, 1]),
        ):
            with self.subTest(heights=heights, widths=widths):
                with self.assertRaises(ValueError):
                    largest_rectangle_weighted(heights, widths)

    def test_random_against_reference(self):
        rng = random.Random(84)
        for _ in range(2000):
            n = rng.randint(0, 9)
            heights = [rng.randint(0, 6) for _ in range(n)]
            widths = [rng.randint(1, 5) for _ in range(n)]
            self.assertEqual(
                largest_rectangle_weighted(heights, widths),
                reference_area(heights, widths),
                (heights, widths),
            )


class MatrixVariantTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            largest_rectangle_in_matrix([[0, 1, 1, 0], [1, 1, 1, 1], [1, 1, 1, 1]]), 8
        )

    def test_small_and_empty_matrices(self):
        for matrix, expected in (([], 0), ([[]], 0), ([[], []], 0), ([[0]], 0), ([[1]], 1)):
            self.assertEqual(largest_rectangle_in_matrix(matrix), expected)

    def test_zero_resets_a_column(self):
        self.assertEqual(largest_rectangle_in_matrix([[1], [1], [0], [1]]), 2)

    def test_bad_input_raises(self):
        for matrix in ([[1, 1], [1]], [[], [1]], [[2]], [[1], [-1]], [["1"]], [[True]], [[1.0]],
                       [[0, None]]):
            with self.subTest(matrix=matrix):
                with self.assertRaises(ValueError):
                    largest_rectangle_in_matrix(matrix)

    def test_input_is_not_changed(self):
        matrix = [[1, 0], [1, 1]]
        largest_rectangle_in_matrix(matrix)
        self.assertEqual(matrix, [[1, 0], [1, 1]])

    def test_random_against_reference(self):
        rng = random.Random(85)
        for _ in range(400):
            rows, columns = rng.randint(1, 5), rng.randint(1, 5)
            density = rng.choice((0.5, 0.75, 0.9))
            matrix = [[int(rng.random() < density) for _ in range(columns)] for _ in range(rows)]
            self.assertEqual(largest_rectangle_in_matrix(matrix), reference_matrix(matrix), matrix)


class AdversarialTests(unittest.TestCase):
    def test_equal_bars_with_dips_between_them(self):
        # Only the last bar of height 2 sees the full width under the pop rule for equal bars.
        for heights in ([2, 3, 2, 4, 2, 3], [2, 2, 3, 2, 2, 1]):
            with self.subTest(heights=heights):
                self.assertEqual(largest_rectangle_area(heights), reference_area(heights))
                self.assertEqual(largest_rectangle_bounds(heights), reference_bounds(heights))

    def test_ties_between_far_apart_rectangles(self):
        self.assertEqual(largest_rectangle_bounds([0, 6, 0, 3, 3, 0, 2, 2, 2]), (6, 1, 2, 6))
        self.assertEqual(largest_rectangle_bounds([2, 2, 2, 0, 6]), (6, 0, 3, 2))
        # Three rectangles of area 4 share the same start or overlap.
        self.assertEqual(largest_rectangle_bounds([4, 2, 1, 1]), (4, 0, 1, 4))

    def test_variants_on_long_monotone_input(self):
        n = 50000
        best = 25000 * 25001
        up = list(range(1, n + 1))
        self.assertEqual(largest_rectangle_bounds(up), (best, 24999, n, 25000))
        self.assertEqual(largest_rectangle_bounds(up[::-1]), (best, 0, 25000, 25001))
        self.assertEqual(largest_rectangle_weighted(up, [3] * n), 3 * best)

    def test_areas_beyond_64_bits(self):
        big = 10 ** 20
        self.assertEqual(largest_rectangle_area([big, big - 1, big]), 3 * (big - 1))
        self.assertEqual(largest_rectangle_weighted([1, big], [big, big]), big * big)

    def test_every_small_histogram(self):
        for size in range(6):
            for heights in itertools.product(range(4), repeat=size):
                self.assertEqual(largest_rectangle_area(heights), reference_area(heights), heights)
                self.assertEqual(largest_rectangle_bounds(heights), reference_bounds(heights), heights)


class ReviewTests(unittest.TestCase):
    def test_reading_from_the_other_side(self):
        # The pop rule treats equal bars differently from left to right, so a mirrored input
        # must still give the same area. The matrix gives the same area after a transpose.
        rng = random.Random(86)
        for _ in range(500):
            heights = [rng.choice((0, 1, 2, 2, 3)) for _ in range(rng.randint(1, 30))]
            widths = [rng.randint(1, 4) for _ in heights]
            self.assertEqual(
                largest_rectangle_area(heights[::-1]), largest_rectangle_area(heights), heights)
            self.assertEqual(
                largest_rectangle_weighted(heights[::-1], widths[::-1]),
                largest_rectangle_weighted(heights, widths), (heights, widths))
            # The histogram drawn as a matrix of zeros and ones holds the same rectangle.
            rows = [[int(height > level) for height in heights] for level in (2, 1, 0)]
            self.assertEqual(largest_rectangle_in_matrix(rows), largest_rectangle_area(heights))
            columns = [list(column) for column in zip(*rows)]
            self.assertEqual(largest_rectangle_in_matrix(columns), largest_rectangle_area(heights))

    def test_width_counts_bars_that_were_popped_long_before(self):
        # The bar of height 1 spans all 2001 bars, although every other bar left the stack first.
        heights = [2] * 1000 + [1] + [2] * 1000
        for solve in AREA_VERSIONS:
            self.assertEqual(solve(heights), 2001)
            self.assertEqual(solve([5, 1, 5, 1, 5, 1, 5]), 7)
        self.assertEqual(largest_rectangle_bounds([1, 2] * 4 + [1]), (9, 0, 9, 1))


if __name__ == "__main__":
    unittest.main()
