# p053 solution: Shortest grid path when blocked cells can open

**Clarifying questions:**

- May I move in 4 directions or in 8? The report says 4.
- Is the length the number of moves or the number of cells? I return moves.
- What do I return when there is no route, or when an end is blocked? I return -1.
- What does converting a blocked cell mean? The route may clear cells itself, or cells may open over time between queries. These are two different problems.
- If the route clears cells, is there a limit, and does clearing take a move? I assume a limit and no extra move.
- If cells open over time, does the start stay fixed? Can cells close again?

**Brute force:** Set the start to 0 and every other open cell to unknown. Sweep the grid and lower each cell to one more than its smallest neighbor. Stop when a sweep changes nothing. A shortest route has fewer than $mn$ moves, so there are at most $mn$ sweeps and the time is $O((mn)^2)$. The space is $O(mn)$. For the clearing variant, the brute force also tries every set of up to $k$ blocked cells. The tests use both as independent checks.

**Optimal approach:** Treat each open cell as a node, with an edge between open neighbors. Every move costs 1, so breadth-first search (BFS) finds shortest distances. It visits all cells at distance 0, then distance 1, then distance 2, and so on. The first time it reaches a cell, it has used the fewest moves.

The key insight is that no cell needs a second visit, because a later arrival cannot be shorter. I mark a cell when it enters the next level, so it enters only once.

The code copies the grid into one flat array with a blocked border around it. A neighbor is then one addition away, and the border replaces the bounds checks.

**Why it is optimal:** The answer is correct by induction on the distance $d$. Suppose level $d$ holds exactly the cells at distance $d$. A cell at distance $d+1$ has a neighbor at distance $d$, so it is found from that level. It was not found earlier, because earlier levels hold only smaller distances.

The time also matches a lower bound in the worst case. Take a grid whose open cells form one winding corridor, with the start and target at its ends. Full rows alternate with rows that have one gap, so the corridor can hold at least $mn/2$ cells. Every corridor cell lies on the only route. If an algorithm skips one of them, blocking that cell changes the answer to -1 and the algorithm cannot notice. So the worst case needs $\Omega(mn)$ reads.

**Complexity:** The time is $O(mn)$, because each cell enters once and checks 4 neighbors. The space is $O(mn)$. On a fully open grid of 2000 by 2000 cells, the code took 0.6 to 1.0 seconds in two runs on a Mac.

**Variants:**

- **The route clears cells:** The state is now the cell plus the number of clears used so far. The search may need the same cell twice, because a slower arrival can have more clears left. States come out in order of moves, so an arrival helps only if it used strictly fewer clears than every earlier arrival at that cell. I store the fewest clears used per cell and drop every other arrival. Each cell enters at most $k+1$ times, so the time is $O(mn(k+1))$.
- **A large limit:** Let $d$ be the distance on an empty grid. That is the row gap plus the column gap with 4 directions, and the larger gap with 8. A direct route has $d-1$ cells between its ends. If the limit pays for all of them plus any blocked ends, the answer is $d$. The search therefore runs only when $k \le d+1$, and the time is at most $O(mn \cdot \min(k+1, m+n))$. I do not claim that this bound is the best possible.
- **Cells open over time:** Store the distance from the fixed start to every cell. Opening a cell can only lower distances. The opened cell gets one more than its smallest neighbor. A BFS from it then pushes improvements outward and stops where nothing improves. A query is one lookup.
- **Eight directions:** Add the four corner offsets. Every move still costs 1, so the same searches work.
- **Fewest clears:** Entering an open cell costs 0 and entering a blocked cell costs 1. A 0-1 BFS handles this with a double-ended queue. Cost 0 goes to the front and cost 1 goes to the back. The time is $O(mn)$.

**Follow-ups:**

1. **Clearing obstacles:** I first ask for the limit. With a limit $k$, I run BFS on the pair of cell and clears used. With no limit and no cost, the answer is just the distance on an empty grid. If clearing costs extra moves, the edges have different weights and I use Dijkstra's algorithm.
2. **Many openings and repeated queries:** The choice depends on how many updates arrive per query.
   - **Rerun BFS:** Updates cost $O(1)$ and each query costs $O(mn)$. This is simple, and it is right when updates are frequent and queries are rare.
   - **Cache per source:** Store one BFS result with a grid version number, and rerun only after a change. This helps when many queries fall between changes.
   - **Repair the distances:** This is the class in `solution.py`. An update costs time proportional to the number of cells that improve, plus a constant. A query with the fixed start costs $O(1)$. One opening can improve many cells, so a single update can still cost $O(mn)$.
   - **Why the repair is correct:** A new shorter route must pass through the opened cell. If a cell on the way does not improve, then no cell past it improves through it either. So the search can stop there.
   - **Batches:** When many cells open at once, one fresh BFS can cost less than many repairs.
3. **Both ends change:** A stored distance table serves only one source. I run a fresh search per query, or keep one table for each popular source. When cells only open, union-find on the open cells tells me quickly whether any route exists. That skips the search when the answer is -1, but it does not give distances.
4. **Cells close again:** Closing is harder, because distances grow and each cell must find new support. The simple answer is to rerun BFS after a closing. Lifelong Planning A* and D* Lite are known methods that repair a route after changes in both directions. Their worst case is no better than a fresh search, but they do well when changes are small and local.
5. **Return the route:** Store the parent of each cell when it enters the queue. Walk back from the target and reverse the list. In the clearing variant, the parent belongs to the pair of cell and clears used. With the distance table, I can walk from the target to any neighbor whose distance is one smaller.
6. **One query on a large grid:** I can search from both ends and stop when the two searches meet with a proven shortest total. I can also use A* with the row gap plus the column gap as the estimate. Both often visit fewer cells, and the worst case stays $O(mn)$.

**Pitfalls:**

- Marking a cell when it leaves the queue lets the same cell enter several times.
- A single visited flag per cell is wrong for the clearing variant. A fast arrival with no clears left would block a slower arrival that can still finish.
- A blocked start is easy to forget. The base problem returns -1, and the clearing variant charges one clear for it.
- A negative coordinate silently reads from the end of a Python list, so the code raises `ValueError`.
- A recursive depth-first search does not give shortest distances, and it would also pass Python's default recursion limit of 1000 on a large grid.
- `list.pop(0)` is linear in the list length. Use level lists or `collections.deque`.

**How to say it in the interview:**

1. "I will confirm the rules first. I assume 4 directions, a length counted in moves, and -1 when there is no route."
2. "Every move costs the same, so BFS gives the shortest path. The first arrival at a cell is the best one."
3. "I will code it with one list per level and mark cells when they enter. That is $O(mn)$ time and space."
4. "For converting cells, do you mean that my route may clear up to $k$ cells, or that cells open between queries?"
5. "If my route clears cells, I add the clears used to the state. I keep an arrival only if it used fewer clears than earlier ones."
6. "If cells open between queries, I keep distances from the start and repair only the cells that improve. If updates far outnumber queries, I rerun BFS instead. I will finish by tracing a small wall, a blocked start and an unreachable target."
