# p124: Set with constant-time insert, remove and random pick

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Dec 2025 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Dec 2025). The full question page was read. It gives the class, one example and the limits. The answer starts from the linkedin bank (l022), where the values were strings.

## Problem

Write a class `RandomizedSet` that holds distinct integers.

- `RandomizedSet()` creates an empty set.
- `insert(val)` adds `val` if it is not there yet. It returns `True` if the value was added and `False` if it was already present.
- `remove(val)` takes `val` out if it is there. It returns `True` if the value was removed and `False` if it was absent.
- `getRandom()` returns one of the current values and does not change the set. Every current value must have the same chance. The caller promises that the set is not empty.

Each of the three operations must take O(1) time on average.

## Examples

**Example 1 (from the source):** One `RandomizedSet` receives these calls in order.

| Call | Result | Set afterwards |
|---|---|---|
| `insert(1)` | `True` | 1 |
| `remove(2)` | `False` | 1 |
| `insert(2)` | `True` | 1, 2 |
| `getRandom()` | `1` or `2`, each with probability 1/2 (the source prints 2) | 1, 2 |
| `remove(1)` | `True` | 2 |
| `insert(2)` | `False` | 2 |
| `getRandom()` | `2` | 2 |

**Example 2 (mine):**

| Call | Result | Set afterwards |
|---|---|---|
| `insert(7)` | `True` | 7 |
| `insert(-3)` | `True` | 7, -3 |
| `insert(7)` | `False` | 7, -3 |
| `remove(7)` | `True` | -3 |
| `getRandom()` | `-3` | -3 |
| `remove(-3)` | `True` | empty |
| `insert(7)` | `True` | 7 |

## Constraints

These limits come from the source.

- $-2^{31} \le$ `val` $\le 2^{31} - 1$.
- There are at most $2 \cdot 10^5$ calls to the three operations.
- The set holds at least one value whenever `getRandom()` is called.

## Variants

The source states no variants. This one is the bank's own.

1. **Duplicates allowed:** The class is `RandomizedMultiset`, and it may hold several copies of one value.
   - `insert(val)` adds one more copy each time. It returns `True` only if no copy was there before the call.
   - `remove(val)` takes out one copy. It returns `False` if there was no copy.
   - `getRandom()` picks each copy with the same chance. With the copies 5, 5 and 9, it returns 5 with probability 2/3.

## Follow-ups

The source states no follow-ups. These are mine.

1. How do you make the set safe when many threads call it? The class is `SharedRandomizedSet`, with the same three operations as `RandomizedSet`.
2. The values are long strings now. Is the time still O(1)?
3. Which calls can be slow, given that the bound is only an average?
4. How would you return `k` different random values in one call?
5. How would you pick each value in proportion to a weight?
6. The set no longer fits on one machine. How do you keep the pick uniform?

## Assumptions

- **Range:** The code accepts integers of any size. It does not enforce the 32-bit range or the limit on the number of calls.
- **Wrong type:** A value that is not an integer raises `ValueError` in `insert` and in `remove`, and the set does not change. A bool and a float such as `1.0` count as wrong types.
- **Empty set:** `getRandom()` raises `ValueError`, although the source promises that this call never happens.
- **Random source:** The constructor takes an optional `random.Random` object named `rng`, so that a test can repeat its picks. Without it, each set uses its own generator with a fresh seed.
- **Size:** `len(collection)` returns the number of stored values, and copies count separately in `RandomizedMultiset`. The source does not ask for this.
- **Independent picks:** Each pick is made with replacement, so the same value may come back twice in a row.
- **Threads:** Only `SharedRandomizedSet` promises correct results when several threads use one object.
