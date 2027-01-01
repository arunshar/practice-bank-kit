# i015: Solution

**Clarifying questions:**

- Which interface must the new caches follow, and who calls it today? I read the existing cache and its tests before anything else.
- Does an overwrite count as a use? Yes, for both recency and frequency.
- How does the LFU cache break a tie? The key whose latest use is oldest leaves.
- Can the new key be the one that leaves? No. The victim is chosen first.
- Is capacity 0 legal? Yes, and it stores nothing.
- What does "performance" mean here? I would report the hit rate and the time per request.
- May I use the standard library? Yes. The code uses `OrderedDict`.

**Brute force:** Keep one record per key with its value, its use count and the time of its latest use. Each eviction scans all records for the smallest one. That takes $O(n)$ time per eviction for $n$ stored keys. This version is too slow for production, but it follows the written rules line by line. So it is the right reference for checking the fast version.

**Optimal approach:** The two caches need different orderings of the keys.

- **LRU:** An `OrderedDict` keeps the keys in order of latest use. A use moves the key to the newest end, and an eviction pops the oldest end. Both are constant-time steps, because an `OrderedDict` is a hash table joined to a doubly linked list.
- **LFU:** The cache keeps one `OrderedDict` for each use count, which I call a level. A use moves a key from level $c$ to the newest end of level $c + 1$. The victim is the oldest key of the lowest level, and that also settles the tie rule.

The key insight for LFU is that the lowest level never needs a search. Two facts keep `_lowest` correct:

1. A new key has count 1, and no count is lower. So every insert sets the lowest count to 1.
2. A use moves one key from $c$ to $c + 1$. If $c$ was the lowest count and its level is now empty, the lowest count is $c + 1$, because the moved key is there.

An eviction may leave `_lowest` wrong for a moment. The insert that caused the eviction then sets it to 1, so no caller can see the wrong value.

**Why it is optimal:** Each call does a fixed number of dictionary and link operations, so it takes $O(1)$ time on average. A call cannot take less than constant time. A cache that can return $n$ unrelated values must store all of them, so $O(n)$ space is needed too. No level is ever empty, so there are at most $n$ levels.

**Complexity:** Here $n$ is the number of stored keys, and $m$ is the number of requests or calls.

| Part | Time | Space |
|---|---|---|
| `LRUCache` `get`, `put` | $O(1)$ average | $O(n)$ |
| `LFUCache` `get`, `put` | $O(1)$ average | $O(n)$ |
| `measure` | $O(m)$ average | $O(m)$ for the request list |
| `first_difference` | $O(m \cdot (n + d))$ for $d$ different keys | $O(n + d)$ |

**Variants:**

1. **Check a draft automatically:** `first_difference` runs each call on the draft and on the brute-force model. It compares the result, the size and the membership of every key seen so far. The membership check matters because a wrong eviction then shows at the call that caused it. Without it, the error would show at some later `get`, or never. I would feed it random calls with few keys and a small capacity, so that ties and evictions happen often.

2. **Review this draft:** The draft has five wrong behaviors and one performance problem. The tests confirm the first five with the calls below.

| Defect | Capacity | Calls that show it | Fix |
|---|---|---|---|
| A stored 0 looks like a miss, because of `if not value` | 2 | `put(A,0)`, `get(A)` | Test `key in self.data`. |
| An overwrite in a full cache evicts a key | 2 | `put(A,1)`, `put(B,2)`, `put(B,3)` | Check for an existing key first. |
| An evicted key keeps its count, so the next `min` picks a key that is gone and `del` raises `KeyError` | 1 | `put(A,1)`, `put(B,2)`, `put(C,3)` | Delete the count together with the value. |
| A tie goes to the oldest insert | 2 | `put(A,1)`, `put(B,2)`, `get(B)`, `get(A)`, `put(C,3)` | Keep the order of use inside each count. |
| Capacity 0 calls `min` on an empty dictionary | 0 | `put(A,1)` | Return early. |
| Each eviction scans every count | any | see the benchmark below | Use levels and a lowest count. |

The draft also breaks the existing interface. Its constructor accepts a negative capacity, and the class has no `__len__` and no `__contains__` and does not extend `Cache`. The copy in `test_solution.py` adds the two missing methods, so that `first_difference` reaches the other defects.

**Follow-ups:**

