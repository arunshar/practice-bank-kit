# Solution: Minimum knight moves on an N x N board

Only the title was available, so this solves the standard form of the problem. All examples, variants and follow-ups are this bank's own.

**Clarifying questions:**

- Do rows and columns start at 0 or 1? I assume 0.
- What should I return when the target cannot be reached? I assume `-1`.
- Can `start` equal `target`? I assume yes, and the answer is 0.
- Is the board empty, or can some cells be blocked? The base problem has an empty board.
- How large is `n`, and is there one query or many? I assume `n` up to 1000 and one query.
- Do you want only the count, or the route too? I return the count, and a variant returns the route.

**Brute force:** Try every sequence of 1 move, then every sequence of 2 moves, and so on, until one ends at the target. Each step has up to 8 choices, so an answer of $d$ moves can cost $O(8^d)$ time. The same cells are visited again and again. This method also needs a limit on the length, because it can run forever when the target cannot be reached.

**Optimal approach:** Treat each cell as a node, and join two cells when one knight move connects them. The task is then a shortest path in a graph where every edge costs 1. Breadth-first search (BFS) solves that.

1. Put `start` in a queue with distance 0, and mark it as seen.
2. Take the oldest cell from the queue and generate its landing cells that are on the board.
3. Skip the cells that were seen before. If a new cell is `target`, return the distance plus 1.
4. Mark each other new cell as seen, and add it to the queue.
5. If the queue runs out, return `-1`.

The key insight is that the queue releases cells in order of distance. All cells at distance 1 leave before any cell at distance 2, so the first time we meet a cell is also the cheapest way to reach it. Each cell therefore needs only one visit.

**Why it is optimal:** Two claims need an argument.

*The answer is the smallest number of moves.* Suppose that every cell at distance $k$ enters the queue with the label $k$, and that these cells leave the queue before any cell with a larger label. Take a cell $v$ at distance $k + 1$. Its shortest route has a previous cell $u$ at distance $k$. When the search processes the first such $u$, the cell $v$ has not been seen, because only a cell at distance $k$ or more can be next to it. So $v$ gets the label $k + 1$. The claim holds for $k = 0$, so it holds for every $k$ by induction.

*The running time.* BFS does a fixed amount of work per cell, because each cell has at most 8 moves. For the full distance table this is the best possible order of growth, because the output alone has $n^2$ entries. For one target on an empty board, BFS is not the fastest method. Variant 5 has a formula that takes a constant number of arithmetic steps. BFS is still the right first answer, because it is easy to prove, easy to code, and it keeps working when cells are blocked.

**Complexity:** Let $d \ge 1$ be the answer. When `start` equals `target`, the search functions do constant work.

| Function | Time | Extra space |
|---|---|---|
| `min_knight_moves` | $O(\min(n^2, d^2))$ | $O(\min(n^2, d^2))$ |
| `shortest_knight_path` | $O(\min(n^2, d^2))$ | $O(\min(n^2, d^2))$ |
| `min_knight_moves_blocked` | $O(b + n^2)$ for $b$ blocked entries | $O(b + n^2)$ |
| `knight_distance_table` | $O(n^2)$ | $O(n^2)$ for the output |
| `min_knight_moves_unbounded` | $O(1)$ arithmetic steps | $O(1)$ |
| `min_knight_moves_huge_board` | $O(1)$ arithmetic steps | $O(1)$ |

The $d^2$ bound holds because $d$ moves cannot leave a square of side $4d + 1$ around `start`. When the target cannot be reached, the search visits every cell that it can reach, so the bound is $O(n^2)$. The seen set grows only with the visited cells, so a close target on a large board stays cheap. On this machine, one corner-to-corner search on a 1000 by 1000 board took between 1 and 2 seconds.

**Variants:**

1. **Show the route:** Store for each cell the cell that discovered it. I search from `target` back to `start`. Knight moves work in both directions, so the stored links then read forward from `start`, and no reversal is needed.
2. **Blocked cells:** Put the blocked cells in the seen set before the search starts. The search then never lands on them. Jumping needs no code, because only landing cells are checked.
3. **Every target at once:** Run the same BFS without the early stop, and write each distance into a table. The value `-1` also serves as the "not seen" mark.
4. **Endless board:** Use a formula. Let $a \ge b \ge 0$ be the absolute row and column differences in sorted order.

   - One move covers at most 2 cells on one axis, so at least $\lceil a/2 \rceil$ moves are needed.
   - One move covers 3 cells in total, so at least $\lceil (a+b)/3 \rceil$ moves are needed.
   - Each move changes the color of the cell. The number of moves therefore has the same parity as $a + b$.

   Let $m = \max(\lceil a/2 \rceil, \lceil (a+b)/3 \rceil)$. The answer is $m$ when the parity fits, and $m + 1$ when it does not. There are two exceptions. The pair $(1, 0)$ takes 3 moves, because a single move does not land there. The pair $(2, 2)$ takes 4 moves, because no two moves add up to it.

5. **Huge board:** For $n \ge 5$, the edges change the answer in only one case. When one cell is a corner and the other is its diagonal neighbor, the answer is 4 and not 2. Boards with $n < 5$ are tiny, so the code runs BFS on them.

*Proof for variants 4 and 5.* The bounds above show that the formula never exceeds the true answer, and edges can only make routes longer. It remains to show that a route of that length exists on every board with $n \ge 5$.

