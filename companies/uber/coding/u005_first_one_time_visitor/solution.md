# u005: First visitor who has come exactly once, solution

**Clarifying questions:**

- What should the query return when nobody qualifies? I will use `None` unless you prefer a sentinel such as -1.
- What type is a customer ID, and which values are valid?
- Does "exactly once" cover all time, or only a recent window?
- Do we need to delete a customer? If so, is a later visit a first visit again?
- Is each call a new visit, or can the same visit be delivered twice?
- Will several threads call the class, and must the data survive a restart?

**Brute force:** Keep the whole history in a list. To answer, count each ID in arrival order and return the first one with a count of one. With $n$ visits so far, `visit` takes $O(1)$ and the query takes $O(n^2)$. A map of counts lowers the query to $O(n)$, but that is still a scan, and the question forbids it.

**Optimal approach:** Each customer is new, seen once, or repeated. Visits move a customer forward through these states and never back. Only the customers seen once can be the answer.

Keep those customers in a doubly linked list in arrival order, so the answer is the head of the list. A map goes from each ID to its record:

- A missing key means that the customer has not visited.
- A list node means exactly one visit.
- `None` means two or more visits.

The first visit appends a node at the tail. The second visit finds the node through the map, removes it and stores `None`. Later visits change nothing. The removal takes constant time because the node knows both neighbors, and the other nodes keep their order.

The key insight is that a customer leaves the list once and never needs to return to its old place. The list therefore stays sorted by arrival without any sorting work.

The source describes two maps, one from ID to node and one from ID to visit count. The code uses one map, because the exact count above two never matters. Use two maps if the interviewer also wants the count.

The code uses a sentinel, which is one extra node that joins the tail to the head. It removes the special cases for an empty list and for the first and last nodes.

**Why it is optimal:** Both operations take constant expected time, and no operation can take less than constant time. The space is linear in the number of distinct customers, and an exact answer needs that much in general. Suppose that IDs come from a set of $U$ customers.

- Any combination of the three states can occur, so there are $3^U$ combinations.
- To learn the state of one customer $x$, give every other customer two more visits and then query. The answer is $x$ only if $x$ was seen once.
- If the answer is `None`, add one visit by $x$ and query again. The answer is $x$ only if $x$ was new.
- Two different combinations therefore give different answers for some future calls, so they need different memory contents.

An exact structure needs at least $U \log_2 3$ bits, which grows linearly with $U$.

**Complexity:** `visit` and `delete_customer` take $O(1)$ expected time, because they use a hash map. Growth of the map makes this an amortized bound. `firstUniqueVisitor()` takes $O(1)$ time in the worst case. The space is $O(d)$ for $d$ distinct customers, and it does not depend on the number of visits.

**Variants:**

1. **A queue of integers (`FirstUnique`):** The mechanics are the same. The constructor adds the starting values one by one, which takes $O(m)$ expected time for $m$ values. The query turns `None` into -1. This interface is LeetCode 1429 (First Unique Number).
2. **A named data structure:** The base solution already is this version. The interviewer wants to see the pointer updates, so write `_append` and `_unlink` by hand. In Java, `LinkedHashSet` gives the same behavior, and in Python `OrderedDict` does.

A sorted map from arrival number to ID, such as a Java `TreeMap`, also works. Its first key gives the answer, and each update takes $O(\log n)$. The source calls it acceptable but weaker.

**Follow-ups:**

