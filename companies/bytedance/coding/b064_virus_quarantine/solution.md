# b064 solution: quarantine a spreading virus on a grid

**Clarifying questions:**

- Do I return the total number of walls? The source says yes, so I only confirm it.
- Is a region ranked by the different healthy cells it threatens, and not by the walls it needs? The source says yes.
- Does the grid border need walls? I assume that it does not, because walls stand only between a region and a healthy cell.
- Do regions connect only through edges, or also through corners? I assume edges only.
- Can two regions tie for the most threatened cells, and which one goes first? The source does not say, so I take the one that comes first in row-major order.
- How large is the grid? The source gives no limit.

**Brute force:** Simulate the days, and start a separate flood fill from every infected cell to find its region. One fill can cost $O(RC)$, and there can be $O(RC)$ infected cells, so one day costs $O((RC)^2)$. The proof below shows that there are $O(\sqrt{RC})$ days, so the total is $O((RC)^{2.5})$.

**Optimal approach:** I would first write the simulation with one shared visited grid. The rules fix every step, so the work is in getting one day right.

1. Flood-fill each active region once. For each region, collect three things: its cells, the set of healthy cells it threatens, and the number of edges to healthy cells.
2. Stop when no region threatens a cell.
3. Pick the region with the largest set, and add its edge count to the answer.
4. Mark its cells with 2, which means walled. Set every cell threatened by the other regions to 1.

The key insight is that the value 2 can replace a list of walls. When a region is walled, each neighbor of it is healthy, or it belongs to a region that was walled before. Every edge to a healthy cell gets a wall, and every edge to an older walled region already has one. The virus can therefore never cross any edge that leaves a walled region. A flood fill that skips cells marked 2 respects every wall.

The set and the edge count must stay separate. The set ranks the regions, and the edge count is the price.

The source advises writing the region search, the threat score and the spread as separate helpers. In `solution.py`, `_threatening_regions` does the first two in one pass, and `_advance` seals the chosen region and then spreads the others. The spread uses sets that were collected before any cell changed, so a cell infected tonight cannot spread again tonight.

It also advises tracing two regions for two days by hand. This is the trace of `[[1,0,0,0,0,1,0]]`, where 2 marks a walled cell:

| Day | Grid at the start | Left region | Right region | Walled | New walls | Infected at night | Grid at the end |
|---|---|---|---|---|---|---|---|
| 1 | `1000010` | threatens 1 cell, 1 edge | threatens 2 cells, 2 edges | right | 2 | column 1 | `1100020` |
| 2 | `1100020` | threatens 1 cell, 1 edge | already walled | left | 1 | none | `2200020` |

On day 3 no region outside the walls is left, so the answer is $2 + 1 = 3$.

**The faster version:** `contain_virus_fast` avoids the daily scan. Each region stores only its frontier, which is the set of healthy cells next to it. When a region spreads, its whole old frontier becomes infected. The next frontier therefore depends only on the cells infected today. A union-find structure merges regions that touch. The walls of the chosen region are counted from its frontier, because each frontier cell has at most 4 neighbors.

**Why it is optimal:** First, I bound the number of days $T$ on which walls are built.

- If an active region threatens nothing, it can never spread, and no new infected cell can appear next to it. It never threatens anything later.
- On day $t$, consider the regions that are walled on later days. They come from at least $T - t$ different regions that are active on day $t$, because a walled region is frozen. By the first point, each of them includes a region that threatens a cell on day $t$. That region spreads into at least one cell that night.
- One newly infected cell has at most 4 neighbors, so at most 4 regions count it. Day $t$ therefore adds at least $(T - t)/4$ new infected cells.
- The grid has $RC$ cells, so $T(T-1)/8 \le RC$. This gives $T = O(\sqrt{RC})$. For a 50 by 50 grid it gives at most 141 days.

The plain simulation scans the grid once per day, so it takes $O((RC)^{1.5})$ time.

The faster version builds frontiers from newly infected cells only, and a cell is infected once. Choosing the region looks at each frontier once per day. All of these regions except the chosen one gain a cell that night, so the same factor of 4 bounds the total choosing work by $O(RC)$. The union-find adds the factor $\alpha(RC)$, the inverse Ackermann function, which is at most 4 for any practical input.

Any correct deterministic algorithm must read every cell when $RC \ge 2$. Take the grid of all zeros, where the answer is 0. Suppose the algorithm skips one cell. If that cell were a 1, it would threaten a neighbor and the answer would be positive, but the algorithm would still return 0. The lower bound is $\Omega(RC)$, so the faster version matches it up to the factor $\alpha(RC)$.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| One flood fill per infected cell | $O((RC)^{2.5})$ | $O(RC)$ |
| One flood fill per region per day | $O((RC)^{1.5})$ | $O(RC)$ |
| Frontiers with union-find | $O(RC \, \alpha(RC))$ | $O(RC)$ |

