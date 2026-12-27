# a077 solution: Minimum months to finish all courses

**Clarifying questions:**

- Does `[u, v]` mean that u comes first? I would check it with the example: "Courses 1 and 2 come before course 3."
- Is there any limit on how many courses run at once? This matters most, because a limit makes the problem much harder.
- Can a course start in the same month in which its last prerequisite ends?
- Is the graph guaranteed to have no cycle, or should I detect one?
- Do the labels start at 1 while the `time` list starts at index 0?

**Brute force:** Write the finish time as a recursion. A course finishes at its own duration plus the latest finish among its prerequisites. Without stored results, the recursion walks every chain of prerequisites again. The number of chains can grow exponentially. With $n$ courses and a pair between every earlier and later course, there are $2^{n-1}$ chains that end at the last course, so the time on that input is $\Theta(2^n)$. The stack depth is $O(n)$.

**Optimal approach:** The key insight is that prerequisites run side by side, so a course waits only for the one that ends last. Therefore $start[v] = \max(finish[u])$ over all prerequisites $u$ of $v$, or 0 if it has none. Then $finish[v] = start[v] + time[v]$. Each value is needed many times but has to be computed only once, as long as the courses are handled in an order that puts prerequisites first. Kahn's algorithm gives that order.

1. Build `unlocks[u]`, the courses that need u, and `unmet[v]`, the number of prerequisites of v.
2. Put every course with `unmet` equal to zero in a queue. Its start is 0.
3. Take a course from the queue. Its start is final, so compute its finish.
4. For each course that it unlocks, raise that start to this finish if it is larger. Lower `unmet` by one, and queue the course when it reaches zero.
5. The answer is the largest finish over all courses.

**Trace of the source example:** The input is `n = 3`, the pairs [1,3] and [2,3], and the durations [3, 2, 5].

| Step | Taken | Finish | start[3] after | unmet[3] after | Queue after |
|---|---|---|---|---|---|
| 1 | 1 | 3 | 3 | 1 | 2 |
| 2 | 2 | 2 | 3 | 0 | 3 |
| 3 | 3 | 8 | 3 | 0 | empty |

The largest finish is 8. Course 2 did not lower `start[3]`, because the code keeps the maximum.

**Why it is correct:**

- **No plan is faster:** Take any valid plan. By induction along the order, each course starts no earlier than our start, because it must wait for each prerequisite, and each of those finishes no earlier than ours.
- **Our plan is valid:** Each course starts at or after the finish of every prerequisite, and there is no limit on parallel courses. So the plan reaches the bound.
- **A second view:** The answer is the largest sum of durations along any chain of prerequisites. This chain is called the critical path.

**Why it is optimal:** The method takes $O(n + m)$ time, where $m$ is the number of pairs. Both terms are needed in the worst case.

