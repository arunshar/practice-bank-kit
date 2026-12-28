# m024 solution: Tally service: record events and count a time range

**Clarifying questions:**

- What is the unit of a timestamp, and do I need exact answers or answers per second or per minute? The answer sets the bucket size.
- How far back do queries go? This retention period sets the memory.
- Can events arrive late or out of order? If so, by how much?
- How many threads write, and how many read? A metrics service usually has far more writes.
- Must a query see every event that finished before it? I assume yes.
- In the rolling variant, does "60 minutes" mean 60 minute buckets with the current one included? I assume yes.

**Brute force:** Append each timestamp to a list and scan the list for each query. A bump takes $O(1)$ time, a query takes $O(n)$ time, and memory is $O(n)$ for $n$ events.

**Optimal approach:** I build it in three steps, and the public methods do not change.

1. **Exact version (`TallyService`):** Keep the timestamps sorted. A query is two binary searches: the position after the last value at or below `end_time`, minus the position of the first value at or above `start_time`. An in-order event goes to the end of the list.
2. **Bounded version (`BoundedTallyService`):** Group events into $B$ buckets and store running totals in a circular array. Slot $b$ holds the number of accepted events in all buckets up to $b$. The count for buckets $l$ to $h$ is $total[h] - total[l-1]$, which reads two slots.
3. **Concurrent version (`ConcurrentTallyService`):** Give each writer thread one of $S$ independent copies of step 2, each with its own lock. A query adds the copies.

The key insight is that a range count is a difference of two running totals. The totals never need to be reset. When an old bucket expires, its slot is overwritten, and the difference between two newer slots stays correct.

The circular array has $B + 1$ slots. The extra slot holds the total just before the oldest retained bucket, because a query that starts at the oldest bucket needs it.

Three cases happen in `bump`:

- An event in the newest bucket adds 1 to one slot.
- An event in a newer bucket first copies the current total into the skipped slots, because those buckets are empty. It never fills more than $B + 1$ slots.
- A late event in a retained bucket adds 1 to every slot from its bucket to the newest one.

**Why it is optimal:** The bounded query and the bump into the newest bucket both take constant time, so no method can improve their growth rate. The memory also cannot fall below $B$ counters in general. The queries for each single bucket reveal all $B$ counts. Two states with different counts therefore need different memory contents. If each count can be anything from 0 to $M$, there are $(M+1)^B$ states, so any exact method needs at least $B \log_2(M+1)$ bits.

The same argument applies to the exact version. Its answers reveal the full set of timestamps with their counts, so limited memory is only possible after we give up old events or fine detail.

**Complexity:** Here $B$ is `bucket_count`, $S$ is `parallelism`, and $W$ is the number of slots in the rolling variant (60 plus the allowed skew).

| Class | bump | query | Memory |
|---|---|---|---|
| `TallyService` | $O(\log n)$ in order, $O(n)$ worst for a late event | $O(\log n)$ | $O(n)$ |
| `BoundedTallyService` | $O(1)$ in the newest bucket, otherwise $O(\min(d, B))$ for a distance of $d$ buckets | $O(1)$ | $O(B)$ |
| `ConcurrentTallyService` | the same as the bounded version, on one copy | $O(S)$ | $O(S \cdot B)$, plus one small entry for each live writer thread |
| `CounterService` | $O(1)$ | $O(W)$, which is $O(1)$ because $W$ is fixed | $O(W)$, which is $O(1)$ |

**Variants:**

- **Limited memory and faster queries:** This is step 2 above. If late events are common and $B$ is large, use a Fenwick tree over the circular array. It takes $O(\log B)$ for a late event and for a query, but every query then loses the constant time.
- **Many writers at once:** This is step 3 above. Copies move forward at different speeds, so a quiet copy can still hold buckets that are too old for the whole service. The query finds the newest bucket over all copies and cuts the range there. Without that step, expired events would come back.
- **Rolling 60 minutes:** Keep an array of slots, and store two values in each slot: the minute it holds and the count. An event in minute $m$ goes to slot $m \bmod W$. If the slot holds an older minute, reset the count first. A query adds the slots whose minute is between $m - 59$ and $m$. That is a fixed number of steps, however many events arrive. Nothing needs a background cleanup, because the stored minute shows that a slot has expired.

**Follow-ups:**

