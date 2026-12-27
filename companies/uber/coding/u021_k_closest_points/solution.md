# u021 solution: K closest points to a target

**Clarifying questions:**

- How large is $k$ compared with $n$? The reported answer was that $k$ is much smaller. That answer favors a method that stores only $k$ points.
- Does the output order matter, and how are ties handled? The order is free, and any choice among tied points is valid.
- Are the coordinates integers? With values up to $10^9$ the squared distance reaches $8 \cdot 10^{18}$, so I keep integers and never take a square root.
- May I reorder the input list? The second method needs that, or it needs a copy.
- Is this one query on fixed data, or many queries on moving data? The second case calls for an index.

**Brute force:** Sort all points by squared distance and take the first $k$. This costs $O(n \log n)$ time and $O(n)$ space. It orders all $n$ points, although the question asks only for a set of $k$.

**Optimal approach:** Keep the best $k$ points seen so far in a max-heap ordered by distance.

1. The root of the heap is the farthest point that is still kept.
2. Push each point until the heap holds $k$ points.
3. After that, compare each new point with the root. Replace the root only when the new point is strictly closer.

The key insight is that a new point has to beat only the worst kept point. If it fails that test, then $k$ points are at least as close, so it can be dropped for good. Python's `heapq` is a min-heap, so the code stores negated distances.

The second method is quickselect. It picks a random pivot point and splits the window into closer, equal and farther blocks. Those blocks are then in their final places, so the cut at position $k$ lies in only one of them. The search continues in that block and drops the rest. If the cut falls inside the equal block, the work is done.

The partition is the part that the interviewer asked to see:

```python
equal_start, scan, farther_start = left, left, right
while scan < farther_start:
    distance = squared_distance(points[scan], target)
    if distance < pivot_distance:
        points[scan], points[equal_start] = points[equal_start], points[scan]
        equal_start += 1
        scan += 1
    elif distance > pivot_distance:
        farther_start -= 1
        points[scan], points[farther_start] = points[farther_start], points[scan]
    else:
        scan += 1
```

**Why it is optimal:** For $k < n$, a correct algorithm must read all $n$ points. Suppose that it skips one point $p$.

- If the output leaves $p$ out, place $p$ on the target and all other points away from it. The output is then wrong.
- If the output contains $p$, place $p$ farther away than every other point. Some point outside the output is then strictly closer, so the output is wrong.

This gives a lower bound of $\Omega(n)$ time. Quickselect meets it on average. With probability at least $1/2$ a random pivot leaves at most $3/4$ of the window, so the expected work is at most $2n(1 + 3/4 + (3/4)^2 + \dots) = 8n$ steps.

The heap does not meet the bound in the worst case, because it carries a factor of $\log k$. I still write it first when $k$ is much smaller than $n$. It needs memory for only $k$ points, it reads the input once, and it leaves the input alone.

**Complexity:**

| Method | Time | Extra space | Changes the input |
| --- | --- | --- | --- |
| Sort | $O(n \log n)$ | $O(n)$ | no |
| Max-heap of size $k$ | $O(n \log k)$ | $O(k)$ | no |
| Quickselect | $O(n)$ expected, $O(n^2)$ worst case | $O(1)$ | yes |

I timed both methods once on a laptop with $10^6$ random points. With $k = 10$ the heap took 0.27 s and quickselect took 0.32 s. With $k = 500{,}000$ the heap took 1.35 s and quickselect took 0.72 s.

**Variants:**

1. **The second method:** `split_by_distance` is the partition above with index checks. `move_k_closest_to_front` repeats it on a shrinking window. The loop is iterative, so a bad run of pivots cannot hit the recursion limit.
2. **Moving points:** `MovingPoints` uses a uniform grid stored in a hash map.
   - An update moves an id between two cells in $O(1)$ expected time. Most small moves stay inside one cell and change only the stored position.
   - A query reads the target's cell, then the ring of cells around it, then the next ring. It keeps the best $k$ in a heap.
   - Every unseen point lies outside the square that was read. The nearest edge of that square therefore gives a lower bound on its distance. The search stops when the $k$-th best distance is below that bound.
   - When the square covers more cells than are occupied, the code reads the remaining occupied cells directly. This keeps a sparse map from causing millions of empty lookups.
   - The worst case is still $O(n \log k)$, for example when all points share one cell.
3. **Road distance:** `k_closest_by_road` visits points in order of straight-line distance and calls the routing service for each one. It keeps the best $k$ road distances. It stops when the next straight-line distance is at least the $k$-th best road distance.
   - The stop is safe because a road is never shorter than the straight line. Every later point has a straight-line distance at least as large, so its road cannot be shorter than the $k$-th best.
   - Building the heap costs $O(n)$, and each visited point costs $O(\log n)$ plus one routing call.
   - If routing returns floats, the result is exact up to float rounding.

