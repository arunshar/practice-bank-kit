# d009: Start day of the best run of days

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** DS (data engineer, analytics engineer). **Level:** untagged. **Round:** phone screen, 60 minutes for the whole screen. **Reported month:** Mar 2026. **Difficulty:** medium. **Mentions:** 2.

**Source:** a reported DoorDash interview (Mar 2026). The full question page was available. It gives the Python task in two sentences and shows no examples and no limits. The task takes a list of whole numbers, looks for the run with the largest sum, and returns a start day counted from 1. The wording of the problem below, the examples and the limits are mine.

**The rest of the screen:** The same 60 minutes hold four SQL queries, which are d010. The candidate chooses whether to start with Python or with SQL.

## Problem

You get a list of daily totals, such as the number of orders on each day. The first entry belongs to day 1, the second to day 2, and so on. You also get a run length `length`.

Look at every run of exactly `length` consecutive days that fits inside the data. Find the run whose totals add up to the most, and return the day on which it starts. Days are counted from 1.

Write `best_run_start_day(values, length)`.

## Examples

The source shows no examples. All of these are mine.

| values | length | result | reason |
|---|---|---|---|
| `[3, 1, 4, 1, 5, 9, 2, 6]` | 3 | 6 | Days 6 to 8 add up to 17, and the next best run adds up to 16. |
| `[1, 4, 4, 1, 4, 4]` | 2 | 2 | Days 2 to 3 and days 5 to 6 both add up to 8, so the earlier start wins. |
| `[-5, -2, -3, -9]` | 2 | 2 | Every run is negative, and -5 is the largest sum. |
| `[4, 9, 9]` | 1 | 2 | A run can be a single day. |
| `[7, 8]` | 3 | `None` | No run of three days fits. |

## Constraints

The source gives no limits. These are my working limits.

- The list holds 0 to 1,000,000 totals.
- `length` is at least 1, and it may be larger than the list.
- Each total is a whole number. It may be zero or negative, for example after refunds.

## Variants

Variants 1 and 5 come from two open points on the source page. It asks whether all best runs should be returned, and it says that the result is a list, or a single number when the run length is fixed. Variants 2 to 4 are mine.

1. **All tied starts:** Return every start day whose run reaches the largest sum, in increasing order. Write `all_best_run_start_days(values, length)`. For `[1, 4, 4, 1, 4, 4]` and length 2 the result is `[2, 5]`.
2. **Dated rows with gaps:** The input is a list of `(date, total)` rows in any order. A date can be missing or can appear more than once. Return the start date of the best run of calendar days. Write `best_run_start_date(rows, length)`.
3. **Live feed:** Totals arrive one day at a time and the feed does not end. After any day, report the best start day so far. Write the class `BestRunTracker(length)` with `add(value)` and `best_start_day()`.
4. **SQL:** The totals sit in a table `daily_totals(day INTEGER PRIMARY KEY, total INTEGER NOT NULL)`. Return the start day with one query. Write `best_run_start_day_sql(connection, length)` for a `sqlite3` connection.
5. **Run length not fixed:** No `length` is given, and a run may cover any number of days from 1 upward. Return every day on which a run with the largest sum starts, in increasing order and without repeats. Write `best_run_start_days_any_length(values)`. For `[5, -5, 5]` the result is `[1, 3]`. The page does not define this case, so the reading is mine.

The source page also names variants of its SQL tasks. They belong to d010:

- The top five can be merchants by order count, or dashers by completion rate.
- The buckets can use fixed thresholds, or they can have equal sizes.

## Follow-ups

Follow-ups 1 to 5 are mine. Follow-ups 6 and 7 come from the source page.

1. The run may now last `length` days or more. Return its first and last day. Write `best_run_of_at_least(values, length)`. For `[6, -1, 4, -9, 5, 1]` and length 2 the result is `(1, 3)`, with a sum of 9.
2. The totals are revenue in dollars, stored as floating-point numbers. What can go wrong?
3. The history is too large for one machine. How do you split the work?
4. How do you answer the question for every merchant at once?
5. The interviewer asks for the largest average instead of the largest sum. What changes?
6. Several runs tie for the largest sum. Should you return all of them?
7. In the SQL part, does "top five" mean exactly five rows, or every row that ties within the first five places?

## Assumptions

1. **Ties:** The base function returns one day, and the earliest start day wins. The source only says to ask about ties. Variant 1 returns them all.
2. **Return type:** The base problem has a fixed length, so it returns one whole number. The page also mentions a list, which variants 1 and 5 cover.
3. **Run longer than the data:** The result is `None`, because the input is valid but no run fits. An empty list also gives `None`. Variant 1 gives an empty list in both cases.
4. **Run length:** A run has exactly `length` days, and only follow-up 1 changes this. A `length` equal to the list size leaves one run, so the result is 1.
5. **Bad length:** A length below 1, or one that is not a whole number, raises `ValueError`. A boolean also raises it.
6. **Bad totals:** A total that is not a whole number raises `ValueError`, and this includes booleans, floats and `None`. Money should arrive in cents.
7. **Negative totals:** They are allowed, and the largest sum may be negative.
8. **Dated rows:** A missing date counts as a total of 0, and rows with the same date are added together. A run must lie between the first and last dates in the rows. A row whose date is not a plain `datetime.date` raises `ValueError`.
9. **SQL table:** The days run from 1 to n with no gaps, but the rows can be stored in any order.
10. **Follow-up 1 ties:** The earliest first day wins, and then the earliest last day wins.
11. **Any length:** A run has at least one day. An empty list gives an empty list. If several best runs start on the same day, that day appears once. A best run may contain another best run, and both starts appear, so `[0, 0]` gives `[1, 2]`.
12. **SQL half:** The page gives no columns and no thresholds. The choices for them are in d010.
