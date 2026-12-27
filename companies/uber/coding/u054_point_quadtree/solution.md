# u054 solution: Quadtree for location points with range query

**Clarifying questions:**

- Are the edges of the query rectangle inclusive? The source says yes.
- Which child owns a point on a middle line? Any fixed rule works. I send it left or down.
- What are the leaf capacity and the smallest cell size? I ask for both before I write the split rule, because identical points would otherwise split forever.
- Can points repeat, move or disappear? The base problem only inserts, but drivers move.
- Is the root rectangle known? The source gives it, and every point lies inside it.

**Brute force:** Keep all points in one list. An insert costs $O(1)$, and each query tests all $n$ points in $O(n)$. With 100,000 inserts followed by 100,000 queries, this makes $10^{10}$ tests.

**Optimal approach:** Each node covers a rectangle. A leaf stores points, and an inner node stores four children that cover its quadrants.

1. **Insert:** Walk down from the root to the leaf that owns the point, and add the point there. If the leaf now holds more than `capacity` points, cut it into four and hand its points to the children.
2. **Repeated splits:** All points may fall into the same child, so the child may need a split too. At most one child can be too full, because only one point was added. A single loop therefore handles the whole chain.
3. **Stop rule:** A leaf at `max_depth` does not split and simply grows.
4. **Query:** Start at the root. Skip a node when its rectangle does not touch the query rectangle. Otherwise visit its children, or test each point when the node is a leaf.

The key insight is that one rectangle test can reject a whole region with all of its points. The query does work only in cells that touch the area.

Correctness needs two facts. Every point is stored in exactly one leaf, so no point is reported twice. That leaf's closed rectangle contains the point, so a query that contains the point also touches the leaf and all of its ancestors. The search therefore reaches it.

The code uses loops with an explicit stack. Recursion would be safe with 30 levels, but the caller may raise `max_depth`.

**Why it is optimal:** Any method must write the $k$ results, so a query needs $\Omega(k)$ time. The quadtree adds the cost of the cells that it visits, and that part is not optimal in the worst case.

The source states about $O(\log n + k)$ for an average query. This holds for small, roughly square areas on evenly spread points. On each level where the cells are at least as large as the area, the area touches at most nine cells, counting cells that only share an edge with it. It does not hold for every shape. If the tree is a full grid with $L$ leaves, a thin vertical line touches at least $\sqrt{L}$ of them and may find nothing.

I measured this on 200,000 uniform points with capacity 16. Over 2,000 random 1 by 1 degree queries, the mean was about 11 visited cells and the maximum was 23. Three vertical lines from pole to pole each visited between 277 and 289 cells and found no points.

If the interviewer wants a worst-case guarantee, a range tree answers in $O(\log^2 n + k)$ with $O(n \log n)$ space. It is harder to update. For moving drivers and small areas, the quadtree is the practical choice.

**Complexity:** Let $h$ be the depth of the tree, $c$ the capacity, $v$ the number of visited cells and $k$ the number of results.

| Operation | Time | Note |
| --- | --- | --- |
| `insert` | $O(h)$ amortized, without removals | $h \le 30$ with the default cap, and $h$ is about $\log_4(n/c)$ on uniform data |
| `query` | $O(v + \text{points in the visited leaves})$ | $O(n)$ in the worst case when the cap is a constant |
| `remove` | $O(h \cdot c + p)$ | $p$ is the number of payloads at that location, and each merge moves at most $c$ points up one level |
| Space | $O(n \cdot h)$ worst case | $O(n)$ on evenly spread points |

A single insert can cost $O(h \cdot c)$ when it causes a chain of splits. Each stored point moves down at most $h$ levels in its life, so the total work over $n$ inserts is $O(n \cdot h)$. This argument needs a tree without removals. If inserts and removals alternate around the capacity, a chain can split and merge each time, and each call can cost $O(h \cdot c)$.

The largest reported input is not a problem. On a laptop, 200,000 uniform inserts took between 0.6 s and 1.0 s in two runs.

**Variants:**

1. **Many points on one spot:** The leaf already keeps a dictionary from a location to its list of payloads. `LocationQuadTree` compares the number of dictionary keys with the capacity, so a pile on one spot never forces a split. With 200,000 points on one spot and capacity 16, the base tree reached depth 30 and needed 1.5 s and 3.0 s in two runs. This version stayed at depth 0 and needed 0.10 s and 0.16 s.
2. **All points known early:** `BalancedPoints` sorts the points by $x$ and cuts the list in half. It then cuts each half by $y$, and it keeps switching axes. This is a k-d tree with points in the leaves. Each level halves the count, so the depth is the smallest $d$ with $n \le c \cdot 2^d$, even when all points are equal. Each block stores the bounding box of its points. Sorting on each level gives $O(n \log^2 n)$ build time. A k-d tree query costs $O(\sqrt{n} + k)$ for a constant capacity, when no two points share a coordinate. It is a poor fit for constant updates, because one insert can disturb the medians.
3. **Moving drivers:** `remove` finds the leaf, deletes the point and then walks back up. Four sibling leaves merge into their parent when their combined load fits the capacity. A cell is therefore split exactly when its points exceed the capacity and the stop rule allows it. The shape depends only on the current points. `MovingPoints` keeps a dictionary from id to position, inserts the new position and then removes the old one. A rejected position leaves the driver where it was.

