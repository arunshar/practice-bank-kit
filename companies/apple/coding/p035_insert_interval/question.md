# p035: Insert an interval into a sorted list

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Apple interview (Jul 2026). The question in the source is short, it shows no examples, and it says that the round used the standard version of LeetCode 57.

## Problem

You are given a list `intervals`. Each entry `[start, end]` covers every point from `start` to `end`, with both ends included. The entries are ordered by start, and no two of them share a point.

You also get one more interval, `new_interval`, in the same form. Add it to the collection. If it has a point in common with some entries, join it and those entries into one interval. A single shared endpoint is enough to join.

Return the resulting list. It must be ordered by start, and no two of its entries may share a point.

Write `insert_interval(intervals, new_interval)`.

## Examples

The source shows no examples. All five examples below were written for this bank.

**Example 1, one join:**

```text
intervals    = [[1, 4], [7, 9], [12, 15]]
new_interval = [8, 10]
answer       = [[1, 4], [7, 10], [12, 15]]
```

**Example 2, several entries are absorbed:**

```text
intervals    = [[1, 2], [4, 6], [8, 9], [11, 13], [20, 25]]
new_interval = [5, 12]
answer       = [[1, 2], [4, 13], [20, 25]]
```

**Example 3, endpoints touch on both sides:**

```text
intervals    = [[1, 3], [6, 8]]
new_interval = [3, 6]
answer       = [[1, 8]]
```

**Example 4, no join:**

```text
intervals    = [[1, 2], [9, 10]]
new_interval = [4, 5]
answer       = [[1, 2], [4, 5], [9, 10]]
```

**Example 5, empty list:**

```text
intervals    = []
new_interval = [5, 7]
answer       = [[5, 7]]
```

## Constraints

- The source states no size or value limits.
- This bank assumes `0 <= n <= 100000`, where `n` is the number of entries. Endpoints are integers and may be negative.
- Every interval has exactly two numbers, with `start <= end`.
- `intervals` is already ordered by start, and its entries have no point in common.

## Variants

The source gives no variants. The four variants below were written for this bank.

1. **Change the list itself:** Write `insert_in_place(intervals, new_interval)`. It updates the caller's list and returns `None`. The list is long and most inserts join only a few entries, so the function must read only a small number of entries, far fewer than `n`.
2. **End not included:** Each interval holds its start and not its end, as in calendar bookings. Back-to-back bookings have no common moment, so they stay apart. Write `insert_half_open(intervals, new_interval)`. Adding `[2, 5]` to `[[1, 2], [4, 6]]` gives `[[1, 2], [2, 6]]`.
3. **Many new intervals:** Write `insert_many(intervals, new_intervals)`. The new intervals come in any order and may overlap each other. Adding `[[9, 11], [2, 3], [3, 5]]` to `[[1, 2], [8, 9]]` gives `[[1, 5], [8, 11]]`.
4. **Remove a range:** Ends are not included, as in variant 2. Write `remove_range(intervals, removed)`, which returns what is left after the range `removed` is cut out. Cutting `[3, 7]` from `[[1, 5], [6, 10]]` gives `[[1, 3], [7, 10]]`.

## Follow-ups

The source says that the Apple follow-up was not disclosed. It advises candidates to be ready for question 1. The other questions were written for this bank.

1. What is true at each step of your loop, and why does that make the answer correct?
2. What are the time and space costs, and can they be improved?
3. Why not append the new interval and call your function that merges an unordered list?
4. Inserts keep arriving for hours, and you must answer "is this point covered?" between them. What do you change?
5. The caller cannot promise that the list is ordered and free of overlaps. What do you do?
6. How would you test this function?

## Assumptions

- **Touching rule:** A shared endpoint joins two intervals in the base problem, in variant 1 and in variant 3. The source states this for the base problem.
- **Neighboring integers:** `[1, 2]` and `[3, 4]` stay apart, because the points between 2 and 3 are not covered.
- **Zero-length intervals, both ends included:** `[5, 5]` is the single point 5. It joins an entry that contains 5, and otherwise it becomes its own entry.
- **Zero-length intervals, end not included:** `[5, 5]` is empty. Inserting it or removing it changes nothing, so an equal copy of the list comes back. An empty entry inside `intervals` raises `ValueError`.
- **Touching entries, end not included:** `intervals` may hold back-to-back entries such as `[1, 2]` and `[2, 4]`. They stay separate unless the new interval overlaps both.
- **Bad pairs:** A pair without exactly two values, or with `start > end`, raises `ValueError`.
- **Bad order:** Entries that are out of order, or that overlap each other, raise `ValueError`. With both ends included, two entries that share an endpoint already break the promise.
- **Exception for variant 1:** `insert_in_place` checks `new_interval` only. A check of the whole list would read every entry. Its result is unspecified when the list breaks the promise.
- **Input safety:** Only `insert_in_place` changes the caller's data. The other functions return new lists with new pairs.
- **Output form:** Each function that returns a list uses `[start, end]` lists as entries.
