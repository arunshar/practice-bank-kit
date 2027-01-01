# p004: LRU cache with fewer writes and concurrent use

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, onsite coding, and a virtual onsite round that mixed coding and design | **Reported:** Oct 2026 | **Mentions:** 2

**Source:** a reported Apple interview (Oct 2026). The two mentions are a question page and a virtual onsite report. The onsite report was posted in Oct 2026, and it dates the interview season as Jul to Sep 2026.

## Problem

Build a class `LRUCache` that stores integer key and value pairs up to a fixed size.

- `LRUCache(capacity)` creates an empty cache. The capacity is a positive integer.
- `get(key)` returns the value stored for the key, and this call counts as a use of the key. It returns -1 when the key is absent.
- `put(key, value)` stores the pair and counts as a use of the key. It overwrites the value when the key is already present.
- When a `put` of a new key would leave more than `capacity` keys, the cache drops the key whose last use is the oldest.

Both operations must take $O(1)$ time on average.

The practice files use this test format, which the source page added and the candidate did not report. The input is a JSON object with `capacity` and `operations`. The output is a JSON array with one result per operation, and creating the cache adds no result. A `put` gives null, and a `get` gives the returned value.

- `run_operations(capacity, operations, make_cache=LRUCache)` takes Python lists and returns a Python list.
- `run_json(text)` takes and returns JSON text.

## Examples

**Example 1 (source):** Both source pages use this same sequence of calls. One page also lists the constructor and its null result.

```
Input:  {"capacity": 2, "operations": [["put",1,1],["put",2,2],["get",1],["put",3,3],["get",2],["put",4,4],["get",1],["get",3],["get",4]]}
Output: [null, null, 1, null, -1, null, -1, 3, 4]
```

The read of key 1 makes key 2 the oldest, so the third put drops key 2. The fourth put then drops key 1.

**Example 2 (mine, an update is a use and drops nothing):**

```
Input:  {"capacity": 2, "operations": [["put",1,1],["put",2,2],["put",1,9],["put",3,3],["get",1],["get",2],["get",3]]}
Output: [null, null, null, null, 9, -1, 3]
```

**Example 3 (mine, capacity 1):**

```
Input:  {"capacity": 1, "operations": [["put",1,10],["get",1],["put",2,20],["get",1],["get",2]]}
Output: [null, 10, null, -1, 20]
```

## Constraints

The two source pages give different limits.

| Limit | Question page | Virtual onsite page (added by the page, not by the candidate) |
|---|---|---|
| Capacity | 1 to 3,000 | 1 to 100,000 |
| Key | 0 to 10^4 | 0 to 10^9 |
| Value | 0 to 10^5 | 0 to 10^9 |
| Calls | at most 2 x 10^5 | at most 200,000 |

## Variants

The source asks for the first two topics below as discussion. The exact rules and class names here are mine, so that the code can be tested.

**Variant A, fewer writes:** Every successful read changes the eviction order. Cut the number of those changes.

- **A1:** `ExactLowWriteCache(capacity, max_pending_hits)` gives the same answers as `LRUCache`. When a call returns, fewer than `max_pending_hits` hits may still be missing from the eviction order. The property `recency_moves` counts the single-entry updates to the eviction order that hits caused.
- **A2:** `IntervalLowWriteCache(capacity, refresh_gap)` treats each `get` and `put` as one tick, and misses count too. Every `put` refreshes its key. A hit refreshes its key only when at least `refresh_gap` ticks have passed since the last refresh of that key. The cache drops the key with the oldest refresh. The property `recency_moves` counts the hits that refreshed their key.
- **A3:** `RoughOrderCache(capacity)` never changes the order on a hit.
  - Entries wait in a line, and a new entry joins at the back as not used.
  - A hit or an update records that the entry was used.
  - When room is needed, the front entry is judged. A used entry loses its record and goes to the back. An unused entry is dropped.

**Variant B, many threads:**

- **B1:** `ThreadSafeLRUCache(capacity)` keeps the exact order of `LRUCache`. Every call takes effect as if the calls ran one at a time.
- **B2:** `PartitionedCache(capacity, parts)` puts key `k` in part `k % parts`. Part `i` holds `capacity // parts` pairs, plus one more when `i < capacity % parts`. Each part drops its own least recently used key. Calls on different parts do not wait for each other.
- **B3:** `OverlappingReadCache(capacity)` follows the rule of A3. Any number of `get` calls may run at the same time, and a `put` never overlaps another call.

**Variant examples (mine):**

```
A2, capacity 2, calls: put 1, put 2, get 1, put 3, get 1, get 2
  refresh_gap 2 -> last two results are 1, -1    (the first get comes exactly 2 ticks after the put)
  refresh_gap 3 -> last two results are -1, 2

A3, capacity 3, calls: put 1, put 2, put 3, get 2, get 1, put 4, put 5, get 1, get 2
  LRUCache        -> last two results are 1, -1
  RoughOrderCache -> last two results are -1, 2

B2, capacity 4, parts 2, calls: put 0, put 2, put 4, get 0
  result is -1, and the cache holds 2 pairs
```

## Follow-ups

1. Every successful read updates recency. How do you reduce those writes, and what accuracy do you give up?
2. How do you support many threads? Compare one lock for everything, one lock per shard, and reader-writer locks. Say what each does to the overall eviction order.

The question page gives only the titles of its two follow-ups. The fuller wording above comes from the virtual onsite page.

**Round context:** One phone screen put this question after about 30 minutes of behavioral questions and project discussion, so little coding time was left. That candidate's code ran correctly the first time, but the team still chose someone it saw as a closer fit. The team ships Clojure in production. In the virtual onsite, the base code led straight into the two follow-ups.

## Assumptions

- **Limits:** The code handles the larger limits, and it does not reject numbers above them.
- **Bad input:** A `capacity`, `max_pending_hits`, `refresh_gap` or `parts` below 1, a `parts` value above `capacity`, a negative key, a negative value, a bool or a non-integer raises `ValueError` and changes nothing, with one exception. In A1 a rejected `put` may still apply hits that were missing from the eviction order, and that can change `recency_moves`. A negative value is refused because -1 already means that the key is absent.
- **Update of an existing key:** It counts as a use, and it drops nothing even when the cache is full.
- **Miss:** A `get` of an absent key does not change the order. In A2 it still advances the tick.
- **Exactly full:** A cache that holds exactly `capacity` pairs drops nothing until a new key arrives.
- **Ties:** Calls have a strict order, so no two keys share a last use. In A2 a hit at exactly `refresh_gap` ticks does refresh the key.
- **A3 with every entry used:** One full round clears every record, and then the entry that was at the front is dropped.
- **A3 updates:** An update marks the entry as used and does not move it.
- **B2 parts:** `parts` must be from 1 to `capacity`, so that every part can hold at least one pair.
- **B2 size:** `len` is exact when no `put` is running.
- **Empty operation list:** The result is an empty list.
- **Bad operation:** An operation with no name, an unknown name or the wrong number of arguments raises `ValueError`.
