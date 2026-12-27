# b095 solution: N-Queens II, count the placements

**Clarifying questions:**

- Do you want only the count, or the boards as well? The title of the problem asks for the count.
- Do mirror images and rotations count as different placements? I assume that they do.
- How large can `n` be? The standard limit is 9, so a pruned search is enough.
- Can `n` be 0? I raise `ValueError` for anything below 1.

**Brute force:** Choose any $n$ of the $n^2$ cells and test every pair. This gives $\binom{n^2}{n}$ sets with $O(n^2)$ work each. For $n = 8$ that is 4,426,165,368 sets.

A better brute force uses one fact. No two of the $n$ queens can share a row, so each of the $n$ rows holds exactly one queen. The same is true for columns. A placement is therefore a permutation of the columns, and there are $n!$ of them. Testing each one takes $O(n^2)$ time, so the total is $O(n^2 \cdot n!)$.

**Optimal approach:** Fill the board one row at a time and drop a partial board as soon as a new queen would be attacked.

The key insight is that the search does not need the board. For the next row, it needs only the columns that are under attack. Three sets give that answer:

- `columns` holds the used columns.
- `row + column` is the same for all cells of a "/" diagonal, so one number names each such diagonal.
- `row - column` is the same for all cells of a "\\" diagonal.

Three integers can hold the same facts as bit masks for the current row. Bit $c$ stands for column $c$. When the search moves down one row, a "/" attack moves to column $c - 1$ and a "\\" attack moves to column $c + 1$. The mask for "/" diagonals (`down_left`) therefore shifts right by one bit, and the mask for "\\" diagonals (`down_right`) shifts left by one bit. The binary form puts column 0 at the right end, so each shift looks reversed next to a drawn board.

1. Compute `free = full & ~(columns | down_left | down_right)`, where `full` has $n$ one bits.
2. Take the lowest free column with `bit = free & -free`, and remove it from `free`.
3. Put a queen there, shift the two diagonal masks, and continue with the next row.
4. Return 1 when `columns == full`, because $n$ used columns mean that all $n$ rows are filled.

This is one path for $n = 4$. The masks are written with column 3 on the left and column 0 on the right:

| Row | `columns` | `down_left` | `down_right` | `free` | Queen placed in |
|---|---|---|---|---|---|
| 0 | 0000 | 0000 | 0000 | 1111 | column 1 |
| 1 | 0010 | 0001 | 0100 | 1000 | column 3 |
| 2 | 1010 | 0100 | 1000 | 0001 | column 0 |
| 3 | 1011 | 0010 | 0010 | 0100 | column 2 |

After row 3, `columns` is 1111, so this path adds 1 to the count.

**Why it is optimal:** The count is correct, and I can justify the pruning. I do not claim a proven lower bound for the counting problem.

- **Every valid placement is counted once:** A valid placement has exactly one queen in each row, so it matches exactly one sequence of columns. Each queen of that sequence is free when its row is reached, because no earlier queen attacks it. The search therefore follows that sequence and counts it once.
- **Nothing invalid is counted:** A queen is placed only on a cell that no earlier queen attacks, and every pair of queens has an earlier one.
- **The work per partial board is small:** The search visits only partial boards without attacks. Finding each next free column takes a constant number of mask operations, and no time goes to attacked columns.
- **What stays open:** I know of no simple closed formula for this count. A method that visits each solution separately needs at least as many steps as there are solutions.

**Complexity:** Let $T(n)$ be the number of partial boards that the search visits, including the empty one.

- **Time:** The search takes $O(T(n))$ mask operations. A partial board with $r$ queens uses $r$ different columns, so there are at most $n!/(n-r)!$ of them. The sum over all $r$ is below $e \cdot n!$, so the time is $O(n!)$ when a mask fits in one machine word. This bound is loose, as the table shows.
- **Space:** The recursion is $n + 1$ calls deep and each call holds a few integers, so the space is $O(n)$.

I measured these numbers with the code of this folder:

| $n$ | Placements | Partial boards visited | $n!$ |
|---|---|---|---|
| 4 | 2 | 17 | 24 |
| 6 | 4 | 153 | 720 |
| 8 | 92 | 2,057 | 40,320 |
| 9 | 352 | 8,394 | 362,880 |
| 12 | 14,200 | 856,189 | 479,001,600 |

**Variants:** The source shows no variant. These four are mine.

