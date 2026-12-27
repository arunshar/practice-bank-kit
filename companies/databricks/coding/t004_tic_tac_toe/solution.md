# t004: solution

**Clarifying questions:**

- Does `K` have to fit the shorter side, the longer side or neither? I assume that any $K \ge 2$ is allowed.
- What does `move` return on a draw? I return `-1` and print `Draw`.
- Does a line longer than `K` win? I assume yes.
- With a computer player, does `move` report the state after the computer's reply? I assume yes.
- Should I reject bad moves? You say that moves are valid, so I add one cheap check and move on.

**Brute force:** After each move, look at every starting cell and all 4 directions, and test whether the next $K$ cells hold the same mark. This takes $O(MNK)$ time per move. The tests use this version as the reference.

**Optimal approach:** Only the new mark can create a win. Nobody had won before the move, so any winning line must contain the new cell. It is enough to look at the 4 lines through that cell.

1. Put the mark on the board, lower the count of empty cells, and print the board.
2. For each axis, `(0, 1)`, `(1, 0)`, `(1, 1)` and `(1, -1)`, start a count at 1 for the new mark.
3. Walk forward while the cells hold the same mark, and then walk backward. Add both lengths.
4. If a count is at least $K$, print the winner and return it.
5. If no empty cell is left, print `Draw` and return `-1`. Otherwise switch the player with `3 - player`.

The walk does not read the new cell itself. The same function can therefore answer "would this empty cell win?" for the computer player, with no need to place a mark and take it back.

**Why it is optimal:** The task says to print the board on every move, and that alone takes $\Omega(MN)$ time. No version of `move` that prints all cells can beat this bound. The win check takes $O(K)$ time, so it adds little.

The check alone is also tight if the board is the only stored state. Suppose the new mark ends a line of $K$ equal marks on a large board. An algorithm that skips one of the other $K - 1$ cells cannot tell this board from one where that cell holds the other mark. A distant cell can be swapped to keep the mark counts equal. The two boards need different answers, so the algorithm must read all $K - 1$ cells. With more state, the check can take $O(1)$ expected time. For each axis, store the length of a run at its two end cells, and update only those ends when runs join. I would mention this and not write it, because printing costs more anyway.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| Constructor | $O(MN)$ | $O(MN)$ for the board |
| Win check | $O(\min(K, \max(M, N)))$ | $O(1)$ |
| `move` with printing | $O(MN)$ | $O(N)$ for one printed row |
| `find_winning_cell`, `choose_basic_cell` | $O(MN)$ | $O(MN)$ for the list of empty cells |
| `win_still_possible` | $O(MN)$ | $O(MN)$ |
| `best_move` with $e$ empty cells | exponential in $e$ | exponential in $e$ for saved positions |

The source gives two looser bounds.

- **Win check:** The source says $O(\max(M, N))$. Before a win, no player has a run of $K$ marks. Each walk therefore stops within $K - 1$ marks, even without a limit in the code.
- **Computer turn:** The source says $O(MNK)$ for testing all empty cells. That bound is correct but not tight. Fix a player and one of the 8 walking directions. A mark is visited only from the first cell behind it that is not that player's mark. So each mark is visited at most 8 times over the whole scan, and the total is $O(MN)$.

The source also gives $O(MN)$ for all win checks in a game. The bound that follows directly from the per-move cost is $O(MNK)$, so I would state that one.

**Variants:**

1. **Automatic player:** `move` handles the human's mark first. If the game has not ended, it calls the computer's turn, which uses the same `_place` helper. Sharing this helper keeps the printing, the win check and the draw check in one place.
   - `choose_basic_cell` looks for a cell that wins for the computer. It then looks for a cell that wins for the human, and at last it picks a random empty cell.
   - The order matters. If both players can win at once, taking the win ends the game, and blocking does not.
   - The computer never moves on a full board, because the draw check runs first and ends the game.
2. **Random computer player:** `choose_random_cell` lists the empty cells and calls the random API once. The other idea is to draw random cells until one is empty. With one empty cell left, that needs $MN$ draws on average, and on a full board it never stops.

**Follow-ups:**

