# p029: Classify the gap between two dates against one month

**Metadata:** kind coding | topic arrays, hashing and prefix sums | role Software Engineer | level not tagged | round: onsite round 4 | reported Aug 2026 | mentions 1 | difficulty untagged

**Source:** a reported Apple interview (Aug 2026). The interviewer gave only a one-sentence prompt. The candidate had to ask questions and then propose a definition of one month. The interviewer wanted a simple, clear definition and a correct implementation of it. The rule below is the cleaned-up form of that definition.

## Problem

**The prompt as spoken:** Write a function that tells whether two dates are exactly one month apart, less than one month apart, or more than one month apart.

For realistic practice, stop here and write down your clarifying questions before you read on.

**The agreed version:** Write `classify(date1, date2)`. Both arguments are strings in the form `YYYY-MM-DD`, and `date1` is not later than `date2`. Return one of three labels:

- `EXACTLY_ONE_MONTH`
- `WITHIN_ONE_MONTH`
- `OVER_ONE_MONTH`

First find how many calendar months separate the two dates. Use only the year and the month for this step, and ignore the day.

| Month difference | Day of `date2` compared with day of `date1` | Label |
|---|---|---|
| 0 | any | `WITHIN_ONE_MONTH` |
| 1 | smaller | `WITHIN_ONE_MONTH` |
| 1 | equal | `EXACTLY_ONE_MONTH` |
| 1 | larger | `OVER_ONE_MONTH` |
| 2 or more | any | `OVER_ONE_MONTH` |

When the program reads text input, the first line holds `date1` and the second line holds `date2`.

## Examples

**From the source:** The visible part of the source has no worked example. It names only the pair January 31 and February 28, as an edge case that the interviewer did not care about. The year and the label below come from applying the rule.

| `date1` | `date2` | Label |
|---|---|---|
| 2026-01-31 | 2026-02-28 | `WITHIN_ONE_MONTH` |

**Written for this bank:**

| `date1` | `date2` | Label |
|---|---|---|
| 2026-03-15 | 2026-04-15 | `EXACTLY_ONE_MONTH` |
| 2026-03-15 | 2026-04-14 | `WITHIN_ONE_MONTH` |
| 2026-03-15 | 2026-04-16 | `OVER_ONE_MONTH` |
| 2026-03-01 | 2026-03-31 | `WITHIN_ONE_MONTH` |
| 2026-03-31 | 2026-05-01 | `OVER_ONE_MONTH` |
| 2025-12-20 | 2026-01-20 | `EXACTLY_ONE_MONTH` |
| 2025-04-10 | 2026-04-10 | `OVER_ONE_MONTH` |
| 2026-07-04 | 2026-07-04 | `WITHIN_ONE_MONTH` |

## Constraints

- Both strings are valid Gregorian dates in the fixed form `YYYY-MM-DD`.
- `date1` is not later than `date2`.
- There are no time zones and no times of day.
- The source gives no limit on the year. This bank accepts years 0001 to 9999.

## Variants

The candidate raised the first variant as a clarifying question, and the interviewer chose calendar months instead. The other three were written for this bank.

1. **Fixed length:** One month means exactly 30 days. Classify the number of days between the dates against 30.
2. **Month-end rule:** When the next month has no such day, use its last day. January 31 and February 28, 2026 are then exactly one month apart.
3. **Either order:** The dates may arrive in any order, and the earlier one counts as the start.
4. **Several months:** Write `compare_to_months(date1, date2, months)`. Compare the gap with that number of months under the base rule. Return -1 for under, 0 for equal and 1 for over.

## Follow-ups

The first one comes from the source. The rest are practice follow-ups written for this bank.

1. Would you use a built-in date library for this?
2. Which start dates can never give `EXACTLY_ONE_MONTH` under the base rule, and does that matter?
3. The input is no longer guaranteed to be valid. What do you check, and what do you return?
4. The inputs become timestamps from users in different time zones. What changes?
5. How would you test this function?
6. A billing team wants to use this function for monthly renewals. Is the rule good enough?

## Assumptions

1. **Meaning of one month:** It is a calendar month, as the interviewer chose. It is not a fixed number of days.
2. **Leap years:** The interviewer said to ignore them. The base label needs no leap year rule. This bank uses one only to reject dates that do not exist, and in the month-end variant.
3. **Tie rule:** Equal day numbers in neighboring months give `EXACTLY_ONE_MONTH`. One day less gives `WITHIN_ONE_MONTH`, and one day more gives `OVER_ONE_MONTH`.
4. **Same date twice:** A gap of zero days gives `WITHIN_ONE_MONTH`.
5. **Short months:** January 31 to any day in February gives `WITHIN_ONE_MONTH`. January 31 to March 1 gives `OVER_ONE_MONTH`, because the month difference is 2.
6. **Invalid input:** The problem promises valid input. The bank code still raises `ValueError` for a wrong shape, a non-ASCII digit, a date that does not exist, or the year 0000.
7. **Wrong order:** `classify` raises `ValueError` when `date1` is later than `date2`. Only `classify_any_order` accepts both orders.
8. **Text input:** Blank lines and spaces around a date are ignored. Any number of dates other than two raises `ValueError`.
9. **Counts:** The number of days or months in variants 1 and 4 must be an integer of at least 1.
10. **Missing parts:** The source gave no hint and no test cases, so this entry cannot confirm them.
