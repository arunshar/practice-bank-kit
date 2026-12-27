# u097: solution notes

**Clarifying questions:**

- Does each stair floor round up or down?
- Is the energy in the formula measured before the floor or after it?
- Is holding exactly $(n-m) e_2$ energy enough?
- What happens when the energy is zero on a stair floor?
- How large are $n$ and $c$?
- Do I return the smallest difference only, or also the split?

**Brute force:** Try every $m$ from $0$ to $n$, check that it is valid, and climb the $n-m$ floors one by one. This takes $O(n^2)$ time and $O(1)$ space.

**Optimal approach:** Let $S(m)$ be the stair time and $D(m) = m t_1 - S(m)$.

- **Valid splits:** The rule $m e_1 \ge (n-m) e_2$ is the same as $m (e_1+e_2) \ge n e_2$. So the valid values of $m$ form one block that ends at $n$. When $e_2 = 0$ and $n > 0$, the block starts at $1$ if $e_1 > 0$ and at $n$ if $e_1 = 0$.
- **Key insight:** $D(m)$ never decreases as $m$ grows. The elevator time $m t_1$ does not decrease. Riding one more floor removes one stair floor. It also gives every remaining floor at least as much energy, so no term of $S$ goes up.
- **Search:** $D(n) = n t_1 \ge 0$. Binary search finds the first valid $m$ with $D(m) \ge 0$. The answer is the smaller of $|D(m)|$ at that point and at $m-1$, if $m-1$ is valid.

**Why it is optimal:** Every split left of $m-1$ has $D \le D(m-1) < 0$, so it is no closer to zero than $m-1$. Every split right of $m$ has $D \ge D(m) \ge 0$, so it is no closer than $m$. The two neighbors are therefore enough. This shows that the answer is correct. I do not claim a matching lower bound on the running time.

**Complexity:** The search probes $O(\log n)$ splits, and each probe climbs at most $n$ floors. The total is $O(n \log n)$ time and $O(1)$ space. This is not the fastest method when $\sqrt{c}$ is far below $n$, and follow-up 2 gives a faster probe.

**Variants:**

- **Rounding down:** $\lfloor c/E \rfloor$ also never goes up when $E$ grows. The same search works and only the per-floor cost changes. The code is `min_time_gap_round_down`.

**Follow-ups:**

- **Which split:** Keep the $m$ that gave the gap, and prefer $m-1$ on a tie. No earlier split can tie with $m-1$. If $t_1 > 0$, then $D$ strictly increases. If $t_1 = 0$, then $D = -S$, so $D(m) \ge 0$ means $D(m) = 0$ and $m-1$ is farther from zero. In that case the first $m$ with $D(m) \ge 0$ is already the smallest best split. The code is `best_split`.
- **Very tall building:** Climbing floor by floor is too slow for $n = 10^{12}$. The value $\lceil c/E \rceil$ takes only about $2\sqrt{c}$ different values. The energies form a sequence with step $e_2$, so all floors with the same cost can be added at once. For $c \ge 1$, let the cost be $q+1$ with $q = \lfloor (c-1)/E \rfloor$. The lowest energy with that cost is $\lfloor (c-1)/(q+1) \rfloor + 1$. One probe then takes $O(\min(n, \sqrt{c}))$ time, and the total is $O(\min(n, \sqrt{c}) \log n)$. When $e_2 = 0$, one multiplication is enough. The code is `min_time_gap_large`.

**Pitfalls:**

- You divide by zero when $e_2 = 0$ and $m = 0$. Treat that split as invalid.
- Binary search over $[0, n]$ without the validity boundary can probe negative energy.
- Checking only the first $m$ with $D(m) \ge 0$ misses a closer split at $m-1$.
- Using `math.ceil(c / E)` rounds through a float. Use `(c + E - 1) // E`.
- In Java or C++, the sums can overflow 32-bit integers.

**How to say it in the interview:**

1. "I will confirm the rounding rule, the zero-energy case and the limits."
2. "The valid splits are all $m$ from some point up to $n$, which I can compute directly."
3. "Elevator time never falls as $m$ grows and stair time never rises, so their difference is sorted."
4. "I will binary search for the sign change and compare the two neighbors."
5. "Simulating the stairs gives $O(n \log n)$. I will test $m = n$, zero energy and exactly enough energy."
6. "If $n$ is huge, I can add floors with the same cost together."

**Note on the source:** The source gives no examples or limits, so every test value is my own. Its hints suggest the same kind of search and state $O(n \log n)$. They call the problem monotone. The precise fact is that the signed difference $D$ never decreases, while the absolute difference falls and then rises.
