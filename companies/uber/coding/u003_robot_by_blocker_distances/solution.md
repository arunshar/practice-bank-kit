# u003 solution: Find robots by distances to the nearest blockers

Let the board have $R$ rows and $C$ columns. Let $K$ be the number of robots and $B$ the number of blockers.

**Clarifying questions:**

- Does the distance count the step onto the blocker? The source text says no and its examples say yes. I follow the examples, so an adjacent blocker is at distance 1.
- Is the query order left, top, bottom, right? It is, and this order is easy to mix up.
- Does another robot in the path stop the view? I assume that it does not, because the problem names only `X` and the edge as blockers.
- Can several robots match, and does the output order matter? Several can match, and any order is accepted.
- Will one board receive many queries? The answer decides what I should store.

**Brute force:** For each robot, walk in each of the four directions until the walk meets an `X` or leaves the board. Compare the four step counts with the query. One robot costs at most $O(R + C)$, so the total is $O(RC(R + C))$ time in the worst case. A board full of robots with no blockers reaches this bound. The extra space is $O(1)$ apart from the output.

**Optimal approach:** The key insight is that neighbors share almost the whole walk. Suppose I know the left distance of the cell on my left. There are two cases:

- The left neighbor is a blocker or lies outside the board, so my left distance is 1.
- Otherwise my view passes through the neighbor, so my left distance is its left distance plus 1.

The same rule holds in all four directions. Left and top need the cells above and to the left first, so one sweep from the top left corner fills both. Bottom and right need the opposite order, so one sweep from the bottom right corner fills both. After that, each robot has its four distances ready, and I compare them with the query.

On Example 1, the robot at (1, 1) has the empty cell (1, 0) on its left. That cell touches the edge and has left distance 1, so the robot has left distance 2. Its right neighbor is an `X`, so its right distance is 1.

**Why it is optimal:** Any correct method must read $\Omega(RC)$ cells in the worst case, even for one query. Color the board like a chessboard, put `X` on the black cells and `E` on the white cells, and ask for `[1, 1, 1, 1]`. The answer is `[]`. If a method skips one white cell, I can change that cell to `O`. All its neighbors are blockers or edges, so it now matches and the method gives a wrong answer. The method must therefore read every white cell, which is about half of the board. The two sweeps take $O(RC)$ time, so they match this bound.

**Complexity:** The sweeps take $O(RC)$ time and $O(RC)$ space for the four tables. The final comparison costs $O(1)$ for each robot.

**Variants:**

1. **The blocker cell is not counted:** Every distance falls by exactly 1. The code adds 1 to each query value and keeps the rest unchanged.
2. **Other robots block the view:** The set of cells that stop the view becomes `X` and `O`. The sweep rule does not change.
3. **Many queries on one board:** `RobotLocator` groups the robots in a dictionary by their four distances. Building it costs $O(RC)$ time. One query then costs $O(1 + k)$ expected time, where $k$ is the number of matches. The dictionary keeps $O(K)$ entries after the tables are dropped.
4. **A very sparse board:** Store only the occupied cells. Keep a sorted list of blocker columns for each row and a sorted list of blocker rows for each column. A binary search finds the nearest blocker on each side of a robot. The total time is $O(B \log B + K \log B + K \log K)$, where the last term only sorts the output. The space is $O(B + K)$, and neither bound depends on $R$ or $C$.

**Follow-ups:**

1. **Unit tests:** I would name these cases aloud and say what each one catches:
   - A robot in a corner checks that two edges count as blockers.
   - A robot next to an `X` checks that the distance is 1 and not 0.
   - Two robots that match the same query check that the function returns all of them.
   - A board with only empty cells must return `[]`.
   - A query that no robot satisfies must return `[]`.
   - A robot with four different distances checks the order left, top, bottom, right.
   - Two blockers in one direction check that the nearest one wins.
   - A robot in the path of another robot checks the transparency rule.
   - A board with one cell and a board with one row check the sweep limits.
2. **Better than brute force:** The four distance tables reduce the worst case from $O(RC(R + C))$ to $O(RC)$. I would explain brute force in one or two sentences and then move to this version without waiting for the question.
3. **Sparse board or many queries:** The answer that the source expects is the four precomputed tables, which then cost $O(K)$ for each query. Grouping the robots by their four distances reduces a query to $O(1 + k)$ expected time. When the board is so sparse that $RC$ cells are too many to store, I would use the coordinate lists of Variant 4.
4. **Only one query:** The better method still helps. The reader's claim that brute force costs $O(RC)$ is wrong in the worst case. On a board of $RC$ robots with no blockers, every robot walks exactly $R + C + 2$ steps, and the total is $\Theta(RC(R + C))$. Brute force is cheap when robots are few or when blockers are close, and then its shorter code is a fair choice.
5. **Robots in the path:** In the base problem they do not matter. If the interviewer says that they do, I add `O` to the set of stopping cells, as in Variant 2.

**Pitfalls:**

- The query order puts bottom before right. Unpacking it as left, top, right, bottom passes many symmetric tests and is still wrong.
- Starting the count at 0 gives the uncounted rule by accident. Check Example 1 by hand before you code.
- The bottom and right sweep must run backward. A forward sweep reads values that are not filled yet.
- In Python, `board[r][-1]` reads the last column without an error. Test the edge before you read the neighbor, because a missing edge test fails silently in a walking solution.
- `[[0] * cols] * rows` makes every row the same list. Use a list comprehension.
- The source lists "adjacent blocker, distance 0" as a test idea. It conflicts with the source examples, and I kept the code consistent with the examples.

**How to say it in the interview:**

1. "I will first confirm the distance rule. In your example the blocker on the right is adjacent and the value is 1, so I count the step onto the blocker."
2. "I assume that the edge is a blocker, that other robots are transparent, and that I return every match in any order."
3. "Brute force walks four ways from each robot. That is $O(RC(R + C))$ in the worst case, because robots repeat the same walks."
4. "My distance is 1 if my neighbor is a blocker, and otherwise it is my neighbor's distance plus 1. Two sweeps fill all four tables in $O(RC)$."
5. "Now I code the sweeps, compare each robot with the query, and trace the robot at (1, 1) to get 2, 2, 4, 1."
6. "I would test a corner robot, an adjacent blocker, several matches, an empty board, no match, and four different distances. If many queries come, I group the robots by their four distances in a dictionary."

**Practice:** The source relates the sweeps to LeetCode 542 (01 Matrix) and 1162 (As Far from Land as Possible). Those two problems measure the distance to the nearest target in any direction, so their recurrence takes a minimum over neighbors. This one keeps the four directions apart.
