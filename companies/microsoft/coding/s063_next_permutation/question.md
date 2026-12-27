# s063: Next permutation (variant)

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer (Azure Compute) | **Level:** not stated | **Round:** onsite round 4 of 4 | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** This is a reported Microsoft interview (Oct 2026). The report dates the interview itself to the July to September 2026 period. Only a title was available. The report says that the round used a variant of the next permutation problem, and it does not say what was different. The problem below is the standard form. The variants are guesses at what the interviewer may have changed.

## Problem

You receive a list of integers `nums`. Think of every different order in which its values can be arranged, and list those orders in dictionary order. Dictionary order compares two arrangements at the first position where they differ, and the smaller value there comes first.

Change `nums` into the arrangement that comes right after its current one in that list. If `nums` is already the last arrangement, change it into the first one, which is ascending order.

Make the change inside the given list, use only constant extra memory, and return nothing. The values may repeat.

## Examples

The source showed no example. All of these examples were written for this bank.

| `nums` before | `nums` after | Reason |
|---|---|---|
| `[1, 4, 2, 3]` | `[1, 4, 3, 2]` | Swapping the last two values gives the next order. |
| `[2, 5, 4, 1]` | `[4, 1, 2, 5]` | No later order starts with 2, so the next one starts with 4. |
| `[5, 3, 2]` | `[2, 3, 5]` | This is the last order, so the list wraps to the first. |
| `[2, 3, 3, 1]` | `[3, 1, 2, 3]` | The values repeat, and the result is still strictly later. |
| `[-1, 0, -3]` | `[0, -3, -1]` | Negative values follow the same rule. |
| `[4, 4]` | `[4, 4]` | Only one arrangement exists. |
| `[7]` | `[7]` | Only one arrangement exists. |

## Constraints

The source gave no limits. The length limit is from the standard form, and the rest was chosen for this bank.

- The length of `nums` is from 1 to 100 in the standard form. The bank tests also use an empty list and much longer lists.
- Each value is an integer of any sign.
- The extra memory must be $O(1)$.

## Variants

The source says that a variant was asked and does not describe it. These six are common changes to the problem and were written for this bank. None of them is confirmed as the one that was asked.

1. **Previous permutation:** Move to the arrangement right before the current one. Wrap from the first arrangement to the last.
2. **Report the wrap:** Make the same change as the base problem, and also return `True` when the result is later in the order. Return `False` when the list wrapped around.
3. **List every arrangement:** Produce each different arrangement of the values exactly once, in dictionary order, without a set of seen results.
4. **Next larger number:** Given a non-negative integer, return the smallest larger integer that uses exactly the same decimal digits. Return -1 when none exists.
5. **Jump k steps:** Give the result of applying the base step `k` times, where `k` can be far too large for a loop.
6. **Previous order with one swap:** Exchange the values at exactly two positions so that the result is earlier than the current order, and as late as possible among such results. Leave the list unchanged when no exchange gives an earlier order. Example written for this bank: `[3, 1, 1, 3]` becomes `[1, 3, 1, 3]`.

## Follow-ups

The source listed no follow-up. An interviewer could reasonably ask these questions, which were written for this bank.

1. Can you prove that no arrangement lies between the input and your result, also when values repeat?
2. Can any part of your method run faster than linear time, and does that change the total bound?
3. What does one step cost on average when you generate all arrangements of distinct values?
4. What changes if the values are in a singly linked list?
5. How would you test this function?

## Assumptions

- **Return value:** The base function changes the list and returns `None`.
- **Repeated values:** Equal values are interchangeable, so two orders that look the same count as one arrangement. The step therefore moves to a strictly later order unless it wraps.
- **Ties:** Two equal values never count as smaller or larger than each other. Trading their places is therefore not a step to a later order.
- **One arrangement only:** A list with one value, or with all values equal, stays the same. This counts as a wrap, so variant 2 returns `False`.
- **Empty list:** An empty list stays empty and counts as a wrap. Variant 3 yields one empty arrangement for it.
- **Input of variant 3:** The caller's values can come in any order, and the caller's list is not changed. Each result is a separate list.
- **Variant 4 limits:** There is no 32-bit limit on the result. A negative number raises `ValueError`.
- **Variant 5 wrap:** The steps wrap around as in the base problem. `k = 0` changes nothing, and a negative `k` raises `ValueError`.
- **Variant 6:** There is no wrap. Positions that hold equal values do not give an earlier order when exchanged, so they never count as a valid exchange. A list with fewer than two values stays unchanged.
- **Which variant to solve first:** The variant is unknown, so the base problem is the main task and each variant is a separate function.
- **Value type:** The values are integers, so any two of them can be compared. A floating-point NaN has no place in the order and is not supported.
