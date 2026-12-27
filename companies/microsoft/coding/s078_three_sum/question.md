# s078: Three numbers that sum to zero

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer | **Level:** 62 | **Round:** virtual onsite, technical round (about 15 min behavioral, then 30 min coding and complexity) | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium (the report gives no tag)

**Source:** a reported Microsoft interview (Aug 2026). Only the public problem number, LeetCode 15, was available. The statement below is the standard form of that problem, restated from general knowledge. The report shows no rules, no examples and no limits.

## Problem

You get a list of integers `nums`. Choose three different positions in the list, and look at the three values there. Return every set of three values that adds up to zero.

Report each set of values once, even when several choices of positions produce it. A value may appear twice or three times in one answer when the list holds that many copies of it.

Write `three_sum(nums)`. It returns a list of triples. The values inside a triple are in ascending order, and the triples are in ascending order too.

In the report, one technical round paired this problem with the container problem, LeetCode 11. The same number appears again beside the anagram problem of another round. I suggest about 15 minutes for this problem, because the coding part of a round was 30 minutes.

## Examples

The source gives no examples. All of these are mine.

| Call | Result |
|---|---|
| `three_sum([-5, 2, 3, 0, -2, 2, 5, -3])` | `[(-5, 0, 5), (-5, 2, 3), (-3, -2, 5), (-3, 0, 3), (-2, 0, 2)]` |
| `three_sum([2, -4, 2, 2])` | `[(-4, 2, 2)]` |
| `three_sum([0, 0, 0, 0])` | `[(0, 0, 0)]` |
| `three_sum([0, 0, 4])` | `[]` |
| `three_sum([1, 2, 3])` | `[]` |
| `three_sum([])` | `[]` |

## Constraints

The source gives no limits. I assume these.

- The list holds from 0 to 3000 integers.
- Each value is between $-10^5$ and $10^5$.
- The input list must not change.

## Variants

The source shows no variants. These are common extensions that I added for practice.

1. **Closest sum:** Write `three_sum_closest(nums, target)`. Return the sum of three values at different positions that is nearest to `target`. Example: `three_sum_closest([4, -1, 1, 9], 7)` returns `9`, because the four possible sums are 4, 9, 12 and 14.
2. **Count positions:** Write `count_zero_triples(nums)`. Return how many choices of three positions add up to zero. Repeated values now count separately. Example: `count_zero_triples([2, -4, 2, 2])` returns `3`.
3. **Any group size and any target:** Write `k_sum(nums, k, target)`. Return every distinct set of `k` values, taken from different positions, that adds up to `target`. Example: `k_sum([1, 0, -1, 0, -2, 2], 4, 0)` returns `[(-2, -1, 1, 2), (-2, 0, 0, 2), (-1, 0, 0, 1)]`.

## Follow-ups

The first question comes from the report, which says that complexity analysis was part of every technical round. The others are mine.

1. What are the time and space costs, and what does each step contribute?
2. Can any algorithm do better in the worst case?
3. How do you guarantee that no set of values appears twice?
4. What changes if you may not sort the input or copy it?
5. What changes if the list is too large for the memory of one machine?
6. How would you test this function?

## Assumptions

- The report gives only a number, so I take the standard rules: three different positions, distinct value sets, and a target of zero.
- The output order is my choice, because it makes answers easy to compare. The standard problem accepts any order.
- A list with fewer than three values gives an empty list from `three_sum` and a count of 0 from `count_zero_triples`.
- `three_sum_closest` raises `ValueError` when the list has fewer than three values, because no sum exists.
- When two sums are equally near to `target`, `three_sum_closest` returns the smaller sum.
- `k_sum` raises `ValueError` when `k` is below 1. It returns an empty list when `k` is larger than the list.
- The values are integers, so sums are exact. Floating-point input is outside the problem.
- The report mentions the number twice. I treat both mentions as the same question.
