# b003: LRU cache with expiry, LFU and other extensions (solution)

**Clarifying questions:**

1. Does an update through `put` count as a use? Here it does, and so does a successful `get`.
2. Can the capacity be 0? Here such a cache stores nothing.
3. Can a stored value be `-1`? If it can, the return value cannot separate a hit from a miss, and I would return `None` or raise for a miss.
4. May I use a library ordered map, or do you want the linked list written by hand?
5. Will more than one thread call the cache?
6. For expiry, does each entry have its own lifetime, and does a read extend it?

**Brute force:** Keep a plain list of pairs in recency order. Each call scans the list for the key, moves the pair to the end, and drops the front pair when the list is too long. Each call takes $O(n)$ time for $n$ stored pairs, and the space is $O(n)$. With 3000 pairs and $2 \cdot 10^5$ calls, that is up to about $6 \cdot 10^8$ steps. The tests use this version as the reference model.

**Optimal approach:** The cache has to answer two questions fast. The first is "where is this key?", and a hash map answers it. The second is "which key was used longest ago?", and a list in recency order answers it. The key insight is to let the map point directly at the list node. Then no call has to search the list.

- The list is doubly linked, so a node knows both neighbors and can be taken out in a fixed number of pointer writes. A singly linked list would need a search for the previous node.
- The front holds the least recent key, and the back holds the most recent key.
- Two dummy nodes sit at the ends. Each real node then has two neighbors, and the code has no special case for an empty list.
- Each node stores its key as well as its value. When the front node is removed, the key tells us which map entry to delete.

The invariant is that the map and the list hold the same keys, and the list is sorted by last use. `get` moves one node to the back. `put` on an existing key changes the value and moves the node. `put` on a new key first removes the front node if the cache is full, and then appends the new node.

```text
map: 2 -> *, 1 -> *            (capacity 2, after get(1))
[head] <-> [2] <-> [1] <-> [tail]
            ^ least recent
put(3, 3): unlink node 2, delete map[2], append node 3
[head] <-> [1] <-> [3] <-> [tail]
```

**Why it is optimal:** Any call needs at least a constant amount of work, so $O(1)$ time cannot be improved except in the constant. The space is also the best possible up to a constant factor. A cache of $n$ pairs must be able to return any of the $n$ values, so it stores $n$ values. It must also remember the order, because two different orders lead to different removals later. There are $n!$ orders, so the order alone needs $\log_2 n! = \Theta(n \log n)$ bits. The $2n$ pointers of $\Theta(\log n)$ bits each match that.

**Complexity:**

| Structure | get | put | Space |
|---|---|---|---|
| `LRUCache` | $O(1)$ average | $O(1)$ average | $O(n)$ |
| `TTLCache` | $O(1)$ average | $O(\log C)$ amortized, average | $O(C)$ |
| `UniformTTLCache` | $O(1)$ amortized, average | $O(1)$ amortized, average | $O(n)$ |
| `LFUCache` | $O(1)$ average | $O(1)$ average | $O(n)$ |
| `IndexedDeque` | $O(1)$ worst case for `at` | $O(1)$ amortized push and pop | $O(n)$ |

Here $n$ is the number of stored items, which is at most the capacity $C$ for a cache. `TTLCache` is stated with $C$, because its heap can hold old records after the entries are gone. For example, 1000 entries that all expire and are then read leave 1000 old records and no entry. "Average" refers to the hash map, which can be slower when many keys collide. The ordered walk takes $O(n)$ time.

**Variants:**

1. **Expiry for each entry (`TTLCache`):** `get` checks the expiry time of its own node and removes the node if it is dead. This lazy check is the part to write first. It is not enough alone, because a dead entry that nobody reads still takes a slot. A min-heap ordered by expiry time fixes that. When a new key arrives and the cache is full, `put` first removes the dead entries from the top of the heap. It evicts by recency only if the cache is still full. An update leaves an old heap record behind, so a record counts only when its node is still in the cache with the same expiry time. A write rebuilds the heap when old records are the majority, so the heap never holds more than $2C + 16$ records between calls.
2. **One lifetime (`UniformTTLCache`):** With one lifetime, the entry that was written first also expires first. A second linked list in write order therefore replaces the heap, and its front is always the next entry to expire. Each write adds one entry and each entry is removed at most once, so the clean-up is $O(1)$ amortized.
3. **LFU (`LFUCache`):** Keep one recency list for each use count, and remember the lowest count. A use moves the node from list $c$ to the back of list $c + 1$. The victim is the front of the list for the lowest count. The lowest count is easy to maintain. If the lowest list $c$ becomes empty after a use, the moved node now has count $c + 1$ and every other key already had at least that, so the new lowest count is $c + 1$. A new key has count 1, so the lowest count becomes 1. In Python, one `OrderedDict` for each count is a shorter way to write the same structure.
4. **Four-ended list (`IndexedDeque`):** A linked list gives fast ends but no fast index, so I use a ring buffer. Item $i$ sits in slot $(\text{start} + i) \bmod m$ of an array of size $m$. The array doubles when it is full and halves when it is one quarter full. Those two thresholds are far apart, so the copying cost spreads over many calls.
5. **One lock (`LockedLRUCache`):** Each call holds one mutex. `get` needs it too, because it moves a node.
6. **Stripes (`StripedLRUCache`):** The hash of the key picks one of several independent locked caches.

A short library version of the base problem looks like this. It gave the same answers as `solution.py` in a random comparison. Offer it only after you have asked, because an interviewer who wants to see pointer work will not count it.

