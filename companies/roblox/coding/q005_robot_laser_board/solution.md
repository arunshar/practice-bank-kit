# q005 solution: Longest safe straight move for a robot on a board with lasers

**Clarifying questions:**

- Can the start cell lie on a laser line? If it can, is the robot protected there, or is the answer 0?
- Do coordinates start at 1? The reported version says yes.
- Does the start cell count as a step? The reported version says no.
- Can the laser list be empty, or hold repeated lasers?
- How large are the board and the laser list? The answer decides whether a walk over the board is fast enough.
- In the grid form, does a wall stop a laser beam?

**Brute force:** Mark every unsafe cell by checking each cell against each laser. Then walk from the start in all four directions. For $R$ rows, $C$ columns and $K$ lasers this takes $O(RCK)$ time and $O(RC)$ space. One report says that this speed passes.

A shorter version keeps a set of unsafe rows and a set of unsafe columns, and then walks. It takes $O(K + R + C)$ time and $O(K)$ space. This version is a good first answer in a timed assessment.

**Optimal approach:** A vertical move stays in the start column, so only the row number changes. The robot therefore stops at the first unsafe row. The same reasoning holds for a horizontal move and the unsafe columns. Only four lines can matter: the nearest unsafe row above the start, the nearest one below, and the nearest unsafe column on each side.

1. Set `up = 0`, `down = R + 1`, `left = 0` and `right = C + 1`. These are imaginary blocked lines just outside the board. They let one formula cover both the edge and a laser line.
2. Read each laser once. Move `up`, `down`, `left` or `right` closer when the laser line is closer.
3. Record whether a laser covers the start row or the start column.
4. The gaps are `row - up - 1`, `down - row - 1`, `col - left - 1` and `right - col - 1`.
5. An unsafe start row makes every other cell in that row unsafe, so both horizontal gaps become 0. An unsafe start column does the same to both vertical gaps.
6. Return the largest gap.

On the source example the start is (5, 3) on an 8 by 8 board, with lasers at (1, 6) and (2, 8). The limits become `up = 2`, `down = 9`, `left = 0` and `right = 6`. The gaps are 2, 3, 2 and 2, so the answer is 3.

**Why it is optimal:** Any correct algorithm must read every laser on some inputs. Take a board with $K + 1$ rows and $C \ge 3$ columns, and put the start at (1, 1). Place the $K$ lasers at $(2, C), (3, C), \dots, (K + 1, C)$. Row 2 blocks the move down, so the answer is $C - 2$ from the move right. Now move any one laser from column $C$ to column $C - 1$. The answer drops to $C - 3$. An algorithm that skipped that laser would return the same value for both inputs, so it would be wrong on one of them. The worst case therefore needs $\Omega(K)$ time, and the scan matches it.

**Complexity:** `solution` takes $O(K)$ time and $O(1)$ extra space. The board size does not affect the time, so a board with $10^{12}$ rows is fine.

**Variants:**

- **Safe start:** The two flags stay false, so `solution` works without a change.
- **Unprotected start:** `max_safe_steps_unprotected` returns 0 when any laser covers the start row or the start column. It takes $O(K)$ time.
- **Text grid with walls:** `max_safe_steps_grid` collects the start, the unsafe rows and the unsafe columns in one pass. It then walks in four directions and also stops at a wall. Reading the grid takes $O(RC)$ time, the walks take $O(R + C)$ time, and the sets take $O(R + C)$ space.
- **Why the grid needs a full read:** Take an $n$ by $n$ grid of empty cells with `S` in the top left corner. The answer is $n - 1$. A laser in any cell outside the first row and first column would lower it. Those $(n - 1)^2$ cells must all be read, so $\Omega(n^2)$ time is needed on square grids.
- **Text input:** `max_safe_steps_from_text` checks the header against the rows and then calls the grid function. A script would print the returned number.

**Follow-ups:**

1. **Which question must you ask about the start?** Ask whether a laser can cover the start, and what happens then. With a promised safe start, the four gaps are enough. With a protected start, an unsafe row blocks only left and right, and an unsafe column blocks only up and down. With no protection, either one makes the answer 0.
2. **How do you answer many starts on one board?** Sort the distinct unsafe rows and the distinct unsafe columns once. Each start then needs a binary search in each list to find its neighbors on both sides. For $Q$ starts this takes $O(K \log K + Q \log K)$ time and $O(K)$ extra space besides the output. `max_safe_steps_many` implements it. On a small board, arrays that store the nearest line for each row and column give $O(1)$ time per start after $O(K + R + C)$ setup.
3. **What changes when a wall stops a beam?** Whole rows and columns are no longer unsafe, so the two sets do not work. Sweep each row from left to right with a flag. A laser turns the flag on, a wall turns it off, and a cell is unsafe while the flag is on. Repeat the sweep from right to left, and then do the same for the columns. This takes $O(RC)$ time. The four walks then test each cell.
4. **What changes when the robot may turn?** With walls, run a breadth-first search over safe cells, which takes $O(RC)$ time. Without walls there is a formula. Let $H$ be the number of rows strictly between `up` and `down`, and let $W$ be the number of columns strictly between `left` and `right`. If the start row and column are safe, the robot reaches $H \cdot W$ cells, counting the start. If only the start row is unsafe, it reaches $(H - 1) \cdot W + 1$ cells. If only the start column is unsafe, it reaches $H \cdot (W - 1) + 1$ cells. If both are unsafe, it stays on 1 cell.
5. **How would you test this quickly?** Test the given example, a line next to the start, a line on the edge, a direction with no line, and a laser on the start row. If time remains, compare the scan with the brute force on small random boards. That comparison finds errors of one in the gaps.

**Pitfalls:**

- Using 0-based edges with 1-based coordinates gives a wrong count. The robot at row `r` has `r - 1` cells above it and `R - r` cells below it.
- The prompt is long, and only two rules matter: what a laser covers, and whether the start is protected. Find them first, because a second question shares the 50 minutes.
- Mixing the axes is a common mistake. Unsafe rows limit vertical moves, and unsafe columns limit horizontal moves.
- The start row being unsafe does not end the vertical moves. A laser on the start row must not update `up` or `down`.
- Returning 0 at once for a covered start is correct only without protection.
- Keeping the last line seen fails when the lasers are not sorted. Keep the nearest one.
- In Python, a row or column index of -1 reads the last cell. The walk must check the bounds before it reads the grid.

**How to say it in the interview:**

1. "First I want to confirm one rule. Can a laser cover the start cell, and is the robot protected there?"
2. "The simple solution stores unsafe rows and columns in two sets and walks in four directions. It takes O(K + R + C) time, and I could submit it."
3. "A vertical move changes only the row, so only the nearest unsafe row on each side matters. The same holds for columns, so I need four limits."
4. "I start the limits just outside the board. The number of steps is then always the gap minus one."
5. "If the start row is unsafe, both horizontal moves are 0. If the start column is unsafe, both vertical moves are 0."
6. "I will trace the example. The limits are 2 and 9 for rows and 0 and 6 for columns, so the gaps are 2, 3, 2 and 2, and the answer is 3. The scan takes O(K) time and O(1) space."
