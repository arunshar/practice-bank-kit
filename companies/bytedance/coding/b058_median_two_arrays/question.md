# b058: Median of two sorted arrays in logarithmic time

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** Sep 2026 | **Difficulty:** hard | **Mentions:** 1

**Source:** a reported ByteDance interview (Sep 2026). Only part of the source was available. The statement, the limits, two examples and a short outline of the solution were available. The header and most of the reference code were not, so the role and the round are not known. A trend table row identifies the problem as LeetCode 4.

## Problem

You receive two integer lists, `nums1` with $m$ values and `nums2` with $n$ values. Each list is already in non-decreasing order. One of them may be empty, but at least one value exists in total.

Imagine that all $m + n$ values are put into one sorted list. Return the median of that combined list as a float:

- When $m + n$ is odd, the median is the single middle value.
- When $m + n$ is even, the median is the average of the two middle values.

The running time must be $O(\log(\min(m, n)))$, so you may not actually merge the lists.

Write `find_median_sorted_arrays(nums1, nums2) -> float`. The source names this function `findMedianSortedArrays`, and the solution file accepts both names.

## Examples

These two examples come from the source:

| nums1 | nums2 | result |
|---|---|---|
| `[1,3]` | `[2]` | `2.0` |
| `[1,2]` | `[3,4]` | `2.5` |

These examples are mine, and they show the edge cases:

| nums1 | nums2 | result | what it covers |
|---|---|---|---|
| `[]` | `[7]` | `7.0` | one empty list, one value |
| `[]` | `[2,3]` | `2.5` | one empty list, even total |
| `[5]` | `[1,2,3,4]` | `3.0` | the only value of `nums1` is above the median |
| `[1]` | `[2,3,4,5]` | `3.0` | the only value of `nums1` is below the median |
| `[2,2]` | `[2,2,2]` | `2.0` | every value is equal |
| `[-5,-3]` | `[-2,-1]` | `-2.5` | negative values |
| `[1,2,2]` | `[2,3]` | `2.0` | one value appears in both lists |

## Constraints

- $0 \le m, n \le 1000$
- $1 \le m + n \le 2000$
- Every value lies between $-10^6$ and $10^6$.
- The time must be $O(\log(\min(m, n)))$.

## Variants

The source shows no variant. These two are mine, for extra practice:

1. **The k-th smallest value of two sorted lists (mine):** Write `kth_smallest_of_two(nums1, nums2, k) -> int`. It returns the value at position `k` of the combined sorted list, where `k` starts at 1. The time must be logarithmic. Raise `ValueError` when `k` is below 1 or above $m + n$.

   | nums1 | nums2 | k | result |
   |---|---|---|---|
   | `[1,3,5]` | `[2,4]` | `1` | `1` |
   | `[1,3,5]` | `[2,4]` | `4` | `4` |
   | `[1,1]` | `[1,2]` | `3` | `1` |

2. **The median of many sorted integer lists (mine):** Write `median_of_many(lists) -> float`. The input is any number of sorted integer lists, and some of them may be empty. Do not merge them.

   | lists | result |
   |---|---|
   | `[[1,4],[2],[3,9]]` | `3.0` |
   | `[[1],[],[10],[2,3]]` | `2.5` |

## Follow-ups

The source shows no follow-up. These questions are mine, and an interviewer could reasonably ask them:

1. **Mine:** Why do you search the shorter list? What breaks if you search the longer one?
2. **Mine:** Why is it enough to check only the values next to the cut?
3. **Mine:** How do equal values affect your comparison?
4. **Mine:** The two lists are on two different machines. How much data has to move?
5. **Mine:** The values arrive as a stream, and you need the median after each one. What changes?
6. **Mine:** Which numeric problems can the average of the two middle values cause in C++ or Java?

## Assumptions

- **Both lists empty:** The constraints rule this out. The code raises `ValueError`, because no median exists. `median_of_many` does the same when it receives no values.
- **Sorted input:** The code trusts the caller that each list is in non-decreasing order. Checking the order reads all the values, and that would break the time limit. The result is not defined for unsorted input.
- **Return type:** The result is a Python `float`, also when the total is odd.
- **Even total:** The median is the exact average of the two middle values. It is not rounded down, so `-3` and `-2` give `-2.5`.
- **Equal values:** Every copy counts separately. A value that appears in both lists takes two positions in the combined list.
- **Position `k`:** It starts at 1. Zero, negative values and values above $m + n$ raise `ValueError`. A Python list would silently accept a negative index, so the check is explicit.
- **Value types in `median_of_many`:** The values must be integers. The other two functions only need values that can be compared.
- **Mutation:** The functions do not change their inputs.
