# f040 solution: N-Queens

**Clarifying questions:**

- Do you want all boards, one board or only the count? The source does not say, and I start with all boards.
- What is the output format? I return each board as a list of strings with `Q` and `.`.
- Do mirror images and rotations count as different boards? I assume that they do.
- Does the order of the boards matter? I assume that any order is fine, and mine tries smaller columns first.
- How large can `n` be? The standard limit is 9, so a pruned search is enough.
- Can `n` be 0? I raise `ValueError` for anything below 1.

**Brute force:** Choose any $n$ of the $n^2$ cells and test every pair. This gives $\binom{n^2}{n}$ sets with $O(n^2)$ work each. For $n = 8$ that is 4,426,165,368 sets.

A better brute force uses one fact. No two queens can share a row, so each of the $n$ rows holds exactly one queen. The same is true for columns. A placement is therefore a permutation of the columns, and there are $n!$ of them. Testing each one takes $O(n^2)$ time, so the total is $O(n^2 \cdot n!)$.

**Optimal approach:** Use backtracking. Fill the board one row at a time, and skip a cell as soon as an earlier queen attacks it.

The key insight is that the search does not need to look at the board. Rows are safe because each one gets a single queen. Three sets then answer whether a cell is attacked, in expected constant time:

- `used_columns` holds the columns that already have a queen.
- `used_sums` holds `row + column`, which is the same for all cells of a "/" diagonal.
- `used_differences` holds `row - column`, which is the same for all cells of a "\\" diagonal.

The search runs these steps for each row:

1. If `row == n`, every row has a queen. Turn the stored columns into strings and report the board.
2. Otherwise, try each column from left to right and skip it when one of the three sets contains its number.
3. Record the queen in the column list and in the three sets.
4. Continue with the next row.
5. Remove the queen from all four places, and try the next column.

This is the path to the first board for $n = 4$:

| Step | Row | What happens |
|---|---|---|
| 1 | 0 | The queen goes to column 0. This choice leads to no board, so the search removes it. |
| 2 | 0 | The queen goes to column 1. |
| 3 | 1 | Columns 0, 1 and 2 are attacked, so the queen goes to column 3. |
| 4 | 2 | Column 0 is free, so the queen goes there. |
| 5 | 3 | Columns 0 and 1 are attacked, so the queen goes to column 2. The board is complete. |

**Why it is optimal:** The result is correct, and the output size gives a lower bound. I do not claim that the search meets that bound.

- **Every valid board is found once:** A valid board has exactly one queen in each row, so it matches exactly one sequence of columns. No queen of that sequence is attacked by an earlier one, so the search never skips it.
- **Nothing invalid is reported:** A queen goes only to a cell that no earlier queen attacks, and every pair of queens has an earlier one.
- **Lower bound:** Let $Q(n)$ be the number of boards. Any method must write $n^2$ characters per board, so it needs $\Omega(n^2 \cdot Q(n))$ time to write them all.
- **What stays open:** The search also visits partial boards that lead nowhere. The table below shows how many. I know of no method that is proven to avoid them.

**Complexity:** Let $T(n)$ be the number of partial boards that the search visits, including the empty one.

- **Time:** Each partial board tests $n$ columns, and each full board costs $n^2$ characters. The total is $O(n \cdot T(n) + n^2 \cdot Q(n))$.
- **Bound on the search:** A partial board with $r$ queens uses $r$ different columns, so there are at most $n!/(n-r)!$ of them. The sum over all $r$ is below $e \cdot n!$, so $T(n)$ is $O(n!)$. This is the bound that people usually quote, and it is loose.
- **Space:** The recursion is $n + 1$ calls deep, and the list and sets hold at most $n$ entries each. The working space is $O(n)$, and the output adds $\Theta(n^2 \cdot Q(n))$.

I measured these numbers with a small counting script that visits the same partial boards:

| $n$ | Boards | Partial boards visited | $n!$ |
|---|---|---|---|
| 4 | 2 | 17 | 24 |
| 6 | 4 | 153 | 720 |
| 8 | 92 | 2,057 | 40,320 |
| 9 | 352 | 8,394 | 362,880 |
| 12 | 14,200 | 856,189 | 479,001,600 |