1. **Early draw:** Yes. A line of $K$ cells is dead when it holds both marks, because marks are never removed. If every such line is dead, nobody can win. To test this for one player, treat empty cells and that player's marks as open. Then find the longest run of open cells on each axis. The run that ends at a cell is one longer than the run that ends at the previous cell on that axis, so one pass takes $O(MN)$ time. A win is still possible when some open run reaches $K$. The check is safe but not complete, because a line can look open when too few turns are left to fill it. For a normal interview, the full-board check is enough.
2. **Large board:** `LargeTicTacToe` stores only the played cells in a dictionary from `(row, col)` to the mark. The constructor takes $O(1)$ time, a move takes $O(K)$ expected time, and the memory grows with the number of moves. The draw check compares the dictionary size with $MN$. A missing key also covers cells outside the board. I would stop printing the whole board and print a small area around the last move. A 1000 x 1000 array has only a million cells, so it does fit in memory. The dictionary helps more when the board is far larger or mostly empty.
3. **Stronger computer player:** Use minimax. The function tries each move, assumes that the opponent answers with their best move, and keeps the move with the best result.
   - `best_move` saves the result of each position, so a position that is reached in two ways is solved once.
   - It takes an immediate win. Without one, it must block an immediate threat, because any other move loses on the next turn. These two rules skip many positions.
   - It scores a win by the number of empty cells left, so it prefers a faster win and a slower loss.
   - The number of positions grows exponentially, so the code stops at 12 empty cells. For larger boards I would limit the depth, add alpha-beta pruning, and score unfinished positions by counting open lines. I would also consider only cells near existing marks. That player is strong but no longer perfect.
4. **Faster computer turn:** Keep a set of winning cells for each player between moves.
   - A new mark can create a new winning cell only at the first empty cell that you reach when you walk away from it over equal marks. There are at most 8 such cells, and testing each one takes $O(K)$ time.
   - A cell leaves both sets when somebody plays it. No other cell stops being a winning cell, because marks are never removed.
   - For the random choice, keep a list of the empty cells and the position of each cell in it. To delete a cell, swap it with the last one. This gives an $O(1)$ expected random pick.
   - The turn then takes $O(K)$ expected time without printing. To keep the "first cell, row by row" rule, use a heap that skips played cells.
5. **Testing:** I would first test a win on each axis where the last mark lands in the middle. Next come a non-square board, a full draw and a win on the last cell. For the computer, I pass in a seeded random generator and check rules instead of exact cells. It must pick an empty cell, take a win before a block, and not reply after the game ends. Random games against the brute-force scan catch most of the remaining errors.

**What the source says graders check:** The board is set up correctly, the turns alternate, and all 4 directions are tested. Moving and win checking are separate functions, and names are clear. The interviewer adds requirements step by step.

**Pitfalls:**

- Store numbers in the cells, and turn them into X and O only when you print. Text marks work too, but `3 - player` and the empty test are simpler with numbers.
- Do not walk in only one direction. The last mark can land in the middle of a line.
- Count the new mark once. A count that starts at 0 needs one mark too many, and counting it in both walks needs one too few.
- Check for a win before you check for a draw, because the last cell can also win.
- Test `count >= K`. One mark can join two runs and make a line longer than `K`.
- A Python index of `-1` reads the other side of the board. The bounds test in the walk must check both ends.
- Do not swap rows and columns on a board that is not square.
- Check that a move is legal before you change the board or the turn.
- The source's sample program for the computer player plays `(0, 2)` for the human after the computer has taken that cell. Its code has no check, so it overwrites the mark, and the human appears to win. This solution raises `ValueError` for that call.

**How to say it in the interview:**

1. "I will confirm three rules first: what a draw returns, whether a longer line wins, and whether `K` can be larger than a side."
2. "Only the last move can create a win, so I check the 4 lines through that cell. I count both ways and include the new mark."
3. "I will keep `move`, the win check and the printing in separate functions, because you may add a computer player later."
4. "Let me run your example, then a win where the last mark lands in the middle, and then a full-board draw."
5. "For the computer, I reuse the win check on each empty cell. It wins if it can, then it blocks, and then it picks at random. I pass in the random generator so that tests can repeat a game."
6. "The win check takes $O(K)$ time, and printing takes $O(MN)$. For a huge board I would store only the played cells, and for a stronger computer I would use minimax with a depth limit."
