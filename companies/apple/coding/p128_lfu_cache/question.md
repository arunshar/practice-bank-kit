# p128: Cache that evicts the least frequently used key

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** hard | **Reported:** Mar 2026 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Mar 2026). The full question page was read. It gives the class, the rules, two examples and the limits. The answer starts from the linkedin bank (l014).

## Problem

Build a class `LFUCache` that stores at most `capacity` key and value pairs. LFU stands for "least frequently used". When a new key needs room, the cache removes the key that has been used the fewest times.

| Call | Behavior |
|---|---|
| `LFUCache(capacity)` | Creates an empty cache with a fixed capacity. |
| `get(key)` | Returns the value of `key` and counts one use of it. Returns `-1` when the key is absent. |
| `put(key, value)` | Inserts `key`, or replaces its value when it is present. Both cases count one use of the key. |

A key that has just been inserted has a use count of 1. Each later `get` or `put` of that key adds 1. A key that leaves the cache loses its count.

When a new key arrives and the cache is full, one key is evicted before the new key is stored. The victim is the key with the lowest use count. If several keys share the lowest count, the victim is the one whose last use is the oldest.

The capacity may be 0. Such a cache always stays empty, so `put` has no effect and `get` never finds a key.

Both `get` and `put` must take $O(1)$ time on average.

This bank also asks for `len(cache)`, which returns the number of stored keys.

## Examples

The first two examples come from the source. The use counts in the table are mine.

**Example 1:** The capacity is 2.

| Call | Returns | Use counts afterwards |
|---|---|---|
| `put(1, 1)` | | 1: 1 |
| `put(2, 2)` | | 1: 1, 2: 1 |
| `get(1)` | 1 | 1: 2, 2: 1 |
| `put(3, 3)` | | 1: 2, 3: 1 (key 2 had the lowest count) |
| `get(2)` | -1 | unchanged |
| `get(3)` | 3 | 1: 2, 3: 2 |
| `put(4, 4)` | | 3: 2, 4: 1 (keys 1 and 3 tied, and key 1 was used longer ago) |
| `get(1)` | -1 | unchanged |
| `get(3)` | 3 | 3: 3, 4: 1 |
| `get(4)` | 4 | 3: 3, 4: 2 |

**Example 2:** The capacity is 0. After `put(1, 1)`, the call `get(1)` returns -1.

The other examples are mine.

**Example 3:** The capacity is 3.

| Call | Returns | Use counts afterwards |
|---|---|---|
| `put(5, 50)` | | 5: 1 |
| `put(6, 60)` | | 5: 1, 6: 1 |
| `put(7, 70)` | | 5: 1, 6: 1, 7: 1 |
| `get(5)` | 50 | 5: 2, 6: 1, 7: 1 |
| `put(6, 61)` | | 5: 2, 6: 2, 7: 1 |
| `put(8, 80)` | | 5: 2, 6: 2, 8: 1 (key 7 had the lowest count) |
| `get(7)` | -1 | unchanged |
| `get(5)` | 50 | 5: 3, 6: 2, 8: 1 |
| `get(8)` | 80 | 5: 3, 6: 2, 8: 2 |
| `put(9, 90)` | | 5: 3, 8: 2, 9: 1 (keys 6 and 8 tied, and key 6 was used longer ago) |
| `get(6)` | -1 | unchanged |
| `get(9)` | 90 | 5: 3, 8: 2, 9: 2 |

**Example 4:** The capacity is 2. The calls are `put(1, 10)`, `get(1)`, `get(1)`, `put(2, 20)`, `put(3, 30)`. The last call evicts key 2, although key 2 was used more recently than key 1. After that, `get(2)` returns -1, `get(1)` returns 10 and `get(3)` returns 30.

**Example 5:** The capacity is 2. An evicted key loses its use count.

1. `put(1, 10)` and two calls of `get(1)` give key 1 a count of 3.
2. `put(2, 20)` and three calls of `get(2)` give key 2 a count of 4.
3. `put(3, 30)` evicts key 1.
4. `put(1, 11)` evicts key 3. Key 1 is back with a count of 1.
5. `put(4, 40)` evicts key 1. Now `get(1)` returns -1, `get(2)` returns 20 and `get(4)` returns 40.

## Constraints

These limits come from the source.

- The capacity is between 0 and $10^4$.
- Keys are integers from 0 to $10^5$, and values are integers from 0 to $10^9$.
- There are at most $2 \cdot 10^5$ calls to `get` and `put`.

This bank adds one condition. Memory must stay proportional to the number of stored keys, even after a long run of calls.

## Variants

The source states no variants.

## Follow-ups

The source states no follow-ups. These are mine.

1. **Delete and resize:** Implement `AdjustableLFUCache`, which adds two methods. `delete(key)` removes a key and returns whether it was present. `resize(capacity)` changes the capacity and evicts keys in the usual order until the rest fit. Which parts of your first design still hold? For example, start with capacity 3 and call `put(1, 10)`, `put(2, 20)`, `put(3, 30)`, `get(2)`, `get(3)`, `get(3)`. Then `delete(1)` returns `True`, and `resize(2)` evicts nothing. Next, `put(4, 40)` evicts key 2.
2. **Concurrency:** Several threads share one cache. Implement `ThreadSafeLFUCache` with `get`, `put` and `len`. Would a lock that admits many readers at once help?
3. **Old favorites:** A key was used a million times last month and is never used again. What happens to it, and how would you fix that?
4. **LFU or LRU:** When would you choose each policy?

## Assumptions

- **Ties:** The last use of a key is its last `get` or `put`, and an insertion counts as a use.
- **Order inside `put`:** The eviction happens before the new key is stored, so a new key never evicts itself.
- **Misses:** `get` on an absent key counts nothing and leaves no trace.
- **Evicted or deleted keys:** They lose their use count. If they return, they start again at 1.
- **Zero capacity:** The source calls the capacity positive in one place, and it allows 0 in a note, an example and the limits. This bank accepts 0.
- **Bad capacity:** A negative capacity raises `ValueError`. Anything that is not an integer raises `TypeError`, and this includes booleans. A failed `resize` changes nothing.
- **Keys and values:** The code does not enforce the limits above. Any hashable key and any value are accepted, including 0, negative numbers and `None`. A stored value of -1 looks the same as a miss, so callers should avoid it.
- **Resize:** A smaller capacity evicts by the same count and tie rules. A larger capacity evicts nothing.
- **Threads:** Each single call must be atomic, which means that no other thread sees it half done. A pair of separate calls has no such promise.
