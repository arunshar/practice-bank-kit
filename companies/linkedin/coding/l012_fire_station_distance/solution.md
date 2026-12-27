# l012: solution

**Clarifying questions:**

- What should an unreachable home return? I keep it at -1 and say so.
- Do stations and lakes keep their codes in the output? I assume that they do.
- May I change the input grid? I copy it by default, and I offer to work in place to save memory.
- Can a truck drive through homes and other stations? I assume that it can.
- Can the grid be empty, or have no stations? I handle both.
- For part 2, does the cap apply to one home's price or to the bill for the whole city?

**Brute force:** Run one breadth-first search (BFS) from each home until it meets a station. Each search can visit the whole grid, so $H$ homes cost $O(H \cdot R \cdot C)$ time. That is $O((RC)^2)$ in the worst case. A search from each station has the same problem when there are many stations.

**Optimal approach:** Run one BFS that starts from all the stations together.

1. Copy the grid and put every station in a queue at distance 0.
2. Take a cell from the front of the queue and look at its four neighbours.
3. A neighbour that still holds -1 is a home that nobody has reached. Write the current distance plus 1 into it and add it to the queue.
4. Stop when the queue is empty. Any home that still holds -1 is unreachable.

The key insight is that the starting station does not matter. Imagine one hidden source joined to every station by a road of length 0. The nearest station distance is then the distance from that one source, so one search answers every home. BFS reaches cells in order of distance, so the first value written into a home is its shortest distance.

The value -1 also serves as the "not visited" mark, so no separate visited set is needed. Lakes hold -2 and never match the check, so they block the search without a special case.

**Why it is correct:** The queue holds distances in non-decreasing order, and the first and last entries differ by at most 1. This is true at the start, when every entry is 0. Taking out a cell at distance $d$ adds only cells at distance $d + 1$ at the back, so it stays true. Cells are therefore processed in order of distance. Take a home whose true distance is $d$. The cell before it on a shortest route has true distance $d - 1$. By induction that cell is processed with the right value, so the home gets at most $d$. Every written value is the length of a real route, so the home cannot get less than $d$.

**Why it is optimal:** The answer is a new grid with $RC$ entries, so writing it takes $\Omega(RC)$ time. The search also takes $O(RC)$ time, so no algorithm can be faster by more than a constant factor.

**Complexity:** The time is $O(RC)$, because each cell enters the queue at most once and has at most four neighbours. The space is $O(RC)$ for the output and for the queue in the worst case, such as a grid that is all stations.

**Variants:**

- **Full coverage time:** The coverage minute of a home equals its distance to the nearest station. The answer is the largest distance in the grid, or -1 if any home still holds -1. A version that counts BFS levels also works, but it often returns one minute too many, because the last level adds no new cells. Taking the largest distance avoids that error. The cost stays $O(RC)$.

**Follow-ups:**

1. **Part 2, tiered costs:** I keep the search unchanged and add a small pure function from distance to price. The price is the base minus a discount at distances 0 and 1. From distance 2 on, it is `min(cap, base + step * (distance - 2))`. The base case at distance 2 falls out of the formula. The amounts live in a table object, so a pricing change does not touch the search. I use integers for money to avoid rounding errors. I would ask about three points: the exact amounts, the shape of the surcharge, and what the cap covers. The source text is cut off, so the numbers in the tests are made up. The whole step costs $O(RC)$.
2. **A new station opens:** Start a BFS at the new station and continue only through cells whose distance gets smaller. This is safe. If a cell $u$ keeps its old distance, then any route through $u$ was already at least as good from the old stations. The time is proportional to the number of changed cells. Closing a station is harder, because distances grow, and a full recomputation is the simple answer.
3. **Which station:** Store a station id for each cell and copy it from the parent when the cell is queued. Ties need a rule, such as the lowest station id. Queue order alone does not promise that rule. To enforce it, take the smallest id among all neighbours at distance $d - 1$ after the distances are known, one distance level at a time.
4. **Slow streets:** BFS assumes that every step costs the same. With non-negative crossing times, use Dijkstra's algorithm with every station in the heap at time 0. The time becomes $O(RC \log(RC))$. If every cost is 0 or 1, a double-ended queue gives $O(RC)$ again.
5. **A huge city:** Split the grid into tiles and give each tile to one worker. Each worker spreads the current frontier inside its tile and sends border cells to its neighbours after each level. The number of rounds equals the largest distance, which is slow for winding routes. To reduce the rounds, each worker can solve its tile fully, exchange border distances, and repeat until no border value improves. The final state is the same, because values only go down and stop when no neighbour can improve them.

**Pitfalls:**

- Running a search for each home looks natural, but it is quadratic in the number of cells.
- Marking a cell when it leaves the queue lets the same cell enter the queue several times. Mark it when it enters.
- A depth-first search does not reach cells in order of distance, so its first value can be too large.
- A two-pass sweep from the top left and then the bottom right is correct only without lakes. A route that goes down, right, up, right and down again defeats it. In the grid `[[0,-2,-1,-1,-1],[-1,-2,-1,-2,-1],[-1,-1,-1,-2,-1]]` the bottom right home is 10 steps away, and two passes never reach it.
- Python accepts index -1, so a missing bounds check wraps to the far side of the grid without an error.
- A home never has distance 0. The discount at distance 0 therefore applies only to the station cell, and it is worth asking what the interviewer means by it.
- Do not pass -1 or -2 to the price function. Those are codes, not distances.

**How to say it in the interview:**

1. "I will first confirm the output: homes get distances, stations and lakes keep their codes, and an unreachable home stays at -1."
2. "The direct way is one search per home. That repeats the same work and is quadratic in the number of cells."
3. "I only need the nearest station, so I can start one BFS from all the stations at once. The first time it reaches a home, that is the shortest distance."
4. "The -1 value doubles as my unvisited mark, and lakes never match it, so they block the search."
5. "Each cell enters the queue once, so time and space are both $O(RC)$. The output has that size, so the time cannot be better."
6. "For the pricing part, I keep the search as it is and add a pure function from distance to price. I would like to confirm what the cap covers before I write it."
