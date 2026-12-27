# a093: Solution

The source shows no examples, limits or reversal cost, so those are choices of this bank. No source example exists to check. The source treats the reversal as discussion only, and the code for it here is extra practice. For the base problem, it expects the standard $dp[i][j]$ table and a walk through its three transitions.

**Clarifying questions:**

- Does every operation cost 1?
- Can either word be empty, and how long can the words be?
- Is the comparison case-sensitive?
- Do you want only the number, or also the edits?
- For the follow-up, does the reversal cost one step, is it optional, and may it happen between edits?

**Brute force:** Compare the last letters of the two words. If they are equal, drop both. If they differ, try replace, delete and insert, and recurse on the shorter prefixes. Each call can make three more calls, and the depth is at most $m + n$, so the time is at most about $O(3^{m+n})$. The recursion solves the same pair of prefixes many times.

**Optimal approach:** The key insight is that a subproblem depends only on how much of each word is left. There are only $(m+1)(n+1)$ pairs of prefixes, so we solve each pair once and store it.

Let $dp[i][j]$ be the distance from the first $i$ letters of `word1` to the first $j$ letters of `word2`.

- The first column is $dp[i][0] = i$, because we delete all $i$ letters.
- The first row is $dp[0][j] = j$, because we insert all $j$ letters.
- If the last letters are equal, $dp[i][j] = dp[i-1][j-1]$.
- Otherwise, $dp[i][j] = 1 + \min(dp[i-1][j-1],\ dp[i-1][j],\ dp[i][j-1])$. The three terms are replace, delete and insert, in that order.

We fill the table row by row, and the answer is $dp[m][n]$. This is the table for `horse` and `ros`:

| | "" | r | o | s |
|---|---|---|---|---|
| "" | 0 | 1 | 2 | 3 |
| h | 1 | 1 | 2 | 3 |
| o | 2 | 2 | 1 | 2 |
| r | 3 | 2 | 2 | 2 |
| s | 4 | 3 | 3 | 2 |
| e | 5 | 4 | 4 | 3 |

**Why it is optimal:** There are two separate claims here.

1. **Minimum value:** The number is the minimum. A shortest plan never needs to touch the same letter twice, because two edits on one letter can be merged into one edit or none. So a plan is an alignment of the two words that keeps their order. The last column of the alignment replaces or keeps a pair, deletes a letter, or inserts a letter. The recurrence tries all of these, and the rest of the alignment must be optimal for its own prefixes. When the last letters are equal, keeping them is safe. One more letter in a prefix changes a distance by at most 1, so $dp[i-1][j-1] \le dp[i-1][j] + 1$, and the same holds for $dp[i][j-1] + 1$.
2. **Running time:** The time is close to the best known. Backurs and Indyk (2015) showed that an $O(n^{2-\varepsilon})$ algorithm for any fixed $\varepsilon > 0$ would break the Strong Exponential Time Hypothesis. This is a conditional result. It is not a proof that no faster algorithm exists. Known speedups for the general case save only logarithmic factors.

**Complexity:** Let $m$ and $n$ be the two lengths.

| Function | Time | Extra memory |
|---|---|---|
| `edit_distance` | $O(mn)$ | $O(mn)$ |
| `edit_distance_small_memory` | $O(mn)$ | $O(\min(m, n))$ |
| `edit_distance_with_reversal` | $O(mn)$, at most two runs | $O(m + n)$, because it stores the reversed word |
| `edit_script` | $O(mn)$ | $O(mn)$ |
| `edit_distance_with_rotation` | $O(m^2 n)$ | $O(m + n)$ |
| `edit_distance_with_swap` | $O(m^3 n)$ | $O(m + n)$ |

**Variants:**

- **Small memory:** Each row needs only the row above it, so two rows are enough. Put the shorter word on the columns. This is safe because the distance is symmetric: an insert in one direction is a delete in the other direction.
- **Show the edits:** Build the full table and walk back from $dp[m][n]$. At each cell, take a step that explains its value. The walk edits the word from right to left, so the letters on the left have not moved and index $i$ is still correct. Two rows are not enough for this walk. Hirschberg's divide-and-conquer method recovers the edits in $O(mn)$ time and linear memory.
- **One rotation:** A rotation can be moved in front of every edit, so we try each of the $m$ start words and add the rotation cost. Think of the word as a circle with a cut point. Editing the circle and then choosing the cut gives the same words as choosing the cut first and then editing. The time is $O(m \cdot mn)$. Maes (1990) gave a faster $O(mn \log m)$ method for this cyclic distance, which is not coded here.
- **One swap:** We try each pair of positions with different letters, then run the table. There are $O(m^2)$ pairs, so the time is $O(m^3 n)$. It suits only short words. The swap is fixed as the first step. The argument that moves a reversal to the front does not carry over directly, because a later swap could involve an inserted letter.
- **Swap of neighbors, any number of times:** This is a local operation, so it does change the recurrence. When the last two letters of both prefixes are crosswise equal, add the candidate $dp[i-2][j-2] + 1$. That version is called optimal string alignment, and it never edits a swapped pair again. The full Damerau-Levenshtein distance drops that limit and needs more bookkeeping. Neither is coded here.