**Follow-ups:**

1. **Identical coordinates:** No split can separate them. The depth cap stops the splitting, and the last leaf holds the whole pile. Grouping by location avoids even that chain of cells. A query that covers the pile must still return every point in it.
2. **Clustering:** A quadtree splits space at fixed middle lines, so it does not rebalance like a red-black tree. Two points at distance $\delta$ in a root cell of diagonal $D$ are separated by level $\lfloor \log_2(D/\delta) \rfloor + 1$, because the cell diagonal is then smaller than $\delta$. Close pairs therefore make deep, sparse chains. I limit this with a depth cap, a larger capacity, and a root cell that fits the city. For a static set I split at medians, as in variant 2. A compressed quadtree is another choice, because it removes chains in which only one child has points.
3. **Points on a middle line:** One comparison decides: greater than the middle goes right or up, and everything else goes left or down. Insert, split and remove all call the same helper. The query uses closed rectangles, so it finds the point from either side.
4. **Capacity and smallest cell:** A small capacity gives a deep tree with many objects. A large capacity makes each leaf scan longer. I would start between 8 and 64 and measure with real queries. For the cell size, 30 levels cut 360 degrees into steps of about 4 cm at the equator. That is far finer than GPS accuracy, so about 20 levels (roughly 40 m) already suit driver search.
5. **Longitude and latitude:** An area that crosses the 180 degree meridian has a west edge greater than its east edge. I split it into two rectangles, one that ends at 180 and one that starts at $-180$. I also store 180 as $-180$ and query both edges, so that meridian has one form. One degree of longitude shrinks with the cosine of the latitude, so a box in degrees is narrower on the ground near the poles. The circle around a pole needs all longitudes.
6. **Radius and nearest drivers:** For a radius, I query the bounding box of the circle and then filter by the true distance (haversine). For the nearest $k$, I use a best-first search. A priority queue holds cells ordered by their smallest possible distance to the rider. The search stops when the next cell is farther than the $k$-th driver found. Question u021 covers the nearest-points problem.
7. **Threads:** I would start with one read-write lock around the tree. If that lock is a bottleneck, I would split the city into fixed regions with one tree and one lock each. A move between regions takes both locks in a fixed order, which prevents a deadlock. Another choice is to rebuild a read-only snapshot every few seconds and swap one reference, if slightly old positions are acceptable.
8. **Other indexes:** A uniform grid in a hash map has $O(1)$ updates, so it suits fast-moving drivers with a known search radius. It handles very uneven density poorly. A geohash or another cell id fits in a normal database index and is easy to shard. A hexagonal index such as H3, which Uber published, gives neighbors at nearly equal distances, and this helps with smoothing demand and supply. The quadtree fits when density varies a lot and the area size varies too.

**Pitfalls:**

- A missing depth cap makes identical points split forever.
- Testing `contains` on closed child rectangles without stopping at the first match stores a boundary point twice.
- Using `<` in place of `<=` in `intersects` loses points on a cell edge.
- Splitting only once after an insert can leave a child above the capacity.
- An inner node that keeps its old points reports them only if the query also scans inner nodes. I move all points down.
- NaN fails every comparison, so it must be rejected on input.
- `0.0` and `-0.0` are equal but print differently, so `solve` turns `-0` into `0.0`.
- Mixing up the order of latitude and longitude is easy. Here $x$ is the longitude.
- Claiming $O(\log n + k)$ for every query is wrong, as the thin line shows.

**How to say it in the interview:**

1. "I will treat rectangle edges as inclusive, give a middle-line point to the left or lower child, and cap the depth. Is that fine?"
2. "A plain list makes each query linear. I want to reject whole regions with one test, and a quadtree does that."
3. "I will write `Rect` first with `contains` and `intersects`, and then the node, insert with split, and query."
4. "I test a point on the center line, a query that touches an edge, and more identical points than the capacity."
5. "Insert costs the depth of the tree. A small query on spread data is close to logarithmic plus the output, but a long thin area can touch about the square root of the number of leaves."
6. "For heavy clustering I group equal locations, cap the depth, or split at medians when the data is static. For moving drivers I add remove with merging, and I compare that with a simple grid."
