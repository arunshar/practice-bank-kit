# g062: Rearrange houses in neighborhoods (solution)

**Clarifying questions:**

- Can rows have different lengths, and can a row be empty? (Assume yes to both.)
- Is any valid arrangement accepted, or does the interviewer want a specific one? (Assume any.)
- Should the function mutate the input or return a new list? (Assume it returns a new list.)
- What should come back on failure: the same object or an equal copy? (Assume an equal copy.)
- How large can the input be, and how many rows are there compared with the number of houses?

**Brute force:**

Try every way to send each house to a row, and keep the first assignment that fills every row with no duplicates. With $N$ houses and $R$ rows this costs up to $O(R^N)$ time. Backtracking with pruning helps in practice, but the worst case stays exponential.

**Optimal approach:**

Count how often each number appears. Number $v$ with count $c_v$ must land in $c_v$ different rows, and row $i$ must receive exactly $L_i$ numbers. This is the problem of building a bipartite graph with given degrees on both sides.

The greedy rule is simple. Take the numbers one at a time, and put each number into the $c_v$ rows that have the most free slots left. A max-heap keyed on free slots returns those rows in $O(\log R)$ each. If fewer than $c_v$ rows still have space, the answer is impossible, so return a copy of the input.

The key insight is that this rule works for any order of the numbers. So the code processes numbers in ascending order, and each row is already strictly increasing when the loop ends. No final sort is needed.

The record's hint says "most frequent first, then sort each row". That version is also correct. The ascending order version is just as correct and skips the sort.

**Why it is optimal:**

Correctness comes from the Gale–Ryser theorem. A valid arrangement exists if and only if, for every $k$, the $k$ largest counts sum to at most $\sum_i \min(L_i, k)$. The constructive proof shows that serving any one number from the rows with the largest remaining capacity keeps the leftover problem feasible whenever the original was feasible. So the greedy fails only on truly impossible inputs.

For running time, any algorithm must read all $N$ houses and write all $N$ outputs, so $\Omega(N)$ is a floor. The heap adds a $\log R$ factor, and sorting the distinct values adds $D \log D$. When $R$ is small, the cost is close to linear.

**Complexity:**

- Time: $O(R + N \log (R + 1) + D \log D)$, where $D$ is the number of distinct numbers. The $R$ term covers setting up the rows, including empty ones. When no row is empty, $R \le N$, so the other terms absorb it.
- Space: $O(N)$ for the output, plus $O(R + D)$ for the heap and the counter.

**Variants:**

- **Equal row lengths:** The Gale–Ryser sum becomes $R \cdot \min(L, k)$, and the test reduces to "max count is at most $R$". `is_feasible_equal_rows` implements this in $O(N)$.
- **Feasibility only:** `is_feasible` checks the Gale–Ryser inequalities directly. It sorts the counts in descending order and builds $\sum_i \min(L_i, k)$ step by step from a histogram of row lengths. The cost is $O(N + D \log D)$.
- **Non-strict order:** Duplicates are allowed, so any split works. `rearrange_non_strict` sorts all numbers and cuts them into the original lengths in $O(N \log N)$.
- **Fewest neighborhoods:** The answer is the largest frequency. Each copy of the most common number needs its own row, and that many rows are enough when copy $j$ of every number goes into row $j$. `min_neighborhoods` implements this in $O(N)$.

**Follow-ups:**

1. **Counts versus rows:** The per-number check misses capacity limits on long rows. In `[[1], [2], [1, 2, 3, 3]]` every number appears twice across 3 rows, yet the row of length 4 needs 4 distinct numbers and only 3 exist. The full condition is Gale–Ryser, and the record's hint that "count greater than rows" is the failure test is incomplete. Example 4 in `question.md` covers this case.
2. **Proof of the greedy:** Suppose a valid arrangement exists, and the greedy puts $v$ in row $a$ while the valid one puts $v$ in row $b$ instead, where $a$ has at least as many free slots as $b$. Look only at the numbers that are still unplaced. In the valid arrangement, row $a$ receives $f_a$ of them without $v$, and row $b$ receives $f_b$ of them including $v$, where $f$ counts free slots. Since $f_a \ge f_b > f_b - 1$, row $a$ holds some later number $w$ that row $b$ lacks. Swap $v$ and $w$ between rows $a$ and $b$. The result stays valid and agrees with the greedy on one more placement. Repeating this exchange argument shows the greedy choice is always safe.
3. **Skipping the final sort:** Process numbers in ascending order, as the reference code does. Each row receives its numbers in increasing order, so it is sorted by construction.
4. **Keeping houses in place:** This becomes a minimum-cost flow problem. Build source to number (capacity $c_v$), number to row (capacity 1, cost 0 if that number started in that row and cost 1 otherwise), and row to sink (capacity $L_i$). A min-cost max-flow gives the arrangement with the fewest moves. The cost is polynomial but much higher than the greedy, so mention it and do not code it in a phone screen unless asked.
5. **Huge input with few rows:** The heap has at most $R$ entries, so each operation costs $O(\log R)$. A feasible input repeats each number at most $R$ times, so $D \ge N/R$. With few rows, $D$ is therefore a large share of $N$, and the $O(D \log D)$ sort of the distinct values dominates. The counter needs $O(D)$ memory. If $D$ is too large for memory, sort the numbers externally and stream them in ascending order into the same greedy, because the greedy only needs one number's count at a time.

**Pitfalls:**

- Checking only "count is at most the number of rows" accepts infeasible inputs such as Example 4.
- Pushing a row back into the heap during the same number's pops lets one row receive the same number twice. Pop all $c_v$ rows first, then push the survivors back.
- Pushing rows with zero free slots back into the heap inflates the "rows with space" count and hides the impossible case.
- Mutating the input before you know the answer is feasible breaks the "return unchanged" rule. Build the result in a new list.
- Empty rows and an empty outer list must not crash the heap code.
- Rows must be strictly increasing, so a non-decreasing check in your own tests would miss duplicate bugs.

**How to say it in the interview:**

1. "Each number must go into as many distinct rows as its count, and each row must take exactly its length. That is a bipartite degree problem."
2. "A per-number check is not enough. A long row can need more distinct numbers than exist, so I will let the construction itself detect failure."
3. "For each number, I take the rows with the most free slots from a max-heap and place one copy in each. If too few rows have space, I return the input."
4. "This greedy is safe by an exchange argument, which is the constructive Gale–Ryser proof. I process numbers in ascending order, so every row comes out sorted."
5. "The cost is $O(N \log R + D \log D)$ time and $O(N)$ space."
6. "I will test a number whose count equals the row count, one whose count is one more, empty rows, and the long-row case."
