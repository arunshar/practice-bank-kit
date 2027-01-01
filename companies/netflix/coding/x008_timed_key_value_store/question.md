# x008: Thread-safe key-value store with expiry

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer and Infra Engineer, with reports from Ads, from Data Platform and Infra, and from the GenAI group of AI platform infrastructure | **Level:** L4 in one report, IC5 in Ads phone screens | **Round:** phone screen and onsite coding, 60 minutes | **Reported:** Nov 2025, Apr 2026, Jul 2026, last asked Oct 2026 | **Mentions:** 4 | **Difficulty:** medium | **Frequency:** high

**Source:** reported Netflix interviews (Nov 2025 to Oct 2026). Two versions are on record.

- **Timed cache (last asked Oct 2026):** This is the main problem below. The page joins it with the weighted cache, which is x004 in this bank. It names the methods and the rules, and it shows neither full signatures for this version nor examples. Phone screens for Ads use another framing of the same task, namely a store whose keys expire.
- **Store without expiry (Nov 2025):** This is Variant 5. The report has a short statement and a list of five tests.
- **Mentions:** A trend guide from April 2026 counted 3. The title of an L4 phone screen report from July 2026 names the timed cache together with LRU, so the count is now at least 4. The page lists ten related reports for the joined question, and it does not say which version each one had.

## Problem

Build an in-memory cache in which every entry lives for a fixed time.

- `put(key, value, ttl)` stores `value` under `key` and replaces any old value. `ttl` is the time to live of this entry in seconds.
- `get(key, default=None)` returns the value of `key`. It returns `default` when the key is absent or its time has passed.
- `delete_expired(now)` frees every entry whose time has passed at time `now`, and it returns how many it freed. The reported name is `deleteExpired(now)`.

Two rules shape the design, and both are reported:

- Callers use `get` far more than anything else, so a `get` must stay cheap and must not clean up much. In this bank's version it frees nothing, and its cost must not grow with the number of entries.
- Freeing expired entries may be the job of a separate helper, which the source calls a sidecar. It calls `delete_expired` from time to time.

Write the cache as `TimedCache(clock)`, where `clock` is a function that returns the current time in seconds. For the tests, also write `stored_count()`, which returns how many entries are held, including expired ones that are not freed yet.

Several threads may use the cache at once. The page raises threads as a follow-up, and this bank asks for them from the start.

You start from an empty file. You write the class and its tests, and then you trace one example by hand. Agree on the inputs, the outputs and the edge cases before you write code.

## Examples

The page shows no examples, so all of these are ours. The clock starts at 0.

**Example 1 (an expired entry is hidden first and freed later):** `put("a", "x", 10)` and `put("b", "y", 30)` run at time 0.

| Time | Call | Result | Entries held afterwards |
|---|---|---|---|
| 9 | `get("a")` | `"x"` | 2 |
| 10 | `get("a")` | `None` | 2 |
| 10 | `delete_expired(10)` | 1 | 1 |
| 10 | `get("b")` | `"y"` | 1 |

**Example 2 (a new put starts a new life):** `put("a", 1, 10)` runs at time 0, and `put("a", 2, 10)` runs at time 6. `delete_expired(10)` at time 10 returns 0. `get("a")` returns 2 at time 15 and `None` at time 16.

**Example 3 (a sweep with an older time):** `put("a", 1, 5)` and `put("b", 2, 6)` run at time 0. At time 6, `delete_expired(5)` returns 1. The entry `b` is still held, but `get("b")` returns `None`.

**Example 4 (memory between two sweeps):** One new key arrives every second with a `ttl` of 60. Every 30 seconds, `delete_expired` runs just before the put of that second. From time 90 on, the cache holds 89 entries right before each sweep, and only 59 of them are live.

## Constraints

- The source gives no limits on the number of keys, threads or calls. The test of Variant 5 uses more than 1000 concurrent operations.
- `get` and `put` must not scan the whole cache.
- Writing one key again and again must not make the memory grow.
- The solution uses the standard library only.

## Variants

