# s009: Solution

**Clarifying questions:**

- Is it exactly `k` or at least `k`? The assessment says exactly `k`. The answer is the same for both, and variant 1 shows why.
- Is the score the largest chosen value or the sum? It is the largest value.
- Is `k` sure to fit? The source assumes that it does. At most $\lceil n/2 \rceil$ servers fit in a row, and I raise `ValueError` beyond that.
- How large are `n` and the values? The source says that hidden tests check speed, so I plan for $n = 10^5$ and values up to $10^9$.

**Brute force:** Try every set of $k$ indices, reject the sets that contain neighbors, and keep the smallest largest value. There are $\binom{n}{k}$ sets and each check takes $O(k)$ time, so the time is $O(k \binom{n}{k})$. A table over (servers seen, servers chosen) improves this to $O(nk)$ time. That is still about $5 \cdot 10^9$ steps when $n = 10^5$ and $k = n/2$.

**Optimal approach:** Turn the question around. Fix a limit $t$ and ask whether $k$ non-adjacent servers all have a value of at most $t$. This yes or no question is easy, and its answer changes only once as $t$ grows.

1. **Check one limit:** Scan from left to right. When a server has a value of at most $t$, choose it and skip its right neighbor. Otherwise move one step. The limit works when the count reaches $k$.
2. **Search the limits:** Start with `low = min(values)` and `high = max(values)`. Test the middle. If it works, set `high = middle`. If it fails, set `low = middle + 1`. Stop when the two meet, and return `low`.

For `[2, 3, 5, 9]` and `k = 2`, the search tests 5 and it works (servers 0 and 2). It then tests 3, which fails because servers 0 and 1 are neighbors. It tests 4, which also fails, so the answer is 5.

**Why it is optimal:**

*The scan finds the most servers for a limit.* Let the scan choose indices $g_1 < g_2 < \dots$, and let any valid choice under the same limit be $s_1 < s_2 < \dots$. The claim is $g_j \le s_j$ for every $s_j$. It holds for $j = 1$, because the scan takes the first server within the limit. If $g_j \le s_j$, then $s_{j+1} \ge s_j + 2 \ge g_j + 2$. The scan resumes at $g_j + 2$ and takes the first server within the limit, so $g_{j+1}$ exists and $g_{j+1} \le s_{j+1}$. The scan therefore chooses at least as many servers as any other choice.

*The limits split into failing ones and working ones.* A choice that fits under $t$ also fits under any larger limit. The value `max(values)` works because `k` fits in the row.

*The search returns a real value from the list.* Let $t^*$ be the smallest working integer limit. If no chosen server had value $t^*$, the same choice would work with $t^* - 1$, which is a contradiction. So $t^*$ is the score of a real choice, and no choice has a smaller score.

*Reading the whole input can be necessary.* Take $k = 1$ and a list where every value is 5. If an algorithm skips one server, that value could be 1, and the right answer would change from 5 to 1. So the worst case needs $\Omega(n)$ time. The method here is above that bound by the number of search steps, and I do not claim that this factor is required.

**Complexity:** Let $R = \max - \min + 1$. The time is $O(n (1 + \log R))$, which is about 30 scans for values up to $10^9$. The extra space is $O(1)$.

**Variants:**

1. **At least k:** The answer is the same. Every choice of exactly $k$ is also a choice of at least $k$. In the other direction, drop extra servers from a larger choice until $k$ remain. No neighbors appear, and the largest value cannot rise. The tests compare both versions by brute force.
2. **Report the servers:** Find the answer $t^*$, run the scan once more with that limit, and keep the first $k$ indices. No choice under $t^*$ can start earlier than the scan does. After the same first indices, the scan also takes the earliest server that is allowed next. This gives the first list in dictionary order. The added cost is $O(n)$ time and $O(k)$ space for the output.
3. **Wider spacing:** After choosing a server, move `gap` steps. The same proof holds with `gap` in place of 2. At most $\lceil n / gap \rceil$ servers fit.
4. **Servers on a ring:** For $n \ge 2$, a valid choice leaves out server $0$ or server $n-1$. A limit therefore works when it works on the row without the last server or on the row without the first one. That is two scans per limit, and the time bound stays the same. At most $\lfloor n/2 \rfloor$ servers fit when $n \ge 2$. One server is a special case.
5. **Every k at once:** Switch servers on in increasing order of value, and track the runs of touching servers that are on. A run of length $m$ can hold $\lceil m/2 \rceil$ chosen servers. A new server joins the run on its left (length $a$) and the run on its right (length $b$). The total capacity grows by 1 when $a$ and $b$ are both even, and it does not change otherwise. Each time the capacity reaches a new $k$, the current value is the answer for that $k$. Sorting dominates, so the time is $O(n \log n)$ and the space is $O(n)$.

**Follow-ups:**

1. **Proof:** I give the three facts above in order. The scan is never behind another choice, a larger limit never hurts, and the smallest working limit is a value in the list.
2. **Decimal values:** The step `middle + 1` assumes integers. I would sort the distinct values and search over their positions. The answer is one of them, so the result is exact. This takes $O(n \log n)$ time and $O(n)$ space.
3. **Huge values and a small list:** Searching the raw range takes about 60 scans for values up to $10^{18}$. Searching the sorted distinct values takes at most about $\log_2 n$ scans plus one sort. In C++ or Java I would also use 64-bit integers and write the middle as `low + (high - low) / 2` to avoid overflow.
4. **No valid choice:** I check `k > (n + 1) // 2` before the search. Without this check, the search would return `max(values)`, which looks like a real answer and is wrong. I raise an error in library code, and I follow the statement if an assessment asks for a value such as -1.
5. **Sum as the score:** The method does not carry over, because a sum limit does not tell us which single servers are allowed. I would use the table over (servers seen, servers chosen). The cost of row $i$ is the smaller of skipping server $i$ and taking it after row $i-2$. This takes $O(nk)$ time and $O(k)$ space.

**Pitfalls:**

- The limit test must be `<=`. With `<`, the answer value itself is rejected.
- Setting `high = middle - 1` loses a working limit, and `low = middle` can loop forever.
- Picking the $k$ smallest values fails when they are neighbors. In `[8, 1, 2, 9]` with `k = 2` the answer is 8.
- Starting the search at 0 or 1 wastes steps, and it is wrong for negative values when they are allowed.
- A solution for the largest sum solves another House Robber problem.
- The ring needs its own capacity check. Three servers on a ring allow one choice, while three in a row allow two.

**How to say it in the interview:**

1. "I want exactly `k` servers with no neighbors, and I want the largest chosen value to be as small as possible. The sum does not matter."
2. "The direct table costs $O(nk)$ time, which is too slow for a long list."
3. "If someone gives me a limit, I can check it in one pass. I take each server within the limit as early as I can and skip its neighbor."
4. "Taking the earliest one is safe, because it leaves at least as much room as any other first pick. A larger limit never hurts, so I can binary search the limit."
5. "I search from the minimum to the maximum value. The time is $O(n(1 + \log R))$ and the extra space is constant."
6. "I test one server, equal values, a value equal to the limit, neighbors that are both small, and the largest `k` that fits."
