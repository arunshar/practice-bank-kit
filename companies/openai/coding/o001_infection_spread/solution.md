# o001 solution: Infection spread on a grid, in five parts

**Clarifying questions:**

- Do cells touch in 4 or in 8 directions? I assume 4 and keep the direction list in one place.
- Do I return the day of full infection or the day on which nothing changes? I assume full infection, with `-1` when it never happens.
- What should an empty grid return? I assume 0.
- In part 3, does a cell recover before or after it spreads on day `t + D`? The rule says before.
- Is `K` a threshold for infection, for death, or for both?
- In part 5, do I choose once or each day, may I skip, and does the fire kill healthy cells?

Listen to the whole description before you write code. One reported candidate started early and missed that the round began with recovery and 8 directions.

**Brute force:** Keep two copies of the grid. On each day, read all counts from the old copy and write all changes to the new copy. In parts 1, 2 and 4A, stop when the goal is reached or nothing changes. When cells recover or die, stop only when no infected cell remains, because quiet days can pass before the next timer ends. The time is $O(MN \cdot T)$ for $T$ days, and the space is $O(MN)$. On a single row with one infected end, $T = N - 1$, so this can reach $O((MN)^2)$. It is simple and correct, and it is an acceptable first version.

**Optimal approach:** Use a breadth-first search that starts from all infected cells at once.

The key insight is that a healthy cell can become infected only just after one of its neighbors was infected. So each day needs to look only at the neighbors of yesterday's new cells, which form the frontier.

1. **Part 1:** Put all infected cells in the frontier with day 0. For each day, infect the healthy neighbors of the frontier, and make them the next frontier. The answer is the last day that infected a cell. If a healthy cell remains, return `-1`.
2. **Part 2:** Skip immune cells when you look at neighbors. The rest is the same.
3. **Part 3:** For $D \ge 2$, an infected cell infects all its healthy neighbors on its first active day, while it is still infected. Recovery therefore never changes who is infected or when. The last cell is infected on day $L$, which part 1's search gives, and it recovers on day $L + D$. For $D = 1$, each source is immune before it spreads, so the answer is 1. With no source, the answer is 0.
4. **Part 4A:** Give each healthy cell a counter of infected neighbors. Each frontier cell adds 1 to its healthy neighbors. A cell is infected on the day on which its counter reaches exactly `K`. Parts 1 and 2 are the case `K = 1`.

If the interviewer wants part 3 as a simulation, keep the infection day of each cell and process recovery before spread on each day. The shortcut is a good check of that simulation.

**Why it is optimal:** In the worst case, any correct algorithm must read every cell. Take a grid of at least two cells that are all infected, where the answer to part 1 is 0. If the algorithm skips a cell, change that cell to healthy. The algorithm still answers 0, but the right answer is now 1, or `-1` in part 4A when too few neighbors are left. So $\Omega(MN)$ reads are needed, and parts 1, 2 and 4A match this bound. For part 3, use an all-healthy grid, where the answer is 0, and change the skipped cell to infected.

**Complexity:** For parts 1 to 4, each cell is infected at most once, and it touches at most 8 neighbors a constant number of times. The time is $O(MN)$ and the space is $O(MN)$. The numbers `D` and `N` do not affect the time. Part 5 is covered below.

**Variants:**

- **Eight directions:** Add the four corner steps to the direction list. Nothing else changes.
- **Days until nothing changes:** Return the last infection day and skip the check for remaining healthy cells.
- **Other symbols:** Translate the input once at the start, so that the main code sees only 0, 1 and 2.
- **Recovery first:** Call part 3 with 8 directions.
- **Part 4, versions B and C:** Here a threshold and recovery act together, so counters must go down as well as up. One day has three steps:
  1. End the timers that are due today. A cell that dies or recovers subtracts 1 from the counters of its neighbors.
  2. Look at the healthy neighbors of yesterday's new cells. Choose every cell whose counter meets the infection threshold, and only then infect all chosen cells together and add 1 to their neighbors' counters.
  3. In the countdown form, check the new cells and their infected neighbors, and start a countdown where the counter meets `K`. In the strict form, set the mark in step 2, before the new cells are added to the counters.

  It is enough to check cells next to new infections, because a counter can rise only there. `D` and `N` are constant, so due days enter each queue in rising order and a plain queue works without a heap. When there are no new cells, nothing can spread, so the code jumps to the next due day. This keeps the time at $O(MN)$ even for a very large `D`.
