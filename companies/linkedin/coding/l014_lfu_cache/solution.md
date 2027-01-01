# l014: LFU cache, solution

The source expects two hash maps, one from key to node and one from use count to a doubly linked list, plus a cursor for the lowest count. This solution follows that plan.

**Clarifying questions:**

- How are ties broken when several keys share the lowest count? I assume that the least recently used one leaves.
- Does `put` on an existing key count as a use? I assume that it does.
- Does a key keep its count after eviction? I assume that it starts again at 1.
- Can the capacity be zero, and can -1 be a real value?
- Will several threads share the cache?

**Brute force:** Keep one hash map from key to value, use count and last use time. `get` and updates take $O(1)$. An eviction scans all $n$ keys for the smallest pair (count, last use), so it takes $O(n)$. A balanced tree or a heap ordered on the same pair lowers this to $O(\log n)$, but every `get` then costs $O(\log n)$ as well.

**Optimal approach:** Group the keys by use count. Each group is called a bucket, and it is a doubly linked list.

1. The map `nodes` leads from a key to its list node, which holds the value and the count.
2. The map `buckets` leads from a count to the list of nodes with that count.
3. The number `min_count` names the lowest bucket that is in use.

A use of a key unlinks its node from bucket $c$ and appends it to the end of bucket $c + 1$. An eviction removes the front node of bucket `min_count`. Two facts make this correct without any search.

- **Order inside a bucket:** A node enters a bucket at the moment of its latest use. Appending at the end therefore keeps each bucket sorted by last use, and the front node wins the tie.
- **The cursor moves by one or resets to one:** Suppose a use empties the lowest bucket $m$. The moved key now has count $m + 1$, and every other key already had a count of at least $m + 1$. The new minimum is exactly $m + 1$. An insertion creates a key with count 1, which no key can go below, so the minimum becomes 1. An eviction may leave the cursor pointing at an empty bucket, but the insertion that follows sets it to 1 at once.

Example 1 shows both moves of the cursor. I say each line of this trace aloud while I code, because interviewers grade how clearly I explain the cursor.

| Call | Buckets afterwards, oldest use first | `min_count` | Reason |
|---|---|---|---|
| `put(1, 1)` | 1: [1] | 1 | An insertion sets it to 1. |
| `put(2, 2)` | 1: [1, 2] | 1 | An insertion sets it to 1. |
| `get(1)` | 1: [2], 2: [1] | 1 | Bucket 1 still holds key 2. |
| `put(3, 3)` | 1: [3], 2: [1] | 1 | Key 2 leaves, and the insertion sets it to 1. |
| `get(2)` | unchanged | 1 | A miss changes nothing. |
| `get(3)` | 2: [1, 3] | 2 | The use empties bucket 1, so the cursor rises by one. |
| `get(4)` | unchanged | 2 | A miss changes nothing. |
| `put(4, 4)` | 1: [4], 2: [3] | 1 | Key 1 is the oldest in bucket 2 and leaves. The insertion sets the cursor to 1. |

**Why it is optimal:** Every call must do at least constant work, so $O(1)$ average time cannot be improved beyond constant factors. For space, a later `get` may ask for any of the $n$ stored keys, so the cache has to keep all $n$ pairs. The solution uses $O(n)$ space, because empty buckets are deleted and there are never more buckets than keys.

**Complexity:**

| Operation | Time | Note |
|---|---|---|
| `get`, `put` | $O(1)$ on average | Hash maps give an average bound. Many colliding keys can make a lookup $O(n)$. |
| `delete` | $O(1)$ on average | It needs no search for the new minimum. |
| `resize` | $O(D \log D + e)$ | $D$ is the number of distinct counts and $e$ is the number of evicted keys. |
| Space | $O(n)$ | $n$ is the number of stored keys, and it is at most the capacity. |

**Variants:** The source reports none. A shorter version is useful when this is the second problem and time is tight, and the target is less than 20 minutes for the whole class. `OrderedDict` is a hash map with a doubly linked list inside, so it can serve as a bucket. In Java, `LinkedHashSet<Integer>` plays the same part. Ask the interviewer whether library structures are allowed.

