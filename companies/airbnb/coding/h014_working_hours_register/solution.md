# h014: solution

**Clarifying questions:**
- What do the methods return for an unknown id, a second entry, or an exit without an entry?
- Does an open session count toward time, ranking or salary?
- How are ties ordered in the ranking, and are employees with no time listed?
- Does a second promotion replace the one that waits, or is it refused?
- Is the double-pay total the full doubled amount or only the extra part?
- Do the edges of a grant period count, and can two touching periods join?
- Does a new grant period apply to sessions that are already finished?

In the online assessment nobody answers these questions. The method descriptions and the unit tests of each level take that role, so read them before you write code.

**Brute force:** Keep a log of sessions and a list of grant periods. Scan the whole log for every query, and compare each session with every grant period. With $S$ sessions in total, $E$ employees and $G$ grant periods, `total_time` takes $O(S)$ time, `salary` and `double_pay_total` take $O(SG)$, and the ranking takes $O(S + E \log E)$. The source says that brute force is accepted in the online assessment and that each passed test earns credit. This version is therefore a fair first draft.

**Optimal approach:** Each employee is a small state machine with two states, outside and inside. The class also keeps three kinds of data per employee: the current role, at most one waiting promotion, and the list of finished sessions.

1. `enter` checks the state first. Only an accepted entry moves the waiting promotion into the current role.
2. `exit` closes the session and stores `(start, end, pay)`. It also adds the length to a running total.
3. `top_employees` picks the best `n` rows with the key `(-time, id)`.
4. `salary` adds `length * pay * multiplier` over the sessions.

The key insight has two parts. First, the pay belongs to the session and not to the employee. The role changes only at an entry, so the pay cannot change during a session, and one number per session is enough history. A promotion that is scheduled while the employee is inside waits in its own field, so the open session keeps the old pay.

Second, a grant period that lies inside another one never matters. Any session inside the small period is also inside the large one. After we drop such periods, the starts and the ends both go up from left to right. For a session $[a, b]$, look at the last period with start $\le a$. It has the latest end among all periods that start in time. The session qualifies exactly when that end is $\ge b$, so one binary search answers the question.

**Why it is optimal:**
- `total_time` takes constant time, and no method can do better than that up to a constant factor.
- `top_employees` reads every total once, because the class keeps no order between queries. Any unread total could be the largest one, so $\Omega(E)$ is needed for $n \ge 1$ without extra stored order. Follow-up 2 removes this cost by storing an order.
- The containment test needs $\Omega(\log G)$ comparisons in the comparison model. Take $G$ separate periods and sessions of length 0 at point $a$. Each leaf of a comparison tree on $a$ accepts a set of points without gaps, so one leaf cannot accept points from two separate periods. The tree therefore has at least $G$ leaves and depth $\Omega(\log G)$.
- `salary` is not optimal for repeated calls, since it reads the sessions again. We chose it because it is short and correct, and follow-up 1 shows the faster version.

**Complexity:** Let $k$ be the number of sessions of one employee.

| Method | Time |
|---|---|
| `add_employee`, `enter`, `exit`, `total_time`, `schedule_promotion`, `current_role` | $O(1)$ on average |
| `top_employees` | $O(E \log n)$ |
| `salary`, `salary_between` | $O(k \log G)$ |
| `add_grant_period` | $O(G)$, because a Python list shifts its items |
| `double_pay_total` | $O(E + S \log G)$ |

The space is $O(E + S + G)$.

**Variants:**
1. **Ranking inside one position:** Filter the rows by the current position before the selection. Ask whether time from an older position counts. Here it does. If it does not, group the sessions by position and store the position in each session.
2. **Promotion with a start date:** `enter` compares the timestamp with `not_before`. An earlier entry leaves the promotion waiting.
3. **Salary for a window:** The paid length is $\min(e, end) - \max(s, start)$ when it is positive. The multiplier still uses the whole session. A session that is cut by the window must not start to qualify because of the cut.
4. **One badge event:** `badge` tries `enter` and then `exit`. The state allows at most one of them, so no extra flag is needed. The one risk is a missed event, because it swaps the meaning of all later events.

**Follow-ups:**
1. **Frequent salary queries:** Keep running sums. Each employee gets a normal sum and an extra sum, and the register gets one global extra sum. On `exit`, test the new session once and update the sums. On `add_grant_period`, find the finished sessions that lie inside the new period and are not yet marked as doubled, then mark them and add their extra pay. Grants are never removed, so a session is marked at most once. Both queries then take $O(1)$ time. The cost moves to `add_grant_period`, which scans the unmarked sessions unless they sit in an index by start time.
2. **Frequent ranking:** Keep a balanced tree or a sorted list with the key `(-time, id)`. Each exit removes the old key and inserts the new one in $O(\log E)$ with a tree. A query then reads the first $n$ keys in $O(n)$ after it finds the first one. Python's standard library has no such tree. `bisect.insort` on a list works for moderate sizes, although it shifts $O(E)$ items.
3. **Partial overlap pays double:** Now touching periods should join, because each time unit counts by itself. Merge the grant periods into a union of separate intervals. For each session, add the length of its overlap with the union. Prefix sums over the merged intervals give the covered length up to any time point, so each session takes $O(\log G)$. This rule is different from the reported one, which needs full containment.
4. **Forgotten exit:** Do not guess silently, because this is pay data. Leave the session open, flag it after a limit such as 16 hours, and let a manager add a correction. Record the correction as a new event with its author, so that the history can be checked later. A policy that closes sessions by itself must be agreed with the payroll team.
5. **Late events:** The state machine assumes time order, so a late event is refused here. To accept it, store the raw events and treat the sessions as a derived result. Sort the events of that employee by time, and replay from the last checkpoint before the late event. A promotion then needs its own timestamp, because "next entry" depends on the event order. Give each event an id, so that a repeated delivery is ignored.
6. **Threads:** Each method reads and then writes the state, so two calls can mix. One lock around each public method is correct and simple. A lock per employee allows more parallel work on `enter` and `exit`. The ranking and the double-pay total then need a consistent view, either from taking all locks in a fixed order or from a snapshot. In a real service, a database transaction with a row per employee does the same job.

**Pitfalls:**
- Paying old sessions at the current pay is the main mistake. Example 3 would give 400 in place of 300.
- A rejected entry must not start the promotion. Check the state before you touch the role.
- A second entry must not overwrite the start of the open session.
- Comparing a session with only the latest grant by start is wrong when a long early period is still in the list. The dropped inner periods make this check safe.
- Two overlapping grants must not multiply the pay by four.
- Merging touching grants looks natural, but it changes the answer under the rule that one period must hold the whole session.
- Sorting with `reverse=True` on `(time, id)` also reverses the ids in a tie.

**How to say it in the interview:** The reported round is an online assessment without an interviewer. Use this talk track if the same problem appears in a live round, and use it as a work order in the assessment.
1. "An employee is either outside or inside, so I will write `enter` and `exit` as two guarded state changes and agree on the return values for bad events."
2. "I store finished sessions and a running total, so total time is a direct read. The ranking selects the top `n` by time and then by id."
3. "A promotion waits in its own field. Only an accepted entry applies it, and each session keeps a copy of its pay. Salary is then a sum over sessions."
4. "For double pay, I first write the simple check against every grant period and pass the tests. Then I drop periods that lie inside others, and one binary search is enough."
5. "I will test a second entry, an exit without an entry, a promotion scheduled while the employee is inside, and a session that ends exactly at the edge of a grant."
6. "If queries become frequent, I keep running sums and mark each session as doubled at most once."
