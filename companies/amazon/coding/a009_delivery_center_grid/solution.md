# a009 solution: Smallest worst-case distance after adding one delivery center

**Clarifying questions:**

- Does a diagonal step count as distance 1? The Chebyshev formula says that it does.
- What should I return when no empty cell remains? I assume 0.
- Can the grid start with no center? I assume that it can, and then every distance starts as unbounded.
- Do you need the cell itself, or only the value?

**Brute force:** Try each empty cell as the new center, run a full multi-source BFS, and keep the smallest result. There are up to $nm$ placements and each BFS costs $O(nm)$, so the total is $O((nm)^2)$. At 500 x 500 that is about $6 \times 10^{10}$ cell visits, which is too slow.

**Optimal approach:** The key insight is that a limit $L$ turns the placement question into a question about one bounding box.

1. Run one multi-source BFS from all centers with eight directions. This gives the distance $d(p)$ from every cell $p$ to its nearest center. King moves between two cells can stay inside the rectangle that they span, so the grid border never makes the BFS distance larger than the Chebyshev distance.
2. Fix a limit $L$ and call a cell far when $d(p) > L$. The new center must serve every far cell, and the old centers already serve the rest.
3. A center at $(r, c)$ serves a far cell $(r_i, c_i)$ when $r \in [r_i - L, r_i + L]$ and $c \in [c_i - L, c_i + L]$. The row intervals share a point exactly when $r_{max} - r_{min} \le 2L$. The same rule holds for columns, and the two axes are independent.
4. The check therefore needs only the smallest and largest row and column of the far cells. Group the cells by distance, store one box per distance, and merge the boxes from the largest distance down. Every limit then has its box ready.
5. Return the first $L$ whose box is empty or has both spans at most $2L$.

The grid border adds no extra condition. The row interval for the new center is $[r_{max} - L, r_{min} + L]$, its lower end is at most $n - 1$, and its upper end is at least $0$. A non-empty interval therefore still contains a row of the grid. The smallest valid cell is $(\max(0, r_{max} - L), \max(0, c_{max} - L))$.

The chosen cell is an empty cell whenever some cell is far. An existing center is more than $L$ away from each far cell, so it cannot lie within $L$ of all of them.

The common alternative is a binary search on $L$ that scans the grid for each check. It costs $O(nm \log \max(n, m))$ and is a good first version. It works because a limit that is reachable stays reachable when it grows. The box table removes the logarithm.

**Why it is optimal:** The time is $O(nm)$, and an algorithm has to read almost the whole grid. Take a grid of all ones, where the answer is 0. Suppose that a correct algorithm stops with two cells unread. Both cells could be 0, and then the answer is 1, because one change can fix only one of them. The algorithm cannot tell the two grids apart, so it must read at least $nm - 1$ cells. The linear time is therefore the best possible up to a constant factor.

**Complexity:** The BFS visits each cell once and looks at eight neighbors. The time is $O(nm)$. The distances take $O(nm)$ space, and the box table takes $O(n + m)$.

**Variants:**

- **Return the cell:** The box at the best limit gives the cell directly, as shown above. The code returns `None` when no cell is far, because the unchanged grid already reaches that limit.
- **Manhattan distance:** Use four directions in the BFS. With $u = r + c$ and $v = r - c$, the Manhattan distance is $\max(|\Delta u|, |\Delta v|)$, so the box idea works in the rotated coordinates. The span test alone is not enough here, because $u$ and $v$ of a real cell have the same parity. If either span is below $2L$, one coordinate can move by 1 and fix the parity. If both spans equal $2L$, the only candidate is $u = u_{max} - L$, $v = v_{max} - L$, and $u_{max} - v_{max}$ must be even. The border again adds no condition. If the candidate lies outside the grid, the nearest grid cell is at least as close to every cell of the grid. The total stays $O(nm)$.

**Follow-ups:**

1. **Two centers or k centers:** For two centers under Chebyshev distance, the far cells must be covered by two squares of width $2L$. It is enough to put the squares at two opposite corners of the far box and to try both diagonals. Each check scans the grid once, so binary search gives $O(nm \log \max(n, m))$. I checked this rule against brute force on 1,500 random grids of up to 6 x 6, and the bank code does not include it. When $k$ is part of the input, the problem becomes a version of k-center, which is NP-hard in the plane. I would then offer the greedy farthest-point method, which is a 2-approximation for plain k-center, and say that the existing centers act as its starting set.
2. **Walls and walking distance:** The BFS still gives the current distances, but the cells within $L$ steps no longer form a square. The box test fails. For a limit $L$, the new center must lie within $L$ steps of every far cell, so I would take the farthest cell, list the cells within $L$ steps of it, and test only those. The worst case is still quadratic in the number of cells. If two separate regions have no center, one change cannot serve both, and the answer is unbounded.
3. **A grid too large for memory:** The distances can be computed with two passes over the rows, one from the top and one from the bottom. Each pass needs only the neighboring row in memory, and the first pass writes its partial distances to disk. The second pass updates the box for each distance. The box table has $O(n + m)$ entries, and boxes from different strips merge with min and max.
4. **Testing without an official answer:** I would write the definition as a slow brute force and compare it on every small grid and on random sparse grids. I would add hand-checked cases for no center, one center, a full grid, and far cells at corners and edges.

**Pitfalls:**

- A four-direction BFS computes Manhattan distance, which is wrong for the base problem.
- Placing the new center on the farthest cell is wrong. In `[[1,0,0,0,0,0,0]]` the farthest cell is column 6, and that choice gives 3. Column 4 gives 2.
- Far means strictly greater than $L$. A cell at distance exactly $L$ is already served.
- The width test is $2L$, because the new center reaches $L$ cells in both directions.
- A grid with no center needs a value for "unbounded" that is larger than every limit. The code uses $n + m$.
- A limit works only when both axes pass. A test that checks only rows, or only columns, accepts limits that are too small.

**How to say it in the interview:**

1. "Trying every placement with a new BFS is quadratic in the number of cells, so I want to separate the distances from the placement."
2. "I run one eight-direction BFS from all centers, which gives each cell its current Chebyshev distance."
3. "For a limit L, only cells farther than L matter, and the new center has to be within L of all of them."
4. "Chebyshev balls are squares, so that works exactly when the box around the far cells is at most 2L wide and 2L tall."
5. "I can binary search L with a scan per check. I can also store one box per distance and merge from the far end, which makes the whole thing linear."
6. "I will test the given example, a grid with no center, a full grid, and a center in one corner, where the far cells touch the edges."
