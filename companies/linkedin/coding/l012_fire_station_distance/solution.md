# l012: solution

**Clarifying questions:**

- What should an unreachable home return? I keep it at -1 and say so.
- Do stations and lakes keep their codes in the output? I assume that they do.
- May I change the input grid? I copy it by default, and I offer to work in place to save memory.
- Can a truck drive through homes and other stations? I assume that it can.
- Can the grid be empty, or have no stations? I handle both.
- For Part 2, what are the exact percentages at distances 0 and 1, and how does the surcharge grow after distance 2?
- Does the cap apply to one home's price or to the bill for the whole city?
- How do I round a price that is not a whole unit?

**Brute force:** Run one breadth-first search (BFS) from each home until it meets a station. Each search can visit the whole grid, so $H$ homes cost $O(H \cdot R \cdot C)$ time. That is $O((RC)^2)$ in the worst case. The other direct plan runs one search from each of the $S$ stations and keeps the smaller value in each cell. It costs $O(S \cdot R \cdot C)$ time, so it gets slower as stations are added. Both plans need $O(RC)$ space for the visited marks, the queue and the best values.

**Optimal approach:** Run one BFS that starts from all the stations together. This is the same pattern as the well-known "Rotting Oranges" problem.

1. Copy the grid and put every station in a queue at distance 0.
2. Take a cell from the front of the queue and look at its four neighbours.
3. A neighbour that still holds -1 is a home that nobody has reached. Write the current distance plus 1 into it and add it to the queue.
4. Stop when the queue is empty. Any home that still holds -1 is unreachable.

The key insight is that the starting station does not matter. Imagine one hidden source joined to every station by a road of length 0. The nearest station distance is then the distance from that one source, so one search answers every home. BFS reaches cells in order of distance, so the first value written into a home is its shortest distance.

The value -1 also serves as the "not visited" mark, so no separate visited set is needed. Lakes hold -2 and never match the check, so they block the search without a special case.

For Part 2, I keep the search unchanged and add a small pure function from distance to price. The function first picks a percentage of the base: 100 minus the discount at distances 0 and 1, and `100 + step * (distance - 2)` from distance 2 on. The formula gives exactly 100 percent at distance 2, so the base price needs no branch. Then it computes `base * percent / 100`, rounds once and applies the cap. The percentages live in a table object, so a pricing change does not touch the search. If the interviewer hands over an explicit list of percentages, I replace the formula with a lookup and ask what happens after the last entry.

**Why it is correct:** The queue holds distances in non-decreasing order, and the first and last entries differ by at most 1. This is true at the start, when every entry is 0. Taking out a cell at distance $d$ adds only cells at distance $d + 1$ at the back, so it stays true. Cells are therefore processed in order of distance. Take a home whose true distance is $d$. The cell before it on a shortest route has true distance $d - 1$. By induction that cell is processed with the right value, so the home gets at most $d$. Every written value is the length of a real route, so the home cannot get less than $d$.

**Why it is optimal:** The answer is a new grid with $RC$ entries, so writing it takes $\Omega(RC)$ time. The search also takes $O(RC)$ time, so no algorithm can be faster by more than a constant factor.

**Complexity:** The time is $O(RC)$ for Part 1, because each cell enters the queue at most once and has at most four neighbours. The output takes $O(RC)$ space. The deque needs extra space in proportion to the largest frontier, which is $O(RC)$ in the worst case, such as a grid that is all stations. Part 2 adds $O(1)$ work per cell, so it also runs in $O(RC)$ time and space.

**Variants:**

- **Response time per cell:** Coverage reaches a home when a truck from the nearest station could arrive, so the time is the distance multiplied by the minutes per step. I multiply only the positive values, because -1 and -2 are codes. The cost stays $O(RC)$.
- **Full coverage time:** The coverage minute of a home equals its distance to the nearest station. The answer is the largest distance in the grid, or -1 if any home still holds -1. A version that counts BFS levels also works, but it often returns one minute too many, because the last level adds no new cells. Taking the largest distance avoids that error. The cost stays $O(RC)$.

**Follow-ups:**

