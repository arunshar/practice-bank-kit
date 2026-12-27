# h016 solution: Connect-4 style drop-disc game

**Clarifying questions:**

1. Is this standard Connect-4, or do we use exact placement, flipping or more than two players?
2. Does a line longer than `K` win? I assume that it does.
3. What happens on a move out of turn or after the game ends? I raise an error and change nothing.
4. May `K` be larger than the board? I accept it and let the game end in a draw.
5. Should `make_move` return the new state? I return it, because that makes the tests short.

**Brute force:** After every move, scan the whole board. From each of the $R \cdot C$ cells, walk up to $K$ cells along four axes and look for equal discs. This costs $O(R \cdot C \cdot K)$ per move. The test file uses this version as the reference.

**Optimal approach:** Before the move, nobody had a winning line. A move changes one cell, so any new line must pass through that cell. The code therefore checks only the four axes through the new disc.

1. `Board.drop` finds the landing row. The board remembers, for each column, a row below which everything is filled.
2. For each axis, start the run at 1 for the new disc.
3. Count equal discs in one direction, and then in the opposite direction. Each count stops after $K - 1$ steps.
4. The mover wins when the run reaches $K$ on any axis.
5. If nobody has won and the count of filled cells equals $R \cdot C$, the game is a draw.

The classes have separate jobs. `Board` knows the grid, falling and lines, and it knows nothing about turns. `Game` knows the turn order, `K` and the state. `Player` is a small value object with a mark. The source puts win detection in `Game` but also names `Board.winning_run_through`. Here `Board` answers the geometry question, and `Game` decides what it means.

**Why it is optimal:** With only the grid stored, a check may need to read $K - 1$ other cells. Suppose a move completes exactly one line, that line has exactly $K$ discs, and the check skips one disc of that line. Changing that disc would change the answer, but the check could not notice. So a correct check needs $\Omega(K)$ reads in the worst case when $K$ fits on the board. The outward scan reads at most $8(K-1)$ other cells, which matches up to a constant. A design that stores run lengths at the ends of each line could answer faster, but it makes undo and flipping harder. It is not worth it for small $K$.

**Complexity:** Let the board have $R$ rows and $C$ columns.

| Operation | Time | Notes |
|---|---|---|
| `drop` | $O(1)$ in normal play | After `place` or `_remove`, one call can walk up to $R$ rows. |
| `winning_run_through` | $O(\min(K, \max(R, C)))$ | It checks four axes, and each direction is capped. |
| `play` with standard rules | $O(K)$ | The state check uses a counter. |
| `play` with flipping | $O(\max(R, C) \cdot K)$ | A move can recolor up to about $8 \max(R, C)$ cells. |
| Space | $O(R \cdot C)$ | The grid dominates. |

**Variants:**

1. **Gravity off:** `Game(gravity=False)` calls `Board.place(row, column, color)`. The win check does not change, because it never uses gravity.
2. **More than two players:** `Game(players=[...])` rotates the turn with a modulo. The state is a string built from the mark, so `PLAYER_X_WINS` and `PLAYER_O_WINS` keep the names from the question. An enum gives better type checking for exactly two players, and I would mention that trade.
3. **Flipping:** `Game(flip=True)` calls `Board._flip_from` after the disc lands. A flip changes several cells, so the win check must run through every changed cell. A check through the new disc alone misses wins, and one test shows such a case. If the interviewer wants real Othello, the rules differ. A move must flip something, a player may have to pass, and the player with more discs wins at the end.

**Follow-ups:**

1. **AI player:** `best_move` uses minimax with alpha-beta pruning and a depth limit. After each simulated drop, the same $O(K)$ check tells whether the game ended. A win scores the number of moves left, so faster wins score higher. The search tries central columns first, because they lie on more lines and good early moves cut more branches. With $C$ columns and depth $d$, the worst case visits $O(C^d)$ positions. Perfect ordering reduces this to about $O(C^{d/2})$. A stronger player would add a heuristic at the depth limit, such as the number of open lines with $K - 1$ discs, and a table of positions already seen. Each simulated move uses two nested Python calls, so a search about 500 moves deep would hit the default recursion limit of 1000. On a normal board the running time becomes impractical long before that. The limit matters only on a very narrow and tall board.
2. **K that does not fit:** The source note says that a game cannot be won when `K` is larger than the smaller dimension. That is too strong. On a 2 x 3 board with `K = 3`, a full row still wins. A line has no place on the board only when `K` is larger than both dimensions. The code then plays on to a draw. Rejecting such a `K` in the constructor is also reasonable if the interviewer prefers it.
3. **Extension without a framework:** Keep three small classes and add one option per confirmed rule. The placement step and the flip step are the only two places that change. An abstract base class for all games costs interview time and has only one user.
4. **Undo:** Keep a stack of moves. Each entry holds the cell and the list of flipped cells with their old colors. Undo restores those colors, calls `Board._remove`, clears the winner and steps the turn back. The AI search already uses `drop` and `_remove` in this way.

**Pitfalls:**

- Counting the new disc twice, or not at all, is the most common bug. Start the run at 1 and start both walks one step away.
- A check in one direction only misses the case where the last disc fills a gap in the middle.
- The win test must come before the draw test, because the last cell can complete a line.
- In Python, column `-1` silently means the last column, so check the lower bound.
- `True` counts as the integer 1 in Python, so the code rejects booleans.
- An illegal move must not pass the turn. Validate and drop first, and change the turn last.
- `[[EMPTY] * cols] * rows` makes every row the same list. Use a comprehension.

**Time plan:** The source suggests finishing `drop`, `winning_run_through` and `play` in less than 30 minutes. Practice the standard Connect-4 game first, and then make the board size and `K` free. The remaining minutes go to the five tests and the question about an AI player.

**How to say it in the interview:**

1. "I will confirm the rules first: standard Connect-4 with gravity, two players, and a free board size and K."
2. "I will use three classes. Board handles the grid and falling, Game handles turns and state, and Player is just a mark."
3. "Only the last disc can create a new line, so I scan four axes outward from it. That costs O(K) per move and does not depend on the board size."
4. "I will write drop, then the run check, and then play. The win check runs before the draw check."
5. "My tests cover a horizontal, a vertical and both diagonal wins, a disc that fills a gap, a full column, a bad index and a draw."
6. "For an AI player, I would add minimax with alpha-beta that reuses drop, remove and the same win check."
