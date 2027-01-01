# g038 solution: Grid path count with diagonal moves and checkpoints

**Clarifying questions:**

- Can the answer overflow, and should I return it modulo a prime? Python is exact, but other languages need a modulus.
- Are n and m at least 1, and which one is usually larger?
- Do checkpoints come as a list of cells or as marks inside a grid?
- What should happen when two checkpoints share a column? I would propose returning 0.
- In the ordered version, what if the list order runs right to left? I would propose returning 0.
- Can cells be blocked, and can the start or end row change?

**Brute force:**

A depth-first search tries all three moves from every cell and counts the paths that end at (n-1, m-1). Each path makes m-1 moves with up to three choices, so the time is $O(3^{m})$. The space is $O(m)$ for the recursion stack. For checkpoints, the search also checks each finished path against the checkpoint set, which adds $O(k)$ per path.

**Optimal approach:**

The key insight is that every move advances the column by exactly one. A path therefore visits each column exactly once, and the columns act like time steps.

Let $dp[c][r]$ be the number of ways to reach cell (r, c). A cell can only be entered from the three cells in the previous column that sit one row up, level, or one row down. This gives the recurrence

$$dp[c][r] = dp[c-1][r-1] + dp[c-1][r] + dp[c-1][r+1],$$

where out-of-grid terms count as 0. The base case is $dp[0][n-1] = 1$ and every other cell of column 0 is 0. The answer is $dp[m-1][n-1]$.

Column c depends only on column c-1, so one rolling array of length n is enough.

For checkpoints, the walker is in exactly one row of each column. A checkpoint at (r, c) therefore says "in column c, the walker must be in row r." After computing column c, I set every entry except row r to 0. Only the paths through the checkpoint survive, and the sweep continues as before. This one pass handles any number of checkpoints with no extra time.

**Why it is optimal:**

The DP does a constant amount of work for each cell, so it makes $O(n \cdot m)$ additions. This is not a proven lower bound. A cell that cannot be reached from the start, or that cannot reach the end, never affects the answer, so a tighter sweep could skip it. When n is much smaller than m, only a small share of the cells are of that kind. The $O(n)$ space is the natural size of one column of counts. It is not a proven lower bound, but no simpler state captures the walker's possible rows. For the plain base problem with huge m and small n, the matrix-power method below is faster.

**Complexity:**

- Base problem: time $O(n \cdot m)$, space $O(n)$.
- Checkpoints: time $O(n \cdot m + k)$ with $k$ checkpoints, space $O(n + k)$ for the rolling column plus the column-to-row map.
- Matrix power: time $O(n^3 \log m)$, space $O(n^2)$.
- Number size: these bounds count each arithmetic operation as one step, which holds when a fixed-size modulus is given. An exact count can have $O(m)$ digits, so exact arithmetic costs more time and memory as m grows.

**Variants:**

- **Checkpoints in any order:** The order is forced, because columns only increase. Build a map from column to required row. If two different rows map to one column, return 0. Then run the same sweep and zero out the other rows in each checkpoint column. This is `count_paths_with_checkpoints`.
- **Checkpoints in a given order:** First check that the list's columns strictly increase. If they do not, return 0. If they do, the ordered version is the same as the unordered version. The space stays $O(n)$ for the rolling column. The function `count_paths_ordered_checkpoints` still builds the map from column to required row, which costs $O(k)$ extra space. After the column check, the list is known to be sorted by column, so you could walk a pointer through it during the sweep and drop the map.
- **General endpoints and blocked cells:** Seed column 0 at the chosen start row, zero out blocked cells after each column, and read the answer at the chosen end row. This is `count_paths_general`.
- **Very wide grid:** One column step is a fixed tridiagonal $n \times n$ matrix T with ones on the main diagonal and the two diagonals beside it. The answer is entry (n-1, n-1) of $T^{m-1}$, which fast exponentiation computes in $O(n^3 \log m)$. This is `count_paths_matrix_power`. With checkpoints, you raise T to the gap length between consecutive checkpoint columns and project onto the checkpoint row between gaps.

**Follow-ups:**

- **"Count paths that visit all checkpoints":** I would point out that a path is a function from column to row. Visiting a checkpoint means fixing that function's value at one column. The sweep enforces the fixed value by zeroing the other rows. Two checkpoints in one column conflict, so the answer is 0.
- **"Now they must be visited in order, and optimize space":** I would say that order only matters when it disagrees with column order. If the given order is not strictly left to right, the answer is 0. Otherwise it equals the unordered answer. Space is one array of length n. An alternative is to multiply segment counts between consecutive checkpoints, and that version also uses $O(n)$ space per segment.
- **"What if the numbers get huge?":** I would reduce each sum modulo the given prime. The sums are additions only, so the reduction is safe at every step.
- **"What if m is $10^{18}$?":** I would switch to matrix exponentiation of the tridiagonal transition matrix.

**Pitfalls:**

- With n = 1 the up and down moves never exist, so the answer is 1. Check the boundary indices so the code does not read row -1 or row n.
- With m = 1 the start and end are the same cell, so the answer is 1, and the loop must run zero times.
- A checkpoint in column 0 on a row other than n-1 gives 0. The seed step must honor checkpoints too.
- A common bug updates the rolling array in place. That mixes column c values into column c-1 reads. Use a fresh array, or keep the old value of the row above in a temporary variable.
- Some candidates treat checkpoints as a graph tour problem, which wastes time. The column structure removes any ordering choice.
- Forgetting the modulus in a fixed-width language overflows on tall grids. A signed 32-bit count overflows at $m = 25$, and a signed 64-bit count overflows at $m = 46$.

**How to say it in the interview:**

1. "Every move goes one column right, so a path visits each column exactly once. I will treat columns as time steps."
2. "The count for a cell is the sum of the three neighbor counts in the previous column. That is an $O(nm)$ DP, and I only need the previous column, so space is $O(n)$."
3. "I will check the edges: n = 1 gives 1, m = 1 gives 1, and the boundary rows have only two predecessors."
4. "For checkpoints, being in exactly one row per column means a checkpoint fixes the row in its column. I zero the other rows after that column. Two checkpoints in one column give 0."
5. "For the ordered version, the order must match increasing columns or the answer is 0. Otherwise the answer is the same, and space stays one column."
6. "If m is enormous and n is small, I would raise the tridiagonal transition matrix to the power m-1 in $O(n^3 \log m)$."

**Note on the source examples:** The source record listed no numeric examples. All example values in question.md were derived by hand and confirmed by the tests, including the Motzkin numbers for tall grids.
