# r010: Median of two sorted arrays

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not given | **Round:** not given | **Reported month:** not given, and no report from May to Oct 2026 | **Difficulty:** hard | **Mentions:** 2

**Source:** a reported Rippling interview (month not shown).

**What the source holds:** Only a short listing summary was available. It gives the task, the names `nums1` and `nums2`, the sizes $m$ and $n$, and the required time. It calls this a classic hard algorithm problem. It shows no examples, no size limits and no return type. A trend guide says that the question was reported in the six months before May 2026 and then stopped appearing.

## Problem

You receive two integer lists, `nums1` with $m$ values and `nums2` with $n$ values. Each list is already in non-decreasing order.

Imagine that all $m + n$ values are put into one sorted list, where repeated values keep all their copies. Return the median of that combined list as a float:

- When $m + n$ is odd, the median is the single middle value.
- When $m + n$ is even, the median is the average of the two middle values.

The running time must be $O(\log(m + n))$, so a full merge is too slow.

Write `find_median_sorted_arrays(nums1, nums2) -> float`. The name is a choice of this bank.

## Examples

The source gives no worked examples, so all of these are mine.

| nums1 | nums2 | result | what it covers |
|---|---|---|---|
| `[1,3]` | `[2]` | `2.0` | odd total |
| `[1,2]` | `[3,4]` | `2.5` | even total, and one list comes fully before the other |
| `[4,5,6]` | `[1,2]` | `4.0` | odd total, and one list comes fully before the other |
| `[]` | `[7]` | `7.0` | one empty list, one value |
| `[]` | `[2,3]` | `2.5` | one empty list, even total |
| `[5]` | `[1,2,3,4]` | `3.0` | the only value of `nums1` is above the median |
| `[1]` | `[2,3,4,5]` | `3.0` | the only value of `nums1` is below the median |
| `[2,2]` | `[2,2,2]` | `2.0` | every value is equal |
| `[-5,-3]` | `[-2,-1]` | `-2.5` | negative values |
| `[1,2,2]` | `[2,3]` | `2.0` | one value appears in both lists |

## Constraints

- The time must be $O(\log(m + n))$. This limit comes from the source.
- Both odd and even totals must work. This follows from the meaning of a median.
- $0 \le m, n \le 1000$ and $1 \le m + n \le 2000$. These limits are mine.
- Every value lies between $-10^6$ and $10^6$. This limit is mine.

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

1. **Mine:** One list has ten values and the other has a billion. What is your running time, and does the order of the two arguments matter?
2. **Mine:** You read only a few of the values. How do you know that the answer is right?
3. **Mine:** How do equal values affect your code?
4. **Mine:** The two lists are on two different machines. How much data has to move?
5. **Mine:** The values arrive as a stream, and you need the median after each one. What changes?
6. **Mine:** Which numeric problems can the average of the two middle values cause in C++ or Java?

## Assumptions

- **Both lists empty:** The source does not state a rule for this case. The code raises `ValueError`, because no median exists. `median_of_many` does the same when it receives no values.
- **Sorted input:** The code trusts the caller that each list is in non-decreasing order. Checking the order reads all the values, and that would break the time limit. The result is not defined for unsorted input.
- **Return type:** The source does not state it. The result is a Python `float`, also when the total is odd. A float is exact for every input inside the limits above. An integer above $2^{53}$ in size may be rounded.
- **Even total:** The source does not state the rule, so this bank uses the usual definition, which is the average of the two middle values. The average is not rounded down, so `-3` and `-2` give `-2.5`.
- **Equal values:** Every copy counts separately. A value that appears in both lists takes two positions in the combined list.
- **Position `k`:** It is an integer that starts at 1. Zero, negative values and values above $m + n$ raise `ValueError`. A Python list would silently accept a negative index, so the check is explicit.
- **Value types in `median_of_many`:** The values must be integers. `find_median_sorted_arrays` needs numbers, because it returns a float. `kth_smallest_of_two` only needs values that can be compared.
- **Mutation:** The functions do not change their inputs.
