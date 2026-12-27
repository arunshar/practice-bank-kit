# b030: Tic-tac-toe game-over check, solution

The source gives the base task, the class variant and the constant-time follow-up, but its solution was not available. This solution was written for the bank, and `question.md` labels the parts that are practice choices.

**Clarifying questions:**

1. How is a cell encoded, and what does an empty cell look like? I assume `"X"`, `"O"` and an empty string.
2. Must a player fill the whole line, or only $k$ cells in a row? I assume the whole line of $n$ cells.
3. Is the input a valid position? I assume valid marks, and I do not check whether real play could reach the board.
4. Does a full board with no winner count as over? The task says yes.
5. Do you call this function once on a board, or after every move? The answer decides whether I may keep state.

**Brute force:** For each of the $n^2$ cells, take its mark and walk its row, its column and its diagonals to see whether the mark fills one of them. This costs $O(n)$ per cell, so the total is $O(n^3)$ time and $O(1)$ extra space. It repeats work, because it checks the same row once for every cell in that row.

**Optimal approach:** The key insight is that only $2n + 2$ lines can win: $n$ rows, $n$ columns and two diagonals. Each line needs one check.

1. Scan the cells once. Reject unknown marks and note whether any cell is empty.
2. If no cell is empty, return `True`. The answer is the same for a win and for a draw.
3. For each line, look at its first cell. The line is won if that cell holds a mark and every other cell equals it.
4. Return `True` if any line is won, and `False` otherwise.

The test on the first cell matters. Without it, a line of empty cells looks like a won line, because all of its cells are equal.

**Why it is optimal:** For $n \ge 3$, any deterministic algorithm that gets only a raw board must read all $n^2$ cells on some input.

- Take a full board with no complete line. The correct answer is `True`, because the board is full.
- Suppose that the algorithm skips one cell. Change that cell to empty. The new board is not full. It also has no complete line, because removing a mark cannot complete one. The correct answer is now `False`, but the algorithm sees the same data and still answers `True`.
- Such a board exists for every $n \ge 3$. For $n = 3$, use `XOX`, `XOO`, `OXX`. For $n \ge 4$, color the board like a chessboard and flip the marks in the two top corners. Before the flips, every row and column already holds both marks, and only the two diagonals are uniform. Each flip breaks one diagonal. The top row still holds both marks, because its second and third cells differ. The first and last columns still hold both marks, because their second and third cells differ.

The scan reads each cell a constant number of times, so it matches the bound. The argument covers only this contract. A caller that gives more information allows a faster check.

**Complexity:** The scan takes $n^2$ steps, and the lines hold $(2n + 2) \cdot n$ cells in total. The time is $O(n^2)$. The code builds one line at a time, so the extra space is $O(n)$. Comparing cells by index would reduce it to $O(1)$.

**Variants:**

1. **Stateful class:** `TicTacToe` keeps one signed sum for each row, each column and each diagonal. Player 1 adds $+1$ and player 2 adds $-1$.
   - A line has $n$ cells, and each cell is used at most once. So the sum reaches $+n$ or $-n$ only when one player owns all $n$ cells.
   - A move changes at most four sums, so `move` takes $O(1)$ expected time. The set of taken cells is a hash table, which is why the bound is expected.
   - The sums use $O(n)$ space. The record of taken cells grows to $O(n^2)$, and it is needed to reject a repeated move and to support undo. If the caller promises legal moves, as LeetCode 348 does, one move counter replaces that record and the total space is $O(n)$.
2. **Known last move:** `game_over_after_move` reads only the row, the column and the diagonals through the last move. A line that was completed by this move must contain its cell, and no line was complete before. If the filled count equals $n^2$, the board is full. The time is $O(n)$ and the extra space is $O(1)$.

**Follow-ups:**

1. **Constant time:** I would first ask which operation must take constant time.
   - A single query on a raw board cannot take constant time, because of the bound above.
   - If I may keep state, the counters give $O(1)$ expected time per move, and `is_over()` takes $O(1)$ time. The setup costs $O(n)$ once.
   - If I may change the interface but keep no state, the last move and the filled count reduce the check to $O(n)$.
