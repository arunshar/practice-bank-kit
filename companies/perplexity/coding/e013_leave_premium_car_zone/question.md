# e013: Path out of a premium rental-car zone

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** not stated, 60 minutes | **Difficulty:** untagged in the source, medium (my estimate) | **Reported month:** not shown | **Mentions:** 1

**Source:** a reported Perplexity interview (month not shown). Only a short summary was available. The signatures, the limits and all the examples below are ours.

## Problem

A rental-car company marks part of the map as a premium zone. A driver stands at a point given as (longitude, latitude) in degrees. You cannot see the shape of the zone. You can only call `in_zone(point)`, which returns whether one point lies inside it.

Return a path that leads the driver out of the zone.

Our concrete version uses this signature:

```python
escape_path(start, in_zone, step=0.001, max_checks=100_000, diagonals=False)
```

- One move changes the longitude or the latitude by exactly `step` degrees.
- The path is a list of points. It begins with `start`, every point before the last is inside the zone, and the last point is outside.
- Return a path with the fewest moves.
- Return `None` when every point that the moves can reach is inside the zone.
- Raise `SearchLimitReached` when more than `max_checks` calls to `in_zone` would be needed.

## Examples

The source gave no examples. These are ours, and each uses `step=1.0`.

| Start | Zone | Result |
|---|---|---|
| (5.0, 5.0) | nothing is inside | [(5.0, 5.0)] |
| (0.0, 0.0) | longitude -3 to 1 and latitude -3 to 3, edges included | [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)] |
| (179.0, 0.0) | longitude at least 178, latitude -5 to 5 | [(179.0, 0.0), (-180.0, 0.0)] |
| (0.0, 0.0) | the points (0, 0), (0, 1), (1, 1) and also (1, 0), (0, -1), (-1, 0), (-1, 1), (0, 2) | a path with 2 moves, such as one that ends at (1.0, -1.0) |

## Constraints

- The source states no limits. We choose the ones below.
- Longitude is from -180 to 180, and latitude is from -90 to 90.
- `step` is from 0.000001 to 90, and a whole number of steps must fit in 360 degrees.
- `max_checks` is a whole number of at least 1.
- A call to `in_zone` may be a network request, so the number of calls matters more than local work.

## Variants

The source reports the first variant. The other three are ours, and the source's topic labels suggest the second.

1. **One coordinate:** `any_outside_point(start, in_zone, step, max_checks)` returns any single point outside the zone. It need not be the nearest one, so use few calls.
2. **Geohash cells:** `escape_geohashes(start, in_zone, precision, max_checks)` returns the path as geohash codes. One move goes to a cell that shares an edge. The start cell is judged by `start`, and every other cell is judged by its center.
3. **Shortest in meters:** `shortest_escape_path(start, in_zone, step, max_checks, diagonals, can_move)` minimizes the ground distance. An optional `can_move(a, b)` says whether the car may drive from one point to the next.
4. **Close to the edge:** `tighten_exit(inside, outside, in_zone, tolerance)` takes one point on each side and returns an outside point within `tolerance` degrees of an inside point.

## Follow-ups

The source gave no follow-ups. These are the ones that we expect.

1. How do you choose the step, and what can a grid miss?
2. Each `in_zone` call takes 50 ms. How do you make the search fast?
3. What changes if you are given the zone as a polygon?
4. How would you make the driver follow real roads?
5. Thousands of drivers ask at once. What do you share between requests?

## Assumptions

- **Order of coordinates:** a point is (longitude, latitude), in that order.
- **Start outside:** the answer is a path that holds only `start`, after one call.
- **Edge of the zone:** `in_zone` alone decides whether a point on the edge is inside. The code never guesses.
- **Shortest:** the base problem counts moves. Variant 3 counts meters.
- **Ground distance:** the Earth counts as a sphere, and the distance follows its surface.
- **Ties:** any shortest path is valid. When several neighbors of the start are outside, our code returns the first one in the order north, east, south, west, and then the diagonals.
- **Roads:** the base problem ignores roads.
- **Between points:** only the listed points are checked. A segment between two inside points may cross a gap in the zone.
- **Longitude 180:** longitude wraps. A new point uses the range from -180 up to but not including 180, and `start` is returned exactly as given.
- **Poles:** no move goes past latitude 90 or -90. A pole is treated as an ordinary row of the grid.
- **Limit:** the call for `start` counts. An answer found on call number `max_checks` is still returned.
- **Rounding:** new grid points are rounded to 9 decimals, which is about 0.1 mm.
- **Stable zone:** `in_zone` gives the same answer for the same point during one search.
- **Bad input:** a value outside its range, or one that is not finite, raises `ValueError`.
- **Exact half turn:** `tighten_exit` goes west when its two points are exactly 180 degrees of longitude apart.
