# k037: In-memory database that reports the N most used keys

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** not stated | **Round:** online assessment | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Coinbase interview (Apr 2026). Only the core idea was available. The input format, the full list of operations and the tie rule were not given. The method names, the examples and the choices under Assumptions were written for this bank.

## Problem

You write a small in-memory database that maps a key to a record. A record holds named fields.

Each operation that targets a key adds 1 to the operation count of that key. The count belongs to the key. It does not belong to any single field inside the record.

The database also answers a query for the Top N keys. It returns the keys ordered by operation count, with the highest count first. N is a positive integer.

The source does not list the operations. Practice with this interface in a class named `Database`:

- `set(key, field, value)` stores a string value in a field and replaces the old one.
- `get(key, field)` returns the value, or `None` when it is missing.
- `delete(key, field)` removes the field. It returns `True` when a field was removed and `False` otherwise.
- `operation_count(key)` returns the current count of the key. This call does not change any count.
- `top_n(n)` returns a list of at most `n` keys, ordered by count from high to low. Keys with equal counts come in ascending string order.

## Examples

The source shows no examples. Both examples below were written for this bank.

**Example 1:**

| Call | Returns | Counts after the call |
|---|---|---|
| `set("a", "x", "1")` | `None` | a=1 |
| `set("b", "x", "2")` | `None` | a=1, b=1 |
| `get("b", "x")` | `"2"` | a=1, b=2 |
| `top_n(2)` | `["b", "a"]` | a=1, b=2 |

**Example 2:** This one shows a tie, a miss and a removed record.

| Call | Returns | Counts after the call |
|---|---|---|
| `set("b", "x", "1")` | `None` | b=1 |
| `get("a", "x")` | `None` | a=1, b=1 |
| `top_n(5)` | `["a", "b"]` | a=1, b=1 |
| `delete("b", "x")` | `True` | a=1, b=2 |
| `delete("b", "x")` | `False` | a=1, b=3 |
| `top_n(1)` | `["b"]` | a=1, b=3 |

## Constraints

- The source states only that `n` is a positive integer and that counts belong to keys.
- A key and a field are non-empty strings. A value is any string, including the empty string.
- An invalid argument raises `ValueError` and changes nothing. An `n` of 0, a negative `n` and a `bool` are invalid.
- The source gives no size limits. Ask for them.

## Variants

The source shows no variants. These three were added for practice.

1. **Frequent queries:** `top_n` is called about as often as the other operations. Write `FrequentQueryDatabase` with the same interface and the same answers.
2. **Stored keys only:** Only keys that hold a record are ranked. A `get` or `delete` that finds nothing does not count. A key that loses its last field loses its count. Write this as `StoredKeyDatabase`.
3. **Command list:** Write `run_commands(commands)` for a list of string lists: `["SET", key, field, value]`, `["GET", key, field]`, `["DELETE", key, field]` and `["TOP", n]`. It runs them on a new `Database` and returns one result for each command, with `None` for `SET`. Here `n` is a string of the digits 0 to 9, and its value must be positive. An unknown command or a wrong number of arguments raises `ValueError`.

The bank also has a level-based in-memory database (k012) and a version with per-key locks (k036).

## Follow-ups

The source shows no follow-ups. These are likely ones, written for this bank.

1. How does your answer change when there are millions of keys and `n` is small?
2. What happens when many threads call the database at once?
3. The keys do not fit in memory, or the traffic is spread over many servers. How do you find the Top N?
4. The query should count only the operations of the last hour. What do you change?

## Assumptions

- **Operations:** The database has `set`, `get` and `delete` on one field. The real assessment may have more.
- **What counts:** Every valid `set`, `get` and `delete` adds 1 to its key, including a `get` or `delete` that finds nothing.
- **What does not count:** `top_n` and `operation_count` add nothing. A call that raises `ValueError` adds nothing.
- **Which keys rank:** Every key with a count of at least 1 can appear, even when it holds no record.
- **Removed records:** A key keeps its count after its last field is deleted.
- **Ties:** Equal counts are ordered by key, ascending, in Python string order. Upper case ASCII letters come before lower case ones.
- **Large n:** When `n` is larger than the number of ranked keys, the query returns all of them.
- **Empty database:** `top_n` returns an empty list.