These bounds treat a hash set operation as $O(1)$, which holds on average. The plain version also sorts the regions each day. The day argument bounds the total length of these lists by $O(RC)$, so the sorting costs $O(RC \log(RC))$ over all days and does not change the bound.

We timed random grids with 1% to 40% of the cells infected, on a busy laptop, so the numbers are rough. At 50 by 50 both versions took about 2 to 3.5 milliseconds. At 600 by 600 the plain version took about 1.1 to 3.0 seconds, and the faster one took about 0.7 to 1.6 seconds. The two were nearly equal at 40%, where the simulation ends after a few days. The plain version is the right one to write in an interview with a limit of 50.

**Variants:** The source shows no variant, so these are our own.

1. **Daily log:** The simulation already knows the first cell, the threat count and the wall count of the chosen region. I store them as one record per day. The base answer is the sum of the wall counts.
2. **Several crews:** I sort the regions by threat and wall the first `crews` of them. The others spread. More crews can build more walls, because regions are closed before they merge. In `[[1,0,1,0,1,0]]` one crew builds 2 walls and loses every cell. Three crews build 5 walls and lose no new cell.
3. **Fewest infected cells:** I try every threatening region on every day and memoize on the grid state. With $K$ threatening regions at the start there can be up to $K!$ orders, because their number drops by at least one each day. The code allows at most 8 regions, so the recursion stays shallow.

**Follow-ups:**

1. **Avoid the daily scan:** I keep one frontier set per region and use union-find for the merges, as described above. The old frontier is fully infected after a spread, so I never copy old sets when two regions merge. I would mention that the gain is small for a 50 by 50 grid.
2. **Is the greedy rule best:** No. In `[[0,0,1,0],[1,0,0,1]]` the greedy rule walls the top cell first, and 7 cells end infected. If we wall the left cell first, only 6 cells end infected. The greedy rule looks one night ahead, and it ignores how much space a region can reach later. The problem states the rule, so the simulation is still correct for the question as asked.
3. **Ties:** I ask first, because the choice can change the answer. In `[[0,0,1,0,1,0]]` both cells threaten 2 cells. Walling the left one first gives 2 walls in total, and walling the right one first gives 3. My code picks the region whose first cell comes earliest in row-major order, so the result is repeatable.
4. **Huge sparse grid:** I store infected cells in a hash set and compute neighbors when I need them. The frontier version then never touches a cell that is far from any infection. Its cost depends on the number of infected cells at the end, plus their neighbors. It also ends on a grid without a border, because the number of threatening regions drops by at least one each day.
5. **Diagonal spread:** I change the neighbor list from 4 to 8 directions, and I use the same list for the flood fill, the threat set and the spread. The price needs a new definition, because a wall on an edge does not clearly block a corner. One choice is to pay for each blocked pair of cells. The day bound still holds with 8 in place of 4.
6. **Testing:** I write a second simulator that stores each wall as an explicit pair of cells and never marks a region as closed. I compare the two on small random grids. I also test a one-cell grid, a fully infected grid, a grid with no infection, a tie, a merge, and a case where the wall count and the threat count rank the regions differently.

**Pitfalls:**

- Do not rank regions by walls. In `[[1,1,0,0],[1,0,1,0],[1,1,0,0]]` the left region has 5 walls but threatens only 3 cells. The single cell threatens 4 cells and goes first.
- Collect the threatened cells of every region before any region spreads. If you spread during the scan, one region can move twice in a night or merge too early.
- A healthy cell that touches one region on three sides counts once in the threat, but it needs three walls. A plain counter gets the threat wrong, so use a set.
- A cell threatened by both a walled region and an active region is still infected that night.
- Mark walled cells with a new value. If they stay at 1, the same region is chosen again and the loop never ends.
- Do not count the grid border as a wall. In Python, an unchecked index of -1 reads the last row without any error.
- Recompute the regions every day, because two of them can merge after a spread.
- Do not use recursion for the flood fill. One region can hold 2,500 cells, and Python's default recursion limit is 1000.
- Stop when no region threatens a cell. A loop that runs while any active cell exists needs a separate exit for a fully infected grid.

**How to say it in the interview:**

1. "Let me confirm the rules. Each day I wall in the region that threatens the most different healthy cells, the others spread one step, and I return the total number of walls. The border needs no wall. Can regions tie?"
2. "This is a simulation, so I will get one day right and repeat it. For each region I need its cells, the set of healthy cells it threatens, and the number of edges to those cells."
3. "The set decides which region I pick, and the edge count is what I pay. These two numbers can rank the regions differently."
4. "I mark the walled region with 2. All its edges are closed, so later flood fills can skip those cells and I do not need to store walls."
5. "One day costs O(RC). The number of days is at most about the square root of 8RC, because every region that is still waiting must infect new cells each night. That is easily fast enough for 50 by 50."
6. "I will trace the grid with 0 0 1 0 on top and 1 0 0 1 below. Day one costs 3 walls, the other two regions merge, and day two costs 2, so the answer is 5. For a much larger grid I would keep a frontier per region and use union-find."
