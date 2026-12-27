# w016: Count squares formed by line segments

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE | level: not stated | round: phone screen | reported month: Jul 2026, for an interview between Apr and Jun 2026 | mentions: 1 | difficulty: not stated

**Source:** This is a reported Waymo interview (Jul 2026). The interviewer told the problem aloud and used a drawing. The source also has a written version that was rebuilt later, and it supplies the input format, the limits, the duplicate rule and one example.

## Problem

The input has two groups of line segments on a plane. One group is vertical and the other is horizontal. Each segment comes as two endpoints, and the endpoints can be in either order.

Return the number of axis-aligned squares that the segments form. The middle cell of a `#` drawing is one such square. The lines can run past its corners.

A square is given by two x values `x1 < x2` and two y values `y1 < y2` that meet all of these conditions:

- The width equals the height, so `x2 - x1 == y2 - y1`.
- The vertical segments on the line `x = x1` cover every point from `y1` to `y2`. The same holds on the line `x = x2`.
- The horizontal segments on the line `y = y1` cover every point from `x1` to `x2`. The same holds on the line `y = y2`.

Count each geometric square once. Repeated or overlapping segments do not add to the count.

**Function to write:** `count_squares(vertical, horizontal) -> int`, where each segment is a tuple `(x1, y1, x2, y2)`.

**Text format:** The source also gives a text form. The first line is `n m`. The next `n` lines are vertical segments and the last `m` lines are horizontal segments, each written as `x1 y1 x2 y2`. The output is one integer. The function `solve_text(text) -> str` handles this form.

## Examples

Example 1 comes from the source. Examples 2 to 5 were written for this bank.

**Example 1 (source):** The answer is `1`, and the square has side length 2.

```
2 2
0 0 0 2
2 0 2 2
0 0 2 0
0 2 2 2
```

**Example 2:** `vertical = [(1,0,1,3), (2,3,2,0)]` and `horizontal = [(0,1,3,1), (3,2,0,2)]`. This is a `#` shape, and the answer is `1`.

**Example 3:** `vertical = [(0,0,0,2), (1,0,1,2), (2,0,2,2)]` and `horizontal = [(0,0,2,0), (0,1,2,1), (0,2,2,2)]`. The answer is `5`, from four squares of side 1 and one square of side 2.

**Example 4:** `vertical = [(0,0,0,1), (0,2,0,1), (2,0,2,2), (2,0,2,2)]` and `horizontal = [(0,0,2,0), (0,2,2,2)]`. The answer is `1`. Two pieces that touch at `(0, 1)` cover the left side together, and the right side is given twice.

**Example 5:** `vertical = [(0,0,0,1), (0,2,0,3), (3,0,3,3)]` and `horizontal = [(0,0,3,0), (0,3,3,3)]`. The answer is `0`, because the left side has a gap between `y = 1` and `y = 2`.

## Constraints

- `1 <= n, m <= 500`
- Coordinates are integers from `-10^9` to `10^9`.
- Every vertical segment has equal x values, and every horizontal segment has equal y values.

## Variants

The source only names variants 1 and 2 as related problems. Their exact contracts here, and all of variants 3 and 4, were written for this bank.

1. **Detect squares:** Write a class `SquareDetector` with `add(point)` and `count(point)`. The count is the number of ways that three stored points and the query point form an axis-aligned square with positive area. Copies of a stored point count as different ways. The query point itself is not stored.
2. **Minimum area rectangle:** Write `min_area_rectangle(points)`. It returns the smallest positive area of an axis-aligned rectangle whose four corners are all given points, or `0` when there is none.
3. **One segment per side:** Write `count_squares_without_joining(vertical, horizontal)`. Now each side must lie inside one single segment, so two touching pieces cannot form a side. Example 4 gives `0` under this rule, and the other examples keep their answers.
4. **List the squares:** Write `list_squares(vertical, horizontal)`. It returns the squares as sorted tuples `(left, bottom, right, top)`.

## Follow-ups

1. **Faster matching (source):** Can you find the matching segments and their intersections more quickly? The helper `intersection_points(vertical, horizontal)` returns the distinct shared points sorted by x and then by y.
2. **Dense input (this bank):** Suppose all 500 by 500 lines cross. How many squares are there, and can you count them without visiting each one?
3. **Measured data (this bank):** Suppose the segments come from a sensor, so the coordinates are floats and the lines are a little off. What changes?
4. **Short on time (this bank):** Suppose 15 minutes are left when you begin to code. What do you write first, and which tests do you run? The reported candidate was in this position after a long discussion.

## Assumptions

The spoken problem did not settle most of these points. The first three choices follow the rebuilt version in the source, and the rest are choices made for this bank.

- **Duplicates:** Each geometric square counts once, whatever the number of segments that cover its sides.
- **Joined pieces:** Several segments on one line can cover a side together.
- **Touching ends:** Segments include their endpoints. Two pieces that share an endpoint leave no gap, and two segments that meet only at endpoints still intersect.
- **Gaps:** Coverage is on the real line. Pieces `[0, 1]` and `[2, 3]` do not join, although their ends are neighboring integers.
- **Lines inside a square:** Other segments may cross the inside of a square, and it still counts.
- **Zero length:** A segment whose two endpoints are equal is allowed. It covers one point, so it can create an intersection point but it cannot create a square. A square needs a side length above 0.
- **Collinear segments:** A horizontal segment never helps to cover a vertical side, and the reverse also holds.
- **Empty input:** The functions accept empty lists and return `0` or an empty list, although the stated limits begin at 1. The code does not enforce the upper limits.
- **Bad input:** The functions raise `ValueError` for a segment with the wrong direction, the wrong length or a coordinate that is not an integer. The text form accepts only the ten ASCII digits with an optional sign, and its token count must match `n` and `m`.