- **Part 5, one choice:** Try no burn, each row and each column, and simulate each one. There are $M + N + 1$ simulations of $T$ days, and each day costs $O(MN)$, so the time is $O((M + N) \cdot MN \cdot T)$. The faster method of part 4 could replace the daily scan and remove the factor $T$, but I chose the version that shares its code with the daily choice. Here $T$ includes the last recovery, so this version is slow for a very large `D`.
- **Part 5, a choice each day:** A state holds each cell's kind, the days left for infected cells, and the mark. From each state, try every line. Process the states one day at a time and keep each distinct state once. Its dead cells give the deaths so far, so two paths to the same state have the same cost. Drop a path when its deaths are not below the best finished result. The search ends, because every infected cell loses one day per step and no cell is infected twice. The number of states can grow exponentially, up to $(M + N + 1)^T$ paths, so this fits small grids only. I do not know a polynomial method for this part. For large grids, I would offer a greedy or beam search and say clearly that it may miss the best plan.

**Follow-ups:**

1. **Huge grid:** First, reduce the memory. One byte per cell in a flat array is far smaller than a Python list of lists. For parts 1 and 2, bits are smaller still: keep each row as a bit set for infected and one for immune. The new infections of a row are the shifted copies of the row, combined with the rows above and below, without the infected and immune bits. This handles 64 cells per machine word. If the disease touches only a small area, store the grid in tiles and load only the tiles that hold the frontier. With no immune cells and few sources, the infection day of a cell is its Manhattan distance to the nearest source, so no simulation is needed for a single cell.
2. **More than one machine:** Give each machine a block of the grid. Each day, a machine updates its block and sends its new border infections to the blocks that touch it. All machines finish day $d$ before day $d + 1$ starts. A block side of $B$ gives $B^2$ cells of work and about $4B$ border cells to send, so large square blocks keep the traffic low. The process ends when the machines report no new infection in total. Save a checkpoint every few days, so that a failed machine can restart.
3. **Effect of D:** With an infection threshold of 1, the answer is $L + D$ for $D \ge 2$, where $L$ does not depend on `D`. It is 1 for $D = 1$. With a higher threshold this fails, because two infected neighbors must be active at the same time. A short `D` can then stop the disease early.
4. **Avoid a full scan with K above 1 and recovery:** Use the counters from part 4. Each cell causes at most one round of additions and one round of subtractions, so the total is $O(MN)$ over all days.
5. **Testing:** Start with the given examples and the edge cases: empty grid, one cell, no source, all infected, one row, and a wall that blocks a cell. Then compare the fast code with the simple daily scan on random small grids. That comparison finds most errors of one day.

**Pitfalls:**

- Changing the grid in place during a scan lets today's infections spread today. `[[1,0,0,0,0]]` then returns 1 and not 4.
- Do not count the last empty round. The day counter must rise only for a day that infects a cell.
- An all-healthy grid needs `-1`, and an all-infected grid needs `0`. Check the remaining healthy cells and not only the frontier.
- Marking a cell on its first visit is right only for `K = 1`.
- In part 3, returning $L$ and not $L + D$ forgets the last recovery. The case $D = 1$ also needs its own line.
- In part 4, infecting cells while you still choose others changes the counters too early.
- In the strict form, use the counts from before today's infections. In `[[1,0,0,1]]` with `K = 2`, the two middle cells fall sick together, so neither is marked.
- A negative index in Python reads from the other end of the row, so check the lower bound.
- A recursive search can pass Python's default limit of 1000 calls. All code here uses loops.

**How to say it in the interview:**

1. "Before I code, I will confirm the directions, the stop condition, and what an empty grid returns."
2. "All infections of a day happen together, so I process the grid in layers from all sources at once. The number of layers is the number of days."
3. "I will write the neighbor function and the layer loop once, because the later parts only change who may be infected."
4. "For immune cells, I skip them. For recovery with `D` of at least 2, every neighbor is already infected on the first active day, so the end is the last infection day plus `D`."
5. "For a threshold, I replace the visited check with a counter. For death, I add timers and process them before the spread."
6. "Each cell is handled a constant number of times, so the time and the space are both rows times columns. Let me run the edge cases now."
