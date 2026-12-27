# b003: LRU cache with expiry, LFU and other extensions

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, backend intern, SDE intern | **Level:** intern, new graduate and untagged | **Round:** phone screen and onsite coding (60 min) | **Reported month:** Sep to Oct 2026 | **Mentions:** 9

**Source:** a reported ByteDance interview (Sep to Oct 2026). The base problem was available in full. In the two intern reports, the candidates said only that the task was the well-known LeetCode problem. The limits, the console form and the worked example come from the practice versions attached to those reports. The follow-ups were available only as short descriptions, so this file fills in their exact rules and lists each choice under Assumptions.

## Problem

Write a class `LRUCache` that stores integer keys with integer values and never holds more than a fixed number of pairs.

- `LRUCache(capacity)` creates an empty cache that can hold `capacity` pairs.
- `get(key)` returns the value stored under `key`. It returns `-1` when the key is absent. A successful `get` makes that key the most recently used one.
- `put(key, value)` adds a new pair, or replaces the value of a key that is already there. The key becomes the most recently used one in both cases. The call returns nothing.
- When a new pair would push the cache over its capacity, the key that has gone unused for the longest time is removed.

Both calls must take $O(1)$ time on average. Do not rely on a library ordered map for the whole answer, because some interviewers do not accept it.

**Console form:** The practice version of one report also has a text form for testing. The first line holds the capacity and the number of calls $q$. Each of the next $q$ lines is `put key value` or `get key`. The program prints one line for each `get`. The function here is `run_commands(text)`, which returns the output as one string.

## Examples

**Example 1 (from the source):** The capacity is 2.

| Step | Call | Returns | Keys afterward, oldest first |
|---|---|---|---|
| 1 | `put(1, 1)` | nothing | 1 |
| 2 | `put(2, 2)` | nothing | 1, 2 |
| 3 | `get(1)` | 1 | 2, 1 |
| 4 | `put(3, 3)` | nothing | 1, 3 |
| 5 | `get(2)` | -1 | 1, 3 |
| 6 | `put(4, 4)` | nothing | 3, 4 |
| 7 | `get(1)` | -1 | 3, 4 |
| 8 | `get(3)` | 3 | 4, 3 |
| 9 | `get(4)` | 4 | 3, 4 |

The calls and return values come from the source. The last column is added here.

**Example 2 (written for this bank):** An update refreshes the key and evicts nothing. With capacity 2, run `put(1, 10)`, `put(2, 20)`, `put(1, 11)` and `put(3, 30)`. Then `get(2)` returns -1 and `get(1)` returns 11.

**Example 3 (written for this bank):** The console input is

```text
2 4
put 1 1
get 1
put 2 2
get 5
```

and the output is

```text
1
-1
```

## Constraints

- $1 \le \text{capacity} \le 3000$
- There are at most $2 \cdot 10^5$ calls.
- One practice version gives $0 \le \text{key}, \text{value} \le 10^4$. The other says only that keys and values are integers.
- Both calls take $O(1)$ average time.

## Variants

Two reports used the plain version with no extension. One was the first round for a backend intern, after questions on a project and on database indexes. The other was the first round for an SDE intern, after low-level C++ questions. The variants below come from the follow-up list of the question page. The class names and the split into six variants are choices of this bank.

1. **Expiry for each entry:** `TTLCache(capacity, default_ttl, clock)` gives each entry a lifetime. `put(key, value, ttl)` can override the default. `get` returns `-1` for an expired entry. An expired entry must not take up capacity, so it must never cause the removal of a live entry. The memory must stay at $O(\text{capacity})$, even after many updates of one key.
2. **One lifetime for all entries:** `UniformTTLCache(capacity, ttl, clock)` follows the same rules with a single lifetime. Keep both calls at $O(1)$ amortized time. This narrower version was added for this bank.
3. **Least frequently used:** `LFUCache(capacity)` removes the key with the lowest use count. Among keys with the same count, it removes the one that was used longest ago. Both calls stay at $O(1)$ average time. `use_count(key)` returns the current count of a key, or 0 when the key is absent.
4. **Four-ended list:** `IndexedDeque` offers `lpush`, `rpush`, `lpop`, `rpop` and `at(index)`, all in $O(1)$ time.
5. **Many threads with one lock:** `LockedLRUCache(capacity)` can be shared by threads.
6. **Many threads with stripes:** `StripedLRUCache(capacity, stripes)` splits the keys over independent shards.

## Follow-ups

1. How would you add an expiry time, and how do you stop expired entries from using up capacity?
2. How does the design change when the least frequently used key must leave, with ties broken by recency?
3. How would you support pushes and pops at both ends together with access by index in $O(1)$ time?
4. How would you print or iterate the entries from least recent to most recent?
5. The cache has a high miss rate in production. How would you raise the hit ratio? Frontend screens asked this too. This bank adds `hit_ratio(cache, requests)` for experiments. It calls `get` for each requested key, puts a missed key into the cache with the value 0, and returns hits divided by requests. An empty request list gives 0.0.
6. How does the cache behave with many threads, and can `get` and `put` keep a fixed time under contention?

## Round notes

- **Plain version:** In the SDE intern round, a clean solution carried the round even though some of the C++ questions stayed unanswered. An SDE intern report with the same details says that no follow-up came, and it calls the task very simple.
- **High miss rate:** The source warns that candidates who prepared only the LRU code tend to fail at this follow-up.
- **Practice plan from the source:** Write the linked-list version by hand in less than 20 minutes. Then add the expiry time, practice the two-level LFU structure, and trace a capacity of 2 through one eviction.

## Assumptions

**Base cache:**

- A capacity of 0 is allowed, and such a cache stores nothing. A negative or non-integer capacity raises `ValueError`. The source gives a capacity of at least 1.
- A `get` that misses changes nothing.
- A stored value of `-1` looks the same as a miss, because the interface returns `-1` for both. The stated value range avoids this case.
- Any integer key works, including 0 and negative keys.
- `items()` returns a copy of the pairs from least to most recent, and it does not count as a use.

**Expiry:**

- An entry written at time $t$ with lifetime $d$ is live while $\text{now} < t + d$. It is expired at exactly $t + d$.
- A `put` restarts the lifetime of its key. A `get` changes the recency and leaves the expiry time alone.
- A lifetime must be greater than 0, and NaN is refused. Both raise `ValueError`. An infinite lifetime is allowed.
- The clock is a function passed to the constructor, and the default is `time.monotonic`. A reading that goes backward is treated as the latest earlier reading.
- `len` and `items()` cover live entries only.

**LFU:**

- A new key starts with count 1. Each successful `get` and each update adds 1.
- The count is forgotten when the key leaves, so a key that comes back starts at 1 again.
- The removal happens before the new key goes in, so the new key is never its own victim.

**Four-ended list:**

- Index 0 is the left end. A negative index, or an index that is not below the length, raises `ValueError`.
- A pop on an empty list raises `ValueError`.
- $O(1)$ is amortized for pushes and pops, because the storage sometimes grows or shrinks.

**Threads:**

- The source names no language or lock type. Python with `threading.Lock` is used here.
- In the striped cache, key `k` belongs to shard `hash(k) % stripes`, and the recency order holds only inside a shard. The shard sizes sum to the capacity, and the first shards take the remainder. The number of stripes must be an integer between 1 and the capacity, and any other value raises `ValueError`.

**Console form:**

- Blank lines are skipped. A wrong call count, an unknown call or a number with characters other than an optional minus sign and ASCII digits raises `ValueError`.
