# c059: Answer bank

The original questions were not reported. The key below belongs to the practice set in `question.md`. The concept sections prepare for whatever wording the real quiz uses.

## Practice key

| Item | Answer | Deciding reason |
|---|---|---|
| 1 | Fix B | It creates a new dict only when the argument is missing. |
| 2 | Only shuffle B | It has exactly $n!$ equally likely choice sequences, one per order. |
| 3 | A is $O(1)$, B is $O(\log n)$, C is $O(n)$ | B holds one stack path, and C holds a full copy. |
| 4 | B | The old row is stored after the delete. |
| 5 | C | The effect and the duplicate check commit together. |
| 6 | A | A global lock order makes a circular wait impossible. |
| 7 | D | Storage itself rejects the stale holder. |
| 8 | B | $R+W>N$ gives $R=3$, and $5-3=2$ replicas can be down. |

**Method for the quiz:** Name the property that the question tests before you read the options. Then find one counterexample for each option you reject. Mark a slow question and return to it, because the two coding problems need most of the time.

## 1. Python debugging

**One-breath answer:** I trace the failing input to the first broken invariant, then test every fix on that input and on nearby boundary cases, because a fix can repair one case and break another.

**Practice item:** Python evaluates a default argument once, when `def` runs. All calls without a book therefore share one dict.

- **Fix A fails:** An empty dict is falsy, so `book or {}` replaces an empty book that the caller passed. The caller's object is never updated.
- **Fix B passes:** `None` is the only value that triggers a new dict.
- **Fix C fails:** The shared default still collects entries across calls. It also returns a copy, which breaks the promise to return the caller's book.

**Math:** For a loop, state an invariant $P(k)$ and check three parts:

$$
P(0), \qquad P(k) \Rightarrow P(k+1), \qquad P(n) \Rightarrow \text{correct result}.
$$

An off-by-one bug usually breaks the first or the last part.

**Intuition:** A default value belongs to the function object, so it lives as long as the function does.

**Common bug families:**

| Bug | What happens | Correct fix |
|---|---|---|
| Removing from a list while looping over it | Removing every 2 from `[1, 2, 2, 3]` leaves `[1, 2, 3]` | Build a new list with a filter |
| `[lambda: i for i in range(3)]` | Every call returns 2 | Bind early with `lambda i=i: i` |
| `[[0] * 2] * 2` | Both rows are the same list | `[[0] * 2 for _ in range(2)]` |
| `is` used to compare values | It tests identity, so results vary | Use `==`, and keep `is` for `None` |
| `-7 // 2` | The result is -4, because floor division rounds down | Use `int(-7 / 2)` for small values, or adjust the sign |
| Assigning to an outer name in a function | `UnboundLocalError` on the earlier read | Use `nonlocal`, `global` or a return value |
| `while lo < hi` with `lo = mid` | The loop never ends when `hi = lo + 1` | Use `lo = mid + 1`, or round `mid` up |

**Next follow-up:** Which tests would you add for the practice function?

**Answer:** I would test two calls with no book, a call with an empty book, a call with a filled book and a call with no ticks. The empty-book test must check identity with `is`, because that check exposes fix A.

## 2. Fair shuffles

**One-breath answer:** Fisher-Yates is fair because step by step it picks uniformly from the items not yet placed, which gives exactly $n!$ equally likely choice sequences, one for each order.

**Math:** In shuffle B, step $i$ has $n-i$ choices. Any target order needs one specific choice at each step, so

$$
P(\pi) = \frac{1}{n}\cdot\frac{1}{n-1}\cdots\frac{1}{2} = \frac{1}{n!}.
$$

Shuffle A has $n^n$ equally likely sequences. A fair result needs each order to receive $n^n/n!$ of them, so $n!$ must divide $n^n$. For $n\ge 3$, the number $n-1$ divides $n!$ and shares no factor with $n$. It cannot divide $n^n$, so shuffle A is unfair.

