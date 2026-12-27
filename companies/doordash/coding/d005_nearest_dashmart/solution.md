# d005: Distance to the nearest DashMart on a grid, solution

**Clarifying questions:**

- What value should an obstacle cell get? The choices are a sentinel, or the number of steps when obstacles are treated as open floor.
- What value should a cut-off floor cell get, and is it -1 or infinity?
- What should the result be when the map has no DashMart?
- Are only four directions allowed, and does every step cost 1?
- Do you want the full grid, or answers for a list of locations? Should a location outside the map raise an error?

The source says that agreeing on this contract counts about as much as the code. Write the agreed answers as comments before you start.

**Brute force:** Run one breadth-first search (BFS) from every cell and stop at the first DashMart. BFS visits cells in rings of equal step count, so the first DashMart it meets is the nearest. Each search can touch all $RC$ cells, so the total time is $O((RC)^2)$. The extra space is $O(RC)$ per search. Running one search per DashMart and keeping the minimum takes $O(k \cdot RC)$ for $k$ DashMarts, which is just as slow when $k$ grows with the map.

**Optimal approach:** Turn the question around and search outward from the DashMarts. Moves work in both directions, so the steps from a cell to a DashMart equal the steps from that DashMart to the cell. Put every DashMart into one queue at distance 0 before the search starts. Then run one ordinary BFS. This is called multi-source BFS.

The picture is an extra imaginary cell with a free link to every DashMart. The distance from that cell is the distance to the nearest DashMart, and one search finds it for the whole map.

The queue holds cells in nondecreasing step count, and its values differ by at most 1. The first visit to a cell is therefore along a shortest route, so the value is final when it is first written.

For obstacle values under `OBSTACLE_AS_OPEN`, run the same search a second time and let it pass through `x`. Use the second table only for obstacle cells. Floor cells keep the first table.

**Why it is optimal:** The output has $RC$ values, and writing them takes at least $RC$ operations. The search queues each cell at most once and checks four neighbors, so it matches that bound up to a constant.

**Complexity:** The time is $O(RC)$ and the space is $O(RC)$ for the tables and the queue. The second search doubles the work, and the bound stays the same. The query version takes $O(RC + Q)$ time for $Q$ locations.

**Variants:**

1. **Query list:** Build the table once and read one value per location. A DashMart location gives 0 with no special case. A blocked location follows the same obstacle rule as the grid version, and a cut-off location gives the sentinel. Check the bounds first, because a negative index would read from the end of a Python list without an error.

**Follow-ups:**

1. **What value should an obstacle cell get?** I would ask, because each reading has a different use. A sentinel is right if nobody can stand on an obstacle, and it needs one search. The obstacle-ignoring value is the usual answer in the source, and it needs the second search. That value equals the smallest Manhattan distance to a DashMart, because an open rectangle always has a direct route between two cells. A third reading is 1 plus the smallest walking value among the open neighbors, for a person who starts on the obstacle and steps off it. The three readings can give three different numbers, so I would confirm with one small example.
2. **Which DashMart is nearest?** Store an owner id beside each distance and copy it when a cell passes its value to a neighbor. The cost stays $O(RC)$. Ties need a rule. For the smallest id, a cell takes the minimum owner among all neighbors that are one step closer, and this is done one ring at a time.
3. **What if there are few queries on a very large map?** Search outward from the query location and stop at the first DashMart. If the answer is $D$, the search queues only cells within $D$ steps, plus perhaps some in the next ring. There are at most $2D^2 + 2D + 1$ cells within $D$ steps. This is better when stores are close and $Q$ is small. A cut-off location still explores its whole region, so I would cache region labels if that is common.
4. **What if a DashMart opens or closes?** An opening can only lower values. Start a BFS at the new store and continue only through cells whose value improves. A closing can raise values, so it is harder. With owner ids, clear the cells that the closed store owned and refill them from the cells on their border, in increasing distance. A full rebuild in $O(RC)$ is simpler, and I would start there. Readers should keep the old table until the new one is ready.
5. **What if cells have different costs?** BFS is no longer correct, because fewer steps may cost more. Use Dijkstra's algorithm with all DashMarts in the heap at cost 0. The time becomes $O(RC \log(RC))$. If the cost depends on direction, search the reversed moves, because the search runs from the store to the customer.

**Pitfalls:**

- Some candidates run a separate search per DashMart. Taking the minimum over those searches is correct but slow. Sharing one visited table across separate searches gives wrong distances.
- Mark a cell when it enters the queue. Marking it on removal lets the same cell enter more than once.
- Do not reuse the obstacle-ignoring table for floor cells. In Example 2 it would report 2 for a cell that is really 6 steps away.
- A cut-off floor cell can have the value -1 beside an obstacle with a positive value. This looks odd but follows from the contract, so say it aloud.
- `[[None] * C] * R` repeats one row object $R$ times. Build each row separately.
- A recursive search can fail on long routes, because Python's default recursion limit is 1000. Depth-first search also does not give shortest routes by itself.

**How to say it in the interview:**

1. "I want to fix the contract first. What should obstacle cells and cut-off cells return, and what if there is no DashMart?"
2. "A search from every cell works, but it repeats the same work and takes $O((RC)^2)$."
3. "Moves are reversible, so I will search from all DashMarts together. They all start in the queue at distance 0."
4. "Cells leave the queue in order of distance, so the first value I write for a cell is final."
5. "For obstacle values I run the same function again with obstacles open, and I use it only for `x` cells."
6. "I will test a detour, a cut-off cell, a map with no store and a single cell. Time and space are both $O(RC)$, and queries become table lookups."

**Practice:** The source suggests LeetCode 994 (Rotting Oranges) and 542 (01 Matrix) as drills for the same pattern.
