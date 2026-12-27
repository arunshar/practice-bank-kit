# f047: Merge overlapping intervals

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level untagged | round untagged | reported month untagged | mentions 1 | difficulty medium | frequency single report

**Source:** a reported Snowflake interview (month not given). Only a short summary was available. It asks for overlapping intervals to be merged, and it says that the result must have no overlaps and must cover all of the input. It shows no example, limit, variant or follow-up. The remaining details follow the well-known standard form of this problem.

## Problem

You receive a list of intervals. Each interval is a pair `[start, end]` with `start <= end`, and it covers every point from `start` to `end`, with both ends included. The list has no particular order, and intervals may repeat, overlap or contain each other.

Write `merge_intervals(intervals)`. It returns the shortest list of intervals that covers exactly the same points. The result is in increasing order, and no two intervals in it share a point.

Two intervals that only touch, such as `[1, 4]` and `[4, 6]`, share the point 4. They become one interval.

## Examples

The source gives no examples. The first two belong to the standard form of the problem:

```text
[[1, 3], [2, 6], [8, 10], [15, 18]] -> [[1, 6], [8, 10], [15, 18]]
[[1, 4], [4, 5]]                    -> [[1, 5]]         (they touch at 4)
```

These examples are mine:

```text
[[6, 9], [1, 3], [2, 5]]            -> [[1, 5], [6, 9]] (the input is not in order)
[[1, 10], [2, 3], [4, 5], [9, 12]]  -> [[1, 12]]
[[1, 2], [3, 4]]                    -> [[1, 2], [3, 4]] (no shared point)
[[5, 5], [1, 2], [5, 5]]            -> [[1, 2], [5, 5]]
[]                                  -> []
```

## Constraints

The source gives no limits. These are my choices for practice:

- The list holds 0 to $10^5$ intervals.
- Every endpoint is an integer, and it may be negative.
- The function does not change the caller's list.

## Variants

The source reports no variants. All of these are mine.

1. **Bridge small gaps:** `merge_with_gap(intervals, max_gap)` also joins neighbors when the empty distance between them is at most `max_gap`. With `max_gap = 0` it equals the base problem. With `max_gap = 1`, the inclusive day ranges `[1, 3]` and `[4, 6]` become `[1, 6]`.
2. **Touching stays separate:** `merge_half_open(slots)` reads each pair as a time slot that includes `start` and excludes `end`. It joins slots only when they share some time, so `[1, 4]` and `[4, 6]` stay as two slots.
3. **Total covered length:** `total_covered(intervals)` returns the length of the covered part, and shared parts count once. For `[[1, 5], [3, 8], [10, 12]]` the answer is 9.
4. **Insert into a merged list:** `insert_interval(merged, new)` receives a list that is already merged and in order, plus one more interval. It returns the merged list that includes the new one. For `[[1, 2], [4, 6], [9, 10]]` and `[5, 9]` the answer is `[[1, 2], [4, 10]]`.
5. **Intervals arrive one at a time:** Write the class `IntervalSet`. `add(start, end)` adds one interval, and `intervals()` returns the current merged list.
6. **The same task in SQL:** A table `spans(start_at, end_at)` holds one interval per row. Write one query that returns the merged intervals in increasing order. In this bank, `merge_rows_in_sql(connection)` runs that query on a `sqlite3` connection and returns a list of `(start, end)` tuples.

## Follow-ups

The source reports no follow-ups. All of these are mine.

1. What changes when the input is already sorted by start?
2. The data does not fit on one machine. How do you merge it?
3. Endpoints are integers in a small known range. Can you avoid comparing intervals with each other?
4. How do you return, for each merged interval, which input intervals went into it?
5. How do you find the largest number of intervals that are active at the same time?
6. How would you test this function?

## Assumptions

- **Touching rule:** The source does not say whether touching intervals merge. In the base problem and in variants 1, 3, 4, 5 and 6, intervals that share only an endpoint are joined. In variant 2 they stay separate.
- **Output order:** The source does not state an order. The result is in increasing order of start.
- **Integer neighbors:** `[1, 2]` and `[3, 4]` stay separate in the base problem, because the points between 2 and 3 are not covered.
- **Gap rule:** In variant 1, a gap exactly equal to `max_gap` is bridged. The distance is `next start - current end`.
- **Zero-length intervals:** `[5, 5]` is valid and covers one point. It adds 0 to the total length. In variant 2 it would be an empty slot, so it raises `ValueError`.
- **Length:** Variant 3 measures `end - start`, so `[1, 5]` has length 4.
- **Invalid intervals:** A pair with `start > end`, an item that does not hold exactly two values, or an endpoint that is not an `int` (a `bool` included) raises `ValueError`. So does a negative or non-integer `max_gap`.
- **Invalid merged list:** `insert_interval` raises `ValueError` when `merged` is out of order or when two of its intervals share a point.
- **Input and output types:** An interval may be a list or a tuple. The output is a new list of two-element lists, so later edits to it do not affect the input or an `IntervalSet`.
- **SQL table:** Both columns are integers and are never null, and `start_at <= end_at` holds in every row. The table itself enforces these rules, so the query does not check them. An empty table gives an empty list.
