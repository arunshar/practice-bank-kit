# u032 solution: Maximum number of points from grid queries

Let $N$ be the number of cells and $Q$ the number of queries. At the source limits, $N = 10^6$ and $Q = 10^4$.

**Clarifying questions:**

- Is the comparison strict, and does it apply to the top-left cell too?
- Does each cell count once, even when the walk passes it again?
- Do I have all queries at the start, or do they arrive one at a time?
- Are the values bounded, and may they be negative?
- May I modify the grid, or should I keep a separate visited array?

**Brute force:** Run a new search from the top-left cell for every query. This takes $O(QN)$ time and $O(N)$ space. At the limits it is about $10^{10}$ cell visits, which is far too slow. The tests use it as the reference.

**Optimal approach:** When $q$ grows, no open cell closes. The region for a small query is therefore part of the region for a larger one, so one search can serve all queries.

Give each cell a level. The level is the smallest possible maximum value on a path from the start to that cell, with both ends included. A cell counts for $q$ exactly when its level is less than $q$. The answer to a query is therefore the number of levels below $q$.

One search finds the cells in order of level:

1. Keep a min-heap of discovered cells that are still closed. It starts with the top-left cell.
2. Pop the cell with the smallest value. When this value is larger than the current level, the level rises to it.
3. Explore from that cell with a plain stack. A new neighbor with a value at or below the current level goes on the stack, and a higher neighbor goes into the heap.
4. For each distinct level, store the total number of cells opened so far.
5. For each $q$, use binary search to find how many stored levels are below $q$, and read the total.

The search stops when the level reaches the largest query, because no query can use the remaining cells.

On the source example, the search opens cells at the levels 1, 2, 3, 5 and 7, and the totals are 1, 3, 5, 8 and 9. Three levels are below 5, so `q = 5` gives 5. Four levels are below 6, so `q = 6` gives 8.

**A common equivalent form:** Many solutions sort the queries with their original positions. For each query in rising order, they pop heap cells with a value below $q$ and add to a running count. This is the same search, and the binary search simply removes the need to sort and restore the order.

**Why it is correct:** The heap holds every closed neighbor of the explored region. A path that leaves the region must pass through one of these cells, so its maximum is at least the smallest heap value. The popped cell reaches exactly that bound, or the current level if that is higher. Its level is therefore final when it is popped. A stacked neighbor has a value at or below the current level, and it gets that level for the same reason.

**Why it is optimal:** Any correct method needs $\Omega(N + Q)$ time in the worst case. Take a grid of ones and the query 2, whose answer is $N$. If a method skips one cell, that cell could hold 2 and the answer would be smaller. The method also has to write $Q$ answers. The heap solution is a factor of about $\log N$ above this bound, so I do not claim that it is the best possible. Follow-up 3 shows how bounded values remove the logarithm.

**Complexity:** Each cell enters the heap or the stack once. The search takes $O(N \log N)$ time and $O(N)$ space. The queries take $O(Q \log N)$ time.

**Variants:**

1. **Queries arrive one at a time:** The stored levels and totals do not depend on the queries. `GridPointCounter` runs the full search once in $O(N \log N)$ time, and each `count(q)` is one binary search. It cannot stop early, because it does not know the largest query.
2. **Smallest query for each cell:** The answer for a cell is its level plus 1, because values are integers and the rule is strict. `smallest_queries` runs the same search and writes the level into each cell.
3. **Each query has its own start:** One search no longer serves all queries, because the regions grow from different places. `points_from_starts` sorts the cells by value and the requests by `q`. It opens all cells with a value below `q` and joins open neighbors with union-find. The answer is the size of the group that holds the start, or 0 when the start is closed. This takes $O(N \log N + Q \log Q)$ time for the sorting, plus near-constant amortized time per union-find step.

**Follow-ups:**

1. **Depth-first search with optimizations:** Sort the queries and keep the visited set between them. Store each closed neighbor in a list, and continue from that list at the next query. Compute repeated queries once. Every cell is then expanded once, but each query still scans the whole list of closed cells. That scan can cost $O(QN)$ in the worst case. A heap in place of the list removes the scan, and this gives the solution above. The search also needs an explicit stack, because a path can hold hundreds of thousands of cells and Python's default recursion limit is 1000.
2. **Cells equal to the query are open:** Count the levels at or below $q$. In the code, `bisect_left` becomes `bisect_right`. For integers, this equals asking the original question with $q + 1$.
3. **Bounded values:** Replace the heap with one bucket per value from 1 to $V$, where $V = 10^6$. The level never decreases, so one pointer moves through the buckets once. The search then takes $O(N + V)$ time. A prefix count per value answers each query in $O(1)$. The cost is $O(V)$ extra memory, and the method depends on a small value range.
4. **Diagonal steps:** Only the neighbor function changes, from four directions to eight. The argument does not use the number of neighbors.
5. **Values change between queries:** A changed value can alter the levels of many cells, so the stored totals become invalid. The simple answer is to run the search again after a batch of changes. When changes are frequent and queries are few, one direct $O(N)$ search per query is cheaper than a rebuild. I would ask for the ratio of changes to queries before I choose.
6. **Testing without running:** I would trace the source example by hand. Then I would check a closed start, a value equal to the query, low cells behind a high wall, and repeated queries in mixed order. With an editor that runs code, I would add a random comparison with the brute force.

**Pitfalls:**

- The start cell can be closed. A search that counts it without a check returns 1 where the answer is 0.
- A low cell behind a wall opens only with the wall. Sorting all cell values and counting those below $q$ gives a wrong answer.
- Mark a cell as seen when it is discovered. If you mark it when it is popped, one cell can enter the heap several times and may be counted twice.
- When you sort the queries, return the answers in the original order.
- The comparison is strict, so a value equal to $q$ must not count.
- Recursion fails on long paths.

**How to say it in the interview:**

1. "I will confirm two rules first: the comparison is strict, and it also applies to the start cell."
2. "The direct method searches again for each query. That is up to $10^{10}$ steps, so I want to share work between queries."
3. "A larger query only opens more cells. I can therefore grow one region and never undo anything."
4. "I keep the closed border cells in a min-heap. The smallest one is always the next cell to open."
5. "I record how many cells are open at each level. Each query is then a binary search, and the original order stays intact."
6. "The cost is $O(N \log N + Q \log N)$ time and $O(N)$ space. I will trace the example and then test a closed start and a wall."

**Related entry:** The closest entry is g022 in the Google bank, which finds the smallest maximum on a path between two cells. That is the level of one cell here. This entry was written from scratch.
