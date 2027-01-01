# g121: Count clusters of 2D points that are linked within a radius

**Clarifying questions:**

- Does a distance of exactly `r` count as linked? The statement says yes.
- Are the coordinates integers or floating-point numbers? I assume integers, which makes every comparison exact.
- How many points are there? For a few thousand points, comparing all pairs is fine.
- Can two points be at the same place? I treat them as two linked points.
- Do you want the count only, or also the members of each cluster?

**Brute force:** Mark every pair of points that is joined by some chain. Warshall's method does this with three nested loops in $O(n^3)$ time and $O(n^2)$ space. Points in the same cluster then have equal rows, so the answer is the number of different rows. The tests use it as the check.

**Optimal approach:** Treat each point as a node and each link as an edge. A cluster is then a connected component. I recommend the direct search below, because the source says that the interviewer discussed faster ideas and still preferred the version that compares points directly.

1. Keep a list of points that no cluster has reached yet.
2. Take one point from this list, add 1 to the count, and start a search from it.
3. For each point in the search, go through the unreached points. Move the linked ones to the search, and keep the others in the list.
4. When the search ends, its cluster is complete. Repeat until the list is empty.

Compare squared distances. Link two points when $(x_1 - x_2)^2 + (y_1 - y_2)^2 \le r^2$. Both sides of the original comparison are at least 0, so squaring does not change the result, and no square root is needed.

Example 1 has points at 0, 4 and 8 on a line with radius 5. The code starts from the last point, at 8. It reaches 4, which is 4 away, and leaves 0, which is 8 away. Then the search continues from 4 and reaches 0. There was one start, so the answer is 1.

**Why it is correct:** A search only follows links, so it never leaves its cluster. Every member is joined to the start by a chain. The first chain point that stayed unreached would be linked to a point that the search did visit, and that visit would have moved it. So each cluster has exactly one start.

**Why it is optimal:** The direct search is not the fastest method for large inputs, and I would say so. Deciding whether $n$ numbers are all different reduces to this problem. Put the numbers on the x-axis and use radius 0. The count is $n$ exactly when all are different. In the algebraic decision tree model, that problem needs $\Omega(n \log n)$ steps, so the same bound holds here. The model covers comparisons and arithmetic on real numbers, and it does not cover hashing. Follow-up 1 names a method that reaches $O(n \log n)$. The direct search is the right choice when $n$ is small or when the interviewer asks for simple code.

**Complexity:**

- **Time:** $O(n^2)$ for $n$ points. Each pair is compared at most once, so there are at most $n(n-1)/2$ distance checks.
- **Space:** $O(n)$ for the unreached points and the search list.

**Variants:**

1. **Return the clusters:** Search over indexes in place of points, and start each search from the smallest unreached index. Sort each cluster at the end. The time stays $O(n^2)$.

**Follow-ups:**

1. **Many points:** Use a grid with square cells of side $r$. Linked points differ by at most $r$ in each coordinate, so they are in the same cell or in two of the 8 cells around it. Each point is compared only with the points in these 9 cells.
   - *Cost:* If no cell holds more than $k$ points, the expected time is $O(nk)$, up to the very small union-find factor. If all points are in a few cells, it is still $O(n^2)$.
   - *Crowded cells:* With real-valued cells of side $r / \sqrt{2}$, all points of one cell are linked, so a whole cell can be joined at once. Only the links between nearby cells are left to check.
   - *Worst case:* A Delaunay triangulation has $O(n)$ edges and can be built in $O(n \log n)$. It contains a Euclidean minimum spanning tree. Joining its edges of length at most $r$ therefore gives the right clusters, however crowded the points are. Repeated points must be merged first, and points on one line need only a sort. I would use a library for it.
2. **Points that arrive over time:** Keep the grid and a union-find structure. A new point adds 1 to the count. Each join of two different clusters subtracts 1. The cost of one point is the number of points in its 9 cells, times the union-find factor. This class is also the union-find solution of the base problem.
3. **Many radii:** Build a minimum spanning tree of the points once. For radius $r$, the tree edges of length at most $r$ join exactly the same points as all links of length at most $r$. The answer is therefore $n$ minus the number of such edges. Prim's method on all pairs takes $O(n^2)$ time and $O(n)$ space. With $q$ radii, sorting the edges and one binary search per radius add $O((n + q) \log n)$.
4. **Floating-point numbers:** A pair at a distance of almost exactly `r` can be judged wrongly. In Python, the points 0.1 and 0.4 with radius 0.3 give `(0.4 - 0.1) ** 2 <= 0.3 ** 2`, which is false. I would ask for the precision of the data, and then either scale to integers, such as millimeters, or add a small tolerance. The grid needs the same care, because rounding can move a point to another cell.
5. **Removals:** Union-find cannot split a cluster. Only the cluster of the removed point can change, so I would search again inside it. With $m$ members, this costs $O(m^2)$ with direct comparison.
6. **Thin chains:** The rule in the question joins groups through any chain. DBSCAN is a common answer. A point may extend a cluster only when it has at least a chosen number of points within `r`. A thin chain then often fails the test and no longer joins the groups. With a minimum of 1, where a point counts itself, DBSCAN gives the clusters of this question.

**Pitfalls:**

- **Comparing only with the first point of a cluster:** In example 1, the point at 0 is 8 away from the start at 8. The search must continue from each new point.
- **Using `<` where `<=` is needed:** Example 3 tests a distance of exactly `r`.
- **Comparing the squared distance with `r`:** Square the radius as well. Example 3 has 25 on the left side, and the radius is 5.
- **Subtracting for every link:** In union-find, a triangle has three links but lowers the count by only 2. Subtract only when the two clusters are different.
- **Dividing by radius 0:** A grid with side `r` fails for radius 0. The code uses a side of at least 1.
- **Cutting negative coordinates toward zero:** `int(-0.5)` is 0 in Python, which puts points on both sides of 0 in one cell. With side $r$ the count stays right, but that cell is twice as wide. With side $r / \sqrt{2}$ it would join points that are not linked. Floor division with `//` keeps the cells equal in size.
- **Recursion:** A chain of points can be as long as the input, so a recursive search can pass Python's default limit of 1000 calls. The code uses a loop.

**How to say it in the interview:**

1. "Each point is a node, and an edge joins two nodes that are at most `r` apart. I am counting connected components."
2. "The simple way compares each point with all points that are not reached yet. That is n squared over two checks."
3. "I compare squared distances, so I need no square root."
4. "For many points, I would put them in a grid with cells of side `r` and check only 9 cells. Do you want that, or the simple version first?"
5. "I will trace three points in a line, where the two ends are linked only through the middle."
6. "If points arrive over time, I would switch to union-find and subtract 1 for each real join."
