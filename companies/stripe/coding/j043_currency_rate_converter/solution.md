# j043 solution: Currency exchange rate converter

**Clarifying questions:**

- How precise should the answer be? I use floats for rates and round money only once.
- Can the string repeat a pair? If it can, I let the later entry win.
- Is the format always valid? I raise an error for a bad entry, because a silent skip would hide a missing rate.
- What is the rate from USD to USD? I return 1.0.
- If both directions are listed, which one wins? I use the listed rate, because buy and sell prices can differ.
- Can a chain visit a currency twice? I assume no. Otherwise a profitable loop makes the best rate infinite.
- What should I return when no conversion exists? I return `None`. The value -1 is also allowed, but a caller could use it in a product by mistake.

**Brute force:**

Phase 1 can scan all $E$ entries for each query in $O(E)$ time. Phase 4 can use depth-first search with a visited set to list every chain without a repeated currency. A graph where every pair trades has more than $(V-2)!$ such chains, so this works only for a handful of currencies. It is still the answer that the source expects first, because it is short and correct. The tests use it with exact fractions as the reference.

**Optimal approach:**

*Phase 1.* Split the string at the commas and then at the colons. Store the rates in a dictionary of dictionaries, `rates[from][to]`. Look up the pair, then look up the opposite pair and return its inverse. This logic is one function, `_quote`, and every later phase calls it. The rule for inverses then lives in one place.

*Phase 2.* Return the quote for the pair when it exists. Otherwise try each currency that trades with the source, and multiply the first quote by the quote from there to the target. I keep the largest product, so the answer does not depend on the order of the entries.

*Phases 3 and 4.* Treat each currency as a node and each quote as a directed edge. The logarithm turns a product into a sum and keeps the order of positive numbers. The largest product of rates is therefore the smallest sum of $-\log(\text{rate})$, which is a shortest path problem.

A rate above 1 gives a negative edge cost. Inverses make this common, because a rate and its inverse cannot both be below 1. Dijkstra is therefore unsafe here, and the code uses Bellman-Ford.

1. Drop edges into the source and edges out of the target, because a chain without repeats never uses them.
2. Keep only edges that lie on some walk from source to target. Two breadth-first searches find them. If the target is not reached, return `None`.
3. Scan all edges again and again, and lower a cost whenever an edge offers a better one. Stop when a scan changes nothing.
4. Walk the parent pointers back from the target to get the route.
5. If the parent pointers form a loop, some loop gains money, and the shortest path costs no longer describe chains without repeats. Switch to dynamic programming over (set of visited currencies, last currency) for this case.

Step 5 is needed for correctness, and it is easy to miss. The Phase 3 example of the source already contains a loop that gains. EUR to GBP to CAD earns 0.88 x 1.7 = 1.496, and selling CAD back at 1 / 1.45 gives about 1.032 EUR. Bellman-Ford alone has no finite answer there when loops are allowed.

**Why it is optimal:**

*Phase 1* takes constant expected time, which no method can beat by more than a constant factor. *Phase 2* checks every allowed middle currency, so it cannot miss one.

*Phase 4 without a gaining loop is correct.* Removing a loop from a chain never lowers its product, so some best chain has no repeats and at most $V-1$ exchanges. After $k$ scans, each Bellman-Ford cost is at least as good as the best chain with $k$ exchanges, apart from a small tolerance. So $V-1$ scans are enough.

*Phase 4 with a gaining loop is correct.* Two partial chains with the same visited set and the same last currency can be extended in exactly the same ways. Only the better one can matter, so the table keeps one per state.

*The exponential case has a reason.* Take one-way entries that all have the rate 2. A chain without repeats earns $2^{V-1}$ exactly when it visits every currency. Finding such a chain is the Hamiltonian path problem, which is NP-complete. A polynomial method for this case would therefore prove P = NP.

**Complexity:** Let $L$ be the length of the string, $V$ the number of currencies and $E$ the number of entries. A code counts as a short key.

| Method | Time | Extra space |
|---|---|---|
| constructor | $O(L)$ expected | $O(V + E)$ for the stored rates |
| `getRate` in Phase 1, `set_rate` | $O(1)$ expected | $O(1)$ |
| `getRate` in Phase 2 | $O(\deg(\text{source}))$ | $O(1)$ |
| `getRate` in Phases 3 and 4, no gaining loop | $O(VE)$ worst case plus $O(E \log E)$ for sorting | $O(V + E)$ |
| `getRate` in Phases 3 and 4, gaining loop | $O(2^V V^2)$ steps with $V \le 15$ | $O(2^V V)$ states |
| depth-first search over all chains | exponential in $V$ | $O(V)$ |

In the gaining case, $V$ counts only the currencies that can lie between source and target. Each state also stores its route as a tuple of at most $V$ entries. On one laptop, 20,000 random one-way entries over 5,000 currencies without a gaining loop took about 0.04 seconds. The dynamic programming case with 15 fully connected currencies took about 0.14 seconds. A hand-made worst case for Bellman-Ford would take much longer.

**Variants:**