**Exact check for three items:** A script listed every random outcome in Node 25.

| Method | 012 | 021 | 102 | 120 | 201 | 210 |
|---|---|---|---|---|---|---|
| A, swap with any index | 4/27 | 5/27 | 5/27 | 5/27 | 4/27 | 4/27 |
| B, swap with the remaining range | 1/6 | 1/6 | 1/6 | 1/6 | 1/6 | 1/6 |
| C, random comparator | 1/4 | 1/8 | 1/4 | 1/8 | 1/8 | 1/8 |
| Range too small by one | 0 | 0 | 0 | 1/2 | 1/2 | 0 |

The row for method C describes one engine, because the result depends on the sort algorithm. A comparator must give consistent answers, and a random one breaks that contract.

**Intuition:** Fisher-Yates draws names from a hat and never puts a name back. Shuffle A keeps moving items that were already placed.

**How to judge a variant quickly:**

- **Walking down:** `i` runs from `n - 1` to 1 and `j = Math.floor(Math.random() * (i + 1))`. This is fair.
- **Range too small:** `Math.random() * i` never lets an item stay in place. This is Sattolo's algorithm, which returns only single-cycle orders, so it is unfair as a shuffle.
- **Random pick and `splice`:** This is fair, but it can take $O(n^2)$ time.
- **Random key per item, then sort by key:** This is fair when the keys are independent and distinct. It takes $O(n\log n)$ time and $O(n)$ space.
- **`Math.round` in place of `Math.floor`:** This is unfair, because the end values get half the weight and the index can pass the end.

**Three items, every choice:** The walking-down loop starts from `012`. It draws `j2` from 0 to 2 at `i = 2`, and then `j1` from 0 to 1 at `i = 1`.

| `j2` | after the first swap | result when `j1 = 0` | result when `j1 = 1` |
|---|---|---|---|
| 0 | 210 | 120 | 210 |
| 1 | 021 | 201 | 021 |
| 2 | 012 | 102 | 012 |

The six equally likely sequences give six different orders, so each order has probability 1/6. The loop takes $O(n)$ time and $O(1)$ auxiliary space.

**Why trials are not a proof:** A count of random runs only estimates each probability. It can expose a large bias, but it cannot rule out a small one. The list of all choice sequences gives the exact values.

With $M$ runs, the standard error of one estimated frequency is

$$
\sqrt{\frac{p(1-p)}{M}}.
$$

At $p=1/6$ and $M=10{,}000$, it is about 0.0037.

**Next follow-up:** Does an equal chance for each item at each position prove fairness?

**Answer:** No. A random rotation puts each item in each position with probability $1/n$, but it reaches only $n$ of the $n!$ orders. Fairness is a statement about whole orders.

**Second follow-up:** Is Fisher-Yates with `Math.random()` perfectly fair in practice?

**Answer:** No. A generator with 128 bits of state can start at most $2^{128}$ different sequences. Since $34! < 2^{128} < 35!$, it cannot reach every order of 35 items. Use a cryptographic source with rejection sampling when the result must resist prediction.

## 3. Space complexity of finding a maximum

**One-breath answer:** A loop needs one variable, so it uses $O(1)$ extra space, while recursion pays for stack depth and copy-based methods pay for the copy.

**Math:** Auxiliary space is the peak amount of live memory beyond the input:

$$
S(n) = \max_t \big(\text{copies}(t) + \text{stack frames}(t)\big).
$$

Halving by index gives $S(n)=S(n/2)+O(1)=O(\log n)$, because only one path is live at a time. Its time is $T(n)=2T(n/2)+O(1)=O(n)$.

