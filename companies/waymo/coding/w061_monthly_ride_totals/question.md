# w061: Monthly ride totals and average rating

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Science and Analytics, full time | **Level:** not stated | **Round:** online assessment | **Difficulty:** not stated | **Reported month:** Jul 2026 | **Mentions:** 1 | **Source:** a reported Waymo interview (Jul 2026)

The source gave the table, the three output columns and the sort direction. It showed no example, no limits, no variant and no follow-up. The examples and follow-ups below were written for this bank.

## Problem

You have one table of rides:

```text
rides(ride_id, ride_date, ride_rating, user_id)
```

Write a SQL query that reports one row for each calendar month. The row holds these columns:

- `month`: the calendar month.
- `total_rides`: the number of rides in that month.
- `avg_ride_rating`: the average rating of the rides in that month, rounded to 2 decimal places.

The newest month comes first.

In this bank the query runs in SQLite. Put it inside this function, which returns the rows as tuples:

```python
monthly_ride_stats(connection) -> list[tuple[str, int, float | None]]
```

## Examples

The source showed no example. Both examples here are this bank's own.

**Example 1:**

| ride_id | ride_date | ride_rating | user_id |
|---|---|---|---|
| 1 | 2024-03-05 | 5 | 10 |
| 2 | 2024-03-28 | 4 | 11 |
| 3 | 2024-03-31 | 4 | 10 |
| 4 | 2024-01-02 | NULL | 12 |
| 5 | 2024-01-20 | 3 | 10 |
| 6 | 2023-03-15 | 2 | 11 |

Result:

| month | total_rides | avg_ride_rating |
|---|---|---|
| 2024-03 | 3 | 4.33 |
| 2024-01 | 2 | 3.00 |
| 2023-03 | 1 | 2.00 |

**Example 2:** A month holds 40 rides. One ride is rated 2 and the other 39 are rated 1. The exact average is 1.025, so the reported value is 1.03.

## Constraints

The source states no limits. These are this bank's practice assumptions.

- `ride_id` is the primary key.
- `ride_date` is a valid date written as `YYYY-MM-DD`, and it is never NULL.
- `ride_rating` is stored in an `INTEGER` column. It holds a whole number from 1 to 5, or NULL for a ride with no rating.
- The table may be empty.

## Variants

The source showed none. This one was added for practice.

- **Without a database:** The rides arrive as a list of `(ride_id, ride_date, ride_rating, user_id)` tuples. Return the same rows with `monthly_ride_stats_from_rows(rides)`. A missing rating is `None`. Raise `ValueError` for a bad date, a bad rating or a tuple of the wrong length.

## Follow-ups

The source showed none. These were added for practice.

1. A month with no rides is missing from the report. Include every month from the first ride to the last one. Such a month has 0 rides and a NULL average. Write `monthly_ride_stats_all_months(connection)`.
2. Readers want to know how many rides each average rests on. Add a fourth column, `rated_rides`, after the other three. Write `monthly_ride_stats_with_rated(connection)`.
3. The table now holds billions of rows, and the report runs every hour. What do you change?

## Assumptions

- **Month format:** `month` is text such as `2024-03`. The same month of two years makes two rows.
- **Which months appear:** The base report lists only months that have at least one ride.
- **Null ratings:** A ride with no rating counts in `total_rides`. It does not count in the average.
- **No ratings at all:** A month whose rides are all unrated has a NULL average.
- **Rounding tie:** The exact average is rounded, and an exact half goes up. So 1.025 becomes 1.03.
- **Time zone:** `ride_date` is already a local date, so no time zone conversion is needed.
- **One row, one ride:** The query does not remove duplicates, because `ride_id` is a key.
- **Column names:** The three names match the source. The function returns plain tuples in that column order.
