# o038 solution: Maximum-score grid path with limited jumps

**Clarifying questions:**

- Does a jump collect the cell that it passes over? The source counts only visited cells, so it does not.
- Must the path land exactly on the last row, and is the budget "at most K"? Both are yes. A jump from row $N-3$ to the last row is legal.
- Can values be negative? I assume yes. A greedy choice of the largest next cell then fails, and so does a starting best value of 0.
- For part 2, is any best path fine? The source accepts one path that reaches the best score.
- For part 4, do two cells joined by a jump count as consecutive? I assume yes, because the rule speaks of the order of the visit.
- Do overlapping pairs and triples all count? I assume yes.

**Brute force:** Try every path. Let $T(N)$ be the largest possible number of paths through $N$ rows. It satisfies $T(N) \le 3T(N-1) + T(N-2)$, so it grows at most like $3.31^N$. Storing one path at a time needs $O(N)$ memory. The test file uses this method as its reference.

**Optimal approach:** Without bonuses, the rest of a path depends only on three facts: the row, the column and the number of jumps left. The way in which the path arrived does not matter. So define $f(r, c, j)$ as the best score from cell $(r, c)$ to the last row, counting $(r, c)$ itself, with at most $j$ jumps left.

- In the last row, $f(r, c, j) = board[r][c]$.
- In any other row, $f(r, c, j)$ is $board[r][c]$ plus the largest of these values that are legal:
  - $f(r+1, c', j)$ for $c' \in \{c-1, c, c+1\}$, which is a step.
  - $f(r+2, c, j-1)$ when $j > 0$ and row $r+2$ exists, which is a jump.

Fill the rows from the bottom to the top. The answer is $f(0, p, K)$. Each jump uses two rows, so $K$ can be cut to $\lfloor (N-1)/2 \rfloor$ first. A budget of a billion then costs nothing extra.

*Part 2.* Keep the tables of all rows. Start at the top, and at each cell take a move whose table value reaches the best score. The walk is a loop, so a deep board does not hit the recursion limit.

*Part 3.* Store a pair for each state: the best score and the number of ways to reach it. A strictly better move replaces the pair. An equal move adds its count, modulo $10^9 + 7$. Compare the exact scores and reduce only the counts. Each path is counted once, because a list of cells fixes every move and so fixes the number of jumps left.

*Part 4.* The bonus $X$ depends on the two ends of one move, so add it to that move. The bonus $Y$ depends on three cells, so the state must remember something about the past. The direct choice is to store the previous value, or the move that led here. The key insight is that one bit is enough. Three values $a < b < c$ are two rising moves in a row. So the state needs only the bit `rose`, which says whether the last move went to a strictly larger value.

$$f(r, c, j, rose) = board[r][c] + \max_{\text{moves}} \left( X \cdot [\text{equal}] + Y \cdot [rose \text{ and rises}] + f(\text{next}, j', \text{rises}) \right)$$

Here "equal" and "rises" compare the next value with the current one. At the start `rose` is false, because no cell comes before it. The path and the count use the same added terms, so all functions share one list of moves.

**Why it is optimal:** Take a best path from a state and look at its first move. If the rest of the path were not best for the next state, a better rest would improve the whole path, which is a contradiction. The recurrence tries every legal first move, so it finds the best score. For the running time, suppose that an algorithm skips a cell that some legal path can visit. Raising that cell to a huge value would change the answer, so the algorithm would be wrong. Let $M$ be the number of columns. When $N \ge 2M$, the steps can reach every column after $M - 1$ rows, so at least half of the board must be read. That gives a lower bound of $\Omega(NM)$ for such boards. I do not have a matching lower bound for the factor $K$.

**Complexity:** Let $K$ be the reduced jump budget and $J$ the number of jump offsets. The time is $O(N \cdot M \cdot (K+1) \cdot (3 + J))$, which is $O(NMK)$ for the real problem with $K \ge 1$. Part 4 only doubles the number of states. The score and the count keep the tables of only two rows, so they use $O(M(K+1))$ memory. The path keeps all tables, which takes $O(NM(K+1))$ memory. A board of 200 by 200 with 10 jumps took about 0.9 seconds in plain Python on my machine, with and without the bonuses.

**Variants:**

1. **Bonuses for steps only:** A jump earns no $X$ and no $Y$, and it sets `rose` to false. A new triple must then start after the jump.
2. **The first best path:** Working from the bottom has a benefit here. The tables say how good each next move is, so the path can be read from the top down in the order that the tie rule needs. Try the moves in this order: step left, step down, step right, then jumps from left to right. The first move that keeps the best score gives the smallest list. `best_path` simply calls this function, because any best path is accepted there.
3. **Wider jumps:** Only the list of landing columns changes. The code takes the column changes as `jump_offsets`.
4. **Exactly K jumps:** The state now means "exactly $j$ jumps still to make". In the last row, only $j = 0$ is valid, and every other $j$ is marked as unreachable. Use `None` as the mark. A mark such as 0 or -1 is a possible real score. A path exists exactly when $2K \le N - 1$, because the jumps need $2K$ rows and steps straight down fill the rest.
5. **Bonus for equal neighbors on the board:** This bonus depends on the cell alone and not on the path. Add it to the cell value once in $O(NM)$ time, and then solve part 1 on the new board.

**Follow-ups:**

1. **Memory for the score alone:** A move goes down at most two rows. Two rows of tables are enough, which is $O(M(K+1))$. To return the path with less memory, store one small move code per state and drop the scores. That is still $O(NM(K+1))$ entries, but each entry can be one byte.
2. **Bonus that depends on the direction:** Add the previous move to the state in place of the bit. There are three steps, one jump and a "no move yet" value for the start, so the number of states grows by a factor of at most five. In general, the state must hold everything that can affect the later score.
3. **Longer increasing runs:** Replace the bit with the number of rising moves in a row, cut off at $L - 2$. A rising move earns $Y$ when the counter is already at $L - 2$. For $L = 3$ this is the bit again. The number of states grows by the factor $L - 1$.
4. **Any starting column:** One pass already computes $f(0, c, K)$ for every column. Take the largest value over $c$, and for the count add the counts of all columns that share it. The extra work is $O(M)$.

A tempting shortcut is to charge a price for each jump and search for the right price, which would remove the factor $K$. That needs the gain from each extra jump to never grow, and this is false here. For the board `[[-1, 1], [-2, -1], [1, 3], [-2, -3], [3, 1]]` with `p = 0`, the best scores for 0, 1 and 2 jumps are 2, 2 and 3. The first jump gains nothing and the second one gains 1.

**Pitfalls:**

- Column -1 silently reads the last column in Python. Check the bounds of every landing column and of `p`.
- A starting best value of 0 is wrong when all scores are negative.
- The "at most $j$" tables already include paths with fewer jumps. Adding their counts over all $j$ counts the same path several times.
- Comparing scores after a modulo gives wrong ties.
- A jump from the row just above the last one leaves the board, but a jump from row $N-3$ does not.
- Keeping one best score per cell in part 4 is wrong. Two paths can reach the same cell, and only the one that arrived by a rise can earn $Y$ next.
- Testing with `<=` gives $Y$ to values that do not strictly increase.
- A triple needs three visited cells, so the first move can never earn $Y$.

**How to say it in the interview:**

1. "I will confirm the moves first: one row down to a neighboring column, or a two-row jump in the same column, at most K times."
2. "Brute force tries every path, and that is exponential in the number of rows. The rest of a path depends only on the row, the column and the jumps left."
3. "I fill the best score to the last row for each such state, from the bottom row up. That is $O(NMK)$ time, and two rows of tables are enough for the score."
4. "For the path, I keep all tables and walk down from the start, and I take a move that keeps the best score."
5. "For the count, I store the number of ways next to each score. A better score replaces it and an equal score adds to it, modulo $10^9 + 7$."
6. "For the bonuses, the equal pair belongs to one move. The increasing triple is two rises in a row, so I add one bit to the state. Does a jump count as consecutive for you?"
7. "I will test one row, negative values, ties, a jump from row $N-3$, and a board where the bonus changes the best path."
