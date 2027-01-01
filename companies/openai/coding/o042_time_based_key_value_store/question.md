# o042: Time-based key-value store with a production test plan

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** untagged. **Round:** online assessment and onsite coding. **Reported month:** Oct 2025. **Mentions:** 1 (the source shows no linked discussions). **Difficulty:** medium. **Frequency label:** low.

**Source:** a reported OpenAI interview (Oct 2025).

**What the source gives:** The source gives four parts with their rules, the calls of examples 1 to 4, and the stress test in Part 4. The class names other than `TimeMap` and `StrictTimeMap`, the return value of `set`, example 5, the limits, the error rules, the variants and the follow-ups are mine.

## Problem

The source says that this is not the usual textbook version of the problem. Times are real clock values, and you must deal with tests, clock errors and threads.

**Part 1, the store:** Build a class `TimeMap` that remembers every value a key has held, together with the time of each write.

- `set(key, value, timestamp)` records that `key` holds `value` from `timestamp` onward. Here it also returns the time that was stored.
- `get(key, timestamp)` returns the value of the latest write for `key` at or before `timestamp`. It returns the empty string when there is no such write.

Timestamps are floats in seconds, as in Unix epoch time. Writes may arrive out of order, so an older timestamp can arrive after a newer one.

**Part 2, tests and the clock:** The interviewer asks how you would test this store. Change the class so that a test controls the time.

- `TimeMap(time_provider=None)` takes a function without arguments that returns the current time in seconds. Without it, the store uses the computer's clock.
- The timestamp becomes optional in `set` and `get`. When it is missing, the store asks the time provider.

Then write the tests. They must cover a clock that moves from 1000 to 2000, writes that arrive out of order and two writes with the same time.

**Part 3, strictly increasing times:** The server clock can step back, and two fast writes can get the same time. The interviewer asks how you make sure that the times of a key always go up. Write and compare three methods:

1. `StrictTimeMap` rejects a write with `ValueError` when its time is not after the key's last write.
2. `CounterTimeMap` ignores the clock and numbers the writes of each key 1, 2, 3 and so on. `set(key, value)` returns the number. `get(key, version)` returns the value at that version, and `get(key)` returns the newest value.
3. `NudgedTimeMap(epsilon=0.001)` accepts every write. When the time is not after the key's last write, it stores the write at the last time plus `epsilon`, and `set` returns that time.

**Part 4, many threads:** Several threads call `set` and `get` at the same time. Write and compare three designs: one lock for the whole store (`LockedTimeMap`), one lock per key (`KeyLockedTimeMap`) and a lock that admits many readers or one writer (`ReadWriteLockedTimeMap`). For the last one, write the lock yourself as `ReadWriteLock` with the context managers `reading()` and `writing()`. Explain what each design means for readers and for writers. Then write a stress test with 10 writer threads that make 100 writes each.

## Examples

**Example 1 (from the source, the numbers for `t2` and `t3` are mine):** Let `t1 = 1678901234.567`, `t2 = t1 + 0.1` and `t3 = t1 + 0.2`.

| Call | Result |
|---|---|
| `set("user:1:status", "online", t1)` | `t1` |
| `get("user:1:status", t2)` | `"online"` |
| `set("user:1:status", "away", t3)` | `t3` |
| `get("user:1:status", t2 + 0.01)` | `"online"` |
| `get("user:1:status", t3)` | `"away"` |
| `get("user:1:status", t1 - 100)` | `""` |
| `get("unknown", t3)` | `""` |

**Example 2 (from the source):** The store uses a fake clock.

| Clock | Call | Result |
|---|---|---|
| 1000.0 | `set("user:status", "online")` | `1000.0` |
| 1000.0 | `get("user:status")` | `"online"` |
| 2000.0 | `set("user:status", "away")` | `2000.0` |
| 2000.0 | `get("user:status")` | `"away"` |
| 2000.0 | `get("user:status", 1500.0)` | `"online"` |

**Example 3 (from the source):** The writes for one key arrive in the order `value3` at 3000.0, `value1` at 1000.0 and `value2` at 2000.0. Reads at 1500.0, 2500.0 and 3500.0 return `value1`, `value2` and `value3`.

**Example 4 (from the source):** Two different values are written at 1000.0. The source accepts either one as the result of a read at 1000.0. This entry returns the value of the later call.

**Example 5 (mine):** One key gets `a` at 10.0 and then `b` at 9.0.

| Class | Result of the second `set` | What a read sees |
|---|---|---|
| `StrictTimeMap` | `ValueError` | only `a` |
| `NudgedTimeMap(0.5)` | `10.5` | `a` from 10.0 and `b` from 10.5 |
| `CounterTimeMap` | `2` | `a` at version 1 and `b` at version 2 |

## Constraints

The source states no limits. These limits are mine.

