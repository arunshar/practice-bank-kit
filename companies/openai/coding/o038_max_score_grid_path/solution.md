# o038 solution: Maximum-score grid path with limited jumps

The source gave only a short summary, so the move rules and the bonus rule below are the stated choices from `question.md`. Confirm each one with the interviewer.

**Clarifying questions:**

- Which columns can a normal move reach? I assume the same column or a neighboring column, one row down.
- Where does a jump land? I assume two rows down in the same column.
- Does a jump collect the cell that it passes over? I assume that it does not.
- Must the path land exactly on the bottom row, and is the limit "at most K" or "exactly K"? I assume an exact landing and at most K.
- Can values be negative? I assume yes. A greedy choice of the largest next cell then fails, and so does a starting best value of 0.
- What earns the adjacency bonus? I assume a step between two equal values.

**Brute force:** Try every path. Let $T(R)$ be the largest possible number of paths through $R$ rows. It satisfies $T(R) \le 3T(R-1) + T(R-2)$, so it grows at most like $3.31^R$. Storing one path at a time needs $O(R)$ memory. The test file uses this method as its reference.

**Optimal approach:** The rest of a path depends only on three facts: the row, the column and the number of jumps left. The way in which the path arrived does not matter. So define $f(r, c, j)$ as the best score from cell $(r, c)$ to the bottom row, counting $(r, c)$ itself, with at most $j$ jumps left.

- In the bottom row, $f(r, c, j) = grid[r][c]$.
- In any other row, $f(r, c, j)$ is $grid[r][c]$ plus the largest of these values that are legal:
  - $f(r+1, c', j)$ for $c' \in \{c-1, c, c+1\}$, which is a step.
  - $f(r+2, c, j-1)$ when $j > 0$ and row $r+2$ exists, which is a jump.

Fill the rows from the bottom to the top. The answer is $f(0, start, K)$. Each jump uses two rows, so $K$ can be cut to $\lfloor (R-1)/2 \rfloor$ first. A limit of a billion then costs nothing extra.

Working from the bottom has a benefit later. The tables say how good each next move is, so the best path can be read from the top down in the order that the tie rule needs.

**Why it is optimal:** Take a best path from state $(r, c, j)$ and look at its first move. If the rest of the path were not best for the next state, a better rest would improve the whole path, which is a contradiction. The recurrence tries every legal first move, so it finds the best score. For the running time, suppose that an algorithm skips a cell that some legal path can visit. Raising that cell to a huge value would change the answer, so the algorithm would be wrong. When $R \ge 2C$, the steps can reach every column after $C - 1$ rows, so at least half of the grid must be read. That gives a lower bound of $\Omega(RC)$ for such grids. I do not have a matching lower bound for the factor $K$.

**Complexity:** Let $K$ be the reduced jump limit and $J$ the number of jump offsets. The time is $O(R \cdot C \cdot (K+1) \cdot (3 + J))$, which is $O(RCK)$ for the base problem with $K \ge 1$. The score and the count keep the tables of only two rows, so they use $O(C(K+1))$ memory. The path keeps all tables, which takes $O(RC(K+1))$ memory. A grid of 200 by 200 with 10 jumps took under one second in plain Python on my machine.

**Variants:**

1. **Wider jumps:** Only the list of landing columns changes. The code takes the column changes as `jump_offsets`.
2. **Exactly K jumps:** The state now means "exactly $j$ jumps still to make". In the bottom row, only $j = 0$ is valid, and every other $j$ is marked as unreachable. Use `None` as the mark. A mark such as 0 or -1 is a possible real score. A path exists exactly when $2K \le R - 1$, because the jumps need $2K$ rows and steps straight down fill the rest.
3. **Bonus for equal neighbors in the grid:** This bonus depends on the cell alone and not on the path. Add it to the cell value once in $O(RC)$ time, and then solve the base problem on the new grid.

**Follow-ups:**

1. **Return a best path:** Keep the tables of all rows. Start at the top, and at each cell take the first move whose table value reaches the best score. The moves are tried in this order: step left, step down, step right, then jumps from left to right. That order matches Python list order, so the result is the smallest best path. The walk is a loop, so a deep grid does not hit the recursion limit.
2. **Count the best paths:** Store a pair for each state: the best score and the number of ways to reach it. A strictly better move replaces the pair. An equal move adds its count, modulo $10^9 + 7$. Compare the exact scores and reduce only the counts. Each path is counted once, because a list of cells fixes every move and so fixes the number of jumps left.
3. **Adjacency bonus:** The bonus depends on the two ends of one move, so it belongs to the move. Add it to the move before taking the maximum. The state does not grow, and the time stays the same. The path and the count need the same added term, so all functions share one list of moves.
4. **Memory for the score alone:** A move goes down at most two rows. Two rows of tables are enough, which is $O(C(K+1))$. To return the path with less memory, store one small move code per state and drop the scores. That is still $O(RC(K+1))$ entries, but each entry can be one byte.
5. **Bonus that depends on the previous move:** Add the previous move to the state. There are three steps, one jump and a "no move yet" value for the start, so the state count grows by a constant factor of at most five. In general, the state must hold everything that can affect the later score.
6. **Any starting column:** One pass already computes $f(0, c, K)$ for every column. Take the largest value over $c$, and for the count add the counts of all columns that share it. The extra work is $O(C)$.

A tempting shortcut is to charge a price for each jump and search for the right price, which would remove the factor $K$. That needs the gain from each extra jump to never grow, and this is false here. For the grid `[[-1, 1], [-2, -1], [1, 3], [-2, -3], [3, 1]]` with start column 0, the best scores for 0, 1 and 2 jumps are 2, 2 and 3. The first jump gains nothing and the second one gains 1.

**Pitfalls:**

- Column -1 silently reads the last column in Python. Check the bounds of every landing column and of `start_col`.
- A starting best value of 0 is wrong when all scores are negative.
- The "at most $j$" tables already include paths with fewer jumps. Adding their counts over all $j$ counts the same path several times.
- Comparing scores after a modulo gives wrong ties.
- A jump from the row just above the bottom leaves the grid.
- Giving the equal-value bonus to a jump breaks the stated rule.
- A walk back from the bottom finds a best path, but it does not follow the tie rule by itself.

**How to say it in the interview:**

1. "I will confirm the moves first: one row down to a neighboring column, or a two-row jump in the same column, at most K times."
2. "Brute force tries every path, and that is exponential in the number of rows. The rest of a path depends only on the row, the column and the jumps left."
3. "I fill the best score to the bottom for each such state, from the bottom row up. That is $O(RCK)$ time, and two rows of tables are enough for the score."
4. "For the path, I keep all tables and walk down from the start, and I take the first move that keeps the best score."
5. "For the count, I store the number of ways next to each score. A better score replaces it and an equal score adds to it, modulo $10^9 + 7$."
6. "The bonus depends on one move, so I add it to that move. If it depended on the previous move, I would add that move to the state. I will test one row, negative values, ties and a limit larger than the grid."
