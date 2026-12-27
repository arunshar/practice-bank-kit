# a061 solution: Apply one Othello move

**Clarifying questions:**

- How is the board encoded? I assume a list of rows with `B`, `W` and `.`.
- What makes a move illegal? I assume an occupied square, a square off the board, or no capture.
- Should I change the board in place or return a new one? I assume a new board, and the input stays as it was.
- Is the board always 8 x 8? I write the code for any rectangle, because it costs nothing extra.
- Can a flipped piece capture more pieces? In Othello it cannot, so I flip only the runs that start next to the new piece.

**Brute force:** Compare the new square with every other piece of the same player. If the two squares share a row, a column or a diagonal, check that every square between them holds an opponent piece. Let the board have $n$ rows and $m$ columns, and let $L = \max(n, m)$. The scan of the board costs $O(nm)$. At most $8L$ own pieces share a line with the new square, and each check costs up to $L$, so the total is $O(nm + L^2)$. The method is correct, but it reads the same squares many times. The tests use it as the reference.

**Optimal approach:** The key insight is that one walk outward per direction settles that direction, and the walk does not need to write anything.

1. Return an unchanged copy if the square is off the board or occupied. Test the bounds first, because Python accepts negative indices.
2. For each of the eight direction steps, walk from the neighbor of the new square while the squares hold opponent pieces. Collect those squares in a run.
3. Look at the square that stopped the walk. If it is on the board and holds the player's own piece, keep the run. If it is empty or off the board, drop the run.
4. If the kept runs are all empty, the move is illegal, so return an unchanged copy.
5. Otherwise place the piece and flip every kept square.

The scan and the write are separate steps. An illegal move therefore never needs an undo. The separation also makes the "captures nothing" test a simple check for an empty list.

**Why it is optimal:** Take a board where the new square sees eight runs of opponent pieces, and each run is closed by an own piece at the edge. Suppose that an algorithm skips one square of a run. That square could be empty, and then the run would not flip, so the correct answer would be different. The algorithm cannot tell the two boards apart, so it must read every square of all eight runs. The walk reads each of these squares a constant number of times. It therefore matches this worst case up to a constant factor. Returning a new board also needs $nm$ writes, so the full function cannot beat $O(nm)$ under that contract.

**Complexity:** The four lines through a square hold at most $4L$ squares, so the scan takes $O(L)$ time and $O(L)$ space for the captures. Validating and copying the board takes $O(nm)$ time and space, and this part dominates. An in-place version without validation takes $O(L)$ in total. On an 8 x 8 board all of these are small constants.

**Variants:**

- **List the captures:** `captured_squares` returns the result of the scan in sorted order. Sorting $k$ captures adds $O(k \log k)$.
- **List the legal moves:** `legal_moves` runs the same scan from every square and keeps the squares with at least one capture. The cost is $O(nm)$, and follow-up 2 explains why.
- **Decide who moves next:** `next_player` checks the opponent first and then the last player. A player with no legal move passes. The game ends when both lists are empty, which can happen before the board is full.

**Follow-ups:**

1. **Undo:** I would push one record per legal move that holds the position, the player and the list of flipped squares. Undo empties the position and gives the flipped squares back to the opponent. This is enough because every flipped square held an opponent piece before the move. A record costs $O(L)$, while a full board copy costs $O(nm)$. An illegal move pushes no record.
2. **All legal moves:** Testing each square looks like $O(nm \cdot L)$, but the real bound is $O(nm)$. Fix one direction. A walk covers only opponent pieces, and it starts at the empty square just before the run. Going backward from an opponent piece leads to only one such starting square, so each piece is walked over at most once per direction. Eight directions give at most $8nm$ walk steps, plus a constant amount of work per start. This is the best order of growth. On an empty board with at least three columns, a method that leaves two neighboring squares of a row unread can be wrong, because they could hold a white and a black piece next to an empty square. It must therefore read at least one third of the board. An engine that needs the list after every move could keep only the empty squares next to a piece as candidates.
3. **Millions of 8 x 8 positions:** I would store each color as a 64-bit integer with one bit per square. A shift moves all pieces one step in a direction, and a mask removes the bits that wrap around the left or right edge. A run holds at most six opponent pieces on an 8 x 8 board, so a fixed number of shifts per direction finds all legal moves at once. The rules stay the same, so I would test this version against the simple one on random boards.
4. **A very large board with many moves:** The copy per move becomes the main cost, so I would change the board in place and validate it once at the start. I would store only the occupied squares in a dictionary if the board is mostly empty. Each move then costs time in proportion to the runs that it walks over. Long runs can still flip many times over a game, so I would measure before adding a more complex structure.
5. **Testing under time pressure:** I would run five short cases first. They are a capture in several directions, a run that reaches the edge, a run broken by an empty square, an occupied square, and a negative index. One-row boards such as `.WWB` make these cases quick to write and to read.

**Pitfalls:**

- Flipping during the walk leaves wrong pieces behind when the run turns out to be open.
- A negative row or column silently reads from the end of a Python list. The bounds test has to run before the first board access.
- An own piece directly next to the new square closes an empty run. It must not make the move legal.
- Placing the piece before checking legality breaks the "return the board unchanged" rule when nothing is captured.
- `[row[:] for row in board]` copies the rows. `board[:]` shares them, so later writes would change the caller's board.
- Legality depends on all eight directions together. One open run does not cancel a capture in another direction.

**How to say it in the interview:**

1. "I will confirm the encoding and the three illegal cases first: off the board, occupied, and no capture."
2. "From the new square I walk in eight directions over opponent pieces, and I keep a run only if my own piece closes it."
3. "I collect first and write later, so an illegal move needs no undo."
4. Write the direction table, the bounds helper, the scan, and then the short function that copies and flips.
5. "The scan is linear in the longer side of the board, and the copy is linear in the number of squares."
6. Trace `BW.WW` with Black in the middle. The left run flips and the right run does not, so one trace covers both outcomes. Then move on, because the repository task still needs time.
