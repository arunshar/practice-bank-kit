# p102: Values that appear once and have no adjacent value

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Dec 2025 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2025). The question page gives a full statement. It shows no variant and no follow-up.

## Problem

You get a list of integers `nums`. Write `find_lonely_numbers(nums)`. It returns every value `n` of the list that meets both rules:

1. `n` occurs exactly one time in `nums`.
2. The list holds neither `n - 1` nor `n + 1`, at any position.

Return the values in ascending order.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

| Example | `nums` | Result | Reason |
|---|---|---|---|
| 1 | [1, 3, 5, 7] | [1, 3, 5, 7] | Each value occurs once and has no adjacent value. |
| 2 | [1, 2, 5, 7] | [5, 7] | 1 and 2 are adjacent to each other. |
| 3 | [4, 4, 7, 9] | [7, 9] | 4 occurs twice. |
| 4 | [5, 5, 6] | [] | 5 occurs twice, and 6 still has the adjacent value 5. |
| 5 | [] | [] | The list is empty. |

## Constraints

- 0 <= len(nums) <= 10^5.
- -10^9 <= nums[i] <= 10^9.

## Variants

The source shows none. These three are my own practice extensions.

- **A, tool ban:** Write `find_lonely_numbers_restricted(nums)`. It returns the same result. The interviewer does not allow the built-in `set`, `dict` or `Counter`.
- **B, wider gap:** Write `find_lonely_numbers_within(nums, k)`. A value qualifies when it occurs once and no other value `m` of the list has `|m - n| <= k`.
- **C, live data:** Write a class `LonelyTracker`. `add(value)` receives one more integer. `lonely()` returns the qualifying values of everything added so far, in ascending order.

## Follow-ups

The source shows none. These are my own practice questions.

1. The interviewer bans hash-based containers. How do you solve the task now?
2. The rule changes from a gap of 1 to a gap of `k`. What changes in your code?
3. Values arrive one at a time, and you must answer at any moment. What do you keep?
4. The data does not fit on one machine. How do you split the work?
5. Can the result come out in ascending order without a general sort?

## Assumptions

- **Return value:** The function returns a new list and leaves the input unchanged.
- **Meaning of adjacent:** Adjacent refers to values that differ by 1. Positions in the list do not matter.
- **Repeated neighbor:** A neighbor that occurs many times still disqualifies `n`.
- **Range edges:** A value at -10^9 or 10^9 follows the same two rules. The code does not reject values outside this range, because Python integers do not overflow.
- **Bad input:** An item that is not an integer raises `ValueError`. A boolean is not accepted as an integer. In `LonelyTracker`, a rejected value changes nothing.
- **Gap k:** `k` is a whole number that is 0 or larger. A gap of exactly `k` disqualifies both values, and a gap of `k + 1` does not. With `k = 0`, only the first rule applies. A negative or non-integer `k` raises `ValueError`.
