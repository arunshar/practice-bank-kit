# c041: Solution

**Clarifying questions:**

- Does an overwrite count as a use? Yes, for both recency and frequency.
- How does the LFU cache break a tie? The key whose latest use is oldest leaves.
- Can the new key be the victim? No. The victim is chosen first.
- What does the eviction function receive, and what does it return? It receives all stored entries and returns one key.
- What should happen when that function returns a bad key? The call raises an error, and the cache stays as it was.
- Is capacity 0 legal? Yes, and it stores nothing.

**Brute force:** Keep a list of records with the key, value, use count and last use time. Each call scans the list, so `get` and `put` take $O(n)$ time for $n$ stored keys. The test file uses this model to check the real code.

**Optimal approach:** Every cache does the same work except for one decision, which is who leaves. So the shared class `Cache` owns the dictionary, the capacity, the clock and the full flow of `get` and `put`. A subclass fills in three hooks:

- `_attach(node)` adds a node that has just been used.
- `_detach(node)` removes a node.
- `_pick_victim()` names the node that must leave.

A use is an attach of the updated node followed by a detach of the old one. An insert into a full cache picks the victim, attaches the new node and then detaches the victim. The table shows how small each part becomes.

| Class | Ordering it keeps | Victim |
|---|---|---|
| `LRUCache` | one doubly linked list in order of latest use | first node |
| `LFUCache` | one such list for each use count, plus the lowest count | first node of the lowest list |
| `CustomCache` | inherits the LRU list and overrides one method | the key that the function returns |
| `ScoredCache` | a heap of scores | the smallest live record |

The dictionary finds a node in constant time, and the doubly linked list removes it in constant time because the node knows both neighbors. A sentinel node removes the special cases for an empty list and for the two ends.

The LFU cache needs the lowest use count without a search. Two facts keep it correct:

1. A new key has count 1, and no count is lower. So every insert sets the lowest count to 1.
2. A use moves one key from count $c$ to $c + 1$. If $c$ was the lowest count and its list is now empty, the lowest count is $c + 1$, because the moved key is there.

An eviction never needs its own rule, because the insert that caused it has already set the lowest count to 1.

In example 2, A has 2 uses and B has 1 when C arrives, so B leaves. After `get("C")`, A and C are both in the list for count 2. A was added to that list first, so A leaves when D arrives.

**Why it is optimal:** Each call in parts 1 and 2 does a fixed number of dictionary and link operations, which is $O(1)$ on average. No method can take less than constant time. The space is $O(n)$, and a cache that can return $n$ unrelated values must store all of them.

For part 3, take the rule "smallest value leaves" and a function that receives only the plain entries. If the function skips one entry, that entry could hold a smaller value, and then the answer would be wrong. So this function needs $\Omega(n)$ reads for one call, and building the tuple for it adds no more than that.

For the score variant, suppose scores can only be compared. Insert $n$ keys with distinct scores, then insert $n$ more keys that all score infinity. The first $n$ keys leave in sorted order, so these $2n$ calls sort $n$ numbers. Comparison sorting needs $\Omega(n \log n)$ steps, so $O(\log n)$ per call is the best possible bound in this model.

**Complexity:** Here $n$ is the number of stored keys.

| Class | `get` | `put` | Space |
|---|---|---|---|
| `LRUCache` | $O(1)$ average | $O(1)$ average | $O(n)$ |
| `LFUCache` | $O(1)$ average | $O(1)$ average | $O(n)$ |
| `CustomCache` | $O(1)$ average | $O(n)$ plus the function when a key leaves, else $O(1)$ | $O(n)$ |
| `ScoredCache` | $O(\log n)$ amortized | $O(\log n)$ amortized | $O(n)$ |

The scored cache also pays for one call of `score` on each use.

**Variants:**

1. **Score per key:** `ScoredCache` pushes a record `(score, last_used_at, node)` on each use. The old record of that key stays in the heap and is now stale. A record is live only if the dictionary still points to its node, so `_pick_victim` drops stale records from the top. Without a limit, a long run of hits would grow the heap forever. So the heap is rebuilt when it holds more than twice as many records as there are keys. At least $n$ stale records exist by then, so the $O(n)$ rebuild costs $O(1)$ per use on average.

