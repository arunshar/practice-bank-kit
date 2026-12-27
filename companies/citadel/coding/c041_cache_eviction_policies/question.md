# c041: LRU cache, LFU cache, then a cache with its own eviction rule

**Kind:** coding (topic trees, tries and linked lists). **Roles:** SWE. **Level:** not stated. **Round:** Citadel Securities phone screen, 60 minutes. **Reported month:** not stated. **Mentions:** 1. **Source:** a reported Citadel interview (month not stated).

Only a short summary of this question was available, and its last sentence was cut off. The three parts and the grading note come from the source. The method names, the exact rules and all examples were written for this bank.

## Problem

Build three caches in one session. Each cache holds at most `capacity` keys. When a new key does not fit, the cache first removes one stored key.

All three caches share these calls:

- `get(key, default=None)` returns the stored value and counts as one use of the key. It returns `default` when the key is not stored.
- `put(key, value)` stores a new key or overwrites the value of a stored key. Both cases count as one use.
- `len(cache)` returns the number of stored keys.
- `key in cache` tells whether a key is stored. It does not count as a use.

The parts differ only in which key leaves:

1. **`LRUCache(capacity)`:** The key whose latest use is oldest leaves (least recently used).
2. **`LFUCache(capacity)`:** The key with the fewest uses leaves (least frequently used). When several keys tie, the one whose latest use is oldest leaves.
3. **`CustomCache(capacity, choose_victim)`:** The caller supplies the eviction function. The cache calls `choose_victim(entries)` when a key must leave, and the function returns the key to remove.

`entries` is a tuple with one `Entry` per stored key. An `Entry` has the fields `key`, `value`, `use_count`, `inserted_at` and `last_used_at`. The two times are values of a clock that starts at 0 and goes up by 1 with each use of any key.

The interviewer grades how cleanly each part reuses the structure of the part before it. Plan the shared code before you write part 1.

The practice file lists the shared signatures once, in a parent class named `Cache`. The tests use only the public cache names, so you may choose a different class layout.

## Examples

All examples are additions for this bank. The source showed none.

**Example 1:** `LRUCache(2)`

| Call | Result | Stored keys after the call |
|---|---|---|
| `put("A", 1)` | | A |
| `put("B", 2)` | | A, B |
| `get("A")` | 1 | A, B |
| `put("C", 3)` | | A, C |
| `get("B")` | None | A, C |
| `get("A")` | 1 | A, C |
| `get("C")` | 3 | A, C |

**Example 2:** `LFUCache(2)`

| Call | Result | Stored keys after the call |
|---|---|---|
| `put("A", 1)` | | A |
| `put("B", 2)` | | A, B |
| `get("A")` | 1 | A, B |
| `put("C", 3)` | | A, C |
| `get("B")` | None | A, C |
| `get("C")` | 3 | A, C |
| `put("D", 4)` | | C, D |
| `get("A")` | None | C, D |
| `get("C")` | 3 | C, D |
| `get("D")` | 4 | C, D |

Before `put("D", 4)`, keys A and C both have 2 uses. The latest use of A is older, so A leaves.

**Example 3:** The same calls can end differently. Take capacity 2 and the calls `put("A", 1)`, `get("A")`, `put("B", 2)`, `put("C", 3)`. `LRUCache` ends with B and C. `LFUCache` ends with A and C.

**Example 4:** `CustomCache(2, choose_victim)`, where the function picks the entry with the smallest value

| Call | Stored keys after the call |
|---|---|
| `put("A", 5)` | A |
| `put("B", 1)` | A, B |
| `put("C", 3)` | A, C |
| `put("D", 4)` | A, D |

## Constraints

The source states no limits. This bank uses the following ones.

- `0 <= capacity <= 100000`
- There are up to 200000 calls.
- Keys are hashable. Values can be any object, including `None`.
- Aim for `get` and `put` in constant time on average in parts 1 and 2.

## Variants

The source shows no variants. This one is an addition.

1. **Score per key:** Calling a function on every stored entry is slow when the cache is large. Write `ScoredCache(capacity, score)`, where `score(entry)` returns a number for one entry. The key with the lowest score leaves, and a tie goes to the key whose latest use is oldest. The score depends only on the entry, so it changes only when that key is used. With `score(entry) = entry.value`, the calls of example 4 give the same stored keys (example 5).

## Follow-ups

The source shows no follow-ups. These are additions for practice.

1. **Composition:** Would you pass a policy object to one cache class, or use subclasses? What are the trade-offs?
2. **Threads:** How do you make the cache safe when many threads call it?
3. **Expiry:** How do you add a time to live for each key?
4. **Old favorites:** In an LFU cache, a key that was popular long ago can stay forever. How do you fix this?
5. **Sizes:** How does the design change when entries have different sizes and the limit is total bytes?
6. **C++:** Which standard containers would you use for part 1?

## Assumptions

- **Source detail:** Only a listing summary was visible. It did not give the signature of the eviction function or the LFU tie rule, so both are choices of this bank.
- **Eviction function:** It takes all stored entries and returns one stored key. The entries are ordered from the oldest latest use to the newest one. So `min(entries, key=...)` breaks a tie in favor of the older entry.
- **When it is called:** The function is called once for each `put` of a new key into a full cache. It is never called with an empty tuple.
- **New key:** The victim is chosen before the new key joins. So the new key never evicts itself, and the function does not see it.
- **Use count:** A stored key starts with 1 use. Each later hit or overwrite adds 1. A key that leaves and comes back starts again at 1.
- **Clock:** Each successful `get` and each `put` that stores something adds 1 to the clock. A missed `get` and a membership test change nothing. No two keys share a `last_used_at` value, so recency has no ties.
- **Insert time:** An overwrite keeps the old `inserted_at`.
- **Capacity 0:** This is legal. Such a cache never stores anything.
- **Exactly full:** A cache with `capacity` keys evicts nothing until another new key arrives. An overwrite never evicts.
- **Bad capacity:** A negative number, a bool or a value that is not an integer raises `ValueError`. The upper limit is not checked.
- **Bad rule:** An object that cannot be called raises `TypeError` when the cache is built.
- **Bad choice:** If `choose_victim` returns something that is not a stored key, `put` raises `ValueError`. An error raised inside the function reaches the caller. The cache stays unchanged in both cases.
- **Bad score:** A score that is a bool, NaN or not an `int` or `float` raises `ValueError`, and the cache stays unchanged. Infinite scores are legal.
- **Reentry:** `choose_victim` and `score` must not call the cache that is calling them. This is not checked.
- **Threads:** One thread uses the cache in the base problem.
