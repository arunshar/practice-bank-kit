# c001: Solution

**Clarifying questions:**

- May I use fewer than `k` changes? Yes, `k` is only a limit.
- Can the wage or the bonus be zero or negative? They can be zero, but they are not negative.
- Does the first day ever pay a bonus? No, because no day comes before it.
- Can the schedule have no workdays at all? Yes, and that case needs its own rule.
- How large are `n` and `k`? Both can reach 200,000, so $O(nk)$ is too slow.

**Brute force:** Try every set of at most $k$ days off, and compute the pay of each result. With $z$ days off this costs $O(n \sum_{j \le k} \binom{z}{j})$, which is $O(n 2^z)$ when $k = z$.

A dynamic program is a better first step, and one report used it. It stores the best pay for each number of changes used and for whether the last day was worked. It takes $O(nk)$ time and $O(k)$ space. At the limits, $nk$ is $4 \cdot 10^{10}$, so it does not pass.

**Optimal approach:** Count work blocks. A block is a longest run of workdays in a row. Every workday pays the bonus except the first day of its block. With $W$ workdays in $B$ blocks, the pay is

$$W \cdot wage + (W - B) \cdot bonus.$$

So we want many workdays and few blocks. Both goals can be met at once.

1. Let `ones` be the number of workdays now, and let $m = \min(k, n - ones)$. Use all $m$ changes, so $W = ones + m$.
2. A gap is a run of days off with a workday on both sides. Two blocks join only when the gap between them is filled completely, and that costs the gap's length.
3. Sort the gap lengths and fill the shortest ones while the budget allows. Each filled gap lowers $B$ by 1.
4. Spend any leftover changes next to an existing block. They make that block longer and add no new block.
5. When the schedule has no workday, put the $m$ new workdays side by side. That gives one block, or an answer of 0 when $m = 0$.

In example 1, the schedule `10101` has 3 blocks and gaps of lengths 1 and 1. One change fills one gap, so $W = 4$ and $B = 2$. The pay is $4 \cdot 10 + 2 \cdot 5 = 50$.

In example 2, the only gap in `10001` has length 3, and one change cannot fill it. So $W = 3$, $B = 2$, and the pay is $30 + 5 = 35$.

**Why it is optimal:** Rewrite the pay as $W (wage + bonus) - B \cdot bonus$. Both $wage + bonus$ and $bonus$ are at least 0, so a larger $W$ and a smaller $B$ never hurt.

- No legal schedule has more than $ones + m$ workdays, and the method reaches that number.
- Suppose the schedule starts with $r \ge 1$ blocks. If a final schedule fills $f$ gaps completely, each other gap still separates two original blocks, so $B \ge r - f$. The $f$ filled gaps cost at least as much as the $f$ shortest gaps. So no choice within the budget fills more gaps than the shortest-first choice.
- The method reaches $B = r - f$ for that largest $f$. While changes and days off remain, some day off touches a workday, so a leftover change can always extend a block.
- If there are no workdays at the start, any final schedule with a workday has at least one block, and the method uses exactly one.

The method reaches the largest $W$ and the smallest $B$ together, so its pay is the largest.

A correct program must also read the whole schedule. Take $k = 0$, $wage = 1$ and $bonus = 0$. The answer is then the number of ones, and changing any unread character would change it. This gives a lower bound of $\Omega(n)$ time.

**Complexity:** The scan takes $O(n)$ and the sort takes $O(g \log g)$, where $g$ is the number of gaps. The extra space is $O(g)$. Gap lengths are at most $n$, so a counting sort would bring the time to $O(n)$ and match the lower bound. The normal sort is shorter to write, and it is fast enough at $n = 200{,}000$.

**Variants:**

- **Layouts A and B:** Both layouts list the same five values in the same order. `solve` splits the text on whitespace, so one reader handles both.

**Follow-ups:**

1. **Show the plan:** `best_schedule` keeps the start of each gap next to its length. It fills the shortest gaps, then grows blocks to the right, and then grows the first block to the left. It takes $O(n + g \log g)$ time. The result does not depend on the wage or the bonus, because the largest $W$ and the smallest $B$ do not depend on them.
2. **Every k:** Sort the gaps once. As `k` grows by 1, the budget grows by 1, so a single index moves forward through the sorted gaps. `earnings_for_every_k` returns all $n + 1$ answers in $O(n + g \log g)$. For a few separate queries, store running totals of the sorted lengths and use binary search, which costs $O(\log g)$ per query.
3. **Different wages:** The block count no longer decides the answer, because an isolated day with a high wage can beat a day next to a block. For example, `0100` with wages 1, 1, 1, 20, bonus 5 and `k = 1` gives 21 by working day 4. `max_earnings_varied_wages` uses the dynamic program with two states, one for a day off and one for a workday. With $z$ days off, it takes $O(n (1 + \min(k, z)))$ time and $O(1 + \min(k, z))$ space.
4. **C++:** Use `long long`, or `std::int64_t`. The pay is at most $2 \cdot 10^5 \cdot (10^9 + 10^9) = 4 \cdot 10^{14}$. That is above the 32-bit limit of about $2.1 \cdot 10^9$ and well inside 64 bits. Convert to 64 bits before multiplying, because a product of two `int` values overflows first.
5. **Negative bonus:** Fewer blocks now lower the pay, so the two goals conflict. Using every change may also be wrong, because a new workday can cost more than its wage. The same two-state dynamic program still works, since it compares all choices. The code here rejects a negative bonus, so that check would have to go.

**Pitfalls:**

- **Longest-run window:** A trend summary also labels this problem as a sliding window. It looks like the task of finding the longest run of ones with at most $k$ changes. That goal is different. In `11110011110101` with `k = 2`, the longest run comes from filling the gap of length 2. This leaves 3 blocks and pays 165. Filling the two gaps of length 1 leaves 2 blocks and pays 170.
- **Edge runs:** Days off before the first workday or after the last one join nothing, so they are not gaps.
- **No workdays:** The general formula starts from existing blocks, so `000` needs its own rule. With $m = 0$ the number of bonus days must be 0, not $-1$.
- **Partly filled gaps:** A partly filled gap still separates two blocks. Its changes add workdays and one bonus each, but no extra bonus.
- **Large k:** Limit the changes to the number of days off, or the workday count will be too high.
- **Comparison at the limit:** A gap whose length equals the remaining budget can be filled.

**How to say it in the interview:**

1. "I will first restate the pay. Every workday earns the bonus except the first day of each block, so the pay is $W \cdot wage + (W - B) \cdot bonus$."
2. "I want the most workdays and the fewest blocks. A dynamic program over changes used is correct, but $O(nk)$ is too slow at 200,000."
3. "Every change adds one workday, so I use as many as I can. Two blocks join only when I fill the whole gap between them, so I fill the shortest gaps first."
4. "Leftover changes extend a block and add no new one. If there are no workdays, I place the new ones side by side."
5. "This is $O(n + g \log g)$ time and $O(g)$ space. It is optimal because it reaches the largest $W$ and the smallest $B$ together."
6. "I will test `10101`, `10001`, a schedule of only zeros, a gap equal to the budget, and days off at the edges. In C++ I would use 64-bit integers."
