# o003 solution: GPU credit grants with expiration

**Clarifying questions:**

- Is `expiration` a duration or an absolute time, and is the last moment included?
- Can calls arrive out of time order? Can a query ask about the past?
- Does a zero balance return 0 or `None`?
- Can a negative balance recover when a new grant arrives? If it cannot, does "subsequent" mean later event times or later calls?
- Can a grant and a usage share a timestamp, and which one applies first?
- Does speed matter now, or should I get the rules right first?

**Brute force:** Store the events. For each query, keep the events up to the query time, sort them and replay them. For every usage, scan all grants to find the usable one that expires soonest. With $n$ events, one usage can drain many grants, and each scan costs $O(n)$. A grant can be drained only once, so the total number of scans is $O(n)$. One query costs $O(n^2)$ time and $O(n)$ space.

**Optimal approach:** Keep the replay, but hold the usable grants in a min-heap keyed by the last valid time. The top of the heap is always the grant that must pay next.

Replay the sorted events with this state: the heap of `(end, remaining)`, the sum `live` of the remaining amounts, the uncovered usage `deficit`, and `latest_end`, which is the largest end among all grants seen.

1. Before each event at time $s$, pop every grant with `end < s`.
2. A grant first repays the deficit. The rest of it goes into the heap.
3. A usage drains the top of the heap repeatedly. Any amount that nobody covers joins the deficit.
4. At query time $t$, pop every grant with `end < t`. Return `None` if `latest_end < t` or if the deficit is positive. Otherwise return `live`.

The key insight is that expiry must be checked at each event's own time. A grant that is dead at the query time may have paid for earlier usage. If you drop it before the replay, a longer grant pays instead and the balance comes out too low. Example 5 in the question shows this: the right answer is 5, and the shortcut gives 1. One hint on the source page says to ignore grants already expired at the query time. That is correct only for the final sum, and the same page says so later.

A second insight is that `latest_end` answers "is any grant valid now?" in constant time. Every replayed grant started at or before $t$, so some grant is valid at $t$ exactly when the largest end is at least $t$. This also counts grants with nothing left, which example 3 needs.

**Why it is optimal:** A query with no saved work must read every relevant event. Suppose one large grant is followed by $n$ usages. Changing any single usage changes the answer, so any correct method reads all $n$ of them, which gives a lower bound of $\Omega(n)$. The replay costs $O(n \log n)$, so it is within a logarithmic factor of that bound. I do not claim that the logarithm is necessary.

**Complexity:** Let $n$ be the number of events and $q$ the number of queries.

| Class | Event | Query | Space |
|---|---|---|---|
| `GPUCredit` | $O(1)$ | $O(n \log n)$ | $O(n)$ |
| `ForwardGPUCredit` | $O(\log n)$ amortized | $O(\log n)$ amortized | $O(n)$, because of the id set |
| `HistoryGPUCredit` | $O(n)$ list insert in the worst case, plus dropped saved states and cached answers | see follow-up 1b | $O(n + n a / K + q)$ |

In the last row, $a$ is the largest number of grants in the heap and $K$ is the gap between checkpoints. Each grant enters the heap once and leaves it once, which gives the amortized bounds.

**Variants:**

- **Base form:** `GrantLedger` reuses the same replay. A grant without a start time becomes an event at minus infinity, so it is present before any usage. The result is `live - deficit`.
- **GPU Credit 2:** The main class already implements it.
- **Zero as None:** The report step adds one check, `live == 0`.
- **Permanent negative in event time:** The replay sets a flag when the deficit first becomes positive. The replay stops at the query time, so a query about an earlier moment never sees a later overdraft. A balance of exactly 0 does not set the flag.
- **Permanent negative in call order:** The object holds the flag, and a query that finds a negative balance sets it. In example 6, the query order 20, 5, 10, 5 gives 7, 5, `None`, `None`. The event-time rule gives `None`, 5, `None`, 5 for the same queries.

