# u036: LRU cache

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding 1 | **Difficulty:** not tagged | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). The full problem statement was available, with limits and one example. The candidate's own report gives only the title, so the detailed statement is the page's reconstruction. It matches LeetCode 146.

## Problem

Build a cache that holds at most `capacity` keys, each with one value. It offers two operations:

- `get(key)` returns the value stored under `key`, or `-1` when the key is not in the cache.
- `put(key, value)` stores the value under `key`. If the key is already there, the new value replaces the old one.

A key counts as used when a `get` finds it and when a `put` writes it. If a `put` adds a new key to a full cache, the cache first removes the key whose last use is the oldest.

Both operations must run in $O(1)$ average time. Write the bookkeeping yourself for the base problem, without a library type that already remembers the order of its keys. That last rule is my choice, and follow-up 1 explains it.

The names to implement in Python are:

- `LRUCache(capacity)`, with `get` and `put`
- `ShortLRUCache(capacity)` (variant 1), with `get` and `put`
- `WeightedLRUCache(budget)` (variant 2), with `get` and `put`
- `ExpiringLRUCache(capacity)` (variant 3), with `get` and `put`

Each class also has `keys_oldest_first()`, which lists the stored keys from the least recently used to the most recently used. It exists for checking and may take linear time.

## Examples

This example comes from the source, with `capacity = 2`. The source gives the calls and the results of the `get` calls, and I added the last column.

| Step | Call | Returns | Keys, oldest use first |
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

The next two examples are mine. The first one also has `capacity = 2`, and it updates a stored key:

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

The source states all of these limits.

- `get` and `put` run in $O(1)$ average time.
- `capacity` is an integer with $1 \le$ `capacity` $\le 10^5$.
- Keys and values are integers from 0 to $10^5$.
- There are at most $2 \cdot 10^5$ calls to `get` and `put` in total.

## Variants

The source lists no variants. These are mine.

1. **Short version:** Solve the base problem again in as few lines as you can. Any standard library type is allowed.
2. **Entries of different sizes:** `put(key, value, weight)` gives each entry a weight, and the total stored weight may not pass `budget`. Remove the least recently used entries until the new one fits. `put` returns `True` when it stores the entry and `False` when the entry alone is over the budget.
3. **Entries that expire:** `put(key, value, now, ttl)` stores an entry that is valid for `ttl` time units, and `get(key, now)` must not return an expired value. An expired entry must not take up room that a live entry could use.

## Follow-ups

The first follow-up comes from a reader question under the report. The others are mine.

1. May you use a library type that already keeps its keys in order, or must you write that part by hand?
2. Several threads share one cache. What breaks, and how do you fix it?
3. Many callers miss on the same key at once, and each miss starts a slow load. How do you prevent the repeated work?
4. One long scan reads many keys once and pushes out the useful ones. What would you change?
5. How would you evict the least frequently used key instead, still in $O(1)$ time?
6. The cache no longer fits on one machine. How do you spread it out?

## Assumptions

The source settles the positive capacity, the `-1` result for a missing key, the update of a stored key and the eviction of the least recently used key. I made every other choice below.

- **Library types:** The main class is written by hand, and `ShortLRUCache` may use any library type.
- **Missing key:** `get` returns `-1` and changes nothing.
- **What counts as a use:** A `get` that finds its key and every `put` count, including a `put` that writes the same value again.
- **Update at capacity:** A `put` on a stored key never evicts another key in the base problem.
- **Ties:** Calls happen one after another, so two keys never share the same last use.
- **Bad input:** Capacities, budgets, weights and `ttl` values must be integers of at least 1. Keys, values and times must be integers of at least 0. The upper limits in Constraints describe the test size, so the code does not enforce them. Anything else raises `ValueError`, including booleans, and the cache stays as it was.
- **Zero capacity:** It raises `ValueError`, because such a cache could never hold a key.
- **Weight rule:** A total weight equal to `budget` fits. An update drops the old weight before it adds the new one.
- **Entry over the budget:** `put` returns `False` and removes any older entry under that key, because its value is out of date. The other entries stay.
- **Expiry rule:** An entry written at time `now` is valid at every time `t` with `now <= t < now + ttl`. It is gone at exactly `now + ttl`.
- **Reads and expiry:** A `get` changes the order of use but does not extend the lifetime. A `put` starts a new lifetime.
- **Clock:** The caller passes the time, and it never goes backward across calls. Equal times are fine. An earlier time raises `ValueError`.
- **Listing with expiry:** `keys_oldest_first()` in variant 3 describes the cache as of the latest time that a call passed in.
- **Threads:** The classes serve one thread. Follow-up 2 covers sharing.
