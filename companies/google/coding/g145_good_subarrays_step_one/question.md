# g145: Total of all subarrays whose neighbors always rise by one or always fall by one

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles MLE and SWE, level L5, round onsite coding (45 minutes), difficulty medium, frequency single report, last asked 8 Feb 2026, mentions 1.

**Source:** a reported Google interview (Feb 2026). The page adds that several candidates got stuck on it.

## Problem

You get an integer array `arr` of length $N$. A subarray is a block of consecutive positions. It is good when one of these statements is true:

- Every element in it is exactly 1 more than the element before it.
- Every element in it is exactly 1 less than the element before it.

A block with a single element is always good.

Add up the elements inside each good subarray. Then return the total of these sums over all good subarrays. Each good subarray counts once.

Write `sum_good_subarrays(arr)`. The source requires $O(N)$ time.

## Examples

Example 1 and its list of good subarrays come from the source, which prints no total. I computed the 82. Examples 2 and 3, with their totals, also come from the source. The others are mine.

| # | arr | output | good subarrays |
|---|---|---|---|
| 1 | `[3, 5, 6, 7, 6]` | 82 | `[3]`, `[5]`, `[6]`, `[7]`, `[6]`, `[5, 6]`, `[6, 7]`, `[5, 6, 7]`, `[7, 6]` |
| 2 | `[1, 2, 3]` | 20 | All six subarrays are good. |
| 3 | `[3, 2, 1]` | 20 | All six subarrays are good. |
| 4 | `[1, 2, 1]` | 10 | Every subarray is good except the full array. |
| 5 | `[2, 2]` | 4 | Only the two single elements are good. |
| 6 | `[-1, 0, 1]` | 0 | All six are good, and their sums cancel. |
| 7 | `[]` | 0 | There are none. |

In example 1, `[3, 5]` is not good because its step is 2. `[6, 7, 6]` is not good because it rises and then falls.

## Constraints

- The source gives no limits on $N$ or on the values. I plan for $N$ up to $10^5$ and values up to $10^9$ in size.
- The time must be $O(N)$.

## Variants

The source shows no variants. These two are mine.

1. **Count them:** Return how many good subarrays there are. Write `count_good_subarrays(arr)`. Example 1 gives 9.
2. **Another step size:** A subarray is good when every step is `+step` or every step is `-step`, for a given integer `step >= 0`. Write `sum_step_subarrays(arr, step)`. For `[1, 3, 5, 3]` and step 2 the answer is 41. For `[2, 2, 2]` and step 0 the answer is 20.

## Follow-ups

The first one comes from the preparation advice in the source. The others are mine.

1. Before you code, explain out loud how you will get the total without visiting every good subarray.
2. The values arrive one at a time. Give the total after each value. Write the generator `running_totals(values)`. Example 1 gives 3, 8, 25, 63, 82.
3. The array is fixed, and many queries ask for the answer on the slice from `left` to `right`, both included. Write a class `GoodSubarrayRanges(arr)` with the method `total(left, right)`. For example 1, `total(1, 3)` is 60 and `total(2, 4)` is 45.
4. How large can the answer become, and what does that mean in Java or C++?

## Assumptions

- **Equal blocks:** Subarrays are told apart by position. Example 1 therefore counts the value 6 as a single element twice.
- **Single elements:** A single element satisfies both statements, but it counts once.
- **Equal neighbors:** A step of 0 is not good in the base problem.
- **Empty array:** The answer is 0, and the count is 0.
- **Values:** The values are integers of any sign. The code does not check their type.
- **Step 0:** In variant 2, `+0` and `-0` are the same rule, so each block of equal values counts once. A negative `step` raises `ValueError`.
- **Bad slice:** `total` raises `IndexError` unless `0 <= left <= right < len(arr)`.
