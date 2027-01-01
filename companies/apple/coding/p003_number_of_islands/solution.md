# p003 solution: Number of islands

**Clarifying questions:**

- Do cells that touch only at a corner join? The problem says no.
- Are the cells strings or integers? They are the strings `'0'` and `'1'`.
- May I change the grid? I assume that I may not, so I keep a separate table of visited cells.
- Can the grid be empty or have rows of different lengths? The constraints exclude both. I return 0 for an empty grid and raise `ValueError` for uneven rows.
- Is the grid fixed, or does land appear later? The answer decides between a graph search and union-find. Both forms were reported.
- In Problem 2, can the same position come twice? The source does not say. I let it add one more entry with an unchanged count.

**Brute force:** For Problem 1, give every land cell its own label. Sweep the grid again and again, and let each cell take the smallest label among its land neighbors. Stop when a sweep changes nothing, then count the distinct labels. In a grid with $R$ rows and $C$ columns, a label needs fewer than $RC$ steps to cross its island. That gives at most $RC$ sweeps of $O(RC)$ work, so the time is $O((RC)^2)$. The space is $O(RC)$. The tests use this method as the independent check.

For Problem 2, keep the map and count all islands again after each step. With a graph search, $k$ steps take $O(k \, RC)$ time. At the source limits that is up to $10^4 \cdot 10^4 = 10^8$ cell visits.

**Optimal approach:**

**Problem 1, a fixed map:** Scan the grid in reading order. When the scan meets land that no earlier search has visited, that cell must belong to a new island, so add 1 to the count. Then run a breadth-first search from the cell and mark every land cell that it reaches. The search marks the whole island, so the scan never counts that island again.

The key insight is that each island is counted once, at its first cell in reading order. The search exists only to mark the other cells as already counted.

The same loop becomes an iterative depth-first search when you replace `queue.popleft()` with `queue.pop()`. The count stays the same, because both orders visit every cell that the start can reach.

**Problem 2, land that appears over time:** Use union-find, which keeps the cells in groups and can only merge them. Adding land only merges islands, so it never needs a split. Number the cells with `row * cols + col`, and keep the groups, a list of which cells are land, and the current count between steps.

1. If the new cell is already land, append the current count again and go on.
2. Otherwise mark it as land and add 1 to the count, because it starts as its own island.
3. Look at the four side neighbors. For each one that is inside the map and is land, call `union`. Subtract 1 only when the call really merged two groups.
4. Append the count.

In the first source example, the count before the last step is 3. The new cell (1, 1) raises it to 4, and the unions with the cells above, below and to the right each succeed. The left neighbor is water. The count becomes 1.

The source makes the same point in a remark on Problem 1. It says that union-find matters most when land is added over time.

**Why it is optimal:**

- **Problem 1:** Any correct algorithm must read every cell in the worst case. Suppose an algorithm answers 0 on an all-water grid without reading some cell. Change that one cell to land, and the algorithm sees the same values and still answers 0. The right answer is now 1. So the worst case needs $\Omega(RC)$ reads, and the search matches that bound.
- **Problem 2:** The count stays right at every step. A new cell touches only the islands of its four side neighbors, so no other island changes. If those neighbors belong to $j$ different islands, the cell joins them into one, and exactly $j$ unions succeed. The count changes by $1 - j$, which is the true change. Any algorithm writes $k$ answers, so it needs $\Omega(k)$ time. Union-find comes within the slow-growing factor $\alpha$ of that, apart from the setup of the map. I do not claim that the factor $\alpha$ is needed.

**Complexity:** Let $\alpha$ be the inverse Ackermann function, which is at most 4 for any practical size.

- **Problem 1:** The time is $O(RC)$, because each cell enters the queue at most once and each visit checks four neighbors. This includes the check of the cell values. The space is $O(RC)$ for the visited table and the queue.
- **Problem 2:** For $k$ positions, the time is $O(RC + k \, \alpha(RC))$. The first term is the setup of one group per cell, and each step makes at most four unions. The space is $O(RC)$ besides the output of $k$ numbers.

**Variants:**

- **Union-find only:** Complete the class first. `find` walks to the root and shortens the path on the way. `union` links the smaller tree under the larger one and reports whether a merge really happened. Then scan the grid. Each land cell adds 1 to the count, and each successful union with the land above or to the left subtracts 1. These two directions cover every neighboring pair once. The final count is the number of land cells minus the number of successful unions. Example 2 has 9 land cells and 5 successful unions, so the answer is 4. Example 1 has 7 land cells and 6 successful unions, so the answer is 1. The time is $O(RC \, \alpha(RC))$. The space is $O(RC)$.

**Follow-ups:**