1. **Thread safety and speed:**
   - One lock around the whole body of `bump` and `query` is the correct first version. It protects the totals and the newest bucket together, because a reader that sees only one of them updated gets a wrong count.
   - Input checks stay outside the lock, so the lock is held for less time.
   - `CounterService` reads its clock inside the lock. Suppose a query reads 1:59:59 outside the lock and then waits while another thread records an event at 2:00:00. The clock then seems to have moved back, and with no allowed skew the query fails with an error.
   - As the write rate grows, threads spend more of their time waiting for the single lock. A read-write lock helps little here, because most calls are writes.
   - `ConcurrentTallyService` splits the state, so writers on different copies do not wait for each other after their first write. A thread takes one shared lock on its first write, when it receives its copy. A query takes all the locks in index order and sees one consistent moment. The cost is that a query briefly stops all writers.
   - If slightly inconsistent reads are fine, lock the copies one at a time during a query. Each writer then waits for less time.
   - CPython with the global interpreter lock runs one thread of Python code at a time. The split shows the design, and its speed gain needs C++, Java or a free-threaded Python build. I did not measure a speed gain.
2. **Limiting memory:** Choose a bucket size from the accuracy and a bucket count from the retention period. One day at one-second accuracy needs 86,400 buckets. With 8-byte totals that is about 0.7 MB for one copy in C++. Python lists of integers use more.
3. **Faster queries:** Sorted timestamps give $O(\log n)$. Running totals over buckets give $O(1)$. For long periods, add coarser levels, such as minutes and hours, and answer a long range from the coarse level plus the two edges.
4. **Order of timestamps:** With ordered time, 60 slots are enough. The source example has a 1:15 event ahead of a 1:10 query, so a query must check that each slot's minute is not later than its own time. That check alone is not enough. An event at 2:03 reuses the slot of 1:03 in a ring of 60, and a query at 1:10 then misses the 1:03 events. I add one slot for each minute of allowed skew, so every allowed query still finds its data. A query beyond that limit raises an error, because its answer could be wrong.
5. **A timestamp far in the future:** The newest bucket jumps ahead, all real data expires, and later real events look too old. I would reject events that are more than a small margin ahead of the server clock, count the rejected events, and raise an alert. The code here does not do this, because its contract accepts any time.
6. **Many machines:** Each machine keeps its own bucket counts, and an aggregator adds them, because counts for the same bucket can be summed. Machines send each bucket's current count with a machine id and a bucket id. The aggregator keeps the larger of the old and new values for each machine and bucket. A count only grows, so a repeated or delayed message cannot lower it or count twice. A restarted machine needs a new id, because its counts start again at 0. Late buckets make recent results provisional, and the service should say how recent a result is final.

**Pitfalls:**

- Both ends count. The start needs `bisect_left` and the end needs `bisect_right`.
- A ring of running totals needs $B + 1$ slots. With $B$ slots, a query from the oldest bucket reads the wrong base value.
- When time jumps, the skipped slots must receive the current total. They would otherwise keep totals from an earlier cycle.
- In the rolling variant, check the stored minute before you add to a slot, and drop an event that is older than the slot's minute. A late event could otherwise erase newer data.
- A window of 60 minutes has minutes $m - 59$ to $m$. The range $m - 60$ to $m$ has 61 buckets.
- Do not choose a copy with `threading.get_ident() % S`. On my macOS run with Python 3.14, eight live threads all had an id divisible by 8, so they would all share one copy. The code assigns copies in turn.
- `x += 1` on shared state is a read, an add and a write. Do not rely on the interpreter lock to protect it.
- One entry per event breaks the $O(1)$ space limit of the rolling variant, even if old entries are removed quickly.

**How to say it in the interview:**

1. "Let me fix the time unit, the retention period, the rule for late events and the freshness of reads. Both ends of the range count."
2. "I start with sorted timestamps and two binary searches under one lock. It is exact, but memory grows with the number of events."
3. "To limit memory I use time buckets in a circular array. I store running totals, so a range query subtracts two slots and takes constant time."
4. "The lock covers the totals and the newest bucket together. If that lock becomes busy, I give writers separate copies and add them in the query."
5. "For the rolling 60 minutes, each slot stores its minute and its count. I reset a slot when a newer minute reuses it, and the query ignores slots outside its window."
6. "I will trace 1:01, 1:02 and 1:15, then query at 1:10 and 2:05. I will also test an event that is exactly at the edge of the window."

**Notes on the source:** The rolling example lists the 1:15 event before the query at 1:10, and it still expects 2. The example is consistent if a query ignores events later than its own time. The tests replay it in the listed order, and also in time order with exactly 60 slots. The source gives no count for the query at 2:05, so the value 1 is mine. The source also says that a stack is not allowed, and no version here uses one.
