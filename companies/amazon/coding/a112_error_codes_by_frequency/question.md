# a112: Sort error codes by frequency, then value

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not stated | **Round:** not stated, with a 30-minute time label | **Reported month:** not stated | **Difficulty:** easy | **Mentions:** 1

**Source:** a reported Amazon interview (month not stated). Only a short summary of two sentences was available. The source shows no examples, no limits and no function signature.

## Problem

A service writes integer error codes to a list, and the same code can appear many times. Reorder the list so that rare codes come before common codes.

The frequency of a code is the number of times it occurs in the whole list. Codes with a lower frequency come first. When two different codes have the same frequency, the smaller code comes first.

Return the full reordered list. Every occurrence stays, so the output has the same length as the input.

Write `sort_by_frequency(codes)`.

## Examples

The source gives no examples. All of these are mine.

| Input | Output | Reason |
|---|---|---|
| `[500, 404, 500, 403, 404, 500]` | `[403, 404, 404, 500, 500, 500]` | The frequencies are 1, 2 and 3. |
| `[8, 5, 8, 5, 2]` | `[2, 5, 5, 8, 8]` | Codes 5 and 8 both occur twice, so 5 comes first. |
| `[1, 1, 1, 9, 9, 7]` | `[7, 9, 9, 1, 1, 1]` | Frequency decides before value does. |
| `[3, -1, 2]` | `[-1, 2, 3]` | Every code occurs once, so value decides. |
| `[]` | `[]` | An empty list stays empty. |

## Constraints

The source gives no limits. I use these limits for practice.

- The list has $0 \le n \le 2 \times 10^5$ codes.
- Each code is an integer and can be negative.
- The input list must not change.

## Variants

The source lists no variants. These three are mine, and they are common changes to this problem.

1. **Most frequent first:** Write `sort_most_frequent_first(codes)`. A higher frequency now comes first, and ties still go to the smaller code.
2. **Ties by first appearance:** Write `sort_by_frequency_then_arrival(codes)`. A lower frequency comes first. Among tied codes, the code whose first occurrence is earlier in the input comes first, and all copies of one code stay together.
3. **Known small range:** Write `sort_bounded_codes(codes, max_code)`. Every code is between 0 and `max_code`, both ends included. The order is the same as in the base problem, and the running time must be linear in $n$ plus `max_code`.

## Follow-ups

The source lists no follow-ups. These are mine.

1. Can the running time depend on the number of distinct codes, and not only on $n$?
2. New codes keep arriving, and a dashboard asks for the current order from time to time. What do you store?
3. The log is too large for one machine. How do you produce the same order?
4. The caller wants only the $k$ rarest codes with their counts. What changes?

## Assumptions

- **Frequency:** It is counted over the whole input list and does not depend on position.
- **Tie rule:** Two different codes with equal frequency are ordered by smaller numeric value. So -5 comes before 3.
- **Grouping:** All copies of one code are next to each other in the output. This follows from the tie rule, because two different codes never compare as equal.
- **Input safety:** The function returns a new list and leaves the input unchanged.
- **Empty input:** The result is an empty list.
- **Code type:** Codes are integers. Text codes such as `E42` are out of scope.
- **Range check:** `sort_bounded_codes` raises `ValueError` when `max_code` is negative, or when any code is below 0 or above `max_code`. The codes 0 and `max_code` are valid.
