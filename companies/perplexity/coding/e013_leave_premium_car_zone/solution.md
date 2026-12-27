# Solution: e013 Path out of a premium rental-car zone

Only a short summary of this question was reported, so the signature, the examples and the limits are our choices. The report's topic labels point to a breadth-first search over a grid or over geohash cells, and this answer covers both.

**Clarifying questions:**

- Do you want the whole path or only one coordinate outside the zone?
- Should the path be the shortest one, and is length counted in moves or in meters?
- Can the car go anywhere, or must it follow roads?
- What step size is acceptable, and how small can a gap in the zone be?
- How much does one `in_zone` call cost, and is there a batch version?
- What should I return when the driver is already outside, and what limit should stop the search?

**Brute force:** Check every grid point in a square around the start, grow the square until it holds an outside point, and rescan everything each time. If the nearest exit is $d$ moves away, rescanning squares of side $1, 3, 5, \dots$ makes $O(d^3)$ checks. This version also finds only the point, so it still needs a separate step to build the path. A depth-first walk is worse in another way, because it may leave the zone by a very long route.

**Optimal approach:** Treat the map as a graph. A cell is a pair of integers (column, row), and its point is `start` plus that many steps. Run a breadth-first search from cell $(0, 0)$.

1. Check `start` first, and return it alone when it is outside.
2. Take the oldest cell from a queue and look at its neighbors.
3. Skip a neighbor that was seen before. Record the current cell as its parent and call `in_zone` once.
4. If the neighbor is outside, follow the parents back to the start and return the path.
5. If the neighbor is inside, add it to the queue.

The key insight is that breadth-first search discovers cells in order of distance. The first outside cell that it discovers is therefore a nearest one, and the search can stop at once. Every earlier cell on the path is inside, because only inside cells enter the queue.

Two details keep the map correct. Integer cells are used as keys, because repeated float addition can give two different numbers for the same place. Columns are taken modulo $360 / \text{step}$, so the search crosses longitude 180 without a special case.

**Why it is optimal:** Let $d$ be the number of moves to the nearest exit.

- *The path is shortest.* The queue holds cells in nondecreasing distance, so no outside cell at a smaller distance is still undiscovered when the first one is found.
- *The number of checks is close to the minimum.* Every cell at a distance below $d$ is inside, so each one can be reached in that many moves. Suppose an algorithm returns a path of $d$ moves and never checked one of these cells. That cell could be outside, the algorithm would see the same answers, and its path would not be shortest. A correct algorithm must therefore check all of them.
- On an open grid with four moves, there are $2d^2 - 2d + 1$ such cells. Our search checks only cells at distance $d$ or less, which is at most $2d^2 + 2d + 1$. The gap is at most $4d$ checks. One test asserts both bounds.

This argument covers only a black-box check and a shortest path. The one-coordinate variant needs far fewer calls.

**Complexity:** Let $V$ be the number of cells discovered. Time is $O(V)$, the number of `in_zone` calls is at most $V$, and memory is $O(V)$. On an open grid $V = O(d^2)$. Halving the step roughly doubles $d$, so it multiplies the work by about 4.

**Variants:**

- **One coordinate:** `any_outside_point` jumps $1, 2, 4, 8, \dots$ steps north, east, south and west. Suppose every point at least $D$ steps away along one axis is outside, and $D$ is within the range of the jumps. Then at most $\lceil \log_2 D \rceil + 1$ rounds are needed, with at most four calls in each. The jumps can miss an oddly shaped gap, so the function then falls back to the full search. The answer may be far from the nearest exit.
- **Geohash cells:** `escape_geohashes` runs the same search on the fixed world grid of geohash cells. A code with $p$ characters has $5p$ bits. Longitude gets $\lceil 5p/2 \rceil$ of them and latitude gets $\lfloor 5p/2 \rfloor$. I keep integer columns and rows, so a neighbor is one addition, and I build the strings only for the final path. The grid is the same for every driver, so stored answers can be shared.
- **Shortest in meters:** One degree of longitude covers about $\cos(\text{latitude})$ times the ground of one degree of latitude. Moves then have different lengths, so `shortest_escape_path` uses Dijkstra's algorithm with great-circle lengths. It stops when an outside cell leaves the heap, because the length is final only then. The cost is $O(V \log V)$ time for the $V$ cells that it discovers.
- **Close to the edge:** `tighten_exit` halves the segment between an inside point and an outside point. One end stays inside and the other stays outside, so an edge crossing is always between them. It needs about $\log_2(\text{span} / \text{tolerance})$ calls after the first two checks.

**Follow-ups:**

1. **How do you choose the step, and what can a grid miss?** The step should be smaller than the narrowest gap that matters. A grid can step over a thin gap, and it can also report a segment whose middle crosses the zone's edge. I would search with a coarse step first and then call `tighten_exit` on the last move. At the equator 0.001 degrees is about 111 meters, which is about one city block.
2. **Each call takes 50 ms. How do you make it fast?** The calls dominate, so I would send a whole layer of the search as one batch or as parallel requests. Cells in one layer do not depend on each other, so the answer stays shortest. This needs about $d$ rounds of waiting instead of about $2d^2$. A coarse-to-fine search lowers the count further, but it can miss a small nearby gap. If one point is enough, I would use the jumping variant.
3. **What if the zone is given as a polygon?** I would stop searching the grid. The nearest edge point comes from projecting the start onto each of the $n$ polygon edges in $O(n)$ time, and I would then move slightly past that edge. I would first project the coordinates to a local plane in meters. The new point still needs a check, because it may land in another part of a narrow or multi-part zone.
4. **How do you follow real roads?** I would replace the grid with the road graph. Nodes are intersections, edges are road segments with travel times, and one-way streets are directed edges. The start snaps to the nearest road. Dijkstra's algorithm stops at the first settled node outside the zone. Our `can_move` argument is the small version of this idea.
5. **What do you share between thousands of drivers?** I would store zone answers by geohash cell and zone version, so a zone change makes the old entries unused. If the zone is stable, one search that starts from all outside cells next to the zone gives every inside cell its distance and its next move. A request then follows stored moves and makes no zone calls. This takes $O(A)$ memory for $A$ inside cells.

**Pitfalls:**

- Marking a cell as seen when it leaves the queue lets the same cell enter the queue several times and wastes zone calls.
- Using float coordinates as keys can visit one place twice.
- Longitude 180 and longitude -180 are the same line, so the search must wrap there. Latitude does not wrap.
- A search without a limit may run for a very long time when the zone is huge or when the check has a bug.
- `None` and the limit error mean different things. `None` says that every reachable point was checked, and the error says that the search stopped early.
- In the version that counts meters, stopping when an outside cell is first discovered can return a longer path.
- Swapping latitude and longitude is easy, so state the order aloud.

**How to say it in the interview:**

1. "I can only ask whether one point is inside, so I will turn the map into a grid and explore outward from the driver."
2. "First I want to confirm three points: whether you need the path or one point, what step is fine, and what a check costs."
3. "Breadth-first search reaches cells in order of distance, so the first outside cell gives a path with the fewest moves. I store parents to rebuild it."
4. "I use integer cells as keys, wrap the longitude, stop at the poles, and cap the number of checks."
5. "Let me test a start that is already outside, a box, a crossing of longitude 180, and a zone with no exit."
6. "If you need only one point, I would jump by doubling distances. If you need meters or roads, I would switch to Dijkstra's algorithm."
