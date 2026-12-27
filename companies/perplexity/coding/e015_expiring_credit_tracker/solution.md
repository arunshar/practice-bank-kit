# e015 solution: Credit tracker with expiring credits

**Clarifying questions:**

- Is the end of the range inclusive, and is it an absolute time or a duration?
- Can calls arrive out of time order? Can a query ask about the past?
- What should happen when usage exceeds the available credit? It could be refused, or it could create a debt.
- Can an addition and a usage share a timestamp, and which one applies first?
- How many events and queries should I expect, and does speed matter at first?

**Brute force:** Store the events. For each query, sort the events up to the query time and replay them. For every usage, scan all credits to find the valid one that expires earliest. With $n$ events, each scan costs $O(n)$. Each scan either finishes a usage or empties a credit, so there are $O(n)$ scans. One query costs $O(n^2)$ time and $O(n)$ space.

**Optimal approach:** Keep the replay, but hold the valid credits in a min-heap keyed by `end`. The top of the heap is the credit that must pay next.

The replay keeps three values: the heap of `(end, remaining)`, the sum `live` of the remaining amounts, and the uncovered usage `deficit`.

1. Before each event at time $s$, pop every credit with `end < s`.
2. An addition repays the deficit first. The rest of it goes into the heap.
3. A usage drains the top of the heap until it is paid or the heap is empty. Any unpaid amount joins the deficit.
4. At query time $t$, pop every credit with `end < t` and return `live - deficit`.

The key insight is that expiry must be checked at each event's own time. Credit that is gone at the query time may have paid for earlier usage. Example 3 shows this. The first credit pays 4 at time 5 and then expires, so the second credit still holds 5 at time 20. If you remove expired credits before the replay, the second credit pays and the answer becomes 1, which is wrong.

**Why it is optimal:** Consider a query that has no saved work, after one large credit and $n$ usages. Changing any single usage changes the answer, so a correct method must read all $n$ of them. That gives a lower bound of $\Omega(n)$ for such a query. The replay costs $O(n \log n)$, so it is within a logarithmic factor of the bound. I do not claim that the logarithm is necessary. The ordered class below avoids the replay because it saves its work between calls.

**Complexity:** Let $n$ be the number of recorded events.

| Class | `add_credit` | `subtract` | `get_credit` | Space |
|---|---|---|---|---|
| `CreditTracker` | $O(1)$ amortized | $O(1)$ amortized | $O(n \log n)$ | $O(n)$ |
| `OrderedCreditTracker` | $O(\log n)$ | $O(\log n)$ amortized | $O(\log n)$ amortized | credits not yet expired or used up, as of the last call |

In the replay, each credit enters the heap once and leaves it at most once. In the ordered class, each credit also passes once through a second heap. One call can be slow when many credits start or expire together, but the total over all calls is $O(n \log n)$.

**Variants:**

- **Time-ordered calls:** `OrderedCreditTracker` keeps one live state. A second heap, keyed by `start`, holds credit that has not started. Each usage or query first moves the started credits into the live state in order of start time, and then it drops the expired ones. The class refuses a call that goes back in time, because it has already thrown away the state that it would need.
- **No overspending:** The same class compares the amount with `live` before it takes anything. The check comes first, so a refused call never takes part of the amount. This variant needs ordered calls. With late events, a new usage in the past could make an already accepted usage unaffordable.

**Follow-ups:**

1. **Long histories with late events:** Keep the events in a sorted log and save a copy of the state after every $K$ events. A query starts from the nearest saved copy before its time and replays at most about $K$ events. Each copy costs time and space linear in the credits that are valid at that point, and a query must work on its own copy, so $K$ should not be too small. A late event deletes every saved copy that comes after its position. This works well when late events land near the end of the log. If they often land near the start, most copies die and the cost returns to a full replay. I would measure the lateness first. I would also agree on a cutoff, such as a closed billing period, after which history cannot change. This design is not coded here.
2. **Many requests at the same time:** The check and the deduction must be one atomic step per account. In one process, a lock for each account is enough. In PostgreSQL, one transaction can lock the account row with `SELECT ... FOR UPDATE`, deduct from the credit rows in order of `end`, and commit. Each usage should carry a unique request id, so a retry does not charge twice. For long jobs, I would reserve an estimate first and settle the real cost at the end. Each reservation needs a timeout, so a crashed job does not hold credit forever.
3. **Credit that is about to expire:** After expired entries are removed, the top of the heap has the earliest end. Entries with equal ends must be summed to report the full amount. To list everything that expires before a cutoff, scan the heap and keep the entries with an end before it. That costs time linear in the heap size. A sorted structure helps only if this query is frequent.

**Pitfalls:**

- Dropping credit with `end <= now` is off by one, because the last moment is included.
- Adding up all valid credit and subtracting all usage gives the wrong total. In example 3, that gives 1 at time 20 and the right answer is 5.
- Checking expiry only at the query time makes the wrong credit pay.
- Pushing future credit into the live heap early lets usage spend credit that has not started.
- Changing stored credits during a query breaks the next query. The base class replays on fresh state.
- Letting usage at time 30 apply before credit that starts at 30 changes who pays. State the tie rule before coding.

**How to say it in the interview:**

1. "Let me confirm the rules: an inclusive end, whether calls can be out of order, and what happens when usage exceeds the credit."
2. "I will first store the events and replay them in time order for each query. That handles late calls and is easy to check."
3. "During the replay I keep valid credits in a heap by expiry, so the next credit to pay is on top."
4. "I expire credits at each event's time, because credit that is gone now may have paid earlier. I will walk through a small case that shows it."
5. "I track unpaid usage as a separate debt. My tests cover the last valid moment, the moment after it, one usage over several credits, and usage recorded before its credit."
6. "If calls arrive in time order, I can drop the replay. One heap holds future credit by start, one holds live credit by end, and each call is logarithmic on average over the sequence."
