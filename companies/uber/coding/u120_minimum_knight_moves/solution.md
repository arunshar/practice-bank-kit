# u120 solution: Fewest knight moves on an endless board

**Clarifying questions:**

- Can the coordinates be negative? The source says yes.
- Can the target be `(0, 0)`? The source says yes, and the answer is 0.
- How far away can the target be, and is there one query or many? The source allows $|x| + |y| \le 300$.
- Is every square free? The source says nothing about blocked squares, so I assume yes.
- Do you want only the count, or the route too? I return the count, and a variant returns the route.

I write $d$ for the answer.

**Brute force:** Try every sequence of 1 move, then every sequence of 2 moves, and so on. Each step has 8 choices, so this costs $O(8^d)$ time. The same squares are visited again and again. For a target such as `(300, 0)`, $d$ is 150, so this is hopeless.

**Optimal approach:** Treat each square as a node and each knight move as an edge of cost 1. Breadth-first search (BFS) finds the fewest edges.

1. The board looks the same after a mirror image, so replace the target by $(|x|, |y|)$.
2. Put `(0, 0)` in a queue with 0 moves, and mark it as seen.
3. Take the oldest square from the queue and generate its eight landing squares.
4. Skip squares that were seen before, and skip squares with a coordinate below $-1$.
5. If a new square is the target, return its number of moves. Otherwise mark it as seen and add it to the queue.

The bound $-1$ in step 4 is easy to get wrong. A bound of 0 looks natural, but it fails for the target `(1, 1)`. Both two-move routes to that target pass through `(2, -1)` or `(-1, 2)`. With the bound 0, the search returns 4.

**Why it is optimal:** Three claims need an argument.

*BFS returns the smallest count.* The queue releases squares in order of their number of moves. Take a square $v$ at distance $k + 1$. A shortest route to it has a previous square at distance $k$. By induction, that square enters the queue with the label $k$ and leaves before every square with a larger label. At that moment $v$ has not been seen from a closer square, because none is next to it. So $v$ gets the label $k + 1$.

*The bound $-1$ loses nothing.* Let the target be $(a, b)$ with $a \ge b \ge 0$.

- If $a \ge 5$, go 2 squares toward the target on the longer axis. On the other axis go 1 square toward it, or 1 square up when that difference is 0. The next section shows that each such move brings the target one move closer. No coordinate drops below 0 on the way.
- If $a \le 4$, the knight and the target fit in a 5 by 5 window. I checked all pairs in such a window by program. The distance inside it equals the distance on the endless board, except for a corner of the window and its diagonal neighbor.
- For two diagonal neighbors $(r, c)$ and $(r+1, c+1)$ with $r, c \ge 0$, the route through $(r+2, c-1)$ stays at $-1$ or above. The other diagonal direction uses $(r-1, c-1)$ or $(r+2, c+2)$ for the pair $(r, c+1)$ and $(r+1, c)$, and both are allowed too.

I also compared the search with the closed formula below for every target with $a + b \le 300$. The bound $-1$ gave no wrong answer, and the bound 0 was wrong only for `(1, 1)`.

*The running time is not the best possible.* BFS is a good first answer, because it is easy to prove and it still works with blocked squares. It is not the fastest method for an open board. Variant 2 needs a constant number of arithmetic steps.

**Complexity:** Let $d \ge 1$. For $d = 0$ the first function does constant work.

| Function | Time | Extra space |
|---|---|---|
| `min_knight_moves` | $O(d^2)$ | $O(d^2)$ |
| `min_knight_moves_with_blocked`, when a route exists | $O(b + d^2)$ for $b$ blocked entries | $O(b + d^2)$ |
| `min_knight_moves_huge` | $O(1)$ arithmetic steps | $O(1)$ |
| `shortest_knight_route` | $O(d)$ arithmetic steps | $O(d)$ for the output |

The $d^2$ holds because $d$ moves cannot leave a square of side $4d + 1$ around the start. Since $d$ grows in proportion to $|x| + |y|$, this is also quadratic in the distance. The bounds with a set of seen squares are expected bounds.

**Variants:**

