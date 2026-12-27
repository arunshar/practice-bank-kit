# a003: LRU cache with O(1) get and put

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated for the base question, and one variant came from a new-grad onsite | **Round:** phone screen or onsite coding, 30 minutes | **Reported:** Aug 2026 and Oct 2026 | **Mentions:** 8 | **Difficulty:** medium

**Source:** a reported Amazon interview (Oct 2026). The full question page was available. The same problem is LeetCode 146.

## Problem

You are building a small key-value cache with a fixed number of places. Write a class `LRUCache(capacity)` with two methods.

- `get(key)` returns the value stored for `key`. It returns `-1` when the key is not in the cache.
- `put(key, value)` stores the value, or replaces the old value when the key is already there.

A key is "used" when `get` finds it or when `put` writes it. If a `put` would leave more than `capacity` keys in the cache, remove the key whose last use is the furthest in the past.

Both methods must run in amortized $O(1)$ time.

## Examples

This example comes from the source, and the capacity is 2. The last column lists the entries from the least recently used to the most recently used.

| Call | Returns | Cache after the call |
|---|---|---|
| `put(1, 1)` | nothing | `1=1` |
| `put(2, 2)` | nothing | `1=1, 2=2` |
| `get(1)` | `1` | `2=2, 1=1` |
| `put(3, 3)` | nothing (key 2 is evicted) | `1=1, 3=3` |
| `get(2)` | `-1` | `1=1, 3=3` |

This second example is mine, and the capacity is 1.

| Call | Returns | Cache after the call |
|---|---|---|
| `put(1, 10)` | nothing | `1=10` |
| `put(1, 11)` | nothing (the value is replaced) | `1=11` |
| `put(2, 20)` | nothing (key 1 is evicted) | `2=20` |
| `get(1)` | `-1` | `2=20` |

## Constraints

- `get` and `put` each take amortized $O(1)$ time. The source states this limit.
- The source gives no limits on the capacity, the keys or the number of calls.
- Extra memory should be proportional to the capacity. This limit is mine.
- The report says that Amazon usually does not run the code, so you must check it by hand.

## Variants

1. **Open-ended cache design:** One new-grad onsite asked the candidate to design an in-memory cache and never said "LRU". The candidate had to ask about four points: whether the capacity limit or the time to live (TTL) wins, whether expired keys leave on a read or through active cleanup, whether to evict by recency (LRU) or by frequency (LFU), and whether concurrent calls need locks. The talk ended at an LRU cache with a TTL for each key. The class `TTLCache` in this folder is that version. A listing also shows an "LRU cache with TTL" question, but only its title was available.
2. **Median of recent comments:** The same idea was reported in another form, which asks for the median over the last N comments. The source gives one sentence about it. The class `RecentMedian` in this folder is that version.
3. **Warm-up version:** Write `get` and `put` quickly with any library class you like, as `WarmupLRUCache`. Then write `LRUCache` without a library class that already tracks order.

## Follow-ups

1. A periodic job scans the whole table to find expired keys. How do you replace it so that no full scan is needed?
2. Add `peek(key)`, which reads a value without counting a use.
3. Add `expire(ttl)`, so that a key can be given a limited life.
4. Add `evict_if_idle(ttl)`, which removes the entries that nobody has used for a while.
5. Make the cache safe when many threads call it.
6. Is your $O(1)$ bound a worst-case bound?

## Assumptions

The source leaves these points open, so I made each choice below.

- **Capacity:** It is a positive integer. Zero, a negative number, a boolean or a non-integer raises `ValueError`.
- **Keys and values:** A key is any hashable object, and a value is any object. An unhashable key raises `TypeError` and leaves the cache unchanged.
- **Stored -1:** `get` cannot tell a stored `-1` from a missing key. `key in cache` answers that question and does not count as a use.
- **Failed lookups:** A `get` that finds nothing does not change the order.
- **Order listing:** `keys_by_recency()` returns the most recently used key first. I added it for tests and for checking by hand.
- **Clock:** The time-based classes take a `clock` function that returns seconds. The clock never goes backward.
- **Expiry moment:** An entry written at time $t$ with life $d$ is live before $t + d$ and gone at exactly $t + d$.
- **Valid ttl:** Every `ttl` is a positive finite number. Zero, a negative number, NaN, infinity or an integer too large for a float raises `ValueError` and changes nothing. In `put`, a `ttl` of `None` means that the entry does not expire.
- **Renewing a life:** A `put` replaces the old deadline, even when the new `ttl` is `None`. A `get` does not extend the life.
- **Capacity against expiry:** The capacity is a hard limit. Expired entries give up their places first. If the cache is still full, the least recently used live key goes, even if it has a long life left.
- **When expired keys leave:** No read ever shows an expired entry. It may stay in memory until something touches it, a `put` needs its place, or `purge_expired()` runs.
- **expire(ttl):** The source names only one argument. I use `expire(key, ttl)`, which sets a new deadline for one live key and returns `True`. It returns `False` for a missing or expired key, and it does not count as a use.
- **evict_if_idle(ttl):** It removes every entry whose last use was at least `ttl` seconds ago, so a tie is removed. It returns the removed keys, the longest idle key first. `IdleLRUCache` provides it.
- **Threads:** Each call to `ThreadSafeLRUCache` must act as one indivisible step. A sequence of two calls has no such promise.
- **Median:** Each comment carries one finite numeric score that fits in a float. Before N comments arrive, the median covers all of them. An even count gives the mean of the two middle scores. Asking before the first comment raises `ValueError`.
