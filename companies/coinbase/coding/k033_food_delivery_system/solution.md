# k033: Food delivery system in levels, solution

**Clarifying questions:**

- How many levels are there, and how often is each query called compared with each write?
- Who wins a tie in price, distance, revenue or volume?
- Are both ends of a time range included?
- Can the rows of one order carry different timestamps?
- Does `load_orders` replace the orders or add to them?
- Does "volume" mean money or units? The source means money.
- Do menu item names and numeric item ids refer to the same items?

**Brute force:** Keep the raw lists. Each `find_*` call scans all $M$ menu rows in $O(M)$. Each statistics call groups all $L$ order rows by order or by item in $O(L)$. The top `k` calls then sort the groups, which costs $O(N \log N)$ for $N$ orders.

**Optimal approach:** Do the grouping once, when the data arrives.

1. **Level 1:** The user never moves, so each restaurant has one fixed distance. While reading the menu, keep the best (price, id) and the best (distance, id) for every item name. A query is then one dictionary lookup.
2. **Level 2:** Sum the rows into one (timestamp, total) record per order. Sort the orders by time and keep running totals of revenue. Two binary searches give the first and last order in the range. The revenue is the difference of two running totals.
3. **Level 3:** Binary search the range, then keep the `k` best orders in it with `heapq.nsmallest` on the key (negative revenue, id).
4. **Level 4:** Keep the rows sorted by time. Slice the range, add up each item id, and select the `k` best the same way.

The key insight is that whole cents make the running totals exact. With floats, subtracting two running totals can leave a small error.

In a real round, write the simple version first: a scan per query over the grouped orders is enough for levels 1 to 3. Offer the sorted index as the improvement.

**Why it is optimal:**

- A `find_*` query takes $O(1)$ expected time, and no method can do less than constant time. Building must read every row at least once.
- For level 2, the running totals answer a range in $O(\log N)$. A comparison search needs that many steps to locate a boundary among $N$ sorted times.
- For levels 3 and 4 without a further index, a query must look at every entry in the window. An entry it never reads could be the largest one.
- A different index can beat this for levels 3 and 4 when windows are large. The last follow-up on streaming describes one.

**Complexity:** Let $R$ be restaurants, $M$ menu rows, $L$ order rows, $N$ orders, $W$ entries inside the window and $I$ distinct items inside the window.

| Operation | Time | Extra space |
|---|---|---|
| Constructor | $O(R + M)$ expected | $O(R + M)$ |
| `find_cheapest`, `find_nearest` | $O(1)$ expected | $O(1)$ |
| `load_orders` | $O(L)$ expected | $O(L)$ |
| First query after a write | $O(N \log N + L \log L)$ | $O(N + L)$ |
| `get_order_analytics` | $O(\log N)$ | $O(1)$ |
| `top_k_orders` | $O(\log N + W \log k)$ | $O(W)$ for the slice |
| `top_k_items` | $O(\log L + W + I \log k)$ | $O(W)$ |

**Variants:** All rules here are practice assumptions, because the source only names these tasks.

- **Registration by calls:** The same structures take one row at a time. Offers are only added and a repeated offer can only lower a price, so the stored best stays correct. An order write marks the time index as old, and the next query rebuilds it. That is poor when writes and reads alternate, and the streaming follow-up fixes it.
- **Average price:** Keep (timestamp, cents) per dish, sorted, with running totals. Binary search both ends and divide the difference by the count. A query costs $O(\log H)$ for $H$ observations once the index is built. If prices can be edited or inserted between queries, use a Fenwick tree over time buckets for $O(\log T)$ updates and queries.
- **Delivery route:** For one item, try every seller and take the smallest courier-to-restaurant plus restaurant-to-user distance. For several items, this is dynamic programming over (set of items in hand, current restaurant). A stop that adds no new item can be skipped, because a straight line is never longer than a detour. The set therefore grows at every step. With $m$ items and $R$ sellers, the time is $O(2^m R^2)$ transitions, each with a path copy of at most $m$ ids. The source suggests Dijkstra on an item and restaurant graph. With free travel between any two points and no required road network, the direct formula is enough.
- **Hardness of the route:** If each restaurant sells its own single item, the task is a Euclidean travelling salesman tour, which is NP-hard. This is why the exact method is limited to few items.
- **Exact basket:** This is 0-1 knapsack on whole cents. Store the best value for every reachable total cost. Loop over a snapshot of the costs so that each item is used at most once. The time is $O(n \cdot S)$ for $n$ items and $S$ reachable costs, where $S \le \min(B + 1, 2^n)$ and $B$ is the budget in cents.
- **Quick basket:** Sort by value per price and take what fits, in $O(n \log n)$. It can be wrong. With budget 20 and (value, price) items (12, 11), (10, 10) and (10, 10), it takes the first one for value 12. The best basket takes the other two for value 20.

