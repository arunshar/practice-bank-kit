# f071: LFU cache

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** untagged. **Level:** untagged. **Round:** untagged. **Difficulty:** untagged. **Reported month:** untagged. **Mentions:** 1.

**Source:** a reported Snowflake interview (month untagged). Only the bare title was available, in a list of coding problems. Every detail below follows the standard form of the problem (LeetCode 460) or was added for this bank, and the text says which.

## Problem

Build a class `LFUCache` that stores at most `capacity` key and value pairs. LFU stands for "least frequently used". When a new key needs room, the cache removes the key that has been used the fewest times.

| Call | Behavior |
|---|---|
| `LFUCache(capacity)` | Creates an empty cache with a fixed capacity. |
| `get(key)` | Returns the value of `key` and counts one use of it. Returns `-1` when the key is absent. |
| `put(key, value)` | Inserts `key`, or replaces its value when it is present. Both cases count one use of the key. |

A key that has just been inserted has a use count of 1. When a new key arrives and the cache is full, one key is evicted before the new key is stored. The victim is the key with the lowest use count. If several keys share the lowest count, the victim is the one whose last use is the oldest.

This bank also asks for `len(cache)`, which returns the number of stored keys.

## Examples

The source shows no examples. All of these were added for this bank.

**Example 1:** The capacity is 3.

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

**Example 2:** The capacity is 2. The calls are `put(1, 10)`, `get(1)`, `get(1)`, `put(2, 20)`, `put(3, 30)`. The last call evicts key 2, although key 2 was used more recently than key 1. After that, `get(2)` returns -1, `get(1)` returns 10 and `get(3)` returns 30.

**Example 3:** The capacity is 2. An evicted key loses its use count.

1. `put(1, 10)` and two calls of `get(1)` give key 1 a count of 3.
2. `put(2, 20)` and three calls of `get(2)` give key 2 a count of 4.
3. `put(3, 30)` evicts key 1.
4. `put(1, 11)` evicts key 3. Key 1 is back with a count of 1.
5. `put(4, 40)` evicts key 1. Now `get(1)` returns -1, `get(2)` returns 20 and `get(4)` returns 40.

## Constraints

- `get` and `put` must each take $O(1)$ time on average. This target is part of the standard form. The source shows only the title.
- The source gives no limits on the capacity, the keys or the number of calls.
- This bank adds one condition. Memory must stay proportional to the number of stored keys, even after a long run of calls.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. These were added for this bank.

1. **Delete and resize:** Implement `AdjustableLFUCache`, which adds two methods. `delete(key)` removes a key and returns whether it was present. `resize(capacity)` changes the capacity and evicts keys in the usual order until the rest fit. Which parts of your first design still hold? For example, start with capacity 3 and call `put(1, 10)`, `put(2, 20)`, `put(3, 30)`, `get(2)`, `get(3)`, `get(3)`. Then `delete(1)` returns `True`, and `resize(2)` evicts nothing. Next, `put(4, 40)` evicts key 2.
2. **Concurrency:** Several threads share one cache. Implement `ThreadSafeLFUCache` with `get`, `put` and `len`. Would a lock that admits many readers at once help?
3. **Old favorites:** A key was used a million times last month and is never used again. What happens to it, and how would you fix that?
4. **LFU or LRU:** When would you choose each policy?

## Assumptions

- **Ties:** Among keys with equal counts, the key whose last `get` or `put` is the oldest leaves first. This is the rule of the standard form, because the source does not show one. Two keys can never tie on last use, because calls happen one at a time.
- **Order inside `put`:** The eviction happens before the new key is stored, so a new key never evicts itself.
- **Misses:** `get` on an absent key counts nothing and leaves no trace.
- **Evicted or deleted keys:** They lose their use count. If they return, they start again at 1.
- **Zero capacity:** The title leaves this case open, so confirm it with the interviewer. This bank treats capacity 0 as legal. `put` stores nothing and `get` returns -1.
- **Bad capacity:** A negative capacity raises `ValueError`. Anything that is not an integer raises `TypeError`, and this includes booleans. A failed `resize` changes nothing.
- **Keys and values:** Any hashable key and any value are accepted, including 0, negative numbers and `None`. A stored value of -1 looks the same as a miss, so callers should avoid it.
- **Resize:** A smaller capacity evicts by the same count and tie rules. A larger capacity evicts nothing.
- **Threads:** Each single call must be atomic, which means that no other thread sees it half done. A pair of separate calls has no such promise.
