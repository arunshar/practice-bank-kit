# f062 solution: Valid tic-tac-toe state, extended

**Clarifying questions:**

- Does a win on an `n x n` board need a full line of `n` marks, or only `k` in a row? I assume a full line.
- Does X always start? I assume yes.
- Does a finished game count as a reachable board? I assume yes, but no move may follow the win.
- Is the input well formed? I assume that a wrong shape or an unknown mark raises `ValueError`.

**Brute force:** Play every legal game from the empty board, store each position, and check whether the given board is among them. Each cell has three possible values, so there are at most $3^{n^2}$ positions. This is fine for $n = 3$, where the search finds 5,478 reachable boards. It is far too slow for $n = 5$. The tests use this search as the reference on small boards.

**Optimal approach:** Three checks decide the answer.

1. **Counts:** Let $x$ and $o$ be the numbers of marks. Legal play gives $x = o$ or $x = o + 1$. If $x = o + 1$, X moved last. If $x = o$, O moved last, or the board is empty.
2. **The other player owns no line:** Suppose the player who did not move last owns a line. That line was complete before the last move, so play should have stopped.
3. **One cell lies on every line of the last mover:** Before the last move, nobody had won. So removing the last mark must break every line that the last mover owns. This needs one cell that all those lines share.

The third check is the key part of the extension. The usual 3 by 3 solution uses only the first two checks, and an exhaustive run confirms that they are enough for $n \le 3$. They fail at $n = 4$. In `["XOOX", "OXXO", "OXXO", "XO X"]`, X has 8 marks, O has 7, and O owns no line. X owns both diagonals, but the diagonals of a 4 by 4 board share no cell. One of them was complete before X's last move, so the board is unreachable. Two full rows cause the same failure at $n = 5$.

To test the third check, I count the lines that the last mover owns. For each cell, I then count how many of those lines pass through it. The board passes if some cell's count equals the total.

**Why it is correct:** Steps 1 to 3 showed that every reachable board passes the checks. Now take a board that passes them. If the last mover owns a line, choose a shared cell as the last move. If not, choose any mark of the last mover. Play all other marks in any order that alternates and starts with X. Without the chosen mark, neither player owns a line. Every earlier position has a subset of these marks, so it holds no line either. Play never stops early, and the game ends on the given board. This argument also gives the move order for variant 2.

**Why it is optimal:** Consider the empty board, whose answer is `True`. If a deterministic algorithm skips some cell, an `"O"` in that cell would make the answer `False`, and the algorithm could not tell the difference. So it must read all $n^2$ cells of that board. The $O(n^2)$ solution matches this lower bound.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `is_reachable` | $O(n^2)$ | $O(n)$ |
| `is_reachable_constant_space` | $O(n^2)$ | $O(1)$ |
| `is_reachable_stream` | $O(n^2)$ in total | $O(n)$ |
| `legal_move_order`, `is_reachable_k` | $O(n^2)$ | $O(n^2)$ |

**Variants:**

1. **K in a row:** The same argument holds, but a "line" is now any window of `k` adjacent equal marks. Listing every window costs $O(n^2 k)$. It is faster to look at each maximal run of length $L \ge k$. Its windows start at positions $0$ to $L - k$, so the cells they all share are positions $L - k$ to $k - 1$. This set is empty when $L \ge 2k$. I intersect these sets over all runs of the last mover, and the result must not be empty. Every cell lies on four paths, so the work stays $O(n^2)$. In the example with five X marks and `k = 3`, the shared cell is the middle one.
2. **Show the game:** Put a shared cell last for the last mover, and then alternate the two lists of cells. The tests replay the moves and check that nobody has won before the last one.

**Follow-ups:**

1. **Constant space:** Two different rows never share a cell, and neither do two columns. So the last mover may own at most one row and at most one column, and I store only those two indices and two flags for the diagonals. The function returns `False` as soon as it finds a second full row or column. At the end it looks for one cell that satisfies all the stored conditions.
2. **Streaming input:** For each column, I keep its owner so far and clear it when a different value arrives. I keep the same for both diagonals. I also keep the two counts and the first two won rows of each player. Memory is $O(n)$, which is about the size of one row. The answer is known only at the end, because the counts can still change.
3. **Multi-threading:** Give each worker a block of rows. A worker returns the two counts, its full rows, one owner value per column, and one owner value per diagonal. Merging adds the counts, joins the row lists, and keeps a column owner only when both blocks agree. The final checks run once on the merged summary. With $p$ workers, the time is about $O(n^2 / p + np)$ with a simple sequential merge. In CPython, threads do not speed up this pure Python work under the usual global interpreter lock, so I would use processes. A board of $1000 \times 1000$ probably does not need either one, so I would measure first.
4. **Unknown first player:** Run the check on the board and on a copy with X and O swapped. The board is reachable if either run returns `True`. The cost stays $O(n^2)$.
5. **Tests:** I would cover the empty board, wrong counts, a win by each player, a move after a win, two lines that cross, two lines that do not, and $n = 1$. I would then compare the function with the exhaustive game search on every 3 by 3 board. For 4 by 4 boards, I would take marks back in every order until the board is empty, and compare on random boards with planted lines.

**Pitfalls:**

- The first two checks pass every 3 by 3 test, so a missing third check stays hidden until $n \ge 4$.
- It is wrong to reject every board with two lines for one player. `["XXX", "XOO", "XOO"]` is reachable, because the corner finishes a row and a column.
- Checking only that both players have not won is not enough. The winner must also be the last mover.
- The two diagonals share a cell only when $n$ is odd.
- In variant 1, a run of $2k$ or more marks is unreachable, even though it is a single straight line.
- An empty cell must not count as an owner when you test whether all cells of a line are equal.

**How to say it in the interview:**

1. "I will confirm the rules first. X starts, a win needs a full line, and play stops at the first win."
2. "Brute force would play every game. That is fine for 3 by 3, and I can use it later as a test."
3. "The counts tell me who moved last. The other player must not own any line."
4. "The larger board adds one condition. The last mark must finish every winning line at once, so those lines must share a cell. On a 4 by 4 board, both diagonals fail this."
5. "It is also sufficient. I play the shared cell last, and every earlier position is a subset with no line."
6. "The scan takes $O(n^2)$ time and $O(n)$ space. I will code it, run the 3 by 3 cases and the two-diagonal case, and then discuss constant space or k in a row."