| Method | Time | Auxiliary space |
|---|---|---|
| Loop, or `reduce` | $O(n)$ | $O(1)$ |
| Recursion on the next index | $O(n)$ | $O(n)$ stack |
| Recursion on index halves | $O(n)$ | $O(\log n)$ stack |
| Recursion on `slice` halves | $O(n\log n)$ | $O(n)$, since live slices sum to $n/2+n/4+\cdots$ |
| Recursion on `a.slice(1)` | $O(n^2)$ | $O(n^2)$ when every slice is a live copy |
| `Math.max(...a)` | $O(n)$ | $O(n)$ for the argument list |
| Copy, then sort | $O(n\log n)$ | $O(n)$ |
| `a.sort()` in place | $O(n\log n)$ typical | Depends on the engine, and merge-based sorts can need $O(n)$ |

**Intuition:** Count what must be remembered at the worst moment. Total allocation over time is a different quantity.

**Next follow-up:** What breaks `Math.max(...a)` on a large array?

**Answer:** The arguments go on the call stack, so a large array throws a `RangeError`. In a Node 25 run, 100,000 elements worked and 200,000 failed. The limit depends on the engine and the stack size.

**Edge cases:** `Math.max()` returns `-Infinity`, and any `NaN` argument gives `NaN`. The loop returns `undefined` for an empty array. It skips a `NaN` in the middle, but a `NaN` in first place stays, because every comparison with it is false. A plain `sort()` compares strings, so `[10, 9, 1].sort()` gives `[1, 10, 9]`.

## 4. Caches

### Cache patterns and invalidation

**One-breath answer:** In cache-aside, the reader fills the cache on a miss and the writer updates the database and then deletes the key, with a time to live (TTL) that limits how long a mistake can last.

**Math:** With hit rate $h$, cache time $t_c$ and database time $t_d$, the mean read time is

$$
\bar t = t_c + (1-h)\,t_d.
$$

Going from $h=0.99$ to $h=0.98$ doubles the database load, because the miss rate goes from 1% to 2%.

**Intuition:** A cache is a second copy of the data, so every cache question is also a question about consistency.

| Pattern | Write path | Main risk |
|---|---|---|
| Cache-aside | Database first, then delete the key | A slow reader can store an old value |
| Write-through | Cache and database before success | Writes are slower |
| Write-back | Cache now, database later | A cache failure can lose writes |
| Write-around | Database only | The first read after a write misses, and an old key must still be removed |

**Next follow-up:** How do you close the race in practice question 4?

**Answer:** I give each value a version, and the writer replaces the plain delete with a short-lived marker that holds the new version. The cache then rejects a fill with an older version. A plain delete is not enough here, because it also removes the version that the fill must be compared with. A lease also works: the cache gives the missing reader a token, and a delete cancels that token. A TTL alone only limits how long the stale value lasts.

**Second follow-up:** Why delete the key and not update it?

**Answer:** Two writers can update the database in one order and the cache in the other order, and that leaves the older value. A delete is also idempotent, and it avoids computing values that nobody reads.

### Eviction

**One-breath answer:** LRU evicts the entry that was used longest ago, and LFU evicts the entry with the fewest uses.

**Math:** LRU gives $O(1)$ `get` and `put` with a hash map and a doubly linked list. A loop over $C+1$ keys with capacity $C$ gives LRU a hit rate of 0.

**Intuition:** LRU bets on recency, and LFU bets on popularity.

**Next follow-up:** When does LRU do badly?

**Answer:** One large scan pushes out all the hot keys. LFU or a segmented LRU resists this, but LFU needs decay so that old favorites can leave.

### Load failures

**One-breath answer:** A stampede is many misses on one hot key, penetration is repeated requests for keys that do not exist, and an avalanche is many keys expiring together.

**Math:** If a hot key gets $\lambda$ requests per second and a refill takes $d$ seconds, about $\lambda d$ requests reach the database. At 5,000 requests per second and 0.2 seconds, that is 1,000 requests.

**Intuition:** The cache hides load, and the database sees all of it at once when the cache stops helping.

**Next follow-up:** What is the fix for each?

