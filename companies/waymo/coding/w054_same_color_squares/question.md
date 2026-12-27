# w054: Count same-color squares in an unbounded grid

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Waymo interview (May 2026). The source gives a short statement and some notes. It gives no examples, no input format and no limits.

## Problem

A 2-D grid has no maximum size. Some cells are filled, and each filled cell has one color from a small set, for example `A`, `B`, `C` or `D`. The filled cells may be far apart.

Two cells are connected when they share a side and have the same color. A region is a largest possible group of filled cells that are connected, directly or through other cells of the group.

Count the regions that are squares with sides parallel to the grid. A region is a square of side `k` when it is exactly all the cells of some `k` by `k` block.

Write `count_square_regions(cells)`. The argument maps a coordinate pair `(x, y)` to a color string. A coordinate that is not in the map is empty. Return the number of square regions.

## Examples

The source shows no examples. All of these are mine. Each picture lists the rows from `y = 0` downward, `x` grows to the right, and `.` is an empty cell.

| Picture | Result | Reason |
|---|---|---|
| `["AA", "AA"]` | `1` | The four cells form one 2 by 2 square. |
| `["AA", "A."]` | `0` | The region has an L shape. |
| `["AAA", "AAA"]` | `0` | The region is a rectangle that is not a square. |
| `["AAA", "A.A", "AAA"]` | `0` | The region has an empty cell in the middle. |
| `["AAA", "ABA", "AAA"]` | `1` | Only the single `B` cell is a square. |
| `["A.", ".A"]` | `2` | The two cells touch only at a corner, so each is its own region. |
| `["AABB", "AABB", "CDDD"]` | `3` | The `A` block, the `B` block and the `C` cell are squares. The `D` row is not. |

As a map, the first picture is `{(0, 0): "A", (1, 0): "A", (0, 1): "A", (1, 1): "A"}`.

Sparse input: `{(0, 0): "A", (10**12, -10**12): "B"}` gives `2`.

## Constraints

The source states no numeric limits. It says that the grid is unbounded and may be sparse. I chose these.

- The number of filled cells is between 0 and 200000.
- Each coordinate is an integer and may be negative or very large.
- Each color is a non-empty string.

## Variants

The source compares two methods, one over connected groups and one over candidate squares. Variant 1 comes from the second method, read as a different count. Variant 2 is my own practice addition. The signatures and details are mine.

1. **Every square counts:** Count every `k` by `k` block, for every `k` of at least 1, whose cells are all filled with one color. A block inside a larger block counts too, and blocks may overlap. Write `count_all_squares(cells)`. The first picture gives `5`.
2. **Cells arrive one at a time:** Write a class `SquareRegionTracker`. Its method `add(x, y, color)` fills one cell. Its method `count()` returns the number of square regions among the cells added so far. Adding a filled cell again with the same color changes nothing. Adding it with a different color raises `ValueError`.

## Follow-ups

The source lists no follow-ups. These are likely ones that I chose.

1. The interviewer describes a second method that tries candidate squares one by one. When does it do well, and what does it cost?
2. Can you prove that your test for a square is correct?
3. Cells can also be removed or recolored. What changes?
4. The cells do not fit on one machine. How do you split the work?
5. How would you test this without a known answer key?

## Assumptions

- **What counts:** The base problem counts whole regions that are squares. The source's main method checks each connected group, so I chose this reading. The other reading is variant 1. Ask which one the interviewer means.
- **Single cells:** A lone cell whose side neighbors are empty or differently colored is a square of side 1.
- **Corners:** Cells that touch only at a corner are not connected.
- **Empty cells:** An empty cell has no color. It breaks a square and it connects nothing.
- **Colors:** Any non-empty string is a color. The comparison is exact, so `"a"` and `"A"` differ. The code does not limit the set to four letters.
- **Invalid input:** A key that is not a tuple of two integers raises `ValueError`. Booleans are not accepted as integers. A color that is empty or not a string raises `ValueError`.
- **Input:** The function does not change the map.
