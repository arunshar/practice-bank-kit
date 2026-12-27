# l028: Count distinct values in a huge sorted array

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Aug 2026). The source gives a short write-up of the task, one reference function and some study advice. It shows no example inputs. It tags the question as medium.

## Problem

You receive a sorted array `values` with `n` entries. Equal values sit next to each other, and one value may repeat a very large number of times.

Write `count_distinct(values)`. It returns how many different values the array holds.

The array may have billions of entries, but it holds only a few hundred different values. Your solution should use that fact.

## Examples

The source shows no examples. These are all mine:

```text
values = [1, 1, 2, 2, 2, 5]   -> 3      (the values 1, 2 and 5)
values = [7, 7, 7, 7]         -> 1
values = [1, 2, 3, 4]         -> 4
values = [4]                  -> 1
values = []                   -> 0
```

## Constraints

- The source says that $n$ may be in the billions.
- The source says that the number of distinct values $k$ is only in the hundreds.
- Reading one entry by its index takes constant time. This limit is my assumption.
- The tests use an array object that computes its entries on demand and counts the reads. For $n = 2 \times 10^9$ and $k = 300$, `count_distinct` may read at most 40 entries per distinct value. The number 40 is mine.

## Variants

1. **Inclusive range with a recursive form:** Implement `count_distinct_in_range(values, start, end)`. It counts the distinct values in positions `start` to `end`, with both ends included. The source supplies a recursive function with this signature and asks you to discuss it. It returns 0 for an empty range, and 1 for a single entry or for a range whose two end values are equal. Otherwise it solves the two halves and corrects the total when one value lies on both sides of the middle. (from the source)
2. **Any number of distinct values:** Implement `count_distinct_any_k(values)`. The caller no longer promises that $k$ is small. The function must stay cheap for a small $k$, with at most 60 reads per distinct value for $n = 2 \times 10^9$ and $k = 300$. It must also read at most $3n$ entries on every input, even when all entries differ. (mine)
3. **Count of each value:** Implement `value_counts(values)`. It returns a list of `(value, count)` pairs in array order. For `[1, 1, 2, 2, 2, 5]` the answer is `[(1, 2), (2, 3), (5, 1)]`. (mine)

## Follow-ups

1. In the recursive form, why may the function stop when the two end values of a range are equal? (from the source)
2. Why must a value that lies on both sides of the middle be counted once, and how does the code do that? (from the source)
3. Why does the recursive form take $O(n)$ time when all entries differ? (from the source)
4. State the cost of your solution in both $n$ and $k$. When is it much better than a full scan? (from the source, as preparation advice)
5. The array is split into sorted pieces on many machines. How do you combine the answers? (mine)
6. The array sits on disk, and each read fetches a whole page. What changes? (mine)
7. What if the array is not sorted? (mine)

## Assumptions

- An empty array is allowed and has 0 distinct values.
- The array is sorted in ascending order. The functions do not check this, because a check would have to read every entry.
- Two entries are the same value when `==` says so, so `1` and `1.0` count as one value. Values such as NaN, which differ from themselves, are not allowed.
- `values` needs only `len(values)` and `values[i]` for `i` from 0 to `n - 1`. The code must not slice it, copy it or loop over all of it.
- In `count_distinct_in_range`, both positions must be of type `int`, and a `bool` is rejected. `start` must lie in 0 to `n`, and `end` must lie in -1 to `n - 1`. Anything else raises `ValueError`, so a negative position never counts from the back.
- Within those limits, `start > end` means an empty range and returns 0. The call `(values, 0, -1)` is therefore valid for an empty array.
- A range with `start == end` holds one entry and returns 1.
- For $n = 2 \times 10^9$ and $k = 300$, the tests allow `count_distinct_in_range` at most 200 reads per distinct value. They allow `value_counts` at most 60.
- `value_counts` returns the first entry of each group as the value.
