# q004 solution: Match-3 board

**Clarifying questions:**

- Which direction comes first in the output, and does each match need a value or a position? The reported versions differ on both points.
- Do you want one round, or rounds until no match is left?
- Can the input contain 0, and does 0 mean an empty cell that never matches?
- Should I return a new board or change the one I receive?
- If the board starts with a gap under a tile and has no match, should the tile fall?

**Brute force:** For each cell, walk left, right, up and down to measure the stretch around it, and mark the cell when a stretch reaches three. The walks cost up to $O(m + n)$ per cell, so one round costs $O(mn(m + n))$. A drop that swaps one tile with one gap at a time adds $O(m^2 n)$. This is correct, but it measures the same stretch once for every cell in it.

**Optimal approach:** The key insight is that each line splits into maximal runs, and one pass over the line finds all of them. The round then has three separate steps.

1. **Find:** Put `start` at the first cell of a run and move `end` right while the value stays the same. If the value is not 0 and `end - start >= 3`, the run is a match. Then set `start = end`. Use the same helper for rows and for columns.
2. **Mark:** Record the cells of each match in a boolean grid, and do not touch the board. A shared cell is simply marked twice.
3. **Clear and drop:** For each column, read from the bottom to the top and keep a `write` row that starts at the bottom. Copy each unmarked non-zero value to `write` and move `write` up by one. The cells above the last write are 0.

The order matters. If the row step cleared cells at once, the 7 at row 1 in Example 1 would vanish, and the column match of three 7s would shrink to two.

**Why it is optimal:**

- **Listing matches needs $\Omega(mn)$ reads:** Suppose $n \ge 3$, and cut each row into $\lfloor n/3 \rfloor$ separate blocks of three cells. Take a board with no match. If the algorithm leaves one block unread, we can fill that block with three equal values. The algorithm sees the same input but the answer now has a match, so it is wrong on one of the two boards. It must read at least one cell in each block, which gives $m \lfloor n/3 \rfloor \ge mn/5$ reads. If $n < 3$ and $m \ge 3$, use blocks in the columns. If both are below 3, the board has at most four cells.
- **One round needs all $mn$ cells:** Take a full board whose values are all different. The output equals the input, so an algorithm that skips a cell cannot know what to write there.
- One round costs $O(mn)$, so it matches these bounds up to a constant factor. I do not claim that the simple repeated version is optimal. Follow-up 3 improves it.

**Complexity:** Every cell enters one row run and one column run, and the drop reads it once.

| Function | Time | Extra space |
|---|---|---|
| `match_summary` | $O(mn)$ | $O(m)$ for one column, plus the output |
| `find_matches` | $O(mn + v \log v)$ for $v$ column matches | $O(m)$ for one column, plus the output |
| `crush_once` | $O(mn)$ | $O(mn)$ for the marks and the new board |
| `crush_until_stable` | $O((R + 1)mn)$ for $R$ rounds that clear | $O(mn)$ |
| `crush_until_stable_in_place` | $O((R + 1)mn)$ | $O(1)$ |

The `+ 1` is the last scan, which finds nothing.

**Variants:**

- **Matches with positions:** The run helper returns the start and the length, so only the output tuple changes. The column scan finds matches column by column, but the output is ordered by start row, so the code sorts the column group. A row-by-row scan that begins a walk only when the cell above differs avoids the sort.
- **Repeat until stable:** Loop over the same round and stop when it finds no match. The code tests for a match before it accepts the dropped board. A board with a floating tile and no match therefore stays as given. If the interviewer wants the first fall as well, return `after` instead of `current` and also continue while the two boards differ.
- **JSON and plain text:** These are thin wrappers. JSON has no tuples, so the pairs become two-element lists.

**Follow-ups:**

1. **No second board:** All tiles are positive, so the sign is a free mark. Set a matched cell to its negative value and compare with `abs` during both scans. The drop keeps only positive values. The code is in `crush_until_stable_in_place`. It relies on non-negative input, so it validates before the first write.
2. **Does it end:** Yes. Each round that continues removes at least three tiles and adds none, so $R \le \lfloor mn/3 \rfloor$. The simple loop is then $O((mn)^2)$ in the worst case by this bound. A single column can reach the bound on $R$. The column 1, 2, 3, 3, 3, 2, 2, 1, 1 clears one value per round and takes three rounds for nine cells. I have not checked whether wide boards reach it.
3. **Fewer full scans:** A new match must contain a cell that received a tile in the last fall. If no cell of a stretch received one, the same three tiles were already in line, and the last round would have cleared them. So keep a list of the cells that received a tile, and check only the stretches of three that contain one of them. That is at most six stretches per cell. Do not compare old and new values, because a cleared 7 can be replaced by another 7. The value is then unchanged, but the match is new. Also keep the height of each column, so the drop touches only the cells between its lowest cleared cell and its top. A tile moves down at most $m - 1$ times, so all falls together take $O(m \cdot mn)$ steps. The total is $O(m^2 n)$, however many rounds there are. I describe this version here, and the code file does not include it.
4. **Matches of `k` cells:** The constant 3 becomes a parameter. The cost stays $O(mn)$ because the run scan does not depend on `k`. Confirm that `k` is at least 1.
5. **Checking a swap:** Only the two swapped cells changed. Swap them, then for each one count equal neighbors to the left and right, and then up and down. Skip a swapped cell that is empty. The swap is valid when a count that includes the cell itself reaches three. Each walk can stop after two steps, so the check is $O(1)$ on a board that had no match before. Swap back if it fails.
6. **Refill with random tiles:** The bound in follow-up 2 no longer holds, because each round adds tiles. A run of rounds can go on for any length, so set a cap and decide what happens at the cap. In a multiplayer game, the server should own the random seed and the result, so that every client shows the same board.

**Pitfalls:** Each of the first seven points is a mistake that a first draft can make, and `solution.py` makes none of them. The last point is about time.

- The code clears cells while it still scans, and this breaks matches that share a cell.
- The code reports a run only when the value changes, and it forgets the run that ends at the border. The `start` and `end` form has no such special case.
- Zeros count as a match after the first round, and then the loop never ends.
- The code reports four equal tiles as two matches of three.
- The code mixes up the two output orders. Read the order back to the interviewer before you write the scan.
- The board is built with `[[0] * n] * m`, so all rows are the same list.
- The drop fills from the top, which reverses the order or leaves zeros at the bottom.
- The logic is simple but has many branches, and reports say that it takes longer than expected. The source's practice target is both parts in less than 20 minutes. In one report, a second problem shared the session.

**Source check:** Both source examples agree with the code. The practice cards showed their own solutions, and the behavior here matches them on floating tiles.

**How to say it in the interview:**

1. "Let me confirm the contract. Row matches come first, each full stretch is reported once, and part 2 plays a single round. Is that right?"
2. "I will write one helper that splits a line into runs. Rows and columns both use it, so the branch logic exists once."
3. "For part 2, I mark every matched cell before I change anything, because a cell can be in two matches."
4. "Then I compact each column from the bottom with a write index. That keeps the order and leaves the zeros on top."
5. "I will trace the 4 by 4 example, and then test a run at the border, a cross shape and a board with zeros."
6. "One round reads each cell a constant number of times, so it is $O(mn)$. For the repeated version I loop until a scan finds nothing, and each round removes at least three tiles, so it ends."
