# m083: Key-value store with timestamped reads

- **Kind:** coding
- **Topic:** binary search on index and on answer
- **Difficulty:** medium (our estimate from the standard problem)
- **Roles:** not stated
- **Level:** not stated
- **Round:** not stated
- **Reported month:** not stated
- **Mentions:** 1
- **Source:** a reported Meta interview (month not stated)

Only a title was available for this question. The statement below follows the well-known public form of the problem (LeetCode 981), restated in new words. The examples, variants, follow-ups and input checks are ours, so a real interviewer may ask for something different.

## Problem

Build a store that remembers every value a key has held, together with the time of each write. Implement a class `TimeMap` with two methods.

1. `set(key, value, timestamp)` records that `key` holds `value` from `timestamp` onward.
2. `get(key, timestamp)` looks at the writes for `key` whose time is less than or equal to `timestamp`. It returns the value from the latest of those writes. It returns the empty string when no such write exists.

A read may ask about any time, including a time in the middle of the history or after the last write. For one key, the write times arrive in order and never go down.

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
- Timestamps are integers from 0 to $10^7$.
- One key may receive almost all of the writes, so a read should stay fast on a long history.

## Variants

All variants are ours. They share one class, `VersionedStore`, which has the same `set` and `get` meaning as `TimeMap`.

1. **Late writes:** `set` may arrive with a timestamp that is earlier than writes already stored for the key.
2. **Deletes:** `delete(key, timestamp)` makes the key absent from `timestamp` until its next later write. A read in that span returns the empty string.
3. **History:** `history(key, start, end)` returns the events for the key with times from `start` to `end`, both included. Each event is a pair `(timestamp, value)` in time order, and the value is `None` for a delete.
4. **Point-in-time view:** `snapshot(timestamp)` returns a dictionary with every key that is present at that time and its value.
5. **Retention:** `drop_before(cutoff)` frees events that no read at `cutoff` or later can need. It returns the number of events removed. After it runs, calls that name a time before the cutoff are rejected.

## Follow-ups

All follow-ups are ours.

1. How would you make the store safe for many threads?
2. What changes when many late writes arrive for one long history?
3. How would you store a history that does not fit in memory?
4. How would you spread the store over many machines, and what happens to a key with very heavy traffic?
5. Where do the timestamps come from, and what goes wrong when machine clocks disagree?
6. Can a read be faster than the version you wrote?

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
- **Threads:** The base code serves one thread.