1. **Blocked squares:** Put the blocked squares in a set and never land on them. The mirror step and the bound $-1$ are no longer valid, because the walls are not symmetric. There is a second trap. If the walls shut in the target, a search from the start never ends, because the board has no edges. The code grows one circle around each end and always extends the one with the smaller edge. When one circle can no longer grow, its whole region has been seen and the answer is $-1$. This always happens when no route exists. A finite list of walls fits in a box, and all free squares outside the box are connected. So at most one of the two regions is endless. The edge of a circle in the endless region grows without limit, so the shut-in side gets its turns until it is used up.
2. **Huge coordinates:** Use a formula. Let $a \ge b \ge 0$ be the sizes of the two coordinates in sorted order.

   - One move covers at most 2 squares on one axis, so at least $\lceil a/2 \rceil$ moves are needed.
   - One move covers 3 squares in total, so at least $\lceil (a+b)/3 \rceil$ moves are needed.
   - Each move changes the color of the square, so the number of moves has the same parity as $a + b$.

   Let $m$ be the larger of the two bounds. The answer is $m$ when the parity fits, and $m + 1$ when it does not. There are two exceptions. The pair $(1, 0)$ takes 3 moves and the pair $(2, 2)$ takes 4.

   *Why the formula is reached:* For $a \ge 5$, make the move described above.

   - If $a > b \ge 1$, the sum drops by 3 and the longer side drops by 2, so $m$ drops by exactly 1.
   - If $a = b$, the new pair is $(a-1, a-2)$. Its sum bound is $\lceil 2a/3 \rceil - 1$, which is at least its half bound, so $m$ drops by exactly 1.
   - If $b = 0$, the new pair is $(a-2, 1)$. Its half bound is $\lceil a/2 \rceil - 1$, which is at least its sum bound, so $m$ drops by exactly 1.

   The parity of $a + b$ flips each time, so the correction stays the same. The value therefore drops by 1 per move until $a \le 4$, and the program check covers those cases. The new longer side is at least 3, so the walk never lands on an exception.
3. **Show the route:** Walk from `(0, 0)`. At each step, try the eight moves and take one whose remaining distance, by the formula, is one smaller. The same route can come from BFS if each square stores the square that discovered it.

**Follow-ups:**

1. **A far target:** Search from both ends and always extend the smaller edge. Stop when a new square was already seen by the other side. Both circles hold complete distance layers. Before a step, the circles with radii $r$ and $s$ have no common square, so $d > r + s$. A meeting in the next step proves $d = r + s + 1$. About $14 d^2$ squares lie within $d$ moves on an open board, and two circles of half the radius hold about half of that. My trial counted the squares that each method had seen:

   | Target | Plain BFS | Bound $-1$ | Two ends | Two ends and bound $-1$ |
   |---|---|---|---|---|
   | `(150, 150)` | 136,976 | 35,102 | 68,030 | 27,903 |
   | `(300, 0)` | 312,084 | 79,427 | 156,457 | 53,077 |

   So the mirror step with the bound saves more than the second search does, and the two can be combined. On a grid the saving is only a constant factor. In a graph where the number of nodes grows exponentially with the distance, two searches save far more.
2. **Why the count is smallest:** This is the induction under "Why it is optimal". The short version is that BFS handles squares in order of distance, so the first visit comes from a shortest route.
3. **Many queries from `(0, 0)`:** Run one BFS over the squares with both coordinates from $-1$ to 300, and store the table. I checked by program that this window gives the right value for every target inside the limits. By symmetry, each query is one lookup at $(|x|, |y|)$. The formula needs no table at all.
4. **A cost per landing square:** Use Dijkstra's algorithm with a heap, because fewer moves may cost more. The costs must be at least 0. On an endless board I would also need a positive lower bound on the cost, so that the search knows when to stop.
5. **A board with edges:** Add a bounds check and return $-1$ when the queue runs out. On a 3 by 3 board the center cannot be reached from any other square. The bound $-1$ no longer applies. On every square board from 4 by 4 to 8 by 8, the way from a corner to its diagonal neighbor takes 4 moves.
6. **A piece that moves by $(p, q)$:** The move list changes, and the bound $-1$ must go, because its proof is only for the knight. For a piece that moves by $(2, 3)$, the target `(1, 1)` takes 2 moves, and a search with the bound $-1$ returns 4. Build the move list as a set, because $p = q$ or $q = 0$ creates duplicates. Some targets may be out of reach. If $p + q$ is even, the piece stays on one color, and if $p$ and $q$ share a factor $g > 1$, both coordinates stay multiples of $g$. The search would then run forever on an endless board, so check this first. The closed formula holds only for the knight.

**Pitfalls:**

- Pruning to coordinates of at least 0 gives 4 for `(1, 1)`. The right answer is 2.
- Marking a square as seen when it leaves the queue lets it enter the queue many times. Mark it when it enters.
- A missing check for `(0, 0)` makes this search run forever, because the start is already marked as seen and is never generated as a new square.
- Depth-first search finds a route, but nothing makes it the shortest one. On an endless board it may not even end.
- Float division gives wrong ceilings near $10^{18}$. Use integer arithmetic.

**How to say it in the interview:**

1. "The board is endless, all moves cost the same, and I want the fewest moves. That is a shortest path with equal edge costs, so I use BFS."
2. "The board is symmetric, so I take absolute values and search only near the first quadrant."
3. "I allow coordinates down to $-1$. The target $(1, 1)$ needs a step outside the quadrant, so a bound of 0 would be wrong."
4. "I mark squares when I add them. The search sees $O(d^2)$ squares. In my largest trials inside the source's limits that was about 80,000."
5. Test `(0, 0)`, `(2, 1)`, `(1, 1)` and `(5, 5)`, which give 0, 1, 2 and 4.
6. "To look at fewer squares, I can search from both ends. For one open board there is also a closed formula."