**Answer:** Request coalescing lets one caller refill a hot key. A cached "not found" result with a short TTL, or a Bloom filter, stops penetration. Random jitter on the TTL spreads out expiry.

### CPU caches

**One-breath answer:** A CPU cache stores fixed-size lines, so nearby data is cheap to read, and two threads that write different variables on one line slow each other down.

**Math:**

$$
\text{AMAT} = t_{\text{hit}} + \text{miss rate}\times\text{miss penalty}, \qquad
\text{sets} = \frac{\text{capacity}}{\text{line size}\times\text{ways}}.
$$

A 32 KiB, 8-way cache with 64-byte lines has $32768/(64\cdot 8)=64$ sets.

**Intuition:** Memory arrives in lines, so the layout of the data decides the speed.

**Next follow-up:** What is false sharing, and how do you fix it?

**Answer:** Two cores write separate variables on the same line, and the coherence protocol moves the line back and forth. Padding or alignment puts each variable on its own line.

## 5. Message queues

### Delivery guarantees

**One-breath answer:** At-most-once can lose messages, at-least-once can repeat them, and an exactly-once effect usually comes from at-least-once delivery plus an idempotent consumer.

**Math:** An operation $f$ is idempotent when

$$
f(f(x)) = f(x).
$$

Setting a balance to 50 is idempotent, and adding 50 is not.

**Intuition:** After a lost acknowledgment, the broker cannot tell whether the work happened. It must either risk a loss or risk a repeat.

**Next follow-up:** Why do the message id and the payment need the same transaction?

**Answer:** A crash between two separate commits leaves one without the other. That either loses the payment or repeats it. If the effect is outside the database, pass an idempotency key to the outside service.

### Ordering

**One-breath answer:** Partitioned logs keep order inside a partition, so I use the entity id as the key and accept that there is no global order.

**Math:** With $p$ partitions, at most $p$ consumers in one group do useful work at a time. A hash rule such as $\text{hash}(k) \bmod p$ sends some keys to new partitions when $p$ changes.

**Intuition:** Order requires one line of waiting, and parallel work requires several lines.

**Next follow-up:** Can order break inside one partition?

**Answer:** Yes. A consumer can hand messages to a thread pool, or it can move a failed message to a retry queue while later ones continue. Per-key workers or a pause on that key keeps the order.

### Load and backlog

**One-breath answer:** A queue absorbs a burst, but it cannot fix a consumer rate that stays below the arrival rate.

**Math:** Little's law links the mean number in the system, the arrival rate and the mean time in the system. For a single server with random arrivals (M/M/1), the time grows sharply near full load:

$$
L = \lambda W, \qquad \rho = \frac{\lambda}{\mu}, \qquad W = \frac{1}{\mu-\lambda}.
$$

A backlog $B$ drains in $B/(c\mu-\lambda)$ seconds with $c$ consumers. A backlog of 60,000 with 10 consumers at 50 per second and 300 arrivals per second drains in 300 seconds.

**Intuition:** Only the spare capacity drains the backlog.

**Next follow-up:** What do you do when the backlog keeps growing?

**Answer:** I add consumers up to the partition limit, batch the work, and slow or shed producers. I also alert on the age of the oldest message, because it shows the delay that users feel.

### Reliability tools

**One-breath answer:** A visibility timeout returns unfinished messages to the queue, a dead-letter queue sets aside messages that keep failing, and an outbox keeps the database and the queue in step.

**Math:** With exponential backoff, retry $k$ waits a random time in $[0, \min(M, b\,2^k)]$, where $b$ is the base and $M$ is the cap.

**Intuition:** One bad message must not block the good ones behind it.

**Next follow-up:** Which problem does the outbox solve?

**Answer:** A service cannot commit to its database and publish to a broker in one atomic step. It writes the event to an outbox table inside the database transaction, and a relay publishes it later. The relay can repeat an event, so the consumer must still remove duplicates.

