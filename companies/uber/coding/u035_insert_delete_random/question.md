# u035: Insert, delete and get random in O(1)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE (full-stack, frontend) | **Level:** untagged | **Round:** onsite coding 1 | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). The candidate gave only the number of the task, LeetCode 380. The question page adds a one-sentence statement and the method signatures. The source gives no examples, no limits, no follow-ups and no test cases.

## Problem

Design a collection of distinct integers with three operations. The class is `RandomizedSet`.

- `insert(val)` adds the integer `val`. It returns `True` if the value was added and `False` if the value was already there.
- `remove(val)` takes the integer `val` out. It returns `True` if the value was removed and `False` if the value was not there.
- `getRandom()` returns one value from the current collection. Every current value must have the same chance of being picked. The collection does not change.

Each operation must run in O(1) time on average.

## Examples

The source shows no examples. All of these are mine.

One `RandomizedSet` receives these calls in order.

| Call | Result | Collection afterwards |
|---|---|---|
| `insert(10)` | `True` | 10 |
| `insert(20)` | `True` | 10, 20 |
| `insert(10)` | `False` | 10, 20 |
| `getRandom()` | `10` or `20`, each with probability 1/2 | 10, 20 |
| `remove(30)` | `False` | 10, 20 |
| `remove(10)` | `True` | 20 |
| `getRandom()` | `20` | 20 |
| `remove(20)` | `True` | empty |
| `insert(10)` | `True` | 10 |

## Constraints

- Every operation takes O(1) time on average.
- The values are integers. The source gives no limit on their size or on the number of calls.

## Variants

The source shows none. This one is mine, and its rules follow LeetCode 381.

1. **Duplicates allowed:** The class is `RandomizedMultiset`, and it may hold several copies of one value.
   - `insert(val)` adds one more copy each time. It returns `True` only if no copy was there before the call.
   - `remove(val)` takes out one copy. It returns `False` if there was no copy.
   - `getRandom()` picks each copy with the same chance. With the copies 7, 7 and 9, it returns `7` with probability 2/3.

## Follow-ups

The source shows none. These are mine. I chose them because other Uber reports say that interviewers add requirements, such as larger data, after the base problem.

1. How do you make the collection safe when many threads call it? The class is `SharedRandomizedSet`, with the same three operations as `RandomizedSet`.
2. Which calls can be slow, given that the bound is only an average?
3. How would you return `k` different random values in one call?
4. How would you pick each value in proportion to a weight?
5. The collection no longer fits on one machine. How do you keep the pick uniform?
6. The role is full-stack. What changes if you write it in JavaScript?

## Assumptions

- **Duplicates:** The base problem rejects a value that is already there. Ask the interviewer which form applies.
- **Value range:** Zero, negative and very large integers are all valid.
- **Wrong type:** A value that is not an integer raises `ValueError` in `insert` and in `remove`, and the collection does not change. A `bool` and a float such as `1.0` are rejected too, because Python treats `True`, `1.0` and `1` as equal.
- **Empty collection:** `getRandom()` raises `ValueError`, because there is nothing to return. LeetCode 380 promises that this call never happens, and the source does not mention it.
- **Random source:** The constructor takes an optional `random.Random` object named `rng`, so that a test can repeat its picks. Without it, each collection uses its own generator with a fresh seed.
- **Size:** `len(collection)` returns the number of stored values, and copies count separately in `RandomizedMultiset`. The source does not ask for this.
- **Independent picks:** Each pick is made with replacement, so the same value may come back twice in a row.
- **Order:** The collection promises no order for its values.
- **Threads:** Only `SharedRandomizedSet` promises correct results when several threads use one object.
