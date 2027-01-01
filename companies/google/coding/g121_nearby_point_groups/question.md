# g121: Count clusters of 2D points that are linked within a radius

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level not stated, round phone screen (45 minutes), last asked August 2026, mentions 2, difficulty medium.

**Source:** a reported Google interview (Aug 2026). The mention count is the number of related discussions listed on the page. One dates from June 2026 and the other from August 2026. The page rates the frequency as low. It gives the rules and no worked example.

## Problem

You get a list of points in the plane and a radius `r`. Two points are linked when the straight-line distance between them is at most `r`. Links carry over. If A is linked to B, and B is linked to C, then all three points are in the same cluster, even when A and C are far apart.

Return the number of clusters. A point with no links is a cluster by itself.

The function to write is `count_point_clusters(points: Sequence[Sequence[int]], radius: int) -> int`. The name is mine.

## Examples

The source shows no examples. These are mine.

| # | points | radius | output | reason |
|---|---|---|---|---|
| 1 | `[(0, 0), (4, 0), (8, 0)]` | 5 | 1 | The two ends are 8 apart, and the middle point links them. |
| 2 | `[(0, 0), (4, 0), (8, 0)]` | 3 | 3 | No two points are close enough. |
| 3 | `[(0, 0), (3, 4)]` | 5 | 1 | The distance is exactly 5, which counts as linked. |
| 4 | `[(0, 0), (1, 1)]` | 1 | 2 | The distance is about 1.41. |
| 5 | `[(2, 2), (2, 2), (2, 3)]` | 0 | 2 | Two points at the same place are linked even with radius 0. |
| 6 | `[(0, 0), (10, 0), (1, 0), (11, 0), (5, 9)]` | 1 | 3 | Two pairs are linked, and the last point is alone. |

## Constraints

The source gives no limits on the number of points or on the coordinates. Ask for them, because they decide how much work you can afford.

## Variants

The source asks only for the number of clusters. This variant is mine, for practice.

1. **Return the clusters:** Write `list_point_clusters(points, radius)`, which returns the point indexes of each cluster. Example 6 gives `[[0, 2], [1, 3], [4]]`.

## Follow-ups

Question 1 comes from the source. The others are mine, for practice.

1. There are very many points. How do you avoid comparing every pair?
2. Points arrive one at a time, and the count is needed after each one. Write the class `PointClusters(radius)` with the method `add(x, y)`, which returns the new count, and the property `count`. With radius 2, adding the points with `y = 0` and `x = 0, 4, 9, 2, 2` returns 1, 2, 3, 2 and 2.
3. The points stay the same, and the count is needed for many radii. Write `cluster_counts_for_radii(points, radii)`. For the points `(0, 0), (3, 4), (3, 6), (20, 0)` and the radii 0, 1, 2, 4, 5, 17 and 18, the answers are 4, 4, 3, 3, 2, 2 and 1.
4. The coordinates are floating-point numbers. What can go wrong?
5. Points can also be removed. What changes?
6. A thin chain of points joins two large groups, and the product team does not want that. What would you suggest?

## Assumptions

- **Number type:** The coordinates and the radius are integers of any size, so every comparison is exact. The source does not state the type.
- **Radius:** It is at least 0.
- **Repeated points:** Each list entry is its own point. Two entries at the same place are at distance 0, so they are linked.
- **No points:** The answer is 0, and the list of clusters is empty.
- **Order of the list:** Indexes rise inside a cluster, and clusters are ordered by their smallest index.
- **Bad input:** A point that is not a pair of integers, or a radius that is not an integer of at least 0, raises `ValueError`.
