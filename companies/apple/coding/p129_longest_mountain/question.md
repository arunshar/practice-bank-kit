# p129: Longest stretch that rises and then falls

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement and labels the frequency as a single report. It shows no function name, no variant and no follow-up.

## Problem

Call a list a mountain when it meets both rules:

1. It holds at least 3 numbers.
2. It has a peak that is neither the first nor the last item. The numbers strictly rise from the first item to the peak, and they strictly fall from the peak to the last item.

You get a list of integers `arr`. Look at every contiguous piece of `arr` that is a mountain, and return the length of the longest one. Return 0 when no piece is a mountain.

The function name in this bank is `longest_mountain(arr)`.

## Examples

Examples 1 and 2 come from the source. The others are mine.

| Example | `arr` | Result | Reason |
|---|---|---|---|
| 1 | [2, 1, 4, 7, 3, 2, 5] | 5 | The piece [1, 4, 7, 3, 2] rises to 7 and then falls. |
| 2 | [2, 2, 2] | 0 | No number is larger than its neighbor, so nothing rises or falls. |
| 3 | [1, 2, 3] | 0 | The piece never falls. |
| 4 | [3, 2, 1] | 0 | The piece never rises. |
| 5 | [1, 2, 2, 1] | 0 | The two equal numbers at the top break both strict rules. |
| 6 | [1, 3, 2, 5, 4, 0] | 4 | [1, 3, 2] and [2, 5, 4, 0] are both mountains, and they share the 2. |

## Constraints

- 1 <= len(arr) <= 10^4.
- 0 <= arr[i] <= 10^4.

## Variants

The source shows none. These four are my own practice extensions.

- **A, position:** Write `longest_mountain_span(arr)`. It returns the pair `(start, end)` of the first and last index of the longest mountain, both inclusive. The leftmost one wins a tie. It returns `None` when there is no mountain.
- **B, live data:** Write a class `MountainStream`. `add(value)` receives the next number and returns the length of the longest mountain among all numbers received so far. The object must not store the numbers.
- **C, count:** Write `count_mountains(arr)`. It returns how many contiguous pieces are mountains. Two pieces with different start or end positions count separately.
- **D, flat top:** Write `longest_flat_top_mountain(arr)`. The peak may now be one number or several equal numbers in a row. The rise and the fall must still be strict, and each must have at least one step. For example 5, the result is 4.

## Follow-ups

The source shows none. These are my own practice questions.

1. Can you solve it in one pass that never looks at an earlier item again?
2. The list is a circle, so the last item is followed by the first. What changes?
3. The list is too long for one machine. How do you split the work?
4. You may delete items from anywhere. What is the smallest number of deletions that leaves a mountain?
5. Many callers each ask for the longest mountain inside their own range `arr[l..r]`. What do you prepare?

## Assumptions

- **Contiguous:** You cannot skip items inside a piece.
- **Strict steps:** Two equal neighbors can never be in the same mountain. Variant D relaxes this only at the top.
- **Shared item:** The last item of one mountain may be the first item of the next one.
- **Empty list:** The stated limits start at one item. The functions in this bank also accept an empty list and treat it as a list with no mountain.
- **Input:** The functions leave `arr` unchanged. They assume that every item is an integer and do not check it. They also do not reject values or lengths outside the stated limits.
