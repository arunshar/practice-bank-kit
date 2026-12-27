# a127: solution

Only the title was available, so this answer covers the widely known form of the problem. The variants and follow-ups are mine.

**Clarifying questions:**

- Do I start at the top-left cell, and is it safe for certain?
- Do I move in four directions, or are diagonal moves allowed too?
- Is there exactly one treasure?
- What should I return when the treasure cannot be reached? I suggest `-1`.
- Do you want the number of steps or the route itself?
- May I change the grid, and how large can it be?

**Brute force:** Walk from the start in every direction, never repeat a cell, and keep the shortest walk that reaches `X`. After the first step there are at most three choices per step, so the work is at most about $4 \cdot 3^{RC}$ steps. The tests use this method on tiny maps.

**Optimal approach:** Use breadth-first search (BFS). The key insight is that every step costs the same, so I can explore the map in order of distance.

1. Put the start in layer 0.
2. Look at every cell in the current layer. If one is `X`, return the layer number.
3. Put each safe, unseen neighbor in the next layer, and mark it as seen at that moment.
4. When a layer is empty, return `-1`.

This is the core that I would write in an editor that cannot run code:

```python
from collections import deque

def min_steps(grid):
    rows, cols = len(grid), len(grid[0])
    queue = deque([(0, 0, 0)])
    seen = {(0, 0)}
    while queue:
        r, c, steps = queue.popleft()
        if grid[r][c] == "X":
            return steps
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols
                    and grid[nr][nc] != "D" and (nr, nc) not in seen):
                seen.add((nr, nc))
                queue.append((nr, nc, steps + 1))
    return -1
```

**Why it is correct:** I claim that layer $k$ holds exactly the cells whose shortest distance is $k$. This is true for $k = 0$. Assume that it holds up to layer $k$. A cell at distance $k + 1$ has a neighbor at distance $k$ on its shortest route, and the cell is not in an earlier layer, so step 3 adds it to layer $k + 1$. In the other direction, a cell that step 3 adds is one step from layer $k$, and its distance is not $k$ or less, so its distance is $k + 1$. The first layer that holds `X` therefore gives the smallest number of steps.

**Why it is optimal:** The time is $O(RC)$, and no correct algorithm has a better worst case. Take an odd number of rows and at least two columns. Make every second row dangerous except for one gap, and put the gaps at the right and left ends in turn. The map becomes one long corridor with the treasure at its end. The corridor has more than $RC / 2$ cells, and the only route uses all of them. Changing any `O` in the corridor after the start to `D` changes the answer to `-1`. An algorithm that skips one of those cells cannot tell the two maps apart, so it must read at least about $RC / 2$ cells.

**Complexity:** The time is $O(RC)$, because each cell enters a layer at most once and has at most four neighbors. The memory is $O(RC)$ for the seen marks and the layers.

**Variants:**

1. **Return the route:** `shortest_route` stores the cell from which it first reached each cell. It then walks back from the treasure and reverses the list. The time and memory stay $O(RC)$.
2. **Many starts and many treasures:** `min_steps_from_any_start` puts every `S` in layer 0. This equals adding one extra cell that connects to every `S`. The first `X` found is the nearest one to any start. The time stays $O(RC)$, while a separate search per start costs $O(RC)$ for each start.
3. **A limited number of dangerous cells:** `min_steps_with_crossings` searches over pairs of a cell and the crossings left.
   - A cell may need a second visit, because a longer way in can leave more crossings for later.
   - The code keeps the largest number of unused crossings seen at each cell. It skips a visit that does not beat this number, because an earlier visit was at least as good in both steps and crossings.
   - With $K$ crossings, a cell enters the queue at most $K + 1$ times, so the time is $O(RCK)$ for $K \ge 1$ and the queue holds $O(RCK)$ entries at worst.
   - If the treasure is $m$ rows and columns away in total and $K \ge m - 1$, the answer is $m$ at once. A direct route has only $m - 1$ cells between its ends. This check also keeps a huge $K$ cheap.

**Follow-ups:**

1. **Changing the grid:** I can write `D` over each cell when I first reach it, so I need no separate seen marks. The queue still needs memory. The caller loses the map, and two threads could not share it. I would do this only if the interviewer agrees.
2. **A cost for each cell:** BFS is no longer correct, because fewer steps can cost more. With non-negative costs I use Dijkstra's algorithm with a heap, which takes $O(RC \log(RC))$ time. If every cost is 0 or 1, a double-ended queue works in $O(RC)$ time. Zero-cost moves go to the front, and the others go to the back.
3. **Many people on one map:** I run BFS once from the treasure and store the distance of every cell. Moves work in both directions, so this distance is also the distance to the treasure. The setup takes $O(RC)$, and each question then takes $O(1)$. When the map changes, I compute the table again.
4. **Looking at fewer cells:** I use A* search with the estimate $|r - r_X| + |c - c_X|$. This estimate never exceeds the true distance, and it changes by exactly 1 per step, so the answer stays correct. A search from both ends is another choice. Both often visit fewer cells on open maps, but the corridor map above still forces them to read most of the map.
5. **Danger that changes over time:** I add time to the state. If the pattern repeats every $P$ steps, a state is a cell and the step number modulo $P$. There are $RCP$ states, so the time is $O(RCP)$. I also ask whether waiting in place is allowed.
6. **Collecting every treasure:** The state becomes a cell and the set of treasures found so far. With $T$ treasures, BFS takes $O(RC \cdot 2^T)$ time. I can also run one BFS from the start and one from each treasure, and then choose the best order with dynamic programming in $O(T^2 2^T)$ time. This is a small traveling salesman path problem, so I ask for a limit on $T$ first.

**Pitfalls:**

- Depth-first search finds a route, but its first route may not be the shortest. A recursive version also passes Python's default limit of 1000 calls on a long corridor.
- Marking a cell as seen when it leaves the queue lets the same cell enter the queue more than once.
- A missing lower bound check is silent in Python, because index `-1` reads the last row or column.
- The start can be the treasure, and the answer is then `0`.
- In Variant 3, a plain seen mark per cell gives wrong answers. The map `ODOODOX` over `OOODDDD` with one crossing shows it. The correct answer is `8`.

**How to say it in the interview:**

1. "I will confirm the rules first: four directions, one treasure, a safe start, and `-1` if there is no route."
2. "Each cell is a node, and each move costs one step. That makes it a shortest path problem with equal costs, so I will use BFS."
3. "BFS visits cells in order of distance. The first time I reach the treasure, I have the fewest steps."
4. "Each cell is queued once, so time and memory are both $O(RC)$."
5. "I will write it now, and I will mark a cell when I add it to the queue."
6. "I will trace a small map by hand. Then I will check a blocked treasure and a treasure at the start."
