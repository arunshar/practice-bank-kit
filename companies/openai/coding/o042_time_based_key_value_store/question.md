# o042: Time-based key-value store with a production test plan

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** untagged. **Round:** untagged. **Reported month:** not shown. **Mentions:** 1 (the listing shows no linked discussions). **Difficulty:** untagged. **Frequency label:** low.

**Source:** a reported OpenAI interview (month not shown).

**What was available:** Only a title, a short summary and four topic tags were visible (two more were hidden), and the summary was cut off. The summary names a store that keeps several values per key at different times, reads by time, and a test strategy with mock clocks. The text after mock clocks is missing. One of the tags is concurrency. The method names, the examples, the constraints, the variants and the follow-ups below are ours. They follow the well-known public form of the problem (Time Based Key-Value Store), so a real interviewer may ask for something different.

## Problem

The question has two parts.

**Part 1, the store:** Build a store that remembers every value a key has held, together with the time of each write. Implement a class `TimeMap` with two methods.

1. `set(key, value, timestamp)` records that `key` holds `value` from `timestamp` onward.
2. `get(key, timestamp)` looks at the writes for `key` whose time is less than or equal to `timestamp`. It returns the value from the latest of those writes. It returns the empty string when no such write exists.

A read may ask about any time, including a time in the middle of the history or after the last write. For one key, the write times arrive in order and never go down.

**Part 2, the test plan:** Suppose this store will run in production. Explain how you would test it before and after release. Your plan must say how to test behavior that depends on time without waiting for real time to pass. It must also cover many threads that use the store at once. We added the thread requirement because of the concurrency tag.

## Examples

All examples are ours, because the source shows none.

**Example 1:** One key changes over time.

| Call | Result |
|---|---|
| `set("theme", "light", 10)` | none |
| `get("theme", 10)` | `"light"` |
| `get("theme", 15)` | `"light"` |
| `set("theme", "dark", 20)` | none |
| `get("theme", 19)` | `"light"` |
| `get("theme", 20)` | `"dark"` |
| `get("theme", 500)` | `"dark"` |

**Example 2:** A read can come before the first write or name an unknown key.

| Call | Result |
|---|---|
| `set("lang", "en", 5)` | none |
| `get("lang", 4)` | `""` |
| `get("region", 5)` | `""` |

**Example 3:** Two writes share one timestamp, and each key has its own history.

| Call | Result |
|---|---|
| `set("a", "first", 7)` | none |
| `set("a", "second", 7)` | none |
| `set("b", "other", 3)` | none |
| `get("a", 7)` | `"second"` |
| `get("b", 7)` | `"other"` |

## Constraints

The source states no limits. These are our working limits, and they are close to the usual public ones.

- There are at most $2 \times 10^5$ calls in total.
- Keys have 1 to 100 characters, and values have 0 to 100 characters.
- Timestamps that the caller passes to `TimeMap` and `VersionedStore` are integers from 0 to $10^7$. Variant 6 uses real clock values, which are larger.
- One key may receive almost all of the writes, so a read should stay fast on a long history.

## Variants

All variants are ours. Variants 1 to 5 share one class, `VersionedStore`, which has the same `set` and `get` meaning as `TimeMap`. Variant 6 is a separate class, and it is the code to use when you discuss Part 2.

1. **Late writes:** `set` may arrive with a timestamp that is earlier than writes already stored for the key.
2. **Deletes:** `delete(key, timestamp)` makes the key absent from `timestamp` until its next later write. A read in that span returns the empty string.
3. **History:** `history(key, start, end)` returns the events for the key with times from `start` to `end`, both included. Each event is a pair `(timestamp, value)` in time order, and the value is `None` for a delete.
4. **Point-in-time view:** `snapshot(timestamp)` returns a dictionary with every key that is present at that time and its value.
5. **Retention:** `drop_before(cutoff)` frees events that no read at `cutoff` or later can need. It returns the number of events removed. After it runs, calls that name a time before the cutoff are rejected.
6. **Store that reads its own clock:** Implement `LiveTimeMap(clock=None)`. The argument `clock` is a function that takes no arguments and returns the current time as an integer. The computer's clock in milliseconds is the default. Many threads may use one store at the same time.
   - `set(key, value)` stamps the write itself and returns the stamp. Stamps never go down across the whole store, even when the clock steps back.
   - `get(key)` returns the key's newest value, or `""`.
   - `get_at(key, timestamp)` reads the past in the same way as `TimeMap.get`.

   For example, suppose the clock shows 100, then 90, then 101 at three writes to one key. The stamps are 100, 100 and 101. The second write replaces the first one, because they share a stamp.

## Follow-ups

The source shows no follow-ups, so all of these are ours.

1. How would you let more threads work at once than the simplest safe version allows?
2. What changes when many late writes arrive for one long history?
3. How would you store a history that does not fit in memory?
4. How would you spread the store over many machines, and what happens to a key with very heavy traffic?
5. Where do the timestamps come from, and what goes wrong when machine clocks disagree?
6. Can a read be faster than the version you wrote?
7. How do you test a race between two threads without a test that fails at random?
8. The clock jumps one hour ahead and then returns to normal. What does `LiveTimeMap` do, and how would you notice?
9. Values must now expire after a fixed lifetime. What changes in the code and in the tests?
10. How would you release a new version of this store without risking wrong reads?

## Assumptions

- **Boundary:** A read at exactly the time of a write sees that write.
- **Ties:** When two events for one key share a timestamp, the later call replaces the earlier one. This rule also covers a `set` and a `delete` at the same time.
- **Write order in `TimeMap`:** The order rule applies to each key separately. A write that is earlier than the last write for its key raises `ValueError` and changes nothing.
- **Missing result:** `get` returns `""` for an unknown key, for a time before the first write and for a deleted key. An empty string is also a legal stored value, so `get` alone cannot tell these cases apart. `snapshot` and `history` can.
- **Timestamps:** A timestamp must be an integer that is at least 0. A negative number, a float or a boolean raises `ValueError`. The code has no upper limit.
- **Text:** A key must be a non-empty string, and a value must be a string. Anything else raises `ValueError`. Characters may be any Unicode text, and keys are case-sensitive.
- **Reads change nothing:** A `get` for an unknown key does not create that key.
- **Delete of an absent key:** The delete is still recorded, because a late write may arrive before it in time.
- **Range:** `history` with `start` equal to `end` covers that single time. A `start` greater than `end` raises `ValueError`.
- **Retention boundary:** Time `cutoff` itself stays readable. Any event at the cutoff stays in the history. A cutoff at or below an earlier cutoff removes nothing and returns 0.
- **Threads:** `TimeMap` and `VersionedStore` serve one thread. `LiveTimeMap` serves many threads, and each call acts as one single step.
- **Clock that repeats or steps back:** `LiveTimeMap` uses the larger of the clock's time and the last stamp it gave. Writes to one key with an equal stamp follow the tie rule above, so the later one stays.
- **Bad clock:** A clock result that is not an integer of at least 0 raises `ValueError`. The write is rejected, and nothing changes. An error raised by the clock itself passes through to the caller.
- **Reading the future:** `get_at` accepts a time after the last stamp and returns the newest value. A later write may change that answer. A read at the last stamp may change too, when another write gets the same stamp.
- **Scope of the test plan:** The source text was cut off, so we chose the scope. The plan covers unit tests, a fake clock, random tests, threads, load, and checks during and after release.