1. **Print at most once in 10 seconds (reported as a common wording):** Calls arrive with a key and a value. Print the value, but stay silent if the same key already printed something less than 10 seconds ago. After the code, the interviewer asks how this would survive in production. Write `PrintDeduper(window=10, clock=time.monotonic, output=print)` with `print_value(key, value)`, which returns whether it printed. The class and its rules are ours.
   - Example (ours):

   | Time | Call | Printed? |
   |---|---|---|
   | 0 | `print_value("a", 1)` | yes |
   | 3 | `print_value("b", 5)` | yes |
   | 9 | `print_value("a", 2)` | no |
   | 10 | `print_value("a", 3)` | yes |
   | 19 | `print_value("a", 4)` | no |
   | 20 | `print_value("a", 5)` | yes |

2. **One time to live for the whole cache (reported as a point to clarify first):** Write `SharedExpiryCache(ttl, clock)` with `put(key, value)`, `get`, `delete_expired(now)` and `stored_count`. The time of `delete_expired` must depend on the number of entries it frees and not on the number it keeps. The interface and this time rule are ours.
   - Example (ours): the `ttl` is 10. `put("a", 1)` runs at time 0, `put("b", 2)` at time 4 and `put("a", 3)` at time 6. At time 14, `get("a")` returns 3 and `get("b")` returns `None`. `delete_expired(14)` returns 1.
3. **Sidecar (reported idea, interface ours):** Write `PeriodicTask(action, interval)`, which calls `action()` in a background thread again and again, with a wait of `interval` seconds before each call, until `stop()` runs. It has `start()` and `stop()`, it also works as a context manager, and it must stop cleanly. Use it to call `delete_expired`.
4. **Less waiting (reported as a follow-up):** One long sweep must not block every caller. Write `ConcurrentTimedCache(concurrency, clock)` with the methods of `TimedCache`. Calls for different keys should rarely wait for each other, and `concurrency` says about how many of them should be able to run side by side.
5. **No expiry, many threads (the Nov 2025 report):** Write `KeyValueStore()` with `set(key, value)` and `get(key, default=None)`. No interleaving of threads may corrupt the store or mix two values, and concurrent writes to one key must not lose data. A plain `set` replaces the old value, so this bank adds `update(key, function, default=None)`. It replaces the value `v` with `function(v)` in one step and returns the new value. The report asks for a simplified version in Python together with these five tests, and it gives no data for them:
   1. Many threads call `set` and `get` at the same time, and every call stays correct.
   2. The run makes more than 1000 concurrent operations.
   3. A normal run uses operations that do not conflict.
   4. Concurrent writes to the same key lose no data.
   5. The store still performs well under many concurrent reads.
   - Example (ours): eight threads each call `update("hits", add_one, 0)` 200 times. `get("hits")` then returns 1600.