```python
from collections import OrderedDict, defaultdict

class ShortLFU:
    def __init__(self, capacity):
        self.capacity, self.min_count = capacity, 0
        self.entry = {}                          # key -> [value, count]
        self.buckets = defaultdict(OrderedDict)  # count -> keys, oldest use first

    def _use(self, key):
        count = self.entry[key][1]
        del self.buckets[count][key]
        if not self.buckets[count]:
            del self.buckets[count]
            if count == self.min_count:
                self.min_count += 1
        self.entry[key][1] = count + 1
        self.buckets[count + 1][key] = None

    def get(self, key):
        if key not in self.entry:
            return -1
        self._use(key)
        return self.entry[key][0]

    def put(self, key, value):
        if self.capacity == 0:
            return
        if key in self.entry:
            self.entry[key][0] = value
            self._use(key)
            return
        if len(self.entry) == self.capacity:
            victim, _ = self.buckets[self.min_count].popitem(last=False)
            if not self.buckets[self.min_count]:
                del self.buckets[self.min_count]
            del self.entry[victim]
        self.entry[key] = [value, 1]
        self.buckets[1][key] = None
        self.min_count = 1
```

A plain `dict` also keeps insertion order, but it is a poor bucket. Reading its first key with `next(iter(d))` steps over the slots of deleted keys, so repeated removals at the front can become slow.

**Follow-ups:**

1. **Delete and resize:** `delete` unlinks the node and can leave `min_count` pointing at an empty bucket. This is safe. The cache now has a free slot, and evictions inside `put` happen only when the cache is full. Filling the slot takes an insertion, which sets `min_count` to 1. `resize` breaks this argument in two ways. It can evict many keys in a row with no insertion between them. It can also make the cache full without any insertion, when a delete is followed by a smaller capacity. So `resize` walks the counts in sorted order, evicts from the front of each bucket, and leaves the cursor on the first bucket that survives. If `resize` had to be fast too, I would keep the buckets themselves in a linked list ordered by count. The lowest bucket would then be the head, and no cursor would be needed.
2. **Concurrency:** One lock around each call is the right first answer. `get` changes the count and moves a node, so it is a write. A lock that admits many readers would therefore not help. If the lock becomes a bottleneck, I would split the keys by hash over several independent caches, each with its own lock. The cost is that each part evicts its own minimum, so the policy is only approximately LFU over the whole cache. Another option is to record hits in small buffers and apply them in batches, which delays the counts a little.
3. **Old favorites:** The key stays for a very long time, because new keys start at 1 and are evicted before it. The usual fix is aging. For example, all counts are halved after a fixed number of calls, so old use fades. Halving costs $O(n)$ each time, which is $O(1)$ amortized if it runs once every $n$ calls or less often. It must also merge buckets by last use, so each node needs a time stamp. Another fix is to count uses only inside a recent window. A third option is a small LRU area for new keys, and a key moves to the main area only if its estimated frequency beats that of the victim there.
4. **LFU or LRU:** LFU suits a stable set of popular keys. It also resists a long scan, because keys that are read once leave before the popular ones. LRU suits traffic whose popular keys change quickly, and it is simpler and needs less memory per key. I would replay a real access log against both policies and compare the hit rates.

**Pitfalls:**

- The most common error is to update `min_count` only on eviction. It must go back to 1 on every new insertion, and it must rise by one when a use empties the lowest bucket.
- A plain unordered set per use count loses the order of last use, so ties are broken wrongly and no error appears.
- Evicting after the insertion lets the new key, which has count 1, become its own victim.
- Forgetting that `put` on an existing key counts as a use gives wrong evictions later.
- Advancing `min_count` on every use is wrong. It moves only when the lowest bucket becomes empty.
- Keeping empty buckets leaks memory. One hot key that is read a million times would leave almost a million of them.
- Testing `if node.value` for a hit fails for the values 0 and `None`. Test whether the node exists.
- Capacity 0 needs its own check, because there is no key to evict.

**How to say it in the interview:**

1. "I will confirm the tie rule first. The lowest use count leaves, and the least recently used key breaks a tie."
2. "A scan makes eviction linear, and a heap makes every call logarithmic. I want constant time."
3. "I group the keys by use count. Each group is a linked list in order of last use, so the front of the lowest group is the victim."
4. "I do not need to search for the lowest group. A use can only move the minimum up by one, and an insertion resets it to one."
5. "I will write a helper that moves a node up one group, because `get` and `put` both need it. In `put`, I evict before I insert."
6. "I will trace the example aloud and say at each call why the minimum count stays, rises by one or goes back to one. After that I will check an update on a full cache and capacity one. Then I can discuss locking and the aging of old counts."

**Related practice:** l005 (max_stack) belongs to the same family. It also combines a doubly linked list with an index that leads straight to a node, so practicing one helps with the other.
