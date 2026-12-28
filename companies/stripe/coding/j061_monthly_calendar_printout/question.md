# j061: Print a monthly calendar without date libraries

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** Software Engineer. **Level:** untagged. **Round:** online assessment in one report, phone screen in another. **Reported month:** Dec 2026. **Mentions:** 2.

Source: a reported Stripe interview (Dec 2026).

## Problem

You receive a year and a month. Print the calendar of that month in the exact layout below. You may not use `calendar`, `datetime` or any similar library. You may rely on one fact: 1 January 1900 was a Monday.

A year is a leap year when 4 divides it and 100 does not, or when 400 divides it.

**Layout:**

1. The first line is the month name and the year, such as `February 2023`. It is centered in 27 characters the way Python `str.center(27)` does it, and trailing spaces are removed.
2. The second line is `Sun Mon Tue Wed Thu Fri Sat`.
3. Each later line is one week, and a week starts on Sunday. Each day number is right-aligned in 3 characters, and one space separates neighboring cells.
4. A position before day 1 is 3 spaces. Days of other months are not shown.
5. No line ends with a space.

**Input:** one line that holds `year month`.

**Output:** the calendar.

**Signatures used by the tests (my naming):**

- `calendar_from_line(line: str) -> str` takes the input line and returns the calendar.
- `month_calendar(year: int, month: int) -> str` returns the calendar without a final newline.
- `day_of_week(year: int, month: int, day: int) -> str` returns a three-letter day name.
- `is_leap_year(year: int) -> bool` and `days_in_month(year: int, month: int) -> int` support Part 2.
- `month_calendar_starting(year: int, month: int, first_day: str) -> str` belongs to follow-up 1.

## Examples

**Example 1 (from the source):** input `2023 2`.

```text
       February 2023
Sun Mon Tue Wed Thu Fri Sat
              1   2   3   4
  5   6   7   8   9  10  11
 12  13  14  15  16  17  18
 19  20  21  22  23  24  25
 26  27  28
```

**Example 2 (from the source):** input `2024 2`.

```text
       February 2024
Sun Mon Tue Wed Thu Fri Sat
                  1   2   3
  4   5   6   7   8   9  10
 11  12  13  14  15  16  17
 18  19  20  21  22  23  24
 25  26  27  28  29
```

**Example 3 (mine):** input `2023 5`.

```text
          May 2023
Sun Mon Tue Wed Thu Fri Sat
      1   2   3   4   5   6
  7   8   9  10  11  12  13
 14  15  16  17  18  19  20
 21  22  23  24  25  26  27
 28  29  30  31
```

## Constraints

- $1900 \le year \le 9999$.
- $1 \le month \le 12$.
- Date and calendar libraries are not allowed.

## Variants

1. **Online assessment form (reported):** The whole task is one problem. You read `year month` and print the month.
2. **Phone screen form (reported):** The task has three parts. Part 1 returns the day of the week for a year, month and day. Part 2 adds leap-year handling. Part 3 prints the month.

## Follow-ups

The only reported progression is the three-part phone screen form. The next two follow-ups are my own practice additions.

1. **(mine)** Let the caller choose which weekday is the leftmost column.
2. **(mine)** Find the weekday of a date in time that does not grow with the year.

## Assumptions

- **Part 1 output:** The source gives no format. The function returns one of `Sun`, `Mon`, `Tue`, `Wed`, `Thu`, `Fri` or `Sat`.
- **Invalid input:** The source does not say what to do. A year or month outside the limits, a day that the month does not have, or a malformed line raises `ValueError`.
- **Input line:** The two numbers use the ASCII digits `0` to `9`. Extra spaces and leading zeros are accepted, and signs are rejected. A number with more than 4300 digits, leading zeros included, raises `ValueError` under Python's default limit on integer conversion.
- **Return value:** The function returns the lines joined by newlines with no final newline. Printing it adds one newline.
- **Last week:** The last week stops after the last day. The output has no blank week line.
- **Title width:** The title stays centered in 27 characters for every choice of leftmost column.
- **Calendar system:** The leap-year rule above applies to every year in the range.