6. **Practice store (this bank's own, not reported in this form):** Write `TimedKeyValueStore(clock)`, which joins both versions. An entry may live forever here, and a `get` that finds an expired entry also frees it.
   - **Methods:** `set(key, value, ttl=None)`, `get(key, default=None)`, `update(key, function, default=None, ttl=None)`, `delete(key)`, `len(store)`, `remove_expired(limit=None)` and `stored_count()`. Without `ttl`, a `set` stores the entry without an expiry time. `delete` returns whether the key was live, and `len` returns the number of live keys. `remove_expired` frees at most `limit` expired entries and returns how many it freed.
   - **Example (update):** `set("n", 5, 10)` runs at time 0. `update("n", add_one, 0)` at time 4 returns 6, and the expiry time stays 10. At time 10, `get("n")` returns `None`. The same `update` then returns 1, and this entry never expires.
   - **Example (cleanup):** `a` and `b` expire at time 5, `c` expires at time 6, and `d` never expires. At time 5 the stored count is 4. After `get("a")` it is 3. Then `remove_expired()` returns 1, and the count is 2.
   - **Background cleanup:** `PeriodicCleaner(store, interval, batch)` is a `PeriodicTask`. On each wake-up it calls `remove_expired(batch)` until nothing expired is left.
   - **Capacity:** `BoundedTimedStore(capacity, clock)` holds at most `capacity` entries. Expired entries leave first. If there are none, the key that has gone unused the longest leaves. Example: the capacity is 2. `set("a", 1)` and `set("b", 2, 5)` run at time 0. `set("c", 3)` at time 5 removes `b`. After `get("a")`, `set("d", 4)` removes `c`.
   - **Less waiting:** `ConcurrentTimedStore(concurrency, clock)` has the same methods as `TimedKeyValueStore`, and `concurrency` means the same as in Variant 4.

## Follow-ups

The timed cache page names the first seven topics, and the Nov 2025 report names the next two. The last five are ours.

1. How does cleanup on read compare with eager or background cleanup?
2. What happens to the content when the machine goes down, and how would you bring the cache back?
3. How can this cache run out of memory, and what stops that?
4. How do you add a capacity limit, and which entry should leave? Compare heaviest first, LRU and LFU, and state how you break ties.
5. How do you go from one lock to less waiting, and how do you avoid a long sweep under one global lock?
6. How do you scale beyond one in-memory instance?
7. What does clock skew do to expiry?
8. How would you improve the validation?
9. How would this store work in production?
10. What does "no data is lost" mean when two threads call `set` on the same key?
11. How would you write this in Java?
12. Does Python need a lock here at all, given its global interpreter lock?
13. Would a reader-writer lock help when most calls are reads?
14. How do you test concurrent code, and what can a passing stress test not tell you?

## Assumptions

**For every class with expiry:**

1. Each entry has its own `ttl`. The page advises asking first whether all entries share a single one. If the interviewer leaves it open, it recommends a separate one for each entry.
2. An entry written at time $t$ with a time to live of $d$ is live before $t + d$. It is expired at exactly $t + d$ and after.
3. A `get` does not extend a life. A new `put` or `set` replaces the value and the life.
4. A `ttl` must be a positive finite number. Zero, a negative number, NaN, infinity, a bool, a string and an int too large for a float raise `ValueError`, and nothing changes. `put` also rejects `None`. A window and an interval follow the same rules, and an interval must also be short enough for a thread to wait for.
5. The clock never goes backwards. The default is `time.monotonic`.
6. Every call behaves as if the calls had run one at a time, except where assumptions 15 and 18 say otherwise. A call that had to wait uses the time at which its turn comes. A `get` that waited past the expiry time returns `default`.
7. Any hashable key is allowed, and an unhashable key raises `TypeError`. Keys that compare equal, such as `1` and `1.0`, are one key.
8. `None` is a legal value. A caller who must tell it from a miss passes a different `default`.
9. The cache returns the same object that was stored and makes no copy. Callers must not change a stored object in place.
10. The cache lives in one process, and its content does not survive a restart.

**For `delete_expired(now)`:**

11. `now` comes from the same clock as the cache. An earlier time frees fewer entries. A later time also frees entries that are still live, so the caller must not pass one.

**For `PrintDeduper`:**

12. Only the key decides. A new value for the same key waits too.
13. A key printed at time $t$ may print again at exactly $t$ plus the window. A call that prints nothing does not extend the window.
14. The window starts when a call decides to print. If `output` raises, the error reaches the caller and the window stays.
15. A slow `output` must not delay calls for other keys. Two threads may therefore print in a different order than they decided.
16. The class has no cleanup method, so its own calls must free the keys whose window has ended.

**For the two `Concurrent` classes and the background threads:**

17. `concurrency`, `batch`, `capacity` and `limit` must be positive integers, and a bool does not count. Other values raise `ValueError`.
18. In the two `Concurrent` classes, a count or a sweep of the whole cache need not be one atomic step. Its result can be out of date while other threads write.
19. A `PeriodicTask` makes its first call one interval after the start. The wait for the next call begins when a call ends. The action must not call `stop`.

**For `KeyValueStore` and the practice store:**

20. "No lost data on one key" means that no `update` is lost. For plain `set` calls, the last one in the order of execution wins, and no reader sees a mix of two values.
21. An `update` without `ttl` keeps the expiry time of a live entry. A new entry then never expires. An `update` with `ttl` starts a new life at the time of the call.
22. When the function of an `update` raises, no value changes and the error reaches the caller. The function must not call the store, because the call could then wait for itself.
23. In the store with a capacity, a `set`, an `update` and a `get` that finds a live value each count as a use. Replacing the value of a held key removes nothing.
