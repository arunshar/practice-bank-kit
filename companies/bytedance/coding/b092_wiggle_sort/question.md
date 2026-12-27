# b092: Wiggle sort

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** untagged. **Level:** untagged. **Round:** untagged. **Reported month:** not shown. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (month not shown). Only the title of the question was available. The statement below is the standard problem with this name, and the examples, variants and follow-ups are mine.

## Problem

You receive a list of numbers `nums`. Reorder it in place so that the values go up, then down, then up again, and so on:

`nums[0] <= nums[1] >= nums[2] <= nums[3] ...`

Every value at an odd index is therefore a peak, and it is at least as large as its neighbors. Every value at an even index is a valley, and it is at most as large as its neighbors.

The list must keep exactly the same values with the same counts. Many orders can satisfy the rule, and any one of them is accepted.

Write `wiggle_sort(nums)`. The function changes the list and returns nothing.

## Examples

The source shows no example. I wrote all of these. Each output is one valid answer among several.

| Input | One valid output | Reason |
|---|---|---|
| `[7,2,9,4,4,1]` | `[2,9,4,7,1,4]` | 2 <= 9 >= 4 <= 7 >= 1 <= 4 |
| `[5,5,5]` | `[5,5,5]` | Equal neighbors satisfy a rule that uses `<=` and `>=`. |
| `[1,2,3,4,5]` | `[1,3,2,5,4]` | 1 <= 3 >= 2 <= 5 >= 4 |
| `[2,1]` | `[1,2]` | Index 1 must hold the peak. |
| `[]` and `[8]` | `[]` and `[8]` | There is no adjacent pair to check. |

## Constraints

- The source gives no limits on the length or on the values.
- The list can be empty, and it can hold repeated and negative values.
- The change happens inside the given list. Aim for linear time and constant extra space.

## Variants

Both variants are my additions.

1. **Strict rule:** Two standard problems share this name. The second one asks for `nums[0] < nums[1] > nums[2] < nums[3] ...`, so equal neighbors are not allowed. For example, `[2,2,3,1]` can become `[2,3,1,2]`. Some inputs have no answer, such as `[5,5]` and `[2,1,2]`. Write `wiggle_sort_strict(nums)`. Follow-up 3 asks for a faster version, `wiggle_sort_strict_linear(nums, rng=None)`, where `rng` is an optional random number generator.
2. **Peak first:** The list starts with a peak, so the rule is `nums[0] >= nums[1] <= nums[2] >= nums[3] ...`. For example, `[1,2,3,4,5]` can become `[2,1,4,3,5]`. Write this as `wiggle_sort(nums, peak_first=True)`.

## Follow-ups

The source shows no follow-up. I expect these questions in an interview.

1. Can you avoid sorting, and can you prove that your single pass is correct? For comparison, write the version that sorts first as `wiggle_sort_by_sorting(nums)`.
2. When does the strict rule have no answer, and how do you detect that case?
3. Can you solve the strict rule in linear time and constant extra space?
4. The values arrive as a stream that does not fit in memory. Can you still produce a valid order? The function is `wiggle_stream(values)`, and it yields the values in their new order.
5. How would you test a function that has many correct outputs?

## Assumptions

1. **Which rule:** The base problem uses the non-strict rule with `<=` and `>=`. The title alone does not settle this, so the strict rule is Variant 1.
2. **Tie rule:** Equal neighbors are valid in the base problem, and the code never swaps an equal pair. Equal neighbors are invalid in the strict variant.
3. **Short lists:** A list with zero values or one value is already valid under every rule.
4. **Which answer:** Any valid order is accepted, so a test must check the rule and the counts of the values. The helper `is_wiggle(nums, strict=False, peak_first=False)` checks the rule. The original order of the values does not need to be kept.
5. **No strict answer:** The strict functions raise `ValueError` when no strict order exists. The sorting version then leaves the list unchanged. The linear version can leave the same values in a different order.
6. **Values:** All values can be compared with each other. NaN is outside the problem, because every comparison with NaN is false.
7. **Rank argument:** The helper `kth_smallest(nums, k, rng=None)` returns the k-th smallest value and counts from 0. It may reorder `nums`. It raises `ValueError` when the rank is negative or too large.