- **Mirror symmetry:** Reflect the board from left to right. A placement whose first queen is in the left half becomes one whose first queen is in the right half. This pairs the two groups one to one, so I count the left half and double it. For odd $n$, I search the middle column of row 0 once and do not double it.
- **No recursion:** Each stack entry holds the three masks. The loop pops an entry, counts it if it is complete, and pushes one entry per free column. Each of the $n$ levels leaves at most $n$ entries waiting, so the stack holds $O(n^2)$ entries.
- **Return the placements:** I use three Python sets here because the code is easier to explain. The search adds a queen, goes one row deeper, and then removes the queen from the list and from all three sets. A finished list must be copied. This version tests all $n$ columns in each row.
- **Blocked cells:** Build one mask per row for the blocked cells and add it to the forbidden columns of that row. The row number is now part of the state. The mirror trick no longer works, because the mirror of a legal board can use a blocked cell.

**Follow-ups:** The source shows no follow-up, so I wrote these questions and answers.

1. **Why bit masks:** One operation combines all three rules for the whole row, so the search never tests an attacked column. The masks are passed by value, so there is nothing to undo after a call. Sets or boolean arrays are fine for $n \le 9$, and I would start with them if I felt unsure about the shifts.
2. **Returning the boards:** I store the column of each row and build the text rows at the end. If $Q(n)$ is the number of placements, the column lists need $\Theta(n \cdot Q(n))$ memory and the full text boards need $\Theta(n^2 \cdot Q(n))$. A generator avoids holding them all at once.
3. **Symmetry:** The mirror cuts the search roughly in half. For odd $n > 1$, the middle column of row 0 can be halved too. The queen in row 1 cannot stand in the middle column then, so I count its left half and double.
4. **All eight symmetries:** A board has four rotations, each with a mirror image. To count classes, I could generate every placement, compute its eight images, and keep it only if it is the smallest of the eight in lexicographic order. A board that maps to itself under some rotation has fewer than eight different images, so dividing the total by 8 is wrong. For $n = 4$, the two placements form a single class.
5. **Larger $n$:** I keep the bit masks and the mirror trick, and I move the inner loop to C++ or Rust. Then I split the work by the first two rows. The subtrees are independent, so a pool of workers can count them and add the results. Subtree sizes differ, so I create many more tasks than workers. A cache keyed by the three masks helps little for small boards. For $n = 12$, I measured 709,044 different states among 856,189 visited ones.
6. **One placement for a very large $n$:** Counting is the wrong tool. A placement exists for $n = 1$ and for every $n \ge 4$, and explicit formulas for one are known. I could also start from a random permutation and swap columns to reduce the number of conflicts. That local search often works well in practice, but it needs restarts because it can get stuck.
7. **Storing the nine answers:** A table is a fair production choice for a fixed limit of 9, and a lookup takes constant time. I would mention it and still write the search, because the search is what the interviewer wants to see. The search can also generate and check the table.

**Pitfalls:**

- Shifting both diagonal masks the same way breaks one of the diagonals. Trace $n = 4$ by hand to check.
- Exchanging the two shift directions in every place still gives the right count, because the code treats the two masks alike. The mask names are then wrong, so a passing test does not prove that the explanation is right.
- Shifting only the new bit, and not the whole mask, forgets the queens that are two or more rows above.
- Forgetting `& full` in the left shift does not change the count in Python, because step 1 masks again. The integers grow without need, and in a language with fixed-width integers a shift past the top bit can be a problem.
- Python gives `~x` a negative value. The `& full` turns it back into a mask of $n$ bits.
- Doubling the middle column for odd $n$ gives 2 for $n = 1$.
- Appending `chosen` without a copy leaves every stored placement empty at the end.
- `row - column` can be negative. An array version needs an offset of $n - 1$, because a negative index in a Python list reads from the end without an error.
- A blocked cell with a negative row would also index from the end, so the code checks the range first.
- The recursion is only $n + 1$ calls deep. Python's default limit of 1000 matters only for $n$ near 1000, and a full count would not finish for such a board.

**How to say it in the interview:**

1. "I want to confirm that you need only the count, that mirror images count separately, and that `n` is small, around 9."
2. "Each row must hold exactly one queen, so I fill the board row by row. That already reduces the problem to permutations of the columns."
3. "A new queen is safe if its column, its `row + column` and its `row - column` are all unused. I drop a partial board as soon as no column is free."
4. "I can keep the three sets as bit masks. When I move down a row, one diagonal mask shifts left and the other shifts right."
5. "The time is at most on the order of n factorial and the real search is much smaller. The extra space is linear in `n`."
6. "I will trace `n = 4` and expect 2, and I will check 1, 2 and 3 as edge cases. If you want more speed, I can halve the first row by symmetry and split the rest across workers."