- There are at most $2 \times 10^5$ calls in total.
- Keys have 1 to 100 characters, and values have 0 to 100 characters.
- One key may receive almost all of the writes, so a read should stay fast on a long history.
- The reference solution uses the standard library only, and the standard library has no read-write lock.

## Variants

All variants are the bank's own practice versions. Their timestamps are integers of at least 0. Variants 1 to 4 share one class, `VersionedStore`, which has the same `set` and `get` rules as `TimeMap` but always needs a timestamp.

1. **Deletes:** `delete(key, timestamp)` makes the key absent from `timestamp` until its next later write. A read in that span returns the empty string.
2. **History:** `history(key, start, end)` returns the events for the key with times from `start` to `end`, both included. Each event is a pair `(timestamp, value)` in time order, and the value is `None` for a delete.
3. **Point-in-time view:** `snapshot(timestamp)` returns a dictionary with every key that is present at that time and its value.
4. **Retention:** `drop_before(cutoff)` frees events that no read at `cutoff` or later can need. It returns the number of events removed. After it runs, calls that name a time before the cutoff are rejected.
5. **Store that reads its own clock:** Implement `LiveTimeMap(clock=None)`. The argument `clock` is a function that takes no arguments and returns the current time as an integer. The computer's clock in milliseconds is the default. Many threads may use one store at the same time.
   - `set(key, value)` stamps the write itself and returns the stamp. Stamps never go down across the whole store, even when the clock steps back. They are not strictly increasing, because two writes may share a stamp.
   - `get(key)` returns the key's newest value, or `""`.
   - `get_at(key, timestamp)` reads the past in the same way as `TimeMap.get`.

   For example, suppose the clock shows 100, then 90, then 101 at three writes to one key. The stamps are 100, 100 and 101. The second write replaces the first one, because they share a stamp.

## Follow-ups

The source has no follow-ups beyond Parts 2 to 4, so all of these are mine.

1. This store will run in production. What is your test plan before and after the release?
2. What changes when many late writes arrive for one long history?
3. How would you store a history that does not fit in memory?
4. How would you spread the store over many machines, and what happens to a key with very heavy traffic?
5. Where do the timestamps come from, and what goes wrong when machine clocks disagree?
6. Can a read be faster than the version you wrote?
7. How do you test a race between two threads without a test that fails at random?
8. The clock jumps one hour ahead and then returns to normal. What do your stores do, and how would you notice?
9. Values must now expire after a fixed lifetime. What changes in the code and in the tests?
10. How would you release a new version of this store without risking wrong reads?

## Assumptions

- **Boundary:** A read at exactly the time of a write sees that write.
- **Ties:** When two events for one key share a timestamp, the later call replaces the earlier one. In `VersionedStore`, this rule also covers a `set` and a `delete` at the same time.
- **Missing result:** `get` returns `""` for an unknown key, for a time before the first write and for a deleted key. An empty string is also a legal stored value, so `get` alone cannot tell these cases apart.
- **Times in Parts 1 to 4:** A timestamp is a finite float or integer, and it may be negative. A boolean, text, NaN or an infinity raises `ValueError`, and so does an integer that is too large for a float. `None` means that the clock is used. A bad result of the time provider raises `ValueError` too.
- **Text:** A key must be a non-empty string, and a value must be a string. Anything else raises `ValueError`. Keys are case-sensitive.
- **Rejected calls:** A call that raises an error stores nothing. An error raised by the clock itself passes through to the caller.
- **Read without a timestamp:** `get(key)` reads at the time of the clock. When the clock stepped back, it may miss the newest write.
- **Order rule in Part 3:** The rule applies to each key separately.
- **Epsilon:** It must be a finite number above 0, or the constructor raises `ValueError`. When it is so small that the sum rounds back to the last time, the next larger float is used.
- **Versions:** A version is an integer of at least 0, and version 0 is the state before the first write. A version above the newest one returns the newest value. Anything else raises `ValueError`.
- **Threads in Part 4:** Each call acts as one single step for its key. A thread does not take a `ReadWriteLock` again while it holds it. New readers wait while a writer waits.
- **Range:** `history` with `start` equal to `end` covers that single time. A `start` greater than `end` raises `ValueError`.
- **Retention boundary:** Time `cutoff` itself stays readable. Any event at the cutoff stays in the history. A cutoff at or below an earlier cutoff removes nothing and returns 0.
- **Delete of an absent key:** The delete is still recorded, because a late write may arrive before it in time.
- **Times in the variants:** A timestamp must be an integer that is at least 0. A negative number, a float or a boolean raises `ValueError`. `LiveTimeMap` applies the same rule to its clock, and it also rejects an integer that is too large for a float.
- **Clock of `LiveTimeMap`:** It uses the larger of the clock's time and the last stamp it gave. `get_at` accepts a time after the last stamp and returns the newest value, and a later write may change that answer.
