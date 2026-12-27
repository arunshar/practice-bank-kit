# s041: Delete and earn: maximum points with neighbor values removed

**Metadata:** kind: coding | topic: dynamic programming on 1-D arrays and grids | roles: SWE | level: intern | round: online assessment (75 minutes, second question) | reported month: Sep 2026 | mentions: 1 | difficulty: medium

**Source:** This is a reported Microsoft interview (Sep 2026). The source states the rules in a short form and shows no examples, limits or function signature. The candidate said that the assessment called the problem "Maximize Score" and that it was LeetCode 740 with only the name changed.

## Problem

You have a list of integers. You play a game of repeated moves on it.

In one move, you pick any element that is still in the list. Call its value `v`. You score `v` points, and that one element leaves the list. The move also deletes every remaining element whose value is `v - 1` or `v + 1`, and you score nothing for those. Other copies of `v` stay in the list.

You may keep making moves until the list is empty.

**Base task:** Return the largest total score that you can reach.

**Function to write:** `max_points(nums) -> int`

## Examples

The source shows no examples. All of these were written for this bank.

| Example | nums | Answer | Reason |
|---|---|---|---|
| 1 | `[6, 7, 8]` | `14` | Pick 6, which deletes 7. Then pick 8. |
| 2 | `[3, 4, 4, 4, 5]` | `12` | Pick 4 three times. The first pick deletes 3 and 5. |
| 3 | `[8, 8, 8]` | `24` | Copies of one value do not delete each other. |
| 4 | `[10, 20, 21, 10]` | `41` | Pick 10 twice and 21 once. The value 10 is far from the others. |
| 5 | `[6, 6, 7, 8, 9, 9]` | `30` | Pick both 6s and both 9s. The values 7 and 8 are lost. |
| 6 | `[]` | `0` | No move is possible. |

## Constraints

The source gives no size limits. It only warns that the range of values matters and that values between the smallest and the largest may be missing. This bank uses the following limits, which are a choice.

- `0 <= len(nums) <= 100000`
- Every `nums[i]` is an integer with `1 <= nums[i] <= 10**12`.

## Variants

The source reports no variants. These two were added for practice.

1. **Report the values:** Return the distinct values that you pick in one best game, in increasing order. Write `choose_values(nums) -> list[int]`. For `[6, 6, 7, 8, 9, 9]` the answer is `[6, 9]`.
2. **Wider deletion:** Picking `v` now deletes every remaining element whose value differs from `v` by at least 1 and at most `reach`. Write `max_points_with_reach(nums, reach) -> int`. For `[6, 7, 8]` the answer is `14` with `reach = 1` and `8` with `reach = 2`.

## Follow-ups

The source reports no interviewer follow-ups. Its practice advice asks for a written reason why adjacent values conflict while separated values do not, which is follow-up 1. The others were added for practice.

1. Explain why neighboring values conflict and why values with a gap between them do not. Then argue that your method is correct.
2. The values can be as large as `10**12`. Which approaches break, and does yours?
3. What changes if the list can hold zero or negative values?
4. Numbers arrive one at a time, and you must report the best score after each arrival. What do you store?
5. The values now sit on a circle, so the largest allowed value `M` and the value `1` are also neighbors. What changes?

## Assumptions

- **Positive values:** The source assumes positive values, so a value below 1 raises `ValueError`. A boolean or any other non-integer also raises `ValueError`.
- **Empty input:** The score is `0`, and the list of chosen values is empty.
- **One pick, one element:** A pick scores one element. The other copies of `v` stay and can be picked later.
- **Neighbor rule:** Values that differ by exactly 1 are neighbors. Values that differ by 2 or more do not affect each other in the base task.
- **Reach rule:** A difference equal to `reach` is deleted, and a difference of `reach + 1` is not. So `reach = 1` is the base task, and `reach = 0` deletes nothing extra. A negative or non-integer `reach` raises `ValueError`.
- **Stopping early:** You may stop at any time. With positive values this never beats playing on, so the rule does not change the answer.
- **Ties:** The best score does not depend on ties. In variant 1, any set of values that reaches the best score is accepted.
- **Input safety:** The functions do not change the input list, and its order does not matter.
