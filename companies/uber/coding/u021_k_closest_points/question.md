# u021: K closest points to a target

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes (the second of four rounds) | **Reported month:** Aug 2026 (last asked 16 Aug 2026) | **Mentions:** 1

**Source:** a reported Uber interview (Aug 2026). The full statement, the input format and the limits were available. The source gave no example data and no test cases.

## Problem

You receive $n$ points on a flat plane, a target location $(x_0, y_0)$ and an integer $k$. Return the $k$ points that lie nearest to the target.

Nearness is the squared Euclidean distance $(x - x_0)^2 + (y - y_0)^2$. You may return the points in any order. When several points tie for the last place, any of them is a valid choice.

Expect $k$ to be much smaller than $n$. In the live round the target was the origin $(0, 0)$.

Write `k_closest(points, k, target=(0, 0))`, which returns a list of `(x, y)` pairs.

The written version of the task also fixes a text format. The first line is `n k x0 y0`, and each of the next $n$ lines is `x y`. The output is $k$ lines of `x y`. Write `solve(text)` for that form.

## Examples

All of these examples are mine, because the source gave none.

```text
points = [(1, 3), (-2, 2), (5, 8)],  k = 1, target = (0, 0) -> [(-2, 2)]
points = [(3, 3), (5, -1), (-2, 4)], k = 2, target = (0, 0) -> [(3, 3), (-2, 4)]
points = [(3, 3), (5, -1), (-2, 4)], k = 1, target = (5, 0) -> [(5, -1)]
points = [(1, 0), (0, 1), (-1, 0)],  k = 2, target = (0, 0) -> any two of the three points
points = [(2, 2), (2, 2), (9, 9)],   k = 2, target = (0, 0) -> [(2, 2), (2, 2)]
```

In the first example the squared distances are 10, 8 and 89.

The same first example in the text format:

```text
input:          output:
3 1 0 0         -2 2
1 3
-2 2
5 8
```

## Constraints

The source gives these limits:

- $1 \le k \le n \le 10^6$
- Every coordinate lies in $[-10^9, 10^9]$.
- The solution should be efficient when $k$ is much smaller than $n$.

## Variants

These variants turn the reported interview questions into code. The function names are mine.

1. **A second method, with the partition written out:** After the first solution, the interviewer asked for another approach and then for its partition code.
   - Implement `split_by_distance(points, left, right, pivot_distance, target)`. It rearranges `points[left:right]` so that the closer points come first, then the points exactly at the squared distance `pivot_distance`, then the farther ones. It returns the start and the end of the middle block.
   - Implement `move_k_closest_to_front(points, k, target)`. It reorders the list itself, so that `points[:k]` is a valid answer. The average time must be linear.
2. **Tens of millions of points that keep moving:** Implement the class `MovingPoints(spacing)` with `update(point_id, x, y)`, `remove(point_id)` and `k_nearest(target, k)`. A query must not look at every point in the normal case.
3. **Distance along the roads:** Implement `k_closest_by_road(points, k, target, road_distance)`. The callable `road_distance(target, point)` is a slow routing service, and its answer is never below the straight-line distance. Return an exact answer and avoid calls that cannot matter.

## Follow-ups

The first six come from the source.

1. How large is $k$ compared with $n$, and how does that change your choice?
2. Is there another approach, and can you write its partition step?
3. What changes when the origin becomes the location of any passenger?
4. What do you do with tens of millions of points that keep moving?
5. How do you choose the size of a grid cell?
6. What changes when distance means the road network and not the straight line? Is a straight-line filter still safe?
7. The points arrive as a stream that does not fit in memory. Does your first solution still work? (mine)
8. The points are latitude and longitude pairs. What breaks? (mine)

## Assumptions

- Every coordinate is an integer, and so is the target. A float, a boolean or a string raises `ValueError`.
- `k` must be an integer from 1 to $n$. Any other `k` raises `ValueError`, and so does an empty list of points.
- Equal points count separately, so two copies of one location can fill two places.
- Ties at the last place are broken freely in `k_closest` and `move_k_closest_to_front`. The tests compare distances for this reason.
- A point that sits exactly on the target has distance 0 and is a valid result.
- `k_closest` does not change the caller's list. It accepts any iterable and reads it once.
- `move_k_closest_to_front` changes the list on purpose. It checks all input before it moves anything.
- In `split_by_distance`, `left` is included and `right` is not, and $0 \le left \le right \le n$ must hold. A negative index raises `ValueError`.
- The code accepts coordinates beyond $10^9$, because Python integers do not overflow. Only the road variant relies on the stated limit, because road distances may be floats.
- In `MovingPoints`, an id is an integer of at least 0. A second `update` with the same id moves the point. Removing an unknown id raises `ValueError`.
- `k_nearest` returns ids, nearest first, and the smaller id comes first on a tie. It returns fewer than `k` ids when fewer points exist, because drivers come and go.
- `spacing` is a positive integer. It may change the speed and never the answer.
- `k_closest_by_road` returns the nearest point by road first. Ties may come in any order.
- `road_distance` returns `math.inf` for a point that no road reaches. Such points are left out, so the result can hold fewer than `k` points.
- A road distance that is negative, not a number, or clearly below the straight line raises `ValueError`, because the exact method depends on that bound. The check covers only the points for which the service was called.
- `solve` accepts plain decimal integers with ASCII digits and an optional minus sign. It raises `ValueError` when the number of values does not match `n`.
