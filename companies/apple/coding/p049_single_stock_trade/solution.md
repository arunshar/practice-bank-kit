# Solution p049: Best profit from one stock trade (LC 121)

The source gives the statements, the examples and the limits. It tags both problems as array and greedy. The approach and the answers below come from general knowledge, except for one remark that is marked as the source's.

**Clarifying questions:**

- May I trade once or many times? This question decides the whole solution, because both forms were reported.
- Must the sell day be strictly later than the buy day? In Problem 1 it must. In Problem 2 both may fall on one day, which gains nothing.
- What should I return when every trade loses money? I return 0, because you may skip the trade.
- Do you want the profit only, or the days as well?
- Can the list be empty? The source promises at least one day. I return 0 for an empty list anyway.
- Are prices integers? If not, I would store them as whole cents.

**Brute force:** Let $n$ be the number of days.

- **Problem 1:** Try every pair of a buy day and a later sell day, and keep the largest difference. There are $n(n-1)/2$ pairs, so this costs $O(n^2)$ time and $O(1)$ space. At the source limit of 100 days that is only 4,950 pairs, and it would pass. For 100,000 days it is about 5 billion pairs, which is too slow.
- **Problem 2:** Decide for every night whether you hold the share. There are $2^{n-1}$ such plans for $n$ days, and each one takes $O(n)$ time to add up. This fails long before 30,000 days.

**Optimal approach:**

**Problem 1:** Fix the sell day first. If you sell on day $d$, the best buy is the lowest price before day $d$. You do not need to remember any other earlier price.

1. Set `lowest` to the first price and `best` to 0.
2. For each later price, compute `price - lowest`. This is the best result of selling today.
3. Raise `best` if today's result is larger.
4. Lower `lowest` if today's price is smaller, so that later days can use it.

For [10, 1, 5, 6, 7, 1], the results of selling on days 1 to 5 are -9, 4, 5, 6 and 0. The answer is 6.

**Problem 2:** Add every rise from one day to the next, and skip every fall. For [7, 1, 5, 3, 6, 4], the daily changes are -6, 4, -2, 3 and -2. The rises add up to 7.

The source makes the same remark on its example [1, 2, 3, 4, 5]. One long hold from 1 to 5 earns 4, and so do four separate one-day gains of 1. The code may therefore treat a long hold as many short ones.

**Why it is optimal:**

- **Problem 1 is correct:** Every trade has exactly one sell day $d$. Its profit is at most $p_d$ minus the lowest earlier price, and that value is itself a real trade. The loop takes the largest such value over all $d$ and compares it with 0 for no trade. So `best` is the largest profit.
- **Problem 2 is correct:** A trade from day $b$ to day $s$ earns $p_s - p_b$, which is the sum of the daily changes between those days. A trade within one day earns 0. At most one share is held, so each night's change is counted at most once. No plan can therefore earn more than the sum of all positive changes. Holding the share exactly over the rising nights is a legal plan, and it earns that sum.
- **Lower bound:** Any correct method for either problem must read all $n$ prices when $n \ge 2$. Suppose every price it reads is 5, and it skips day $i$. If all prices are 5, both answers are 0. If $i > 0$ and $p_i = 6$, both answers are 1. If $i = 0$ and $p_0 = 4$, both answers are also 1. The method sees the same data in both cases, so it is wrong in one of them. The time is therefore $\Omega(n)$, and one pass reaches that bound.

**Complexity:** Both problems take $O(n)$ time and $O(1)$ extra space. These bounds count one step for each comparison or sum of two prices. The code loops with `islice` in Problem 1, because the slice `prices[1:]` would copy the list and use $O(n)$ space. The code also checks the prices in a separate pass, which does not change the time bound.

| Function | Time | Extra space |
|---|---|---|
| `max_profit`, `max_profit_must_trade` | $O(n)$ | $O(1)$ |
| `max_profit_unlimited` | $O(n)$ | $O(1)$ |
| `best_trade_days` | $O(n)$ | $O(1)$ |
| `ProfitTracker.add` | $O(1)$ per price | $O(1)$ in total |
| `max_profit_chunked` with $c$ pieces | $O(n + c)$ in total | $O(1)$ |
| `max_profit_k_trades` | $O(n \cdot \min(k + 1, n))$ | $O(\min(k + 1, n))$ |

**Variants:**

