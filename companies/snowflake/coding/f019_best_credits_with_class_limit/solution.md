# f019: solution

**Clarifying questions:**

- May one class start at the moment when another one ends? I allow it for classes. The event form counts the end day as part of the event, so there a shared day is a conflict.
- Is the limit "at most K" or "exactly K"? The source says at most.
- Can credits be zero or negative? I accept zero and reject negative values.
- How large are `N` and `K`? The size of `N * K` decides whether a table is affordable.
- Do you want only the total, or also the chosen classes?

**Brute force:** Try every subset of at most $K$ classes, check each pair for an overlap, and keep the best total. There are up to $2^N$ subsets and each check takes $O(K^2)$ time, so the cost is $O(2^N K^2)$.

**Optimal approach:** Sort the classes by end time. Let $dp[j][m]$ be the best total from the first $m$ classes with at most $j$ of them taken. For class $i$ (counted from 0) there are two choices.

- **Skip it:** The total is $dp[j][i]$.
- **Take it:** The total is $credit_i + dp[j-1][p_i]$, where $p_i$ is the number of classes whose end time is at or before the start of class $i$.

So $dp[j][i+1] = \max(dp[j][i],\ credit_i + dp[j-1][p_i])$.

The key insight is that the end-time order turns "all classes that fit before class $i$" into a prefix of the list. One number, $p_i$, describes that prefix, and binary search finds it. If classes touch without conflict, $p_i$ is `bisect_right(ends, start)`. Here $p_i$ is a count, so it indexes the table directly. The recurrence on the source page mixes positions counted from 0 and from 1, and the count form removes that problem.

Row $j$ reads only row $j-1$, so two rows are enough. If two consecutive rows are equal, all later rows are equal too, because each row is computed from the one before it by the same rule. The code stops early in that case.

For Example 1 the sorted classes have $p = [0, 0, 1, 3]$.

| Row | $m=0$ | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| $j=1$ | 0 | 4 | 7 | 7 | 7 |
| $j=2$ | 0 | 4 | 7 | 9 | 10 |
| $j=3$ | 0 | 4 | 7 | 9 | 12 |

**Why it is optimal:** The recurrence is correct by induction. Take a best choice from the first $i+1$ classes with at most $j$ picks. If it leaves out class $i$, the skip case covers it. If it contains class $i$, every other chosen class ends no later than class $i$. It cannot overlap class $i$, so it must end at or before the start of class $i$. The others are therefore among the first $p_i$ classes, and there are at most $j-1$ of them. Conversely, both cases build valid choices.

The $N \log N$ part cannot be removed for methods that only compare times. Give each number $x_i$ in a list a one-day event $[x_i, x_i]$ with value 1, and set $k = N$. The answer is $N$ exactly when all numbers are distinct, and testing that needs $\Omega(N \log N)$ comparisons in the worst case. I do not have a lower bound for the $N K$ part, so I call this the standard solution and I do not claim that it is the fastest possible.

**Complexity:** $N$ is the number of classes or events.

| Function | Time | Space |
|---|---|---|
| `max_credits`, `max_event_value` | $O(N \log N + N \min(K, N))$ | $O(N)$ |
| `max_credits_unlimited` | $O(N \log N)$ | $O(N)$ |
| `pick_classes` | $O(N \log N + N \min(K, N))$ | $O(N \min(K, N))$ |
| `max_events_attended` | $O(N \log N)$ | $O(N)$ |

**Variants:**

1. **Events with inclusive days (LC 1751):** The recurrence stays the same and one line changes. An earlier event must now end strictly before the start day, so $p_i$ is `bisect_left(ends, start)`. The source treats the shared-day rule as fixed for this form. It also says to expect the version with the limit, so do not jump to LC 1235.
2. **No values, one day per event (LC 1353):** This needs a greedy method and no table. Move through the days and keep a min-heap with the end days of the events that have started. On each day, drop the expired events and attend the open event that ends first. An exchange argument shows that this is safe. Call the open event that ends first the urgent one, and look at any best plan. If the plan attends nothing today, move the urgent event to today, or add it. If the plan attends another open event today and the urgent one later, swap their days. The other event ends no earlier, so it can take the later day. If the plan never attends the urgent event, let it replace the other one today. No case lowers the count. The code jumps over idle days, so its running time does not depend on the size of the day numbers.

   Ask what "attend" means here. If an event must be attended in full, the question is unweighted interval scheduling. Then you sort by end day and take each event that starts after the last chosen one ends, with no heap.

