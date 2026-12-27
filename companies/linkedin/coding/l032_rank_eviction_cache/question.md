# l032: Cache that evicts the lowest rank

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** phone screen, 55 minutes. **Difficulty:** medium, as reported. **Reported month:** Jan 2026. **Mentions:** 1.

**Source:** a reported LinkedIn interview (Jan 2026). A full page was available. It gives the interface, the eviction rule, the target costs and two follow-ups. It gives no examples and no limits.

## Problem

Every value in this cache is an object with a method `rank()`, which returns an integer. Build a class `RankCache` that stores at most `capacity` key and value pairs. When a `put` brings a new key and the cache is already full, the cache first drops the entry whose value has the smallest rank.

| Call | Behavior |
|---|---|
| `RankCache(capacity)` | Creates an empty cache with a fixed capacity. |
| `get(key)` | Returns the value stored under `key`, or `None` when the key is absent. |
| `put(key, value)` | Inserts `key`, or replaces its value when the key is present. A new key that meets a full cache pushes out one stored entry with the smallest rank. |
| `len(cache)` | Returns the number of stored keys. |
| `key in cache` | Tells whether the key is stored. |

The new entry is not compared with the stored ones, so it is stored even when its rank is the smallest of all. This is the bank's reading of the source rule. The first variant covers the other reading.

In the base problem, a value's rank does not change while the value is in the cache. When several entries share the smallest rank, any one of them may leave. The first follow-up fixes that choice.

## Examples

The source shows no examples. All of these were added for this bank. `V(r)` stands for a value whose `rank()` returns `r`.

**Example 1:** The capacity is 2.

| Call | Returns | Stored keys and ranks afterwards |
|---|---|---|
| `put("a", V(5))` | | a: 5 |
| `put("b", V(3))` | | a: 5, b: 3 |
| `get("b")` | the value `V(3)` | unchanged |
| `put("c", V(4))` | | a: 5, c: 4 (b had the smallest rank, although it was just read) |
| `get("b")` | `None` | unchanged |
| `put("d", V(1))` | | a: 5, d: 1 (c left, and the new entry d stays) |

**Example 2:** The capacity is 2. Replacing a value also replaces its rank.

| Call | Stored keys and ranks afterwards |
|---|---|
| `put("a", V(5))` | a: 5 |
| `put("b", V(3))` | a: 5, b: 3 |
| `put("b", V(9))` | a: 5, b: 9 |
| `put("c", V(7))` | b: 9, c: 7 (a had the smallest rank) |
| `put("b", V(1))` | b: 1, c: 7 (no new key arrived, so nothing leaves) |
| `put("d", V(2))` | c: 7, d: 2 |

## Constraints

- The source asks for a lookup by key in $O(1)$.
- The source asks for an eviction that costs at worst $O(\log N)$ for $N$ stored entries.
- This bank accepts a bound that holds on average over many calls in the base problem. Follow-up 3 removes that allowance.
- This bank also asks that memory stay proportional to the number of stored keys, even after a long run of calls.
- The source gives no limit on the capacity or on the ranks.

## Variants

The source shows no variants. This one was added for this bank because the source wording can be read in two ways.

1. **The new entry competes:** Implement `CompetingRankCache`. The new entry takes part in the comparison. If it has the smallest rank of all, it is the one that leaves, and the older entries stay. Ties follow follow-up 1. For example, use capacity 2 and call `put("a", V(5))`, `put("b", V(3))`, `put("c", V(1))`. Key c leaves, while `RankCache` would drop key b.

## Follow-ups

Follow-ups 1 and 2 come from the source. The others were added for this bank.

1. **Stable ties:** Implement `RecencyRankCache`. When several entries share the smallest rank, the one seen longest ago leaves. The source orders them by the oldest `get`. An insert, a replacement and a successful `get` each count as seeing the key. For example, use capacity 2 and call `put("a", V(1))`, `put("b", V(1))`, `get("a")`, `put("c", V(1))`. Key b leaves.
2. **Ranks that change over time:** The value of `rank()` can change while the value sits in the cache. What do you say before you write any code? Then describe what you could build.
3. **A limit for every call:** Implement `StrictRankCache`, which behaves like `RecencyRankCache`. A single `get` must cost $O(1)$ and a single `put` at worst $O(\log N)$, apart from the cost of hash tables. An average over many calls is no longer enough.
4. **Changes with a notice:** Implement `RefreshableRankCache`, which adds `refresh(key)`. The caller changes a stored value and then calls `refresh`, so the cache can read `rank()` again. The method returns whether the key was present, and it does not count as seeing the key.
5. **Changes without a notice:** Implement `LiveRankCache`. Every eviction must use the ranks as they are at that moment, and nobody tells the cache about changes. What does this cost, and can it be avoided?
6. **Concurrency:** Several threads share one `RecencyRankCache`. What must be protected? Would a lock that admits many readers at once help?
7. **Known policies:** Can these classes act as an LRU cache or an LFU cache?

## Assumptions

- **Who can be evicted:** The source says that a `put` at capacity evicts the smallest rank. This bank reads that as evict first and then insert, so `RankCache` and every follow-up always store a new key when the capacity is above 0. Only `CompetingRankCache` lets the new entry lose. Ask the interviewer which one is meant.
- **Put on a stored key:** The source does not say whether it evicts. This bank says that it never evicts, even when the new rank is the smallest.
- **Base ties:** Any entry with the smallest rank may leave in `RankCache`. The tests check only that the ranks that stay are the right ones.
- **Ties in the follow-ups:** Among entries with the same smallest rank, the one with the oldest insert, replacement or successful `get` leaves. A key that was never read therefore ages from its last `put`. The source mentions only `get`.
- **Ties in the variant:** In `CompetingRankCache` the new entry is the most recently seen one. If it ties for the smallest rank, an older entry leaves and the new one stays.
- **What does not count as seeing:** A failed `get`, the test `key in cache` and `refresh` do not change the order.
- **When the rank is read:** All classes except `LiveRankCache` use the rank read at the last `put` or `refresh` of that key. A silent change has no effect on them.
- **Legal ranks:** The source uses integers. This bank also accepts a `float`, and infinity is legal. NaN raises `ValueError` because it has no place in an order. Any other type raises `TypeError`, and this includes booleans.
- **Values without a rank:** A value with no callable `rank` raises `TypeError`. A failed `put` or `refresh` changes nothing.
- **Missing keys:** `get` returns `None`. This is clear to the caller, because `None` has no `rank()` and so cannot be stored.
- **Zero capacity:** It is legal, and such a cache stores nothing.
- **Bad capacity:** A negative capacity raises `ValueError`. Anything that is not an integer raises `TypeError`, and this includes booleans.
- **Time:** "Seen longest ago" refers to the order of the calls. Two calls never count as simultaneous.