- **Variant 1, which days:** Store the day of the lowest price, and save both days when the profit improves. Both comparisons are strict, so the earliest sell day and then the earliest buy day win a tie.
- **Variant 2, forced trade:** Start `best` with the first real trade, `prices[1] - prices[0]`, and not with 0. The order of the two updates now matters. If `lowest` changed first, a day could sell to itself and wrongly report 0 on a falling list.
- **Variant 3, live prices:** The loop needs only `lowest` and `best`, so the same two numbers handle a stream.
- **Variant 4, prices in pieces:** Summarize each piece by its lowest price, its highest price and its best profit. For two neighbors, the best trade is inside the left one, inside the right one, or it buys at the left low and sells at the right high. The merged summary takes the largest of the three.
- **Variant 5, at most k trades:** Keep two numbers for each $j$ from 1 to $k$. `done[j]` is the best cash after at most $j$ trades with no share in hand. `holding[j]` is the best cash while holding the share of trade $j$. Each new price updates both. When $k \ge \lfloor n/2 \rfloor$, the limit has no effect, so the code uses the solution of Problem 2. This also avoids a huge table for a huge $k$.

**Follow-ups:**

1. *Why not highest minus lowest?* The highest price may come before the lowest one. In [9, 2, 5], that formula gives 7, but the best trade earns 3.
2. *Proof and lower bound:* For one trade, I fix the sell day and use the lowest earlier price. For many trades, I split each trade into daily changes. The unread-price argument above shows that every price must be read in both problems.
3. *Days and ties:* For one trade, I keep the index of the lowest price and save the pair when the profit strictly improves. I would ask which tie the caller prefers. Changing a strict comparison to a non-strict one gives later days. The sell test then also needs `gain > 0`, or a day without a gain would count as a trade. For many trades, I join neighboring rises, so each trade buys where a rise starts and sells where it ends.
4. *Live prices:* For one trade, I store the lowest price and the best profit. For many trades, I store the last price and the total. Each price takes constant time. If only the last $W$ days count, the single-trade form needs more, because old prices expire. A queue of piece summaries, or a segment tree with the Variant 4 merge, handles that case. The form with many trades is easier. I keep the last $W$ prices and subtract each rise that leaves the window.
5. *Many machines:* For one trade, each machine returns three numbers for its piece, as in Variant 4. For many trades, it returns the first price, the last price and the total of its rises. The merge adds the change across the border when that change is positive. An empty piece returns no summary, and the merge skips it. Both merges are associative, so a tree of merges works. They are not commutative, so the pieces must stay in time order.
6. *Number of trades:* One trade needs the lowest earlier price. Unlimited trades need only the daily rises. A limit of $k$ needs two values per trade count, for $O(nk)$ time.
7. *A fee or a waiting day:* Adding daily rises no longer works, because each split would pay the fee again or break the waiting rule. I keep the best cash without a share and the best cash with one. For a fee, I subtract it at each sale. For a one-day wait, I add a third value, the best cash when I sold today, and I do not allow a buy from that state on the next day. Both versions take $O(n)$ time and $O(1)$ space.
8. *Real prices:* I would use whole cents or `Decimal`. Binary floats cannot store 12.35 exactly, so equal profits could compare as different.

**Pitfalls:**

- Solving the wrong problem is the most expensive mistake. Repeat "one trade" or "any number of trades" before you code.
- Sorting the list, or using the global lowest and highest price, loses the order of the days.
- Starting `lowest` at 0 makes every price look like a profit.
- Resetting `best` when a new lowest price appears loses an earlier, better trade. The case [3, 8, 1, 4] catches this.
- Returning a negative number for a falling list breaks Problem 1. Returning 0 there breaks Variant 2.
- In Problem 2, adding every change and not only the rises gives the last price minus the first one.
- Reading `prices[0]` without a check fails on an empty list.

**How to say it in the interview:**

1. "I will confirm the rules first. Do I trade once, or as often as I like while I hold at most one share?"
2. For one trade: "The direct way checks every pair of days, which is quadratic. If I fix the sell day, the best buy is the lowest earlier price, so I only need that one number."
3. "I will write the loop. Each day I first try to sell, and then I update the lowest price."
4. For many trades: "Any trade is a sum of daily changes. So I add every rise and skip every fall, and no plan can beat that."
5. "I will trace a small example by hand. Then I check a falling list, one day and an empty list."
6. "Both versions take linear time and constant space. Every price must be read, so linear time is the best possible. I can extend them to return the days, to limit the trades or to charge a fee."
