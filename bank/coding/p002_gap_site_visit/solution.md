# Solution: could the van have stopped at the site?

## Clarifying questions

- Can the van move while it is "at the site"? It cannot. A stop is one point, so the path has two driving parts and one parked part.
- Does the edge of the disk count? It does.
- Is the speed limit the only limit? It is. There is no limit on acceleration or turning.
- What if the two fixes already break the speed limit? The result is `"broken"`, because the data or the speed limit must be wrong. This is a different finding from `"ruled_out"`.

## Brute force

Sample many points of the disk and keep the smallest value of `|AP| + |PB|`. A grid with step `h` can miss the best point by about `h`, and each of the two distances changes by at most one meter for each meter of movement, so the length can be wrong by up to about `2h`. An error of `1e-6` meters on a disk of radius 10 would need far too many points.

A better numeric method uses the fact that `|AP| + |PB|` is a convex function of `P`. Two nested ternary searches over the disk then find the minimum. The tests use this method as the oracle.

## Key idea

The set of places and times that a speed-limited object can reach between two fixes is called a space-time prism. Its shadow on the plane is an ellipse with the fixes as foci. The van can park at `P` for `w` seconds exactly when

```text
|AP| + |PB| <= vmax * (T - w)      with T = tb - ta
```

The longest stay is therefore `T - D / vmax`, where `D` is the smallest value of `|AP| + |PB|` over the disk.

There are two cases for `D`.

1. **The straight segment AB touches the disk:** `D = |AB|`, because no path is shorter than the segment.
2. **The segment misses the disk:** The best point is on the circle, on the shorter arc between the directions of A and B from the center. At that point the path reflects like light on a round mirror. The code finds it by bisection on the sign of the slope along the arc.

## Correctness argument

**The condition is exact:** If the van parks at `P`, it drives at least `|AP| + |PB|` meters in at most `T - w` seconds, so the condition is needed. If the condition holds, the van can drive both straight parts at top speed and park for `w` seconds, so it is also enough.

**The bisection starts with the right signs:** At the direction of A, the distance to A has slope zero along the circle, and the distance to B shrinks when the point moves toward B. The slope of the sum is therefore not positive. At the direction of B it is not negative, for the same reason.

**The root is the global minimum:** Take a point `P` inside the arc where the slope is zero, and let `n` be the outward normal at `P`. The unit vectors from `P` to A and to B have opposite parts along the tangent, so their parts along `n` are equal or opposite.

- If the parts along `n` are opposite, `P` is on the segment AB. This is impossible, because the segment misses the disk.
- If both parts are negative, A and B are behind the tangent line at `P`. Since `P` is on the shorter arc, the segment AB crosses the ray from the center through `P`. It crosses the ray before `P`, so the crossing point is inside the disk. This is also impossible.
- If both parts are positive, moving out of the disk is the only way to shorten the path. The path length is convex, so this local condition makes `P` the minimum over the whole disk.

Every root on the arc is therefore the global minimum, and bisection finds it.

## Complexity

The time is O(1) for each query, with 60 bisection steps. The memory is O(1).

## Follow-up answers

1. **Reachable region:** It is the filled ellipse with foci A and B and with `|PA| + |PB| = vmax * T`. The long half-axis is `vmax * T / 2`. The short half-axis is `sqrt((vmax * T)^2 - |AB|^2) / 2`. In Example 3 these are 35 and `sqrt(4900 - 3600) / 2 = 18.03` meters.
2. **A million sites:** Compute the bounding box of the ellipse and ask a spatial index, such as a grid or an R-tree, for the sites that meet it. Then run the exact test on the few sites that remain. A cheap first filter keeps a site only if `|AC| + |CB| - 2r <= vmax * T`. That filter never removes a possible site, because each distance to a point of the disk is at least the distance to the center minus `r`.
3. **Two sites:** Minimize `|AP| + |PQ| + |QB|` with `P` in the first disk and `Q` in the second, for both orders of visit. The sum is still convex, so a convex solver finds the minimum. Two separate single-site tests are not enough, because each one spends the whole budget on its own site.
4. **Errors in the fixes:** Replace each fix by a disk of radius `e`. The shortest path can shrink by at most `2e`, so adding `2e` to the travel budget never rules out a true visit. The answer `"ruled_out"` then stays trustworthy, and `"possible"` becomes a little more common.
5. **Road network:** Run a shortest-path search forward from A and backward to B, with travel times as edge weights. A stop at node `P` is possible when the two times and the stay add up to at most `T`. One-way roads make the backward search necessary.

## Pitfalls

- The nearest point of the disk to A and the nearest point to B are usually different. In Example 3, the van can reach the disk after 32.4 seconds, and it could leave the disk as late as 37.6 seconds. These windows suggest a stop of about 5 seconds, but no single point allows it.
- `"possible"` does not mean that the visit happened. It means that the speed limit alone cannot exclude it.
- The difference between two angles must be brought into the range from -180 to 180 degrees, or the search follows the long arc.
- The slope is also zero at the farthest point of the circle, so bisection must start with the shorter arc.
- An exact comparison of floats rejects a van that needs exactly its top speed.
