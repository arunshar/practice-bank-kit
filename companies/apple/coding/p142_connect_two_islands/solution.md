# p142: Fewest water cells to flip to join two islands

**Clarifying questions:**

- Do cells connect through corners? The first example says no, because it needs one flip.
- Is it certain that there are exactly two islands? Yes.
- Do you want the number of flips or the cells? The number. I can return the cells with a small change.
- May I change the grid to mark visited cells? I assume no, so I keep a separate table.

**Brute force:** Try every set of water cells, from the smallest size up, and check whether one island remains. The number of sets grows exponentially, so this works only for tiny grids. A better simple method compares every land cell of one island with every land cell of the other. The answer is the smallest value of $|\Delta r| + |\Delta c| - 1$. That takes $O(n^2)$ to find the islands and up to $O(n^4)$ for the pairs.

**Optimal approach:** Find all cells of one island. Then grow that island outward by one layer at a time until it touches the other one. The number of complete layers is the answer.

The key insight is that the smallest set of flips is a shortest path. Any set of flips that joins the islands contains a path from one island to the other. The water cells on that path are enough on their own, so the smallest set is the path with the fewest water cells. Breadth-first search finds it, and every cell of the first island is a starting point with distance 0.

1. Scan for the first land cell, and collect its whole island with an explicit list.
2. Put all its cells into a queue with distance 0.
3. Take a cell from the queue and look at its four neighbors.
4. Give each unvisited water neighbor the distance of the current cell plus 1, and put it into the queue.
5. When a neighbor is land that has no distance yet, it belongs to the other island. Return the distance of the current cell.

On example 2, the first island is the cell (0,1). The table shows the distances that the search gives:

```
1  0  1
2  1  2
3  2  X
```

The cell (1,2) has distance 2 and touches the other island at `X`, so the answer is 2. The cell (2,1) also has distance 2 and touches `X`, so there is more than one cheapest bridge.

The search takes cells in the order of their distance. The first contact therefore gives the smallest distance.

**Why it is optimal:** Any correct deterministic algorithm needs $\Omega(n^2)$ reads in the worst case. Suppose one island is the single cell (0,0), and the other island is one single cell somewhere else.

- The second cell cannot be (0,1) or (1,0), because the two would be one island. That leaves $n^2 - 3$ places.
- While every cell it reads is water, the algorithm knows only that the second cell is among the unread places.
- It can stop early only if all unread places give the same answer. The answer for the cell $(r,c)$ is $r + c - 1$, so these places lie on one anti-diagonal, which has at most $n$ cells.

It must therefore read at least $n^2 - 3 - n$ cells. The search reads each cell a constant number of times, so it matches this bound up to a constant factor.

**Complexity:** Let $N$ be the number of cells, which is $n^2$ for the source grid.

| Function | Time | Extra space |
|---|---|---|
| `fewest_flips`, with or without corners | $O(N)$ | $O(N)$ |
| `cheapest_bridge` | $O(N \log N)$ expected | $O(N)$ |
| `closest_islands` | $O(N)$ | $O(N)$ |

These bounds include the check of the input and the count of the islands. The word "expected" comes from the dictionaries and the set in `cheapest_bridge`. No function uses recursion.

**Variants:**

- **A, corners count:** Use eight moves in both the flood fill and the search. Nothing else changes.
- **B, show the cells:** Store for each cell the cell it was reached from. When the search reaches the other island, follow these links back and collect the water cells.
- **C, prices:** Equal layers no longer work, because a longer path can be cheaper. Dijkstra's algorithm handles this. Entering a water cell costs its price, entering land costs 0, and a `None` cell is skipped. The price of a cell does not depend on the side from which you enter it. Each cell therefore enters the heap only once, from the first cell that reaches it. An empty heap means that no bridge exists. The same function covers variant B with the price 1 everywhere.
- **D, many islands:** Start the search from all islands at the same time, and mark each water cell with the island that reached it first. Two neighbor cells with different marks give a bridge of `steps[u] + steps[v]` flips. Take the smallest one over all neighbor pairs. This finds the true minimum. Walk along a shortest bridge, and somewhere the mark changes between two neighbors. Their distances are at most the lengths of the two parts of that bridge.

**Follow-ups:**

1. **Recursion:** A recursive flood fill goes one level deeper for each new cell. An island in a 100 by 100 grid can be a winding path of thousands of cells, and Python's default recursion limit is 1000. I use an explicit list or queue. Raising the limit is a weak fix, because the program can then run out of stack memory.
2. **A formula:** The answer is the smallest $|\Delta r| + |\Delta c|$ between two land cells of different islands, minus 1. Take the closest pair. A path that moves straight along the row and then along the column has exactly that many cells between them. None of these cells can be land, because it would give a closer pair. The formula stops working when some cells are blocked or when cells have different prices.
3. **Starting island:** The answer is the same from either island, because a path can be read in both directions. The number of water cells that the search visits can differ, but the order of growth does not change. I start from the first one that the scan finds.
4. **All islands must join:** This is a Steiner tree problem, which is NP-hard in general when the number of islands is part of the input. Joining the closest pairs one by one is a simple heuristic, and it can be wrong. Take four single cells around one shared water cell. One flip in the middle joins all four, but pairwise bridges may pick three other cells. For a small number $k$ of islands, dynamic programming over subsets of islands gives the exact answer in about $O(3^k N + 2^k N \log N)$ time.
5. **Billions of cells:** First I store one bit per cell, so $10^{10}$ cells take about 1.25 GB. If that is still too much, I read the grid row by row and keep only the previous row in memory. Each row gets temporary island labels, and union-find records which labels are the same island. I write the land cells that touch water to disk, because only these can be an end of the bridge. The formula from follow-up 2 then needs the closest pair between two point sets, which a sweep can find in $O(b \log b)$ for $b$ such cells.
6. **Tests:** I compare with every set of flips on tiny grids, and with the formula on larger random grids. I add islands that touch at a corner, one island inside another, opposite corners of a 100 by 100 grid, and a long winding island.

**Pitfalls:**

- Starting the search before the whole first island is marked can report a cell of the same island as the other one.
- Returning the distance of the land cell gives one too many. The last move onto land needs no flip.
- A cell must be marked when it enters the queue. Marking it later lets it enter several times.
- Depth-first search for the bridge finds some path, and that path may not be the shortest.
- Writing 2 into the grid to mark the first island changes the caller's data.

**How to say it in the interview:**

1. "The first example tells me that corners do not connect, so I use four neighbors."
2. "The smallest set of flips is a shortest path of water cells between the islands."
3. "I flood fill one island to collect its cells. Then I run a breadth-first search from all of them at distance 0."
4. "When the search first touches land outside the first island, the distance so far is the number of flips."
5. "Both phases visit each cell a constant number of times, so the time and the space are $O(n^2)$."
6. "I use an explicit list for the flood fill, because a winding island would exceed the recursion limit."
