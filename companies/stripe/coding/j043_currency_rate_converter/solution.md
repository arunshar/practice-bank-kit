# j043 solution: Currency exchange rate converter

**Clarifying questions:**

- May I use a record backward at `1 / rate`? I assume yes from phase 2 on.
- If both directions are recorded, which one wins? I use the recorded rate, because buy and sell prices can differ.
- Does best mean the most target units? I assume yes.
- Can a chain visit a currency twice? I assume no. Otherwise a profitable loop makes the best rate infinite.
- What should I return when no conversion exists? I return `None`, because 0 and -1 could be mistaken for numbers.
- Do you want a rate as a float, or an exact money amount? I use floats for rates and round money only once.

**Brute force:**

Phases 1 and 2 can scan all records for each query in $O(E)$ time. Phase 4 can use depth-first search with a visited set to list every chain without a repeated currency. A graph where every pair trades has more than $(V-2)!$ such chains, so this works only for a handful of currencies. It is still a good first answer in the interview, because it is short and correct. The tests use it with exact fractions as the reference.

**Optimal approach:**

*Phase 1.* Store the rates in a dictionary of dictionaries, `rates[from][to]`. A lookup takes $O(1)$ expected time.

*Phase 2.* Look up the pair, then look up the opposite pair and return its inverse. This logic becomes one function, `_quote`, and every later phase calls it. The rule for inverses then lives in one place.

*Phase 3.* Start with the quote for the pair itself. For each currency that trades with the source, multiply the first quote by the quote from there to the target, and keep the maximum.

*Phase 4.* Treat each currency as a node and each quote as a directed edge. The logarithm turns a product into a sum and keeps the order of positive numbers. The largest product of rates is therefore the smallest sum of $-\log(\text{rate})$, which is a shortest path problem.

The key insight is that a rate above 1 gives a negative edge cost. Inverses make this common, because a rate and its inverse cannot both be below 1. Dijkstra is therefore unsafe here, and the code uses Bellman-Ford.

1. Drop edges into the source and edges out of the target, because a chain without repeats never uses them.
2. Keep only edges that lie on some walk from source to target. Two breadth-first searches find them. If the target is not reached, return `None`.
3. Scan all edges again and again, and lower a cost whenever an edge offers a better one. Stop when a scan changes nothing.
4. Walk the parent pointers back from the target to get the route.
5. If the parent pointers form a loop, some loop gains money, and the shortest path costs no longer describe chains without repeats. Switch to dynamic programming over (set of visited currencies, last currency) for this case.

Step 5 is needed for correctness, and it is easy to miss. The four example records already contain a gaining loop. USD to EUR to GBP earns 0.72, and selling GBP back at 1 / 0.7 gives about 1.029 USD.

**Why it is optimal:**

*Phases 1 and 2* take constant expected time, which no method can beat by more than a constant factor. *Phase 3* checks every allowed middle currency, so it cannot miss the best one.

*Phase 4 without a gaining loop is correct.* Removing a loop from a chain never lowers its product, so some best chain has no repeats and at most $V-1$ exchanges. After $k$ scans, each Bellman-Ford cost is at least as good as the best chain with $k$ exchanges, apart from a small tolerance. So $V-1$ scans are enough.

*Phase 4 with a gaining loop is correct.* Two partial chains with the same visited set and the same last currency can be extended in exactly the same ways. Only the better one can matter, so the table keeps one per state.

*The exponential case has a reason.* Take one-way records that all have the rate 2. A chain without repeats earns $2^{V-1}$ exactly when it visits every currency. Finding such a chain is the Hamiltonian path problem, which is NP-complete. A polynomial method for this case would therefore prove P = NP.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| `direct_rate`, `two_way_rate`, `set_rate` | $O(1)$ expected | $O(1)$ |
| `one_stop_rate` | $O(\deg(\text{source}))$ | $O(1)$ |
| `best_rate`, no gaining loop | $O(VE)$ worst case plus $O(E \log E)$ for sorting | $O(V + E)$ |
| `best_rate`, gaining loop | $O(2^V V^2)$ steps with $V \le 15$ | $O(2^V V)$ states |

Each state also stores its route as a tuple of at most $V$ entries. The converter itself uses $O(V + E)$ space. On one laptop, 20,000 random one-way records over 5,000 currencies without a gaining loop took about 0.05 seconds. The dynamic programming case with 15 fully connected currencies took about 0.1 seconds. A hand-made worst case for Bellman-Ford would take much longer.

**Variants:**

