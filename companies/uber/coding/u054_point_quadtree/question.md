# u054: Quadtree for location points with range query

**Kind:** coding | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** SWE | **Level:** Senior | **Round:** onsite coding, round 1 | **Reported month:** Jun 2026 (last asked 26 Jun 2026) | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Uber interview (Jun 2026). The statement, the text format and the limits were available. The source gave no example data, no hint and no test cases.

## Problem

Build a quadtree that stores points on a plane. A point can be a (longitude, latitude) pair or any other pair of numbers, and each point carries some payload data. A quadtree is a tree of rectangular cells in which a cell that becomes too full is cut into four quadrants.

Write a class `QuadTree(boundary, capacity, max_depth)` with these operations:

- `insert(x, y, data)` adds one point with its payload.
- `query(area)` returns every stored point inside the rectangle `area`.

A rectangle is given as `(min_x, min_y, max_x, max_y)`, and its edges belong to it. In code it is `Rect(min_x, min_y, max_x, max_y)`, with the methods `contains(x, y)` and `intersects(other)`.

`boundary` is the rectangle of the root cell. `capacity` is the largest number of points that a leaf cell may hold before it splits. `max_depth` is the lowest level that a cell may have, and the root has level 0.

Add `len(tree)` and `depth()`, so that you can inspect the tree. `depth()` returns the level of the deepest cell.

The written version of the task also fixes a text format. Write `solve(text)` for it.

- The first line is `min_x min_y max_x max_y capacity`, for the root cell.
- The second line is $m$, the number of operations.
- Each of the next $m$ lines is `INSERT x y data` or `QUERY min_x min_y max_x max_y`.
- Each query produces one line, which is a JSON array of `[x, y, data]` items sorted by `data`.

## Examples

All of these examples are mine, because the source gave none.

```text
boundary = (0, 0, 8, 8), capacity = 2
points   = (1,1,a) (4,4,b) (6,2,c) (8,8,d) (3,7,e) (4,4,f)

query (0, 0, 4, 4)      -> a, b, f     (4,4) lies on a corner of the area
query (4, 4, 8, 8)      -> b, d, f
query (5, 0, 8, 2)      -> c           (6,2) lies on the top edge
query (4, 4, 4, 4)      -> b, f        the area is a single point
query (5, 5, 7, 7)      -> nothing
query (-9, -9, 99, 99)  -> all six points
```

An example in the text format:

```text
input:              output:
0 0 8 8 2           [[1.0, 1.0, "a"], [4.0, 4.0, "f"]]
8                   [[4.0, 4.0, "b"], [8.0, 8.0, "d"], [4.0, 4.0, "f"]]
INSERT 1 1 a        []
INSERT 4 4 f
INSERT 6 2 c
QUERY 0 0 4 4
INSERT 4 4 b
INSERT 8 8 d
QUERY 4 4 8 8
QUERY 5 5 7 7
```

## Constraints

The source gives these limits:

- $1 \le m \le 200000$
- $1 \le capacity \le 100$
- Coordinates are floating-point numbers.
- Every inserted point lies inside the root cell.

## Variants

The source asks the first two only as discussion points. The code forms, the function names and the third variant are mine.

1. **Many points on one spot:** Write `LocationQuadTree`, which has the same interface. Its capacity counts different locations, so any number of points at one location count once.
2. **All points known early:** Write `BalancedPoints(points, capacity)` with `query(area)` and `depth()`. For $n$ points, the depth must be the smallest $d$ with $n \le capacity \cdot 2^d$, wherever the points lie. This structure does not have to be a quadtree.
3. **Moving drivers:** Add `remove(x, y, data)` to `QuadTree`. It deletes one matching point, and the cells afterwards must be the same as if that point had never been added. Then write `MovingPoints(boundary, capacity, max_depth)` with `update(point_id, x, y)`, `remove(point_id)` and `query(area)`.

## Follow-ups

The first four come from the source.

1. What happens when several points have identical coordinates?
2. What happens to the tree when the points cluster in one region, and how do you limit the damage?
3. Which cell owns a point that lies on the line between two quadrants?
4. How do you choose the leaf capacity and the smallest cell size?
5. The points are longitude and latitude. What breaks near the 180 degree meridian and near the poles? (mine)
6. A rider wants the drivers within 2 km, or the nearest 5 drivers. How do you use this tree? (mine)
7. Many threads insert and query at the same time. What do you change? (mine)
8. When would you choose a uniform grid, a geohash or a hexagonal index? (mine)

## Assumptions

- All four edges of a query rectangle and of the root cell are inclusive. The source states this for rectangles.
- The source writes the pair as (latitude, longitude) in one place and as (longitude, latitude) in another. Here $x$ is the longitude, so confirm the order with the interviewer.
- A point on a middle line belongs to exactly one cell, which is the left or the lower one. The source also gives such a point to the first matching child only.
- A rectangle may have zero width or zero height. A minimum above its maximum raises `ValueError`.
- A leaf with exactly `capacity` points does not split. One more point makes it split, unless it is already at `max_depth`.
- A leaf at `max_depth` grows without a limit. A cell also stops splitting when no floating-point number lies between its edges on either axis.
- The default capacity is 4 and the default `max_depth` is 30. Both numbers match the source.
- `insert` returns `True` when it stores the point. It returns `False` for a point outside the root cell and stores nothing. In `solve` such a point raises `ValueError`, because the format promises that it cannot occur.
- Coordinates that compare equal, such as `1` and `1.0`, are the same location. `query` reports the form that was stored there first.
- Equal points are separate entries, even when the payloads are equal too.
- `query` returns `(x, y, data)` tuples in any order. Only `solve` sorts.
- A coordinate must be a finite `int` or `float`. NaN, infinity, booleans and strings raise `ValueError`.
- `remove` returns `False` when no equal point exists. When several equal points exist, it deletes one.
- `MovingPoints.update` returns `False` for a position outside the root cell, and the old position stays.
- In `solve`, `data` is text, so `"10"` sorts before `"9"`. Ties are sorted by $x$ and then by $y$. The payload may contain spaces.
- `solve` accepts plain decimal numbers with ASCII digits, and an exponent is allowed. Numbers print as floats, and `-0` prints as `0.0`. Payload characters outside ASCII print as JSON escapes. Blank lines are skipped, and a wrong operation count raises `ValueError`.
- `solve` does not enforce the two upper limits from the source.
