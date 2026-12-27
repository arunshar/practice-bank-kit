# l022: Set of strings with O(1) insert, remove and random pick

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** Staff | **Round:** phone screen, after three behavioral questions | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Oct 2026). The candidate described the task as LeetCode 380 with strings in place of integers. The approach panel was collapsed, and the source shows no examples, no limits and no follow-ups.

## Problem

Design a collection of distinct strings with three operations. The class is `RandomizedSet`.

- `insert(val)` adds the string `val`. It returns `True` if the string was added and `False` if the string was already there.
- `remove(val)` takes the string `val` out. It returns `True` if the string was removed and `False` if the string was not there.
- `getRandom()` returns one string from the current collection. Every current string must have the same chance of being picked. The collection does not change.

Each operation must run in O(1) time on average.

## Examples

The source shows no examples. All of these are mine.

One `RandomizedSet` receives these calls in order.

| Call | Result | Collection afterwards |
|---|---|---|
| `insert("ann")` | `True` | ann |
| `insert("bob")` | `True` | ann, bob |
| `insert("ann")` | `False` | ann, bob |
| `getRandom()` | `"ann"` or `"bob"`, each with probability 1/2 | ann, bob |
| `remove("cat")` | `False` | ann, bob |
| `remove("ann")` | `True` | bob |
| `getRandom()` | `"bob"` | bob |
| `remove("bob")` | `True` | empty |
| `insert("ann")` | `True` | ann |

## Constraints

- Every operation takes O(1) time on average.
- The values are strings. The source gives no limit on their length, on their characters or on the number of calls.

## Variants

1. **Strings in place of integers:** This is the only change that the candidate reported, and it is the base problem above.
2. **Duplicates allowed:** A list of problem titles in the source names a form with duplicate strings. Only that title was available, and the question page describes the form without duplicates. The rules here follow LeetCode 381. The class is `RandomizedMultiset`, and it may hold several copies of one string.
   - `insert(val)` adds one more copy each time. It returns `True` only if no copy was there before the call.
   - `remove(val)` takes out one copy. It returns `False` if there was no copy.
   - `getRandom()` picks each copy with the same chance. With the copies a, a and b, it returns `"a"` with probability 2/3. This example is mine.

## Follow-ups

The source shows none. These are mine, and I chose them because LinkedIn reports say that coding follow-ups often turn to concurrency and scale.

1. How do you make the collection safe when many threads call it? The class is `SharedRandomizedSet`, with the same three operations as `RandomizedSet`.
2. The strings can be very long. Is the time still O(1)?
3. Which calls can be slow, given that the bound is only an average?
4. How would you return `k` different random strings in one call?
5. How would you pick each string in proportion to a weight?
6. The collection no longer fits on one machine. How do you keep the pick uniform?

## Assumptions

- **Duplicates:** The base problem rejects a string that is already there, as the question page says. Ask the interviewer which form applies.
- **Equality:** Two strings are equal only when Python's `==` says so. Case, spaces and accents all count, and nothing is trimmed or normalized. The empty string is a valid value.
- **Wrong type:** A value that is not a string raises `ValueError` in `insert` and in `remove`, and the collection does not change.
- **Empty collection:** `getRandom()` raises `ValueError`, because there is nothing to return. LeetCode 380 promises that this call never happens, and the source does not mention it.
- **Random source:** The constructor takes an optional `random.Random` object named `rng`, so that a test can repeat its picks. Without it, each collection uses its own generator with a fresh seed.
- **Size:** `len(collection)` returns the number of stored strings, and copies count separately in `RandomizedMultiset`. The source does not ask for this.
- **Independent picks:** Each pick is made with replacement, so the same string may come back twice in a row.
- **Threads:** Only `SharedRandomizedSet` promises correct results when several threads use one object.
