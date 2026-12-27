# s057: solution

**What the source expects:** the listing calls this a pure breadth-first search over board states. Start with that search. Then explain why it stalls on a 4x4 board, and improve it. This entry was written from scratch.

**Clarifying questions:**

- Where does the empty cell sit in the solved state? I assume the bottom right corner.
- Does one move slide one tile by one cell? I assume that it does.
- How far from solved can the input be? This decides whether plain breadth-first search is enough.
- Do you want the count only, or the moves as well?
- Can I assume a valid board, or should I check it?

**Brute force:** treat each board as a node, and join two boards when one move connects them. Every edge costs 1, so breadth-first search finds the fewest moves.

```python
from collections import deque

def bfs(start, goal, near):          # near[c] lists the cells next to c
    dist = {start: 0}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        if state == goal:
            return dist[state]
        blank = state.index(0)
        for cell in near[blank]:
            cells = list(state)
            cells[blank], cells[cell] = cells[cell], 0
            nxt = tuple(cells)
            if nxt not in dist:
                dist[nxt] = dist[state] + 1
                queue.append(nxt)
    return -1
```

Let $n$ be the number of cells and $S$ the number of states visited. The time and the space are both $O(S \cdot n)$. The trouble is $S$. A 4x4 board can reach $16!/2 \approx 1.05 \times 10^{13}$ states, and an unsolvable board makes this code visit all of them before it returns `-1`. In my run from the solved board, 3,418,020 states lay within 20 moves, and each new level was about 1.9 times as large as the one before.

**Optimal approach:** make two changes to the brute force.

1. **Solvability check:** Each move swaps the empty cell with one tile. One swap flips the parity of the permutation, which says whether an even or odd number of swaps is needed to restore order. The same move shifts the empty cell by one step, so the parity of its grid distance to its target also flips. Both parities are even at the goal. They flip together, so they agree on every board that can reach the goal. If they differ, return `-1` at once.
2. **Guided search:** Use A\*. For each tile, take the row distance plus the column distance to its target, and add these up. Call the sum $h$. One move shifts one tile by one cell, so at least $h$ more moves are needed. Always expand the board with the smallest $f = g + h$, where $g$ is the number of moves so far. Leave the empty cell out of $h$. One move shifts it together with a tile, so counting it could push $h$ above the true distance.

One move changes only one tile's distance, so the code updates $h$ in $O(1)$ time.

**Why it is optimal:** the count is correct for these reasons.

- One move changes $h$ by exactly 1, up or down. So $h(u) \le 1 + h(v)$ for neighbors $u$ and $v$, and $f$ never falls along a path.
- Suppose A\* pops the goal with cost $g$. Any cheaper route would still have a board in the heap that was reached at its best cost, and its $f$ would be below $g$. The heap would have popped that board first, so no cheaper route exists.
- The parity test is necessary by the argument above. It is also sufficient on boards with at least 2 rows and 2 columns, which is a classical theorem. The tests confirm it on every 2x2, 2x3 and 3x2 board. They also count 181,440 reachable 3x3 states, which is exactly $9!/2$.
- A single row or column is a special case. Tiles cannot pass each other there, so the tile order must already match.

This argument proves that the answer is minimal. It does not prove that the running time is the best possible. Finding a shortest solution on an $n \times n$ board is known to be NP-hard, so no polynomial method for general sizes is known.

**Complexity:** the parity check takes $O(n)$ time. Let $N$ be the number of boards that A\* generates. The search takes $O(N(n + n \log N))$ time in the worst case, because copying or comparing a board costs $O(n)$. It takes $O(N \cdot n)$ space. In the worst case $N$ is still exponential in the length of the answer. The distance table takes $O(n^2)$ time and space.

In one run on this Mac, random boards with answers up to 30 moves took 0.01 seconds or less. One board with an answer of 40 took 0.10 seconds, and one with an answer of 44 took 2.8 seconds. These are single measurements, and other boards of the same length can differ.

**Variants:**

