# s038: Fewest distinct values whose removal halves the array

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** MLE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Oct 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The question write-up was readable in full, but it states the task in three short requirements. It shows no signature, no examples and no input limits. The candidate compared the task to LeetCode 1338.

## Problem

You get an array of integers, and a value may appear many times. You pick some distinct values. Every copy of each picked value is then deleted from the array.

Pick the values so that the deleted elements make up at least half of the original array. Return the smallest number of values that you can pick.

Write `min_values_to_halve(nums)`, which returns that number.

## Examples

The source shows no examples. All of these were written for this bank.

| # | `nums` | Returns | Reason |
|---|---|---|---|
| 1 | `[4, 9, 4, 1, 4, 9, 4, 1]` | 1 | Deleting 4 removes 4 of 8 elements, which is exactly half. |
| 2 | `[1, 1, 2, 2, 3, 3, 4, 5]` | 2 | No single value removes 4 elements, but 1 and 2 together do. |
| 3 | `[1, 1, 1, 2, 3, 4, 5]` | 2 | Half of 7 is 3.5, so 4 elements must go, and value 1 removes only 3. |
| 4 | `[7, 7, 7]` | 1 | One value covers the whole array. |
| 5 | `[1, 2, 3, 4, 5, 6]` | 3 | Each value removes one element, and 3 must go. |

## Constraints

The source gives no limits. This bank uses these:

- The length of `nums` is between 0 and 100,000, and it may be odd.
- The values are any Python integers, including negative ones.
- The input array must not be changed.

## Variants

1. **Linear time (from the source):** Write `min_values_to_halve_linear(nums)`. It returns the same number in expected $O(n)$ time.
2. **Return the values (written for this bank):** Write `choose_values_to_halve(nums)`. It returns one smallest set of values as a list. Any smallest set is accepted, in any order.
3. **Any target (written for this bank):** Write `min_values_to_remove(nums, target)`. At least `target` elements must be deleted, where `target` lies between 0 and the length of `nums`. This also covers an interviewer who rounds half of an odd length down.

## Follow-ups

The first three come from the preparation notes in the source. The rest were written for this bank.

1. How do you prove that no smaller set works? Producing the right number is not enough.
2. What changes when the length is odd?
3. How would you check your code against a slow but obviously correct method?
4. The array does not fit on one machine. How do you compute the answer?
5. Elements arrive one at a time, and the answer is needed after each arrival. What do you store?
6. Each value now has its own removal cost, and you want the lowest total cost. Does the same method still work?

## Assumptions

- **Odd length:** "At least half" is read literally. For length $n$, the number deleted must be at least $\lceil n/2 \rceil$. The source uses the same rule, but it advises confirming it, because the public version only has even lengths.
- **Exact half:** Deleting exactly half is enough.
- **Empty array:** The answer is 0, and the list variant returns `[]`, because there is nothing to delete.
- **Ties:** Several sets may have the smallest size. The count is the same for all of them, and the list variant may return any one.
- **All copies go:** Picking a value deletes every copy of it. Partial deletion is not allowed.
- **Bad target:** `min_values_to_remove` raises `ValueError` when `target` is negative or larger than the length. A target of 0 returns 0.
- **Names:** The source gives no signature, so the function names were chosen for this bank.
