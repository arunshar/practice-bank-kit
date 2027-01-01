# l003: solution

**Clarifying questions:**

- Does an update through `put` count as a use? The source says yes.
- Can -1 be a real value? If so, I want a separate way to test membership.
- For expiry, is the TTL per entry or global, and does a read renew it?
- Is an entry dead at the exact deadline, or just after it?
- May an expired entry push out a live one, or must it leave first?
- For thread safety, do we need one exact global eviction order, or is an approximate order acceptable?
- In the AI round, may the assistant suggest the design, or only write the code?

**Brute force:** Keep a list of pairs ordered from oldest to newest. Each `get` or `put` scans the list for the key and moves the pair to the end. With capacity $C$, each call costs $O(C)$ time, and the space is $O(C)$. The tests use this version as the reference.

**Optimal approach:** The cache must answer two questions quickly. It must find a key, and it must know which key is oldest.

- A hash map from key to node answers the first question.
- A doubly linked list in recency order answers the second question, because the oldest node sits at one end.

The key insight is that the map stores the node itself. The code therefore reaches the middle of the list without a scan. Each node knows both neighbours, so removing it changes only two links. A use removes the node and links it again at the newest end. An eviction removes the node at the oldest end and deletes its key from the map. The node must store its key for that last step.

The code uses one sentinel node that closes the list into a ring. No link is ever empty, so there are no special cases for an empty list or for the ends.

**Why it is optimal:** Any call must do at least constant work, so $O(1)$ average time cannot be improved beyond constant factors. The space is also tight up to constants. Any of the $C$ held keys may be requested next, so the cache must keep all $C$ pairs.

**Complexity:** Let $C$ be the capacity.

| Class | `get` | `put` | Space |
|---|---|---|---|
| `LRUCache`, `CountingLRUCache` | $O(1)$ average | $O(1)$ average | $O(C)$ |
| `TTLCache` | $O(1)$ average | $O(\log C)$ amortized | $O(C)$ |
| `PartitionedLRUCache` with $P$ parts | $O(1)$ average plus lock wait | $O(1)$ average plus lock wait | $O(C)$ |

The averages come from the hash map. `TTLCache.put` misses the $O(1)$ target in the question, because the heap of deadlines costs $O(\log C)$ amortized time. Say this trade-off aloud. Follow-up 6 shows how to get back to $O(1)$ amortized time when every entry has the same TTL. `keys_by_recency()` takes $O(C)$ time, and it exists for tests and debugging.

**Variants:**

- **Part 2, TTL:** Each node stores a deadline. A `get` checks the deadline of its own key and drops the node when the time has come. That check alone is not enough, because an expired entry that nobody reads could still hold a slot while a live entry is evicted. A min-heap of deadlines solves this. Each `put` first pops every deadline that has passed and drops those entries.
- **Stale heap entries:** A key that is rewritten or evicted leaves an old record in the heap. Each write gets a new ticket number, and a popped record counts only when its ticket matches the node. When the heap grows past $2C$ records, the code rebuilds it from the live nodes. A rebuild costs $O(C)$ and leaves at most $C$ records, so more than $C$ pushes happen before the next one. The amortized cost per `put` is $O(1)$ for rebuilds and $O(\log C)$ for heap work.
- **Part 3, counters (a guess):** The subclass adds one to hits or misses in `get` and one to evictions in the eviction step. It tests the key and not the returned value, because -1 can be a stored value.
- **Part 4, thread safety:** One lock surrounds every public call. The wrapper takes any of the caches, so the TTL cache becomes safe without new cache code. The wrapper passes on only `get`, `put`, `len` and `in`, so you would add a locked `stats` method to read the counts of a shared `CountingLRUCache`. The clock is read inside the lock, so deadlines are judged in the same order as the calls.
- **Partitioned cache:** Each part is a small LRU cache with its own lock, and `hash(key) % parts` picks the part. Two keys in different parts never wait for each other.
- **AI-assisted round:** State the invariant first, then ask for one small piece at a time. A useful prompt is: "Write a class with a dict from key to node and a circular doubly linked list with one sentinel. Eviction must unlink the node and delete its key from the dict." Then check each change for the reported mistakes, which are map entries left after eviction, undefined variables and code that disagrees with earlier code. One candidate finished two of four parts and got negative feedback on progress. Another candidate passed the round.
- **What the AI round may reward:** One reply came from a person who says they work at the company, and it is not confirmed. In that account, your prompts should show your own thinking, and you should steer the choice of data structure. A large amount of tested code in a short time counts in your favor, and so does asking the assistant to review the code. The reply also advises a less advanced model for this round.
- **Pace:** The source suggests that you can write the basic cache from scratch in under ten minutes.