**Queue or log:** A work queue removes a message after acknowledgment, and each message goes to one worker. A log keeps messages for a set time, so several groups can read and replay them.

## 6. Locks

### Mutual exclusion and races

**One-breath answer:** A lock lets one thread at a time into a critical section, and it must cover the whole read-modify-write on the shared state.

**Math:** Two threads each add 1 to $x=0$. If both read 0 before either writes, the result is 1. With $m$ threads doing one unprotected increment each, the final value can be anything from 1 to $m$.

**Intuition:** A lock protects an invariant, and every access to that data must use the same lock.

**Next follow-up:** Does the CPython global interpreter lock make `x += 1` safe?

**Answer:** No. The statement has separate load, add and store steps, and a switch between them can lose an update. The language does not promise that it is atomic, so I use a `Lock`.

### Deadlock

**One-breath answer:** Deadlock needs four conditions at once: mutual exclusion, hold and wait, no preemption and circular wait. Breaking any one of them prevents it.

**Math:** Give every lock a rank and take locks in increasing rank. A cycle would require

$$
r_1 < r_2 < \cdots < r_k < r_1,
$$

and that is impossible.

**Intuition:** If everyone climbs the same ladder, nobody waits for someone below them.

**Next follow-up:** What if the order cannot be known in advance?

**Answer:** I use `try_lock` with a timeout, release everything on failure and retry after a random delay. Databases often detect a cycle in the wait-for graph and abort one transaction. The random delay avoids livelock, where threads keep retrying and make no progress.

### Choosing a lock

**One-breath answer:** I start with a mutex, use a spinlock only for very short waits on another core, and use a read-write lock when reads are long and much more common than writes.

**Math:** Amdahl's law limits the speedup on $c$ cores when a fraction $s$ of the work is serial:

$$
\text{speedup} \le \frac{1}{s + (1-s)/c} < \frac{1}{s}.
$$

With $s=0.1$, no number of cores gives a tenfold speedup.

**Intuition:** A spinlock spends CPU time to avoid a context switch, so it pays off only when the wait is shorter than the switch.

**Next follow-up:** Why must a condition variable wait inside a `while` loop?

**Answer:** The thread can wake without a signal, or another thread can take the item first. The loop checks the condition again while it holds the lock.

### Optimistic control

**One-breath answer:** Optimistic control reads a version, does the work and commits only if the version is unchanged, while a pessimistic lock blocks others first.

**Math:** If each attempt conflicts independently with probability $q$, the expected number of attempts is $1/(1-q)$. At $q=0.5$ it is 2, and at $q=0.9$ it is 10.

**Intuition:** Optimism is cheap when conflicts are rare and wasteful when they are common.

**Next follow-up:** What is the ABA problem?

**Answer:** A value changes from A to B and back to A, so compare-and-swap succeeds although the state changed. A version counter next to the value exposes the change.

### Distributed locks

**One-breath answer:** A lease lock expires, so a paused client can believe that it still holds the lock, and the storage must check a fencing token.

**Math:** Storage remembers the largest token $T$ it has seen and accepts a write with token $t$ only if $t \ge T$. In the practice case, the second client writes with token 34, and the late write with token 33 is rejected.

**Intuition:** The client cannot know that it was paused, so the final check belongs to the storage.

**Next follow-up:** Does the token help if the late write arrives before the second client writes anything?

**Answer:** Storage has not seen the new token yet, so it accepts the old write. That is safe if the second client reads its state through the same storage after that write. If it may have read earlier, register the new token with storage before that read.

## 7. Replication control

### What it means

**One-breath answer:** Replication control, also called replica control, is the set of rules that keeps copies of the same data consistent, and the strictest goal is that all copies behave like one copy.

**Math:** The formal target for transactions is one-copy serializability. The result on the replicas must equal some serial execution on a single copy.

**Intuition:** Concurrency control orders transactions that touch the same item. Replica control makes the many copies of that item look like one.

