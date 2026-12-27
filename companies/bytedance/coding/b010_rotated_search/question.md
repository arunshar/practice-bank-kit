# b010: Find a target in a rotated sorted array

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged, and one note mentions a 2027 summer intern screen | **Round:** phone screen and final round, 45 minutes | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 2

**Source:** a reported ByteDance interview (Aug 2026). A full question page and a short listing card were available. Both identify the problem as LeetCode 33.

## Problem

Someone took a list of distinct integers in ascending order and rotated it. A rotation moves some number of elements from the front to the back and keeps their order. You do not know how many elements were moved, and the number can be zero.

You receive the rotated list `nums` and an integer `target`. Return the index of `target` in `nums` as it was given to you. Return `-1` when `target` is not in the list.

Write `search_rotated(nums, target) -> int`.

## Examples

These two examples come from the source:

| nums | target | result |
|---|---|---|
| `[4,5,6,7,0,1,2]` | `0` | `4` |
| `[4,5,6,7,0,1,2]` | `3` | `-1` |

These examples are mine, and they show the edge cases:

| nums | target | result | what it covers |
|---|---|---|---|
| `[]` | `5` | `-1` | empty list |
| `[1]` | `1` | `0` | one element, present |
| `[1]` | `0` | `-1` | one element, absent |
| `[1,2,3,4,5]` | `4` | `3` | no rotation |
| `[5,1,2,3,4]` | `5` | `0` | the smallest value is at index 1 |
| `[2,3,4,5,1]` | `1` | `4` | the smallest value is at the last index |
| `[3,1]` | `1` | `1` | two elements |

## Constraints

- The values are distinct in the base problem.
- The expected running time is $O(\log n)$, where $n$ is the length of `nums`. A linear scan does not meet the requirement.
- The source gives no limits on the length or on the values.

## Variants

1. **Duplicates allowed (from the source):** Values may repeat. State how the worst case changes before you code. The source marks this version as the less common one. Write `search_rotated_with_duplicates(nums, target) -> int`, which returns any index that holds the target, or `-1`.

   | nums (these examples are mine) | target | result |
   |---|---|---|
   | `[2,5,6,0,0,1,2]` | `0` | `3` or `4` |
   | `[2,5,6,0,0,1,2]` | `3` | `-1` |
   | `[1,0,1,1,1]` | `0` | `1` |
   | `[1,1,1,0,1]` | `0` | `3` |

2. **Rotation point (mine, for extra practice):** Write `find_rotation_start(nums) -> int`. It returns the index where the original sorted list starts, or `0` when there was no rotation. Values may repeat.

   | nums | result |
   |---|---|
   | `[4,5,6,7,0,1,2]` | `4` |
   | `[1,2,3]` | `0` |
   | `[1,1,3,1]` | `3` |

3. **Two separate steps (mine):** Write `search_rotated_two_step(nums, target) -> int` for distinct values. It finds the rotation point first and then searches for the target. Compare it with the base solution.

4. **Smallest index with duplicates (mine):** Write `first_index_with_duplicates(nums, target) -> int`. It returns the smallest index in `nums` that holds the target. For `[1,1,3,1]` and target `1` the result is `0`.

## Follow-ups

1. **From the source:** An intern screen removed the promise of distinct values. What changes when the values at the ends of the range are equal, and why may the range have to shrink by one at each end?
2. **From the source:** State the worst case with duplicates before you code. Can any algorithm do better?
3. **From the source:** Dry-run your boundary choices aloud. Why is each comparison strict or not strict?
4. **From the source:** Which tests would you write? The source lists one element, no rotation, a pivot at either end, a missing target and repeated values.
5. **Mine:** What changes when many queries arrive for the same array?
6. **Mine:** Which index do you return when the target repeats?

## Round context

The version with distinct values came late in a software engineer loop, after a wide oral technical drill. The version with duplicates came after questions on cache and database fundamentals. The source warns that unexplained conditions and silent off-by-one fixes weaken code that is otherwise correct.

## Assumptions

- **Empty list:** The source does not state the result. This entry returns `-1`.
- **Index with duplicates:** The source does not say which index to return. `search_rotated_with_duplicates` may return any index that holds the target, and the tests accept each of them. `first_index_with_duplicates` returns the smallest index in `nums`, which is not necessarily the first copy in the original sorted order.
- **Rotation amount:** A rotation by zero or by a multiple of $n$ leaves the list sorted, and this is a legal input.
- **Rotation point rule:** `find_rotation_start` returns the one index `i` with `nums[i - 1] > nums[i]`. When no such index exists, it returns `0`. This includes an empty list, a list with one element, and a list whose values are all equal.
- **Order:** The original order is ascending. A descending list needs the comparisons reversed, and it is out of scope.
- **Tie rule:** A target equal to an end value of the sorted half is inside that half. A target equal to the middle value is returned at once.
- **Input checks:** The code trusts the caller that `nums` is a rotated ascending list. Checking this reads all $n$ values, and that would break the $O(\log n)$ bound. The result is not defined for other input. The functions take no index or label from the caller, so there is no index to validate.
- **Mutation:** The functions do not change `nums`.