**Follow-ups:**

1. **One reversal:** Write $D(a, b)$ for the plain distance, $a^R$ for the reversed word and $c$ for the reversal cost. The answer is

   $$\min\big(D(a, b),\ c + D(a^R, b)\big).$$

   The source page accepts this line of reasoning. The recurrence does not change. We run it a second time on the reversed word and take the smaller total. The state view gives the same result: add a flag $r \in \{0, 1\}$ for "reversed or not". The two layers never mix, because the flag chooses which word the prefix index reads. For `abcde` to `edxba`, the plain distance is 5. The reversed word `edcba` needs one replace, so the total is $1 + 1 = 2$.

   The code skips the second run when $c + |m - n| \ge D(a, b)$. Every plan needs at least $|m - n|$ edits, because one edit changes the length by at most 1 and a reversal does not change it.

2. **Timing of the reversal:** Neither change affects the answer. Suppose an edit happens just before the reversal, on a word of length $L$. A replace or delete at index $p$ followed by a reversal gives the same word as a reversal followed by the same edit at index $L - 1 - p$. An insert in front of index $p$ becomes an insert in front of index $L - p$. So we can move the reversal in front of every earlier edit, one edit at a time, with no change in cost. With several reversals, we move all of them to the front, where each pair cancels. Only zero or one reversal is then useful, because the cost is not negative. The tests check both claims with a search over real strings.

3. **Different costs:** Replace each "+1" with the cost of that operation, and scale the first row and column by the insert and delete costs. Three details change. A replace that costs more than a delete plus an insert is never needed, and the minimum handles that case. The swap in the small-memory version must also swap the insert and delete costs. The early stop must use the cheaper cost for the length gap. Costs that depend on the letter need more care, because a chain of cheap replaces may beat one direct replace. This part is not coded here.

4. **Reversing one part:** Pick a part $a[i_1..i_2)$ to reverse and the part $b[j_1..j_2)$ that it becomes. The cost is the prefix distance, plus $c$, plus $D(a[i_1..i_2)^R, b[j_1..j_2))$, plus the suffix distance. For a fixed $i_2$ and $j_1$, one table that reads $a$ leftward from $i_2$ and $b$ rightward from $j_1$ covers all $i_1$ and $j_2$. There are $O(mn)$ such pairs and each table costs $O(mn)$, so this direct method takes $O(m^2 n^2)$ time. It suits only short words. This part is not coded here.

5. **A small limit:** A cell with $|i - j| > k$ has a distance above $k$, so only a band of $2k + 1$ diagonals matters. The time falls to $O(k \cdot \min(m, n))$ after a first check that $|m - n| \le k$. We can stop early when every value in a row of the band is above $k$. For the reversal follow-up, run the band on $a^R$ with the limit $k - c$. This part is not coded here.

**A pattern for new whole-string operations:** The source advises practicing this out loud. Ask first whether the operation can be moved in front of all edits without changing the cost. If it can, the recurrence stays the same, and the answer is the minimum over the plain run and one run for each possible new start word, plus the operation's cost. A reversal gives 1 new start word, a rotation gives $m - 1$, and a swap of two positions gives at most $m(m-1)/2$. If the operation cannot be moved, say so and add state for it.

**Pitfalls:**

- The table needs $m + 1$ rows and $n + 1$ columns. The letter for row $i$ is `word1[i - 1]`.
- The first row and column must hold $0, 1, 2, \dots$. Zeros there solve a different problem.
- Do not add 1 when the last letters are equal.
- Do not try to read the reversed answer from the first table. The table for $a$ holds prefixes of $a$, and the prefixes of $a^R$ are reversed suffixes of $a$.
- Do not replace the plain answer with the reversed one. Take the minimum of both, and add the cost of the reversal.
- `[[0] * cols] * rows` in Python makes every row the same list.
- A memoized recursion can go as deep as $m + n$ calls. Python's default limit is 1000, so two words of 500 letters can already fail. The code here uses loops.
- A rotation or swap changes which start word you use. It is not a fourth case inside a cell.
- Reversing a Python string works on code points. A letter that is stored with a separate accent mark would be split from its accent.

**How to say it in the interview:**

1. "I will confirm that every operation costs 1, that empty words are allowed, and that you want only the number."
2. "I look at the last letters. If they match, I keep them. If not, I try replace, delete and insert, and each choice leaves a smaller pair of prefixes."
3. "There are only $(m+1)(n+1)$ pairs, so I fill a table. The first row and column are the all-insert and all-delete cases."
4. Write the code, then trace `horse` to `ros` by hand and point at the 3 in the last cell.
5. "This takes $O(mn)$ time and memory. I can reduce the memory to two rows if you do not need the edits."
6. "For one reversal, I first show that it can move to the start, because earlier edits can be mirrored. So I run the same table on the reversed word, add the reversal cost, and take the minimum with the plain answer."