1. **Directing the assistant:** I first read the interface, one existing cache, its tests and its callers, and I run the tests to get a clean start. Then I say the rules aloud and write them into the prompt: what counts as a use, the tie rule, capacity 0 and the target cost. I ask for a short plan before any code. After that I ask for one piece at a time: LRU with tests, then LFU with tests, then the benchmark. A small change is one that I can really review. In another report of an AI-assisted round at Pinterest (see i004), the feedback after a rejection was to understand the task better before prompting.
2. **Trust:** I use three independent checks. First, I read the change against the rules and trace one tie by hand. Second, I choose the edge cases myself, because an assistant that misread a rule will write a test that agrees with its own mistake. Third, I compare the fast cache with a slow model on random calls. Then I plant a bug, such as removing the `move_to_end` call, and confirm that a test fails. A test suite that never fails proves little.
3. **Performance:** I measure two separate things. The hit rate depends on the request pattern, and with a fixed seed it is repeatable. The time per request should stay about flat when the capacity grows by a factor of 10, and that growth test matters more than any single number. I would doubt a benchmark that includes building the input, that never fills the cache, or that ran only once.
4. **Choice of policy:** LRU suits traffic whose popular keys change, and it is simple. LFU suits traffic with stable favorites, and it protects them when a job reads many keys once. The second table below shows both cases.
5. **Old favorites:** Let the counts fade. One way halves all counts after a fixed number of calls. This costs $O(n)$ each time, but little per call when the interval is at least $n$. Another way keeps a small LRU part for new keys beside the frequency part, so that new keys get time to earn uses.
6. **Threads:** A `get` changes the order, so it is a write, and a shared read lock does not protect it. The simple answer is one mutex around each public call. `measure` calls `get` and then `put`, so two threads can still both miss the same key. If the lock is too busy, split the keys by hash into parts with their own lock and capacity. Eviction then follows the rule only inside each part.
7. **Built-in tools:** `functools.lru_cache` wraps a function and builds the key from its arguments. It has no `put`, no way to remove a single key, and no LFU rule. It is a good choice when the task is only to remember the results of one function.

Nanoseconds per request, as the median of 3 runs, with uniform random keys from a range 3 times the capacity:

| Cache | Capacity 1,000 | Capacity 10,000 | Capacity 100,000 |
|---|---|---|---|
| `LRUCache` | 329 | 382 | 804 |
| `LFUCache` | 915 | 945 | 1,147 |
| Draft LRU on a plain `dict` | 627 | 2,121 | 30,013 |
| Draft LFU that scans on eviction | 95,068 | 734,223 | skipped |

The first two rows grow slowly over a factor of 100. Slower memory access for larger tables is a likely cause, but I did not test that. The third row is the interesting one. A plain `dict` also remembers insertion order, so an assistant may delete and reinsert a key and call `next(iter(d))` for the oldest one. Such a draft can follow the rules for every capacity of 1 or more, but its time per request grows about 48 times. The version in the benchmark also raises an error at capacity 0. Deleted entries at the front stay in the table until it is rebuilt, and `next(iter(d))` has to step over them.

Hit rate at capacity 100:

| Request pattern | FIFO | LRU | LFU |
|---|---|---|---|
| Skewed popularity, weight 1/rank over 10,000 keys | 0.342 | 0.390 | 0.494 |
| 50 hot keys, with 200 one-time keys after every 200 requests | 0.377 | 0.377 | 0.499 |
| A hot set of 80 keys that is replaced every 5,000 requests | 0.984 | 0.984 | 0.134 |

In the last row, the old favorites keep their high counts. New keys then evict each other, so LFU almost stops working. This is the problem in follow-up 5.

**Pitfalls:**

- **Prompting too early:** The assistant will invent a tie rule and an overwrite rule if you do not state them.
- **Missing key test:** `if value:` treats 0 and an empty string as a miss.
- **Overwrite in a full cache:** Check for an existing key before checking the capacity.
- **LFU order:** If the new key joins before the victim is chosen, the new key has the lowest count and can evict itself.
- **LFU tie:** A plain set of keys per count loses the order of use.
- **Changing the interface:** The assistant may rename a method or return -1 for a miss. Callers of the existing cache would break.
- **Too much code:** Metrics, locks and expiry that nobody asked for make the review slower. I would ask the assistant to remove them.

**How to say it in the interview:**

1. "I will read the interface and run the existing tests before I prompt. Then I will state the rules, because the assistant cannot guess the tie rule."
2. "For LRU I want a hash table with an order of use. For LFU I want one such table per use count, plus the lowest count. I expect constant time per call on average."
3. "I will ask for LRU first, with tests, and read the change before we go on. Here I check the overwrite in a full cache and a stored zero."
4. "For LFU I will trace a tie by hand and check how the lowest count moves. I will also ask for a slow model and compare both on random calls."
5. "Now I measure. I look at the time per request at three capacities, and at the hit rate on a stable pattern and on one that changes."
6. "To finish, I will explain the change in two minutes: what I added, one thing the assistant got wrong and how I found it, and what I would do next, such as fading counts or a lock."
