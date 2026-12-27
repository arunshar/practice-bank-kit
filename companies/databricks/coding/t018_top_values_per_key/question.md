# t018: Top K values per key with MapReduce

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** not shown (distributed systems and similar teams) | **Level:** untagged | **Round:** phone screen | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged | **Frequency:** not shown

**Source:** a reported Databricks interview (Oct 2026). Only a title, a count and three keywords (MapReduce, top-k and data flow) were available. The guide adds that distributed systems and similar teams may screen with an algorithm problem in the MapReduce style. The full statement, the function names, the examples, the variants and the follow-ups below are mine, and they follow the standard form of this problem.

## Problem

You have a very large set of (key, value) records. They are stored in many separate pieces called splits, and each split is on a different machine. For every key, find its `K` largest values over all the splits.

Write the work as a MapReduce job with three stages:

1. **Map:** One task reads one split. It cannot see any other split.
2. **Shuffle:** The system sends the map output over the network. All records of one key go to the same reducer.
3. **Reduce:** For each key, one call receives the values that arrived and returns the answer for that key.

Write these functions. The last one runs the whole job on one machine, so that you can test the data flow.

```python
def map_split(records: Iterable[tuple[str, Number]], k: int) -> list[tuple[str, Number]]: ...
def partition_for(key: str, num_reducers: int) -> int: ...
def reduce_key(values: Iterable[Number], k: int) -> list[Number]: ...
def top_k_per_key(splits, k: int, num_reducers: int = 1) -> dict[str, list[Number]]: ...
```

- `map_split` returns the records that one split sends to the reducers. It leaves out every record that the final answer cannot need, whatever the other splits hold.
- `partition_for` returns the number of the reducer that owns a key, from 0 to `num_reducers - 1`.
- `reduce_key` returns the `k` largest values, from largest to smallest.
- `top_k_per_key` returns the answer for every key that occurs in the input.

## Examples

All of these examples are mine. They use three splits:

```text
split 0: (a, 5) (b, 2) (a, 9) (a, 1)
split 1: (a, 7) (b, 8) (c, 4)
split 2: (a, 9) (b, 2)
```

| Call | Result | Reason |
|---|---|---|
| `top_k_per_key(splits, 2)` | `{a: [9, 9], b: [8, 2], c: [4]}` | The two 9s of `a` are separate records. `c` has only one value. |
| `top_k_per_key(splits, 1)` | `{a: [9], b: [8], c: [4]}` | |
| `top_k_per_key(splits, 10)` | `{a: [9, 9, 7, 5, 1], b: [8, 2, 2], c: [4]}` | Every key has fewer than 10 values. |
| `map_split(split 0, 2)` | `(a, 9) (a, 5) (b, 2)` in any order | `(a, 1)` cannot be in the answer. |
| `reduce_key([5, 9, 7, 9], 2)` | `[9, 9]` | |
| `top_k_per_key([[(x, -5), (x, -2), (x, -9)]], 2)` | `{x: [-2, -5]}` | Values may be negative. |
| `top_k_per_key([[], []], 3)` | `{}` | There are no keys. |

## Constraints

- The source gives no limits.
- Assume that all the records do not fit on one machine, and that one split may not fit in memory.
- Assume that `K` is small next to the number of records.
- Some keys may have far more records than others.
- The network is the scarce resource, so send as little as you can.

## Variants

The source shows no variants. These are mine.

1. **Different values:** A value counts once per key, even when several splits hold it. Write `top_k_distinct_per_key(splits, k)`. For the splits above and `k = 2`, the answer is `{a: [9, 7], b: [8, 2], c: [4]}`.
2. **Whole records:** Each record is `(key, score, item)`. Return the `k` best `(score, item)` pairs per key. On equal scores, the item that comes first in string order wins. Write `top_k_items_per_key(splits, k)`. For the splits `[(a, 9, pear), (a, 5, fig)]` and `[(a, 9, apple), (a, 9, plum)]` with `k = 2`, the answer is `{a: [(9, apple), (9, pear)]}`.
3. **Too many splits:** One task may read at most `fan_in` inputs, so the work needs several rounds of merging. Write `top_k_in_rounds(splits, k, fan_in)`, which returns the answer and the number of rounds. For the three splits above with `k = 2` and `fan_in = 2`, it returns the first answer in the table and 2 rounds.
4. **SQL:** The records are in one table. Write `top_k_with_sql(records, k)`, which gets the answer with one SQL query.

## Follow-ups

The source shows no follow-ups. These are mine.

1. How many records cross the network, in the worst case and in a typical case?
2. One key holds half of all the records. What breaks, and what do you change?
3. `K` is so large that the `K` values of one key do not fit in memory. What do you do?
4. A map task has too many different keys for its memory. What do you do?
5. A task fails and runs again, or two copies of it run at once. Is the answer still right?
6. The question changes to the `K` items with the largest total per key, for example the most frequent words. Does your map stage still work?
7. Records keep arriving. How do you keep the answer up to date? What if records can be deleted?
8. How do you write this in Spark?
9. How do you test the job?

## Assumptions

1. **Repeats:** Equal values are separate records in the base problem. Variant 1 counts them once.
2. **Order:** Values go from largest to smallest. The order of the keys, and the order of the `map_split` output, do not matter.
3. **Few values:** A key with fewer than `K` values gets all of them. A key without records does not appear.
4. **K:** `K` is an integer of at least 1. A `K` of 0, a negative number, a float or a bool raises `ValueError`. The same rule holds for `num_reducers`, and `fan_in` must be at least 2.
5. **Keys:** A key is a string, and the empty string is allowed. Two keys are the same only when they hold the same code points, so case and spaces matter.
6. **Values:** A value is an int or a float. Infinity is allowed. NaN, bools, `None` and text raise `ValueError`, because they have no clear place in the order. Equal numbers such as 1 and 1.0 tie, and either form may be returned.
7. **Bad records:** One bad record stops the job with `ValueError`. A production job would probably count bad records and set them aside.
8. **Splits:** A split may be empty, and it may be an iterator that can be read only once.
9. **Partition:** A key must get the same reducer number in every process and on every machine.
10. **Rounds:** An empty split still counts as one input. Zero splits or one split need 0 rounds.
11. **SQL:** Integers must fit in 64 signed bits, because SQLite stores no larger integers. Others raise `ValueError`.
