# n015: solution

**Clarifying questions:**
- How does a caller learn the id of a new employee, when `add_employee` returns nothing?
- Is a second clock-in ignored, or is it an error? What about a clock-out without a clock-in?
- Does an open session count toward time, ranking or pay?
- Is the salary per time unit or per hour, and what is the unit of the timestamps?
- Are equal totals ordered by id or by name?
- Does a second promotion replace the one that waits?
- Does a new double-pay window apply to sessions that are already finished?

In the online assessment nobody answers these questions. The visible tests of each level take that role, so read them before you write code.

**Brute force:** Store the rate of every single time unit that an employee worked, and store the set of doubled time units. `calculate_pay` then adds one number per unit in the window. A window of length $T$ costs $O(T)$ time, and the memory grows with the total time worked. This is correct and easy to check, so the tests use it as the reference. It fails when timestamps are large.

**Optimal approach:** Each employee is a small state machine with two states, clocked out and clocked in. The class also keeps the current role, one slot for a waiting promotion, a running total and a list of finished sessions.

1. `clock_in` checks the state first. Only an accepted clock-in moves the waiting promotion into the current role.
2. `clock_out` stores `(start, end, rate)` and adds the length to the running total.
3. `top_k_workers` selects the best `k` rows with the key `(-time, id)`.
4. `set_double_pay` merges the new window into a sorted list of separate windows. It also keeps the covered length before each window.
5. `calculate_pay` finds the first session that ends after `start` with a binary search. It then walks forward until a session begins at `end` or later. A part $[a, b)$ with rate $r$ earns $r \cdot ((b - a) + c(a, b))$, where $c(a, b)$ is the doubled length inside $[a, b)$.

The key insight has two parts. First, the rate belongs to the session. A role changes only at a clock-in, so it cannot change during a session. One rate per session is enough history, and nothing in the past is ever rewritten.

Second, doubling adds one more copy of the pay for the time that lies in the union of the windows. After the windows are merged, each doubled time unit is counted once, so an overlap cannot give four times the pay. Let $C(t)$ be the doubled length before time $t$. Then $c(a, b) = C(b) - C(a)$, and each $C(t)$ takes one binary search.

**Why it is optimal:**
- `clock_in`, `clock_out`, `set_promotion` and `get_total_work_time` take constant time on average, and no method can beat that by more than a constant factor.
- `top_k_workers` looks at every total once. The class keeps no order between queries, and any unread total could be the largest one. So $\Omega(E)$ is needed for $k \ge 1$ unless we store an order.
- `calculate_pay` is not optimal for repeated queries, because it visits every session in the window. We chose it because it is short and easy to get right in 90 minutes. If only raw sessions are stored, each session in the window must be read, since changing one unread rate would change the answer. Follow-up 1 stores sums and removes this cost.

**Complexity:** Let $E$ be the number of employees, $S$ the number of all sessions and $n$ the number of sessions of one employee. Let $m$ be the number of those sessions inside the window, and let $G$ be the number of merged double-pay windows.

| Method | Time |
|---|---|
| `add_employee`, `clock_in`, `clock_out`, `get_total_work_time`, `set_promotion` | $O(1)$ on average |
| `top_k_workers` | $O(E \log k)$ for $2 \le k \le E$ |
| `calculate_pay` | $O(\log n + m \log G)$ for $G \ge 2$ |
| `set_double_pay` | $O(G)$ |
| `calculate_single_rate_pay` | the same as `calculate_pay`, plus one step per promotion |
| `get_total_grant` | the cost of `calculate_pay`, summed over all employees |

The space is $O(E + S + G)$.

**Variants:**
1. **One rate per window:** With a single rate $r$, the pay is $r$ times the worked length plus $r$ times the doubled length. The rate is the one from the last promotion that started at or before `start`. When there is no such promotion, it is the rate of the first clock-in. The general `calculate_pay` already handles this case, so in the assessment you do not need a second method. The separate method shows how much simpler the promise makes the task, and the tests compare the two.
2. **Total grant:** Add $r \cdot c(a, b)$ over the session parts of all employees. This leaves out the normal pay. Merged windows make it correct even when the promise about overlaps does not hold.
3. **Ties by name:** Only the ranking key changes, to `(-time, name, id)`. The id stays at the end, because two employees may share a name.
4. **Open sessions:** Treat the open session as one more part that ends at `end`. The result is an estimate, because a later clock-out can come before `end`.