1. **One-way records:** `_linked` holds the currencies that one exchange can reach. With `allow_inverse=False`, it leaves out the backward links, and `_quote` skips the inverse.
2. **Limited number of exchanges:** Keep the best cost of each currency after at most $j$ exchanges, and build round $j$ only from round $j-1$. Updating in place would let one round use two exchanges. The cost is $O(k(V + E))$ for a limit of $k$. For different currencies, a limit of 2 gives the same answer as phase 3.
3. **Repeats allowed:** Keep the edges into the source and out of the target this time. Every edge that is left lies on a walk from source to target, so any gaining loop makes the rate infinite. Without one, the Bellman-Ford cost is the answer.
4. **Find a money machine:** Start every currency at cost 0. This has the same effect as an extra node with a free edge to every currency, so loops in all parts of the graph are found.
5. **Money in minor units:** Multiply the integer amount by the exact decimal rate and by $10^{t-s}$, where $s$ and $t$ are the digit counts of the source and the target. Round once at the end. For 1099 cents at 149.5, the exact result is 1643.005 yen, so the answer is 1643.

**Follow-ups:**

1. **Choice of algorithm:** Breadth-first search finds the fewest exchanges, which need not be the best rate. Dijkstra needs edge costs of at least 0, so it is right only when every usable rate is at most 1. Bellman-Ford accepts rates above 1 and also detects gaining loops. If all records agree with each other, every chain gives the same rate, and one plain graph search is enough.
2. **A loop that makes a profit:** With repeats allowed, the best rate is infinite, so the question needs a rule. This bank forbids repeats. Other sensible rules limit the number of exchanges or reject the rate set. On a real platform, a large gain usually points to stale or wrong data, so I would raise an alert and stop quoting the pairs in the loop.
3. **Money types:** A float cannot store 0.1 exactly, and small errors add up over many ledger entries. I would store integer minor units with a currency code, and store rates as decimals with a fixed scale. The number of minor digits differs by currency, such as 2 for USD and 0 for JPY. Round once at the end, write the rounding rule down, and book the rounding difference so that the ledger balances.
4. **Many queries and frequent updates:** Build an immutable snapshot of all rates with a version number, and swap it in at once. Each query then uses one consistent set. Cache results by (version, source, target). The number of world currencies is small, so a background job can compute all pairs for each snapshot. A limit of two or three exchanges keeps that job fast and matches real trading, where each exchange costs a fee.
5. **Safe use in a payment:** Create a quote object with an ID, the rate, the snapshot version and an expiry time, and charge the customer with that quote. A percentage fee multiplies each rate by a factor such as 0.99, so the same algorithm works. A fixed fee makes the best route depend on the amount, so the logarithm method no longer applies. An idempotency key stops a retry from converting the money twice.
6. **Tests:** Compare with a brute force on small random graphs that uses exact fractions. Check that the returned route repeats nothing and earns the stated rate. Add fixed cases for no route, the same currency, both directions recorded, a break-even loop and a gaining loop.

**Pitfalls:**

- Depth-first search with one global visited set is wrong. The visited set must belong to the current chain, or a better chain through the same currency is lost.
- Dijkstra gives wrong answers with no error when a rate is above 1.
- Bellman-Ford alone can loop forever, or return a chain with repeats, when a loop gains.
- Updating both directions on each write hides a real sell price behind a computed inverse.
- A rate and its inverse can multiply to slightly more than 1 in floats. Without a tolerance, this looks like a profit.
- Testing `if rate:` treats a rate that rounded down to 0.0 as missing. Compare with `None`.
- Rounding after every exchange adds an error at every step.
- In Python, `1e300 * 1e200` gives `inf` with no error. The code multiplies mantissas and exponents apart, so it raises `OverflowError` only when the final answer is too large.

**How to say it in the interview:**

1. "I will store the rates in a nested dictionary, so phase 1 is one lookup. Can I confirm that a later record replaces an earlier one?"
2. "For phase 2, I add one quote function that falls back to the inverse. Every later phase will call it."
3. "For phase 3, I try each currency that trades with the source and keep the best product. I will run it on the small example before I move on."
4. "For phase 4, currencies are nodes and quotes are edges. A depth-first search that tries every chain is correct and short, and it is fine for a few currencies."
5. "To go faster, I take the negative log of each rate, so the best product becomes a shortest path. Rates can be above 1, so I need Bellman-Ford and not Dijkstra."
6. "A loop that gains money needs a rule. I forbid repeated currencies, and I will test that case, a missing route, and the same currency on both sides."

If time is short, finish phase 4 with the depth-first search and explain step 5 in words. A working simple version of all four phases is worth more than a fast version of one.

**Source check:** The source gives no example, so no source output could be checked. Its visible topic tags are graph, breadth-first search, depth-first search and hash map, which suggests that a graph search is an accepted answer for phase 4.
