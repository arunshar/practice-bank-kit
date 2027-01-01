# g042 solution: Interval conflict check for one target interval

**Clarifying questions:**

- Are the intervals half-open, so that [1, 3) and [3, 5) do not conflict? The record says yes.
- Is the existing list sorted, and can its intervals overlap each other? The record says it is unsorted and may overlap.
- Do I need only a yes or no, or do you also want the conflicting intervals?
- Is this one query, or will the same list serve many targets? That choice decides whether preprocessing pays off.
- Can the list be empty, and should I return false then?

**Brute force:** Expand every interval into its integer points and test whether any point of the target appears in an existing interval. This costs $O(L \cdot n)$ time, where $L$ is the interval length, and $L$ can reach $10^9$. A second weak approach sorts the list and then reasons about neighbors, which costs $O(n \log n)$ and invites off-by-one bugs. The reporter fell into this second trap.

**Optimal approach:** Scan the list once and apply the pair test to each interval. Half-open intervals $[a, b)$ and $[c, d)$ overlap exactly when $a < d$ and $c < b$. The first condition says the first interval starts before the second one ends. The second condition says the second one starts before the first one ends. If either fails, one interval lies fully to one side of the other. The answer is an OR over $n$ independent tests, so the order of the list does not matter and sorting adds nothing. Stop as soon as one test succeeds.

**Why it is optimal:** Any correct algorithm must read every interval in the worst case. If an algorithm skipped one interval, an adversary could place that interval over the target and flip the answer. So $\Omega(n)$ time is a lower bound, and the scan meets it with $O(1)$ extra space.

**Complexity:** The scan takes $O(n)$ time and $O(1)$ extra space. With $n = 2 \cdot 10^5$ this is a few milliseconds even in Python.

**Variants:**

- **Return the conflicts:** Use the same scan and collect each interval that passes the test. It costs $O(n)$ time and $O(k)$ output space for $k$ conflicts. Returning only the first one stops early.
- **Closed intervals:** Change both strict comparisons to non-strict ones, so the test becomes $a \le d$ and $c \le b$. A shared endpoint now counts as a conflict.
- **Many queries:** Sort by start once and merge overlapping intervals into disjoint blocks in $O(n \log n)$. For a target $[s, e)$, binary search for the last block whose start is below $e$. The target conflicts exactly when that block ends after $s$. Each query costs $O(\log n)$, so $q$ queries cost $O((n + q) \log n)$ in total. Merging is safe because the question only asks yes or no.
- **Calendar booking:** Keep the accepted bookings disjoint and sorted by start. A new booking can only conflict with its left or right neighbor at the insertion point, so the check is $O(\log n)$. A Python list insert costs $O(n)$, and a balanced tree or sorted container brings insertion to $O(\log n)$.

**Follow-ups:**

1. **Why no sorting:** The answer only asks whether any pair overlaps, and each pair test is independent of the others. Sorting would help only if we reused the order across many queries.
2. **Many queries:** Build the merged, sorted index described above and answer each query with one binary search. Point out the break-even. Preprocessing pays off once $q$ grows past roughly $\log n$.
3. **Touching counts as conflict:** Switch to closed intervals and use non-strict comparisons. In the index, merge blocks that touch as well as blocks that overlap.
4. **Inserts mixed with queries:** Use the calendar structure for disjoint bookings. If stored intervals may overlap each other, use an interval tree or an augmented balanced tree that stores the maximum end in each subtree. The augmented tree supports updates in $O(\log n)$ and answers the yes or no question in $O(\log n)$. Listing all $k$ overlaps from that tree costs $O((k + 1) \log n)$ in the worst case.
5. **Huge or streaming input:** The scan is embarrassingly parallel. Each shard computes its own OR, and a final OR combines the shards. For a stream, keep reading until the first conflict and then stop, which needs $O(1)$ memory.

**Pitfalls:**

- Using $\le$ in the half-open test makes touching intervals conflict, which breaks examples 1 and 3.
- A multi-case check (contains, inside, left overlap, right overlap) is error-prone and slow to explain. The two-comparison test covers every case.
- Some solutions return true on an empty list or read past the input when $n = 0$.
- Sorting the caller's list in place changes their data. The scan avoids this.
- The merged index must take the maximum end when one interval nests inside another.
- The calendar must check both neighbors of the insertion point, not just one.

**How to say it in the interview:**

1. Restate the half-open rule and confirm that touching endpoints do not conflict, using [1, 3) and [3, 5) as the check.
2. State the pair test, start of one before end of the other in both directions, and explain why its failure means the intervals are separated.
3. Say that the answer is an OR over independent tests, so I will scan once in $O(n)$ time and $O(1)$ space without sorting.
4. Write the three-line function and walk through example 2, where [3, 6) and [1, 4) share [3, 4).
5. Give the lower bound. Every interval must be read, because a skipped one could hide the conflict.
6. Offer the extensions without being asked: the sorted, merged index for many queries and the closed-interval change.

**Source note:** All three reference examples agree with the half-open rule, so the code needed no adjustment. The record notes that the practice version may list more examples, and the bank has only these three.
