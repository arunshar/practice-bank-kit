# u135: Key-value store that reads the value at a given time

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: not given | round: onsite coding | reported month: Mar 2026 (last asked 2026-03-20) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Mar 2026). The source gives a full statement, one example, the limits and a note about writes that arrive out of order. This entry started from the same question in the Meta bank (m083). The write rule, the base code, the examples and the text were changed to match this page.

## Problem

Build a store that keeps every value that a key has held, together with the time of each write. Implement a class `TimeMap` with two methods.

1. `set(key, value, timestamp)` stores `value` for `key` at `timestamp`.
2. `get(key, timestamp)` looks at the writes of `key` that happened at `timestamp` or earlier. It returns the value of the latest one. It returns an empty string when there is no such write.

For each key, every `set` has a strictly larger time than the one before it. A `get` may ask about any time.

## Examples

**Example 1 (source):**

| Call | Result |
|---|---|
| `TimeMap()` | none |
| `set("foo", "bar", 1)` | none |
| `get("foo", 1)` | `"bar"` |
| `get("foo", 3)` | `"bar"` |
| `set("foo", "bar2", 4)` | none |
| `get("foo", 4)` | `"bar2"` |
| `get("foo", 5)` | `"bar2"` |

**Example 2 (mine):** A read can come before the first write or name an unknown key. Each key has its own history.

| Call | Result |
|---|---|
| `set("city", "Oslo", 10)` | none |
| `set("city", "Rome", 20)` | none |
| `set("zone", "A", 5)` | none |
| `get("city", 9)` | `""` |
| `get("city", 19)` | `"Oslo"` |
| `get("zone", 9)` | `"A"` |
| `get("town", 9)` | `""` |

## Constraints

These limits come from the source.

- Keys and values have 1 to 100 characters.
- `1 <= timestamp <= 10^7`
- The times of the `set` calls for one key are strictly increasing.

The source gives no limit on the number of calls. I plan for up to $2 \cdot 10^5$ calls, and one key may receive almost all of them.

## Variants

The variants share one class, `VersionedStore`. Its `set` and `get` have the same meaning as in `TimeMap`.

1. **Late writes (source):** `set` may arrive with a time that is earlier than writes already stored for the key. For writes of `"new"` at 20, `"old"` at 10 and `"mid"` at 15, in this call order, a read at 14 gives `"old"` and a read at 19 gives `"mid"`.
2. **Deletes (mine):** `delete(key, timestamp)` makes the key absent from `timestamp` until its next later write. A read in that span returns the empty string.
3. **History (mine):** `history(key, start, end)` returns the events of the key from time `start` to time `end`, both included. Each event is a pair `(timestamp, value)` in time order, and the value is `None` for a delete.
4. **Retention (mine):** `drop_before(cutoff)` frees events that no call at `cutoff` or later can need. It returns the number of events removed. After that, calls that name a time before the cutoff are rejected.

## Follow-ups

The source suggests the first one as practice. The others are mine.

1. Write the lookup inside `get` yourself, without help from a library. What does your loop guarantee at each step?
2. How would you make the store safe for many threads?
3. What changes when many late writes arrive for one long history?
4. How would you store a history that does not fit in memory?
5. How would you spread the store over many machines?
6. Most reads ask for the newest value. Can you make them faster?

## Assumptions

- **Boundary:** A read at exactly the time of a write sees that write.
- **Write order in `TimeMap`:** The rule applies to each key separately. A write that is not later than the last write of its key raises `ValueError` and changes nothing. An equal time is therefore rejected too.
- **Ties in `VersionedStore`:** When two events of one key share a time, the later call replaces the earlier one. This rule also covers a `set` and a `delete` at the same time.
- **Missing result:** `get` returns `""` for an unknown key, for a time before the first write and for a deleted key. A `get` for an unknown key does not create that key.
- **Timestamps:** The source starts at 1, and this bank also accepts 0. A negative number, a float or a Boolean raises `ValueError`. The code has no upper limit.
- **Text:** A key must be a non-empty string, and a value must be a string. Anything else raises `ValueError`. This bank also accepts an empty value, so `get` alone cannot tell it from a missing one. Lengths above 100 are not checked. Keys are case-sensitive.
- **Delete of an absent key:** The delete is still recorded, because a late write may arrive with an earlier time.
- **Range:** A `start` greater than `end` raises `ValueError`. Equal ends cover that single time.
- **Retention boundary:** The cutoff time itself stays readable, and an event exactly at the cutoff stays in the history. A cutoff at or below an earlier cutoff removes nothing and returns 0.
- **Threads:** The code serves one thread.
