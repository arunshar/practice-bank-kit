# f037 solution: Fewest coins exchanged when change is allowed

**Clarifying questions:**

- Do returned coins count the same as paid coins? The summary says yes.
- Does the shop also have an unlimited supply? I assume yes.
- How large can `n` be? This decides whether a table over all amounts is acceptable.
- Do you want only the count, or the coins as well? If you want the coins, which plan wins a tie?
- Are the six values fixed? The fast method depends on each value dividing the next one.

**Brute force:** Treat every running total as a node. Each step adds or subtracts one coin, so a breadth-first search from 0 reaches `n` with the fewest coins. The search visits $O(n + M)$ totals and tries $2k$ steps from each, where $M$ is the largest coin and $k$ is the number of coins. The time is $O(k(n + M))$ and the space is $O(n + M)$. This works for any coins, and it becomes the answer to Variant A.

**Optimal approach:** Let $x_i$ be the net number of coins of value $c_i$. A positive $x_i$ means the coin is paid, and a negative one means it comes back. We want $\sum x_i c_i = n$ with the smallest $\sum |x_i|$.

The key insight is that each coin divides the next one: 1, 5, 10, 50, 100, 200. The ratios are 5, 2, 5, 2 and 2. So `n` can be read like a number with mixed-base digits, starting from the smallest coin.

Suppose `u` units of the current coin are left, and the next coin is worth `m` units. Write $u = qm + d$ with $0 \le d < m$. There are only two choices worth trying:

1. Pay `d` coins, and leave `q` of the next coin.
2. Take back `m - d` coins, and leave `q + 1` of the next coin.

After each coin, the amount left is therefore either the rounded-down value or that value plus 1. The code keeps the best cost for these two states, named `exact` and `extra`. At the largest coin, whatever is left is paid in that coin.

For `n = 45` the steps are short. No 1 coins are needed, and 9 units of 5 are left. One 5 can be paid to leave 4 tens, or one 5 can come back to leave 5 tens. Five tens are exactly one 50, so the second choice costs 2 in total.

`exchange_plan` runs the same two states, and it also stores the money paid and the count of each coin. It compares the coin count first and the money paid second.

**Why it is optimal:**

- **Few coins of each kind:** Take a best exchange and a coin that is not the largest. If `m` or more of that coin moved in one direction, one next-larger coin could replace `m` of them. Since $m \ge 2$, this uses fewer coins, which is a contradiction. So $|x_i| < m$.
- **Two choices only:** Everything larger is a multiple of the next coin, so $x_i$ must leave remainder $d$ when divided by $m$. With $|x_i| < m$, the only options are $d$ and $d - m$, and only 0 when $d = 0$. The method covers both options in both states, so it covers every best exchange.
- **One plan per tie rule:** A best exchange never moves the same coin in both directions, because the pair would cancel. Fix the total money paid. The paid coins must then be a smallest exact payment of that total. By the same replacement argument, each coin below the largest appears fewer than `m` times, so its count is fixed digit by digit. The same holds for the change. So the least money paid gives exactly one plan.

**Complexity:** There are $k$ coins, so the time is $O(k)$ arithmetic steps. `min_coins_exchanged` uses $O(1)$ extra space, and `exchange_plan` uses $O(k)$ space for the counts. With $k = 6$ fixed, both are constant when `n` fits in a machine word.

**Variants:**

