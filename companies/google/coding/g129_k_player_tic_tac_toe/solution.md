# g129: Tic-tac-toe for K players where three marks in a row win

I use $K$ for the number of players, $n$ for the board size, $t$ for the winning length (3 in the base task) and $m$ for the number of moves played so far.

**Clarifying questions:**

- What exactly should `move` return while the game goes on, and what on a full board?
- Does a line of four or five marks also win, or must it be exactly three?
- Who checks the turn order? I let the object keep the turn.
- What should happen on a taken cell, a cell outside the board or a move after the end? I raise an error and change nothing.
- How large can the board be? This decides between a full grid and a map of played cells.

**Brute force:** After each move, scan the whole board and test every start cell in four directions. This costs $O(n^2 t)$ for one move. That is acceptable only for a tiny board. The tests use a scan like this as the reference.

**Optimal approach:** Only the newest mark can create a win. Nobody had won before this move, so a winning line must contain the new mark. I look only at the four lines through its cell.

1. Check that the game is still open and that the cell is on the board and empty.
2. Store the mark.
3. For each of the directions `(0, 1)`, `(1, 0)`, `(1, 1)` and `(1, -1)`, start a count at 1 for the new mark.
4. Walk forward while the cells belong to the same player, then walk backward, and add both lengths to the count.
5. If a count reaches 3, this player has won.
6. Otherwise pass the turn with `player % K + 1`. If the board is now full, return `Game Over`.

The marks are kept in a dictionary from `(row, col)` to the player. A cell outside the board is never in the dictionary, so the walk needs no bounds test. The draw test compares the number of stored marks with $n^2$.

**Why it is optimal:** For three in a row, the win check reads at most 16 cells besides the new one, which means four for each direction. The walks stop at the first other cell on each side, or as soon as the count is above three. The cost does not depend on $n$ or $K$, so only a constant factor could be saved. For a general length $t$, the walk costs $O(t)$, and follow-up 1 shows how to avoid it.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| Constructor | $O(1)$ | $O(1)$ |
| `move` | $O(t)$ expected, which is $O(1)$ for three in a row | $O(1)$ for the new mark |
| `is_over`, `winner`, `next_player`, `mark_at` | $O(1)$ expected | $O(1)$ |
| `can_still_be_won` | $O(n^2 (t + K))$ expected | $O(t)$ |

The whole game stores $m$ marks, so it needs $O(m)$ space. A grid of lists would need $O(n^2)$ space and the same time to create. It has faster cell access, and it needs a bounds test that also refuses negative indexes.

**Variants:**

1. **Another winning length:** The count is compared with `target`. Nothing else changes.
2. **Exactly three or at least three:** Under the exact rule, the count must be equal to the target. A longer line does not win, and the other three directions still have to be checked. The walk stops as soon as the count is above the target, so the cost stays $O(t)$ even when long lines exist on the board.

**Follow-ups:**

1. **Large winning length:** Keep the length of each line of equal marks at its two end cells, once for each of the four directions.
   - A new mark reads the lengths $a$ and $b$ that are stored at its two neighbors, if these belong to the same player.
   - The new length is $a + b + 1$. Write it to the two ends of the joined line.
   - Each move then costs $O(1)$ expected time for every target. I would describe this and keep the simple walk in the code, because the target here is 3.
2. **Huge board:** The dictionary holds only the played cells, so a board with $10^9$ rows costs nothing to create. For many games at once, each game still needs only its own marks.
3. **Nobody can win any more:** Look at each group of $t$ cells in a line.
   - A group with marks of two players is dead, because marks are never removed.
   - In any other group, a player must add the missing marks. Say that the player is $w$ turns away and needs $q$ marks. The last of them is placed at move $w + (q - 1)K + 1$ from now. This must not be larger than the number of empty cells.
   - If the number fits, the other players can use their turns on cells outside the group. So the win can really be reached, and the test is exact.
   - Under the exact rule, the two cells next to the group must not belong to the same player, because the finished line would be too long.
   - A simple consequence is that five players on a 3 x 3 board can never produce a winner. Each of them gets at most two marks.
4. **Moves from several clients:** The call should name the player and the move number. The server refuses a move from the wrong player. A repeated message with an old move number gets the earlier answer and does not place a second mark. One lock for each game makes the check and the update a single step.

**Pitfalls:**

- Using counters for each row and column, as in the classic 3 x 3 version. They count marks in a full row, and here the three marks must be next to each other on a larger board.
- Walking in only one direction. The newest mark can be in the middle of the line.
- Starting the count at 0, or counting the new mark in both walks.
- Testing for a full board before testing for a win. The last cell can complete a line.
- Writing `3 - player` for the next turn. This works only for two players.
- Reading `board[-1]` in Python. A negative index reads the other side of the board without an error.
- Passing the turn after a refused move.

**How to say it in the interview:**

1. "I want to settle four rules first: bad moves, turn order, the full board, and whether a longer line wins."
2. "A win must contain the newest mark. So I check four directions through that cell and count both ways."
3. "That is constant work for three in a row. A scan of the whole board would cost $n^2$ for each move."
4. "I keep the marks in a dictionary. Creating the board is then free, and cells outside the board need no special case."
5. "My tests are a win in each direction, a last mark in the middle, corners and edges, a taken cell, a longer line, and a win on the last free cell."

**Time plan:** Spend about ten minutes on the rules and the cost, because the page says that this discussion comes before the code. The class needs about 15 minutes. Keep the rest for tests and for the exact rule. The page advises practicing the classic version for two players on a 3 x 3 board first, and then moving to $K$ players and $n$ rows.

**Related entries:** g048 asks for the longest line of one color in a full grid.
