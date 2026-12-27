# m080: Intersection over union of two boxes

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Difficulty:** easy
- **Roles:** The source does not state a role.
- **Level:** The source does not state a level.
- **Round:** The source does not state a round.
- **Reported month:** The source does not state a month.
- **Mentions:** 1
- **Source:** a reported Meta interview (month not stated)

Only the title of this problem was available. The statement below is the standard form of the problem in our own words. All examples, constraints, variants and follow-ups are ours, so expect the real wording to differ.

## Problem

You receive two rectangles whose sides are parallel to the axes. Each one is given as `(x1, y1, x2, y2)`, where `(x1, y1)` is the corner with the smaller coordinates and `(x2, y2)` is the corner with the larger coordinates.

Return their intersection over union (IoU). This is the area that both boxes cover, divided by the area that at least one box covers. The result is a number from 0 to 1.

Return 0 when the boxes share no area. The function must also return a sensible value when a box has zero area.

Write `box_iou(first, second)`.

## Examples

The source gives no examples. These are all ours.

| # | First box | Second box | Shared area | Covered area | IoU |
|---|---|---|---|---|---|
| 1 | `(0, 0, 2, 2)` | `(1, 1, 3, 3)` | 1 | 7 | 1/7, about 0.142857 |
| 2 | `(0, 0, 4, 4)` | `(0, 0, 4, 4)` | 16 | 16 | 1 |
| 3 | `(0, 0, 1, 1)` | `(2, 2, 3, 3)` | 0 | 2 | 0 |
| 4 | `(0, 0, 1, 1)` | `(1, 0, 2, 1)` | 0 | 2 | 0 |
| 5 | `(0, 0, 4, 4)` | `(1, 1, 3, 3)` | 4 | 16 | 0.25 |
| 6 | `(1, 1, 1, 1)` | `(1, 1, 1, 1)` | 0 | 0 | 0 |

The boxes in example 4 touch along one edge. Both boxes in example 6 are the same single point.

## Constraints

These limits are ours.

- Coordinates are integers or finite floats, and they may be negative.
- The absolute value of each given number is at most $10^{150}$.
- Every box satisfies `x1 <= x2` and `y1 <= y2`. Raise `ValueError` for any other box.

## Variants

The source lists no variants. These are common changes to the problem, and we chose them.

1. **Center format:** Each box is `(center_x, center_y, width, height)`. Write `box_iou_center(first, second)`. The boxes `(1, 1, 2, 2)` and `(2, 2, 2, 2)` give 1/7.
2. **Inclusive pixels:** Each box holds integer pixel indices, and both corner pixels belong to the box. The box `(0, 0, 1, 1)` covers four pixels. Write `box_iou_pixels(first, second)`. The boxes `(0, 0, 1, 1)` and `(1, 1, 2, 2)` give 1/7.
3. **All pairs:** You receive two lists of boxes. Write `iou_matrix(rows, columns)`, which returns the IoU of every row box with every column box.
4. **Score for separated boxes:** Write `generalized_iou(first, second)`. Let $C$ be the area of the smallest upright box that holds both inputs, and let $U$ be the area that the inputs cover. Return $\text{IoU} - (C - U)/C$. The boxes in example 1 give $-5/63$, and the boxes in example 3 give $-7/9$.

## Follow-ups

The source lists no follow-ups. These are likely ones, and we chose them.

1. A detector returns many boxes with scores. Write `filter_detections(boxes, scores, threshold)`. Consider boxes from the highest score to the lowest. Keep a box unless its IoU with a box that you already kept is greater than the threshold. Return the kept indices in the order you kept them. With boxes `(0, 0, 4, 4)`, `(0, 0, 4, 3)`, `(5, 5, 6, 6)`, scores `0.9, 0.8, 0.7` and threshold `0.5`, the result is `[0, 2]`.
2. How would you compute the all-pairs version quickly for thousands of boxes?
3. What changes for boxes in three dimensions?
4. What changes when the boxes can be rotated?
5. Why is plain IoU a weak training loss for boxes that do not overlap?
6. Which numeric problems can occur with floats or fixed-width integers?

## Assumptions

- **Format:** A box is a tuple or list of four corner coordinates. The source does not give the format, so confirm it before you code.
- **Axis direction:** The y axis may point up or down. Only `y1 <= y2` matters.
- **Reversed corners:** The function raises `ValueError` and does not swap them, because a reversed box usually means a bug in the caller.
- **Touching:** Boxes that share only an edge or a corner have IoU 0. In the inclusive pixel variant, boxes that share a pixel do overlap.
- **Zero size:** A zero-width or zero-height box is valid and has area 0. Its IoU with any box is 0, and this includes an identical copy of itself.
- **Zero enclosing area:** `generalized_iou` returns 0 when the enclosing box has area 0.
- **Bad values:** Booleans, non-numbers, NaN, infinity and a wrong number of coordinates raise `ValueError`. The pixel variant also rejects floats.
- **Center format:** A negative width or height raises `ValueError`. Zero is allowed.
- **Empty lists:** `iou_matrix` returns `[]` for no rows, and one empty list per row for no columns.
- **Filter ties:** Equal scores are ordered by the smaller index. A box whose IoU equals the threshold is kept.
- **Filter inputs:** The threshold must lie from 0 to 1. Scores must be finite numbers, and there must be one per box.
- **Precision:** Results are ordinary floats. A box so small that its area rounds to 0 is treated as a zero-area box. A float box that is tiny compared with its distance from the origin can also lose its size to rounding.
