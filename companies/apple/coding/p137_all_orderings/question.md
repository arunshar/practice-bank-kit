# p137: List every ordering of distinct integers

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Jan 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (Jan 2026). The source gives the task, three examples and the limits. It names no function and lists no follow-ups. The answers to the variants and to follow-ups 1 to 3 are reused from the linkedin bank (l038).

## Problem

You get a list of integers called `nums`. No value appears twice.

Return every possible ordering of the whole list. Each ordering is a list that uses each element exactly once. The orderings may come back in any order.

For practice, you write `permute(nums)`, which returns a list of lists.

## Examples

The first three examples come from the source. The last two are mine.

| `nums` | Output, in any order |
|---|---|
| `[1,2,3]` | `[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]` |
| `[0,1]` | `[[0,1],[1,0]]` |
| `[1]` | `[[1]]` |
| `[5,-5]` | `[[5,-5],[-5,5]]` |
| `[]` | `[[]]` |

## Constraints

From the source:

- The list has between 1 and 6 elements.
- Each value is between -10 and 10.
- All values are different.

## Variants

The source lists no variants. These three are mine.

1. **Repeated values:** Now a value may appear more than once. Return every distinct ordering once. The function is `unique_permutations(nums)`. For `[1,1,2]`, the result is `[[1,1,2],[1,2,1],[2,1,1]]` in any order.
2. **Sorted order, one at a time:** Give the caller the distinct orderings in increasing lexicographic order, and do not hold all of them in memory. The function is `iter_unique_permutations(nums)`. For `[2,1,1]` it gives `[1,1,2]`, then `[1,2,1]`, then `[2,1,1]`.
3. **Shorter orderings:** Return every distinct ordering that uses exactly `length` of the elements. The function is `unique_arrangements(nums, length)`. For `[1,2,3]` with length 2, the result is `[[1,2],[1,3],[2,1],[2,3],[3,1],[3,2]]` in any order.

## Follow-ups

The source lists no follow-ups. These are mine.

1. The caller wants only the number of distinct orderings. The function is `count_unique_permutations(nums)`. For `[1,2,3]` it returns 6, and for `[1,1,2]` it returns 3.
2. Given one ordering, return the one that comes right after it in lexicographic order, or `None` when it is the last one. The function is `next_permutation(nums)`. For `[1,3,2]` it returns `[2,1,3]`.
3. Return the ordering at place `k` in lexicographic order, where the first place is 1, without producing the earlier ones. The function is `kth_unique_permutation(nums, k)`. For `[1,2,3]` and `k = 4` it returns `[2,3,1]`.
4. Why is the limit of the source only 6 elements? What happens at 10 or 15?
5. Which helper lists does your `permute` keep? Can you write it with fewer of them?

## Assumptions

- **Output order:** Any order is accepted for `permute`, `unique_permutations` and `unique_arrangements`. Lexicographic order is part of the contract only for `iter_unique_permutations`, `next_permutation` and `kth_unique_permutation`. Values compare as integers.
- **Repeated values:** `permute` raises `ValueError` when a value repeats, because the source promises distinct values. The other functions accept repeats. Equal elements cannot be told apart, so swapping them does not create a new ordering.
- **Empty list:** The source does not allow it. Here it has one ordering, the empty one, so the result is `[[]]` and the count is 1.
- **Limits:** The code does not enforce the limits on length and values. `permute` may raise `RecursionError` on a list of about 1000 elements. This is acceptable, because the full answer could not be stored anyway.
- **Length zero:** `unique_arrangements(nums, 0)` returns `[[]]`. A length that is negative, larger than the list, or not an integer raises `ValueError`.
- **Bad place:** A `k` below 1, above the number of distinct orderings, or not an integer raises `ValueError`.
- **Invalid values:** An element that is not an integer raises `ValueError`, and so does a boolean. Each function raises at the call, including `iter_unique_permutations`.
- **Independent results:** The input is not modified, and each returned ordering is its own list.
