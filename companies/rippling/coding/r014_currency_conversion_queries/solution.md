# r014: Currency conversion queries (solution)

**Clarifying questions:**

- Does every rate also work backward at `1 / rate`? The source assumes that it does. This choice also decides how the follow-up behaves.
- Do all rates agree with each other? I assume that they do, because otherwise the answer depends on the chain.
- What is the answer for a currency that appears in no rate, when source and target are equal? I return `-1`, as the code in the source does.
- Do all queries arrive together, and can rates change between them?
- For the maximum, may I pass through the same currency twice?

**Brute force:** Treat each currency as a node, and follow every chain that repeats no currency until one reaches the target. A dense graph has exponentially many such chains. The work is wasted here, because agreeing rates give the same product on every chain.

The source uses one BFS per query, which is a correct first answer. It costs $O(V + E)$ per query, where $V$ counts currencies and $E$ counts rates. With $10^4$ rates and $10^4$ queries, that can reach about $10^8$ steps, which is slow in Python.

**Optimal approach:** Build a graph with an edge from `A` to `B` at rate $r$ and an edge from `B` to `A` at rate $1/r$. A chain of exchanges multiplies its rates.

The key insight is that one search can serve every query. Pick any currency in a connected group and call it the root. Let $p(X)$ be the number of root units that one unit of $X$ buys. Selling `source` for the root and then buying `target` gives:

$$\text{answer} = \text{amount} \cdot \frac{p(\text{source})}{p(\text{target})}$$

1. Run one BFS per group. When 1 `node` buys $p$ root units and also buys $r$ of `neighbor`, one `neighbor` is worth $p / r$ root units.
2. Store the group id and the price for each currency.
3. For each query, return `-1` if a currency is unknown or the group ids differ. Otherwise use the formula.

A long chain needs extra care. After about 35 exchanges at a rate of $10^9$, a running product passes the largest double, near $1.8 \times 10^{308}$. The code stores each price as a pair $(m, e)$ that means $m \cdot 2^e$, using `math.frexp`. The exponent is a Python integer, so it cannot overflow. In an interview, plain doubles are fine if you say this out loud.

**Why it is optimal:** Agreeing rates mean that each currency has a hidden value, and a rate is the ratio of two values. The product along any chain then cancels to `value(source) / value(target)`, so the BFS tree gives the same answer as any other chain. For the lower bound, take rates that form one chain and ask about its two ends. Changing any one rate changes the answer, so a correct method must read all $E$ rates. It must also write $Q$ answers. That gives $\Omega(E + Q)$ on such inputs, and this method matches it in expected time.

**Complexity:** Every currency comes from a rate, so $V \le 2E$. Hash operations count as expected constant time.

| Function | Time | Space beyond the input |
|---|---|---|
| BFS per query (page) | $O(E + Q(V + E))$ | $O(V + E)$ |
| `convert_queries` | $O(E + Q)$ | $O(V + E)$ |
| `RateBook`, one call | amortized $O(\alpha(V))$ | $O(V)$ in total |
| `find_conflict` | $O(E \, \alpha(V))$ | $O(V + E)$ |
| `max_amount`, rates conflict or are one-way | exponential in the worst case | $O(V + E)$ |
| `max_amount_with_reuse`, one-way | $O(VE)$ plus $O(E \log E)$ for a sort | $O(V + E)$ |

Here $\alpha$ is the inverse Ackermann function, which grows extremely slowly. On one laptop, a chain of $10^4$ rates with $10^4$ queries took about 0.03 seconds in `convert_queries`.

**Variants:**

1. **Rates keep arriving:** `RateBook` is a union-find in which each currency stores its price in units of its parent. When 1 `source` buys $r$ `target`, the two roots satisfy $\text{price}(A_{root}) = r \cdot p(\text{target}) / p(\text{source})$, measured in units of the other root. The smaller group goes under the larger one. `_find` shortens the path with a loop, starting from the root side.
2. **Conflicting rates:** `find_conflict` adds the rates in order. If both currencies are already in one group, it compares the new rate with the implied rate. It uses a relative tolerance, because rates such as `1 / 0.9` are already rounded.

**Follow-ups:**

