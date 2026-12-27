# u015: Counter whose entries expire after a time window, solution

**Clarifying questions:**

- When exactly does a copy expire? The statement says that it is live while its age is strictly less than `window`.
- Do timestamps arrive in order across all three methods? This decides whether old data can be thrown away for good.
- Does the caller pass the time, or does the object read a clock? The phone screen passes it, and the onsite report does not say.
- Is the window fixed for the life of the object? One running count per element answers only one window length.
- How many puts per second should I expect, and how many different elements? This decides between one record per put and one record per second.
- Will several threads call the object?

**Brute force:** Keep every `(timestamp, element)` pair in a list and scan the list for each query. A put costs $O(1)$. A query costs $O(n)$ for $n$ puts so far, and memory is $O(n)$ and never shrinks. With $10^5$ calls split evenly, the scans read about $1.25 \cdot 10^9$ pairs. The tests use this version as their reference.

**Optimal approach:** All copies have the same lifetime, and time only moves forward. Copies therefore expire in the order in which they were added, so a queue holds them in expiry order. The base class `Counter` keeps two structures.

1. A deque holds `(timestamp, element)` for every live copy, with the oldest on the left.
2. A hash map holds the number of live copies for each element.

Every call first moves the time to `timestamp`. It pops from the left while `timestamp - oldest >= window`, lowers the count of each popped element, and deletes the map entry when it reaches zero. After that step, the deque and the map describe exactly the live copies. `put` appends one pair and raises one count. `getCount` reads the map, and `getTotalCount` returns the length of the deque.

I expire inside `put` as well as inside the queries. Without that, memory grows for as long as nobody asks a question.

**Why it is optimal:** Each call must do at least constant work, and the deque version does expected amortized constant work. No method can improve on that by more than a constant factor.

The memory argument shows what any exact counter must remember. Suppose the last call was at second $T$ and no more puts arrive. For one element, compare the answers at seconds $t + W - 1$ and $t + W$, where $W$ is the window and $T - W < t < T$. They differ by exactly the number of copies added at second $t$. The answer at $T + W - 1$ gives the copies added at second $T$. The future answers therefore reveal every live per-second count of every element, so two different sets of per-second counts need two different states. The deque stores more than this, because it keeps equal pairs separately. `HighRateCounter` stores each per-second count once, so it keeps no such repeats. The argument assumes that the timestamp and call limits leave room for those queries.

**Complexity:** Let $L$ be the number of live copies. Let $P$ be the number of different live `(second, element)` pairs, so $P \le L$.

| Class | `put` | Queries | Memory |
|---|---|---|---|
| `Counter` | expected amortized $O(1)$ | expected amortized $O(1)$ | $O(L)$ |
| `HighRateCounter` | expected amortized $O(1)$ | expected amortized $O(1)$ | $O(P)$ |
| `ConcurrentCounter` with $s$ shards | expected amortized $O(1)$ plus lock waiting | $O(s)$ plus amortized expiry | $O(s + \text{sum of } P \text{ over the shards})$ |

One call can expire many entries, but each entry is added once and removed once. That is why the bound is amortized.

**Variants:**

- **Very high input rate:** `HighRateCounter` keeps one bucket per active second, and each bucket maps an element to its copies in that second. All copies in one second expire together, so nothing is lost. The class also keeps a running count per element and a running total. When a bucket expires, its counts are subtracted from both. The `copies` argument lets a caller send one batched update for many equal puts.
- **Clock and threads:** `ConcurrentCounter` splits the data into shards. Each shard has its own lock, its own buckets and its own latest second. Each thread writes to one shard, and a read adds up all the shards. The clock is a constructor argument, so a test can move time by hand.

**Follow-ups:**

1. **About one million inputs per second:** One record per put is too expensive. With a 300-second window, one million puts per second leave 300 million live copies. At 16 bytes for each record, that is about 4.8 GB before any overhead. With per-second buckets, memory depends on how many different elements appear in each second. For example, 10,000 active elements give at most 3 million pairs over the window. The result stays exact because the timestamps are whole seconds. If the elements are almost all different, buckets save little, and I would partition by element or accept an approximate sketch.
2. **The cheapest possible put:** The put should touch as little shared state as possible. In my version, a put updates the bucket, the element count and the total. A faster version lets a put update only the map of the current second. That map is merged into the running counts when the second changes, and a query adds the current map to the running counts. A caller can also gather puts in a local map and send one batch every few milliseconds. The batch makes reads slightly stale, and a crash loses the unsent part.
3. **Production changes:** I would cover five points.
   - **Clock:** Use a monotonic clock inside one process, because system time can jump. Across machines, use the event time and agree on how late an event may be.
   - **Memory limits:** The number of different elements is under the control of the callers. Set a limit, and decide whether to reject new elements or group them as "other".
   - **Idle periods:** Expiry runs only when a call arrives, so an idle object keeps old data. A timer that calls the expiry step once per second fixes this.
   - **Restart and scale:** Partition by element so that one worker owns each element. Keep a total per worker, and add the totals for `getTotalCount`. After a restart, reload a snapshot and replay the log of recent puts.
   - **Monitoring:** Export the number of live pairs, the expiry time per call, the lock waiting time and the number of rejected calls.
4. **Many threads:** The simple answer is one lock around every method. The clock read must be inside the lock. Otherwise a thread could read second 5, wait, and append its copy behind a bucket for second 6. The older copy would then expire too late. One lock limits the write rate, so the next step is one shard per writer thread. A sharded read takes the locks one after another, so it is not a snapshot of one instant. Even without writers, the second can change between two shards, and the sum then mixes two seconds. If the caller needs a snapshot, the read must hold all the locks together. Standard CPython runs one thread at a time because of the global interpreter lock, so I would expect the gain in Java, C++ or a free-threaded Python build. I have not measured it.
5. **The slowest single call:** One query after a quiet period can expire everything at once. `Counter` then pops $L$ entries, and `HighRateCounter` removes $P$ pairs. A timer spreads that work over time. Popping only a few entries per call is not enough by itself, because the counts would still include expired copies.

**Pitfalls:**

- Expiring only when the age is greater than `window` keeps a copy one second too long. The test needs `>=`.
- Leaving zero counts in the map leaks memory, because the map then holds every element ever seen.
- Reading `counts[element]` on a `defaultdict` creates an entry for an unknown element. Use `get` with a default of 0.
- A ring array with one slot per second suits a 300-second window. It is a poor fit here, because the window can be $10^9$ seconds.
- Expiring only the queried element makes `getTotalCount` wrong, because other elements also have expired copies.
- The class name `Counter` hides `collections.Counter` in Python. Do not import both under the same name.
- Moving the time forward before the element is checked lets a rejected call change the state.

**How to say it in the interview:**

1. "A copy is live while its age is strictly less than the window, and timestamps never go back. I will confirm both before I write code."
2. "Scanning all history is correct but slow. Since every copy has the same lifetime, copies leave in the order they came, so a queue gives me the expiry order."
3. "I keep a queue of live copies and a map of counts. Every method first drops what has expired, and then the answer is one lookup."
4. Write the class with one shared expiry step. Trace Example 2, where both copies of "x" leave at second 3.
5. State the cost: expected amortized constant time per call, and memory equal to the live copies.
6. "For a million puts per second, I group by second and element, which stays exact. For many threads, I start with one lock and then give each writer its own shard."

**Check on the source:** Both source examples agree with the stated rule, and the code reproduces them.
