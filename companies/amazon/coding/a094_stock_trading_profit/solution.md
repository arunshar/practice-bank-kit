# a094: Solution

The source page gives the order of the parts, but it gives no examples, limits or function names. Every example here was written for this bank and checked by the tests.

**Clarifying questions:**

- May I make no trade at all? I assume yes, so the answer is never below 0.
- Can I hold more than one share? I assume that I hold at most one.
- May I sell and buy again on the same day? I assume yes.
- Is the fee charged once for each buy and sell pair, or on both sides? I assume once for each pair.
- Do you want only the profit, or also the days? I assume only the profit.
- May the merged version take a flag, or do you want a transaction count? I start with a flag.

**Brute force:** For one transaction, try every pair of a buy day and a later sell day. This takes $O(n^2)$ time and $O(1)$ space. For unlimited transactions, try every legal list of trades by recursion. The number of plans grows exponentially with $n$, so this only works for very short lists. The tests use it as the reference answer.

**Optimal approach:** Solve the two problems separately first, because that is what the interviewer asked for.

- **One transaction:** Suppose that you sell today. The best purchase is then the cheapest earlier day. Walk through the prices once, keep the lowest price so far, and compare today's gain with the best gain.
- **Unlimited transactions:** Holding from day $a$ to day $b$ earns the sum of the daily changes between them. Any plan therefore collects some of the daily changes. Take each positive change and skip each negative one. Two positive changes in a row are the same as one longer hold.

The merged function needs one idea that covers both. At the end of each day you are in one of two states:

- `cash` is the best balance when you hold no share.
- `hold` is the best balance when you hold one share. It is often negative, because you have paid for the share.

Each day has two updates:

$$cash = \max(cash,\ hold + price)$$

$$hold = \max(hold,\ m - price)$$

Here $m$ is the money you had before you bought. With unlimited transactions, $m = cash$, because past profit carries forward. With one transaction, $m = 0$, because nothing was earned before the only purchase. That value is the whole difference between the two problems, so the merged code changes one line.

**Trace:** This is the fee version for `[5, 2, 6, 3, 8, 1]` with a fee of 2.

| Price | cash | hold |
|---|---|---|
| 5 | 0 | -5 |
| 2 | 0 | -2 |
| 6 | 2 | -2 |
| 3 | 2 | -1 |
| 8 | 5 | -1 |
| 1 | 5 | 4 |

The answer is the last `cash`, which is 5.

**Why it is optimal:**

- **Correctness of the two states:** Use induction on the days. A best plan that ends today with no share either had no share yesterday or sold today. A best plan that ends today with a share either had it yesterday or bought it today. The updates cover exactly these cases, and future choices depend only on the balance and on whether a share is held.
- **Update order:** The code updates `cash` before `hold`, so a sale and a new purchase can share a day. The other order also gives the right answer. It would allow a purchase and a sale on the same day, which earns 0 or loses the fee, so it cannot improve the result.
- **Time bound:** Any correct algorithm must read every price when $n \ge 2$ and at least one transaction is allowed. Let every price equal $f + 1$, where $f$ is the fee, so the answer is 0. If the algorithm skips day 0, change that price to 0, and the answer becomes 1. If it skips a later day, change that price to $2f + 2$, and the answer becomes 1. The algorithm saw the same values in both cases, so it is wrong in one of them. The time is therefore $\Omega(n)$, and the one-pass solutions match it. The version with a transaction limit does not match it, as follow-up 3 explains.

**Complexity:** Let $n$ be the number of prices and $k$ the transaction limit.

| Function | Time | Extra space |
|---|---|---|
| `max_profit_single` | $O(n)$ | $O(1)$ |
| `max_profit_unlimited` | $O(n)$ | $O(1)$ |
| `max_profit` | $O(n)$ | $O(1)$ |
| `max_profit_with_fee` | $O(n)$ | $O(1)$ |
| `max_profit_general` | $O(n \cdot \min(k, n))$, or $O(n)$ when $k \ge \lfloor n/2 \rfloor$ | $O(\min(k, n))$, or $O(1)$ when $k \ge \lfloor n/2 \rfloor$ |

A loop over `prices[1:]` would copy the list and use $O(n)$ extra space. The code uses `islice` to skip the first price without a copy. On the whiteboard, a loop over the indices from 1 does the same job.

**Variants:**