**Follow-ups:**

1. **How large is k compared with n?** For small $k$ I use the heap, since $\log k$ is small and memory stays at $O(k)$. When $k$ is a large share of $n$ and the data fits in memory, quickselect does less work. When $k = n$, I return everything.
2. **Another approach and its partition:** I name quickselect, write the three-way split above, and state the invariant for the four regions. I mention the random pivot, because a fixed pivot can give $O(n^2)$ on sorted input. I also mention the equal block, because many tied distances slow down a two-way split that puts all of them on one side.
3. **Any passenger location:** Only the distance function changes, from $x^2 + y^2$ to $(x - x_0)^2 + (y - y_0)^2$. The selection code stays the same. Precomputed distances from the origin cannot be reused for a new target.
4. **Tens of millions of moving points:** A full scan for each request is too slow, so I keep a spatial index in memory.
   - A grid has cheap updates, which suits points that move all the time. A quadtree adapts to dense areas, but it has to split and merge nodes as points move.
   - As an example with my own numbers, 20 million drivers who report every 4 seconds make 5 million updates per second. That load has to be spread over many machines, for instance by city or by region of cells.
   - A query near a region border must also ask the neighboring region.
   - Positions are a few seconds old anyway, so a slightly stale answer is acceptable. I drop drivers whose last report is too old.
5. **Grid cell size:** Large cells hold many candidates, and small cells force the query to visit many cells. I aim for a first $3 \times 3$ block that holds a few times $k$ points. With density $\rho$ and cell side $s$, that means $9 s^2 \rho \approx c k$ for a small constant $c$.
   - As an example with my own numbers, take 10 drivers per square km, $k = 10$ and $c = 3$. The side is $\sqrt{30 / 90} \approx 0.58$ km.
   - One size does not fit both a city center and a suburb. I would use several grid levels or a hierarchical cell system, and I would tune the size on real query logs.
6. **Road network distance:** A filter that keeps a fixed number $M$ of points by straight line is fast, but it is only approximate. In the test, a river puts the point (2, 0) at straight-line distance 2 and road distance 22. With $k = 2$ and $M = 2$ the filter keeps that point and loses the correct one.
   - The exact method is Variant 3, which uses the straight line as a lower bound and decides for itself when to stop.
   - The reported candidate said that the filter removes 99% of the candidates. That number is an estimate, so I would measure it.
   - For travel time, the lower bound is the straight-line distance divided by the highest possible speed.
   - Another exact way is one Dijkstra search from the passenger that stops after it reaches $k$ drivers. Because of one-way streets, it should follow the roads backward to get driver-to-passenger distances.
   - In production I would send candidates to the routing service in batches and give the call a time limit.
7. **A stream that does not fit in memory:** The heap works unchanged, because it reads each point once and stores $k$ of them. With several machines, each one returns its own best $k$, and one final pass picks the best $k$ of those.
8. **Latitude and longitude:** One degree of longitude covers less ground away from the equator, so plain Euclidean distance on degrees ranks points wrongly. I would use great-circle distance, or project a city onto a local flat map in meters. The longitude jump at 180 degrees also needs care.

**Pitfalls:**

- A min-heap of size $k$ with plain distances drops the closest point and not the farthest one.
- Square roots and floats can merge different distances. For example, $10^{18}$ and $10^{18} + 1$ are the same 64-bit float. In C++ or Java the squared distance needs a 64-bit integer.
- In the partition, `scan` must not advance after a swap with the farther side, because the arriving point has not been checked.
- In the grid, the first cell with $k$ points is not enough. A point just across the cell border can be closer.
- Integer division must round down for negative coordinates. Python's `//` does so, and C++ and Java round toward zero.
- A deleted or moved point must leave its old cell, or queries return ghosts.
- In the road variant, stopping after $k$ routing calls is wrong. The stop must compare the next lower bound with the $k$-th best road distance.

**How to say it in the interview:**

1. "How does $k$ compare with $n$, does order matter, and can I break ties freely?"
2. "Sorting gives $O(n \log n)$. We need only a set of $k$ points, so I can do less work."
3. "I keep a max-heap of $k$ points by squared distance. The root is the worst kept point, and a new point enters only if it beats the root. That is $O(n \log k)$ time and $O(k)$ space."
4. I write the code in a few minutes, then trace three points by hand, including a tie.
5. "Quickselect gives $O(n)$ on average but reorders the input. Here is the three-way partition with its invariant."
6. "For real drivers I put a grid in front to get candidates. For road distance I use the straight line as a lower bound, so the answer stays exact."