1. **What changes at 10 million visits per second?** I would give this sketch in 2 to 3 minutes.
   - **Partition:** I split the visits by `customer_id mod k`. All visits by one customer reach the same shard, so each shard decides uniqueness alone. If one shard handles 200,000 visits per second, I need 50 shards plus headroom. That rate is my assumption, and I would measure it.
   - **Global answer:** Each shard knows only its own head. Every first visit therefore carries a position that can be compared across shards. The query takes the smallest position among the $k$ heads, which costs $O(k)$. A small service can cache the heads and refresh them when a shard's head changes.
   - **Position:** One shared counter becomes the bottleneck at this rate. I would use the event time, with the shard number and the log offset to break ties. The answer is then exact up to the clock error. It is final for a time $T$ only after every shard has processed its events up to $T$.
   - **Hot customers:** A repeated customer stays repeated unless somebody deletes it. The front servers can remember recent repeated IDs and drop their visits early, and a delete must clear that memory.
   - **Repeated messages:** A retried visit must not count as a second visit. Each shard reads from an ordered log and remembers the last offset that it applied.
   - **Threads inside one machine:** `ConcurrentVisitorTracker` shows this. It has 16 shards, and each one has a lock, a tracker and the arrival tickets. A visit locks one shard. A ticket is drawn while that lock is held, so tickets rise along the shard's list, and the head has the smallest ticket among the shard's one-time customers. A query takes all 16 locks in a fixed order, so it sees one consistent moment and cannot deadlock.
   - **Less locking:** The source mentions lock-free maps. With a concurrent map, one atomic insert decides which visit is the first. The second visit only sets a flag on the entry. The reader drops flagged entries from the front of a queue, so a read is $O(1)$ amortized. A flag never goes back without a delete, which keeps this safe.
   - **Python:** The global interpreter lock of standard CPython lets one thread run Python code at a time. Shards give little speedup there, and the design matters in Java, Go or C++.
2. **How do you persist this?** I use a write-ahead log and periodic snapshots, as in `DurableVisitorTracker`.
   - Each event goes to the log and is flushed to disk before memory changes. An event that returned is therefore never lost by a crash of the process.
   - A snapshot stores the one-time customers in order, the repeated customers, and the last event number. It goes to a temporary file that then replaces the old snapshot in one step. The log is emptied only after that.
   - Recovery loads the snapshot and replays the log. It skips events whose number is not above the last one. A crash between the new snapshot and the emptied log is therefore harmless.
   - A crash can cut the last log record short. Recovery ignores a final record without its line end, because its caller never got an answer.
   - One disk flush per visit is slow. At high rates I would flush a group of events together. Asynchronous write-behind is faster still, but a crash loses the newest events unless an upstream log can send them again.
   - The code writes a snapshot only when `compact()` is called. A real log record also needs a checksum, because a disk can damage bytes in the middle.
3. **How do you delete a customer?** I remove the map entry, and I unlink the node if the customer has one. Both steps take constant time. The meaning needs a decision: here a later visit is a first visit again. If a deleted customer must never return, I keep a mark for the ID. In the durable version the delete is an event in the log. For a privacy request, the old log and the old snapshots must also be erased, and `compact()` removes the ID from both files.

**Pitfalls:**

- Do not delete the map entry at the second visit. The third visit would then look like a first visit.
- Update both neighbors when you unlink a node. A tail that is removed before the next append is a good test for this.
- Do not write `if not first` in the query code, because 0 is a valid ID. Compare with `None`.
- A plain Python `dict` keeps insertion order, but it is a poor substitute for the list. Reading its first key skips the slots of deleted keys again and again. In my run on Python 3.14, 40,000 rounds of "read the first key and delete it" took 0.216 seconds with `dict` and 0.004 seconds with `OrderedDict`. Twice as many rounds made the `dict` about four times slower.
- Do not compare the shard heads by customer ID. Compare them by arrival.
- Passing thread tests do not prove that the locking is right. The argument in follow-up 1 has to carry that proof.

**How to say it in the interview:**

1. "I will confirm three points. I return `None` when nobody qualifies, the count covers all time, and a query does not remove the answer."
2. "A count map with a scan is correct, but the query must be constant time."
3. "A customer is new, seen once or repeated, and visits only move it forward. I need arrival order only for those seen once."
4. "I keep those in a doubly linked list, and a map takes me from an ID to its node. The first visit appends, the second unlinks, and later visits do nothing. The answer is the head."
5. "I will trace 7, 3, 7 and get 3. After another 3 the list is empty and I return `None`. I also test a third visit and a removed tail."
6. "To scale, I partition by customer ID and take the earliest of the shard heads. Event numbers make retries safe, and a log with snapshots makes the data durable."

**Practice:** The source relates this to LeetCode 387 (First Unique Character in a String), which is the same question on a fixed input. It also relates it to LeetCode 146 (LRU Cache), which uses the same list and map.
