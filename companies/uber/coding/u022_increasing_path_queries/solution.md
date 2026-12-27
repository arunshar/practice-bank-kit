# u022: Solution

Let the grid have $V = mn$ cells, and let $L$ be the number of values on a returned path.

**Clarifying questions:**

- Should the path be shortest, or is any increasing path enough? I assume shortest, because it satisfies both.
- What happens when several cells hold the target? I return a path to the reachable match with the fewest moves.
- Can the grid change between calls? I assume that it cannot.
- How large is the grid, and how many calls arrive? I plan for 500 by 500 cells and many calls.
- Should a missing target and an unreachable target look different? I return `[]` for both.

**Brute force:** Run a fresh search from the top-left cell on each call and stop at the first match. One call costs $O(V)$ time and $O(V)$ space, so $Q$ calls cost $O(QV)$. Listing every increasing path is much worse, because the number of paths can grow exponentially with the side length.

**Optimal approach:** The start cell never changes, so one search answers every possible target.

1. Treat each legal step as a directed edge of cost 1.
2. Run breadth-first search (BFS) once from the top-left cell. BFS reaches cells in order of distance, so the first visit to a cell uses the fewest moves.
3. For each reached cell, store its parent, which is the cell before it on a shortest path.
4. For each value, store the first reached cell that holds it. That cell is the nearest match, so duplicates need no extra work.
5. For `find(target)`, look up the cell, follow the parents to the start, and reverse the values.

This is also a dynamic program, which fits the stated requirement. The subproblem is the fewest moves to a cell, $d(v) = 1 + \min d(u)$ over smaller neighbors $u$. The parent table stores the choice that gives the minimum.

**Why it is optimal:** The preparation plus one call must read all $V$ cells in the worst case. Take the grid with value $r + c$ in cell $(r, c)$, and ask for a target larger than every value. The correct answer is `[]`. Suppose that the program skipped one cell. Changing that cell to the target makes a path to it exist, because its upper or left neighbor is still reachable through unchanged cells. If the skipped cell is the start, the answer becomes the one-value path. The program would still return `[]`, so it would be wrong. Therefore $\Omega(V)$ reads are needed, and BFS uses $O(V)$. A call that builds a list of $L$ values needs $\Omega(L)$ time, and the parent walk uses $O(L)$.

**Complexity:**

| Step | Time | Space |
|---|---|---|
| Preparation | $O(V)$ expected | $O(V)$ |
| `find`, reachable target | $O(L)$ expected | $O(L)$ for the output |
| `find`, other target | $O(1)$ expected | $O(1)$ |
| `path_to_cell` | $O(L)$ expected | $O(L)$ for the output |

The word "expected" refers to the hash tables.

**Variants:**

1. **Any legal path:** Depth-first search with the same parent table is enough, and it has the same costs. The shortest-path answer is also valid here, so I would keep BFS.
2. **Every answer ready in advance:** `ReadyPathFinder` stores a full tuple for each reachable cell. Preparation time and space grow to the sum of all path lengths. A call still copies $L$ values so that the caller cannot damage the stored path.
3. **Distances only:** `fewest_moves` sorts the cells by value and relaxes the outgoing steps of each cell. Every step goes to a larger value, so a cell's distance is final when its turn comes. Sorting makes this $O(V \log V)$ time with $O(V)$ space.
4. **One exact cell:** `path_to_cell` checks the indices and then uses the same parent walk.

**Follow-ups:**

1. **Memory against query speed:** Parent links use $O(V)$ memory and rebuild a path in $O(L)$. Full paths repeat every shared prefix, so their memory is the sum of the path lengths. They save only a constant factor per call when the caller needs a fresh list. If a few targets are very popular, I would keep the parent links and add a small bounded cache of finished paths. To save more memory, a parent needs only one of four directions, so two bits per cell are enough, plus a mark for unreached cells.
2. **Other dynamic programming formulations:** There are three good choices. The first is the forward pass in value order, as in `fewest_moves`. The second is a memoized backward recursion, where a cell asks its smaller neighbors for their distances. It does work only for cells that the queries need, but its depth can reach the path length, so Python needs an explicit stack. The third is BFS, which fills the table in distance order and avoids the sort. The value-order pass also works when moves have different costs, and plain BFS does not.
3. **Entries on a long chain:** For one row of $n$ increasing values, parent links hold $n$ entries. Full paths hold $1 + 2 + \dots + n = n(n+1)/2$ values. A 500 by 500 grid can hold a winding corridor of $250 \cdot 500 + 250 = 125{,}250$ cells between walls, and full paths would then store about 7.8 billion values. Returning a path costs $O(L)$ under either choice, because the output itself has $L$ values.
4. **Testing without large cases:** I would check the given example, a target at the start, equal neighbors, a start that is not the minimum, an unreachable duplicate, and an empty grid. Then I would compare random small grids with a brute force that lists all paths. The check should confirm that a path is legal and has the right length, because several answers can be correct. A long corridor tests the depth.
5. **Equal values allowed:** Steps between equal neighbors go both ways, so the graph has cycles. BFS with a visited check still works after changing one comparison. The value-order pass breaks, because cells with equal values now depend on each other. It would need a small BFS inside each group of equal values.
6. **Updates between calls:** One changed cell can alter many distances, so the simple design marks the tables as stale and rebuilds them on the next call in $O(V)$. That works well when updates are rare and calls are common. If updates are as common as calls, a fresh search that stops early may be just as good.
7. **A start cell per query:** One table per start costs $O(V)$ time and memory, so all starts would cost $O(V^2)$. I would build tables on demand and keep the most recently used ones. For a single pair of cells, I would run a search from both ends.

**Pitfalls:**

- Depth-first search finds a path, but the path need not be shortest. The reconstructed source code uses a stack, which fits its "any path" statement only. I traced that code on `[[1,2],[3,4],[6,5]]`. It returns `[1,2,4,5,6]` for 6, and the shortest path is `[1,3,6]`.
- The longest increasing path problem looks similar, but it has a free start and it maximizes. This problem has a fixed start and it minimizes.
- Storing the last cell for each value, or any cell with that value, breaks the duplicate rule.
- Returning a stored list lets a caller change later answers.
- A recursive search fails on long corridors, because Python's default recursion limit is 1000.
- Python accepts negative indices, so `path_to_cell` must reject them.

**How to say it in the interview:**

1. "I will confirm the rules first: four directions, strictly larger values, a fixed start, a shortest path, and any matching cell."
2. "Searching on every call costs the whole grid each time. The start is fixed, so one search can serve every target."
3. "I run BFS once. For each cell I keep its parent, and for each value I keep the first cell I reach, which is the nearest."
4. "This is a dynamic program over the fewest moves to each cell. I could also fill it in increasing value order, because every step goes to a larger value."
5. "Preparation is linear in the number of cells, and a call costs only the length of the path it returns."
6. "Storing full paths would repeat shared prefixes. I would add a small cache for popular targets only if measurements show a need. Now I will test the example, duplicates, equal neighbors and an empty grid."
