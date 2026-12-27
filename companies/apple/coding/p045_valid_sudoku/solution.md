# p045: Solution

**Clarifying questions:**

- Which character marks an empty cell, and are the cells strings or integers? The source stresses this point. I use `'.'` and one-character strings.
- Is the board guaranteed to be 9 by 9 with clean cells? If not, should I raise an error or return `False`?
- Do you want to know only whether the current digits are legal? A legal board can still have no solution.

**Brute force:** Compare every pair of filled cells. Two cells clash when they hold the same digit and share a row, a column or a box. A board of side $n$ has $n^2$ cells, so this takes $O(n^4)$ time and $O(1)$ extra space. A 9 by 9 board needs at most $81 \cdot 80 / 2 = 3240$ comparisons, so it works, but it repeats a lot of work.

**Optimal approach:** Scan the cells once and remember which digits each row, column and box has already shown. Keep nine sets for the rows, nine for the columns and nine for the boxes. For a filled cell $(r, c)$, look the digit up in its three sets. If any of them has it, return `False`. Otherwise add the digit to all three.

The key insight is that a cell only needs to know which digits came earlier in its three units. It does not need to know where they are. The one formula to get right is the box number, $\lfloor r/3 \rfloor \cdot 3 + \lfloor c/3 \rfloor$. The first term picks the band of three rows, and the second picks the box inside that band.

The scan is correct in both directions. If it returns `False`, the digit was already in a shared unit, so a rule is broken. If a rule is broken, some unit holds a digit twice. The scan finds the earlier copy in that unit's set when it reaches the later copy, unless it has already returned `False`.

`solution.py` checks the shape and the characters in a separate pass first. A bad cell then raises an error even when a repeated digit comes before it. If the input is guaranteed clean, drop that pass.

**Why it is optimal:** Any correct algorithm must read all $n^2$ cells in the worst case, for $n \ge 2$. Give it a complete legal board, and suppose that it skips one cell. Change that cell to any other digit. The row was complete, so it now holds that digit twice and the board is illegal. The algorithm sees the same input as before, so it gives the same answer, and one of the two answers is wrong. One scan with constant expected work per cell matches this bound.

**Complexity:** For side $n$, the time is $O(n^2)$ expected with hash sets, and the space is $O(n^2)$, because $3n$ sets hold up to $n$ digits each. For a fixed 9 by 9 board both are constant: 81 cells and at most 243 stored digits. Say both forms, because an interviewer may want either one.

**Variants:**

1. **Show the clashes:** `find_conflicts` cannot stop at the first repeat, and it must also report the earlier copy. It groups the cells by unit and digit. Every group with two or more cells is a clash, and a set of cells removes the overlap between groups. The time is $O(n^2)$ plus the sort of the clashing cells.
2. **Other board sizes:** The side is $n = \text{box\_rows} \cdot \text{box\_cols}$. One band of rows holds $n / \text{box\_cols} = \text{box\_rows}$ boxes. The box number is therefore $\lfloor r/\text{box\_rows} \rfloor \cdot \text{box\_rows} + \lfloor c/\text{box\_cols} \rfloor$. A multiplier of `box_cols` is the common mistake, and square boxes hide it. This version uses one integer per unit as a bit mask.
3. **Check each move:** `LiveBoard` keeps the 27 sets between calls, so `place` and `clear` take $O(1)$ expected time. A move that would break a rule is refused, so each digit appears at most once per unit. That is why `clear` can simply remove it. If the game must allow illegal digits and mark them, sets are not enough, and each unit needs a count per digit.

**Follow-ups:**

1. **Less memory:** Replace each set with one integer and let bit $v$ mean that the value $v$ was seen. The test is `mask & (1 << v)`. A 9 by 9 board needs 27 small integers, and in C they fit in 27 `uint16_t` values, which is 54 bytes. The time bound stays the same. `is_valid_general_board` works this way.
2. **Can the board be completed:** This is a different and harder problem. I would first run this check. Then I would use backtracking: pick the empty cell with the fewest legal digits, try each one, and undo it on failure. `LiveBoard` already supplies the place and undo steps. Deciding this for general $n$ is a known NP-complete problem, but 9 by 9 puzzles are usually quick with that cell order.
3. **A large board, one row at a time:** The current row needs one mask, and it resets after each row. The boxes need masks for the current band only, and they reset every `box_rows` rows. The columns need $n$ masks for the whole run. Memory falls from $3n^2$ bits to $n^2 + (\text{box\_rows} + 1) \cdot n$ bits. The column masks still dominate.
4. **First tests:** I would start with a repeat that only the row rule catches, then one for the column and one for the box. The box case must use different rows and columns, such as $(3,3)$ and $(5,5)$. Then I would add a legal board with the same digit in all nine boxes, an empty board and a full board. Bad characters come last.
5. **Threads:** I would not use them here. The work is 81 cells, so starting a thread costs more than the scan. For many boards, I would give each worker a batch of whole boards, because the boards do not depend on each other.

**Pitfalls:**

- Treating `'.'` as a digit makes almost every board look illegal.
- `cell in "123456789"` is a substring test, so it accepts `''` and `'12'`. `str.isdigit` accepts characters such as `'²'`. A set of the nine allowed characters avoids both problems.
- `[set()] * 9` creates nine references to one set. Use a list comprehension.
- The box number needs integer division, and only the row part is multiplied by 3.
- Checking three sums or three products does not prove that digits are distinct, and it fails on boards with empty cells.
- Do not claim that a `True` answer means the puzzle has a solution. Example 5 is legal and cannot be finished.

**How to say it in the interview:**

1. "I will confirm the format first. An empty cell is a dot, and I only judge the digits that are there now."
2. "Comparing all pairs works, but I can do it in one scan if I remember what each row, column and box has seen."
3. "For each digit I check three sets. If it is in any of them I return false, and otherwise I add it to all three."
4. "The box number is the row divided by 3, times 3, plus the column divided by 3. Cell (4, 7) gives 1 times 3 plus 2, so box 5."
5. "That is linear in the number of cells, and I must read every cell of a full legal board. For a fixed 9 by 9 board it is constant."
6. "Now I will run a row repeat, a column repeat, a box-only repeat and a legal board with the same digit in different boxes."
