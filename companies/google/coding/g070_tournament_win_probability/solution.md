# g070 solution: Tournament win probability by bracket round

**Clarifying questions:**

- Is the bracket fixed, with team 0 against team 1 in round 1 and neighboring blocks merging after that? (The record says yes.)
- Is $N$ always a power of two, or do I need byes?
- Are matches independent, and does `P[i][j] + P[j][i] = 1` hold? Do I need to validate that?
- Do you want only team `t`, or all teams at once? Do you want per-round numbers too?
- What is the largest $N$, and what output precision do you need? (The record asks for $10^{-9}$ absolute error.)

**Brute force:** Enumerate every outcome of every match. A bracket of $N$ teams has $N-1$ matches, so there are $2^{N-1}$ outcome patterns. For each pattern, multiply the match probabilities and add the product when `t` is the champion. This takes $O(N \cdot 2^{N-1})$ time and is only usable for $N \le 16$ or so. The test file uses this as its reference.

**Optimal approach:** Use dynamic programming over rounds. Let $w_r(i)$ be the probability that team $i$ survives the first $r$ rounds, with $w_0(i) = 1$ for every team.

To survive round $r$, team $i$ must first survive round $r-1$. Then it plays one opponent $j$ drawn from the other half of its current block of size $2^r$. That opponent is the survivor of a disjoint sub-bracket. So $j$ is there with probability $w_{r-1}(j)$, and exactly one such $j$ is there.

$$w_r(i) = w_{r-1}(i) \cdot \sum_{j \in \text{opp}_r(i)} w_{r-1}(j) \, P[i][j]$$

The key insight is independence. Team $i$'s path and its opponent's path run through disjoint halves of the bracket, so the two events are independent and the probabilities multiply. The opposite half is easy to find with bits. Flip bit $r-1$ of $i$ and clear the lower $r-1$ bits, and that gives the start of a block of size $2^{r-1}$.

The answer is $w_n(t)$ with $n = \log_2 N$. The same table gives every team's answer for free.

**Why it is optimal:** The answer for team `t` can depend on every entry `P[i][j]` where $i$ and $j$ could meet. In the worst case, any pair from opposite halves of some block can meet, and that covers all $\binom{N}{2}$ pairs. An algorithm that skips reading an entry can be fooled by changing it, so $\Omega(N^2)$ time is required to read the input. This holds even for a single `t`. Team `t` meets at most $n$ opponents, but who those opponents are depends on matches among the other teams, so every pair can matter. The DP runs in $O(N^2)$, so it matches the lower bound.

**Complexity:** Round $r$ costs $N \cdot 2^{r-1}$ multiply-adds. The total is $N(1 + 2 + \dots + N/2) = N(N-1) = O(N^2)$ time. Space is $O(N)$ if I keep only the previous round, or $O(N \log N)$ if I keep the full table for Variant B.

**Variants:**

- **Variant A, all teams:** Read the last row of the same table. The cost is still $O(N^2)$ for all $N$ answers, and the values sum to 1.
- **Variant B, per round:** Return $w_1(t), \dots, w_n(t)$ from the stored table. Each value is the chance of reaching the next stage, and the sequence never increases.
- **Variant C, byes:** Pad to the next power of two with phantom teams. A real team beats a bye with probability 1, and a bye never beats a real team. Then run the same DP. The padding at most doubles $N$, so the cost stays $O(N^2)$.
- **Variant D, simulation:** Play the bracket `trials` times with a seeded RNG and count `t`'s titles. The standard error is about $\sqrt{p(1-p)/\text{trials}}$, so 40,000 trials give about 0.002 for $p = 0.27$. It is a good check, but it cannot reach $10^{-9}$ precision.

**Follow-ups:**

1. **Beating $O(N^2)$:** It is not possible in general, by the input-reading argument above. Special structure helps. For example, if `P` comes from a rating model such as Bradley–Terry, the matrix is not arbitrary, but the sum over the opposite half still mixes a different weight per $j$, so there is no simple shortcut.
2. **Many queries for different `t`:** Build the table once in $O(N^2)$. Then each query is an $O(1)$ lookup.
3. **One entry `P[a][b]` changes:** Teams `a` and `b` can only meet in round $r^*$, which is one more than the index of their highest differing bit. Rounds before $r^*$ do not change. In round $r^*$, only $w_{r^*}(a)$ and $w_{r^*}(b)$ change. In every later round $r$, the teams in the block of size $2^r$ that holds `a` and `b` need new values, at a cost of $2^r \cdot 2^{r-1}$ for that round. The final round covers all $N$ teams, so refreshing the whole table still costs about $N^2/2$ no matter how small $r^*$ is. If only team `t`'s answer is needed, recompute only the blocks on the path from the changed block to the root that `t` depends on.
4. **General bracket tree:** Run the DP bottom-up on the tree. Each node holds a map from team to the probability that the team is that node's winner. A node merges its children with $\text{win}(i) = L(i) \sum_{j \in R} R(j) P[i][j]$ and the symmetric formula for the right side. Each pair of teams is compared only at their lowest common ancestor, once from each side. So the total cost is exactly $N(N-1)$ multiply-adds for any tree shape.
5. **Best seeding for `t`:** The search space is all bracket orders, which grows like $N! / 2^{N-1}$. I know of no polynomial algorithm for arbitrary `P`, and I would treat it as a hard search problem. In practice I would try local search, such as swapping two teams and keeping the swap when $w_n(t)$ rises, using the DP as the fast scoring function. Exact search works only for small $N$.
6. **Underflow:** The opposite-half survival probabilities sum to 1, so each round multiplies $w_{r-1}(i)$ by a weighted average of `P[i][j]` values. That makes $w_n(i)$ a product of only $n = \log_2 N$ factors. With $N = 2^{12}$ there are 12 factors, so a double underflows only if the averages themselves are extremely small, below about $10^{-25}$ each. If $N$ were huge or probabilities were extreme, I would store $\log w$ and combine terms with log-sum-exp.

**Pitfalls:**

- An off-by-one in the opposite half. In round $r$ the opponent block has size $2^{r-1}$. A common bug uses $2^r$ and includes the team's own half.
- Multiplying by the team's own previous survival twice, or forgetting it. The formula has exactly one factor of $w_{r-1}(i)$.
- Using `P[j][i]` instead of `P[i][j]`. The row index is the winner.
- Forgetting $N = 1$. There are zero rounds and the answer is 1.
- Treating the opponent's survival as dependent on team `i`. It is independent because the halves are disjoint, and that is what makes the product valid.
- Comparing floats with `==` in tests. Use a tolerance.

**How to say it in the interview:**

1. Restate the bracket and confirm the pairing rule, the power-of-two size and independence. Work Example 1 by hand to show $0.6 \times 0.455 = 0.273$.
2. Mention the brute force over $2^{N-1}$ match outcomes and say it is too slow beyond about 16 teams.
3. Define $w_r(i)$ as the chance of surviving $r$ rounds and write the recurrence. Explain that the opponent comes from the disjoint opposite half, so the events are independent.
4. Show how to find the opposite half with bit operations, then code the loop over rounds.
5. State $O(N^2)$ time and $O(N)$ extra space, and argue the lower bound from reading `P`.
6. Offer the extensions: all teams for free, per-round values, byes and a Monte Carlo check.

**Source example check:** The single source example gives 0.2730000000. The DP reproduces it exactly, and a hand computation agrees, so no example needed adjustment.
