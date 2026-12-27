# x004: Cache with a total weight limit, solution

**Clarifying questions:**

- Which entry leaves when the total is too large? Version A says the heaviest one, and version B lets me choose.
- May the entry I just wrote leave at once? With heaviest first, I assume yes.
- What happens when one item is heavier than the whole capacity? I ignore the call.
- If that key already has an older value, does the old value stay? I keep it, and I say that this can serve old data.
- How do I break ties between equal weights? I need a fixed rule, so I use the time of the write.
- Can a value be `-1` or null? If yes, a miss needs a separate signal.
- Do several threads use the cache?

Below, $n$ is the number of stored entries and $C$ is the capacity.

**Brute force:** Keep a dict from key to value and weight. When the total is too large, scan all entries for the heaviest one. A `get` takes $O(1)$ expected time and a `put` takes $O(n)$ time. With $10^5$ operations and up to $10^5$ entries, this can reach about $10^{10}$ steps.

**Optimal approach:** Use three pieces of state.

1. A dict maps each key to `(value, weight, version)`. It is the only source of truth.
2. A running total holds the sum of the stored weights, so nobody has to add them up again.
3. A max-heap orders the entries by weight. Python has a min-heap, so the code stores `-weight`.

An update is the hard part, because the heap still holds an item with the old weight. Finding that item inside a heap takes $O(n)$ time. The key insight is that we can leave it there. Each write gets a new version number, and the version goes into both the dict and the heap item. When an item reaches the top, we compare its version with the dict. If they differ, the item is stale and we throw it away. This is called lazy deletion.

A `put` then does the following:

1. Refuse an invalid weight, and ignore a weight above $C$.
2. If the key exists, subtract its old weight from the total.
3. Store the new record, add the new weight, and push a heap item.
4. While the total is above $C$, pop items until a live one appears, and remove that entry.
5. If the heap has more than $2n + 16$ items, rebuild it from the live ones.

Here is Example 1.

| Step | Total before eviction | Heap, heaviest first | Removed |
|---|---|---|---|
| `put(A, 1, 6)` | 6 | A 6 | nothing |
| `put(B, 2, 5)` | 11 | A 6, B 5 | A |

**One eviction is enough in version A:** Before a `put` the total is at most $C$. The call adds at most the new weight $w$, so the excess over $C$ is at most $w$. The new entry is in the cache, so the heaviest entry weighs at least $w$. Removing it brings the total back to $C$ or less. The loop therefore runs at most once per `put`. I keep the loop because it follows the statement and also works if the capacity can shrink.

**Why it is optimal:** The argument covers methods that decide with two-way branches, such as comparisons of weights, and do a constant number of branches per step.

Take $n$ different weights between $M$ and $1.5M$ for a large $M$, and set $C$ to their sum. Put them all, and then put one filler of weight 1. The heaviest entry leaves. Next, put two fillers of about half the weight that just left. The total passes $C$ by 1 again, so the next heaviest entry leaves. Each filler weighs less than $M$, so a filler never leaves before a real entry. After $O(n)$ calls, all $n$ entries have left in sorted order.

The cache has thus sorted $n$ numbers. There are $n!$ possible orders, so some input needs at least $\log_2(n!) = \Omega(n \log n)$ branches. This gives $\Omega(\log n)$ per operation on average. The test `test_entries_leave_in_falling_weight_order` runs this construction. The bound does not cover methods that use the bits of the integer weights, such as bucket structures.

**Complexity:**

| Class | `get` | `put` | Space |
|---|---|---|---|
| `WeightedCache` | $O(1)$ expected | $O(\log n)$ amortized | $O(n)$ |
| `WeightedLRUCache` | $O(1)$ expected | $O(1)$ expected, amortized | $O(n)$ |
| `ScoredWeightedCache` | $O(\log n)$ amortized | $O(\log n)$ amortized | $O(n)$ |

Here $n$ stands for the largest number of entries stored so far, because a Python dict does not shrink right after deletions. Every heap item is pushed once and removed at most once, which gives the amortized cost. A rebuild costs time linear in the heap size. It happens only when more than half of the heap is stale, so the discarded items pay for it. A single `put` can still take $O(n)$ time when a rebuild happens, or $O(n \log n)$ time when it pops many stale items.

**Variants:**