- **Merged function:** `max_profit(prices, unlimited)` keeps `cash` and `hold`, and the flag picks the money available before a purchase.
- **Fee:** `max_profit_with_fee(prices, fee)` subtracts the fee at the sale. Adding up each daily rise no longer works, because it would pay a fee for every day of one long rise. The two states handle this, because staying in `hold` costs nothing.
- **Limit and fee:** `max_profit_general(prices, max_transactions, fee)` keeps one `cash` and one `hold` for each transaction number $j$. Purchase number $j$ starts from `cash[j - 1]`. With $j = 1$ it starts from `cash[0]`, which is 0, and this explains the 0 in the merged function.

**Follow-ups:**

1. **Merge both into one function:** Use the two states and change only the money available before a purchase. Calling one of two old loops from an `if` is not a merge, and the source says that it does not count. A flag is enough for two cases. A transaction limit is a more general interface, with 1 for the first problem and no limit for the second.
2. **Unlimited transactions with a fee:** Subtract the fee once, at the sale. With prices `[5, 2, 6, 3, 8, 1]`, a fee of 2 favors two trades (2 + 3 = 5) over one trade (4). A fee of 4 favors one trade (2) over two trades (0 + 1 = 1). The states find the better choice without a special case. In code, this is a one-line change to the sale.
3. **Keep improving the fee version:** The source does not say what to improve, so ask. If it means speed and memory, the answer is one pass with two numbers, `cash` and `hold`. This is $O(n)$ time and $O(1)$ extra space, and the time matches the lower bound above. A table with one row per day uses $O(n)$ space, but each row needs only the row before it, so drop the table. If it means shorter code, fold the fee version into the merged function by adding a `fee` argument with a default of 0 and subtracting it at the sale.
4. **At most $k$ transactions:** Keep the two states for each $j$ from 1 to $k$. If one plan sells and buys on the same day, joining the two trades keeps the same gain and saves a fee. So some best plan uses two separate days for each trade, and at most $\lfloor n/2 \rfloor$ trades matter. When $k$ reaches that number, use the $O(n)$ version. The $O(nk)$ method is the standard interview answer, but it is not the fastest one known. The best profit is concave in $k$, so a binary search on an extra fee solves integer prices in $O(n \log P)$ time, where $P$ is the largest price. This part is not coded here.
5. **Report the days:** For one transaction, store the day of the lowest price, and copy both days when the best gain improves. For the other versions, store which choice won on each day and walk backward from the last `cash`. This takes $O(n)$ space, or $O(nk)$ with a limit. Agree on a tie rule first, because several plans can earn the same profit.
6. **A stream of prices:** The one-pass versions already work, because each update needs only the current price and the stored values. The current `cash` is the answer for the prices seen so far.

**Pitfalls:**

- Subtracting the global minimum from the global maximum is wrong when the maximum comes first. For `[10, 1, 4]` the answer is 3.
- Starting `hold` at 0 gives you a free share. Start it at minus the first price, or at minus infinity.
- Charging the fee at both the purchase and the sale doubles it.
- Using `cash` before a purchase in the single version turns it into the unlimited version.
- Returning `hold`, or the larger of the two states, is a mistake to avoid. A share still held on the last day has not been sold, so return `cash`.
- An empty list needs a check before you read `prices[0]`.
- With a very large $k$, an array of size $k$ wastes memory. Cap $k$ first.

**How to say it in the interview:**

1. "I will confirm the rules first. I hold at most one share, I may skip trading, and I may sell and buy on the same day."
2. "For one transaction, I keep the lowest price so far and check the gain from selling today. For unlimited transactions, I add each daily rise. Both are one pass with constant space."
3. "To merge them, I track my best balance with a share and without one. Only one value differs, which is the money I have before a purchase. It is 0 for one trade and the past profit for many."
4. "For the fee, I subtract it once at the sale. I keep only two numbers, so the extra space is constant."
5. "I cannot run the code, so I will trace `[5, 2, 6, 3, 8, 1]` with a fee of 2 on the board and expect 5."
6. "I will close with the edge cases, which are an empty list, falling prices and a gain equal to the fee. If you want a limit of k trades, I keep the same two values for each trade number."

**Timing:** The technical half of the round is about 30 minutes. My own plan is 3 minutes for questions, 10 for the two parts, 9 for the merge and 8 for the fee. Leave room on the board for the fee version.
