# s080: Valid 24-hour times from four digits: the latest one, or how many

**Metadata:** kind coding | topic backtracking and recursion | role Software Engineer, full-time | level untagged | round online assessment, question 1 of 2 | reported month Jul 2026 | mentions 1 | difficulty untagged | frequency 1 report in the trend count for May to Nov 2026

**Source:** This is a reported Microsoft interview (Jul 2026). The full statement was available for the latest-time version. Only a title was available for the counting version, so its rules below are inferred. The candidate said that the main points were the hour and minute limits, the leading zeros and repeated digits. The last point fits the counting version better, so prepare both. The second question of that session asked for a largest XOR product.

## Problem

You receive an array `digits` that holds exactly four digits. Arrange all four of them, each used exactly once, into a 24-hour clock time written as `HH:MM`.

Return the latest valid time that you can form. Keep leading zeros, so `04:00` is a proper answer. When the digits cannot form any valid time, return `-1`.

In the assessment, the input is one line with four integers, and the program prints the answer.

## Examples

The first two examples come from the source. The others were written for this bank.

| Input | Output | Reason |
|---|---|---|
| `1 2 3 4` | `23:41` | Source example. |
| `5 5 5 5` | `-1` | Source example. The hour would be 55. |
| `0 4 0 0` | `04:00` | The leading zero stays. |
| `2 0 6 6` | `06:26` | The hour 20 would leave 66 as the minutes. |
| `2 4 0 0` | `20:40` | `24:00` is not a valid time. |
| `9 5 3 2` | `23:59` | This is the last minute of the day. |

## Constraints

- `digits` has length 4.
- Each element is an integer from 0 to 9.
- The hour is from 00 to 23, and the minute is from 00 to 59.

## Variants

1. **Count the times:** Return how many different valid times the four digits can form. The source shows only this title, with no statement. For `1 2 3 4` the count is 10, and for `0 0 0 0` it is 1. Both numbers were worked out for this bank.
2. **List the times:** Return every different valid time from earliest to latest. This version was added for this bank.
3. **Earliest time:** Return the earliest valid time, or `-1`. This version was added for this bank.
4. **Six digits with seconds:** Return the latest valid `HH:MM:SS` from six digits, or `-1`. This version was added for this bank.

## Follow-ups

The source listed no follow-up. These questions were written for this bank.

1. Why not pick the largest possible digit for each position from left to right?
2. How do repeated digits affect the latest-time version and the counting version?
3. How would you write the search by hand, without a library helper?
4. What changes when there are six digits, or many more?
5. What would you do if this function had to answer millions of calls?
6. What changes if each digit can be reused any number of times, and you want the next time after a given one?

## Assumptions

- The result is text. The "no answer" result is the string `"-1"`, because the assessment prints it.
- `24:00` is not valid, because the hour stops at 23.
- Two arrangements that show the same `HH:MM` are the same time. The count and the list include that time once.
- The count is 0 and the list is empty when no valid time exists.
- The function raises `ValueError` for a wrong number of digits, a value outside 0 to 9, or a value that is not an integer. A Boolean is not accepted as a digit.
- The input line separates digits with whitespace. Each token must be one of the ten ASCII digits, so `04` and `1234` are rejected as tokens.
- The input array is not modified.