**Follow-ups:**

1. **Order on load or on query?** It depends on the ratio of reads to writes. With many reads, prepare on load. For `find_cheapest`, a full sort is not even needed, because a running minimum per item answers in $O(1)$. A full sorted list or a heap is useful when prices can rise or offers can be removed.
2. **Heap or sort?** A heap of size `k` costs $O(W \log k)$ time and $O(k)$ memory, so it wins when `k` is much smaller than $W$. It also works on a stream. A full sort costs $O(W \log W)$ and is fine when `k` is close to $W$. Quickselect finds the top `k` in $O(W)$ expected time, plus $O(k \log k)$ to order them.
3. **Orders every second?** Put time into buckets, for example one per minute. Keep the order count and revenue per bucket in a Fenwick tree, so a write and a range total each cost $O(\log T)$ for $T$ buckets. Keep item volumes per bucket and per hour, and merge the few that cover a window. Exact top orders can come from a short best list per bucket, as long as `k` has a fixed cap and each order lives in one bucket. Item lists cannot be merged that way, because an item outside every short list can still win in total. All of these stored values fit whole buckets only. When a range starts or ends inside a bucket, scan the raw rows of that bucket and keep the ones in the range. In production, a time-series or analytics store does this work.
4. **Best set for 20 dollars?** Ask what "best" means first: most value, most items, or most money spent. Each choice is a value per item in 0-1 knapsack. Say that the exact method is the right answer, and offer the ratio rule as an approximation with its counterexample.

**Time plan:**

- Spend about 5 minutes on the data model first. There is no starter code, and a redesign in the middle of the round is reported as the most common loss of time.
- Practice until levels 1 and 2 together take less than 12 minutes, so that the later levels get attention.
- For the route follow-up, have one sentence ready even if you only sketch it: `dp[mask][i]` is the lowest cost that ends at restaurant `i` with the items in `mask` collected.

**Related practice:** The candidate notes say that the knapsack step matches the last step of a block mining problem (see k002). They also say that sorted history with binary search returns in cash-flow ledger problems and in assessment questions about an average over a time range.

**Pitfalls:**

- Counting rows as orders. Order 1 in the example has two rows and counts once.
- Dividing by zero on an empty range.
- Using `>= start` with `< end`. Both ends are included.
- Reading the heap root when `k = 0`. The heap code in the source would raise `IndexError` there.
- Leaving ties to the heap or to dictionary order. Put the id into the sort key.
- Storing the caller's order list without copying it. A later edit by the caller then changes the answers.
- Filtering orders by the first row's timestamp and items by each row's timestamp. The two answers disagree when one order has mixed times, as the page's sample code would.
- Summing money in floats and then comparing totals for equality.
- Confusing item names on the menu with item ids in orders.

**How to say it in the interview:**

1. "Let me spend a few minutes on the data model, since later levels build on it. I will ask about ties, range ends and repeated order rows."
2. "For level 1, I map each item name to its offers. The user is fixed, so I can even keep the best price and distance while loading."
3. "For level 2, I group rows into one total per order, because the count and the average are per order. A scan is $O(N)$, and I will sort by time with running totals if queries are frequent."
4. "For levels 3 and 4, I filter by time, group, and keep the best `k` with a heap, which is $O(W \log k)$."
5. "Let me run the sample: three orders from time 1 to 5, revenue 65, average 21.67. Then I will test an empty range and `k = 0`."
6. "If orders stream in, I would move to time buckets with a Fenwick tree for the totals."
