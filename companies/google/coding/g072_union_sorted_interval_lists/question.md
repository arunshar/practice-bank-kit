# g072: Union of sorted interval lists

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE (fits the Research Engineer coding round too), level not stated, round onsite coding (45 minutes), reported Aug 2026, mentions 1. Source: a reported Google interview (Aug 2026).

## Problem

You receive two lists of intervals. Each list is sorted by start point, and no two intervals inside the same list overlap. Return the union of both lists as one sorted list of intervals in which no two intervals overlap.

The interviewer expected a two-pointer walk. At each step you pick the interval with the smaller start from the two lists. You then either extend the last interval in the output or append the picked interval as a new one. The problem is the mirror image of the classic "interval list intersections" problem, which asks for the overlap of the two lists.

## Examples

These examples are constructed for this bank, because the report gave no sample data.

```text
A = [[1, 3], [5, 9]]
B = [[2, 4], [10, 12]]
union = [[1, 4], [5, 9], [10, 12]]

A = [[1, 2], [6, 8]]
B = [[2, 6]]
union = [[1, 8]]          (closed intervals, so touching endpoints merge)

A = []
B = [[4, 7]]
union = [[4, 7]]

A = [[0, 10]]
B = [[1, 2], [3, 4], [5, 6]]
union = [[0, 10]]
```

## Variants

**K sorted lists:** Merge K lists, each sorted and internally disjoint, into one union. Use a min-heap keyed by start so the cost is $O(N \log K)$ over $N$ total intervals.

**Streaming input:** The lists are too large to fit in memory and arrive as iterators. Keep only one current interval per list and pull the next one after it is consumed. Working memory is $O(K)$, not counting the output, which is also emitted as a stream.

**Lists with internal overlaps:** The intervals may overlap inside a single list, or arrive unsorted. Sort all intervals by start and run the standard merge scan.

## Follow-ups

1. How do the endpoint rules change the answer? Touching closed intervals such as [1, 2] and [2, 3] merge. Touching half-open intervals such as [1, 2) and [2, 3) do not overlap.
2. What invariant makes the two-pointer walk correct?
3. How would you extend the solution to K lists, and what does it cost?
4. What changes if the data does not fit in memory?
5. What if the input lists are not internally disjoint?

## Assumptions

- Each interval is a pair of integers $(s, e)$ with $s \le e$. A point interval with $s = e$ is allowed.
- By default intervals are closed, so two intervals merge when the next start is at most the current end. A flag switches to half-open mode, where intervals merge only when the next start is strictly less than the current end.
- In half-open mode, an interval with $s = e$ covers no points, so the code drops it.
- In half-open mode, adjacent pieces like [1, 3) and [3, 5) stay separate in the output. They still cover the same set of points, and the caller can join them if contiguous output is wanted.
- The output is a new list of tuples sorted by start. The inputs are not modified.
- Either list, or both, may be empty. The empty union is an empty list.
- For the base problem and the K-list and streaming variants, the code trusts that each input list is sorted and internally disjoint. The general variant makes no such assumption.
- Values can be any size, since Python integers do not overflow.
