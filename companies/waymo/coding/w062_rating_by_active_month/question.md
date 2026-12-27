# w062: Ratings in the first and third active month by city

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Science and Analytics, full time | **Level:** not stated | **Round:** online assessment | **Reported month:** Jul 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Jul 2026).

The statement below is restated in my own words from a full question page. The examples, the constraints, the variants, the follow-ups and the assumptions are mine.

## Problem

This is a SQL task over two tables:

```text
users(user_id, city)
rides(ride_id, ride_date, ride_rating, user_id)
```

A user's active months are the separate calendar months in which that user took at least one ride. Number them by date as the 1st, 2nd, 3rd and so on. A calendar month without a ride gets no number.

For each city, compute two numbers:

1. The average rating over all rides that fall in users' first active months.
2. The average rating over all rides that fall in users' third active months.

Each ride counts once in its average. Do not average the averages of individual users.

Return the columns `city`, `first_active_month_avg_rating` and `third_active_month_avg_rating`.

In this bank you write the query as a Python function that returns the SQL text:

- `active_month_rating_query() -> str`

The tests run that text with the standard `sqlite3` module. They store `ride_date` as `YYYY-MM-DD` text.

## Examples

The source shows no examples. This one is mine.

```text
users
user_id  city
1        Phoenix
2        Phoenix
3        Austin

rides
ride_id  ride_date   ride_rating  user_id
1        2025-11-05  5            1
2        2025-11-20  4            1
3        2025-11-25  3            1
4        2026-01-10  2            1
5        2026-04-02  5            1
6        2026-05-01  1            1
7        2026-02-01  2            2
8        2026-03-03  4            3
9        2026-04-04  5            3

result
city     first_active_month_avg_rating  third_active_month_avg_rating
Austin   4.0                            NULL
Phoenix  3.5                            5.0
```

- User 1 is active in Nov 2025, Jan 2026, Apr 2026 and May 2026. The third active month is Apr 2026.
- Phoenix first months hold the ratings 5, 4, 3 and 2, so the average is 3.5.
- No Austin user has a third active month.

## Constraints

The source gives no limits. These are my choices.

- `user_id` is unique in `users`, and `ride_id` is unique in `rides`.
- `ride_date` is a valid date or NULL.
- `ride_rating` is a number or NULL.
- The tables can be large, so the query should not compare every ride of a user with every other ride of that user.

## Variants

The source shows none. These are mine, and each one is a function that returns SQL text.

1. `user_average_query()`: give every user equal weight. First average each user's rides inside the month, then average those values per city. The columns stay the same.
2. `calendar_month_query()`: the month of the first ride is month 1, and month 3 is two calendar months later, whether or not the months between have rides. The columns stay the same.
3. `same_users_query()`: build both averages only from users who have a third active month. A city with no such user is still listed, with two NULL values. The columns stay the same.

## Follow-ups

The source shows none. These are mine.

1. Report how many users and how many rated rides stand behind each average. Write `support_counts_query()`, which returns `city`, `first_users`, `first_rated_rides`, `third_users` and `third_rated_rides`.
2. Solve the base problem in Python without SQL. Write `average_ratings_by_active_month(users, rides)`. `users` holds `(user_id, city)` tuples, and `rides` holds `(ride_id, ride_date, ride_rating, user_id)` tuples. Return the same rows as the query, as a list of tuples. Raise `ValueError` for a repeated `user_id` or `ride_id`, and for a date that is not a real date written as `YYYY-MM-DD`.
3. The third month average is higher than the first month average. Can you say that riders become happier over time?
4. How would you write the query in PostgreSQL, and how would you make it fast on a very large table?

## Assumptions

The source leaves these points open. Each line states the choice this bank makes.

- **Calendar month:** A month is a year and a month together, so Jan 2025 and Jan 2026 differ.
- **Time zone:** `ride_date` is already a local date. No conversion is done.
- **NULL rating:** The ride still makes its month active. It is left out of the average.
- **NULL date:** The ride is ignored completely.
- **No value:** A city with no rated ride in the chosen month gets NULL in that column, not 0.
- **Which cities appear:** A city appears when at least one of its users has a dated ride.
- **NULL city:** Users with a NULL city form one group, listed first.
- **Unknown user:** A ride whose `user_id` is not in `users` is ignored.
- **One city per user:** A user keeps the city in `users` for every ride.
- **Rounding:** Values are not rounded.
- **Row order:** Rows are ordered by `city`.