1. **LRU by weight (version B):** I would choose LRU as the default for the onsite version. Recent use often predicts the next use, and each step is cheap. The code uses `OrderedDict`, which is a hash map plus a doubly linked list. A use moves the key to the back, and evictions take keys from the front. The total changes by the new weight minus the old weight on an update. One `put` can evict many small entries. Each evicted entry was inserted by an earlier `put`, so the total number of evictions is at most the number of puts. The written key sits at the back and fits alone, so it always stays. In Java, `LinkedHashMap` in access order does the same job, but its `removeEldestEntry` hook removes at most one entry per insertion. A weight limit therefore needs its own loop.
2. **Text input:** `run_commands` splits each line into words and checks them. It returns the output as a string, so a test needs no standard input. A stored value of `-1` prints the same line as a miss, and the format cannot show the difference.
3. **LFU with weights:** `ScoredWeightedCache` orders entries by a score and then by the last use. With `fewest_uses` it is LFU under a weight limit. With `fewest_uses_per_weight` it keeps the entries that serve the most hits per unit of weight. A `get` changes the use count, so it pushes a new heap item, and the same lazy deletion applies. This class evicts before it inserts. Otherwise a new entry with one use would often be its own victim. Plain LFU can reach $O(1)$ with one list per use count, but a `put` that evicts several entries must then find the next non-empty count.
4. **The other tie rule:** The sign of the version decides which entry leaves among equal weights. The rule matters more than it seems. Suppose every weight is 1 and the cache is full. If the newest write leaves first, each new key is thrown away at once and the content never changes. If the oldest write leaves first, the cache acts as a first-in, first-out queue.
5. **Several threads:** One lock around both calls is correct. The LRU `get` needs the lock too, because it changes the order. A reader-writer lock does not help LRU for the same reason.

**Follow-ups:**

1. **Lazy cleanup:** Without cleanup, a program that updates one key a million times leaves a million heap items. The rebuild keeps the heap at $2n + 16$ items or fewer after each call that writes to it. The alternative is an indexed heap, which stores the position of each key and changes an item in place. It has no stale items and a true $O(\log n)$ worst case, but it needs more code. `heapq` does not support it. In Java, a `TreeSet` ordered by weight and version also removes the old item directly.
2. **Capacity:** Add `set_capacity(new_limit)`, which stores the limit and runs the same eviction loop. Now many entries can leave in one call, so the loop is needed. If that pause is too long under a lock, evict a few entries per call and accept that the total is above the new limit for a short time.
3. **Scale:** Split the keys by hash into shards, and give each shard its own lock and its own part of the limit. On several machines, use consistent hashing so that a new machine moves only a part of the keys. Three things change. First, the evicted entry is the heaviest one in its shard, and it may not be the heaviest one overall. Second, an item can fit the total limit but not its shard's part. Such items need fewer, larger shards or a separate store. Third, one hot key can overload one shard, so replicate it or add a small local cache in front.
4. **Policy:** Heaviest first frees space with few evictions, and it keeps many small entries. This can give a good hit rate per request when popularity does not depend on size. It has two weaknesses. It ignores use, so a popular large entry leaves while small unused entries can stay for a very long time. A new entry can also be refused in effect, because it leaves at once. I would measure the hit rate and the bytes served on a recorded trace before I choose. Uses per unit of weight is a fair middle ground, and it needs some aging so that old popular entries can leave.
5. **Oversized update:** Keeping the old value follows the suggested rule to ignore the call. The danger is that readers then see outdated data. If the cache sits in front of a database, I would remove the old entry, so that the next read goes to the database. The change is small: on an oversized `put`, delete the record and subtract its weight. I would ask the interviewer which one they want. Returning a boolean from `put` also tells the caller what happened.
6. **Expiry:** Store an expiry time in the record. On `get`, treat an expired entry as a miss and remove it. For space, keep a second heap ordered by expiry time, and remove expired entries before evicting live ones. Use a monotonic clock, and pass it in so that tests can control it.
7. **Testing:** Compare every step with a simple list-based cache on random operations, and use few keys and a small capacity so that updates and evictions happen often. Check after each call that the total equals the sum of the weights and stays within the limit. Add fixed tests for the exact limit, ties, an oversized update and a growing update.

**Pitfalls:**

- An update that forgets to subtract the old weight makes the total drift upward, and the cache then evicts too much.
- An evicted key may come back. Comparing only the weight of a heap item with the dict is not enough, because an old item can have the same weight. The version removes the doubt.
- A heap item `(-weight, key)` compares keys on a tie. Python raises `TypeError` for keys such as `1` and `"one"`. A unique version before the key prevents this.
- `if self.get(key) == -1` is a wrong test for a missing key, because `-1` can be a stored value.
- A check with `>=` in place of `>` evicts from a cache that is exactly full.
- The sample solution in the source is correct for its examples, but its heap has no cleanup. Its stale items can grow with the number of updates.

**How to say it in the interview:**

1. "I will confirm the rules first. The total must stay within the capacity, the heaviest entry leaves first, and an item above the capacity is ignored. Is that right?"
2. "A dict and a scan for the heaviest entry work, but each put costs linear time. I want the heaviest entry quickly, so I add a max-heap."
3. "An update leaves an old item in the heap. I give each write a version, and I skip an item when its version does not match the dict."
4. "I subtract the old weight, add the new weight, and evict while the total is above the capacity. The new entry can be the one that leaves, so let me show that case with weights 5 and 6."
5. "A get is constant time and a put is logarithmic, amortized. I rebuild the heap when stale items outnumber live ones, so memory stays linear."
6. "If I may choose the policy, I would start with LRU, because heaviest first ignores how often an entry is used. For scale, I would split the keys into shards with one lock each."