```python
from collections import OrderedDict

class ShortLRU:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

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

If the round is in C++, the same design is a `std::list` of pairs plus an `unordered_map` from key to list iterator. `splice` moves a node to the other end in $O(1)$ time, and the iterators stay valid.

**Follow-ups:**

1. **Expiry and capacity:** "I store an expiry time in each node and check it inside `get`. That is lazy expiry, and it gives correct answers for reads. It does not free the slot of a dead key that nobody reads. So before I evict a live key, I remove dead ones from a min-heap ordered by expiry time. If all entries share one lifetime, a second list in write order does the same job in $O(1)$." Mention two production details. A background sweep or time buckets can replace the heap when approximate expiry is fine. A small random addition to each lifetime stops many keys from expiring in the same second.
2. **LFU:** "I group the nodes by use count, with one recency list per count, and I track the lowest count. Each use moves a node up by exactly one, so the lowest count never needs a search." Then name the weakness of plain LFU. A key that was popular last week keeps a high count and blocks new keys. Halving all the counts from time to time reduces this problem, but each halving takes $O(n)$ time.
3. **Four-ended list with an index:** "I use a ring buffer in a resizable array. Pushes and pops change the start or the size, and the index is one addition and one modulo." State that the pushes are amortized. If a single slow push is not acceptable, copy a few items on each call while both arrays exist.
4. **Ordered walk:** "I follow the `next` pointers from the head dummy to the tail dummy." This takes $O(n)$ time and does not change the order. Return a copy, or forbid changes during the walk, because a `get` in the middle moves the node that the walk stands on.
5. **High miss rate:** "I measure before I change anything." First sort the misses into three groups: first-time keys, keys that were evicted too early, and keys that expired or were deleted. Then match the fix to the group.
   - **First-time keys:** Prefetch or warm the cache.
   - **Early eviction:** Add capacity, store smaller values, or change the policy. A loop over one more key than the capacity gives LRU a hit ratio of 0. A one-time scan pushes out the hot keys as well.
   - **Expired keys:** Use a longer lifetime, or refresh a hot key shortly before it expires.
   - **Admission control:** TinyLFU keeps a small approximate count for each key. It lets a new key in only when the key looks more popular than the victim.
   - **Second tier:** A larger and slower cache behind the first one catches part of the misses.
   - **Key design:** Two requests for the same data can use different keys, for example because the parameters have a different order. A normalized key fixes that.

   To compare policies, replay a real request log through each one, as `hit_ratio` does. In the scan test of this folder, with capacity 3 and 254 requests, LRU gets 4 hits and LFU gets 102. That log was built to hurt LRU, so it shows the effect and says nothing about real traffic.
6. **Many threads:** "One lock around both calls is correct, and I start there. A read-write lock does not help, because `get` changes the order." The work under the lock is $O(1)$, but the waiting time is not fixed, since it grows with the number of waiting threads. There are three common ways to cut the waiting.
   - **Stripes:** Split the keys over shards that each have a lock. The cost is that the order is LRU only inside a shard, and one very hot key still sends all its traffic to one lock.
   - **Fewer list moves:** Record reads in a small buffer and apply them in batches under the lock. Another choice is to skip the move when the node was moved a moment ago. The order becomes approximate.
   - **CLOCK:** Replace the list with a ring of entries that each have a "used" bit. A read only sets the bit, so it needs no list lock. The evicting thread sweeps the ring and clears bits.

   A lock-free exact LRU list is hard, because one move changes several pointers and a compare-and-swap changes one word. Also mention that many threads can miss the same key at once. Let one of them load the value while the others wait for it.

**Pitfalls:**

- Forgetting to store the key in the node makes it hard to delete the map entry of the victim.
- Evicting before checking whether the key exists removes a pair during a plain update.
- Testing `if not value` treats a stored 0 as a miss. Test for a missing node.
- Updating a value without moving the node leaves the recency order wrong.
- With expiry, relying on the lazy check alone lets a dead entry push out a live one.
- With expiry, `now <= expires_at` and `now < expires_at` differ at one instant. State the rule and test that instant.
- With a wall clock, a time correction can revive or kill entries. A monotonic clock avoids that.
- With LFU, resetting the lowest count to 1 before the eviction picks the wrong list.
- With the ring buffer, a negative index silently reads another slot unless it is checked.
- In Python, a plain `dict` keeps insertion order, but repeatedly removing its first key can be slow, because `next(iter(d))` skips over deleted slots. `OrderedDict` does not have this problem.

**How to say it in the interview:**

1. "I will confirm the rules first. Both `get` and `put` count as a use, a miss returns -1, and the capacity is at least 1."
2. "A list in recency order is correct but takes $O(n)$ per call, because I have to search it."
3. "I remove the search with a hash map from key to list node. The list is doubly linked, so I can unlink a node in constant time. Two dummy nodes remove the edge cases."
4. "My invariant is that the map and the list hold the same keys, and the list runs from least to most recent." Write `unlink` and `append` first, and then write `get` and `put` on top of them.
5. "I will trace capacity 2 with one eviction." Draw the list after `get(1)` and after `put(3, 3)`, and point at the deleted map entry.
6. "Each call does a fixed number of map and pointer steps, so it is $O(1)$ on average with $O(n)$ space. For expiry I would add a time to each node, and for LFU I would keep one list per count."

**Notes on the source and the tests:** The source example is consistent with the code. The base class also agreed with the earlier version of this answer on 300,000 random calls. The tests compare each cache with a slow model. The two thread tests check for races, and passing them does not prove that no race exists.
