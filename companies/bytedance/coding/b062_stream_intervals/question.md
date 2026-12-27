# b062: Number stream summarized as disjoint intervals

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, not USDS | **Level:** experienced hire | **Round:** round 1, video interview | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported ByteDance interview (Oct 2026). Only a short summary was available. The report names the problem only by its number, LeetCode 352, and gives no statement. The text below follows the standard form of that problem, which is known as "Data Stream as Disjoint Intervals".

## Problem

Non-negative integers arrive one at a time. At any moment you must be able to summarize all the values seen so far as a short sorted list of ranges.

Write a class `StreamIntervals` with these two methods.

- `add_num(value)` records one integer. Adding a value that was seen before changes nothing.
- `get_intervals()` returns closed intervals `(start, end)`, sorted by `start`. Together they cover exactly the values seen so far.

Each run of consecutive numbers must appear as one interval. The intervals therefore never overlap, and at least one missing number lies between two neighbours. The two methods can be called in any order and any number of times.

## Examples

The source shows no example. All of these are mine.

This table shows one object that starts empty.

| step | `get_intervals()` after the step | reason |
|---|---|---|
| no values yet | `[]` | Nothing has arrived. |
| `add_num(4)` | `[(4, 4)]` | A single value is an interval of length one. |
| `add_num(9)` | `[(4, 4), (9, 9)]` | The value 9 has no neighbour. |
| `add_num(5)` | `[(4, 5), (9, 9)]` | The value 5 extends an interval to the right. |
| `add_num(7)` | `[(4, 5), (7, 7), (9, 9)]` | The number 6 is missing, so 5 and 7 stay apart. |
| `add_num(8)` | `[(4, 5), (7, 9)]` | The value 8 joins two intervals. |
| `add_num(5)` | `[(4, 5), (7, 9)]` | The value 5 is a repeat. |
| `add_num(6)` | `[(4, 9)]` | The last gap closes. |

## Constraints

- Values are integers from 0 to $10^4$ in the standard form.
- The report gives no limits, and it does not say how many calls of each kind to expect.

## Variants

The source shows no variant. These five are mine, for practice.

1. **Add a whole range:** `EditableIntervals.add_range(low, high)` records every value from `low` to `high`, with both ends included. For values 1, 5, 9 and 14, `add_range(4, 8)` gives `[(1, 1), (4, 9), (14, 14)]`.
2. **Remove a value:** `EditableIntervals.remove_num(value) -> bool` deletes a value and may split an interval. For values 3, 4, 5, 6 and 9, removing 5 gives `[(3, 4), (6, 6), (9, 9)]`.
3. **Many adds and few queries:** `WriteHeavyIntervals` has the same two base methods, but `add_num` must take expected $O(1)$ time.
4. **Small fixed range of values:** `BoundedIntervals(max_value)` has the same two base methods, and every value lies in `0..max_value`.
5. **Merge two summaries:** `merge_summaries(a, b)` takes two outputs of `get_intervals()` and returns the summary of both streams together. For `[(1, 3), (10, 12)]` and `[(4, 5), (7, 7), (11, 15)]` the answer is `[(1, 5), (7, 7), (10, 15)]`.

## Follow-ups

The source shows no follow-up. The first one is the usual follow-up for the standard form. The others are mine.

1. The stream is very long, but most values merge and the number of intervals stays small. What do you store, and what does each call cost?
2. How does the design change when adds are far more common than queries, or the other way round?
3. How would you answer "was this value seen?" quickly? This bank uses `contains(value) -> bool`.
4. The stream is split across several machines. How do you build one summary?
5. Several threads add values and read the summary at the same time. What must be protected?
6. Only values from the last hour should count. What else must you store?

## Assumptions

1. **Touching rule:** The intervals are closed. Two values join when they differ by exactly 1. The values 3 and 5 stay apart until 4 arrives.
2. **Single value:** A value with no neighbour gives an interval with equal ends, such as `(4, 4)`.
3. **Repeats:** A repeat changes nothing, wherever it falls inside an interval.
4. **Empty stream:** `get_intervals()` returns an empty list.
5. **Output form:** Each interval is a tuple, and each call returns a new list. A caller who changes that list does not change the object.
6. **Bad input:** A negative number, a `bool`, or anything that is not a plain integer raises `ValueError`. The object stays as it was.
7. **Upper limit:** The base class accepts any size of integer, because the limit of $10^4$ is not confirmed. Only `BoundedIntervals` enforces a limit, and that limit is included in the range.
8. **Call balance:** The base solution assumes that adds and queries are both common. Variant 3 covers the case with few queries.
9. **Range add:** `low` may equal `high`. A `low` above `high` raises `ValueError`.
10. **Remove:** The object stores a set, so one removal deletes the value even if it arrived many times. The method returns `False` when the value is absent.
11. **Merge input:** Each input must be sorted, disjoint, and already joined where intervals touch. The lists and the pairs inside them may be Python lists or tuples. Any other input raises `ValueError`. The inputs are not changed.
