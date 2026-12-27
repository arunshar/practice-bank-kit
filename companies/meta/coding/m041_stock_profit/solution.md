# m041 solution: Best profit from buying and selling a stock

**Clarifying questions:**

- Must the sell day come strictly after the buy day? I assume it must.
- What do I return when the price never rises? The source says 0.
- Do you want the profit or the days? If you want the days, which pair wins a tie?
- Is it one trade, unlimited trades or at most $k$ trades? One report says the questions were slight variations, so I confirm this first.

**Brute force:** Check every pair of a buy day and a later sell day, and keep the largest difference. This takes $O(n^2)$ time and $O(1)$ extra memory.

**Optimal approach:** Fix the sell day. The best buy for that day is the lowest price on any earlier day. So I do not need to remember all the earlier prices, because their minimum is enough.

1. Keep `lowest`, the lowest price so far, and `best`, which starts at 0.
2. For each price, compare it with `lowest`. If it is lower, it becomes the new `lowest`.
3. Otherwise compute `price - lowest` and raise `best` if the difference is larger.

For `[9, 4, 6, 3, 8, 5]` the minimum moves through 9, 4 and 3. The candidate profits are 2 on day 2, 5 on day 4 and 2 on day 5. The answer is 5.

**Why it is optimal:** The method is correct because it computes the best profit for every possible sell day and keeps the largest one.

For the time bound, take $n \ge 2$ equal prices, where the answer is 0. Suppose an algorithm skips one price. If that price is on day 0, lower it by 1. If it is on a later day, raise it by 1. The answer becomes 1, but the algorithm sees the same values and still returns 0. So a correct algorithm must read all $n$ prices on this input, and the worst case is $\Omega(n)$. The single pass matches this bound.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `max_profit` | $O(n)$ | $O(1)$ |
| `best_trade_days` | $O(n)$ | $O(1)$ |
| `max_profit_unlimited` | $O(n)$ | $O(1)$ |
| `max_profit_at_most_k`, $k < \lfloor n/2 \rfloor$ | $O(nk)$ | $O(n + k)$ as written |
| `max_profit_at_most_k`, larger $k$ | $O(n)$ | $O(1)$ |

The $O(n)$ memory in the fourth row comes only from the slice `prices[1:]`. An index loop removes it and leaves $O(k)$. I do not claim that $O(nk)$ is the best possible time.

**Variants:**

- **Return the days:** Store the index of the lowest price, and save both indices when the profit improves. Both comparisons are strict. The strict test on the low keeps the earliest buy day, and the strict test on the profit keeps the earliest sell day.
- **Unlimited trades:** Add every positive change from one day to the next. For `[1, 5, 2, 8, 3, 6]` the sum is $4 + 6 + 3 = 13$.
- **At most k trades:** Use dynamic programming with two values for each trade count $t$. `cash[t]` is the best balance with no share after at most $t$ trades. `hold[t]` is the best balance while holding the share of trade $t$. For each new price $p$:

$$hold[t] = \max(hold[t],\ cash[t-1] - p), \qquad cash[t] = \max(cash[t],\ hold[t] + p)$$

**Follow-ups:**

1. **Why does the unlimited method work?** A trade from day $b$ to day $s$ earns the sum of the daily changes between them. Trades do not overlap, so each daily change is used at most once. The total therefore cannot exceed the sum of the positive changes. Holding the share over exactly the days with a positive change reaches that sum, so it is the maximum.
2. **How do I handle at most $k$ trades?** I start with a table indexed by day and trade count. Each day depends only on the day before, so I keep one row and update it in place. The in-place update can sell and buy again on the same day. That is harmless, because the two trades then equal one longer trade with the same profit and a lower count. The memory is $O(k)$.
3. **What if $k$ is very large?** The unlimited solution needs one trade for each rising run. The runs do not share days, and each one has at least two days, so there are at most $\lfloor n/2 \rfloor$ runs. When $k$ reaches that number, I return the unlimited answer. This also avoids allocating a huge array for a value such as $k = 10^9$.
4. **What if prices arrive one at a time?** The base method already works that way. I keep `lowest` and `best`, and each new price costs $O(1)$. The unlimited version needs the previous price and the total.
5. **What if each trade costs a fee?** I keep one `cash` value and one `hold` value, and subtract the fee when I sell. Adding every positive change is no longer correct, because splitting one long rise into daily trades would pay the fee many times.

**Pitfalls:**

- Subtracting the global minimum from the global maximum ignores the order of the days. For `[2, 9, 1, 7]` it gives 8, but the answer is 7.
- Starting the minimum at 0 gives a buy price that never existed.
- Returning a negative number for falling prices breaks the rule that no trade is allowed.
- Picking the $k$ largest rising runs is wrong for the third variant. In `[1, 5, 2, 8, 3, 6]` the runs earn 4, 6 and 3, so $k = 1$ would give 6. Holding from 1 to 8 earns 7.
- Forgetting the shortcut for large $k$ wastes time and memory.

**How to say it in the interview:**

1. "I will confirm the rules first. There is one buy, one later sell, and I return 0 when there is no profit."
2. "Checking all pairs takes quadratic time. For a fixed sell day, though, only the lowest earlier price matters."
3. "So I make one pass with the minimum so far and the best profit. That is linear time and constant memory."
4. I write the code in under 5 minutes, then trace `[2, 9, 1, 7]` aloud to show that the late minimum does no harm.
5. "For unlimited trades, I add every positive daily change. No set of trades can use a daily change twice, so this sum is also the upper limit."
6. "For at most $k$ trades, I keep a cash value and a hold value for each trade count. This takes $O(nk)$ time, and I switch to the unlimited method when $k$ is at least half the number of days."