The score form gives up some power. It cannot express a rule that compares entries with each other, or a score that changes as time passes. It does express LRU with `last_used_at` and LFU with `use_count`.

**Follow-ups:**

1. **Composition:** One cache class that takes a policy object is a good production design. The policy has the same three hooks, so it can be tested alone and swapped at run time. Subclasses are shorter to write in an interview, and each cache has a fixed type. Here `CustomCache` extends `LRUCache` to reuse its list, although a custom cache is not truly a kind of LRU cache. With a policy object, that awkward relation goes away. I would start with the hooks and say that moving them into a policy object is a small change.
2. **Threads:** A `get` changes the order, so it is a write, and a reader lock alone does not protect it. The simple answer is one mutex around each public call. If that lock is too busy, split the keys by hash into shards, each with its own lock and capacity. Eviction then follows the rule only inside a shard. The user function would run while the lock is held, so it must be fast and must not call the cache.
3. **Expiry:** Store an expiry time in each entry. A `get` treats an expired entry as a miss and removes it. Expired keys that nobody asks for still take space, so also keep a heap of expiry times and clear the expired entries before evicting a live one. Use a monotonic clock and pass it in, so that tests can control it.
4. **Old favorites:** Let the counts fade. One way halves all counts after a fixed number of calls, which costs $O(n)$ each time but little per call when the interval is at least $n$. Another way adds the score of the last victim to the score of each new or used key. Old keys then fall behind without any rebuild. The second way fits `ScoredCache` only if the score function can read that running value.
5. **Sizes:** Track the total size, and evict in a loop until the new entry fits. Reject an entry that is larger than the whole limit before evicting anything. An overwrite can now evict too, because the new value may be larger. Choosing the best set to keep becomes a knapsack problem, so real systems use a score such as uses divided by size.
6. **C++:** Use a `std::list` of entries and a `std::unordered_map` from key to list iterator. `splice` moves a node to the back without allocating, and the iterators stay valid. For the custom rule, a template parameter lets the compiler inline the call, while `std::function` allows a choice at run time. For very low latency, I would allocate all nodes in one array and link them by index.

**Pitfalls:**

- **Missing key test:** `if value:` treats 0 and an empty string as a miss. Compare the node with `None`.
- **LFU order:** If the new key joins before the victim is chosen, the new key has the lowest count and can evict itself.
- **LFU tie:** Each count needs its own recency order. A plain set of keys per count loses the tie rule.
- **Overwrite in a full cache:** Check for an existing key before checking the capacity, or an overwrite will evict a key.
- **Capacity 0:** Without its own check, the code asks for a victim from an empty list.
- **User code in the middle of a change:** The function can raise or return a bad key. Call it before any change. This solution attaches the new node before it detaches the old one, so an error leaves the cache whole.
- **Heap ties:** Put the unique clock value before the node in each record. Otherwise Python tries to compare two nodes and fails.

**How to say it in the interview:**

1. "All three caches share the lookup, the capacity check and the use tracking. Only the choice of victim differs, so I will write that shared flow once and leave three small hooks."
2. "First I will settle the rules. An overwrite counts as a use, LFU ties go to the older use, and the victim is chosen before the new key joins."
3. "For LRU, a dictionary finds the node and a doubly linked list keeps the order of use. Both calls are constant time on average."
4. "For LFU, I reuse the same list class, with one list per use count. The lowest count goes to 1 on an insert and up by one when its list empties, so I never search for it."
5. "For the custom rule, the function gets read-only entries and returns a key. I override one method, and I check the returned key. This costs linear time per eviction, and a score per key brings it down to logarithmic time."
6. "I will test capacity 0 and 1, an overwrite in a full cache, an LFU tie and a rule that raises. I will also check the custom cache with an LRU rule against the real LRU cache."