**Follow-ups:**

1. **Safe concurrent calls:** Start with one lock around each call. It is correct because no thread sees a half-finished change to the map or the list. Its cost is that all calls run one at a time, so throughput is at most one divided by the time spent under the lock. Compound actions such as "get, then put if absent" still need a method that holds the lock for the whole action.
2. **Shared read lock:** A plain read-write lock does not work with exact LRU, because `get` moves a node. Two readers could then corrupt the links. One fix is to record reads in a small buffer and apply the moves later under the write lock. Readers then share the map, and the recency order becomes slightly late. Lock-free designs with compare-and-swap exist, but a two-link update is hard to make atomic, so I would mention them and not write one in an interview.
3. **Number of parts:** Let $X$ be the target calls per second, $s$ the seconds spent under a lock, and $u$ the highest busy fraction I accept per lock. With even traffic, $P \ge X s / u$. For example, $X = 10^7$, $s = 2 \times 10^{-7}$ and $u = 0.25$ give $P \ge 8$. These numbers only illustrate the formula, and I would measure $s$. More parts make each part smaller, so a busy part can evict a key while another part has free or older entries. One very hot key still uses one lock, and more parts do not help it.
4. **Library version:** Python's `OrderedDict` gives the same behavior. `move_to_end` marks a use, and `popitem(last=False)` evicts the oldest key. In Java, a `LinkedHashMap` in access order with `removeEldestEntry` does the same. Expect the interviewer to ask for the version from scratch next.

   ```python
   from collections import OrderedDict

   class LibraryLRU:
       def __init__(self, capacity):
           self.capacity, self.data = capacity, OrderedDict()

       def get(self, key):
           if key not in self.data:
               return -1
           self.data.move_to_end(key)
           return self.data[key]

       def put(self, key, value):
           self.data[key] = value
           self.data.move_to_end(key)
           if len(self.data) > self.capacity:
               self.data.popitem(last=False)
   ```

5. **Expired entries that nobody reads:** The code clears them on the next `put` or size check. An idle cache would keep them, so a background thread can wake at the earliest deadline and clear them under the lock. It should drop a limited batch each time, so that it does not hold the lock for long.
6. **One TTL for all entries:** Deadlines then follow write order. A second linked list in write order replaces the heap, and its oldest end holds the next entry to expire. Each `put` then takes $O(1)$ amortized time.
7. **Many threads miss on one key:** Keep a map from key to a pending result. The first thread registers the pending result and loads the value outside the cache lock. The other threads find the pending result and wait for it. If the load fails, the entry is removed and the waiters receive the error.
8. **Many servers:** Spread keys over cache servers with consistent hashing, so that adding a server moves only a small share of the keys. Each server runs its own LRU. The harder question is stale data, and the usual tools are a TTL plus a delete message when the source value changes.

**Pitfalls:**

- Eviction must remove the node from the list and the key from the map. If the map entry stays, `get` returns a removed key and the size keeps growing.
- `put` on an existing key must not evict anything, even when the cache is full.
- A miss test such as `if not value` fails for a stored 0. Test whether the node exists.
- The expiry comparison needs one clear rule at the exact deadline. This code treats the deadline itself as expired.
- A wall clock can jump backwards. `time.monotonic` does not.
- An old deadline must not remove a key that was written again later. The ticket check prevents this.
- Python's global interpreter lock does not make `get` safe, because a thread can be paused between two link updates. In the standard build it also limits the speed gain from many parts, since only one thread runs Python code at a time. The gain is larger in Java or C++.

**How to say it in the interview:**

1. "I need fast lookup and a fast way to find the oldest key. I will use a hash map to nodes and a doubly linked list in recency order."
2. "Every use moves one node to the newest end. Eviction takes the node at the oldest end and deletes its key from the map too."
3. "Both calls take constant time on average, and the space grows with the capacity. Let me trace the capacity 2 example by hand."
4. "For expiry, I will confirm the rules first. I assume a TTL per entry, no renewal on read, and that expired entries leave before live ones. A heap of deadlines gives me that order."
5. "For threads, I start with one lock, because a read also changes the order. That is correct, and its limit is one call at a time."
6. "If we need more throughput, I split the keys into parts with one lock each. We give up the exact global eviction order, and I would choose the number of parts from the measured time under the lock."
