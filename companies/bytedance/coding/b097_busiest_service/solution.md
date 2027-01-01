# b097: Busiest service in a rolling time window (solution)

Only the title of this question was available, so the rules below are my choices. In a real round, the clarifying questions matter as much as the code.

**Clarifying questions:**

- Does busiest mean the most events, or the most bytes or processing time? I assume the most events.
- Do events arrive as a live stream, or do I get a finished log? I assume a stream, and the finished log is a variant.
- Do events arrive in time order? I assume yes for the base problem.
- Is an event exactly $W$ old inside the window? I assume no, so the window is $(now - W, now]$.
- What should I return for a tie and for an empty window? I return the first name in string order, and `None`.

**Brute force:** Keep every event in a list. For each query, scan the list, count the events of each service in the window, and take the largest count. A query costs $O(N)$ time for $N$ stored events, and the list grows with the whole stream. Dropping old events lowers the cost to $O(n)$ per query, where $n$ is the number of events in the window. That is still slow when queries are frequent.

**Optimal approach:** Use three structures.

1. A queue holds the events in time order. The oldest event is always at the front, so expired events leave from the front.
2. A dictionary holds the current count of each service.
3. A max-heap holds entries of the form `(level, service)`. It finds the largest count without a scan.

The hard part is the heap, because an expired event lowers a count and a heap cannot easily find and change an old entry. The key insight is that the heap can keep wrong entries for a while, as long as they are checked when they reach the top.

An entry `(level, service)` is pushed each time a count rises to `level`. An entry is stale when its level is above the current count of its service. A query pops stale entries from the top, and the first entry that is not stale is the answer.

This works because of one invariant. A service with count $c$ has an entry for every level $1, 2, \dots, c$. A count rises by one at a time, so each level gets its entry on the way up. An entry is popped only when its level is above the count, so no level from $1$ to $c$ is ever lost. When a count falls from 5 to 4, the entry for level 4 is already in the heap, so expiry pushes nothing.

The first entry that is not stale must therefore be right. Its level is at most the count of its service. If some service had a higher count, the entry for that count would sit above it. The same argument covers a tie with a smaller name, because the heap orders equal levels by name.

A stream with no queries would never pop a stale entry, so the heap could grow forever. The code rebuilds the heap when it holds more than $2n + 16$ entries. The rebuild writes levels $1$ to $c$ for each service, which is exactly $n$ entries.

**Trace of Example 1:** The window is 10.

1. After the three events, the heap holds `(2, auth)`, `(1, auth)` and `(1, search)`.
2. The query at 10 expires nothing, because the event at time 1 is only 9 old. The top entry `(2, auth)` matches the count, so the answer is `("auth", 2)`.
3. The query at 11 expires the event at time 1, and the count of `auth` falls to 1. The entry `(2, auth)` is now stale and is popped. The next entry is `(1, auth)`, so the answer is `("auth", 1)`.
4. The query at 14 expires the last event. All remaining entries are stale, the heap empties, and the answer is `None`.

**Why it is optimal:** I can prove a bound on the reading time and a bound on the memory.

- **Time:** Take an odd number $n$ of events in one window. Service A has $(n+1)/2$ of them and service B has the rest. If an algorithm skips one event of A, that event could have belonged to B, and then B would win. The algorithm must read every event of A, so it needs $\Omega(n)$ time in total. This means constant amortized time per event is the best possible order. `AnyTieTracker` reaches it in expectation. The base version pays an extra $\log n$ factor for the fixed tie rule. I do not claim that this factor is necessary.
- **Memory:** Suppose one event arrives at each time unit, and each event is A or B. After $W$ events, let time pass with no new event and query at every step. Each step drops one known position from the window. The answer gives the winner and its count, and the window length is known, so both counts are known at every step. The difference between two steps reveals the dropped event, so the queries recover all $W$ letters. The state must tell $2^W$ streams apart, and it needs at least $W$ bits. An exact deterministic tracker therefore needs memory that grows linearly with the window in the worst case.

**Complexity:** Let $n$ be the largest number of events in the window, $S$ the number of active services and $N$ the length of a finished log. Dictionary operations count as expected $O(1)$, and name length counts as a constant.

| Operation | Time | Space |
|---|---|---|
| `record`, `busiest` in the base tracker | $O(\log n)$ amortized | $O(n)$ |
| `record`, `busiest` in `AnyTieTracker` | $O(1)$ amortized | $O(n)$ |
| `top_k` | $O(S \log k)$ plus the expiry work | $O(k)$ extra |
| `record`, `busiest` in `LateEventTracker` | $O(\log n)$ amortized | $O(n)$ |
| `busiest_at` with $q$ queries | $O(N \log N + q \log q)$ | $O(N + q)$ |
| `peak_window` | $O(N \log N)$ | $O(N)$ |

The word amortized matters. One call after a long quiet period can expire many events. Each event enters the queue once and leaves once, and each heap entry is popped at most once, so the total over all calls stays small. A rebuild costs $O(n)$, and it needs enough earlier records and expiries to pay for it.

