# c038: Key-value store that reads the past

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE intern | **Level:** intern | **Round:** phone screen with a single problem, 45 min | **Reported month:** not stated | **Mentions:** 1 (single report)

**Source:** a reported Citadel interview (month not stated).

**What was available:** Only a title and a two-line summary were visible, and the summary was cut off. The summary gives the task in the first paragraph below. The exact method names, the examples, the constraints, the variants and the follow-ups are written for this bank.

## Problem

Build an in-memory store in which every value is saved under a key together with a timestamp. A read names a key and a time. It returns the newest value that was written for that key at or before that time.

Implement the class `TimeKeyedStore` with two methods:

- `set(key, value, timestamp)` saves the value for the key at that timestamp.
- `get(key, timestamp, default="")` returns the value of the key with the largest saved timestamp that is not after the given one. It returns `default` when the key has no such value.

For one key, the timestamps of successive `set` calls never go down. Different keys are independent of each other.

## Examples

The source showed no examples. All of these are written for this bank.

**Example 1:** a basic history

```text
set("ACME", "101.5", 10)
set("ACME", "102.0", 20)
get("ACME", 10)   -> "101.5"
get("ACME", 15)   -> "101.5"
get("ACME", 20)   -> "102.0"
get("ACME", 999)  -> "102.0"
get("ACME", 9)    -> ""
get("OTHER", 20)  -> ""
```

**Example 2:** two writes at the same time

```text
set("k", "a", 5)
set("k", "b", 5)
get("k", 5)  -> "b"
get("k", 4)  -> ""
```

**Example 3:** a stored empty string and a missing value

```text
set("note", "", 3)
get("note", 3, "missing")  -> ""
get("note", 2, "missing")  -> "missing"
```

## Constraints

The source states none. This bank uses these:

- There are up to 200,000 calls in total, and all of them may use the same key.
- Keys and values are strings, and either may be empty.
- Timestamps are integers of at least 0, with no upper limit.
- Reads can come in any order of time and can be mixed with writes.
- Everything fits in memory, and one thread uses the store.

## Variants

The source shows no variants. These four are practice variants written for this bank.

1. **Late writes:** The timestamps for a key can arrive in any order. Implement `AnyOrderTimeKeyedStore` with the same `set` and `get`. After `set("k", "new", 20)` and `set("k", "old", 10)`, `get("k", 15)` returns `"old"` and `get("k", 25)` returns `"new"`.
2. **Range of history:** Add `history(key, start, end)` to both stores. It returns the saved `(timestamp, value)` pairs from `start` to `end`, with both ends included, in order of time. In Example 1, `history("ACME", 10, 19)` returns `[(10, "101.5")]`.
3. **Deletes:** Implement `RetentionTimeKeyedStore`, which adds `delete(key, timestamp)` to `set` and `get`. The key has no value from that time until a later `set`, and reads of earlier times still see the old value. After `set("k", "a", 1)`, `delete("k", 5)` and `set("k", "b", 9)`, reads at 4, 5, 8 and 9 return `"a"`, `""`, `""` and `"b"`.
4. **Retention:** Add `discard_before(horizon)` to `RetentionTimeKeyedStore`. The caller promises not to read before the horizon again, so the store can free old records. Reads at or after the horizon must give the same answers as before. With writes at 1, 5 and 9 and a horizon of 7, the record at 1 goes away, but `get` at 7 still returns the value written at 5.

## Follow-ups

The source shows no follow-ups. These are likely ones, written for this bank.

1. Most reads ask for the current value. How do you make them faster?
2. Many threads read while a few threads write. What do you change?
3. The history no longer fits in memory. How do you store it on disk?
4. A price is corrected later. How can a backtest see only what was known at the time?
5. How would you spread the store over several machines?

## Assumptions

- **Method names:** The title mentions a set and a read before a timestamp, so this bank names the methods `set` and `get`.
- **Order of writes:** The source does not say whether times arrive in order. The base class assumes that they never go down for one key, and it raises `ValueError` for an earlier time. Variant 1 removes this assumption.
- **No match:** The source does not give a return value. This bank returns the empty string, and the optional `default` argument tells a missing value apart from a stored empty string.
- **Exact time:** A value written at time `t` is visible to a read at time `t`.
- **Equal timestamps:** The later call replaces the earlier one for the same key and time. This holds for `set` and `delete` in every class, so one record exists per key and time.
- **Future reads:** A read after the last write returns the last value.
- **Bad input:** A timestamp that is a bool, not an integer or below 0 raises `ValueError`. A key or a value that is not a string also raises `ValueError`. A rejected call changes nothing.
- **Range ends:** Both ends of `history` are included, so `start == end` can return one pair. A `start` greater than `end` raises `ValueError`. An unknown key gives an empty list.
- **Deleting nothing:** `delete` on an unknown key is allowed. Its time still counts for the order of later calls on that key.
- **After a discard:** A read or a write with a timestamp below the largest horizon so far raises `ValueError`, also for a new key. A timestamp equal to the horizon is allowed. A smaller horizon than an earlier one does nothing and returns 0.
- **What a discard counts:** For each key, `discard_before` removes the records that are older than the newest record at or before the horizon. It also removes that newest record when it is a deletion, because a missing record gives the same answer. It returns the number of removed records, where a value and a deletion each count as one.