1. **Largest amount:** Settle the rule first, because the two readings need different algorithms.
   - **Each currency at most once:** This matches the candidate's remark about backtracking. Run a DFS from the source. Mark a currency when you enter it, unmark it when you leave, and keep the best product at the target. A plain visited set without the unmarking step is wrong, because it blocks later chains that use the same currency.
   - **Cost of that search:** A complete graph on $V$ currencies has about $e \cdot (V-2)!$ chains. On one laptop, 10 currencies with random quotes for every pair took about 0.1 seconds, and 11 took about 1.2 seconds. A DP over subsets takes $O(2^V V^2)$ time and is better from roughly that size up to about 20 currencies.
   - **Why no fast method is expected:** Take any undirected graph and write the two records `u v 2` and `v u 2` for each edge. Every exchange can now double the money. The best chain reaches $2^{V-1}$ exactly when a chain visits every node once, which is the Hamiltonian path problem with fixed ends. The task is therefore NP-hard.
   - **Reuse allowed, one-way rates:** The largest product is the smallest sum of $-\log(\text{rate})$. A rate above 1 gives a negative cost, so use Bellman-Ford and not Dijkstra. The code runs Bellman-Ford directly on scaled products. Sums of logarithms lose accuracy on long chains, because their rounding error grows with the size of the sum. An early version of this code then reported a break-even loop of 1,000 exchanges as a gain. If a loop gains, can be reached from the source and can reach the target, the amount has no limit.
   - **Reuse allowed, two-way rates:** No search for the best chain is needed. If all rates in the group agree, the base answer is the maximum. If any rate conflicts, some loop has a product $p \ne 1$. Walking it one way gives $p$ and the other way gives $1/p$, so one direction gains and the answer is infinite.
2. **When the maximum differs from the base answer:** It differs only when rates conflict or work one way. With agreeing two-way rates, every chain gives the same product. Say this early, because it shows that the follow-up silently changes an assumption. `max_amount` uses it too, and returns the base answer without a search when it finds no conflict.
3. **Many queries or changing rates:** The price table answers a query with two lookups. Build it once, give it a version number and share a read-only copy with every server. New agreeing rates fit `RateBook`. Union-find cannot change or remove a rate, so rebuild the affected group and swap in the new table. Each query then sees one consistent version.
4. **Real payroll money:** Use `decimal.Decimal` for amounts and rates, and never a float. Keep full precision during the conversion, and round once at the end to the smallest unit of the target currency. JPY has no decimal places, and USD has two. Store the rate, its timestamp and the rounding rule with each payment, so that an audit can repeat the result. Also expect that converting there and back may not return the exact starting amount.
5. **Fees:** A percentage fee multiplies each rate by a factor such as 0.99. The backward rate is then no longer the exact inverse, so treat the two directions as separate one-way rates. Longer chains now cost more, and the maximum becomes the natural question. A flat fee makes the result depend on the amount, so one price per currency is not enough. Without gaining loops, a search that keeps the largest amount held in each currency still works, because more money before an exchange never gives less after it.

**Pitfalls:**

- Forgetting the backward edge, or giving it $r$ where $1/r$ is needed.
- Checking `source == target` before checking that the currency is known.
- Comparing prices from two groups without comparing the group ids. The result is a number that means nothing.
- Dividing the wrong way. Test one forward query and one backward query, because a flipped formula fails at once.
- Writing a recursive DFS. A chain of $10^4$ currencies passes Python's default recursion limit of 1000, so the code uses a queue or an explicit stack.
- Using Dijkstra or a greedy choice for the maximum. With `A B 0.9`, `A C 0.5` and `C B 3`, the poor first exchange leads to the best total of 1.5.
- Comparing floats with `==` when checking for conflicts.
- Calling any rise in a loop a gain. Rounding alone can cause a tiny rise, so the comparison needs a tolerance.

**How to say it in the interview:**

1. "I will confirm three rules first. Rates also work backward, all rates agree, and an unknown currency gives -1."
2. "Currencies are nodes and rates are two-way edges. A conversion is a chain, and its rates multiply."
3. "A BFS per query is correct, but it repeats work. With agreeing rates every chain gives the same product, so I can price each currency against one root and reuse that."
4. "One pass over the graph builds the prices. Each query is then two lookups and one division, for $O(E + Q)$ in total. I will trace USD to JPY, JPY to USD and an unknown GBP."
5. "For the maximum, may I hold a currency twice? If not, I backtrack over chains, which is exponential but fine for a few currencies. If so, I use Bellman-Ford on the products, and I report a gaining loop as unlimited."
6. "The maximum matters only when quotes conflict or work one way. If they all agree, it equals the first answer."

**Related practice problem:** The source names Evaluate Division.

**Source example check:** The code prints `1440.0`, `2.2222222222` and `-1` for the source example, which matches the source.
