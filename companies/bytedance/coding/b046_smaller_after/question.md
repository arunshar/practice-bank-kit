# b046: Count smaller values to the right of each element

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE, full time. **Level:** experienced hire. **Round:** not stated. **Reported month:** Oct 2026. **Mentions:** 1. **Difficulty:** not tagged.

**Source:** a reported ByteDance interview (Oct 2026). One report carries this question. The candidate's own text names a different problem, LeetCode 352, so it is not confirmed that this question was asked. The source gives the full statement and one example, but its hints and test cases were not available.

## Problem

You receive an array `nums` of `n` integers. For each index `i`, count the elements that stand to the right of `i` and are strictly smaller than `nums[i]`. Return the `n` counts in index order. Write `count_smaller_after(nums)`.

**Text format of the report:** The first line holds `n`, and the second line holds the `n` integers. Print the `n` counts on one line. Write `solve_text(text)` for this form.

## Examples

This example comes from the source:

| nums | Output | Reason |
|---|---|---|
| `[5, 2, 6, 1]` | `[2, 1, 1, 0]` | The value 5 is followed by the smaller values 2 and 1. The values 2 and 6 are each followed by the smaller value 1. Nothing follows the last value. |

In the text format, the input is `4` and then `5 2 6 1`, and the output is `2 1 1 0`.

I wrote these examples to cover the edge cases:

| nums | Output | Reason |
|---|---|---|
| `[7]` | `[0]` | A single element has nothing to its right. |
| `[2, 2, 2]` | `[0, 0, 0]` | Equal values do not count. |
| `[-1, -1, -2]` | `[1, 1, 0]` | Both copies of -1 count the value -2, and the first copy does not count the second. |
| `[1, 2, 3, 4]` | `[0, 0, 0, 0]` | No later value is smaller. |
| `[4, 3, 2, 1]` | `[3, 2, 1, 0]` | Every later value is smaller. |

## Constraints

- `1 <= n <= 100000`.
- `-10000 <= nums[i] <= 10000`.

## Variants

The source shows no variant. I added all of these:

1. **Total only:** Return one number, which is the count of pairs `i < j` with `nums[i] > nums[j]`. Such a pair is called an inversion. Write `count_inversions(nums)`.
2. **Equal values count:** For each `i`, count the later elements that are smaller than or equal to `nums[i]`. Write `count_at_most_after(nums)`.
3. **Limited reach:** You also receive an integer `k`. For each `i`, count the smaller elements only among the next `k` positions, which are `i + 1` to `i + k`. Write `count_smaller_within(nums, k)`.

## Follow-ups

The source shows no follow-up. I added all of these:

1. Can you solve it without a tree?
2. The values arrive one at a time from right to left, and you must answer after each one. You know only the smallest and largest possible value. What changes? Write a class `RunningSmallerCounter(low, high)`. Its method `push(value)` returns how many earlier values are strictly smaller, and then it stores the value.
3. Why not keep a sorted list and use binary search?
4. The array is too large for one machine. How would you split the work?
5. Someone changes one element after you have computed the counts. What do you do?

## Assumptions

1. **Tie rule:** Only strictly smaller values count, as the source says. Equal values do not count, except in variant 2.
2. The element at `i` never counts itself. The last count is 0 in the base problem.
3. The functions accept an empty array and return an empty list. The text format needs `n >= 1`, so a smaller `n` raises `ValueError`.
4. Values are integers. The array functions also accept values outside the stated limits, and they do not check the type of each value.
5. The functions do not change their input.
6. **Reach rule for variant 3:** Position `i + k` is included. With `k = 0` every count is 0. A `k` larger than the array gives the base answer. A negative `k` raises `ValueError`.
7. **Range rule for follow-up 2:** Both ends of the range are allowed values. A value outside the range raises `ValueError` and is not stored. A range whose low end is above its high end also raises `ValueError`.
8. The text function accepts any whitespace between values. A missing value, an extra value, or a token that is not an optional minus sign followed by ASCII digits raises `ValueError`. It does not enforce the upper limit on `n` or the limits on the values.