**Follow-ups:**

1. **The limit disappears:** Drop the $j$ index. The recurrence becomes $best[i+1] = \max(best[i],\ credit_i + best[p_i])$, which takes $O(N \log N)$ time. The sort and the binary search stay unchanged, so this is a small edit in the interview. Calling the limited version with $K = N$ also gives the right answer, but it can take $O(N^2)$ time.
2. **Return the classes:** Keep all rows and walk back from $dp[K][N]$. If the value equals the one for $m-1$, class $m-1$ is not needed. Otherwise take it, move to $m = p_{m-1}$, and lower $j$ by one. This costs $O(NK)$ space.
3. **Less memory:** Two rows give the total in $O(N)$ space beyond the input. One row updated in place needs care, because $dp[j-1][p_i]$ would already be overwritten. A constant number of extra variables is not enough for this recurrence, because $p_i$ can point to any earlier position.
4. **Streaming:** If classes arrive in order of end time, keep one growing list for each $j$ from 0 to $K$, plus the list of end times. Each arrival needs one binary search and one append per list, so it costs $O(\log N + K)$. The last value of list $K$ is the current answer. Arrivals in another order break this, because a class inserted in the middle changes every later entry.
5. **Threads:** The binary searches are independent, so they can run in parallel. Inside one row, the values $credit_i + dp[j-1][p_i]$ are also independent. The row is their running maximum, which a parallel prefix scan can compute. The rows themselves depend on each other and stay in order. In standard CPython with the global interpreter lock, threads do not speed up this pure Python arithmetic, so I would use native code or vectorized arrays.
6. **The price shortcut:** This idea charges a price $\lambda$ for each class, solves the unlimited version, and searches for the $\lambda$ that uses $K$ classes. It needs the gain from each extra class to shrink as $K$ grows. That fails here. Take `(0, 30, 10)`, `(0, 10, 6)`, `(10, 20, 6)` and `(20, 30, 6)`. The best totals for $K = 1, 2, 3$ are 10, 12 and 18, so the gains are 2 and then 6. No price makes a two-class set the best one, and the shortcut can miss the answer for $K = 2$. A test keeps this example.

**Pitfalls:**

- **Greedy by credit per hour:** With `(0, 1, 3)` and `(0, 10, 20)`, the short class has the better rate, but the long one gives 20. Greedy by credit also fails, as Example 3 shows.
- **Wrong bisect:** `bisect_right` allows touching and `bisect_left` forbids it. Say the rule aloud before you choose one.
- **Reading the current row:** The take case must read row $j-1$. Reading row $j$ silently removes the limit.
- **Index mix-up:** Decide whether $p_i$ is a count or a position. A position of $-1$ silently reads the last entry of a Python list.
- **Zero-length classes:** With touching allowed, a class with equal start and end would count itself in `bisect_right`. The code rejects such a class. If the interviewer allows them, sort by end and then start, and cap $p_i$ at $i$.
- **Huge K:** Cap the number of rows at $\min(K, N)$.
- **Deep recursion:** A recursive version with memoization can go $N$ levels deep, and Python stops at 1000 by default. The loops avoid this.

**How to say it in the interview:**

1. "I want to confirm the rules first. We take at most K classes, and a class may start exactly when another one ends. Is that right?"
2. "Brute force tries every subset. A greedy choice by credit or by rate fails, and here is a small example that shows it."
3. "I sort by end time. Then the classes that fit before class $i$ form a prefix, and I find its length with binary search."
4. "My state is the best total from the first $m$ classes with at most $j$ picks. For each class I either skip it or take it and use the row for $j-1$."
5. "This takes $O(N \log N + NK)$ time, and two rows keep the space at $O(N)$. Now I will code it and test K = 0, touching classes, and a K larger than N."
6. "If you remove the limit, I drop the $j$ index and keep everything else. If end days are inclusive, I change `bisect_right` to `bisect_left`."
