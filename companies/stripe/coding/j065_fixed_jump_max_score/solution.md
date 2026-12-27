# j065: Maximum game score with fixed jumps

**Clarifying questions:**

- Must the run continue until no jump fits, or may the player stop early? (Here it must continue.)
- Can values be negative? (Yes.)
- Can `k` be `n` or larger? (The code treats that as a run with no jump.)
- How large are `n` and the values? (This decides the integer type.)
- Do you want only the score, or also the starting index?

**Brute force:** Try each start and walk forward by `k` while summing. One run costs $O(n/k + 1)$ steps, so all runs cost $O(n^2/k + n)$. This is $O(n^2)$ when $k = 1$.

**Optimal approach:** Let $S(i)$ be the score of the run that starts at $i$. The run lands on $i$ and then behaves exactly like the run from $i+k$. So $S(i) = a_i + S(i+k)$ when $i+k < n$, and $S(i) = a_i$ otherwise. Fill $S$ from right to left, because $S(i)$ needs a value further right. The answer is $\max_i S(i)$. The maximum must start from a real score and not from 0, because every score can be negative.

**Why it is optimal in time:** A correct algorithm must read every value. Suppose it skips index $j$. Raise $a_j$ to a number far larger than the sum of all other absolute values. The score of the run from $j$ now exceeds the old answer, so the true answer changes. The algorithm sees the same reads and returns the old answer. Therefore $\Omega(n)$ time is required, and the method meets it.

**Complexity:** $O(n)$ time. The submitted code uses $O(n)$ extra space for the scores. It does not change the caller's list. This is not optimal in space, and follow-up 1 gives the $O(1)$ version.

**Variants:**

- **Stop early:** Use $T(i) = a_i + \max(0, T(i+k))$. The cost is the same.
- **Report the start:** Take the first index that holds the maximum of $S$.
- **Text input:** Split on whitespace, check that the count matches `n`, then call the base function.
- **Stream:** The indices with the same remainder modulo $k$ form a chain. A forced run is a suffix of one chain. For each chain keep the best suffix sum ending at its latest value: `best = max(value, best + value)`. The answer is the largest of these. It uses $O(\min(k, m))$ memory after $m$ values, and `add` takes amortized $O(1)$ time. The method `best` costs $O(\min(k, m))$. A heap with lazy deletion can speed up `best` if queries are frequent.

**Follow-ups:**

1. **Constant extra memory:** Handle each chain separately. For each remainder $r < \min(k, n)$, walk from the chain's last index back to $r$ with one running sum, and update the maximum. Each index is visited once, so the time stays $O(n)$ with $O(1)$ extra space. The function is `max_game_score_constant_space`. Writing into the input array also works, but it destroys the caller's data.
2. **Size of the score:** With $n = 10^5$ and values up to $10^9$ in size, a score can reach $10^{14}$ in size. A 32-bit integer overflows. Use `long long` in C++ or `long` in Java. Python integers do not overflow. In JavaScript, $10^{14}$ is below $2^{53}$, so numbers stay exact.
3. **Point updates:** An update changes only one chain. Store each chain in a segment tree whose node holds its total and its best suffix sum. A node combines as `total = L.total + R.total` and `suffix = max(R.suffix, R.total + L.suffix)`. Keep the root suffix of every chain in a max structure. An update costs $O(\log n)$. This is described here and not coded.
4. **Any jump from 1 to k:** The player now chooses, so $S(i) = a_i + \max(S(i+1), \ldots, S(\min(i+k, n-1)))$ with $S(n-1) = a_{n-1}$. A deque that keeps the window maximum gives $O(n)$. This is a different problem, and it is not coded.

**Pitfalls:**

- Starting the maximum at 0 gives a wrong answer when all values are negative.
- Iterating left to right with the recurrence above reads scores that are not ready.
- Stopping early in the base problem gives the answer to variant 1.
- A recursive version can exceed Python's recursion limit of 1000 when `k` is small.
- Fixed-size 32-bit sums overflow.

**How to say it in the interview:**

1. Restate the rule: the start is free, the step is fixed, and the run is forced to the end.
2. Work the example and point out that negative values are allowed.
3. Give the brute force and its $O(n^2)$ worst case at $k = 1$.
4. Say that two runs share their tail, so each score is the value plus the score $k$ positions ahead.
5. Code the right-to-left pass, then test `k = 1`, `k >= n` and all-negative values.
6. State $O(n)$ time, offer the constant-memory version, and mention 64-bit sums.

**Note on the source:** The source example checks out. The source page lists a similar public problem about taking the maximum energy at a fixed jump. The limits come from the source page's assumptions and not from the original report.
