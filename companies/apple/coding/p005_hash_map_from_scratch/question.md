# p005: Hash map from scratch with bounded resize delay

**Kind:** coding (C01). **Roles:** SWE, including one Senior ASE Core Services report. **Level:** senior in one report, otherwise untagged. **Round:** phone screen and onsite system design, plus a spoken discussion in one phone-screen report. **Reported month:** Aug 2026, with a second report posted in May 2026. **Difficulty:** medium. **Mentions:** 2.

**Source:** a reported Apple interview (Aug 2026). That page gave the class interface and a long discussion. The May 2026 report gave a short spoken prompt with no code, and it gave no hint and no solution.

## Problem

Write a generic key-value map without using the language's own hash map or set. Name the class `MyHashMap` and support these calls:

- `put(key, value)` stores the pair, or replaces the value when the key is already there.
- `get(key)` returns the stored value. It returns `None` when the key is absent.
- `remove(key)` deletes the key. It does nothing when the key is absent.
- `contains_key(key)` says whether the key is present.
- `size()` returns the number of keys.

The interviewer wants two results. The first is code that runs correctly. The second is a discussion of what happens when two different keys land in the same place, with at least two ways to handle it and their trade-offs.

For testing, the bank also asks for `capacity()`, which returns the current table length, and for `bucket_index(hash_value, capacity)`, which returns the table position for a hash value.

## Examples

The source shows no worked example of the calls. Examples 1, 2, 4 and 5 are mine. The hash values in example 3 come from the source.

**Example 1 (mine):**

| Call | Result |
|---|---|
| `put("apple", 3)` | |
| `put("pear", 5)` | |
| `get("apple")` | 3 |
| `put("apple", 7)` | |
| `get("apple")` | 7 |
| `size()` | 2 |
| `remove("pear")` | |
| `contains_key("pear")` | False |
| `get("pear")` | None |
| `remove("pear")` | |
| `size()` | 1 |

**Example 2 (mine, null values):** after `put(None, "x")` and `put("k", None)`, `get(None)` returns `"x"`. `get("k")` returns `None`, but `contains_key("k")` is True. `contains_key("other")` is False.

**Example 3 (data from the source):** the hash values `0x00010000`, `0x00020000` and `0x00030000` all give 0 modulo 16. `bucket_index` with capacity 16 must place these three values in three different positions.

## Constraints

- Each call should take $O(1)$ time on average.
- The table must grow as keys are added, so that calls stay fast.
- The source gives no limit on the number of keys or calls.
- The map serves one thread at a time.

## Variants

1. **Bounded delay (from the source, class interface mine):** growing the table normally moves every entry in one call, and that call is slow. Write `SteadyHashMap` with the same calls, in which no single call moves more than `MAX_MOVED_PER_CALL` = 4 entries. `last_moved()` returns the number of entries that the latest `put` or `remove` moved.
   - **Example 4 (mine):** the capacity starts at 16. The put of the 13th key makes the capacity 32 and moves nothing. The next 12 new keys move 13 old entries in total, with at most 4 in one call. The put of the 25th key makes the capacity 64.
2. **Second collision design (from the source):** write `FlatHashMap` with the same calls. It keeps every entry inside flat arrays and uses no list or node per position. Long runs of puts and removes must not fill the table or hang.
3. **Fixed integer map (from the source, which compares it to LeetCode 706):** write `MyIntMap` with `put`, `get` and `remove`. Keys and values are integers from 0 to 1,000,000, and `get` returns -1 for an absent key. One Wallet team phone screen used the standard LeetCode prompt in CoderPad.
   - **Example 5 (mine):** after `put(4, 40)` and `put(9, 0)`, `get(4)` is 40, `get(9)` is 0 and `get(5)` is -1.
4. **Spoken version (from the source, May 2026):** explain how a hash map works inside, with a focus on what happens during a resize. No code was reported for this version.

## Follow-ups

The first four come from the source as questions. The next three come from its discussion notes. The last two are mine.

1. A resize causes a latency spike. How do you put a limit on it?
2. How do you resize while the service keeps running?
3. Compare your designs on throughput, latency, code complexity and memory.
4. What are the main data structures, and what are the average and worst-case costs?
5. When would you pick each collision design?
6. Why is the hash value modulo the capacity not enough, and should the capacity be a power of two or a prime?
7. What changes when many threads use the map, or when callers need ordered iteration?
8. An attacker chooses the keys. What can go wrong?
9. Should the table ever shrink?

## Assumptions

1. Keys are any hashable Python objects. An unhashable key raises `TypeError` and changes nothing.
2. Two keys are the same when they are the same object or compare equal. So `1` and `1.0` are one key, and a NaN object can find itself. This matches Python's `dict`.
3. `None` is allowed as a key and as a value. Only `contains_key` tells a stored `None` from an absent key.
4. Each generic class takes an optional starting capacity, and the default is 16. It must be a positive power of two. Any other value raises `ValueError`, and this includes `True`. `bucket_index` checks its capacity in the same way.
5. `MyHashMap` and `SteadyHashMap` double the capacity right after an insert makes the size greater than 0.75 of the capacity. A load of exactly 0.75 does not grow. So 12 keys fit in 16 positions, and the 13th key causes growth.
6. `FlatHashMap` keeps the size at or below 0.5 of the capacity. Without removes, 8 keys fit in 16 positions, and the 9th key causes growth. After removes, a new key may cause growth at a lower size. A table that never holds more than one key keeps its starting capacity of 16.
7. Overwriting a value never causes growth. No table shrinks.
8. In `SteadyHashMap`, `put` and `remove` may move entries, even when the key is absent or already stored. `get` and `contains_key` move nothing and leave `last_moved()` unchanged. The new entry of a `put` does not count as moved.
9. A growth must finish moving old entries before the next growth starts. `capacity()` returns the length of the newest table.
10. The limit of 4 counts moved entries. The cost of allocating the new array is a separate point for discussion.
11. `MyIntMap` raises `ValueError` for a number outside the range or for a value that is not an `int`. This includes `True`.
12. Iteration order is not part of the task.
