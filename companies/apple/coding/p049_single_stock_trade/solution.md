# Solution p049: Best profit from one stock trade (LC 121)

The report names only the problem number. The approach and all answers below come from general knowledge.

**Clarifying questions:**

- Must the sell day be strictly later than the buy day? I assume yes.
- What should I return when every trade loses money? The standard answer is 0, because you may skip the trade.
- Do you want the profit only, or the days as well?
- Can the list be empty or have one day? I return 0 in both cases.
- Are prices integers? If not, I would store them as whole cents.

**Brute force:** Try every pair of a buy day and a later sell day, and keep the largest difference. There are $n(n-1)/2$ pairs, so this costs $O(n^2)$ time and $O(1)$ space. For 100,000 days that is about 5 billion pairs, which is too slow.

**Optimal approach:** Fix the sell day first. If you sell on day $d$, the best buy is the lowest price before day $d$. You do not need to remember any other earlier price.

1. Set `lowest` to the first price and `best` to 0.
2. For each later price, compute `price - lowest`. This is the best result of selling today.
3. Raise `best` if today's result is larger.
4. Lower `lowest` if today's price is smaller, so that later days can use it.

For [7, 1, 5, 3, 6, 4], the results of selling on days 1 to 5 are -6, 4, 2, 5 and 3. The answer is 5.

**Why it is optimal:**

- **Correctness:** Every trade has exactly one sell day $d$. Its profit is at most $p_d$ minus the lowest earlier price, and that value is itself a real trade. The loop takes the largest such value over all $d$ and compares it with 0 for no trade. So `best` is the largest profit.
- **Lower bound:** Any correct method must read all $n$ prices when $n \ge 2$. Suppose every price it reads is 5, and it skips day $i$. If all prices are 5, the answer is 0. If $i > 0$ and $p_i = 6$, the answer is 1. If $i = 0$ and $p_0 = 4$, the answer is also 1. The method sees the same data in both cases, so it is wrong in one of them. The time is therefore $\Omega(n)$, and one pass reaches that bound.

**Complexity:** The base solution takes $O(n)$ time. It needs $O(1)$ extra space. The code loops with `islice`, because the slice `prices[1:]` would copy the list and use $O(n)$ space. The code also checks the prices in a separate pass, which does not change the time bound.

| Function | Time | Extra space |
|---|---|---|
| `max_profit`, `max_profit_must_trade` | $O(n)$ | $O(1)$ |
| `best_trade_days` | $O(n)$ | $O(1)$ |
| `ProfitTracker.add` | $O(1)$ per price | $O(1)$ in total |
| `max_profit_chunked` | $O(n)$ in total | $O(1)$ |
| `max_profit_unlimited` | $O(n)$ | $O(1)$ |
| `max_profit_k_trades` | $O(n \cdot \min(k, n))$ | $O(\min(k, n))$ |

**Variants:**

- **Variant 1, which days:** Store the day of the lowest price, and save both days when the profit improves. Both comparisons are strict, so the earliest sell day and then the earliest buy day win a tie.
- **Variant 2, forced trade:** Start `best` with the first real trade, `prices[1] - prices[0]`, and not with 0. The order of the two updates now matters. If `lowest` changed first, a day could sell to itself and wrongly report 0 on a falling list.
- **Variant 3, live prices:** The loop needs only `lowest` and `best`, so the same two numbers handle a stream.
- **Variant 4, prices in pieces:** Summarize each piece by its lowest price, its highest price and its best profit. For two neighbors, the best trade is inside the left one, inside the right one, or it buys at the left low and sells at the right high. The merged summary takes the largest of the three.
- **Variant 5, any number of trades:** Add every positive change from one day to the next. The profit of any trade is the sum of the daily changes inside it, so no plan can earn more than all the positive changes. Holding the share exactly on the rising steps earns that total.
- **Variant 6, at most k trades:** Keep two numbers for each $j$ from 1 to $k$. `done[j]` is the best cash after at most $j$ trades with no share in hand. `holding[j]` is the best cash while holding the share of trade $j$. Each new price updates both. When $k \ge \lfloor n/2 \rfloor$, the limit has no effect, so the code uses Variant 5. This also avoids a huge table for a huge $k$.

**Follow-ups:**

1. *Why not highest minus lowest?* The highest price may come before the lowest one. In [9, 2, 5], that formula gives 7, but the best trade earns 3.
2. *Proof and lower bound:* I fix the sell day and use the lowest earlier price, as shown above. The unread-price argument shows that every price must be read.
3. *Days and ties:* I keep the index of the lowest price and save the pair when the profit strictly improves. I would ask which tie the caller prefers. Changing a strict comparison to a non-strict one gives later days.
4. *Live prices:* I store the lowest price and the best profit. Each price takes constant time. If only the last $W$ days count, this is not enough, because old prices expire. A queue of piece summaries, or a segment tree with the Variant 4 merge, handles that case.
5. *Many machines:* Each machine returns three numbers for its piece. An empty piece returns no summary, and the merge skips it. The merge is associative, so a tree of merges works. It is not commutative, so the pieces must stay in time order.
6. *More trades:* With no limit, I add all daily gains. With a limit of $k$, I use the two values per trade count, for $O(nk)$ time.
7. *A fee per trade:* For one trade, I subtract the fee from the best difference and return 0 if the result is negative. For many trades, adding daily gains no longer works, because each split would pay the fee again. I keep two values, the best cash without a share and the best cash with one, and I subtract the fee at each sale.
8. *Real prices:* I would use whole cents or `Decimal`. Binary floats cannot store 12.35 exactly, so equal profits could compare as different.

**Pitfalls:**

- Sorting the list, or using the global lowest and highest price, loses the order of the days.
- Starting `lowest` at 0 makes every price look like a profit.
- Resetting `best` when a new lowest price appears loses an earlier, better trade. The case [3, 8, 1, 4] catches this.
- Returning a negative number for a falling list breaks the base problem. Returning 0 there breaks Variant 2.
- Reading `prices[0]` without a check fails on an empty list.

**How to say it in the interview:**

1. "I will confirm the rules first. I buy once, sell on a later day, and return 0 if nothing makes money."
2. "The direct way checks every pair of days, which is quadratic."
3. "If I fix the sell day, the best buy is the lowest earlier price. So I only need that one number as I walk through the list."
4. "I will write the loop. Each day I first try to sell, and then I update the lowest price."
5. "I will trace 7, 1, 5, 3, 6, 4 by hand and get 5. Then I check a falling list, one day and an empty list."
6. "This takes linear time and constant space. Every price must be read, so linear time is the best possible. I can extend it to return the days or to allow more trades."