**Next follow-up:** What are the main protocol families?

**Answer:** Primary copy sends all writes through one node. Multi-leader accepts writes in several places and must resolve conflicts. Quorum voting accepts an operation after enough replicas agree. Each family can propagate changes before the commit (eager) or after it (lazy).

### Quorums

**One-breath answer:** With $N$ replicas, I choose $R+W>N$ so that reads meet the latest completed write, and $2W>N$ so that two writes always meet.

**Math:** The smallest possible overlap is

$$
|Q_R \cap Q_W| \ge R + W - N.
$$

For $N=5$ and $W=3$, the minimum is $R=3$. If each replica is up independently with probability $p$, availability is

$$
A(k) = \sum_{i=k}^{N} \binom{N}{i} p^i (1-p)^{N-i}.
$$

At $p=0.99$ and $N=5$, a quorum of 3 is available with probability 0.99999. A write that needs all 5 replicas is available with probability only 0.951.

**Intuition:** Two groups that together exceed the total must share a member, and that member carries the news.

**Next follow-up:** Does $R+W>N$ guarantee linearizable reads?

**Answer:** No, it does not do so alone. During a write, one reader can see the new value and a later reader can still see the old one. Sloppy quorums and clock-based conflict rules can also break the guarantee. The ABD protocol fixes the first problem by writing the newest value back to a quorum before the read returns.

**Read one, write all:** This choice sets $R=1$ and $W=N$. Reads are fast, but one failed replica blocks every write. The "available copies" version writes only to live replicas, and it can diverge during a network partition.

### Synchronous and asynchronous replication

**One-breath answer:** Synchronous replication waits for a replica before it confirms, so it protects confirmed writes, while asynchronous replication confirms sooner and can lose the newest writes in a failover.

**Math:** If the primary waits for $k$ of its followers, the commit time is about

$$
t_{\text{local}} + \text{the } k\text{-th smallest follower round trip}
$$

when the local write comes first. With asynchronous replication, the possible loss is roughly the lag times the write rate. A lag of 2 seconds at 500 writes per second puts about 1,000 writes at risk.

**Intuition:** You wait now, or you risk a gap later.

**Next follow-up:** A user saves a change and then does not see it. What do you do?

**Answer:** The read reached a lagging replica. I send that user's reads to the primary for a short time, or I pass the log position of the write and read only from a replica that has reached it. This gives read-your-writes consistency.

### Failover, consensus and partitions

**One-breath answer:** Automatic failover needs a majority to choose one leader per term, and old leaders must be fenced so that two leaders cannot both commit.

**Math:** Tolerating $f$ crashed nodes takes $2f+1$ nodes with majority consensus, and tolerating $f$ Byzantine nodes takes $3f+1$ in the classic setting. Going from 3 to 4 nodes still tolerates only one crash.

**Intuition:** Two majorities always share a node, so two leaders cannot both win the same term.

**Next follow-up:** State the CAP theorem carefully.

**Answer:** During a network partition, a system cannot give both linearizability and a response from every working node. Without a partition it can offer both, and the remaining trade is latency against consistency.

**Kubernetes meaning:** A ReplicaSet keeps a set number of identical pods running, and it replaced the older ReplicationController. It controls the number of processes and does nothing for the consistency of their data.

## 8. Four failure stories

**One-breath answer:** For each systems item, I first say what can fail and what consistency the caller needs, and then I pick a fix whose assumptions I can name.

**Math:** A claim of safety has the form "if the assumptions hold, then the bad state is unreachable":

$$
A_1 \land A_2 \land \cdots \land A_k \Rightarrow \neg\,\text{bad}.
$$

An option that drops one of the $A_i$ without saying so is usually the wrong choice.

**Intuition:** A fix is only as strong as the weakest thing it takes for granted.

