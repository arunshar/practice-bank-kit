# r017: Largest amount after two days of currency conversions, solution

The source is only a cut-off summary, so the signature and all examples come from this bank. The summary names a graph and a depth-first search. The solution below fits that hint, and it uses a queue in place of recursion.

**Clarifying questions:**

- Must I end in the starting currency? I assume yes.
- Does a pair also work in reverse at `1 / r`? I assume yes. If not, the problem needs a different method.
- Do the rates within one day agree with each other? I assume yes, so a loop within a day cannot create money.
- May I skip a day? I assume yes, so the answer is at least 1.0.
- What happens if the start appears in no pair? I return 1.0.

**Brute force:** Try every route without a repeated currency on day 1. From the end of each route, try every such route on day 2, and keep the best amount that ends in `initial`. A graph can hold exponentially many such routes, so the time is exponential in the number of currencies in the worst case. The tests use this method as a check on small inputs.

**Optimal approach:** Treat each day as a graph. Currencies are nodes, and each pair gives one edge with rate `r` and one reverse edge with rate `1 / r`.

The key insight is that the route within a day does not matter, because consistent rates give the same amount on every route. One visit per currency is therefore enough. The only real choice is which currency `c` to hold overnight.

1. Search the day 1 graph from `initial`. Let $d_1(c)$ be the units of `c` that 1.0 `initial` buys on day 1.
2. Search the day 2 graph from `initial` in the same way to get $d_2(c)$.
3. On day 2, 1 unit of `c` buys $1 / d_2(c)$ units of `initial`, because the reverse trip is allowed.
4. Return the largest $d_1(c) / d_2(c)$ over every `c` that both searches reach.

The start itself has $d_1 = d_2 = 1$, so the choice to do nothing is already included. The second search also starts from `initial`, which avoids a separate day 2 search from each overnight currency.

**Why it is optimal:** Any plan holds some currency `c` overnight. Its day 1 part yields exactly $d_1(c)$ and its day 2 part yields exactly $1 / d_2(c)$, because all routes agree. The maximum over `c` therefore covers every plan.

The running time is also the best possible up to a constant factor. Consider $n$ currencies where day 1 links the start to each one and day 2 links each one back. Raising any single rate enough would change the answer. A correct algorithm must therefore read all of the rates, which takes $\Omega(P)$ time for $P$ pairs.

**Complexity:** Let $P_1$ and $P_2$ be the pair counts. The time is $O(P_1 + P_2)$ and the space is $O(P_1 + P_2)$, counting each dictionary operation as constant time.

**Variants:**

1. **One-way pairs:** Routes now differ, so one visit is not enough. I take the logarithm of each rate, which turns products into sums. Bellman-Ford then finds the largest sum for each currency.
   - Without a gaining loop, a best route repeats no currency. With $V$ currencies, $V - 1$ rounds are then enough.
   - After those rounds, a pair that still improves its target by more than the tolerance is fed by a gaining loop. Its target and everything reachable from it are unlimited.
   - Day 2 starts from all of the day 1 results at once, and it also carries over the unlimited currencies. The answer is `math.inf` only if `initial` is in the unlimited set at the end.
   - The time is $O(V_1 P_1 + V_2 P_2)$ in the worst case, where $V_i$ counts the currencies seen by that day. That is slow for a long chain of 100,000 pairs, so variant 1 has a smaller input limit. The space is $O(V_2 + P_1 + P_2)$.
2. **Many days and any final currency:** Keep a map from each currency to the most of it that you could hold now. These entries are alternatives, and you hold only one of them. Each day, split the currencies into connected groups. Value every current holding of a group in one anchor currency, take the best, and convert that value into each member. The time is linear in the total input when the set of held currencies is counted for each day. That gives $O(\sum_i P_i + \sum_i V_i)$.
3. **Show the plan:** Each search also stores the previous currency on the route. Walk back from the best overnight currency on day 1 and reverse that list. The day 2 links already point from the overnight currency to the start, so they are read in order. The time stays linear.
4. **Check the rates:** Give each connected group a starting currency and compute the units of every member. Then check that every pair matches those numbers within the tolerance. If all pairs match, the rate from `a` to `b` is `units[b] / units[a]`, so all routes agree. The time is linear.
5. **Every starting currency:** Compute $u_1(c)$ and $u_2(c)$, the units of `c` per anchor of its group on each day. For a start `s`, the answer is the largest $\frac{u_1(c)/u_1(s)}{u_2(c)/u_2(s)}$ over the currencies that share both groups with `s`. This equals the largest $u_1(c)/u_2(c)$ for that pair of groups, divided by $u_1(s)/u_2(s)$. One maximum per pair of groups serves all starts, so the total time is linear.

**Follow-ups:**

1. **Buy and sell prices:** I would store each direction as its own one-way pair with its own rate. The reverse is then worth less than `1 / r`, so routes differ and the one-way variant applies. If every rate were at most 1, all the negated logarithms would be nonnegative and Dijkstra's algorithm would work. Real rates do not satisfy that, so I use Bellman-Ford.
2. **Fees:** A percentage fee multiplies each rate by $1 - f$, and it applies in both directions. The one-way method handles it without any other change. A fixed fee makes each step $x \mapsto r(x - k)$, so a pure product no longer describes a route. More money in is still never worse, so I can relax with real amounts and keep the largest amount per currency. The result then depends on the starting amount, and an amount below the fee cannot be converted.
3. **Rates that disagree:** Reversible rates that disagree contain a loop that makes money within one day, because the loop gains in one of its two directions. The answer is then unlimited if that loop can be reached and its money can return to the start. In practice small gaps usually come from rounding or from stale quotes. I would run `rates_agree` with a tolerance that matches the quote precision, and reject or flag the day when it fails.
4. **Floating-point numbers:** Each multiplication adds a relative error of about $10^{-16}$, so even 100,000 steps stay near $10^{-11}$. I compare with a relative tolerance and never test for exact equality. For real money I would use decimals with a written rounding rule per currency, and I would round only when a trade is booked.
5. **Many starts with changing rates:** I would use variant 5 and cache its result with the version of the rates. A new rate affects only the groups it touches, so only those need new work. Readers should use one complete snapshot of a day's rates, so that a query never mixes old and new numbers.
6. **Many days:** Variant 2 answers this. After each day, only the best amount per currency matters, because a larger amount of the same currency is never worse later.

**Pitfalls:**

- Mixing the days gives wrong answers. Day 1 trades must all come before day 2 trades.
- The day 2 value must be divided, because the search from `initial` measures the opposite direction.
- The shared-currency check is needed. A currency that day 2 cannot convert back must be skipped.
- Recursive depth-first search fails on a long chain, because Python's default recursion limit is 1000. The code uses a queue.
- One visit per currency is wrong for one-way pairs, where a longer route can be better.
- A visited set hides a gaining loop. The one-way variant needs an explicit check.
- A break-even loop such as `r` and `1 / r` can look like a tiny gain in floating point. The check needs a tolerance.

**How to say it in the interview:**

1. "I will confirm three points first. I end in the starting currency, pairs work in reverse, and a day's rates agree with each other."
2. "Each day is a graph, and the brute force tries every route on both days. That is exponential."
3. "The rates agree, so every route within a day gives the same amount. My only choice is the currency I hold overnight."
4. "I search from the start once per day. For each currency that both searches reach, I divide the day 1 amount by the day 2 amount and keep the largest."
5. "This takes linear time, and I must read every rate anyway. I will test a reverse pair, a currency with no way back, and the case where doing nothing is best."
6. "If pairs were one-way, I would switch to Bellman-Ford on logarithms and report loops that make unlimited money."
