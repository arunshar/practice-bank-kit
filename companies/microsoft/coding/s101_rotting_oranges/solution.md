# s101 solution: Rotting oranges

**Clarifying questions:**

- Do all changes in one minute happen at once? I assume yes, so a newly rotten orange affects its neighbors only from the next minute.
- Do diagonal cells count as neighbors? I assume no.
- What do I return when nothing is fresh at the start? I assume 0, even for a crate with no oranges.
- May I change the grid? I work on a copy, and I can say that marking the input saves memory.
- How large is the grid? This decides whether a rescan per minute is acceptable.

**Brute force:** Rescan the whole grid each minute. Read from the old grid and write into a copy, so that new rot does not spread twice in one minute. Stop at the first minute with no change, and then check for fresh oranges. The time is $O(mn \cdot (T + 1))$ for $T$ minutes with a change, because one more scan finds no change. $T$ can grow like $mn$ on a winding path, so the worst case is $O((mn)^2)$. The space is $O(mn)$.

**Optimal approach:** Run one breadth-first search that starts from all rotten oranges at the same time.

The key insight is that an orange rots in a minute equal to its shortest walking distance to the nearest rotten orange, where the walk uses only cells with oranges. Breadth-first search visits cells in order of that distance, and starting from every source at once gives the nearest source for free.

1. Scan the grid once. Count the fresh oranges and put every rotten orange in the first frontier.
2. While the frontier is not empty and fresh oranges remain, start a new minute.
3. For each orange in the frontier, look at its four neighbors. Mark each fresh neighbor as rotten, subtract 1 from the fresh count, and add it to the next frontier.
4. At the end, return the minutes if the fresh count is 0, and return -1 otherwise.

The fresh count does two jobs. It detects oranges that rot cannot reach, and it stops the loop before an extra minute in which nothing changes.

**Why it is correct:** I use induction on the minute $t$. The frontier after $t$ rounds holds exactly the oranges that rot in minute $t$. An orange rots in minute $t + 1$ when it is still fresh and has a neighbor that is rotten after minute $t$. That neighbor must have rotted in minute $t$ itself, because an earlier one would already have spoiled this orange. So checking only the current frontier misses nothing.

**Why it is optimal:** Any correct algorithm must read every cell in the worst case. Take a grid in which every orange is rotten, so the answer is 0. Suppose an algorithm answers 0 and leaves one cell unread. Change that cell to fresh. The algorithm sees the same values and still answers 0, but the right answer is now 1, or -1 for a grid of one cell. The worst case therefore needs $mn$ reads, and the search matches that bound up to a constant factor.

**Complexity:** Each orange enters a frontier at most once and checks four neighbors. The time is $O(mn)$, and the space is $O(mn)$ for the copy and the frontier. The number of minutes does not matter.

**Variants:**

- **The minute of each orange:** `rot_minutes` stores the minute when an orange is first reached. The base answer is -1 if any cell holds `NEVER`. Otherwise it is the largest minute in the table, or 0 when no orange exists.
- **A huge crate with few oranges:** `minutes_from_cells` keeps the fresh coordinates in a hash set and removes each one when it rots. No grid is stored. For $F$ fresh and $R$ rotten oranges, the expected time is $O(F + R)$ and the space is $O(F + R)$. Unlisted cells are empty, so the crate size is not needed.

**Follow-ups:**

1. **No extra memory that grows with the grid:** I would mark the input itself. An orange that rots in minute $t$ gets the value $2 + t$. In each minute I scan the grid and spread only from cells that hold the value of the previous minute. This needs $O(1)$ extra space beyond the grid, but it costs $O(mn \cdot (T + 1))$ time. It also destroys the input, unless I set every value above 2 back to 1 at the end. I would keep the queue unless memory is the real limit.
2. **Largest number of minutes:** Each counted minute spoils at least one orange, and at least one is rotten at the start. The answer is therefore at most $mn - 1$. A single row with one rotten end reaches this value. In a full crate with no empty cell, one rotten corner needs $m + n - 2$ minutes, because the distance is the number of row steps plus column steps.
3. **Diagonals or a threshold:** Diagonals only add four entries to the list of steps. A threshold of `K` rotten neighbors needs a counter for each fresh orange. Each newly rotten orange adds 1 to the counters of its neighbors, and an orange joins the next frontier when its counter reaches exactly `K`. A single visit is no longer enough for `K` above 1.
4. **Each orange has its own rotting time:** The layers no longer line up, so I replace the frontier with a priority queue keyed by finishing minute. This is Dijkstra's algorithm with several sources. The cost of entering a cell is its own rotting time, which must not be negative. The time becomes $O(mn \log(mn))$. For small whole-number times, an array of buckets indexed by minute avoids the heap.
5. **Survivors and extra starting points:** The oranges marked `NEVER` in the table are the survivors. Group them into connected regions with a flood fill. No rot can enter such a region from outside, so at least one of its own oranges must be rotten at the start, and one is enough. The fewest therefore equals the number of surviving regions. This holds only when we change existing oranges. If we could place a new rotten orange in an empty cell, one could serve up to four regions. In `[[1,0,1]]`, one rotten orange in the middle spoils both sides.
6. **More than one machine:** I would split the grid into blocks. In each minute, a machine processes its own frontier and sends newly rotten border cells to the machines next to it. All machines finish one minute before the next begins, and the process stops when no machine has a new frontier. A final sum of the fresh counts decides between the minutes and -1. The network carries only border changes, but the number of rounds equals the number of minutes.

**Pitfalls:**

- Starting a separate search from each rotten orange repeats work. With many sources it can cost $O((mn)^2)$.
- An in-place scan that writes 2 into the grid spreads rot along a whole row in one minute.
- Counting a layer after the last orange rots gives an answer that is 1 too high. The loop condition on the fresh count prevents this.
- Mark an orange when it is added to the frontier. Marking it later lets two neighbors add it twice, and then the fresh count is wrong.
- A crate with no fresh orange returns 0. A crate with fresh oranges and no rotten one returns -1.
- Python accepts negative indices, so a missing lower bound check connects opposite borders.
- A recursive depth-first search can revisit cells many times, and it can pass Python's default recursion limit of 1000 on a long path.

**How to say it in the interview:**

1. "I will confirm the rules. Rot moves to the four side neighbors, all changes in a minute are simultaneous, and I return -1 if an orange survives."
2. "The direct method rescans the grid each minute. That is slow when the rot follows a long path."
3. "The minute in which an orange rots is its distance to the nearest rotten orange. So I run one breadth-first search from all rotten oranges together, and each layer is one minute."
4. "I count the fresh oranges first. The count tells me when to stop and whether some orange was never reached."
5. "Now I trace `[[2,1,1,1,2]]`. The first layer spoils two oranges, the second spoils the middle one, and the answer is 2."
6. "Each cell is handled once, so time and space are $O(mn)$. I would test a crate with nothing fresh, a crate with nothing rotten, and an orange behind empty cells."

**Related question:** The Apple bank has a harder relative, p014, on plant infection. It uses eight neighbors, a threshold `K` and no empty cells, and it returns the days until nothing changes.