**Variants:** The source shows no variant. These three are mine.

- **One board:** The search is a Python generator, so `next(_boards(n), None)` stops at the first board. It returns `None` for $n = 2$ and $n = 3$. In a language without generators, let the recursive function return true when it finds a board, and stop every caller on true.
- **Count only:** No board is needed, so three integers can replace the three sets. Bit $c$ of each mask stands for column $c$ of the current row. When the search moves down one row, a "/" attack moves to column $c - 1$, which is a right shift. A "\\" attack moves to column $c + 1$, which is a left shift. The free columns are `full & ~(columns | down_left | down_right)`, and `free & -free` picks the lowest one.
- **Blocked cells:** Build one mask per row for the blocked cells and add it to the attacked columns of that row. Queens still attack across a blocked cell, so nothing else changes.

**Follow-ups:** The source shows no follow-up, so I wrote these questions and answers.

1. **Boards one at a time:** I expose the generator. It keeps only $O(n)$ working memory plus the current board, and the caller can stop at any time.
2. **A cheaper row test:** Bit masks combine all three rules for the whole row in a few operations, so the search never tests an attacked column. The masks are passed by value, so there is nothing to undo. The sets are fine for $n \le 9$, and they are easier to explain.
3. **Mirror symmetry:** A board whose first queen is in the left half has a mirror image whose first queen is in the right half. I search only the left half of row 0 and add the mirror of each board. For odd $n$, I search the middle column of row 0 once and do not mirror it. This saves about half of the search.
4. **Boards that differ only by symmetry:** A board has four rotations, and each one has a mirror image. I compute all eight images of a board and keep it only if it is the smallest of the eight. Dividing the total by 8 is wrong, because some boards map to themselves under a rotation. For $n = 4$, the two boards form one class.
5. **Count for $n$ near 16:** I use the masks and the mirror trick, and I move the inner loop to C++ or Rust. Then I split the work by the queens of the first two rows. These subtrees are independent, so a pool of workers can count them and add the results. Subtree sizes differ, so I create many more tasks than workers.
6. **One board for a very large $n$:** Backtracking is the wrong tool. A board exists for $n = 1$ and for every $n \ge 4$, and explicit formulas for one are known. I could also start from a random permutation and swap columns to reduce the number of conflicts. That local search often works well in practice, but it can get stuck and then needs a restart.
7. **Testing:** I check the exact boards for $n = 4$, the empty results for 2 and 3, and the known count of 92 for 8. I also write a small checker that compares every pair of queens on each board. For small `n`, I compare the result with a brute force over all permutations.

**Pitfalls:**

- Undoing only part of a choice leaves an old queen in one set, and valid boards then go missing. Every add needs a matching remove.
- Storing the column list without a copy makes all results change together. This code avoids it because it builds new strings at the end.
- `row - column` can be negative. A set accepts it, but an array needs an offset of $n - 1$. A negative index in a Python list reads from the end without an error.
- Checking only neighboring diagonal cells misses queens that are farther away.
- In the mask version, shifting only the new bit forgets the queens that are two or more rows above.
- The result for no solution is an empty list `[]`. It is not `[[]]`, which would mean one empty board.
- A blocked cell with a negative row would also index from the end, so the code checks the range first.

**How to say it in the interview:**

1. "I want to confirm the output. Do you need all boards, one board or only the count? I will assume all boards, with mirror images counted separately."
2. "Each row must hold exactly one queen, so I fill the board row by row. That already reduces the problem to permutations of the columns."
3. "A cell is safe if its column, its `row + column` and its `row - column` are all unused. I keep three sets, so each test takes constant time."
4. "I place a queen, go one row deeper, and then undo the choice. When all rows are filled, I build the strings."
5. "The search visits at most on the order of n factorial partial boards, and far fewer in practice. The working space is linear in `n`, apart from the output."
6. "I will trace `n = 4` and expect two boards, then run 1, 2 and 3 as edge cases. If you need only the count, I can switch to bit masks."
