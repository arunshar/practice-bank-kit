# e005: Timestamped key-value store with delete and restore

- **Kind:** coding
- **Topic:** binary search on index and on answer
- **Difficulty:** untagged in the source
- **Roles:** SWE
- **Level:** not stated
- **Round:** online assessment, 240 minutes
- **Reported month:** not shown
- **Mentions:** 2 (low frequency)
- **Source:** a reported Perplexity interview (month not shown)

Only a short summary and a listing title were available. The summary reports set, get and delete with timestamps, a later part that adds restore, and a bank account story for the same assessment. The title calls the task a time-based key-value store and says that it is the final part of the assessment. The method signatures, exact rules, examples, limits and follow-ups below are ours, so the real assessment may differ.

## Problem

Build an in-memory key-value store that remembers its past. Every operation names a time. Implement a class `TimestampedStore` in two parts.

**Part 1: set, get and delete**

1. `set(key, value, timestamp)` makes `key` hold `value` from `timestamp` onward.
2. `get(key, timestamp)` returns the value that `key` held at `timestamp`. It returns `None` when the key was absent then.
3. `delete(key, timestamp)` makes `key` absent from `timestamp` onward. It returns `True` when the key was present just before the call, and `False` otherwise.

**Part 2: restore**

4. `restore(timestamp, restore_to)` makes the whole store at `timestamp` equal to what it was at the earlier time `restore_to`. Keys that were deleted since then come back, and keys that were created since then disappear.

A restore changes the store from `timestamp` onward. It does not erase the past, so a read about any time before `timestamp` gives the same answer as it did before the restore.

The calls that change the store arrive in time order. A `get` may ask about any time.

## Examples

All examples are ours, because the source shows none.

**Example 1:** Reads see the value of their own time, before and after a delete.

| Call | Result |
|---|---|
| `set("city", "Oslo", 10)` | none |
| `set("city", "Rome", 20)` | none |
| `delete("city", 30)` | `True` |
| `delete("city", 31)` | `False` |
| `get("city", 9)` | `None` |
| `get("city", 10)` | `"Oslo"` |
| `get("city", 29)` | `"Rome"` |
| `get("city", 30)` | `None` |

**Example 2:** A restore brings back one key, removes another and keeps the past readable.

| Call | Result |
|---|---|
| `set("a", "1", 1)` | none |
| `set("a", "2", 5)` | none |
| `set("b", "9", 6)` | none |
| `delete("a", 7)` | `True` |
| `restore(10, 5)` | none |
| `get("a", 10)` | `"2"` |
| `get("b", 10)` | `None` |
| `get("a", 8)` | `None` |
| `get("b", 9)` | `"9"` |

**Example 3:** A restore can aim at a time that is itself the result of a restore.

| Call | Result |
|---|---|
| `set("x", "old", 1)` | none |
| `set("x", "new", 2)` | none |
| `restore(3, 1)` | none |
| `set("x", "newer", 4)` | none |
| `restore(5, 3)` | none |
| `get("x", 5)` | `"old"` |
| `get("x", 4)` | `"newer"` |

## Constraints

The source states no limits. These are our working limits.

- There are at most $2 \times 10^5$ calls that set, read or delete.
- Keys and values are strings of at most 100 characters.
- Timestamps are integers from 0 to $10^9$.
- One key may receive almost all of the writes, so a read should stay fast on a long history.
- In the base problem, the number of restores times the number of keys is at most $10^6$.

## Variants

1. **Bank account story (reported):** The same assessment also appears as a bank account task with account queries and records that are inserted out of time order. The summary cuts off its final part, so that part is unknown. Our version is a class `BankLedger`.
   - `add_record(account, amount, timestamp)` stores one signed change to the account. Records may arrive in any time order.
   - `balance(account, timestamp)` returns the sum of all stored records with a time at or before `timestamp`.
   - `records(account, start, end)` returns the pairs `(timestamp, amount)` with times from `start` to `end`, both included, in time order.
2. **Any arrival order with restore (ours):** Implement `BackfillStore` with the methods `set`, `get`, `delete` and `restore`, where calls that change the store may name times in any order. The answer to a read is what you would get by applying all calls received so far in order of their timestamps. Here `delete` returns nothing, because a later call can change what was present. A restore should not get slower when the store has more keys.

The source has one more framing: its listing title places the time-based store as the final part of the assessment. That framing does not change the task.

## Follow-ups

The source shows no follow-ups. These are ours.

1. What does a restore cost when the store has millions of keys, and can you make it cheaper?
2. Long chains of restores can slow down some designs. How would you put a limit on the read cost?
3. How would you add values that expire after a time to live, and what should a restore do with them?
4. How do you stop the history from growing forever?
5. How would you make the store safe for many threads?
6. How would the store survive a crash?
7. How would you undo a restore?

## Assumptions

- **Boundary:** A read at exactly the time of a change sees that change.
- **Ties:** Calls that share a timestamp take effect in the order in which they were made. A read at that time sees the result of the last one.
- **Order in `TimestampedStore`:** The rule covers the whole store, because a restore touches every key. A `set`, `delete` or `restore` earlier than the latest accepted change call raises `ValueError` and changes nothing. An equal time is allowed.
- **Which calls count for the order:** An accepted `delete` that returns `False` counts, and so does a `restore` that changes nothing. A `get` does not count.
- **Restore target:** `restore_to` must not be after `timestamp`, or the call raises `ValueError`. When both are equal, the store keeps its contents. A time before the first write restores an empty store.
- **What a restore reads:** It uses the state after every change at time `restore_to`, including the last one that shares that time.
- **Late data in `BackfillStore`:** A late write before `restore_to` also shows up after the restore, because all calls are applied in time order. A late write between `restore_to` and the restore is hidden from the restore time onward.
- **Missing result:** `get` returns `None` for an unknown or absent key. The empty string is a legal value and is different from `None`.
- **Future reads:** A `get` after the last change returns the current value.
- **Input checks:** A key or account must be a non-empty string, and a value must be a string. A timestamp must be an integer of at least 0. An amount must be a nonzero integer in the smallest money unit. A boolean is not accepted as an integer. Anything else raises `ValueError`.
- **Ledger rules:** An unknown account has a balance of 0 and no records. A balance may be negative, because a late deposit can still arrive. Records at the same time all count, and `records` lists them in the order in which they were added. A `start` after `end` raises `ValueError`.
- **Expiry:** Values do not expire in the base problem, because the summary does not mention it.
- **Threads:** The base code serves one thread.
