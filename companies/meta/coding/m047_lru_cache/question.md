# m047: Cache that evicts the least recently used key

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, MLE | **Level:** not stated | **Round:** onsite warm-up (40 minutes) | **Difficulty:** medium | **Reported month:** not stated | **Mentions:** 1

**Source:** a reported Meta interview (month not stated). Only a short summary card was available. It gives the title, the constant-time rule, eviction at capacity and a pointer to LeetCode 146. The remaining details follow the standard form of that problem or are my choices, as marked below.

## Problem

Build a cache that holds at most `capacity` keys, each with one value. It offers two operations:

- `get(key)` returns the value stored under `key`, or `-1` when the key is not in the cache.
- `put(key, value)` stores the value under `key`. If the key is already there, the new value replaces the old one.

A key counts as used when a `get` finds it and when a `put` writes it. If a `put` adds a new key to a full cache, the cache first removes the key whose last use is the oldest.

Both operations must run in $O(1)$ expected time. Write the bookkeeping yourself for the base problem, without a library type that already remembers the order of its keys.

The names to implement in Python are:

- `LRUCache(capacity)`, with `get` and `put`
- `ShortLRUCache(capacity)` (variant 1), with `get` and `put`
- `WeightedLRUCache(budget)` (variant 2), with `get` and `put`
- `ExpiringLRUCache(capacity)` (variant 3), with `get` and `put`

Each class also has `keys_oldest_first()`, which lists the stored keys from the least recently used to the most recently used. It exists for checking and may take linear time.

## Examples

The source shows no examples. All of these are mine.

With `capacity = 2`:

| Step | Call | Returns | Keys, oldest use first |
|---|---|---|---|
| 1 | `put(5, 50)` | nothing | 5 |
| 2 | `put(6, 60)` | nothing | 5, 6 |
| 3 | `get(5)` | 50 | 6, 5 |
| 4 | `put(7, 70)` | nothing | 5, 7 |
| 5 | `get(6)` | -1 | 5, 7 |
| 6 | `put(5, 55)` | nothing | 7, 5 |
| 7 | `put(8, 80)` | nothing | 5, 8 |
| 8 | `get(7)` | -1 | 5, 8 |
| 9 | `get(5)` | 55 | 8, 5 |

With `capacity = 1`, the calls `put(1, 10)`, `put(2, 20)`, `get(1)`, `get(2)` return nothing, nothing, `-1` and `20`.

## Constraints

- `get` and `put` run in $O(1)$ time (from the source).
- `capacity` is an integer and is at least 1 (my choice).
- Keys and values are non-negative integers (my choice, in line with the standard form).
- Plan for about $2 \cdot 10^5$ calls (my choice).

## Variants

The source lists no variants. These are mine.

1. **Short version:** Solve the base problem again in as few lines as you can. Any standard library type is allowed.
2. **Entries of different sizes:** `put(key, value, weight)` gives each entry a weight, and the total stored weight may not pass `budget`. Remove the least recently used entries until the new one fits. `put` returns `True` when it stores the entry and `False` when the entry alone is over the budget.
3. **Entries that expire:** `put(key, value, now, ttl)` stores an entry that is valid for `ttl` time units, and `get(key, now)` must not return an expired value. An expired entry must not take up room that a live entry could use.

## Follow-ups

The source lists no follow-ups. These are mine.

1. Several threads share one cache. What breaks, and how do you fix it?
2. Many callers miss on the same key at once, and each miss starts a slow load. How do you prevent the repeated work?
3. One long scan reads many keys once and pushes out the useful ones. What would you change?
4. How would you evict the least frequently used key instead, still in $O(1)$ time?
5. The cache no longer fits on one machine. How do you spread it out?

## Assumptions

- **Missing key:** `get` returns `-1` and changes nothing.
- **What counts as a use:** A `get` that finds its key and every `put` count, including a `put` that writes the same value again.
- **Update at capacity:** A `put` on a stored key never evicts another key in the base problem.
- **Ties:** Calls happen one after another, so two keys never share the same last use.
- **Bad input:** Capacities, budgets, weights and `ttl` values must be integers of at least 1. Keys, values and times must be integers of at least 0. Anything else raises `ValueError`, including booleans, and the cache stays as it was.
- **Zero capacity:** It raises `ValueError`, because such a cache could never hold a key.
- **Weight rule:** A total weight equal to `budget` fits. An update drops the old weight before it adds the new one.
- **Entry over the budget:** `put` returns `False` and removes any older entry under that key, because its value is out of date. The other entries stay.
- **Expiry rule:** An entry written at time `now` is valid at every time `t` with `now <= t < now + ttl`. It is gone at exactly `now + ttl`.
- **Reads and expiry:** A `get` changes the order of use but does not extend the lifetime. A `put` starts a new lifetime.
- **Clock:** The caller passes the time, and it never goes backward across calls. Equal times are fine. An earlier time raises `ValueError`.
- **Listing with expiry:** `keys_oldest_first()` in variant 3 describes the cache as of the latest time that a call passed in.
- **Threads:** The classes serve one thread. Follow-up 1 covers sharing.
