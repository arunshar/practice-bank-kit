# f045 solution: Maximum number of events that can be attended

**Clarifying questions:**

- Is one day of presence enough to attend an event, or must I stay for all of its days? This changes the algorithm, so I ask it first.
- Does the end day belong to the event?
- Can I attend only one event per day?
- How large are the day numbers, and can there be long stretches without events?
- Do you want only the count, or also the day for each event?

**Brute force:** For each event, try to miss it or to attend it on any free day in its range. With $n$ events of at most $L$ days each, this takes $O((L + 1)^n \cdot L)$ time. The recursion uses $O(n)$ space. The tests use this method on small inputs.

A better baseline treats the problem as a matching between events and days. Augmenting paths solve that matching exactly, but they ignore the fact that each event covers a run of consecutive days.

**Optimal approach:** The key insight is that all events that are open today are equally good to attend today. They differ only in how long they can still wait. So I attend the open event that ends first.

1. Sort the events by start day.
2. Move through the days. On each day, push the events that have started into a min-heap keyed by end day.
3. Remove the events at the top of the heap that ended before today.
4. If the heap is not empty, pop the event that ends first and attend it today.
5. If the heap is empty before a day begins, jump to the next start day. This keeps the running time free of the size of the day numbers.

**Trace of Example 3:** The events are `[1, 4], [2, 2], [2, 3], [3, 3]`.

| Day | End days in the heap | Attended | Count |
|---|---|---|---|
| 1 | 4 | `[1, 4]` | 1 |
| 2 | 2, 3 | `[2, 2]` | 2 |
| 3 | 3, 3 | `[2, 3]` | 3 |
| 4 | 3 | none, because the event ended on day 3 | 3 |

**Why it is optimal:** I show by an exchange argument that some best plan agrees with the greedy choices on every day.

Take a best plan that agrees with the greedy method before day $d$. Suppose that the greedy method attends event $e$ on day $d$. There are three cases:

- **The plan already attends $e$ on day $d$:** Nothing changes.
- **The plan misses $e$:** Attend $e$ on day $d$ in place of whatever the plan did that day. The count does not fall.
- **The plan attends $e$ on a later day $d'$:** Move $e$ to day $d$. If the plan used day $d$ for another event $f$, move $f$ to day $d'$. Event $f$ is open on day $d$ and ends no earlier than $e$, so it is still open on day $d'$.

The plan cannot attend $e$ before day $d$, because it agrees with the greedy method there. If the greedy method attends nothing on day $d$, then no unattended event is open, so the plan attends nothing either. Repeating this day by day turns the best plan into the greedy plan without lowering the count.

**Lower bound on time:** This bound covers algorithms that learn about the days only by comparing two of them, possibly after adding a constant of size at most $n$. The code above fits that description when `per_day` is 1.

Take $n$ one-day events whose days are all more than $2n$ apart, so the answer is $n$. Suppose that the algorithm never compares two days that are neighbors in sorted order. Then I can make those two days equal without changing the result of any comparison that it made. The right answer becomes $n - 1$, but the algorithm still says $n$. So a correct algorithm must compare every pair of neighbors, and the results fix the sorted order. The $n!$ orders need $n!$ leaves in the decision tree, so its depth is at least $\log_2(n!)$, which is $\Omega(n \log n)$.

**Complexity:**

| Function | Time | Space |
|---|---|---|
| `max_events` | $O(n \log n)$ | $O(n)$ |
| `plan_days` | $O(n \log n)$ | $O(n)$ |
| `max_events_with_daily_limit` | $O(n \log n)$ | $O(n)$ |
| `max_whole_events` | $O(n \log n)$ | $O(n)$ |

Each event enters the heap once and leaves it once. Every pass of the main loop removes at least one event from the heap, so there are at most $n$ passes, however far apart the days are.

**Variants:**