- **Durations:** If an algorithm skips one duration, make that value larger than the answer it gives. The answer is now wrong, so all $n$ durations must be read.
- **Pairs:** Split the courses into groups A and B. Let all durations be 1, and let all pairs go from A to B, with $m \ge 2$ and at least two courses in B. The answer is 2. Suppose that an algorithm skips one pair. Pick a course b in B that still has a prerequisite among the pairs it read, and replace the skipped pair with [b, b'], where b' is another course in B. There is still no cycle, but the answer is now 3. So all $m$ pairs must be read on such inputs.

**Complexity:** The time is $O(n + m)$, because each course enters the queue once and each pair is handled once in the build and once in the loop. The space is $O(n + m)$. The answer is at most $50000 \cdot 10000 = 5 \cdot 10^8$, which fits in a signed 32-bit integer.

**Variants:** All four were written for this bank.

1. **Full timetable (`earliest_times`):** The base method already has every start, so I return each start with its finish. The cost does not change.
2. **Room for delay (`spare_months`):** I go through the same order backward. A course must end by the smallest latest start among the courses that need it, or by the total if nothing needs it. The spare time is the latest start minus the earliest start. The time is $O(n + m)$.
3. **Courses that must not slip (`bottleneck_courses`):** These are the courses with zero spare months. Each one lies on at least one critical path.
4. **Courses worth shortening (`courses_worth_shortening`):** A shorter course helps only if it lies on every critical path.
   - **The test:** The courses on one critical path run back to back from month 0 to the total. If another bottleneck course overlaps course c in time, that course is on a critical path that cannot contain c, so c does not help. If some critical path misses c, a course of that path runs while c runs, so an overlap exists.
   - **The cost:** I sort the bottleneck courses by start and look for courses with no overlap. The time is $O(m + n \log n)$.
   - **The surprise:** In the example with two chains of 10 months, no course should slip, but no single course is worth shortening either.

**Follow-ups:** All four were written for this bank.

1. **Cycles:** A course on a cycle never reaches zero unmet prerequisites, so it never enters the queue. If fewer than $n$ courses come out, a cycle exists, and the code raises `ValueError`. Returning the largest finish without this check would give a number that looks fine and means nothing. Entry a021 shows how to print the cycle.
2. **At most k courses at once:** The simple rule breaks, because a ready course may now have to wait for a free slot, and the choice of which course goes first matters.
   - **Hardness:** The general problem is NP-hard. Even with $k = 2$ and no prerequisites, deciding whether the courses fit in half of the total work is the partition problem.
   - **Lower bound:** The answer is at least the critical path length, and at least the sum of durations divided by $k$, rounded up.
   - **In practice:** I would start any ready course whenever a slot is free, and prefer the one with the longest remaining chain. By Graham's bound, any such plan takes at most $2 - 1/k$ times the best possible time. For about 15 courses that take one month each, a search over sets of finished courses gives the exact answer.
3. **Explain the total:** I store, for each course, the prerequisite that last raised its start. From the course with the largest finish, I follow these links back to a course that starts at 0 and reverse the list. The durations on that list add up to the answer. If several lists tie, any one is a valid explanation.
4. **Frequent changes to one duration:** Only the course itself and the courses that depend on it can move, so I recompute those in the stored order and stop along any branch where the finish did not change. I also need the new maximum finish, and a heap or a balanced tree can hold the finishes. The worst case is still $O(n + m)$. At 50000 courses and pairs, I would measure a full recompute first, because it is simpler.

**Pitfalls:**

- **Level by level sums:** It is tempting to take courses in waves and add the longest duration in each wave. For the pairs [1,2] and [3,4] with durations [1, 9, 9, 1], this gives $9 + 9 = 18$. The right answer is 10, because course 2 does not wait for course 3.
- **Sum in place of maximum:** Adding the finishes of all prerequisites would mean that they run one after another. They overlap, so only the latest one counts.
- **Finish of the last course taken:** The last course to leave the queue does not have to be the last to finish. Take the maximum over all courses.
- **Labels from 1:** The label 0 would turn into index -1, and Python would read the last course without an error. The code checks labels first.
- **Changing the input:** If `finish` is the same list as `time`, the updates also change the durations. Use a separate list.
- **Recursion depth:** A recursive version with stored results has the right complexity, but a chain of 50000 courses passes Python's default recursion limit of 1000. The queue avoids this.

**How to say it in the interview:**

1. "Each course is a node, and `[u, v]` is an edge from u to v. There is no limit on parallel courses, so please correct me if that is wrong."
2. "A course waits only for the prerequisite that finishes last. So its start is the maximum of their finishes."
3. "I need prerequisites first, so I will use a topological order with a queue and update the starts as I go."
4. "On the example, course 3 starts at month 3 because course 1 ends last, and it finishes at month 8."
5. "Each course and each pair is handled a constant number of times, so time and space are $O(n + m)$."
6. "I would test a single course, no pairs, two separate chains, and a cycle. If you add a limit of k courses at once, the problem becomes a hard scheduling problem, and I can discuss a heuristic."

**Round context:** The candidate reported three rounds of one hour each. The last half hour of each round went to two behavioral questions, so plan for about 30 minutes of coding.
