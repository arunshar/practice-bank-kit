# f005: Connect Four: does this move win (solution)

**Clarifying questions:**

- Does the board show the position before the move or after it? The base version is before the move. For the numeric version we choose after the move, because the prompt speaks of a move that was just made.
- What happens when the target cell is occupied? The base version returns false. The numeric version has no stated rule, so agree on one before you write code.
- Does a line of five or more count as a win? We say yes.
- Does a win elsewhere on the board count? It does not. The line must contain the new piece.
- Do pieces fall to the bottom? The prompt gives an exact cell, so the base version has no gravity.
- May the function change the board? We leave it unchanged.

**Brute force:** Place the piece on a copy of the board. Then test every line of four cells that contains the target. There are 4 axes and 4 possible offsets of the target on each axis, so there are 16 lines and at most 64 cell reads. The reads are constant, but the copy costs $O(mn)$ time and memory. The tests use this version as the reference.

A scan of the whole board for any line of four is a worse start. It costs $O(mn)$ time, and it also reports old wins that the new piece did not make.

**Optimal approach:** A new win must contain the new piece, so only the four lines through (x, y) matter.

1. Check the input, and return false when the target is occupied.
2. For each axis, start a count at 1 for the new piece.
3. Walk from the target in one direction while the count is below 4, the next cell is on the board, and that cell belongs to the player. Add 1 for each cell.
4. Walk in the opposite direction in the same way, and add to the same count.
5. Return true when the count reaches 4. Return false after all four axes fail.

The key insight is that the two opposite walks share one count. The new piece may be in the middle of the line, as in `bb.b`, so neither side alone needs three pieces. The code treats the target as filled and never reads or writes it during the walk. No copy and no undo step are needed.

**Why it is optimal:** The check is correct because the pieces of the player that touch the target without a gap on one axis form one run. A line of four through the target exists on this axis exactly when the run has at least 4 cells. The two walks count the cells of that run and stop when the count reaches 4. The four axes cover every direction in the rules. Each of the 8 walks reads at most 3 cells, so the check reads at most 24 neighbor cells for any board size. That is $O(1)$, and no algorithm has a better asymptotic bound than constant time.

**Complexity:** The time is $O(1)$ and the extra memory is $O(1)$. For a general line length $k$, the time is $O(k)$, because each of the 8 walks takes at most $k - 1$ steps. The code checks the player, the position and the target cell, but it does not scan the board for bad rows or cells. That scan would cost $O(mn)$ and would hide the constant-time check.

**Variants:**

- **Numeric board after the move:** `did_player_connect_four` uses the same walk. It first requires that the target holds the player's piece. If you copy the occupied rule from the base version here, every correct call returns false.
- **Numeric board before the move:** `would_player_connect_four` requires an empty target. It raises an error for an occupied one, because the source gives no rule and a silent false would hide a caller mistake.
- **Any line length:** `can_play_win_k` replaces 4 with $k$. The walk stops when the count reaches $k$.
- **Falling pieces:** `drop_wins` first finds the landing row by moving down from the top while the cells are empty. This costs $O(m)$ time. A game class can store the height of each column, and then the landing row costs $O(1)$.

**Follow-ups:**

1. **Time and memory:** Both are $O(1)$, because four axes, two directions and at most three steps give 24 neighbor reads. State the bound with $k$ as well, which is $O(k)$ time. The board size does not appear in either bound. If the function copied the board first, the cost would rise to $O(mn)$.
2. **Chained comparisons:** `0 <= r < rows` means `0 <= r and r < rows`, and Python evaluates `r` once. The full guard is `0 <= r < rows and 0 <= c < cols and board[r][c] == player`. The `and` operator stops at the first false part, so the guard must come before the cell read. The lower bound matters most in Python, because `board[-1]` silently returns the last row and does not raise an error.
3. **Testing:** Test the four axes with the target at each of the four positions on the line. Add a gap, an opponent piece in the run, a run longer than four, an old win elsewhere, corners, and boards shorter than four on one side. Add boards such as `.baaa` that give a wrong true when a walk wraps around. Check that the board is unchanged. Then compare with the brute force on seeded random boards. Test the occupied cell only under the rule that you agreed on.

**Pitfalls:**

- Two separate counts for left and right miss a move that joins two groups.
- The target must be counted once. Starting both walks at the target counts it twice.
- One count shared by all axes adds a horizontal run to a vertical run.
- A test for exactly four rejects a line of five or more.
- The test `player in "ab"` accepts the empty string and "ab", so use a tuple of the two players.
- Player 0 on a numeric board would match empty cells, so reject it.
- If you do write the piece into the board, restore the cell on every return path.

**How to say it in the interview:**

1. "First I want to confirm the contract. Is this the board before the move, and does an occupied cell return false?"
2. "Any new win must contain the new piece, so I only need the four lines through that cell."
3. "On each line I walk both ways while I see the player's pieces, and I add both sides to a count that starts at one."
4. "I return true when a count reaches four. I treat the target as filled, so I never change the board."
5. "That is at most 24 neighbor reads, so time and memory are constant. For a line of length k the time is O(k)."
6. "I will test all four directions, a move that joins two groups, a broken run, an old win elsewhere and the board edges."
