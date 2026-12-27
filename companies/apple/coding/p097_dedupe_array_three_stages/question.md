# p097: Deduplicate an unsorted integer array in three stages

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Feb 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026).

## Problem

You receive an array of integers in no particular order. Return an array that holds each distinct value exactly once.

The signature is `dedupe(nums: list[int]) -> list[int]`. The Java form is `int[] dedupe(int[] nums)`.

The interviewer asks for this in three stages, and each stage is stricter.

1. **Stage 1:** There are no restrictions. The output may be in any order.
2. **Stage 2:** The output must keep the order in which each value first appears.
3. **Stage 3:** The task is stage 1 again, so any output order is fine. You may not use an extra data structure, such as a hash set, a hash map or a helper list. You may not call a built-in sort. If you want to sort, you write the sort yourself. The interviewer applies this rule literally.

## Examples

The source shows no examples. All of the examples below are mine.

| Input | Stage 1 and stage 3 (any order) | Stage 2 |
|---|---|---|
| `[4, 1, 4, 3, 1]` | `[1, 3, 4]` | `[4, 1, 3]` |
| `[]` | `[]` | `[]` |
| `[7, 7, 7]` | `[7]` | `[7]` |
| `[-2, 5, -2, 0]` | `[-2, 0, 5]` | `[-2, 5, 0]` |

## Constraints

- The source states no limit on the input size or on the values.
- In the reported session, the interviewer expected you to treat the values as unbounded.

## Variants

- **Stage 1:** `dedupe(nums)`.
- **Stage 2:** `dedupe_in_order(nums)`.
- **Stage 3:** `dedupe_without_helpers(nums)`.
- **Stage 3 with order kept (mine, built on a point the source raises):** `dedupe_in_order_without_helpers(nums)`.
- **Harder form of the line above (mine):** `dedupe_in_order_without_helpers_large(nums)`. It is meant for large inputs. You may overwrite entries of your working copy with other integers of any size.
- **Return a length (the source mentions this pattern):** `dedupe_in_place(nums) -> int`. It changes `nums` so that its first `k` entries are the distinct values, and it returns `k`. No extra data structure or built-in sort is allowed.
- **Small value range (from the source):** `dedupe_bounded(nums, limit)`. Every value lies in `0..limit`, and the output keeps first-appearance order.

## Follow-ups

- In stage 3, if you propose sorting, write the sort yourself.
- In the reported session, the interviewer banned bubble sort by name. Some versions of the question also ban quicksort.
- What changes if the caller needs the original order in stage 3?
- What changes if the values are known to lie in a small range?

## Assumptions

- **New array:** Every function except `dedupe_in_place` returns a new list and leaves `nums` unchanged.
- **Working copy:** In stage 3, one copy of the input that becomes the output is allowed. It does not count as a helper structure.
- **Equality:** Two entries are duplicates when they are equal integers. Negative values and very large values are allowed.
- **Empty input:** The result is an empty list, and `dedupe_in_place` returns 0.
- **Tail after `dedupe_in_place`:** The entries from index `k` onward are unspecified. The length of `nums` may stay the same.
- **Prefix order of `dedupe_in_place`:** The first `k` entries may be in any order.
- **Bounded variant:** `limit` is included in the range. A negative `limit`, or a value outside `0..limit`, raises `ValueError`.
- **Length in stage 3:** The number of distinct values is not known in advance.