2. **Three contracts:** This table compares them.

   | Contract | Time per check | Extra space | What the caller must provide |
   |---|---|---|---|
   | Raw board | $O(n^2)$ | $O(n)$, or $O(1)$ with index loops | Nothing more |
   | Raw board, last move, filled count | $O(n)$ | $O(1)$ | A correct count and an unfinished earlier state |
   | Kept state | $O(1)$ expected | $O(n)$ sums plus up to $O(n^2)$ taken cells | Every move goes through the class |

   The $O(n)$ bound for the second contract cannot be improved for $n \ge 2$. Take a board where one row is all X, the last move is in that row, and every other cell is empty. If an algorithm skips another cell of that row, that cell could hold O. The count stays the same, the earlier state is still unfinished, and the answer changes from `True` to `False`. So it must read all of the other $n - 1$ cells in the row.
3. **Testing:** I would run these cases for the scan:
   - an empty board, an unfinished board and a full draw
   - one win for every row, every column and each diagonal, for both players
   - a line with one empty cell or one opposing mark, which must not win
   - a one-cell board, with and without a mark

   I would run these cases for the class:
   - a centre move that completes each diagonal, a last move that causes a draw, and a last move that wins
   - a repeated cell, an index of $-1$ and an unknown player, where the state must not change
   - random legal games, where the class result is compared with a full scan after every move

   The tests here also compare the scan with a brute force on all $3^9 = 19683$ boards of size 3.
4. **Undo:** `undo` removes the last move from the history and subtracts its step from the same sums. It can set the winner back to 0, because the class accepts no move after a win. The time is $O(1)$. A Python dictionary keeps insertion order, so one dictionary serves as both the taken set and the history.
5. **Early draw:** `no_line_can_be_won` returns `True` when every line holds both marks. Marks are never removed, so such a line stays blocked and nobody can win. The check is safe but not complete. A line can still look open when the turn order leaves too few moves to fill it. For the class, I would keep separate counts for each player in each line. I would also keep the number of lines that are not blocked yet. A move changes at most four lines, so this also takes $O(1)$ time per move.
6. **K in a row:** `wins_k_in_row` walks from the last move in both directions along four axes and counts equal marks. It stops at $k$, so the walk reads $O(k)$ cells. The shape check adds $O(n)$. One sum per line is no longer enough, because the marks in a line must also be next to each other.

**Pitfalls:**

- A line of empty cells passes an "all equal" test, so check that the first cell holds a mark.
- The other diagonal uses the column $n - 1 - i$. A class must test `row + col == n - 1`, and a centre cell belongs to both diagonals when $n$ is odd. Do not use `elif` for the second diagonal.
- A full board is not always a draw. The last move can also win, so check for a win before you report a draw.
- In Python, an index of $-1$ reads the last row without an error, so validate the indices.
- Check that a move is legal before you change any counter. Otherwise a refused move damages the state.
- A repeated move by the same player would count one cell twice, and the sum could reach $n$ too early.
- Do not claim $O(1)$ for a function that receives a raw board.

**How to say it in the interview:**

1. "Let me confirm the encoding: X, O and an empty value. A player needs the whole line, and a full board also counts as over."
2. "Only $2n + 2$ lines can win, so I check each one once. I also check whether any cell is empty."
3. "This takes $O(n^2)$ time. With only a raw board that is the best possible for $n \ge 3$, because on a full draw one unread cell could be empty."
4. "I will test an empty board, a win on each kind of line, a draw and an unfinished board. I will also test a line of empty cells, which must not win."
5. "To go faster I need more information. With the last move and the filled count, the check is $O(n)$. If I keep state, I store one signed sum per line, and each move takes $O(1)$ expected time."
6. "In the class I check that the move is legal before I update anything. Then I compare the four sums with $n$ and $-n$."
