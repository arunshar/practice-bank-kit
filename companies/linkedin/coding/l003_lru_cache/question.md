# l003: LRU cache with expiry and thread-safety extensions

**Kind:** coding (C06). **Roles:** SWE, Infra Eng. **Level:** Senior in one report, otherwise untagged. **Round:** phone screen and onsite coding, often the AI Coding round, listed as 60 minutes. **Reported month:** Sep 2026. **Difficulty:** medium. **Mentions:** 7 related discussions, with 2 reports in the Q4 window.

**Source:** a reported LinkedIn interview (Sep 2026). The basic cache was described in full. The expiry and thread-safety parts were only named or summarized, and nobody described the third part of the AI Coding form.

## Problem

Build a cache that holds at most `capacity` keys.

- `get(key)` returns the value stored under `key` and makes that key the most recently used one. It returns -1 when the key is absent.
- `put(key, value)` stores the pair or replaces the old value. In both cases the key becomes the most recently used one.
- When a new key arrives and no slot is free, the key that has gone unused the longest is removed first.

One report also gives a text form. Line 1 holds the capacity, line 2 holds the operation count `n`, and `n` lines follow. Each of these lines is `GET key` or `PUT key value`. The program prints one line for each `GET`.

The AI Coding form has four parts, and each part extends the code of the part before it. Part 1 is the cache above. The Variants section describes the other parts.

## Examples

**Example 1 (from the source):** the capacity is 2.

| Call | Result | Effect |
|---|---|---|
| `put(1, 1)` | | |
| `put(2, 2)` | | |
| `get(1)` | 1 | |
| `put(3, 3)` | | key 2 is removed |
| `get(2)` | -1 | |
| `put(4, 4)` | | key 1 is removed |
| `get(1)` | -1 | |
| `get(3)` | 3 | |
| `get(4)` | 4 | |

**Example 2 (mine, the same calls in the text form):**

```text
2
9
PUT 1 1
PUT 2 2
GET 1
PUT 3 3
GET 2
PUT 4 4
GET 1
GET 3
GET 4
```

The output is `1`, `-1`, `-1`, `3` and `4`, one per line.

**Example 3 (mine, an update is a use):** the capacity is 2. After `put(1, 10)`, `put(2, 20)`, `put(1, 11)` and `put(3, 30)`, key 2 is gone. `get(1)` returns 11 and `get(3)` returns 30.

## Constraints

- `get` and `put` must each run in $O(1)$ time on average. One source page says amortized.
- The capacity is a positive integer.
- Keys and values are integers in the text form.
- The source gives no upper limits on the capacity or the number of operations.

## Variants

1. **Part 2, time to live (from the source, rules missing):** entries expire after a time to live (TTL). The report does not say whether the TTL is per entry, whether a read renews it, or when expired entries are removed. The Assumptions section fixes these rules, and the class is `TTLCache`.
   - Example (mine): the TTL is 10 and `put(1, 100)` runs at time 0. `get(1)` returns 100 at time 9 and -1 at time 10.
   - Example (mine): the capacity is 2. Key 1 never expires, and key 2 is written after it at time 0 with a TTL of 5. `put(3, 3)` at time 5 removes key 2, so key 1 stays.
2. **Part 3, unknown:** the candidate did not remember this part. A separate problem list on the source shows only a title about an LRU cache with counters. The bank therefore practices `CountingLRUCache`, which reports hits, misses and evictions. The link between that title and part 3 is a guess, and the rules are mine.
3. **Part 4, thread safety (from the source):** make the cache correct when many threads call `get` and `put` at once. The class is `ThreadSafeCache`, and it must also work around the cache of part 2.
4. **Partitioned cache (from the source as a discussion point, rules mine):** split the keys into independent parts so that calls on different parts do not wait for each other. The class is `PartitionedLRUCache`.
   - Example (mine): the capacity is 4 with 2 parts, and `put` runs on keys 1, 0, 2 and 4 in that order. Key 0 is removed, although key 1 is older.
5. **AI-assisted round (from the source):** you must choose the algorithm yourself and state it aloud before the built-in assistant writes code. You then review its output, walk through test cases by hand and lead the thread-safety discussion yourself.

## Follow-ups

The source names the first four. The last four are mine.

1. How do you make `get` and `put` safe under concurrent calls, and what does your choice cost?
2. Can several readers share a lock here?
3. How many parts would you choose for a target throughput, and what do you lose in eviction order?
4. A library class already does this. Can you write it from scratch?
5. How do you remove expired entries that nobody reads again?
6. What changes when every entry has the same TTL?
7. Many threads miss on the same key at once. How do you load the value only once?
8. How does the design change when the cache is shared by many servers?

## Assumptions

1. A capacity that is not a positive integer raises `ValueError`. This includes `True`.
2. Keys are any hashable values and values are any objects. A stored value of -1 looks like a miss through `get`, and `key in cache` tells the two apart.
3. `key in cache` and `keys_by_recency()` do not count as a use. A `get` that misses changes nothing.
4. The text form ignores blank lines. Command names are upper case. Numbers use an optional minus sign and the ten ASCII digits. A wrong operation count or a malformed line raises `ValueError`.
5. A cache has an optional default TTL, and each `put` may give its own TTL. With neither, the entry never expires.
6. An entry written at time $t$ with a TTL of $d$ is live before $t + d$. It is expired at exactly $t + d$ and after.
7. A `get` does not extend the life of an entry. A `put` restarts it, and it uses the default when it receives no TTL.
8. A TTL must be a positive finite number that fits in a float. A TTL of zero raises `ValueError`, and the cache stays unchanged.
9. Expired entries free their slots before a live entry is removed.
10. The clock is passed in for tests. It never goes backwards.
11. A hit is a `get` that finds its key, even when the stored value is -1. An update is not an eviction.
12. Key `k` belongs to part `hash(k) % parts`. The first `capacity % parts` parts hold one extra key. The number of parts must be from 1 to the capacity.
13. The size of a partitioned cache may be out of date while other threads write.