1. **Return the plan:** Store the event index next to the end day in the heap. When an event is popped to be attended, write today's date at its index. Missed events keep `None`. Test for `None` by identity, because day 0 is a real day.
2. **Several events per day:** Pop up to `per_day` open events each day. Think of each day as `per_day` separate slots, and the same exchange argument applies to each slot. This is also the answer for a team of `per_day` people who want to cover as many different events as possible.
3. **Attend the whole event:** This is classic interval scheduling, and it needs no heap. Sort by end day and take each event that starts after the last chosen one ends. The event that ends first leaves the most room, so it can replace the first event of any best plan. The test is `start > last_end`, because a shared boundary day is a conflict.

**Follow-ups:**

1. **Streaming:** It depends on what is announced when.
   - If each event is announced by its start day, the method already works online. I add new events to the heap and choose one each day. The choice for today never needs events that start later.
   - If events arrive in any order and I only plan ahead, a new event raises the best count by 0 or 1. I keep the current plan as a matching and search for one augmenting path from the new event. The path moves some planned events to other days until a free day is found. If there is no path, the count stays the same.
2. **Memory:** With input in order of start day, I need only the heap. Open events with the same end day are interchangeable for the count, so I can store each end day once with a counter. The memory is then the number of different end days among the open events. If I must return the plan, I also need the event ids.
3. **Threads:** Sorting can run in parallel. The sweep is sequential inside one busy stretch, because each choice depends on the earlier ones. However, the schedule splits at every point where all earlier events have ended before the next one starts. No event crosses such a point, so the parts are independent and their counts add up. If one long event covers everything, this gives no split.
4. **Values:** Ending first is no longer enough, because a valuable event may lose its day. Handle the events from the highest value to the lowest, and keep an event if all the kept ones can still be scheduled together. This works for values that are zero or more, because the sets of events that can be scheduled together form a transversal matroid. The greedy method by weight is exact on a matroid. The check for each event can be one augmenting path search. If an event must be attended in full, this argument fails, and f019 solves that form with dynamic programming.
5. **Small day range:** Sort by end day with a counting sort. For each event in that order, take the earliest free day that is at or after its start day, if it is no later than its end day. A disjoint-set structure finds that day, because each used day points to the next one. With path compression and union by size, the total is $O((n + D) \, \alpha(n + D))$ time and $O(n + D)$ space. The lower bound above does not apply, because the days are used as array positions.

**Pitfalls:**

- Do not sort by end day and simply move one day pointer forward. On `[2, 2], [1, 3], [3, 3]` that pointer starts at day 2 and never returns to day 1, so it finds 2 events when 3 are possible.
- Do not sort by start day and take the events in that order. On `[1, 1], [1, 9], [1, 9], [2, 2]` the long events use day 2, and `[2, 2]` is missed.
- An event that ends today is still open. Remove it only if its end day is less than today.
- Move to the next day after each attended event. Without this step, one day serves many events.
- Stepping through every calendar day is slow if the days are far apart. The jump to the next start day fixes this.
- The loop must continue after the last start day, because the heap can still hold open events.

**How to say it in the interview:**

1. "First, I want to check the meaning of attend. I assume that one day is enough, the end day counts, and I can attend one event per day."
2. "Trying every day for every event is exponential. It is also a matching between events and days, but consecutive days let me do better."
3. "Every open event is worth the same today, so I attend the one that ends first. If a best plan did something else, I can swap the two events, because the other one can wait at least as long."
4. "I sort by start day and keep a min-heap of end days. Each day I add the events that started, drop the ones that ended, and pop one. If the heap is empty, I jump to the next start."
5. "Let me trace `[1, 4], [2, 2], [2, 3], [3, 3]`. Days 1, 2 and 3 each serve one event, and the last one has ended by day 4. The answer is 3."
6. "Each event is pushed and popped once, so the time is n log n and the space is linear. If events must be attended in full, I would sort by end day and drop the heap."
