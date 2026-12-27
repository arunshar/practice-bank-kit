# m131: Solution

**Clarifying questions:**

- Do two reservations overlap when one drops off on the day the other picks up? The source says yes.
- Does a rejected request block anything later? It does not.
- Are requests decided in arrival order, with no changes to earlier answers? Yes.
- Is there one car only? Yes in the base problem.
- Are the dates valid, and is the pickup never after the drop-off?

**Brute force:** Keep a list of accepted ranges. For each request, compare it with every one of them. Ranges $[a, b]$ and $[c, d]$ overlap exactly when $a \le d$ and $c \le b$. This costs $O(n^2)$ time, which is about $5 \times 10^9$ comparisons at $n = 10^5$ when everything is accepted.

**Optimal approach:** Turn each date into a day number, and keep the accepted ranges sorted by first day. Accepted ranges never share a day, so their last days are sorted too. A new range $[s, e]$ can then be checked against two neighbors only:

1. Find by binary search the first accepted range that starts after $s$.
2. Reject if the range just before that position ends on or after $s$.
3. Reject if the range at that position starts on or before $e$.
4. Otherwise insert the new range there.

Two neighbors are enough for this reason. Every earlier range ends before the left neighbor starts, and the left neighbor starts on or before $s$. Every later range starts after the right neighbor does.

**Why it is optimal:** Suppose an algorithm learns about dates only by comparing them. Give it $n$ one-day requests. It accepts all of them exactly when the $n$ dates are distinct. So it solves element distinctness, which needs $\Omega(n \log n)$ comparisons in that model. The bound does not cover methods that use day numbers as array indexes. The `YYYY-MM-DD` form allows fewer than $3.7 \times 10^6$ days, so a segment tree over all days also works.

**Complexity:** The searches cost $O(n \log n)$ in total, and the accepted ranges use $O(n)$ space. A Python list also shifts elements on each insert, so the worst case is $O(n^2)$ element moves. Those moves are fast memory copies. The suite includes $10^5$ accepted requests in reverse order, which is the bad case for this list. The suite sets no time limit. A balanced search tree removes the quadratic term and gives $O(n \log n)$ worst case. Java's `TreeMap` is one such structure.

**Variants:**

- **Cancellation:** Search for the start day, confirm that both ends match, and delete the entry. Earlier rejections stay rejected.
- **Several cars, chosen at once:** Keep one sorted list per car and try the cars in order. A request costs $O(k \log n)$ for the searches, plus one insert.
- **Several cars, chosen at pickup:** Accept the request when every day in it has fewer than $k$ accepted reservations. Ranges on a line can always be split among as many cars as the busiest day needs. To see this, sort by pickup and give each range any free car. A range finds no free car only if all cars are busy on its pickup day. The code keeps the load as a sorted list of change points, so one request costs $O(n)$ in the worst case. A segment tree with range add and range maximum gives $O(\log D)$ for $D$ days.
- **The two fleet rules differ:** With two cars, take $[1,1]$, $[1,2]$, $[3,3]$ and then $[2,3]$. Fixed choices reject the last request, because car 1 is taken on day 3 and car 2 on day 2. No day has more than two reservations, so the flexible rule accepts it.

**Follow-ups:**

1. **Drop-off day free:** The ranges become half-open $[s, e)$. Overlap becomes $s < d$ and $c < e$, and both neighbor tests change from inclusive to strict. A same-day rental then needs its own rule.
2. **Worst case:** With $10^5$ accepted requests, there are about $1.7 \times 10^6$ search comparisons. If every insert lands at the front, each of the two lists shifts about $5 \times 10^9$ slots in total. I would measure this and switch to a balanced tree if it mattered.
3. **Database:** In PostgreSQL, store a `daterange` with inclusive bounds and add an exclusion constraint with a GiST index on car id and range. The database then refuses overlapping rows, even from parallel transactions. The `btree_gist` extension lets the car id take part in the constraint. I have not run this.
4. **Parallel requests:** The check and the insert must be one atomic step. In one process, use a lock per car. Across servers, rely on the database constraint and report the failure as a rejection.
5. **Times and time zones:** Store instants in UTC, use half-open ranges and add a cleaning buffer if the business needs one. Show local time only at the edges.
6. **Offline maximum:** This is a different problem, called interval scheduling. Sort by drop-off date, and accept each range whose pickup is after the last accepted drop-off. An exchange argument shows that the earliest finishing range can always be part of a best answer.

**Pitfalls:**

- Using `<` where the closed rule needs `<=` accepts two renters on the same day.
- Checking only the left neighbor misses a new range that covers a later one.
- Storing rejected requests makes them block later ones.
- Printing the answers in date order breaks the required input order.
- `str.isdigit` accepts non-ASCII digits, and `date.fromisoformat` accepts other ISO shapes on newer Python versions.

**How to say it in the interview:**

1. "Ranges are closed, so a shared day is a conflict, and rejected requests leave no trace."
2. "The direct method compares with every accepted range, which is quadratic."
3. "Accepted ranges are disjoint, so sorting by start also sorts them by end."
4. "I binary search for the position and check the neighbor on each side."
5. "Searching is logarithmic. A plain list shifts on insert, and a balanced tree fixes that."
6. "I will test a shared day on both sides, adjacent days, containment and a rejected request."

This is the same pattern as LeetCode 729 (My Calendar I), which the source names as similar. That problem uses half-open ranges, so both comparisons differ here.