| Story | What goes wrong | One mitigation | What the mitigation assumes |
|---|---|---|---|
| Stale cache read | A slow reader stores the old row after the writer deleted the key | Version each value and reject older fills | Versions only increase, and the cache checks them atomically |
| Duplicate delivery | The consumer commits and crashes before it acknowledges | Store the message id with the effect in one transaction | The id stays the same on redelivery, and the effect lives in that database |
| Deadlock | Two transfers lock the same two accounts in opposite order | Lock accounts in increasing id order | Every code path follows the order, and the ids are known before locking |
| Lagging replica | A user saves a change and reads the old value from a follower | Read only from a replica that has reached the write's log position | The client keeps that position, and positions are comparable across replicas |

**Next follow-up:** What does the last mitigation cost when every follower is behind?

**Answer:** The read must wait, go to the primary or fail. Waiting adds latency, and going to the primary adds load there.

## Rapid-fire

1. **When is a Python default argument evaluated?** It is evaluated once, when the function is defined.
2. **How many index sequences does Fisher-Yates have for four items?** It has $4!=24$.
3. **Why is the swap-with-any-index shuffle unfair for three items?** It has 27 sequences, and 6 does not divide 27.
4. **Is that shuffle fair for two items?** Yes, because its four sequences split evenly over two orders.
5. **Why is a random comparator unsound?** The sort needs consistent answers, and the resulting bias depends on the engine.
6. **What extra space does `Math.max(...a)` use?** It uses $O(n)$ for the arguments.
7. **What extra space does recursion on halves use?** It uses $O(\log n)$ with indexes and $O(n)$ with slices.
8. **Does "in place" mean $O(1)$ space?** No. A sort can write into its input and still use a work array or a deep stack.
9. **Which structures give an $O(1)$ LRU cache?** They are a hash map and a doubly linked list.
10. **How does write-back differ from write-through?** Write-back updates the database later, so it is faster and can lose data.
11. **How do you stop a cache avalanche?** Add random jitter to the TTL values.
12. **How many keys move when consistent hashing grows from $n$ to $n+1$ nodes?** About $1/(n+1)$ of them move on average.
13. **What does acknowledging before processing give you?** It gives at-most-once delivery.
14. **What limits parallelism in a consumer group?** The number of partitions limits it.
15. **What is a dead-letter queue for?** It holds messages that keep failing, so that others can continue.
16. **What happens if the visibility timeout is shorter than the work?** A second consumer receives the same message.
17. **What are the four deadlock conditions?** They are mutual exclusion, hold and wait, no preemption and circular wait.
18. **How does a mutex differ from a binary semaphore?** A mutex has an owner that must release it, and any thread can signal a semaphore.
19. **Does a reentrant lock prevent deadlock between two threads?** No. It only lets the same thread lock again.
20. **What is writer starvation?** A steady flow of readers keeps a writer waiting under a read-preferring lock.
21. **What does strict two-phase locking add to two-phase locking?** It holds write locks until commit or abort, which prevents cascading aborts.
22. **What read quorum do $N=3$ and $W=2$ need?** They need $R=2$.
23. **How many crashes can a five-node majority cluster survive?** It can survive two.
24. **What is split brain?** Two nodes both act as leader and accept conflicting writes.
25. **What do monotonic reads promise?** A client never sees an older state after it has seen a newer one.
26. **Is replication a backup?** No. A bad delete is copied to every replica.
27. **Do many random runs prove that a shuffle is uniform?** No. They only estimate the probabilities.
28. **What is the first thing to find when debugging a fragment?** Find the first point where an invariant breaks on the failing input.
29. **What should you state before answering a systems item?** State what can fail and what consistency the caller needs.

## Two concepts in one line each

- **Safety and liveness:** Safety says that nothing bad happens, and liveness says that something good eventually happens. Most lock and replica questions test one of the two.
- **Assumptions first:** Before choosing a systems answer, ask what can fail, whether clocks can be trusted, and whether a pause can last longer than a timeout.
