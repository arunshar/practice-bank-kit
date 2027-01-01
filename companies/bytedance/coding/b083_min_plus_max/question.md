# b083: Subarray with the largest min plus max

**Metadata:** kind coding | topic two pointers and sliding window | role SWE | level untagged (the one linked report is about an intern screen) | round phone screen, 30-minute coding question | reported month Nov 2025 | mentions 1 (a single report) | difficulty medium

**Source:** This is a reported ByteDance interview (Nov 2025). The full question page was available. It gives the signature, the positive values, the minimum length of 2, the return value and one example. Its tags are array, two pointers and math. The source calls this a custom question. It has no single standard form, so the Assumptions section states every other choice.

## Problem

You receive an array of positive integers. A subarray is a run of neighboring elements, and here it must hold at least 2 elements. The score of a subarray is its smallest element plus its largest element. Return the highest score that any allowed subarray reaches.

Write `largest_min_max_sum(values) -> int`. The source calls it `largestMinMaxSum(nums)`, and it also returns one integer.

The source advises two things besides the code. Confirm the minimum length before you start, because it changes the answer. Be ready to give a short spoken proof that your method is correct.

## Examples

The first example comes from the source. The others were written for this bank.

| Array | Answer | Reason |
|---|---|---|
| `[5, 12, 9, 6, 4]` | 21 | Source example. `[12, 9]` has minimum 9 and maximum 12. |
| `[4, 1, 6, 3, 5]` | 9 | `[6, 3]` has minimum 3 and maximum 6. |
| `[9, 1, 1, 8, 7]` | 15 | `[8, 7]` scores 15, and no subarray that holds the 9 scores more than 10. |
| `[3, 3, 5]` | 8 | `[3, 5]` scores 8, and the whole array also scores 8. |
| `[7, 1]` | 8 | The whole array is the only allowed subarray. |
| `[2, 2, 2]` | 4 | Every allowed subarray scores 4. |
| `[6]` | `ValueError` | No subarray has 2 elements. |

## Constraints

The source says that the values are positive integers and that the subarray has at least 2 elements. It gave no size limits. For practice, use these limits, which were chosen for this bank:

- The length of the array is from 2 to 200,000.
- Each value is from 1 to 1,000,000,000.

## Variants

The source listed no variant. These five were written for this bank.

1. **Return the location:** Return the inclusive start and end indices of a best subarray. When several tie, return the shortest one, and then the leftmost one.
2. **Length at least K:** Every allowed subarray must now hold at least `K` elements. Return the highest minimum plus maximum. For `[9, 1, 1, 8, 7]` and `K = 3`, the answer is 10.
3. **Product:** The score is the minimum times the maximum, and the values may now be negative or zero. For `[1, 9, 1, 4, 5]`, the answer is 20, although the best sum is 10 and comes from a different pair.
4. **Smallest score:** Return the lowest minimum plus maximum over all subarrays of length 2 or more. For `[9, 1, 1, 8, 7]`, the answer is 2.
5. **Range queries with updates:** Answer many queries that ask for the best score inside `values[left..right]`. Single values may change between queries.

## Follow-ups

The source listed no follow-up question. Its advice is to argue the correctness out loud, and question 8 covers that. The others were written for this bank.

1. Does your method still work when the values can be negative?
2. The values arrive one at a time and cannot be stored. What do you keep?
3. What changes if the subarray also has a maximum length?
4. What changes if you may pick any 2 or more elements, and they do not need to be neighbors?
5. What if the score is the maximum minus the minimum?
6. What if the array is circular?
7. How would you split the work across several machines?
8. **From the source's advice:** Prove in two or three sentences that your method is correct.

## Assumptions

- **Fewer than 2 elements:** The source did not state this case. The code raises `ValueError`, because no allowed subarray exists. It does so for the empty array too.
- **Return value (source rule):** The function returns one integer, which is the minimum plus the maximum of the best subarray. It does not return the subarray.
- **Minimum length (source rule):** The subarray holds more than one element. If one element were allowed, it would score twice its own value.
- **Ties:** Ties do not change the score. Variant 1 returns the shortest best subarray, and among those the one with the smallest start index. For `[3, 3, 5]` it returns `(1, 2)`, although the whole array has the same score and starts earlier.
- **Equal values:** The minimum and the maximum may be equal, and they count separately. So `[2, 2]` scores 4.
- **Zero and negative values:** The problem promises positive values. The code does not check this promise, because the method is correct for all integers.
- **K:** `K` may be from 1 to the length of the array, and any other `K` raises `ValueError`. When `K` is 1, a single element is its own minimum and maximum, so it scores twice its value.
- **Query bounds:** `left` and `right` are both included, and `left < right` is required. Negative or out-of-range indices raise `ValueError`, for queries and for updates.
- **Integer size:** Python integers do not overflow. In C++, two values of 1,000,000,000 have a sum that still fits a signed 32-bit integer, but a product needs 64 bits.
