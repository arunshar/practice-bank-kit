# g063 solution: multi-source BFS

**Clarifying questions:**

- Is movement four-directional, and does every step cost the same?
- Which cells block movement, and can a source sit on a blocked cell?
- What should the answer be when a cell or target can never be reached? Should I return -1?
- What should I return when there are no fresh oranges or no targets at all?
- How large can the grid get, and how many sources can there be?

**Brute force:** Run a separate BFS from each source and keep the smallest distance per cell. With $K$ sources on an $R \times C$ grid this costs $O(K \cdot RC)$ time. A minute-by-minute simulation of rotting is also correct, but it rescans the grid each minute, so it costs $O(RC \cdot T)$ for $T$ minutes, which can reach $O((RC)^2)$ on a snake-shaped grid.

**Optimal approach:** Put every source in the queue at distance 0 before the search starts. Then run one ordinary BFS. The key insight is to imagine a single "super source" that connects to every real source with a zero-cost edge. A BFS from that super source finds each cell's distance to its nearest real source, and putting all sources in the queue at once has exactly that effect. For rotting oranges, process the queue one layer at a time and count the layers. Track the number of fresh oranges so you can return -1 when some remain.

**Why it is optimal:** Every cell may hold the answer for itself, so any correct algorithm must at least read every cell. That gives a lower bound of $\Omega(RC)$. Multi-source BFS visits each cell once and checks each of its four edges once, so it matches this bound.

**Complexity:** Time is $O(RC)$ and extra space is $O(RC)$ for the distance grid and the queue.

**Variants:**

- **Signal propagation:** Treat `B` as walls and `S` as sources, then run the same BFS. The answer is the largest distance over all targets. Return -1 if any target is unreached, and return 0 when there are no targets. The cost stays $O(RC)$.
- **Taxi form:** This is the plain distance grid. Walls and unreached road cells get -1.

**Follow-ups:**

1. **Moving sources:** Adding a source is cheap to handle incrementally. Start a BFS at the new source and only push a neighbor when its distance improves. The work is proportional to the number of cells that get closer, which is often small. Removing a source is hard, because the cells it served must find their next nearest source, and that region can be large. A practical design adds sources incrementally and rebuilds the whole field when a source is removed, or on a fixed schedule such as every $k$ ticks. That bounds staleness at $k$ ticks and amortizes the $O(RC)$ rebuild. For many taxis on a road graph, a city-scale system would also use spatial indexing and accept answers that are a little stale. `DynamicNearestSource` in `solution.py` implements the add-incrementally, rebuild-on-remove design.
2. **Destroy at most one blocker:** Run the BFS once with no removal. Then, for each blocker, open it, rerun the BFS, record the finish time, and restore the blocker. Keep the smallest feasible time, and return -1 if none works. This costs $O((B+1) \cdot RC)$ time and $O(RC)$ reusable space. A blocker that touches no cell the signal already reaches cannot change anything, so the code skips it. A tempting shortcut is a BFS over states (cell, used-a-removal). That shortcut is wrong here because it lets each target's path break a different blocker, while the problem allows one shared removal for all targets. The test `TBSBT` shows this: each target needs its own blocker, so the correct answer is -1, while the state BFS would return 2.

**Pitfalls:**

- Counting minutes after the last layer: if you increment the counter even when the queue holds only the last layer's cells, the rotting answer comes out one too high. The code loops only while fresh oranges remain.
- Marking a cell visited when you pop it instead of when you push it lets the same cell enter the queue several times.
- Forgetting the "no fresh oranges" case, which returns 0 even when no rotten orange exists.
- Forgetting that a fresh orange with no rotten orange anywhere returns -1.
- Running one BFS per source, which turns an $O(RC)$ solution into $O(K \cdot RC)$.
- In the blocker follow-up, forgetting to restore the blocker before the next trial.
- Using a Python list as a queue with `pop(0)`, which makes each pop cost $O(n)$. Use `collections.deque`.

**How to say it in the interview:**

1. "I will confirm that moves are four-directional with unit cost, and I will ask what to return for unreachable cells and for empty inputs."
2. "One BFS per source would cost $O(K \cdot RC)$. I can do better by seeding the queue with every source at distance 0, which acts like a single super source."
3. "BFS explores in order of distance, so the first time I reach a cell is its nearest-source distance. For rotting oranges I count layers and track the remaining fresh count."
4. "This is $O(RC)$ time and space, and that is optimal because every cell must be read."
5. "For the signal variant I take the largest distance over the targets. For removing one blocker, I rerun the BFS once per useful blocker, because one removal must serve every target."
6. "For moving sources, I would apply additions incrementally and rebuild on removals or on a schedule, which bounds staleness."

**Note on the source examples:** The record gives one numeric example, the rotting grid that returns 4, and the code reproduces it. The signal example and its follow-up value (8, and 4 after one removal) are illustrations written for this bank, checked by the brute-force simulator in the tests.