1. **Compare the three methods:** All three visit each cell a constant number of times on a fixed grid. Recursive DFS is the shortest to write, but one large island can make the recursion as deep as the number of land cells. A full 100 by 100 grid can need a depth of 10,000, and Python stops at about 1,000 by default. BFS keeps its frontier in an explicit queue, so it has no such limit. An iterative DFS with its own stack is safe too. Union-find needs more code, but it can absorb new land without starting again. I pick BFS for a fixed grid and union-find when land arrives over time.
2. **Check the class first:** I test it on five items before I touch the grid. Every item starts as its own group. `union(0, 1)` returns `True`, and a second call returns `False`. After `union(2, 3)` and `union(0, 3)`, items 0 to 3 share one representative, item 4 stays alone, and the group count is 2. This catches the common bug of linking the items when the code should link their roots.
3. **Give a pod a token:** In the report, the answer "mount it as a volume" got a neutral reaction. So I name several options and compare them. I first ask whether the external service accepts short-lived identity tokens.
   - **Workload identity:** If it does, I use a projected service account token with the right audience, and the service or cloud provider exchanges it for access. No long-lived secret is stored in the cluster, and the kubelet rotates the token.
   - **Secret as a volume:** If the service needs a static token, I store it in a Kubernetes Secret and mount it as a read-only file. Kubernetes updates the mounted file after a rotation with some delay, but not for a `subPath` mount. The application must read the file again.
   - **Secret as an environment variable:** This is the simplest option. The value stays fixed until the container restarts, and it can leak through crash dumps, debug output or child processes.
   - **External secret manager:** A CSI driver, an operator or a sidecar fetches the token from a vault. This adds central rotation and audit logs, and it also adds a dependency.
   - **Rules for every option:** I never put the token in the image or a ConfigMap. Secret values are only base64-encoded by default, so I turn on encryption at rest and limit access with RBAC.
4. **Rows arrive one at a time:** Keep only the previous row and its group labels. For the new row, add 1 for each land cell and subtract 1 for each successful union with the left or upper neighbor. Then renumber the groups that appear in the new row and drop the rest. The union-find holds at most two rows of labels, so the memory is $O(C)$.
5. **Corners join too:** The search checks eight neighbors. The union-find scan also checks the upper-left and upper-right cells. The complexity does not change, but example 2 would then give 2.
6. **Land turns back into water:** Plain union-find has no split operation, because it does not remember which edges held a group together. If every change is a removal and the whole list is known in advance, I process it in reverse, so each removal becomes an addition. For a few live removals, I search again. A dynamic connectivity structure handles many live changes, but it is too long for a phone screen.
7. **A huge map with few land cells:** I keep the groups in a dictionary that holds only land cells, with the pair of row and column as the key. A cell enters the dictionary when it becomes land, and a neighbor that is missing from it is water. The setup cost goes away. The time becomes $O(k \, \alpha(k))$ in expectation, because a dictionary uses hashing, and the space is $O(k)$.

**Pitfalls:**

- The grid holds strings. In Python the string `'0'` is truthy, so `if grid[r][c]` treats water as land.
- Mark a cell when it enters the queue. If you mark it when it leaves, the same cell can enter several times.
- Negative indices are valid in Python, so a missing lower bound check joins opposite borders of the grid.
- The flat index of a cell is `row * cols + col`. Using `rows` as the factor fails on grids that are not square. A check for a left neighbor that uses only the flat index also joins the end of one row to the start of the next.
- Subtract 1 only when `union` really merges two groups. A 2 by 2 block of land has four neighboring pairs but only three merges.
- In Problem 2, test for a repeated position before you add 1. Without the test, the count grows by 1, and no union succeeds in bringing it back down.
- In Problem 2, water cells also have a group of their own in the class. Check that a neighbor is land before you call `union`.
- If you use `group_count` over all cells, you must subtract the water cells, because each one is still its own group.

**How to say it in the interview:**

1. "I will confirm that only the four side neighbors join, that the cells are strings, and that I should leave the grid unchanged."
2. "The grid is a graph, and I need the number of connected components. DFS, BFS and union-find all work. I choose BFS because one large island could overflow the recursion stack."
3. "I scan the grid. Each unvisited land cell starts a new island, and a search marks the rest of that island."
4. "This takes time proportional to the number of cells. That is the best possible in the worst case, because an unread cell could hide an island."
5. "If land appears step by step, I switch to union-find, because adding land only merges islands. Each new cell adds 1, and each real merge with a neighbor subtracts 1."
6. "If you want only union-find on the fixed map, I will finish and test `find` and `union` first. Then I add 1 per land cell and subtract 1 per real merge."
7. "I will trace the second example. It has 9 land cells and 5 merges, so the answer is 4. Then I will run a single cell, a corner contact and a full grid."
