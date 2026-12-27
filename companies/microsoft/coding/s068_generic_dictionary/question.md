# s068: Dictionary with arbitrary key and value types: hashing and storage

**Kind:** coding (spoken in the report) | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite round 2, problem 2, with under 10 minutes left | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Sep 2026). Only a two-sentence mention of this question was available. The report confirms two requests: explain how to hash keys of any type, and explain how to store entries of different lengths. The candidate guessed that the interviewer came from a team that works on hash maps, and nothing confirms this. The class below, its rules, all examples, the variant and the follow-ups were written for this bank, so that the answer can be run and tested.

## Problem

A dictionary must accept keys and values of any type. Explain two things:

1. How do you hash a key when it can be a number, a string, a tuple or something else?
2. How do you store the entries when their keys and values have different lengths?

Then write the class `GenericDictionary`. You may not store the entries in a built-in hash table, such as a `dict` or a `set` in Python.

- `put(key, value)` stores the pair. If the key is already present, the new value replaces the old one.
- `get(key, default=None)` returns the value stored under the key, or `default` when the key is absent.
- `contains(key)` says whether the key is present.
- `remove(key)` deletes the key. It returns `True` when the key was present and `False` otherwise.
- `items()` returns a list of all pairs, in the order of the latest `put` of each key.
- `len(table)` returns the number of keys.

The dictionary keeps its own copy of each key and value in memory that it manages as raw bytes. A caller who later changes a list that was passed in must not change the stored value.

Two more calls report the memory use:

- `live_bytes()` returns the number of bytes that the present entries take, with the bookkeeping kept beside each entry.
- `storage_bytes()` returns the number of bytes held for entries, with any space that removed or replaced entries still take.

## Examples

The source shows no example. All five examples were written for this bank.

**Example 1:** One table holds several types.

| Step | Call | Returns |
|---|---|---|
| 1 | `put("name", [1, 2])` | nothing |
| 2 | `put(42, "a longer value")` | nothing |
| 3 | `put((1, "x"), None)` | nothing |
| 4 | `get("name")` | `[1, 2]` |
| 5 | `get((1, "x"))` | `None` |
| 6 | `contains((1, "x"))` | `True` |
| 7 | `contains("other")` | `False` |
| 8 | `get("other", "none")` | `"none"` |
| 9 | `put(42, b"\x00")` | nothing |
| 10 | `get(42)` | `b"\x00"` |
| 11 | `len(table)` | 3 |
| 12 | `remove("name")` | `True` |
| 13 | `remove("name")` | `False` |

**Example 2:** The keys `1`, `1.0`, `True`, `"1"`, `b"1"` and `(1,)` are six different keys.

**Example 3:** After `value = [1, 2]`, `put("k", value)` and `value.append(3)`, the call `get("k")` returns `[1, 2]`.

**Example 4:** The table is made with `GenericDictionary(lambda data: 7)`, so every key has the same hash. After `put(1, 10)`, `put(2, 20)`, `put(3, 30)` and `remove(2)`, the calls `get(1)`, `get(2)` and `get(3)` return 10, `None` and 30.

**Example 5 (for the variant):** The rule for keys ignores upper and lower case. After `put("Seattle", 1)` and `put("SEATTLE", 2)`, `get("seattle")` returns 2 and `items()` returns `[("Seattle", 2)]`.

## Constraints

- The source states no limits.
- A lookup should take time in proportion to the size of the key and the returned value, on average. It should not depend on the number of entries.
- After every call, `storage_bytes()` is at most `2 * live_bytes() + 1024`.
- The bookkeeping and type marks take at most 64 bytes for an entry whose key and value are `bytes` objects.

## Variants

The source shows no variant. This one was written for this bank.

1. **Caller's own types:** Write `ComparerDictionary(hash_function=hash, equals=...)`, which keeps the caller's objects and does not copy them. The two functions decide which keys are the same, and their defaults follow Python's rules. It has the same `put`, `get`, `contains`, `remove`, `items` and `len`. When an equal key is present, `put` keeps the old key object and replaces its value.

## Follow-ups

The source shows no follow-up. These are likely ones, written for this bank.

1. What goes wrong when a key changes while it is in the dictionary?
2. What rule must connect the hash and the equality test of a custom type?
3. Should `1` and `1.0` be the same key?
4. How do you protect the table from someone who picks keys that collide?
5. What happens to the space of removed entries, and what other ways exist to manage it?
6. How would you store very large values?
7. How would you keep this dictionary on disk?
8. How would you make it safe for many threads?
9. Why not use a ready-made serializer, such as `pickle` or JSON, to turn keys into bytes?

## Assumptions

**Types:**

- A key is `None`, a `bool`, an `int` of any size, a `float`, a `str`, a `bytes` object, or a tuple of these. Tuples may be nested.
- A value may be any of these types, and also a `list` or a `dict` that holds such values.
- Any other type raises `TypeError`, and this covers sets, instances of user classes and instances of subclasses such as a class derived from `str`. A key that is a list or holds a list raises `TypeError` in all calls that take a key.
- An item that contains itself raises `ValueError`. An object that appears twice without a cycle is allowed, and the two places become separate copies.
- A refused `put` changes nothing.
- Nesting may be deep. The tests use 50,000 levels.

**Which keys are equal:**

- Two keys are the same when they have the same type and the same content.
- `0.0` and `-0.0` are the same key, and `items()` shows it as `0.0`. All NaN keys are the same key. Both rules also hold inside tuples.
- A value keeps its exact sign, so a stored `-0.0` comes back as `-0.0`.

**Behavior:**

- A stored `None` value differs from an absent key. `contains` or the `default` argument tells them apart.
- A replacement moves the key to the end of `items()`, because the order follows the latest `put`.
- The table starts with 16 buckets. It doubles when a new key makes it more than three quarters full, so the 13th key causes the first growth. A replacement never causes growth, and the bucket count never shrinks.
- `items()` returns a list made at the time of the call. Later calls do not change it.
- One thread uses the table at a time.

**Variant:**

- With the default rules, `1`, `1.0` and `True` are one key, as in Python. The same NaN object is found again, because the default rule accepts identical objects.
- `items()` promises no order in the variant.
- A removed key and value are no longer referenced by the dictionary.

**Extra interface for the tests (this bank chose these, and they show one design):**

- `GenericDictionary(hash_function=None)` accepts a function from the bytes of a key to an integer. Any integer is allowed, also a negative one. Without a function, the table draws a random one with `make_byte_hash()`.
- `make_byte_hash(rng=None)` returns a function from bytes to an integer from 0 to $2^{61} - 2$. The same seeded `random.Random` gives the same function.
- `to_bytes(item)` and `from_bytes(data)` convert a supported value to bytes and back. `from_bytes` raises `ValueError` on malformed data.
- `bucket_count()` returns the current number of buckets in both classes.
- `INITIAL_BUCKETS` is 16 and `WASTE_ALLOWANCE` is 1024.
