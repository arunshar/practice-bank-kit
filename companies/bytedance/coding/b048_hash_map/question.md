# b048: Build a hash map from scratch

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE (backend, TikTok) | **Level:** intern, new graduate | **Round:** second onsite round | **Reported month:** Sep 2026 (interview between Apr and Jun 2026) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported ByteDance interview (Sep 2026). Only a short summary of this question was available. The report confirms only that the task was to design a hash map. The rules for the three calls, the limits and the console form come from the source's reconstruction of the problem, and the report does not confirm them.

## Problem

Write a class `MyHashMap` that maps integer keys to integer values. You may not store the data in a built-in hash table, such as a `dict` or a `set` in Python. Plain lists are fine.

- `put(key, value)` stores the pair. If the key is already present, the new value replaces the old one.
- `get(key)` returns the value stored under the key, or `-1` when the key is absent.
- `remove(key)` deletes the key and its value. It does nothing when the key is absent.

Each call should take $O(1)$ time on average.

The tests of this bank also use a few extra members. They are listed in the last section, because they show one design. Plan your own design before you read them.

**Console form:** The first line holds the number of calls $q$. Each of the next $q$ lines is `put key value`, `get key` or `remove key`. The program prints one line for each `get`. The function here is `run_commands(text)`, which returns the output as one string.

## Examples

The source shows no example. All three examples below were written for this bank.

**Example 1:** An update replaces the value, and removing a key twice is harmless.

| Step | Call | Returns |
|---|---|---|
| 1 | `put(5, 50)` | nothing |
| 2 | `put(21, 210)` | nothing |
| 3 | `get(5)` | 50 |
| 4 | `get(8)` | -1 |
| 5 | `put(5, 55)` | nothing |
| 6 | `get(5)` | 55 |
| 7 | `remove(5)` | nothing |
| 8 | `get(5)` | -1 |
| 9 | `get(21)` | 210 |
| 10 | `remove(5)` | nothing |
| 11 | `get(21)` | 210 |

**Example 2:** Every key collides. The map gets a hash function that returns 7 for every key, as in `MyHashMap(lambda key: 7)`. After `put(1, 10)`, `put(2, 20)`, `put(3, 30)` and `remove(2)`, the calls `get(1)`, `get(2)` and `get(3)` return 10, -1 and 30.

**Example 3:** The console input is

```text
6
put 1 10
get 1
put 1 11
get 1
remove 1
get 1
```

and the output is

```text
10
11
-1
```

## Constraints

- There are at most $10^4$ calls.
- $0 \le \text{key}, \text{value} \le 10^6$
- Each call takes $O(1)$ time on average.

## Variants

The source shows no variant. These three were written for this bank, and each class offers the same `put`, `get` and `remove`.

1. **Open addressing:** `LinearProbingHashMap(hash_function=None)` keeps one flat array with at most one pair in each slot. A collision moves the search to the next slot, and the last slot is followed by slot 0. A deletion must not break later searches and must leave no marker behind. The array starts with 16 slots and doubles when a new key makes it more than half full.
2. **No long pause:** `IncrementalHashMap(hash_function=None)` uses the same buckets and the same growth rule as the base map. It spreads the work of a resize over later calls, so one call moves the keys of at most two old buckets.
3. **Small key range:** `DirectAddressMap()` uses the bound on the keys and needs no hash function.

## Follow-ups

The source shows no follow-up. These are likely ones, written for this bank.

1. How does separate chaining compare with open addressing?
2. How do you choose the load limit, and what does a resize cost?
3. One `put` in a while is slow because of a resize. How do you remove that pause?
4. What happens when someone picks keys that all collide?
5. Should the table shrink after many removals?
6. How would you support strings or other key types?
7. How can a caller tell a missing key from a stored value of `-1`?
8. How would you make the map safe for many threads?
9. How would you iterate over the keys in insertion order?

## Assumptions

**Keys and values:**

- A key or value outside 0 to $10^6$, or one that is not a plain integer, raises `ValueError`. This applies to all three calls, and `True` and `1.0` are refused too. Both ends of the range are legal.
- A refused call changes nothing.
- `-1` is never a legal value, so a result of `-1` means that the key is absent.
- The limit of $10^4$ calls is a promise about the input, and the class does not enforce it.

**Resizing (the source states no rule):**

- A chaining map with $m$ buckets doubles when it holds more than $3m/4$ keys. With 16 buckets, 12 keys do not cause growth and the 13th does.
- The open addressing map doubles when it holds more than half as many keys as slots. With 16 slots, 8 keys do not cause growth and the 9th does.
- Replacing a value adds no key, so it never causes growth.
- The table does not shrink.
- In the incremental map, `bucket_count()` reports the new table as soon as a move starts. Every valid call, including `get`, moves up to two old buckets.

**Average time:**

- "Average" means the expected time over the random choice of the hash function, for calls chosen without knowledge of that choice. The time of a resize is amortized, which means that it is shared over the calls that led to it.

**Console form:**

- Blank lines and extra spaces are skipped. Call names are in lower case.
- Numbers use only the ten ASCII digits. A sign, a decimal point or a digit from another script raises `ValueError`.
- A wrong call count, an unknown call or a wrong number of arguments raises `ValueError`.
- The output has no newline at the end. It is an empty string when there is no `get`.

## Extra interface for the tests

This bank chose these members, and the source does not ask for them.

- `MyHashMap(hash_function=None)` accepts an optional function from a key to an integer. The bucket index is that integer modulo the number of buckets. When no function is given, the map draws one at random with `make_universal_hash()`.
- `make_universal_hash(rng=None)` returns a random function $h(k) = (ak + b) \bmod p$ with $a \ne 0$ and $p = 2^{61} - 1$. The same seeded `random.Random` gives the same function.
- `len(table)` returns the number of stored keys.
- `bucket_count()` returns the current number of buckets. A new map has 16 buckets, and the count doubles when a new key makes the map more than three quarters full.
