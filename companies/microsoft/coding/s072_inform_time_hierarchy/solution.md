# s072 solution

**Clarifying questions:**

- Does a person's own inform time count toward the time at which they hear? The statement says no, so the time of someone without reports never matters.
- Do all reports of one manager hear at the same moment? Yes in the base problem. Follow-up 4 changes this rule.
- What should I return for bad data? The answer is `-1` for a broken hierarchy. I raise an error for malformed arguments, such as a negative time.
- How deep can the tree be? It can be a chain of $2 \cdot 10^5$ people, so I avoid recursion.

**Brute force:** For each employee, climb to the root and add the managers' times. Stop after $n$ steps, because a longer climb must repeat someone and so shows a cycle. This costs $O(n \cdot d)$ time for depth $d$, which is $O(n^2)$ on a chain. The tests use this method as the reference.

**Optimal approach:** Go from the root down once, and count the people you meet.

1. Scan `manager`. Collect the roots, put each employee in the list of their manager, and return `-1` at once for an out-of-range value.
2. Return `-1` unless there is exactly one root.
3. Visit the tree from the root with a queue. When a manager with time $t$ is known, each report gets $t$ plus the manager's inform time.
4. Return `-1` if fewer than $n$ people were visited. Otherwise return the largest time.

The key insight is that the final count also finds cycles, so no separate cycle search is needed. Suppose that every value is in range and there is one root. Take an employee whom the walk never reached, and follow their managers upward. The chain never meets the root, because then the walk would have come back down to the employee. No other person has `-1`, so the chain never ends. Only $n$ people exist, so it must repeat, and that is a cycle. In the other direction, nobody on a cycle has a path up to the root, so the walk cannot reach them.

The code in the source runs a separate cycle check with three visit states first. That is correct and also linear, but the count makes it redundant.

**Why it is optimal:** Any correct algorithm must read all $n$ manager values. Take a valid input and suppose that the algorithm skips entry $i$. Changing that entry to $n$ makes the input invalid, but the algorithm would give the same answer. So $\Omega(n)$ time is needed, and this method uses $O(n)$.

**Complexity:** The time is $O(n)$ and the space is $O(n)$. Each employee enters one list and the queue at most once.

**Variants:** The source lists none. If the interviewer asks for the distance to every node, use `arrival_times`, which the base function already calls.

**Follow-ups:** The five real follow-ups are unknown. These answer my five guesses.

1. **All times:** `arrival_times` is steps 1 to 4 and returns the whole list. It costs $O(n)$.
2. **The slowest path:** `slowest_chain` finds the last person to hear and climbs the manager links to the root. The links already store the path, so nothing extra is saved during the walk. It costs $O(n)$.
3. **Name the problem:** `find_cycle` climbs from each employee and marks everyone with the number of the current walk. If the walk meets its own mark, it has found a cycle. If it meets an older mark, that part is already checked, so it stops. Each person is marked once, so the total is $O(n)$. In production I would report every problem in one pass: extra roots, out-of-range values and cycles.
4. **One call at a time:** Let $need(e)$ be the time from the moment $e$ knows until the whole team of $e$ knows. Sort the reports by $need$, largest first. The report in position $k$ finishes at $k \cdot t_e + need$, and $need(e)$ is the largest of these.
   - An exchange argument shows that this order is best. Suppose neighbors in positions $k$ and $k+1$ have needs $a < b$. Together they finish at $(k+1)t_e + b$. After a swap, both $k t_e + b$ and $(k+1)t_e + a$ are at most that value. Repeated swaps give the sorted order without ever making the finish later.
   - The code handles reports before managers by reading the visit order backward. The sorting makes the cost $O(n \log n)$.
5. **Changing times:** A change of $\Delta$ at employee $e$ shifts everyone below $e$ by $\Delta$ and leaves $e$ alone. Number the employees in preorder, so that each team is one contiguous block. Then an update adds $\Delta$ to a range, and the answer is the maximum over all positions. A segment tree does the update in $O(\log n)$ and reads the maximum in $O(1)$, after an $O(n)$ build. If changes are rare, recomputing in $O(n)$ is simpler and I would say so.

**Pitfalls:**

- Checking only `boss >= n` lets `-2` through, and Python then silently reads from the end of the list.
- Exactly one root does not make the input valid. Example 2 has one root and also a cycle.
- Adding the employee's own time gives 17 in example 3, where the answer is 8.
- Recursion fails on a long chain, because Python's default limit is 1000.
- A result of 0 is valid, so do not use a falsy answer as the sign of an invalid tree.
- **The 32-bit warning:** Within the stated limits, a path has at most $n - 1 = 199{,}999$ managers. The answer is therefore at most $1{,}999{,}990{,}000$, and a signed 32-bit integer holds up to $2{,}147{,}483{,}647$. The warning in the source is not strictly true for these limits. I would still use a 64-bit type in C++ or Java, because it costs nothing and the limits may grow. Python integers do not overflow.

**How to say it in the interview:**

1. "I will confirm two rules first. A person's own time is not counted, and bad data returns -1."
2. "Climbing from every employee works, but it is quadratic on a chain."
3. "Instead I build the list of reports for each manager, and I check the range and the number of roots in the same pass."
4. "Then I walk down from the root with a queue and carry the time along. I use a loop because the chain may have 200,000 people."
5. "If I visited fewer than n people, the rest hang from a cycle. They have in-range managers and no second root, so their chains never end."
6. "The time and space are linear, and every manager value must be read, so linear time is the best possible. I will now test a single employee, a self manager and a value of -2."
