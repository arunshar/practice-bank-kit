# p014 solution: Plant infection spread: days until stable

**Clarifying questions:**

- Do all infections of one day happen at once? I assume yes, so a new infection counts for its neighbors only from the next day.
- Does the final day with no change count? I assume no.
- Can `K` be 0 or more than 8? I accept both. With 0, every healthy plant falls sick on day 1. Above 8, nothing changes.
- Can a plant recover? I assume no, and the fast method depends on this.
- How large is the grid, and may I change it? I leave the input unchanged.

**Brute force:** Rescan the whole grid each day. Read the counts from today's grid and write the changes into a copy, so that today's infections do not leak into today's counts. Stop at the first day with no change. The time is $O(mnp)$ for $p$ days that infect something, because each scan checks 8 neighbors per cell and one last scan finds no change. The space is $O(mn)$. The reported interviewer accepted this version first. The core of one day looks like this:

```python
after = [row[:] for row in now]
for r in range(rows):
    for c in range(cols):
        if now[r][c] == 0 and infected_neighbors(now, r, c) >= k:
            after[r][c] = 1
```

**Optimal approach:** Use a breadth-first search that starts from all infected plants at once, and keep a counter for each healthy plant.

The key insight is that a healthy plant can change only after one of its neighbors has changed. A plant with no new infected neighbor has the same count as yesterday, so there is no reason to look at it again.

1. Put every infected plant in the first frontier. The frontier holds the plants whose infection has not been announced to their neighbors yet.
2. For each new day, take each plant in the frontier and add 1 to the counter of each healthy neighbor.
3. When a counter reaches exactly `K`, mark that plant as infected today and put it in the next frontier.
4. When the next frontier is empty, no plant changed, so the field is stable. Otherwise the day counts, and the next frontier becomes the current one.

At the start of a day, the counter plus today's announcements equals the number of infected neighbors at the end of yesterday. This is the number that the rules ask for. A new infection waits in the next frontier, so it cannot help another plant on the same day.

The case `K = 0` needs its own line. A plant with no infected neighbor receives no announcement, so the loop would miss it.

**Why it is optimal:** Any correct algorithm must read every cell in the worst case. Take `K = 1` and a grid of at least two cells that is all infected, so the answer is 0. Suppose an algorithm answers 0 without reading some cell. Change that cell to healthy. The algorithm sees the same values and still answers 0, but the cell has an infected neighbor, so the right answer is 1. The worst case therefore needs $\Omega(mn)$ reads, and the search matches that bound.

**Complexity:** Each plant enters a frontier at most once and announces itself to at most 8 neighbors. The time is $O(mn)$, however many days pass. The space is $O(mn)$ for the counters and the day table.

**Variants:**

- **Large field with few infected plants:** Keep a hash set of infected coordinates, the current frontier, and a hash map from a healthy touched plant to its counter. Never store or scan an untouched plant. Let $F$ be the number of plants that are infected at the end. The expected time is $O(F)$ and the space is $O(F)$, because each infected plant touches at most 8 neighbors. For `K = 0`, compare the number of infected plants with `rows * cols` and do not walk the field.
- **Day of each infection:** Store the day number when a counter reaches `K`. The base answer is the largest day in this table, because each day before the end infects at least one plant. The code computes the base answer in this way.

**Follow-ups:**

1. **Do better than a rescan:** This is the frontier method above. The cost drops from $O(mnp)$ to $O(mn)$, because the work follows the changes and not the days. The reported candidate needed a hint to reach this step and did not advance, so offer it before the interviewer asks.
2. **Sparse grid:** Store only the infected coordinates, the active frontier and the counter map. The cost depends on $F$ and not on $mn$. A compressed row format is compact, but inserting new entries into it is slow, so a hash set suits a grid that changes daily. If the infection finally covers most of the field, the sparse form loses. A Python tuple in a set costs far more memory than one byte in an array. A good middle way is to split the field into tiles, such as 256 by 256, and to allocate a dense byte array only for the tiles that the infection touches.
3. **Largest number of days:** With `K` of at least 1, some plant must be infected at the start, or nothing happens. Each counted day infects at least one new plant, so there are at most $mn - 1$ days. That makes the brute force $O((mn)^2)$ in the worst case. A single row with `K = 1` and one infected end reaches the bound of $mn - 1$.
4. **More than one machine:** Give each machine a block of the grid. On each day, a machine processes its own frontier and sends the new infections on its border to the machines that touch it, including the diagonal ones. All machines must finish day $d$ before day $d + 1$ starts. The process ends when the total number of new infections over all machines is 0. Only border changes travel over the network, so large square blocks keep the messages small.
5. **Recovery after `D` days:** The argument "each plant enters a frontier once" fails, because a plant can fall sick again. The counters must go down as well as up, so I keep a second list of plants that recover on each day. The process may also repeat in a cycle and never become stable. I would ask for a limit on days, or detect a repeated state. A state must include the age of each infection.
6. **No borders:** The answer depends on `K`.
   - **K of 4 or more:** The process stops. Draw the smallest rectangle around the starting infection. A plant outside it lies beyond one of its four edge lines, so at most 3 of its 8 neighbors lie inside. The first plant to fall sick outside the rectangle would need 4 infected neighbors inside, so no plant outside ever falls sick. The rectangle is finite, so the days are finite too.
   - **K = 1:** One infected plant spreads forever.
   - **K = 2 or 3:** It depends on the start. With `K = 2`, a single plant does nothing, but two plants side by side form a growing block. With `K = 3`, a full 2 by 2 block does nothing. A full square of side 3 or more keeps growing: the middle plants just outside each side have 3 infected neighbors, and the new row then fills outward from the middle.
   - **K = 0:** Every plant falls sick on day 1, so the answer is 1.

**Pitfalls:**

- Updating the grid in place during a scan lets one day's infections help each other. In example 1 the wrong code returns 1 instead of 3.
- Test the counter for equality with `K`. A test for "at least `K`" adds the same plant to the frontier several times unless you also check that it is still healthy.
- Do not add 1 to the days for the last empty frontier, unless the interviewer counts the quiet day.
- A plain BFS that marks a plant on its first visit is right only for `K = 1`. For larger values a plant must wait for enough neighbors.
- Handle `K = 0` before the loop.
- Python accepts negative indices, so a missing lower bound check connects opposite borders of the grid.
- Plants that are infected at the start must not collect counts, or they enter a frontier twice.

**How to say it in the interview:**

1. "I will confirm two rules. Infections on one day are simultaneous, and the last quiet day is not counted."
2. "The direct method simulates each day with two grids. It costs $m \cdot n$ per day. I can write it first, but I already see a faster one."
3. "A plant can change only when a neighbor has just changed. So I keep a counter per healthy plant and a frontier of new infections, which is a multi-source BFS by layers."
4. "When a counter reaches exactly `K`, the plant joins the next layer. The number of layers that infect something is the answer."
5. "Each plant is processed once with 8 neighbors, so the total is $O(mn)$ for any number of days. I will trace the 3 by 3 example with `K = 2`, which gives 3."
6. "For a huge grid, I keep only the infected coordinates, the frontier and a counter map. The cost then follows the infected area and not the field."
