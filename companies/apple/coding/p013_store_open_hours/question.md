# p013: Is the store open: four growing steps

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** phone screen in CoderPad, Java only | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** easy | **Frequency:** single report

**Source:** a reported Apple interview (Oct 2026). The source gives the question for this problem. The answer to its one follow-up question was hidden, so the answer in this bank is ours.

**Round context:** The round started in the editor at once, with no introductions and no behavioral questions. One candidate had all four steps running after about 50 minutes. The interviewer then asked about readability and ended the round. The source suggests that you practice all four steps in Java in less than 40 minutes.

## Problem

A store publishes its opening hours. Write code that says whether the store is open at a given time. The interviewer adds one requirement at a time, and each step builds on the step before it.

1. **One window:** The store has a single opening window, and it is the same every day. A query is a time.
2. **Days of the week:** The store opens only from Monday to Friday. A query is now a day and a time.
3. **Several windows:** Each open day can have more than one window. All open days share the same list of windows.
4. **Late nights:** A window may start on one day and end on the next day. It may also start on Sunday and end on Monday.

You may change the shape of the input between steps if the interviewer agrees first. The source gives the example of passing 22:10 as an hour of 22 and a minute of 10. This bank uses that shape in every step.

Write one class that serves all four steps:

- `StoreSchedule(windows, open_days=ALL_DAYS)` stores the hours. Each window is `((open_hour, open_minute), (close_hour, close_minute))`.
- `is_open(hour, minute=0, day=None)` returns `True` or `False`.

Days are the integers 0 for Monday through 6 for Sunday. The store is open at the opening minute and closed at the closing minute. A window whose closing time is earlier than its opening time ends on the next day. `open_days` lists the days on which windows start. Step 1 leaves out the day, which is allowed only when every day has the same windows.

## Examples

The source gives the days in Examples 2 and 4 and the hours in Examples 3 and 4. All other hours and days, and every query and answer, were written for this bank.

**Example 1 (step 1):**

```text
windows = 09:00 to 17:00, every day
09:00 -> open
16:59 -> open
17:00 -> closed
08:59 -> closed
```

**Example 2 (step 2, the source gives the days and this bank gives the hours):**

```text
windows   = 09:00 to 17:00
open days = Monday to Friday
Friday   12:00 -> open
Saturday 12:00 -> closed
```

**Example 3 (step 3):**

```text
windows   = 08:00 to 10:00 and 14:00 to 20:00
open days = Monday to Friday
Tuesday  09:30 -> open
Tuesday  10:00 -> closed
Tuesday  14:00 -> open
Saturday 09:30 -> closed
```

**Example 4 (step 4):**

```text
windows   = 22:00 to 02:00
open days = Friday and Saturday
Friday   01:00 -> closed
Friday   22:10 -> open
Saturday 01:59 -> open
Saturday 02:00 -> closed
Sunday   01:00 -> open
Sunday   22:00 -> closed
```

**Example 5 (step 4, end of the week):**

```text
windows   = 22:00 to 02:00
open days = Sunday
Sunday 23:00 -> open
Monday 01:59 -> open
Monday 02:00 -> closed
Sunday 01:00 -> closed
```

## Constraints

The source states no limits. This bank uses the following ones.

- A query hour is from 0 to 23, and a minute is from 0 to 59.
- A closing time may also be 24:00, which is the end of the same day.
- A window is shorter than 24 hours, except for 00:00 to 24:00.
- The windows may be in any order, and they may overlap or touch.

## Variants

The four steps in the Problem section are the variants that the source reports. The three below were written for this bank.

1. **Different hours on each day:** Write `StoreSchedule.from_day_windows(windows_by_day)`. It takes a mapping from a day to that day's windows. A missing day has no windows.
2. **Next opening:** Write `next_open_time(day, hour, minute=0)`. It returns the earliest `(day, hour, minute)`, at or after the query, at which the store is open. It returns `None` when the store never opens. For Example 4, a query on Sunday at 02:00 gives `(4, 22, 0)`.
3. **Printed week:** Write `open_intervals()`. It returns the open time of the whole week as sorted `(start, end)` pairs, counted in minutes from Monday 00:00. The pairs do not overlap or touch, each end is excluded, and no pair passes 10080. For Example 5, the answer is `[(0, 120), (9960, 10080)]`.

## Follow-ups

The first question comes from the source. It closed the reported round. The others were written for this bank.

1. How readable do you think your code is?
2. What are the time and space costs, and what would you change for millions of queries on one schedule?
3. How do you handle holidays and other special dates?
4. The query is a timestamp, and stores are in many time zones. What changes?
5. How would you test this class?

## Assumptions

- **Boundary:** The opening minute counts as open and the closing minute counts as closed. The source does not state the rule, but it advises testing both times. With this rule, windows 08:00 to 10:00 and 10:00 to 12:00 touch with no gap and no double count.
- **Owner of a late window:** A window belongs to the day on which it starts. Friday 22:00 to 02:00 covers early Saturday, even when Saturday is not an open day.
- **Equal times:** A window that opens and closes at the same time could mean zero hours or 24 hours, so it raises `ValueError`. A full day is written as 00:00 to 24:00.
- **Closing at midnight:** Closing times of 00:00 and 24:00 mean the same thing for a window that opens after 00:00. Nothing of the next day is covered.
- **Opening at 24:00:** This raises `ValueError`. The caller writes 00:00 on the next day.
- **No windows or no open days:** The store is never open. This is valid input.
- **Repeats:** A day or window that is listed twice has no extra effect.
- **Missing day:** `is_open` without a day raises `ValueError` when the days do not all have the same windows, because the answer could depend on the day. The order of the windows does not matter for this check.
- **Bad values:** A day, hour or minute that is out of range, or that is not an integer, raises `ValueError`. A negative day does not count from the end of the week.
- **Precision:** The smallest unit is one minute. A query at 16:59:30 is passed as 16:59.
- **Clock:** All times are the store's local wall-clock times.