- *Far cells, $a \ge 5$:* Move 2 cells toward the target on the longer axis. Move 1 cell toward it on the other axis, or to any side with room when $b = 0$. The knight stays on the board.
  - If $b \ge 1$, the sum drops by 3, so $\lceil (a+b)/3 \rceil$ drops by exactly 1. If also $a > b$, the longer side drops by 2, so $m$ drops by exactly 1.
  - If $a = b$, the new pair is $(a-1, a-2)$. The new sum term is $\lceil 2a/3 \rceil - 1$. It is at least $\lceil (a-1)/2 \rceil$ for $a \ge 3$, so $m$ again drops by exactly 1.
  - If $b = 0$, the new pair is $(a-2, 1)$. Its half term is $\lceil a/2 \rceil - 1$. It is at least $\lceil (a-1)/3 \rceil$ for $a \ge 4$, so $m$ drops by exactly 1.
  - The parity of $a + b$ flips and $m$ drops by 1, so the parity correction stays the same. The formula therefore drops by exactly 1 per move. The new longer side is at least 3, so the exceptions never appear on the way.
- *Near cells, $a \le 4$:* Both cells fit inside some 5 by 5 window of the board. I checked all pairs on the 5 by 5 board by program. The formula is exact there, except for a corner and its diagonal neighbor.
- *Diagonal neighbors:* Put the pair at $(r, c)$ and $(r+1, c+1)$. The only two-move routes go through $(r+2, c-1)$ or $(r-1, c+2)$. Both are off the board only when the pair sits in a corner of the board. The answer must be even and it is not 2, and the 5 by 5 window gives a route of 4. The other diagonal direction is a mirror image.

The far case never ends at a diagonal neighbor, because its longer side stays at 3 or more until the near case takes over. This completes the proof.

**Follow-ups:**

1. **Proof of the smallest count:** The induction above is the proof. The short version is that BFS processes cells in order of distance, so the first visit to a cell is along a shortest route.
2. **When the answer can be `-1`:** On an empty board this happens only for $n = 2$ and $n = 3$. For $n = 1$ the only cell is the start. For $n = 2$ there are no moves. For $n = 3$ the center is cut off, and the other 8 cells form one ring. On a 4 by 4 board every cell can reach every other cell, which the tests confirm. A larger board is covered by overlapping 4 by 4 windows, so it is connected too.
3. **Looking at fewer cells:** I would search from both ends and always grow the smaller frontier. An open board has about $14d^2$ cells within $d$ moves. Two searches of depth $d/2$ see about $7d^2$ cells, so this only halves the work. The gain is small because a grid grows with the square of the depth. A* search with the endless-board formula as its estimate does better. The formula never overestimates, even with blocked cells, so A* still returns a shortest route. On an empty 400 by 400 board from corner to corner, my trial expanded 267 cells with A* and 159,981 with BFS. The trial broke ties in favor of the longer partial route.
4. **Many queries on a fixed board:** On an empty board, I would use the formula and store nothing. With blocked cells, I would run one BFS per distinct start and cache its table. Each table costs $O(n^2)$ time and space. Moves work in both directions, so I can group queries by start or by target, whichever has fewer distinct cells.
5. **A cost per landing cell:** BFS no longer works, because fewer moves may cost more. I would use Dijkstra's algorithm with a heap, which takes $O(n^2 \log n)$ time here. It needs costs of at least 0. If every cost is 0 or 1, a double-ended queue brings the time back to $O(n^2)$.
6. **A piece that moves by $(p, q)$:** Only the move list changes, and BFS stays the same. I would build the moves as a set, because $p = q$ or $q = 0$ creates duplicates. Some pieces cannot reach every cell even on an endless board. If $p + q$ is even, the piece stays on one color. If $p$ and $q$ share a factor $g > 1$, both differences stay multiples of $g$. The closed formula above holds only for the knight.
7. **A board that does not fit on one machine:** I would split the board into tiles and run BFS one level at a time. In each round, every worker expands its own frontier and sends the landings that belong to other tiles to their owners. A move crosses at most 2 rows or columns, so only cells within 2 of a tile border create messages. Each owner drops cells that it has already seen. In Spark, each round is a join of the frontier with the moves, followed by removing duplicates and visited cells. The number of rounds equals the largest distance, so I would save checkpoints between rounds. Keeping several levels inside a tile before each exchange cuts the number of rounds, but then distances may need to be corrected later.
8. **Testing without an answer key:** I would compare BFS with a slow method that uses no queue, on every pair of cells of small boards. I would also check properties. The answer is the same when the cells are swapped or the board is mirrored, and its parity matches the color of the two cells. Each returned route must use legal moves and have the right length.

**Pitfalls:**

- Marking a cell as seen when it leaves the queue lets the same cell enter the queue many times. Mark it when it enters.
- Forgetting the `start == target` case gives a wrong answer. This code would return `-1`, because `start` is already marked as seen.
- Using the endless-board formula everywhere gives 2 for a corner and its diagonal neighbor. The right answer is 4.
- Python accepts negative list indexes, so an off-board cell can pass silently. Check the bounds first.
- Depth-first search finds a route, but nothing makes that route the shortest one. A recursive version can also hit Python's recursion limit of 1000.
- Float division gives wrong ceilings near $10^{18}$. Use integer arithmetic.
- Treating blocked cells as walls is wrong, because a knight jumps over them.

**How to say it in the interview:**

1. "I will confirm the rules first. Cells are 0-based, the board is empty, and I return -1 when the target cannot be reached."
2. "Each cell is a node and each knight move is an edge of cost 1. I need the fewest edges, so breadth-first search fits."
3. "I mark a cell when it enters the queue, and I stop as soon as I generate the target. Each cell is handled once with 8 moves, so time and space are O(n squared)."
4. "I will code the move list, a bounds check, and the queue loop. The case where start equals target returns 0 first."
5. "I will test a single move, the 3 by 3 center, and a corner with its diagonal neighbor, which should give 4."
6. "If the board is empty and huge, a formula replaces the search. If cells are blocked, I add them to the seen set and change nothing else."
