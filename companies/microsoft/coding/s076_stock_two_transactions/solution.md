# s076: Solution

**Clarifying questions:**

- May I make no trade at all? I assume yes, so the answer is never below 0.
- Can I hold more than one share? I assume that I hold at most one.
- May I sell the first share and buy the second one on the same day? I assume yes, and it does not change the best profit.
- Do you want only the profit, or also the days? I assume only the profit.
- How large is the input? The source allows $2 \cdot 10^5$ prices, so a quadratic method is too slow.

**Brute force:** For one transaction, try every pair of a buy day and a later sell day. This takes $O(n^2)$ time. For two transactions, try every pair for the first trade and every later pair for the second trade. This takes $O(n^4)$ time and $O(1)$ space. The tests use this method as the reference answer on short lists.

**Optimal approach:** Start with one transaction. Suppose that you sell today. The best purchase is then the cheapest day so far. One pass that remembers the lowest price is enough.

The version with two transactions needs one more idea. The only useful facts at any moment are which step of the plan you have reached and your best balance at that step. There are four steps after the start:

- `first_buy` is the best balance while you hold the first share.
- `first_sell` is the best balance after at most one finished transaction.
- `second_buy` is the best balance while you hold the last share, with at most one transaction finished before it.
- `second_sell` is the best balance after at most two finished transactions.

For each price $p$, update them in this order:

$$first\_buy = \max(first\_buy,\ -p)$$

$$first\_sell = \max(first\_sell,\ first\_buy + p)$$

$$second\_buy = \max(second\_buy,\ first\_sell - p)$$

$$second\_sell = \max(second\_sell,\ second\_buy + p)$$

The third line carries the profit of the first trade into the second purchase. The key insight is that the second purchase effectively costs $p$ minus the profit you already have.

**Trace:** This is the source example, `[3, 3, 5, 0, 0, 3, 1, 4]`.

| Price | first_buy | first_sell | second_buy | second_sell |
|---|---|---|---|---|
| 3 | -3 | 0 | -3 | 0 |
| 3 | -3 | 0 | -3 | 0 |
| 5 | -3 | 2 | -3 | 2 |
| 0 | 0 | 2 | 2 | 2 |
| 0 | 0 | 2 | 2 | 2 |
| 3 | 0 | 3 | 2 | 5 |
| 1 | 0 | 3 | 2 | 5 |
| 4 | 0 | 4 | 2 | 6 |

The answer is the last `second_sell`, which is 6.

**Why it is optimal:**

- **Correctness:** Use induction on the days. A best plan that is at some step at the end of today was either at that step yesterday, or it moved there today by a purchase or a sale. Each update compares exactly these two choices. Future choices depend only on the step and the balance, so keeping the best balance for each step loses nothing.
- **Update order:** The values are updated in place, so a purchase and its sale can use the same price. Such a trade earns 0. It gives the same balance as skipping the trade, so it cannot create a false profit.
- **Time bound:** Every correct algorithm must read all prices when $n \ge 2$. Take a list where every price is 1, so the answer is 0. If the algorithm skips day 0, change that price to 0, and the answer becomes 1. If it skips a later day, change that price to 2, and the answer becomes 1. The algorithm saw the same values in both cases, so it is wrong in one of them. The time is therefore $\Omega(n)$, and the single pass matches it.

**Complexity:** Let $n$ be the number of prices and $k$ the limit.

| Function | Time | Extra space |
|---|---|---|
| `max_profit_one` | $O(n)$ | $O(1)$ |
| `max_profit_two` | $O(n)$ | $O(1)$ |
| `max_profit_at_most` | $O(nk)$, or $O(n)$ when $k \ge \lfloor n/2 \rfloor$ | $O(k)$, or $O(1)$ when $k \ge \lfloor n/2 \rfloor$ |
| `best_two_transactions` | $O(n)$ | $O(1)$, because a plan has at most four days |
| `solve_text` | linear in the input length | linear in the input length |

**Variants:**

- **One transaction:** `max_profit_one` keeps the lowest price and the best gain.
- **At most `limit` transactions:** `max_profit_at_most` keeps one purchase value and one sale value for each transaction number $j$. Purchase $j$ starts from the sale value of $j - 1$. When the limit is at least $\lfloor n/2 \rfloor$, the code adds up every daily rise.
- **Report the days:** `best_two_transactions` stores the chosen days next to each balance. It replaces a stored plan only when the new balance is strictly larger.

**Follow-ups:**

1. **Only one transaction:** The last two values disappear, because there is no second trade. The value `first_buy` is minus the lowest price so far, and `first_sell` is the best gain so far. The update then reads as "today's price minus the lowest price", which is the usual single pass. The time stays $O(n)$ and the space stays $O(1)$, but two values are enough.
2. **At most $k$ transactions:** Use $k$ purchase and sale pairs in place of two. Two trades that meet on the same day can be joined without losing profit. So some best plan gives each trade two days of its own, and at most $\lfloor n/2 \rfloor$ trades matter. When $k$ reaches that number, the limit has no effect, and the answer is the sum of all daily rises. This check also stops a huge $k$ from using a huge array.
3. **Return the days:** Store the days with each balance. A tuple of at most four numbers is enough for two transactions, so the space stays constant. The strict comparison keeps the older plan on a tie. For general $k$, store the choice made for each day and trade number and walk backward, which takes $O(nk)$ space.
4. **Split the days into two parts:** Let `left[i]` be the best single trade that ends by day $i$, and let `right[i]` be the best single trade that starts on day $i$ or later. The answer is the largest `left[i] + right[i]`. This takes $O(n)$ time and $O(n)$ space. It is easy to explain and correct. The four values use less memory, need only one forward pass, and extend to $k$ trades.
5. **A stream of prices:** The four updates need only the current price, so the method already works on a stream. After each price, `second_sell` is the answer for all prices so far. The method with two arrays does not work this way, because it needs a pass from the right.

**Pitfalls:**

- Taking the best single trade and then looking for a second trade around it is wrong. For `[1, 9, 3, 10]`, the best single trade earns 9 and leaves no room. The best two trades earn 8 + 7 = 15.
- Adding the two largest separate rises is wrong. For `[1, 5, 3, 9, 2, 7]`, the rises are 4, 6 and 5, and the two largest give 11. One trade from 1 to 9 plus one trade from 2 to 7 gives 13.
- Starting a purchase value at 0 gives you a free share. Start it at minus the first price, or at minus infinity.
- Returning a purchase value is wrong, because a share that you still hold has not been sold.
- Subtracting the global minimum from the global maximum is wrong when the maximum comes first. For `[10, 1, 4]` the answer is 3.
- In a language with fixed-size integers, two trades can earn up to $2 \cdot 10^9$. That still fits in a signed 32-bit integer, whose limit is about $2.147 \cdot 10^9$. A larger limit on trades needs 64 bits.

**How to say it in the interview:**

1. "I will confirm the rules first. I hold at most one share, I may skip trading, and I only return the profit."
2. "With one transaction, I ask what happens if I sell today. I need the lowest price so far, so one pass is enough."
3. "With two transactions, I track my best balance at four steps, which are first buy, first sell, second buy and second sell."
4. "The second buy starts from the profit of the first sale. That link is the only new part."
5. "I will trace the example `3 3 5 0 0 3 1 4` and expect 6. The time is linear and the space is constant."
6. "If you allow only one transaction, I drop the last two values and get the simple version back. If you allow k, I keep k pairs and cap k at half the number of days."