1. **Time and the number of stations:** The search that starts from all stations takes $O(RC)$ time for any number of stations. Every station is only another cell that is in the queue at the start, and each cell still enters the queue at most once. The plan with one search per station takes $O(S \cdot RC)$ time, because every search may visit the whole grid again. I say this right after the first plan, because the interviewer asks for it then.
2. **Queue memory:** The live part of the queue holds cells from at most two neighbouring distances, so its size follows the frontier. A list with a moving head index gives the same answers, but it never releases the cells behind the head. At the end it holds every station and every home that was reached. I counted both on an open 301 by 301 grid with one station in the middle. The deque held at most 602 cells, and the list ended with all 90,601.
   - Use a real deque that frees entries at the front, or keep two lists, one for the current distance and one for the next, and drop the old one after each level.
   - Store one integer `row * cols + col` per cell, which is smaller than a tuple.
   - Put only the stations with an unreached home beside them in the queue at the start. This helps when stations form large blocks, but it does not improve the worst case.
   - With no queue at all, scan the whole grid once per distance and extend the cells that hold the current distance. This needs $O(1)$ extra space and $O(RC \cdot L)$ time, where $L$ is the largest distance.
3. **A new station opens:** Start a BFS at the new station and continue only through cells whose distance gets smaller. This is safe. If a cell $u$ keeps its old distance, then any route through $u$ was already at least as good from the old stations. The time is proportional to the number of changed cells. Closing a station is harder, because distances grow, and a full recomputation is the simple answer.
4. **A bill for the city:** I add the prices of all cells that have one, and I apply the city cap to the sum. This takes $O(RC)$ time. It is the second reading of the source's cap, so I ask which reading the interviewer means.
5. **Which station:** Store a station id for each cell and copy it from the parent when the cell is queued. Ties need a rule, such as the lowest station id. Queue order alone does not promise that rule. To enforce it, take the smallest id among all neighbours at distance $d - 1$ after the distances are known, one distance level at a time.
6. **Slow streets:** BFS assumes that every step costs the same. With non-negative crossing times, use Dijkstra's algorithm with every station in the heap at time 0. The time becomes $O(RC \log(RC))$. If every cost is 0 or 1, a double-ended queue gives $O(RC)$ again.
7. **A huge city:** Split the grid into tiles and give each tile to one worker. Each worker spreads the current frontier inside its tile and sends border cells to its neighbours after each level. The number of rounds equals the largest distance, which is slow for winding routes. To reduce the rounds, each worker can solve its tile fully, exchange border distances, and repeat until no border value improves. The final state is the same, because values only go down and stop when no neighbour can improve them.

**Pitfalls:**

- Running a search for each home looks natural, but it is quadratic in the number of cells.
- Marking a cell when it leaves the queue lets the same cell enter the queue several times. Mark it when it enters.
- A depth-first search does not reach cells in order of distance, so its first value can be too large.
- A two-pass sweep from the top left and then the bottom right is correct only without lakes. A route that goes down, right, up, right and down again defeats it. In the grid `[[0,-2,-1,-1,-1],[-1,-2,-1,-2,-1],[-1,-1,-1,-2,-1]]` the bottom right home is 10 steps away, and two passes never reach it.
- Python accepts index -1, so a missing bounds check wraps to the far side of the grid without an error.
- A home never has distance 0. The discount at distance 0 therefore applies only to the station cell, and it is worth asking what the interviewer means by it.
- Do not pass -1 or -2 to the price function. Those are codes, and the function rejects them.
- A percentage is easy to code as a fixed amount by mistake, and a base price of 100 hides the error. Test with another base.
- `base // 100 * percent` loses money when the base is not a multiple of 100. Multiply first and divide last.
- Test the price at distances 0, 1, 2 and 3, at the last distance below the cap and at the first distance above it. Those are the places where the rule changes.
- The round has a third part that no candidate reached, so Parts 1 and 2 must go fast. A good target for the search is less than 15 minutes.
- In the AI-assisted version, one candidate had to review every line that the assistant wrote before the next part was opened. Keep time for that review.

**How to say it in the interview:**

1. "I will first confirm the output: homes get distances, stations and lakes keep their codes, and an unreachable home stays at -1."
2. "The direct way is one search per home. That repeats the same work and is quadratic in the number of cells."
3. "I only need the nearest station, so I can start one BFS from all the stations at once. The first time it reaches a home, that is the shortest distance."
4. "The -1 value doubles as my unvisited mark, and lakes never match it, so they block the search."
5. "Each cell enters the queue once, so time and space are both $O(RC)$. The output has that size, so the time cannot be better."
6. "That bound does not depend on the number of stations. One search per station would multiply it by the number of stations."
7. "My queue is a real deque, so its memory follows the frontier. A list with a moving head would end up holding every cell that was reached."
8. "For the pricing part, I keep the search as it is and add a pure function from distance to price. I would like to confirm the percentages, the rounding and what the cap covers before I write it."
