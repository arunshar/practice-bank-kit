"""Intersection over union for axis-aligned boxes, with common variants."""

from __future__ import annotations

import math
from typing import Sequence

Number = float  # Integers are accepted too.
Box = Sequence[Number]

# Largest absolute coordinate that the functions accept. It is an int because
# the float 1e150 is slightly less than 10**150 and would reject that integer.
MAX_COORDINATE = 10**150


def _check_number(value: Number, name: str) -> None:
    """Reject booleans, non-numbers, NaN and infinity."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite")


def _check_four(box: Box) -> None:
    """Check that box holds four numbers within the coordinate limit."""
    if not isinstance(box, (tuple, list)) or len(box) != 4:
        raise ValueError("a box must be a tuple or list of four numbers")
    for value in box:
        _check_number(value, "coordinate")
        if abs(value) > MAX_COORDINATE:
            raise ValueError("coordinate is too large")


def _check_corners(box: Box) -> None:
    """Check a corner-format box."""
    _check_four(box)
    if box[0] > box[2] or box[1] > box[3]:
        raise ValueError("a box needs x1 <= x2 and y1 <= y2")


def _areas(first: Box, second: Box, extra: int = 0) -> tuple[Number, Number]:
    """Return (intersection, union) for two checked boxes.

    extra is added to every side length. It is 1 for inclusive pixels.
    """
    ax1, ay1, ax2, ay2 = first
    bx1, by1, bx2, by2 = second

    # Clamp each side by itself. Two negative sides would multiply to a
    # positive number, so clamping the product would be wrong.
    width = max(0, min(ax2, bx2) - max(ax1, bx1) + extra)
    height = max(0, min(ay2, by2) - max(ay1, by1) + extra)
    intersection = width * height

    first_area = (ax2 - ax1 + extra) * (ay2 - ay1 + extra)
    second_area = (bx2 - bx1 + extra) * (by2 - by1 + extra)
    return intersection, first_area + second_area - intersection


def _ratio(intersection: Number, union: Number) -> float:
    """Divide, and define the empty case as 0."""
    return intersection / union if union > 0 else 0.0


def box_iou(first: Box, second: Box) -> float:
    """Return the shared area divided by the covered area of two boxes.

    Boxes are (x1, y1, x2, y2). Return 0.0 when they share no area.
    Raise ValueError for an invalid box.
    """
    _check_corners(first)
    _check_corners(second)
    return _ratio(*_areas(first, second))


def box_iou_center(first: Box, second: Box) -> float:
    """Return the IoU of two boxes given as (center_x, center_y, width, height).

    Raise ValueError for an invalid box or a negative width or height.
    """
    corners = []
    for box in (first, second):
        _check_four(box)
        center_x, center_y, width, height = box
        if width < 0 or height < 0:
            raise ValueError("width and height must not be negative")
        # Doubling every coordinate does not change the IoU, and it avoids the
        # halves. Integer boxes therefore stay exact.
        corners.append(
            (
                2 * center_x - width,
                2 * center_y - height,
                2 * center_x + width,
                2 * center_y + height,
            )
        )
    return _ratio(*_areas(corners[0], corners[1]))


def box_iou_pixels(first: Box, second: Box) -> float:
    """Return the IoU of two integer boxes that include both corner pixels.

    Raise ValueError for an invalid box or a coordinate that is not an integer.
    """
    for box in (first, second):
        _check_corners(box)
        if not all(isinstance(value, int) for value in box):
            raise ValueError("pixel coordinates must be integers")
    return _ratio(*_areas(first, second, extra=1))


def iou_matrix(rows: Sequence[Box], columns: Sequence[Box]) -> list[list[float]]:
    """Return a table whose entry [i][j] is the IoU of rows[i] and columns[j].

    Raise ValueError if any box is invalid.
    """
    # Check each box once, so a bad column box is found even with no rows.
    for box in rows:
        _check_corners(box)
    for box in columns:
        _check_corners(box)
    return [[_ratio(*_areas(row, column)) for column in columns] for row in rows]


def generalized_iou(first: Box, second: Box) -> float:
    """Return IoU - (C - U) / C for two (x1, y1, x2, y2) boxes.

    C is the area of the smallest upright box that holds both inputs, and U is
    the area that the inputs cover. Return 0.0 when C is 0.
    Raise ValueError for an invalid box.
    """
    _check_corners(first)
    _check_corners(second)
    intersection, union = _areas(first, second)
    enclosing = (max(first[2], second[2]) - min(first[0], second[0])) * (
        max(first[3], second[3]) - min(first[1], second[1])
    )
    if enclosing <= 0:
        return 0.0
    return _ratio(intersection, union) - (enclosing - union) / enclosing


def filter_detections(
    boxes: Sequence[Box], scores: Sequence[float], threshold: float
) -> list[int]:
    """Return the indices of the kept boxes, in the order they are kept.

    Boxes are considered from the highest score to the lowest, and equal scores
    are ordered by the smaller index. A box is dropped when its IoU with a box
    that was already kept is greater than threshold.
    Raise ValueError for an invalid box, score or threshold, or when the two
    sequences differ in length.
    """
    if len(boxes) != len(scores):
        raise ValueError("there must be one score per box")
    for box in boxes:
        _check_corners(box)
    for score in scores:
        _check_number(score, "score")
    _check_number(threshold, "threshold")
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be from 0 to 1")

    order = sorted(range(len(boxes)), key=lambda index: (-scores[index], index))
    kept: list[int] = []
    for index in order:
        # Compare with kept boxes only. A dropped box cannot drop another one.
        if all(
            _ratio(*_areas(boxes[index], boxes[other])) <= threshold
            for other in kept
        ):
            kept.append(index)
    return kept
