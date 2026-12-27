# g036 solution: Google Shop order and revenue analytics (reconstructed)

The source report gives only the title "Google Shop", so this solution covers the reconstructed problem in `question.md`. In the real round, spend the first minutes pinning down the actual data model, because the interviewer may have meant something different.

**Clarifying questions:**

1. Are prices integers in cents, or decimals? Can a price be zero?
2. Can the same item appear on several cart lines, and do promotions apply to the merged quantity?
3. What should happen with an unknown item or a quantity of zero? Should the code raise, skip, or return an error value?
4. How many range queries arrive, and does past revenue ever change after it is recorded?
5. Can daily revenue be negative because of refunds? This choice decides between hashing and a sliding window.
6. For the gift pair, must the two items be different, and which pair should I return when several match?

**Brute force:**

- **Checkout:** One pass over the cart is already optimal at $O(L)$ for $L$ lines, so no brute force is needed.
- **Range query:** Summing the slice for each query costs $O(n)$ per query and $O(nq)$ for $q$ queries.
- **Exact-target windows:** Checking every pair `(i, j)` with a running sum costs $O(n^2)$ time and $O(1)$ space.
- **Gift pair:** Checking every pair of items costs $O(m^2)$ for $m$ catalog items.

**Optimal approach:**

- **Checkout (Part 1):** Validate each line, merge quantities in a hash map, and multiply each merged quantity by its price. Integer cents keep the total exact.
- **Promotions (Part 2):** For "buy k, get one free", split the quantity with `divmod(qty, k + 1)`. The customer pays `groups * k + leftover` units. Merging first matters, because two lines of 2 cables must trigger the same discount as one line of 4.
- **Range queries (Part 3):** Build a prefix array where `prefix[i]` is the sum of the first `i` days. A range `[l, r]` then equals `prefix[r + 1] - prefix[l]`, which is one subtraction.
- **Exact-target windows (Part 4):** A window `(j, i]` sums to $T$ exactly when $P_i - P_j = T$, where $P$ is the prefix sum. So while I scan, I look up how many earlier prefixes equal $P_i - T$ in a hash map. For the count, the map stores how often each prefix appeared. For the longest window, the map stores only the earliest index of each prefix, because the earliest start gives the longest window ending at `i`.
- **Gift pair (Part 5):** This is two-sum. Scan the catalog and look up `budget - price` in a map from price to item id. The map only holds earlier items, so an item never pairs with itself.

**Why it is optimal:**

Every part must read its whole input at least once, because any unread price, cart line or revenue value could change the answer. That gives a lower bound of $\Omega(L)$, $\Omega(n)$ or $\Omega(m)$, and each method meets it with a single pass. For range queries, $O(1)$ per query is clearly the best possible, and the $O(n)$ build is forced by the read bound. Hashing gives expected $O(1)$ lookups. In a comparison-only model, two-sum needs $\Omega(m \log m)$, so the hash map is what makes linear time possible.

**Complexity:**

| Part | Time | Space |
| --- | --- | --- |
| Checkout with promotions | $O(L)$ | $O(D)$ for $D$ distinct items in the cart |
| Prefix build, then each query | $O(n)$, then $O(1)$ | $O(n)$ |
| Count and longest exact-target window | $O(n)$ expected | $O(n)$ |
| Gift pair | $O(m)$ expected | $O(m)$ |

**Variants:**

1. **Floating prices:** Convert each price string once with `Decimal` and half-up rounding (`price_to_cents`). Never parse it with `float`, because `0.1 + 0.2` is not exactly `0.3` in binary.
2. **Percent coupons:** Compute the discount in integers as `(total * p + 50) // 100`, which rounds half up for non-negative totals. Subtract it from the promoted total. The order of operations (promotions first, coupon second) is a business rule, so confirm it.
3. **Range updates:** A prefix array costs $O(n)$ per update, so switch to a Fenwick tree (binary indexed tree). It gives $O(\log n)$ point updates and $O(\log n)$ range queries. A segment tree also works and supports range updates with lazy propagation.
4. **At-most budget windows with non-negative values:** Use a sliding window. Grow the right end, and shrink the left end while the sum exceeds $T$. Each index enters and leaves once, so the cost is $O(n)$ time and $O(1)$ space. This trick fails with negative values, because shrinking the window could then raise the sum.

**Follow-ups:**

1. **Top k best sellers:** Keep a hash map of units sold per item. For a batch answer, use a heap of size $k$ for $O(U \log k)$ over $U$ distinct items (`top_k_sellers`). For a live stream with many queries, keep a count map plus an ordered structure keyed by count. For very large streams, a Count-Min Sketch with a small heap gives approximate heavy hitters in fixed memory.
2. **A catalog of 100 million items:** Shard the catalog by a hash of the item id across a key-value store. A checkout touches only the items in the cart, so it makes $D$ lookups that can run as one batched read. Cache popular items close to the checkout service. Daily revenue can live in a time-series table, and prefix sums can be stored per shard and per day so a range query sums a few precomputed rows.
3. **Exact money arithmetic:** Store every amount in integer minor units, and convert from strings with `Decimal` at the edge. Round only at defined points, such as once per discount, and state the rounding mode. Rounding each line separately can differ by a cent from rounding the total, so pick one rule and test it. Python integers do not overflow, but a Java or C++ version needs 64-bit integers for totals.
4. **Testing:** Write unit tests for each example, for empty carts and arrays, for ties and for large values. Add randomized tests that compare the fast code against a quadratic brute force, which `test_solution.py` does with fixed seeds. Add property tests, such as "merging cart lines never changes the total" and "a promotion never raises the price".
5. **Two promotions on one item:** The customer should usually get the better one, so compute the price under each rule and take the minimum. If promotions can stack, the order changes the price, so the store needs an explicit priority. For a few rules, trying each order is cheap. For general bundle deals across items, the problem becomes an integer program, and a dynamic program over quantities is the usual practical answer.

**Pitfalls:**

- Forgetting to seed the prefix map with `{0: 1}` (or `{0: -1}` for the longest window) misses every window that starts on day 0.
- Overwriting the earliest index in the longest-window map shortens the answer. Use `setdefault` so the first index stays.
- Using a sliding window on Part 4 gives wrong counts once refunds make values negative.
- Applying the promotion per cart line, before merging, misses discounts and overcharges the customer. Under "buy 2, get 1 free", a cart of `[("cable", 2), ("cable", 1)]` must cost 2 units, not 3.
- Pairing an item with itself in two-sum when its price is exactly half the budget. Look up before you insert.
- Off-by-one in inclusive ranges. With `prefix` of length $n + 1$, the formula is `prefix[r + 1] - prefix[l]`.
- Using floats for money, and rounding at different points in different code paths.

**Note on the source:** The record has no statement, no examples and no follow-up list. Every example here was written for this bank and checked by the tests, so no source example needed correction.

**How to say it in the interview:**

1. "The prompt is open, so I want to fix the data model first. I will keep money in integer cents, and I will merge repeated cart lines before pricing."
2. "Checkout is a single pass with a hash map. For a buy-k-get-one-free deal, I split the quantity into groups of k plus one and charge k units per group."
3. "For revenue over a range of days, I precompute prefix sums once. Each query is then one subtraction, so it runs in constant time."
4. "To count runs with an exact total, I note that a run sums to T when two prefix sums differ by T. A hash map of earlier prefix sums turns the quadratic scan into one linear pass, and it still works with refunds."
5. "If past days can change, I swap the prefix array for a Fenwick tree, which makes both updates and queries logarithmic."
6. "I will test with the examples, empty input and ties, and then with a seeded random comparison against the brute force."
