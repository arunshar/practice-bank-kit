"""Tests for m080. Run: practicebank test m080 --target solution"""

import random
import unittest

from solution import (
    MAX_COORDINATE,
    box_iou,
    box_iou_center,
    box_iou_pixels,
    filter_detections,
    generalized_iou,
    iou_matrix,
)

BAD_BOXES = [
    (2, 0, 1, 1),
    (0, 2, 1, 1),
    (0, 0, 1),
    (0, 0, 1, 1, 1),
    (0, 0, float("nan"), 1),
    (0, 0, float("inf"), 1),
    (float("-inf"), 0, 1, 1),
    (0, 0, "1", 1),
    (0, 0, True, 1),
    (0, 0, 10**400, 1),
    (0, 0, 1, 1e151),
    None,
    "0011",
]


def cells(box):
    """Unit cells covered by an integer box with exclusive far edges."""
    x1, y1, x2, y2 = box
    return {(x, y) for x in range(x1, x2) for y in range(y1, y2)}


def pixels(box):
    """Pixels covered by an integer box with inclusive far edges."""
    x1, y1, x2, y2 = box
    return cells((x1, y1, x2 + 1, y2 + 1))


def set_iou(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def random_box(rng, low=-5, high=5):
    x1, x2 = sorted(rng.randint(low, high) for _ in range(2))
    y1, y2 = sorted(rng.randint(low, high) for _ in range(2))
    return (x1, y1, x2, y2)


def brute_filter(boxes, scores, threshold):
    """Repeatedly take the best remaining box and delete what it covers."""
    left = list(range(len(boxes)))
    kept = []
    while left:
        best = left[0]
        for index in left:
            if scores[index] > scores[best]:
                best = index
        kept.append(best)
        left = [
            i
            for i in left
            if i != best
            and set_iou(cells(boxes[i]), cells(boxes[best])) <= threshold
        ]
    return kept


class BoxIouTest(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ((0, 0, 2, 2), (1, 1, 3, 3), 1 / 7),
            ((0, 0, 4, 4), (0, 0, 4, 4), 1),
            ((0, 0, 1, 1), (2, 2, 3, 3), 0),
            ((0, 0, 1, 1), (1, 0, 2, 1), 0),
            ((0, 0, 4, 4), (1, 1, 3, 3), 0.25),
            ((1, 1, 1, 1), (1, 1, 1, 1), 0),
        ]
        for first, second, expected in cases:
            with self.subTest(first=first, second=second):
                self.assertAlmostEqual(box_iou(first, second), expected)
                self.assertAlmostEqual(box_iou(second, first), expected)

    def test_touching_at_corner_is_zero(self):
        self.assertEqual(box_iou((0, 0, 1, 1), (1, 1, 2, 2)), 0)

    def test_separated_on_one_axis_only(self):
        self.assertEqual(box_iou((0, 0, 2, 2), (5, 0, 7, 2)), 0)
        self.assertEqual(box_iou((0, 0, 2, 2), (0, 5, 2, 7)), 0)

    def test_zero_size_boxes(self):
        self.assertEqual(box_iou((1, 1, 1, 1), (0, 0, 2, 2)), 0)
        self.assertEqual(box_iou((0, 1, 2, 1), (0, 1, 2, 1)), 0)
        self.assertEqual(box_iou((1, 0, 1, 2), (0, 0, 2, 2)), 0)

    def test_floats_negatives_and_lists(self):
        self.assertAlmostEqual(
            box_iou([-1.5, -1.5, 0.5, 0.5], [-0.5, -0.5, 1.5, 1.5]), 1 / 7
        )

    def test_extreme_coordinates(self):
        big = MAX_COORDINATE
        whole = (-big, -big, big, big)
        self.assertEqual(box_iou(whole, whole), 1)
        self.assertAlmostEqual(box_iou(whole, (0.0, -big, big, big)), 0.5)
        self.assertEqual(box_iou((0, 0, 1e-200, 1e-200), (0, 0, 1e-200, 1e-200)), 0)

    def test_integer_coordinates_at_the_limit(self):
        big = 10**150
        self.assertEqual(box_iou((-big, 0, big, 1), (-big, 0, big, 1)), 1)
        self.assertAlmostEqual(box_iou((-big, 0, big, 1), (0, 0, big, 1)), 0.5)
        with self.assertRaises(ValueError):
            box_iou((0, 0, big + 1, 1), (0, 0, 1, 1))

    def test_large_integers_are_exact(self):
        far = 10**17
        self.assertAlmostEqual(
            box_iou((far, far, far + 2, far + 2), (far + 1, far + 1, far + 3, far + 3)),
            1 / 7,
        )

    def test_bad_boxes(self):
        good = (0, 0, 1, 1)
        for bad in BAD_BOXES:
            with self.subTest(bad=bad):
                for function in (box_iou, box_iou_pixels, generalized_iou):
                    with self.assertRaises(ValueError):
                        function(bad, good)
                    with self.assertRaises(ValueError):
                        function(good, bad)

    def test_random_against_cell_count(self):
        rng = random.Random(80)
        for _ in range(3000):
            a, b = random_box(rng), random_box(rng)
            self.assertAlmostEqual(box_iou(a, b), set_iou(cells(a), cells(b)), msg=(a, b))

    def test_random_float_properties(self):
        rng = random.Random(81)
        for _ in range(3000):
            boxes = []
            for _ in range(2):
                x1, x2 = sorted(rng.uniform(-1, 1) for _ in range(2))
                y1, y2 = sorted(rng.uniform(-1, 1) for _ in range(2))
                boxes.append((x1, y1, x2, y2))
            value = box_iou(*boxes)
            self.assertGreaterEqual(value, 0)
            self.assertLessEqual(value, 1)
            self.assertEqual(value, box_iou(boxes[1], boxes[0]))


class VariantTest(unittest.TestCase):
    def test_center_format(self):
        self.assertAlmostEqual(box_iou_center((1, 1, 2, 2), (2, 2, 2, 2)), 1 / 7)
        # Odd sizes need half units, and width differs from height.
        self.assertAlmostEqual(box_iou_center((0, 0, 3, 1), (1, 0, 3, 1)), 0.5)
        self.assertEqual(box_iou_center((0, 0, 0, 0), (0, 0, 0, 0)), 0)

    def test_center_format_far_from_the_origin(self):
        # Halves such as 10**17 - 0.5 do not exist as 64-bit floats.
        far = 10**17
        self.assertEqual(box_iou_center((far, 0, 1, 1), (far, 0, 1, 1)), 1)
        self.assertAlmostEqual(
            box_iou_center((far, far, 2, 2), (far + 1, far + 1, 2, 2)), 1 / 7
        )
        big = 1e150
        whole = (big, -big, big, big)
        self.assertEqual(box_iou_center(whole, whole), 1)

    def test_center_format_matches_corners(self):
        rng = random.Random(86)
        for _ in range(1000):
            a, b = random_box(rng), random_box(rng)
            centers = [
                ((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)
                for x1, y1, x2, y2 in (a, b)
            ]
            self.assertAlmostEqual(
                box_iou_center(*centers), set_iou(cells(a), cells(b)), msg=(a, b)
            )

    def test_center_format_errors(self):
        bad_boxes = [(0, 0, -1, 1), (0, 0, 1, -1), (0, 0, 1), (0, 0, float("nan"), 1)]
        for bad in bad_boxes:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    box_iou_center(bad, (0, 0, 1, 1))
                with self.assertRaises(ValueError):
                    box_iou_center((0, 0, 1, 1), bad)

    def test_pixels(self):
        self.assertAlmostEqual(box_iou_pixels((0, 0, 1, 1), (1, 1, 2, 2)), 1 / 7)
        self.assertEqual(box_iou_pixels((3, 3, 3, 3), (3, 3, 3, 3)), 1)
        self.assertEqual(box_iou_pixels((0, 0, 1, 1), (2, 0, 3, 1)), 0)
        with self.assertRaises(ValueError):
            box_iou_pixels((0, 0, 1.0, 1), (0, 0, 1, 1))

    def test_pixels_random(self):
        rng = random.Random(82)
        for _ in range(2000):
            a, b = random_box(rng), random_box(rng)
            self.assertAlmostEqual(
                box_iou_pixels(a, b), set_iou(pixels(a), pixels(b)), msg=(a, b)
            )

    def test_matrix(self):
        rng = random.Random(83)
        rows = [random_box(rng) for _ in range(7)]
        columns = [random_box(rng) for _ in range(4)]
        result = iou_matrix(rows, columns)
        self.assertEqual([len(line) for line in result], [4] * 7)
        for i, row in enumerate(rows):
            for j, column in enumerate(columns):
                self.assertAlmostEqual(result[i][j], set_iou(cells(row), cells(column)))

    def test_matrix_empty_and_errors(self):
        good, bad = (0, 0, 1, 1), (1, 0, 0, 1)
        self.assertEqual(iou_matrix([], [good]), [])
        self.assertEqual(iou_matrix([good, good], []), [[], []])
        for rows, columns in (([bad], []), ([], [bad]), ([good], [good, bad])):
            with self.assertRaises(ValueError):
                iou_matrix(rows, columns)

    def test_generalized_examples(self):
        self.assertAlmostEqual(generalized_iou((0, 0, 2, 2), (1, 1, 3, 3)), -5 / 63)
        self.assertAlmostEqual(generalized_iou((0, 0, 1, 1), (2, 2, 3, 3)), -7 / 9)
        self.assertEqual(generalized_iou((0, 0, 2, 2), (0, 0, 2, 2)), 1)
        self.assertEqual(generalized_iou((1, 1, 1, 1), (1, 1, 1, 1)), 0)
        # Two different points still span an enclosing box, which is all empty.
        self.assertEqual(generalized_iou((0, 0, 0, 0), (1, 1, 1, 1)), -1)

    def test_generalized_random(self):
        rng = random.Random(84)
        for _ in range(2000):
            a, b = random_box(rng), random_box(rng)
            xs, ys = (a[0], a[2], b[0], b[2]), (a[1], a[3], b[1], b[3])
            hull = len(cells((min(xs), min(ys), max(xs), max(ys))))
            union = len(cells(a) | cells(b))
            expected = 0.0
            if hull:
                expected = set_iou(cells(a), cells(b)) - (hull - union) / hull
            self.assertAlmostEqual(generalized_iou(a, b), expected, msg=(a, b))


class FilterTest(unittest.TestCase):
    def test_question_example(self):
        boxes = [(0, 0, 4, 4), (0, 0, 4, 3), (5, 5, 6, 6)]
        self.assertEqual(filter_detections(boxes, [0.9, 0.8, 0.7], 0.5), [0, 2])

    def test_dropped_box_does_not_drop_others(self):
        # Neighbors have IoU 0.6, and the outer pair has IoU 1/3.
        boxes = [(0, 0, 4, 1), (1, 0, 5, 1), (2, 0, 6, 1)]
        self.assertEqual(filter_detections(boxes, [3, 2, 1], 0.5), [0, 2])
        self.assertEqual(filter_detections(boxes, [2, 3, 1], 0.5), [1])

    def test_threshold_is_strict(self):
        boxes = [(0, 0, 2, 1), (0, 0, 1, 1)]  # IoU is exactly 0.5.
        self.assertEqual(filter_detections(boxes, [2, 1], 0.5), [0, 1])
        self.assertEqual(filter_detections(boxes, [2, 1], 0.49), [0])

    def test_threshold_ends(self):
        same = [(0, 0, 1, 1)] * 3
        self.assertEqual(filter_detections(same, [1, 1, 1], 1), [0, 1, 2])
        self.assertEqual(filter_detections(same, [1, 1, 1], 0), [0])

    def test_equal_scores_use_smaller_index(self):
        same = [(0, 0, 1, 1)] * 3
        self.assertEqual(filter_detections(same, [1, 5, 5], 0.5), [1])

    def test_empty(self):
        self.assertEqual(filter_detections([], [], 0.5), [])

    def test_errors(self):
        good = (0, 0, 1, 1)
        nan = float("nan")
        cases = [
            ([good], [], 0.5),
            ([good], [nan], 0.5),
            ([good], ["1"], 0.5),
            ([good], [1], -0.1),
            ([good], [1], 1.1),
            ([good], [1], nan),
            ([(1, 0, 0, 1)], [1], 0.5),
        ]
        for boxes, scores, threshold in cases:
            with self.subTest(boxes=boxes, scores=scores, threshold=threshold):
                with self.assertRaises(ValueError):
                    filter_detections(boxes, scores, threshold)

    def test_random_against_brute_force(self):
        rng = random.Random(85)
        for _ in range(400):
            count = rng.randint(0, 9)
            boxes = [random_box(rng, 0, 5) for _ in range(count)]
            scores = [rng.randint(-3, 3) for _ in range(count)]
            threshold = rng.choice([0, 0.25, 0.5, 0.75, 1])
            self.assertEqual(
                filter_detections(boxes, scores, threshold),
                brute_filter(boxes, scores, threshold),
            )


if __name__ == "__main__":
    unittest.main()
