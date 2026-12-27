# s096: Kth missing positive number

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** Software Engineer or untagged | **Level:** not shown | **Round:** not shown | **Reported month:** not shown | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Microsoft interview (month not shown). Only the title was available. The statement below follows the standard form of this well-known problem, and the examples, variants and follow-ups were written for this bank.

## Problem

You get a list `numbers` of positive integers in strictly increasing order, and an integer `k` that is at least 1.

Some positive integers do not appear in `numbers`. Write those missing integers in increasing order, starting from 1. Return the one in position `k`, where the first missing integer has position 1.

Write `kth_missing_positive(numbers, k)`.

The missing integers never run out, because every integer above the last element is missing too.

## Examples

The source shows no example. All of these were written for this bank.

| `numbers` | `k` | Missing integers | Answer |
|---|---|---|---|
| `[2, 3, 5, 9]` | 1 | 1, 4, 6, 7, 8, 10, ... | 1 |
| `[2, 3, 5, 9]` | 4 | 1, 4, 6, 7, 8, 10, ... | 7 |
| `[2, 3, 5, 9]` | 6 | 1, 4, 6, 7, 8, 10, ... | 10 |
| `[1, 2, 3]` | 2 | 4, 5, 6, ... | 5 |
| `[10]` | 9 | 1 to 9, 11, ... | 9 |
| `[10]` | 10 | 1 to 9, 11, ... | 11 |
| `[]` | 5 | 1, 2, 3, ... | 5 |

## Constraints

The source states no limits. This bank uses these limits.

- The list holds 0 to $10^6$ values, and `k` can be as large as $10^{18}$. Your running time should not grow in proportion to `k`.
- The list is strictly increasing, so it has no duplicates.
- Start with any correct solution. Then answer without reading every element.

## Variants

The source shows none. These are likely changes that an interviewer could make.

1. **Count from the first element:** `kth_missing_after_first(numbers, k)` counts only the missing integers that are larger than `numbers[0]`. The list is strictly increasing, it is not empty, and it may hold zero or negative values. For `[4, 7, 9, 10]`, the missing integers are 5, 6, 8, 11, and so on. The answer is 5 for `k = 1` and 8 for `k = 3`.
2. **Messy input:** `kth_missing_unsorted(values, k)` receives integers in any order, with possible duplicates, zeros and negatives. It returns the `k`-th missing positive integer. For `[5, 3, -1, 3, 2, 9]` and `k = 4`, the answer is 7.
3. **Many queries:** `kth_missing_many(numbers, queries)` receives one sorted list and a list of `k` values in any order. It returns the answers in the order of the queries. For `[2, 3, 5, 9]` and `[6, 1, 4]`, the result is `[10, 1, 7]`.

## Follow-ups

The source shows none. These were written for this bank.

1. Can you prove that your fast solution reads as few elements as possible in the worst case?
2. What changes if the list may contain duplicates but is still sorted?
3. What if the numbers arrive as a sorted stream that is too large for memory?
4. What if numbers are inserted and deleted between queries?
5. What could go wrong with the arithmetic in C++ or Java?

## Assumptions

- **Positions:** `k` counts from 1. A `k` below 1 raises `ValueError` in every function.
- **Start of the count:** the base problem counts from 1, even when the list starts much later.
- **Element equal to a candidate:** a number in the list is never an answer. If the list holds `x`, the answer moves past `x`.
- **Empty list:** the base problem returns `k`. Variant 1 raises `ValueError`, because it has no first element.
- **Validity of the sorted list:** the base function and variant 1 trust the caller on the ordering, because a full check would read every element. The base function still raises `ValueError` when the first element is below 1.
- **Full checking:** variant 3 checks the whole list once and raises `ValueError` when it is not strictly increasing or not positive.
- **Zeros and negatives in variant 2:** they are ignored, because they are not positive.
- **Input safety:** no function changes its input.