**Variants:**

- **Any tied winner is fine:** Replace the heap with buckets, where bucket $c$ lists the services whose count is $c$. An event moves one service up or down by one bucket. A new event can raise the highest count by at most one. When the top bucket empties during an expiry, the service that left it now has count $c - 1$, so the highest count falls by exactly one. No search is needed. Each service remembers its index in its bucket, so it leaves by a swap with the last item. This gives $O(1)$ amortized expected time.
- **Top k:** Scan the active services with a heap of size $k$. This is simple and good for rare calls. For frequent calls, a balanced tree ordered by count and name gives $O(\log S)$ updates and reads the first $k$ items directly.
- **Late events:** A late event does not belong at the back of the queue, so a min-heap ordered by time replaces the queue. An event at or before the clock minus $W$ is dropped, because no allowed query can include it. The count structure does not change.
- **Finished log:** Sort the events and the queries by time, and sweep both once with the base tracker. Store each answer at the original index of its query.
- **Peak load:** Keep one queue of recent times per service. For each event in time order, add it to its queue, drop the old times, and compare the queue length with the best so far. It is enough to check windows that end at an event of the counted service. Any other window can move its end back to the last such event, and it loses none of that service's events.

**Follow-ups:**

1. **High event rate:** I would store counts and drop single events. All events with the same service and time become one entry with a count, and the answer stays exact. If that is still too much, I would round times to a bucket such as one second. A query then treats the oldest bucket as fully in or fully out, so each count can be wrong by at most the events of that service in one bucket. The queue then holds at most one entry for each active service in each bucket. The heap must change too, because it keeps one entry for every level of every count, so it would still grow with the number of events. I would push one entry whenever a total rises or falls, and treat an entry as valid only while it equals the current total. I would also rebuild the heap from the totals when stale entries pile up.
2. **Many machines:** I would route events by a hash of the service name, so one machine sees every event of a service. Each machine reports its best pair for the same `now`, and the largest pair is the exact answer. A very busy service can overload its machine, so I would let each source add up its events per second before it sends them. Local winners are not enough if events are split at random. For example, machine 1 has a: 3 and b: 2, and machine 2 has c: 3 and b: 2. Service b has 4 events in total, and it wins on neither machine.
3. **Too many service names:** If an approximate answer is allowed, I would use a heavy-hitters summary such as Misra-Gries. With $m$ counters over $N$ events, it undercounts any service by at most $N/(m+1)$. The summary cannot forget old events, so I would keep one summary per time block and merge the blocks that overlap the window. The oldest block adds a further error of at most its own size. If the answer must be exact, I would split the names across machines by hash.
4. **Bytes or processing time:** The queue stores the amount with each event, and the dictionary stores a total per service. Totals no longer move by one, so two ideas break. The bucket trick fails, and an expired event can lower a total to a value that was never pushed. I would push an entry on every change, including expiry, and call an entry valid only when it equals the current total. The cost stays $O(\log n)$ amortized. I would use integer units such as bytes or microseconds, because repeated adding and subtracting of floats builds up rounding error.
5. **Many threads:** `busiest` also changes the state, because it expires events and pops the heap. A read lock is therefore not enough, and one lock around each call is the simplest correct answer. If that lock becomes slow, I would split the services over several trackers with one lock each, and a query would merge their best pairs. That merged answer may mix slightly different moments. Threads can also deliver events out of order, so I would use the late-event version.
6. **Several windows:** I would keep one shared list of events, as long as the largest window needs. Each window length gets its own start position in the list and its own counts and heap. An event is then stored once, and each call does the expiry work once per window length.

**Pitfalls:**

- Using `<` in place of `<=` in the expiry test keeps an event that is exactly $W$ old.
- Expiring events only in `record` gives stale answers after a quiet period. The query must expire events too.
- Pushing only the newest count of each service during a rebuild loses the lower levels. The service then disappears from the heap when its count falls.
- Never removing stale entries lets the heap grow with the whole stream.
- Leaving services with count zero in the dictionary leaks memory when names keep changing.
- Python has only a min-heap, so the code stores the negative level. The name stays as it is, which gives the right tie order.
- Changing the state before validating the input leaves the tracker half updated after an error.

**How to say it in the interview:**

1. "I will first fix the rules. Busiest means the most events, the window excludes an event exactly $W$ old, and ties go to the first name."
2. "The direct method rescans the window for each query, which costs $O(n)$. I want to avoid that scan."
3. "A queue tells me which events expire, and a dictionary keeps the counts. The remaining problem is the maximum when counts can fall."
4. "I push an entry each time a count rises, and I skip stale entries at the top. The lower levels are already in the heap, so a falling count needs no push."
5. "Each event is pushed and popped at most once, so a call costs $O(\log n)$ amortized. I rebuild the heap when it is mostly stale, so memory stays $O(n)$."
6. "I will test the boundary at exactly $W$, a tie, an empty window and a leader that falls. If any tied winner is fine, buckets by count bring this to $O(1)$."