**Follow-ups:**
1. **Frequent pay queries:** Let $F(t)$ be the money that one employee earned before time $t$. Then the pay for a window is $F(\text{end}) - F(\text{start})$. Store the pay summed over all earlier sessions beside each session, with double pay included. $F(t)$ then needs one binary search for the session and the function $C$ for the part of that session before $t$. A query takes $O(\log n + \log G)$. A new double-pay window can change old sums, so rebuild them for each employee at the next query after the change. This works well because new windows are rare.
2. **Frequent ranking:** Keep the keys `(-time, id)` in a balanced tree. A clock-out removes the old key and inserts the new one in $O(\log E)$, and a query reads the first $k$ keys. The standard library of Python has no such tree. `bisect.insort` on a list is fine for moderate sizes, although it shifts up to $E$ items.
3. **Hours and seconds:** Keep the sum in rate times seconds, which is an exact whole number. Divide by 3600 once, at the very end, with the rounding rule that payroll gives. Rounding each part can lose or add money and can make the result depend on how the window is split. Even with one final rounding, two half windows may not add up to the full window, so store the exact sum when results are combined later. Do not use floats for money.
4. **Different factors:** Ask first whether the largest factor wins, or whether the factors multiply or add. Then sort all window edges and sweep over them, and keep the active factors in a multiset. This gives separate pieces with one factor each. For $W$ windows it takes $O(W \log W)$ with a heap. Store sums of `length * (factor - 1)` over the pieces. The formula for `calculate_pay` stays the same, with this weighted length in place of $c(a, b)$.
5. **Late events:** The state machine expects events in time order, so our version raises an error for a late event that fits the current state. It silently ignores a late event that does not fit. To accept late events, store the raw events with their timestamps and treat sessions as a derived result. Insert the late event, and replay that employee from the last checkpoint before it. `set_promotion` then needs its own timestamp too, because the next clock-in depends on the order of events. Give each event an id, so that a repeated delivery is ignored.
6. **A service:** Keep an append-only table of events and a table of sessions, with an index on `(employee_id, end)`. Handle each employee's events in one transaction that locks the employee row, so that two clock-ins cannot both succeed. Double-pay windows are shared by all employees, so keep them in their own table with a version number. A pay report stores the version that it used, and payroll can then repeat an old report exactly. Inside one process, one lock around each public method is the simple first step.

**After the assessment:** The source says that many candidates get full marks and are still rejected. Ask the recruiter whether the role is still open before you count on a next round.

**Pitfalls:**
- Applying the promotion at the time of `set_promotion` is the main mistake, and the source names it as the most common one. In example 1 it does not show, because no session is open at that moment. Test a promotion that arrives during a session.
- Paying old sessions at the current rate gives 5000 in example 1, where the right answer is 4000.
- An ignored or refused clock-in must not start the promotion. Check the state and the time before you touch the role.
- A loop that adds the overlap with every window counts overlapping windows twice. Merge first.
- When a new window joins old ones, the end of the merged window is the larger of the new end and the end of the last old window. A small window inside a large one breaks code that takes the new end.
- Sorting `(time, id)` with `reverse=True` also reverses the ids in a tie.
- String order puts `"e10"` before `"e2"`. Check which order the tests expect.

**How to say it in the interview:** The reported round is an online assessment without an interviewer. Use these steps as a work order there, and as a talk track in a live round. The source suggests at most 25 minutes for levels 1 and 2, 25 for level 3 and 30 for level 4. That leaves about 10 minutes for fixes.
1. "An employee is either clocked in or clocked out, so I write the two events as guarded state changes and agree on what happens to an event that does not fit."
2. "I store finished sessions and a running total. The ranking selects by time, largest first, and then by id."
3. "A promotion waits in its own slot, and only an accepted clock-in uses it. Each session keeps a copy of its rate, so I never rewrite history."
4. "Pay for a window is a sum over clipped sessions. I test a session that crosses the window edge before I go on."
5. "For double pay, I merge the windows and add one extra copy of the pay for the covered part. The promotion rate applies first, and the factor applies second."
6. "I check a window inside a session, two windows that partly overlap, and a small window inside a large one. If queries become frequent, I store sums of pay for each employee."
