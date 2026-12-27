# f050: solution

**Clarifying questions:**

- Does a run that is cut off at minute `k` earn anything? I assume that only complete runs pay.
- Which type should I return on a tie? I return the lowest number.
- What should I return when no type fits? I return `(-1, 0)`.
- Must I use one type for the whole window, or may I mix types? The base problem says one type. Mixing changes the method, so I confirm this first.
- Are revenues and durations integers? I assume integers, with a duration of at least 1.

**Brute force:** Simulate each type. Add runs one by one until the next run does not fit. Type $i$ takes $\lfloor k / d_i \rfloor$ steps, so the cost is $O(n \cdot k)$ in the worst case, when durations are 1. The extra space is $O(1)$.

**Optimal approach:** Replace the simulation by one integer division. Type $i$ with revenue $r_i$ and duration $d_i$ earns

$$T_i = \lfloor k / d_i \rfloor \cdot r_i.$$

Scan the types once and keep the best $T_i$. The key insight is that the types do not interact, because only one of them is used. The best choice is therefore a plain maximum over $n$ independent numbers.

The tempting shortcut is to pick the highest revenue per minute. It is wrong for a fixed window, because the minutes left over at the end earn nothing. With revenues `[9, 10]`, durations `[4, 5]` and $k = 5$, type 0 has the better rate (2.25 against 2). It earns only 9 and wastes one minute, while type 1 earns 10.

**Why it is optimal:** The scan computes the exact total of every legal choice, so its maximum is the answer. No correct algorithm can skip a type when $k \ge 1$. If the algorithm never reads type $i$, that type could have duration 1 and a revenue larger than every other total, and the output would be wrong. So any correct algorithm needs $\Omega(n)$ time.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$. In a language with fixed-size integers, use 64 bits, because $\lfloor k / d_i \rfloor \cdot r_i$ can pass the 32-bit limit.

**Variants:**

- **Best revenue per minute:** Compare $r_i / d_i$ with $r_b / d_b$ by checking $r_i d_b > r_b d_i$. Both durations are positive, so the direction of the inequality does not change. The products are exact, and the test has two rates that a float division cannot tell apart. The time is $O(n)$. This answer is also the best single type for a window that is a common multiple of all durations, because no type then wastes a minute.
- **Each query at most once:** This is the 0/1 knapsack problem. Let $best[c]$ be the most revenue within $c$ minutes using the queries seen so far. A new query gives $best[c] = \max(best[c],\ best[c - d_i] + r_i)$. The loop over $c$ goes downwards, so $best[c - d_i]$ still describes the state before query $i$, and the query cannot be used twice. One byte per query and minute records whether the query improved that cell. A walk from the last query to the first then recovers the set. With $C = \min(k, \sum d_i)$, the time and the space are both $O(nC)$. The total alone needs only $O(C)$ space. The time is pseudo-polynomial, since it grows with the value of $k$. The general problem is NP-hard, so no polynomial-time algorithm is known.

Three simple rules fail for the at-most-once variant: highest rate first, highest revenue first and shortest first. For example, revenues `[6, 5, 5]` with durations `[5, 4, 4]` and $k = 8$ give 6 if you take the highest revenue first, and the best total is 10. Revenues `[9, 10]` with durations `[4, 5]` and $k = 5$ give 9 under the other two rules, and the best total is 10.

**Follow-ups:**

1. **Free mix with repeats:** This is the unbounded knapsack problem. The recurrence is the same, but the loop over $c$ goes upwards, so a type can be used again. The time is $O(nk)$ and the space is $O(k)$. For a very large $k$, let $d^*$ be the duration of the best-rate type and $d_{max}$ the longest duration. Suppose that a plan has at least $d^*$ runs of other types. Among the prefix sums of their durations, two are equal modulo $d^*$. The runs between them last a multiple of $d^*$ minutes, and best-rate runs can replace them with no loss. So some best plan has at most $d^* - 1$ other runs, which use at most $(d^* - 1) d_{max}$ minutes. If $k \ge d^* d_{max}$, at least $d_{max} \ge d^*$ minutes remain. Those minutes hold a best-rate run or have room for one. I can therefore take out one best-rate run and repeat until $k < d^* d_{max}$. The table then has at most $d^* d_{max}$ cells, whatever the size of $k$.
2. **Every window up to `max_k`:** A call per window costs $O(n)$ each, which is $O(nK)$ in total for $K$ = `max_k`. The total of type $i$ changes only at multiples of $d_i$, so I record it at those minutes and then carry the best answer forward. Among types with equal durations, I keep only the best payer. The durations are then distinct, and the number of records is at most $K/1 + K/2 + \dots + K/K = O(K \log K)$. The full cost is $O(n + K \log K)$ time and $O(n + K)$ space, and each lookup is then $O(1)$.
3. **Stream of types:** The base scan already works on a stream. It keeps only the best type and its total, so it needs $O(1)$ space for a known $k$. If $k$ is announced only after the stream ends, keep the best revenue for each distinct duration up to the largest allowed window. If types can also be removed, keep a heap of totals for the fixed $k$ and skip entries that are no longer valid.
4. **Threads or machines:** Split the types into blocks, find the best `(total, type)` of each block, and combine the block results. Taking the maximum with the lowest-number tie rule is associative, so the grouping does not change the answer. Each worker holds a local best and no lock is needed until the final merge. In CPython, threads do not speed up this arithmetic on a build with the global interpreter lock, so I would use processes or vectorized code. For small $n$, a single scan is faster than the cost of starting workers.
5. **`m` clusters:** In the base problem, each cluster can do the same thing, so the total is $m \lfloor k / d_i \rfloor r_i$ and the best type does not change. In Variant 2 each query must be assigned to one cluster, which is the multiple knapsack problem. It is harder than one knapsack with capacity $mk$, because a query cannot be split between clusters. For a few clusters I would use an exact search or a table over the free minutes of each cluster, and for many clusters a heuristic.
6. **Partial runs earn a share:** The total of type $i$ becomes $k \cdot r_i / d_i$, so the best type is the one with the highest rate, for every $k > 0$. This is Variant 1. If each query can also run at most once and be cut, take queries by rate and cut the last one, which is the fractional knapsack problem.

**Pitfalls:**

- The highest rate is not always the best choice for a fixed window.
- Float division can give a wrong run count. In Python, `0.3 // 0.1` is `2.0`. Use integers, for example seconds.
- If the best total starts at 0 with a strict comparison, a type that fits and earns 0 is reported as "nothing fits". The code checks for the first fitting type separately.
- A duration of 0 would divide by zero, so the code rejects it.
- In the at-most-once table, an upward loop silently turns the problem into the version with repeats.

**How to say it in the interview:**

1. "I commit to one type, and only complete runs pay. Let me confirm the tie rule and the result when nothing fits."
2. "Type $i$ runs $\lfloor k / d_i \rfloor$ times, so its total is that count times its revenue. I take the maximum in one pass."
3. "I do not sort by revenue per minute. With revenues 9 and 10, durations 4 and 5, and a window of 5, the better rate loses because it wastes a minute."
4. "This takes $O(n)$ time and $O(1)$ space, and every type must be read at least once."
5. "My tests are a normal case, a tie, an exact fit, a window that is too short, and an empty list."
6. "If each query can run only once, the choices interact through the shared window. Then I use a table over minutes, which takes $O(nk)$ time."