**Follow-ups:**

1. **Very many credit changes, in time order (1a):** Replay is not needed at all. `ForwardGPUCredit` keeps one live state and applies each event as it arrives. A query only pops expired grants. The class refuses a call that goes back in time, because it has already thrown away the state it would need. With millions of accounts, I would split the data by account id, since accounts do not interact.
2. **Late events and queries about the past (1b):** `HistoryGPUCredit` keeps a sorted event log and saves a checkpoint after every $K$ events. A checkpoint must hold the remaining grants, the deficit, the latest end and the failure flag.
   - **Query:** Find the prefix of events up to $t$ by binary search, copy the nearest checkpoint before it, and replay the rest. When the checkpoints exist, this costs $O(\log n + (a + K) \log a)$, because one query may pop every grant in the copied heap. Inserting the new answer into the sorted list of cached times adds $O(q)$ in the worst case. Missing checkpoints are rebuilt on the way.
   - **Late event:** Insert it in the log, delete every checkpoint whose prefix includes the insert position, and delete cached answers at or after its time. A cached `None` can also be wrong now, because a late grant may cover the old overdraft.
   - **Trade-off:** A small $K$ gives short replays and costs more memory. If late events often land near the start, most checkpoints die and the cost returns to a full replay. I would measure the lateness of events and the ratio of queries to updates before claiming a speedup.
   - **Storage limit:** I would also agree on a cutoff, such as closed billing periods, after which history cannot change. Older events then collapse into one snapshot.
3. **Enforcing credits in a live system (2):** The ledger above records usage and never refuses it, so enforcement is a separate layer.
   - **Rate limit by tier:** Each tier gets its own request rate and concurrency limit in front of the ledger. The source reports that interviewers accepted this framing. It bounds how far an account can overspend before the ledger catches up.
   - **Reserve and settle:** Before a job starts, reserve its estimated cost in one atomic step. When the job ends, charge the real cost and release the rest. A reservation needs a timeout, so a crashed job does not hold credit forever.
   - **Safe retries:** Each usage event carries a unique id, so a retry does not charge twice.
   - **Audit:** The append-only log is the source of truth, and the fast balance is a cache that can be rebuilt. A scheduled job compares the two.
   - **Failure choice:** If the ledger is down, decide by tier whether to allow a small overdraft or to reject work. This is a product decision, so I would ask.

**Pitfalls:**

- Dropping a grant with `end <= now` is off by one. The last moment is included.
- Adding up all grants and subtracting all usage gives the wrong total. In example 5 it gives 6 and the right answer is 5.
- Checking expiry against the query time before the replay gives the wrong payer.
- Returning `None` when the heap is empty is wrong, because a spent grant can still be valid.
- Letting a debt vanish when the grant that caused it expires breaks the "stays negative" rule.
- Changing stored grants during a query breaks the next query. Replay on fresh state.
- Forgetting a tie rule fails example 1 when the usage at time 30 is replayed before grant b. Grant a then pays, and the balance at time 41 is 2 and not 4. Example 2 does not show this mistake, because grant c4 repays the debt at once.

**How to say it in the interview:**

1. "Let me confirm the rules first: duration or absolute time, inclusive end, what zero returns, and whether a negative balance recovers."
2. "Calls can arrive out of order, so I will store events and replay them in time order for each query. That is easy to check, and you said speed is not the goal yet."
3. "During the replay I keep usable grants in a heap by expiry. I expire grants at each event's time, because a grant that is dead now may have paid earlier."
4. "I track uncovered usage as a separate deficit, and a new grant repays it first. I return None for a deficit or when no grant is valid."
5. "I will run your six cases, then add my own: usage before any grant, the last valid moment and the moment after, and a zero balance."
6. "For scale, ordered traffic needs one live heap and no replay. Late events need a sorted log with checkpoints, and I would measure the lateness before choosing the spacing."