1. **One-way rates:** `_linked` holds the currencies that one exchange can reach. With `allow_inverse=False`, it leaves out the backward links, and `_quote` skips the inverse.
2. **Limited number of exchanges:** Keep the best cost of each currency after at most $j$ exchanges, and build round $j$ only from round $j-1$. Updating in place would let one round use two exchanges. The cost is $O(k(V + E))$ for a limit of $k$.
3. **Repeats allowed:** Keep the edges into the source and out of the target this time. Every edge that is left lies on a walk from source to target, so any gaining loop makes the rate infinite. Without one, the Bellman-Ford cost is the answer.
4. **Find a money machine:** Start every currency at cost 0. This has the same effect as an extra node with a free edge to every currency, so loops in all parts of the graph are found.
5. **Money in minor units:** Multiply the integer amount by the exact decimal rate and by $10^{t-s}$, where $s$ and $t$ are the digit counts of the source and the target. Round once at the end. For 1099 cents at 149.5, the exact result is 1643.005 yen, so the answer is 1643.

**Follow-ups:**

1. **A loop that makes a profit (arbitrage):** A loop gains when its rates multiply to more than 1, which means that its costs $-\log(\text{rate})$ add up to less than 0. Bellman-Ford finds such a negative cycle, because a cost still falls in scan number $V$. `find_gain_loop` returns the loop. A small example is USD to EUR at 0.9, EUR to GBP at 0.8 and GBP to USD at 1.5, which gives 1.08. The best rate then needs a rule. This bank forbids repeated currencies. On a real platform, a large gain usually points to stale or wrong data, so I would raise an alert and stop quoting the pairs in the loop.
2. **Exact numbers:** `Decimal` stores 0.85 exactly, and so does an integer scaled by 10,000, which is 8,500. Two details matter. A product of two scaled integers has the scale 100,000,000, so I divide by 10,000 once and round by a fixed rule. An inverse such as 1 / 0.85 has no finite decimal form, so neither type stores it exactly. I keep the original rate and divide the final amount by it. Money itself stays in integer minor units with a currency code, and I round once at the end.
3. **Rates that change every second:** Each rate gets a timestamp and a time to live. An expired rate is not used, so the query falls back to another path or returns `None`. I build an immutable snapshot of all rates with a version number, and I swap it in at once. Each query then sees one consistent set. A cached result carries the snapshot version, so a new version makes old results invalid without a search through the cache.
4. **Millions of requests:** I cache popular pairs such as USD to EUR by (version, source, target). The number of world currencies is small, so a background job can compute all pairs for each snapshot and serve them from a table. A limit of two or three exchanges keeps that job fast and matches real trading, where each exchange costs a fee. The service keeps no state besides the snapshot, so I can add servers.
5. **Choice of algorithm:** Breadth-first search finds the fewest exchanges, which need not be the best rate. Dijkstra needs edge costs of at least 0, so it is right only when every usable rate is at most 1. Bellman-Ford accepts rates above 1 and also detects gaining loops. If all entries agree with each other, every chain gives the same rate, and one plain graph search is enough.
6. **Safe use in a payment:** Create a quote object with an ID, the rate, the snapshot version and an expiry time, and charge the customer with that quote. A percentage fee multiplies each rate by a factor such as 0.99, so the same algorithm works. A fixed fee makes the best route depend on the amount, so the logarithm method no longer applies. An idempotency key stops a retry from converting the money twice.
7. **Tests:** Compare with a brute force on small random graphs that uses exact fractions. Check that the returned route repeats nothing and earns the stated rate. Add fixed cases for an unknown currency, no connection, the same currency, a longer path that wins, both directions listed, a break-even loop and a gaining loop.

**Pitfalls:**

- In Phase 2, do not compare the direct rate with the middle currencies. The rule uses the direct rate whenever it exists.
- Depth-first search with one global visited set is wrong. The visited set must belong to the current chain, or a better chain through the same currency is lost.
- Dijkstra gives wrong answers with no error when a rate is above 1.
- Bellman-Ford alone can loop forever, or return a chain with repeats, when a loop gains.
- Storing the inverse on each write can hide a real sell price behind a computed one.
- A rate and its inverse can multiply to slightly more than 1 in floats. Without a tolerance, this looks like a profit.
- Testing `if rate:` treats a rate that rounded down to 0.0 as missing. Compare with `None`.
- Rounding after every exchange adds an error at every step.
- In Python, `1e300 * 1e200` gives `inf` with no error. The code multiplies mantissas and exponents apart, so it raises `OverflowError` only when the final answer is too large.

**How to say it in the interview:**

1. "I will parse the string into a nested dictionary, so Phase 1 is one lookup. If only the opposite pair exists, I return its inverse. Can I confirm that a later entry replaces an earlier one?"
2. "For Phase 2, I keep the direct rate if there is one. Otherwise I try each currency that trades with the source."
3. "For Phase 3, currencies are nodes and quotes are edges in both directions. A depth-first search with a visited set tries every chain and keeps the best product."
4. "That code also answers Phase 4. Its cost is exponential, because it lists every chain. I accept that for a few currencies, and I will say so."
5. "To go faster, I take the negative log of each rate, so the best product becomes a shortest path. Rates can be above 1, so I need Bellman-Ford and not Dijkstra."
6. "This works only when no loop gains money. I forbid repeated currencies, and I will test that case, a missing route, and the same currency on both sides."

If time is short, finish Phase 4 with the depth-first search and explain step 5 in words. A working simple version of all four phases is worth more than a fast version of one.