- **Return the moves:** store the previous board and the tile that slid for each board. Walk back from the goal and reverse the list. `min_moves` is the length of this path.
- **Other shapes and goals:** compute targets from the goal board. The parity argument never uses the numbers on the tiles, so it works for any goal. The rule that counts inversions changes with the width of the board, and this version avoids that case split.
- **Yes or no:** `is_reachable` runs only the parity check.
- **Little memory:** `min_moves_low_memory` uses IDA\*. It runs a depth-first search that drops any line with $f$ above a limit, and it raises the limit until the goal appears. A move changes $f$ by 0 or 2, so the limit grows by 2 each time. The first limit that works equals the shortest length, because every smaller limit of the right parity has failed. Apart from the distance table, it stores only the current line of moves. The code keeps its own stack, so a long solution does not hit Python's recursion limit.

**Follow-ups:**

1. **How do you know that a board has no solution?** I compare two parities, as shown above. For Example 4, the empty cell is already home, so its distance is 0. One swap of 14 and 15 restores the order, so the permutation is odd. The parities differ, and the answer is `-1`. Exactly half of all 4x4 arrangements fail this test.
2. **How many states are there?** There are $16!/2$, or about $10^{13}$, reachable states. Storing one byte for each would take about 10 terabytes. Breadth-first search is fine for a 2x3 board with 360 reachable states, and for a 3x3 board with 181,440. On a 4x4 board it works only near the goal. Searching from both ends at once is the smallest upgrade, because each side covers about half the depth.
3. **How would you cut the memory?** I would use IDA\*, which is the low-memory variant. It has no visited set, so it can reach the same board by different routes and repeat work. It avoids the cheapest repeat by never sliding a tile straight back. A board can also be packed into 64 bits, because each of the 16 cells needs 4 bits.
4. **How would you handle a fully shuffled board?** I would keep IDA\* and use a stronger lower bound. The first step is linear conflict. When two tiles sit in their target row in the wrong order, one must leave the row and return, which adds 2 moves. The next step is a pattern database, which stores exact costs for a small group of tiles. Disjoint groups can be added together if each table counts only the moves of its own tiles. I would also write it in a compiled language. The hardest 4x4 boards are known to need 80 moves. If the shortest answer is not required, weighted A\* gives a valid longer solution much sooner.
5. **How would you serve many 3x3 queries?** I would run one breadth-first search from the goal and store the distance of every reachable board. Moves can be reversed, so the distance from the goal equals the distance to it. Each query is then one lookup, and a missing key means `-1`. The longest 3x3 answer is 31 moves, which the tests confirm.
6. **How would you test it?** I would compare against a full table on small boards. On 4x4, I would search outward from the goal to a fixed depth and check boards from that table. I would replay each returned path. For longer scrambles, the answer cannot exceed the scramble length and must have the same parity.

**Pitfalls:**

- Counting the empty cell in $h$ makes the estimate too large, and the answer can then be too long.
- Searching before the parity check makes an unsolvable 4x4 board run until memory ends.
- Stopping when the goal is first generated, before it is popped, is not safe in A\* in general.
- Applying the odd-width inversion rule to a 4x4 board gives wrong answers, because the row of the empty cell matters when the width is even.
- Using lists as dictionary keys fails. Boards must become tuples.
- Letting index `-1` through as a neighbor silently reads the last cell in Python.

**How to say it in the interview:**

1. "I treat each board as a node and each slide as an edge of cost 1. The fewest moves is then a shortest path, and breadth-first search solves it."
2. "The 4x4 board has about $10^{13}$ reachable states, so I want to ask how scrambled the input can be."
3. "Half of all boards cannot be solved. Every move flips two parities together, so I can detect those boards before I search."
4. "I order the search by moves so far plus the total grid distance of the tiles. That distance never overestimates, so the first time I pop the goal, the count is minimal."
5. "I will code the parity check, the neighbor list and the heap loop. Then I will trace the board that is one move away and the board with 14 and 15 swapped."
6. "If memory is the limit, I would switch to iterative deepening. For fully shuffled boards I would add pattern databases."
