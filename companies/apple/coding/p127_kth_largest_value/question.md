# p127: Kth largest value in an unsorted array

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Feb 2026 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Feb 2026). The full question page was read. It gives the task, two examples and the limits. The answer starts from the linkedin bank (l023).

## Problem

You receive a list of integers `nums` in no particular order, and an integer `k`. Imagine the list sorted from largest to smallest. Return the value at position `k` of that order, where the first position is 1.

Copies count separately. If the largest value appears twice, it fills both position 1 and position 2.

The source also asks whether you can avoid sorting the whole list.

Write `kth_largest(nums, k)`. This bank sets a target of $O(n)$ expected time, where $n$ is the length of the list.

## Examples

These two examples come from the source:

```text
nums = [3, 2, 1, 5, 6, 4],          k = 2 -> 5
nums = [3, 2, 3, 1, 2, 4, 5, 5, 6], k = 4 -> 4
```

In the second example the order is 6, 5, 5, 4, 3, 3, 2, 2, 1, so position 4 holds 4. Both copies of 5 use up a position.

These examples are mine:

```text
nums = [7],             k = 1 -> 7
nums = [-1, -5, -3],    k = 3 -> -5
nums = [2, 2, 2, 2],    k = 3 -> 2
```

## Constraints

The source gives these limits:

- $1 \le k \le n \le 10^5$
- Every value is between $-10^4$ and $10^4$.

## Variants

The source states no variants. These are the bank's own.

1. **Values arrive one at a time:** Implement `kth_largest_from_stream(values, k)`. The input may be any iterable, you may read it only once, and you may keep only about `k` values in memory.
2. **The value range is small and known:** Implement `kth_largest_in_range(nums, k, low, high)`, where every value lies between `low` and `high`, both included. Use the known range, and make the running time independent of the order of the input.
3. **A guarantee on every input:** Implement `kth_largest_guaranteed(nums, k)`. It must take $O(n)$ time in the worst case. It may not make random choices, and the value range has no limit.
4. **Copies count once:** Implement `kth_largest_distinct(nums, k)`, which returns the `k`-th largest among the different values.

## Follow-ups

The first one is the question at the end of the source's statement. The others are mine.

1. Can you solve it without sorting the whole list? Give the time and the space of your approach, and compare it with the other approaches you know.
2. What is the worst case of your approach, what input causes it, and how do you make it unlikely? Answer in two sentences.
3. How would you answer many different values of `k` on the same list?
4. The list is split over many machines and does not fit on one. How do you find the answer?
5. How would you return all of the `k` largest values, and not only the last one?

## Assumptions

- Position `k` counts from 1, and equal values fill separate positions. Only the value is returned, so it does not matter which copy is chosen.
- `kth_largest` does not change the caller's list. In an interview I would ask whether changing it is allowed.
- `k` must be an integer from 1 to `n`. Any other `k` raises `ValueError`, including 0, negative numbers, `True` and `2.0`.
- An empty list has no valid `k`, so it raises `ValueError`.
- Every value must be an integer. A float, a boolean or a string raises `ValueError`.
- The limits on `n` and on the values describe the test data. The code accepts longer lists and larger integers, except that `kth_largest_in_range` raises `ValueError` for a value outside `low` to `high`, or when `low > high`.
- `low` and `high` themselves are allowed values, and `low` may equal `high`.
- `kth_largest_from_stream` raises `ValueError` when the input ends with fewer than `k` values.
- `kth_largest_distinct` raises `ValueError` when there are fewer than `k` different values.