- **Variant A, any set of coins:** The coins may not divide each other, so the digit argument fails. The code uses the breadth-first search with a bounded window. Any exchange can be reordered to stay inside it. Add a paid coin while the running total is at most `n`, and subtract a returned coin while it is above `n`. The total then never passes `n + M`, and after a subtraction it is at least `n + 1 - M`. So the window from `min(0, n + 1 - M)` to `n + M` loses nothing. The time is $O(k(n + M))$. When no path reaches `n`, the answer is `None`, and this happens exactly when the greatest common divisor of the coins does not divide `n`.
- **Variant B, a limited wallet:** Try every amount of change from 0 to 199, and pay exactly `n + change` from the wallet. Two facts make this correct.
  - **Change below 200 is enough:** Suppose the change is 200 or more. A smallest set of change coins then contains a 200 coin. The paid coins also total at least 200. Add them up from the largest to the smallest, and the running sum lands exactly on 200, because each coin divides every larger one. Remove those paid coins and the returned 200, and fewer coins move.
  - **Taking the largest coins first is right even with limited stock:** Suppose a payment leaves out a large coin that fits and is available. Its smaller coins total at least that value, so by the same running-sum fact some of them add up to it exactly. Swapping them for the large coin never uses more coins.
  - **Cost:** The work is 200 times 12 small steps, which does not depend on `n`. The answer is `None` exactly when the wallet holds less than `n`, because otherwise the payer can hand over everything and take the rest back.

**Follow-ups:**

1. **Deciding each coin alone:** A fixed rounding rule is not enough. The ratio 2 gives real ties, because one 5 can be paid or taken back at the same cost, and the better choice depends on the tens. For 5, paying is right and gives 1 coin. For 45, taking a 5 back is right and gives 2 coins. A fixed "round half down" rule gives 3 coins for 45, and a fixed "round half up" rule gives 2 coins for 5. Keeping both states avoids the guess.
2. **Growing `n` by 200:** The answer grows by exactly 1. The states below the largest coin depend only on `n mod 200`, and only the number of 200 coins changes. So 200 stored answers cover every `n`, with `answer(n) = n // 200 + table[n % 200]`. The largest entry in that table is 6, for example at 73.
   This also justifies a short alternative. Repeatedly use the coin closest to the amount left, and continue with the absolute difference. I compared it with the correct answer for every amount below 1,500 and found no difference. For amounts of 200 or more it uses a 200 coin and the count drops by 1, so checking 0 to 199 covers all amounts. The check holds for these six values only, so other coins need a new check.
3. **A stream and many threads:** Each amount is independent, and the function keeps only a few local integers. It needs no lock, and the stream needs no memory of earlier amounts. If the rate is very high, build the 200-entry table once at startup and share it as read-only data.
4. **Adding a coin worth 20:** The chain breaks, because 20 does not divide 50. The two-choice argument no longer holds between 20 and 50. The search in Variant A still works. For large `n`, note that every coin still divides 200. A best exchange moves fewer than $200 / c$ coins of each smaller value $c$ in one direction, because that many could be swapped for one 200. So the smaller coins settle only a bounded amount. Search that bounded range, and settle the rest in 200 coins.
5. **Testing:** Compare it with the breadth-first search for every small amount. Check that each plan nets to `n` and has the reported count. Then check the step of 200 for random large amounts.

**Pitfalls:**

- Plain coin change ignores overpaying. For 388 it gives 10 coins, and the right answer is 5.
- A search that stops at `n` misses the exchanges that go above `n` first.
- A table filled once in increasing order is wrong here. Coins can be added or subtracted, so the entries depend on each other in both directions.
- A rule that rounds every half the same way fails at 5 or at 45.
- The final step must also compare both states. For 195, the plan with one extra 200 coin wins.
- `True` is an integer in Python, so validation needs its own check for it.

**Source note:** The source page had no examples to check. Every example in question.md follows from the rule and is marked as mine.

**How to say it in the interview:**

1. "Let me restate it. Coins can move both ways, and I count every coin that moves. For 4, I pay a 5 and get a 1 back, so the answer is 2."
2. "A breadth-first search over running totals is a correct baseline for any coins. It costs time proportional to `n`."
3. "These six coins form a chain where each divides the next. So I can settle the smallest coin first, like the last digit of a number."
4. "For each coin I either pay the leftover or round up and take change. More coins than that could be swapped for one bigger coin. So I only carry two states."
5. "I will code the two-state loop, then run 4, 5, 45 and 195 by hand, because 5 and 45 break the simple rounding rule."
6. "I will finish by comparing it with the search on small amounts. If the coins stop dividing each other, I go back to the search."
