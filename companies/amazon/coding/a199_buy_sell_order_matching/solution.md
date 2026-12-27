# a199: Solution

**Clarifying questions:**

- Is there one product or many?
- Do equal prices trade, and which price does the trade use?
- Who assigns order numbers, and do they follow arrival order?
- Do we need cancel, change, market or immediate orders now?
- Does the engine run on one thread?
- Do you want a program that reads text, a class, or both?

The reported statement was filled in from a common version, so these questions matter in the real round.

**Brute force:** Keep all resting orders in one list. For each trade, scan the list for the qualifying order with the best price and the smallest number. One scan costs $O(n)$. There are $n$ arrivals and fewer than $n$ trades, so the total is $O(n^2)$. That is about $10^{10}$ basic steps at $n = 10^5$, which is too slow.

**Optimal approach:** The only resting order that can trade next on a side is the best one. So each side needs fast access to its best order, fast insertion and fast removal of the best. A heap gives all three. A heap is an array-based tree that keeps its smallest item on top.

- The sell heap holds `(price, order_id)`, so the cheapest and oldest sell is on top.
- The buy heap holds `(-price, order_id)`, so the highest and oldest buy is on top.
- A new order looks at the top of the other heap. It trades while that price qualifies and it has quantity left.
- A partial fill changes only the stored quantity. The key does not change, so the order keeps its place.
- What is left of the new order goes into its own heap.

The quantities live in a dictionary from order number to order. The classes split the work cleanly. `Trade` is the output record, `_Order` is the resting state, and `MatchingEngine` owns both sides and the rules.

**Why it is optimal:** Suppose that $n - 1$ sell orders of quantity 1 arrive with distinct prices. One large buy at a high price then arrives. The trades must come out in increasing price order, so the engine has sorted those prices. A method that only compares prices therefore needs $\Omega(n \log n)$ time in the worst case. The heap method reaches that bound. The bound does not cover methods that use prices as array indexes or digit keys, which can do better on bounded integers.

**Complexity:** Each trade fills at least one order completely. If every order ends up filled, the last trade fills two orders at once. So there are at most $n - 1$ trades. Each order enters a heap at most once and leaves at most once. The total time is $O(n \log n)$ and the space is $O(n)$.

**Variants:**

- **Engine object with cancel:** A cancel removes the order from the dictionary and leaves its heap entry behind. The entry is skipped when it reaches the top. After a cancel or a match, the engine rebuilds a heap when dead entries outnumber live ones by a small margin. Fills also need this check, because they remove live orders and leave the dead ones. Memory therefore stays proportional to the resting orders plus a constant. A cancel then costs amortized $O(1)$ time. Amortized means averaged over a long run of calls. The best-price query is amortized $O(\log n)$.
- **Orders that never rest:** An immediate order runs the same matching loop and skips the insertion. A market order is an immediate order with the most generous limit, which is $10^9$ for a buy and 1 for a sell. This works only because the constraints bound the prices.

**Follow-ups:**

1. **Cancel:** Use the dictionary plus lazy deletion, as above. Lazy deletion means that the dead entry is removed later. A system with very frequent cancels may prefer a linked queue per price level. That removes an order in $O(1)$ time with no dead entries.
2. **Change an order:** A common exchange rule keeps the place in line when the quantity goes down. A higher quantity or a new price sends the order to the back. Lowering the quantity is one dictionary update. The other cases are a cancel plus a new submit. I would confirm the rule first, and decide whether the order keeps its number.
3. **Fill-or-kill:** First add up the quantity available at qualifying prices, without changing anything. Match only when that total reaches the order quantity. With heaps, a simple version looks at every resting order on the other side. A sorted map of price levels with a total per level needs one step per qualifying level.
4. **Many products:** Keep a dictionary from symbol to engine. The engines do not share state, so different symbols can run on different machines.
5. **Many threads:** Matching depends on arrival order, so I would give each symbol one writer thread fed by a queue. The queue fixes the order of arrival. A lock per symbol also works and is simpler, but it does not promise which waiting thread goes first.
6. **Crash recovery:** Append every input command to a durable log before applying it. Replaying the log rebuilds the same state because the engine is deterministic. A periodic snapshot shortens the replay.
7. **Self-trades:** Add an owner to each order. When the best resting order has the same owner, apply an agreed policy, such as canceling the newer order or the older one.

**Pitfalls:**

- Using the price of the new order for the trade. The resting order sets the price.
- Printing the new order number first. The line is the buy number and then the sell number.
- Forgetting the sign flip for the buy side.
- Pushing a partly filled order again with a new sequence number, which loses its place.
- Stopping after one trade. The new order keeps matching while the next best price qualifies.
- Using a strict comparison, so that equal prices do not trade.
- Printing nothing when there are no trades. The output is `NO TRADES`.

**How to say it in the interview:**

1. Restate the rules: best price first, then oldest, and the trade uses the resting price.
2. Ask about equal prices, order numbers, cancel and order types.
3. Name the scan of one list and its $O(n^2)$ cost.
4. Propose one heap per side with the keys above, and state $O(n \log n)$.
5. Write `submit`, and dry-run Example 1. Order 1 rests, order 2 takes 3 of its 5, and order 3 takes the last 2 and rests 3 at price 11.
6. Offer cancel with lazy deletion as the next step.
