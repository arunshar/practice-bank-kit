# x008: Thread-safe key-value store with expiry

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, in the GenAI group of AI platform infrastructure and in Data Platform and Infra | **Level:** not stated | **Round:** technical phone screen about concurrency | **Reported:** Nov 2025, Apr 2026 | **Mentions:** 3

**Source:** a reported Netflix interview (Nov 2025) and a reported Netflix interview (Apr 2026). The November report describes the store without expiry in a short statement and lists five tests. The April entry is one line of a trend guide, and it gives only a title and three keywords for the expiry part. All detailed expiry rules below are therefore ours.

## Problem

Build an in-memory key-value store that stays correct when many threads read and write it at once.

- `set(key, value, ttl=None)` stores `value` under `key` and replaces any old value. `ttl` is the time to live in seconds. Without it, the entry never expires.
- `get(key, default=None)` returns the value of `key`. It returns `default` when the key is absent or its time has passed.

No interleaving of threads may corrupt the store, mix two values or return an expired value. Concurrent writes to one key must not lose data. A plain `set` replaces the old value, so this rule needs one more method that reads and writes in a single step:

- `update(key, function, default=None, ttl=None)` replaces the value `v` with `function(v)` and returns the new value.

Two more methods complete the store. `delete(key)` removes a key and returns whether it was live. `len(store)` returns the number of live keys.

Write the store as `TimedKeyValueStore(clock)`, where `clock` is a function that returns the current time in seconds. The source asks for a simplified version in Python together with its tests.

## Examples

**Tests that the source asks for (restated):** the source names these five tests and gives no data for them.

1. Many threads call `set` and `get` at the same time, and every call stays correct.
2. The run makes more than 1000 concurrent operations.
3. A normal run uses operations that do not conflict.
4. Concurrent writes to the same key lose no data.
5. The store still performs well under many concurrent reads.

All examples below are ours.

**Example 1 (expiry):** `set("a", "x", 10)` and `set("b", "y")` run at time 0.

| Time | Call | Result |
|---|---|---|
| 9 | `get("a")` | `"x"` |
| 10 | `get("a")` | `None` |
| 10 | `get("b")` | `"y"` |

**Example 2 (a new write starts a new life):** `set("a", 1, 10)` runs at time 0, and `set("a", 2, 10)` runs at time 6. `get("a")` returns 2 at time 15 and `None` at time 16.

**Example 3 (update):** `set("n", 5, 10)` runs at time 0.

| Time | Call | Result |
|---|---|---|
| 4 | `update("n", add_one, 0)` | 6 |
| 9 | `get("n")` | 6 |
| 10 | `get("n")` | `None` |
| 10 | `update("n", add_one, 0)` | 1, and this entry never expires |

**Example 4 (no lost data):** eight threads each call `update("hits", add_one, 0)` 200 times. `get("hits")` then returns 1600.

## Constraints

- The source gives no limits on the number of keys, threads or calls. Its own test uses more than 1000 concurrent operations.
- `get`, `set`, `update` and `delete` must not scan the whole store on every call.
- Memory must stay in proportion to the number of entries held, even when one key is written again and again. This rule is ours.
- The solution uses the standard library only.

## Variants

1. **No expiry (from the November report):** support only `set` and `get`, plus `update` for test 4. The class is `KeyValueStore`.
2. **Cleanup (the guide says that follow-ups often add lazy cleanup):** a `get` that finds an expired entry removes it. Keys that nobody reads need more, so add two methods. `remove_expired(limit=None)` frees expired entries, at most `limit` of them, and returns how many it freed. `stored_count()` returns how many entries are held, including expired ones that are not freed yet.
   - Example (ours): `a` and `b` expire at time 5, `c` expires at time 6, and `d` never expires. At time 5 the stored count is 4. After `get("a")` it is 3. Then `remove_expired()` returns 1, and the count is 2.
3. **Background cleanup (ours):** `PeriodicCleaner(store, interval, batch)` runs a thread that calls `remove_expired(batch)` until nothing expired is left, and it repeats this every `interval` seconds. It must stop cleanly.
4. **Capacity (the guide names it, rules ours):** `BoundedTimedStore(capacity, clock)` holds at most `capacity` entries. Expired entries leave first. If there are none, the key that has gone unused the longest leaves.
   - Example (ours): the capacity is 2. `set("a", 1)` and `set("b", 2, 5)` run at time 0. `set("c", 3)` at time 5 removes `b`. After `get("a")`, `set("d", 4)` removes `c`.
5. **Less waiting (the report and the guide both mention fine-grained locks):** calls on unrelated keys should not wait for each other. The class is `PartitionedTimedStore(parts, clock)`, and it has the same methods as `TimedKeyValueStore`.

## Follow-ups

The source names the first four topics, and the last five are ours.

1. How would you improve the validation?
2. How would this store work in production?
3. How do you clean up expired entries, and what does each choice cost?
4. How do you add a capacity, and how do you scale the store?
5. What does "no data is lost" mean when two threads call `set` on the same key?
6. How would you write this in Java?
7. Does Python need a lock here at all, given its global interpreter lock?
8. Would a reader-writer lock help when most calls are reads?
9. How do you test concurrent code, and what can a passing stress test not tell you?

## Assumptions

1. An entry written at time $t$ with a time to live of $d$ is live before $t + d$. It is expired at exactly $t + d$ and after.
2. A `get` does not extend a life. A `set` replaces the value and the life, and a `set` without `ttl` makes the entry permanent.
3. A `ttl` must be a positive finite number. Zero, a negative number, NaN, infinity, a bool, a string and an int too large for a float raise `ValueError`, and the store does not change.
4. "No lost data on one key" means that no `update` is lost. For plain `set` calls, the last one in the order of execution wins, and no reader sees a mix of two values.
5. An `update` without `ttl` keeps the expiry time of a live entry. A new entry then never expires. An `update` with `ttl` starts a new life at the time of the call.
6. When the function of an `update` raises, no value changes and the error reaches the caller. The function must not call the store, because the call could then wait for itself.
7. A call that had to wait uses the time at which its turn comes. A `get` that waited past the expiry time returns `default`.
8. The clock never goes backwards. The default is `time.monotonic`.
9. Any hashable key is allowed, and an unhashable key raises `TypeError`. Keys that compare equal, such as `1` and `1.0`, are one key.
10. `None` is a legal value. A caller who must tell it from a miss passes a different `default`.
11. The store returns the same object that was stored and makes no copy. Callers must not change a stored object in place.
12. In the store with a capacity, a `set`, an `update` and a `get` that finds a live value each count as a use. Replacing the value of a held key removes nothing.
13. `limit`, `capacity`, `parts` and `batch` must be positive integers, and a bool does not count. The interval of the cleaner follows the rules for `ttl`, and it must also be short enough for a thread to wait for.
14. In the partitioned store, `len` and `stored_count` visit the parts one after another. They can be out of date while other threads write.
15. The store lives in one process and does not survive a restart.
