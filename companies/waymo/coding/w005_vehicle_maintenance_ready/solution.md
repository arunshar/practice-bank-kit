# w005 solution: Vehicle readiness from maintenance events

**Clarifying questions:**

1. Do the events arrive sorted by time? I assume that they may not, so I sort them.
2. Which action goes first when an `end` and an `open` share a timestamp? I assume that the `end` goes first, so a new job may start when the old one finishes.
3. Is an `end` without an `open` invalid? I assume that it is.
4. Can one type be opened again after it was closed? I assume that it can.
5. Is there a fixed list of types? I assume that there is none, and I accept any non-empty string.
6. What is the answer for an empty log? I assume that the vehicle is ready.

Ask questions 1 to 3 first, because they change the answer. The whole exchange should take about two minutes.

**Brute force:** For each type, find the earliest unused `open`, then search the whole log for the earliest `end` after it. Compare each job with every other job of the same type to look for an overlap. Each search and each comparison round reads up to $n$ entries for up to $n$ jobs, so the cost is $O(n^2)$ time.

**Optimal approach:** Replay the log in time order and remember which types are active now. The key insight is that the rule allows at most one active job per type. One yes-or-no fact per type therefore describes the whole past, and a set of type names holds it.

1. Validate the entries and sort them by time, with `end` before `open` at equal times.
2. On `open`, return `False` if the type is already in the set. Otherwise add it.
3. On `end`, return `False` if the type is not in the set. Otherwise remove it.
4. After the last entry, return `True` only when the set is empty.

A stack is not needed. Jobs of different types may cross each other, as in open oil, open brake, end oil, end brake. A stack would reject that legal log.

**Why it is optimal:** The replay is correct because of one invariant. After each entry, the set holds exactly the types that have an open job, and no rule was broken so far. Each step either keeps this true or finds a broken rule.

- **Sorted input:** The replay reads $n$ entries. On a valid log, a correct algorithm must read every entry. If it skipped one, we could flip that entry's action. The flip changes the number of opens minus the number of ends for its type from 0 to 2 or to −2, so the true answer becomes `False` and the algorithm would not notice. The bound is $\Omega(n)$.
- **Unsorted input, comparisons only:** Take $m$ integers $x_i$ and build the oil jobs `open` at $2x_i$ and `end` at $2x_i + 1$. The log is valid exactly when all $x_i$ are distinct. Each comparison of two event times gives the same information as one comparison of two of the $x_i$. When the $x_i$ are distinct, the algorithm must compare every pair of neighbors in sorted order, because otherwise the two values could be equal without being noticed. Those comparisons fix the full sorted order, so the algorithm needs at least $\log_2(m!) = \Omega(m \log m)$ comparisons.
- **Limit of this bound:** It covers methods that only compare times. Integer times from a small range can use a counting sort or a radix sort, and the total is then linear.

**Complexity:** The time is $O(n \log n)$ for the sort plus $O(n)$ expected for the replay. The space is $O(n)$ for the sorted copy. If the input is already sorted, the replay alone takes $O(n)$ expected time and $O(k)$ space, where $k$ is the number of distinct types.

**Variants:**

- **Tie variant:** Only the second part of the sort key changes. The default gives `end` rank 0 and `open` rank 1. `"open_first"` swaps the ranks. `"input_order"` gives both the same rank, and Python's stable sort then keeps the input order.
- **What each rule accepts:** The table shows two small oil logs.

| Log | `end_first` | `open_first` | `input_order` |
|---|---|---|---|
| Jobs 1 to 5 and 5 to 9 | `True` | `False` | depends on the list |
| One job that opens and ends at 5 | `False` | `True` | depends on the list |

**Follow-ups:** The real follow-up is not known. These are likely choices written for this bank.

1. **Explain the answer:** `find_problems` replays the log in the same way, but it records a problem and continues. It stores the open time of each active type in a dictionary, so it can report when an unclosed job began. The recovery rule matters after a double open. I keep the first `open` active and ignore the second, and I would say this aloud, because another rule gives a different list. The cost is the same as the base problem.
2. **Readiness at given moments:** A job is active at time $t$ when it opened at or before $t$ and did not end at or before $t$. The number of active jobs is therefore the count of opens at or before $t$ minus the count of ends at or before $t$. Two sorted lists and two binary searches give both counts. The cost is $O(n \log n)$ once and $O(\log n)$ for each query. This works only when every end has its own earlier open, so the code rejects a log with stray ends or double opens.
3. **Live events:** `ReadinessTracker` keeps the active set, a flag for a broken rule and the last time. Each `record` and each `is_ready` takes $O(1)$ expected time, and the memory is $O(k)$. A live feed cannot wait to see whether an `end` with the same timestamp will follow, so ties count in arrival order.
4. **A whole fleet:** Use the pair (vehicle id, type) as the key, and keep a count of active jobs and a broken flag for each vehicle. A vehicle is ready when its count is 0 and its flag is off. The events of one vehicle do not affect another vehicle, so the work can be split by vehicle id across machines. A vehicle with no events should come from a vehicle list, because the log alone cannot name it.
5. **Late events:** Hold the entries in a min-heap ordered by time, and release an entry only when the feed's newest time is more than an agreed delay past it. The answer is then correct up to that point, provided that no entry is later than the agreed delay. A longer delay accepts more late entries but makes the answer older. An entry that is still too late needs a replay of that vehicle's stored log. For a safety decision, I would report "not ready" while entries are still waiting.

**Pitfalls:**

- Comparing only the number of opens and ends misses a double open followed by two ends. It also misses an `end` that comes before its `open`.
- Forgetting the final check accepts a log with an unclosed job.
- Sorting whole entries as tuples puts the action first, so all the ends come before all the opens. Sort with an explicit key.
- Sorting by time alone leaves ties to the input order. That is a real choice, so state it.
- Adding to the set without checking it first hides a double open.
- The source has one speed warning. A candidate with the right logic lost time on syntax while compiling and never reached the follow-up, and an automated rejection came about a week later. Practice in a plain editor without autocomplete until the base solution and its tests take less than 25 minutes.

**How to say it in the interview:**

1. "I will confirm three rules first: whether the input is sorted, what happens on a tie, and whether an end without an open is invalid."
2. "At most one job per type can be active, so a set of active types is all the state that I need."
3. "I sort by time with ends first on ties. Then I add on open and remove on end, and I return false when a rule breaks."
4. "At the end the set must be empty. The sort costs n log n and the replay is linear."
5. "I will run five cases now: unclosed, double open, end without open, interleaved types, and an empty log. Then I will add a tie."
6. "The base is done. I can return the reasons, answer queries at a given time, or handle a live feed next."
