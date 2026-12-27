"""w062: Ratings in the first and third active month by city."""
from __future__ import annotations

from datetime import date
from typing import Optional, Sequence

_ASCII_DIGITS = frozenset("0123456789")

# One row per dated ride of a known user, with the number of its active month.
# Rides of the same user in the same month share one number.
_RANKED = """
WITH ranked AS (
    SELECT u.city,
           r.user_id,
           r.ride_rating,
           DENSE_RANK() OVER (
               PARTITION BY r.user_id
               ORDER BY strftime('%Y-%m', r.ride_date)
           ) AS month_no
    FROM rides AS r
    JOIN users AS u ON u.user_id = r.user_id
    WHERE r.ride_date IS NOT NULL
)
"""


def active_month_rating_query() -> str:
    """Return the SQL text that answers the question."""
    return _RANKED + """
SELECT city,
       AVG(CASE WHEN month_no = 1 THEN ride_rating END) AS first_active_month_avg_rating,
       AVG(CASE WHEN month_no = 3 THEN ride_rating END) AS third_active_month_avg_rating
FROM ranked
GROUP BY city
ORDER BY city
"""


def user_average_query() -> str:
    """Variant 1: Return the SQL text for the result in which every user has equal weight."""
    return _RANKED + """,
per_user AS (
    SELECT city, user_id, month_no, AVG(ride_rating) AS user_rating
    FROM ranked
    GROUP BY city, user_id, month_no
)
SELECT city,
       AVG(CASE WHEN month_no = 1 THEN user_rating END) AS first_active_month_avg_rating,
       AVG(CASE WHEN month_no = 3 THEN user_rating END) AS third_active_month_avg_rating
FROM per_user
GROUP BY city
ORDER BY city
"""


def calendar_month_query() -> str:
    """Variant 2: Return the SQL text for the result that counts calendar months from the first ride."""
    return """
WITH numbered AS (
    SELECT u.city,
           r.user_id,
           r.ride_rating,
           CAST(strftime('%Y', r.ride_date) AS INTEGER) * 12
             + CAST(strftime('%m', r.ride_date) AS INTEGER) AS month_index
    FROM rides AS r
    JOIN users AS u ON u.user_id = r.user_id
    WHERE r.ride_date IS NOT NULL
),
offsets AS (
    SELECT city,
           ride_rating,
           month_index - MIN(month_index) OVER (PARTITION BY user_id) AS months_after_first
    FROM numbered
)
SELECT city,
       AVG(CASE WHEN months_after_first = 0 THEN ride_rating END) AS first_active_month_avg_rating,
       AVG(CASE WHEN months_after_first = 2 THEN ride_rating END) AS third_active_month_avg_rating
FROM offsets
GROUP BY city
ORDER BY city
"""


def same_users_query() -> str:
    """Variant 3: Return the SQL text for the result built from users who have a third active month."""
    return _RANKED + """,
flagged AS (
    SELECT city,
           ride_rating,
           month_no,
           MAX(month_no) OVER (PARTITION BY user_id) AS active_months
    FROM ranked
)
SELECT city,
       AVG(CASE WHEN active_months >= 3 AND month_no = 1 THEN ride_rating END)
           AS first_active_month_avg_rating,
       AVG(CASE WHEN active_months >= 3 AND month_no = 3 THEN ride_rating END)
           AS third_active_month_avg_rating
FROM flagged
GROUP BY city
ORDER BY city
"""


def support_counts_query() -> str:
    """Follow-up 1: Return the SQL text for the user and rated ride counts behind each average."""
    return _RANKED + """
SELECT city,
       COUNT(DISTINCT CASE WHEN month_no = 1 AND ride_rating IS NOT NULL THEN user_id END)
           AS first_users,
       COUNT(CASE WHEN month_no = 1 THEN ride_rating END) AS first_rated_rides,
       COUNT(DISTINCT CASE WHEN month_no = 3 AND ride_rating IS NOT NULL THEN user_id END)
           AS third_users,
       COUNT(CASE WHEN month_no = 3 THEN ride_rating END) AS third_rated_rides
FROM ranked
GROUP BY city
ORDER BY city
"""


def _month_of(ride_date: str) -> str:
    """Check a YYYY-MM-DD date and return its YYYY-MM part."""
    shaped = (
        isinstance(ride_date, str)
        and len(ride_date) == 10
        and ride_date[4] == "-"
        and ride_date[7] == "-"
        and set(ride_date[:4] + ride_date[5:7] + ride_date[8:]) <= _ASCII_DIGITS
    )
    if not shaped:
        raise ValueError(f"ride_date must look like YYYY-MM-DD, got {ride_date!r}")
    # date() raises ValueError for a day that does not exist, such as 30 February.
    date(int(ride_date[:4]), int(ride_date[5:7]), int(ride_date[8:]))
    return ride_date[:7]


def average_ratings_by_active_month(
    users: Sequence[tuple[int, Optional[str]]],
    rides: Sequence[tuple[int, Optional[str], Optional[float], int]],
) -> list[tuple[Optional[str], Optional[float], Optional[float]]]:
    """Follow-up 2: Return one (city, first average, third average) tuple per city."""
    city_of: dict[int, Optional[str]] = {}
    for user_id, city in users:
        if user_id in city_of:
            raise ValueError(f"repeated user_id {user_id!r}")
        city_of[user_id] = city

    seen_rides: set[int] = set()
    by_user: dict[int, dict[str, list[float]]] = {}
    for ride_id, ride_date, rating, user_id in rides:
        if ride_id in seen_rides:
            raise ValueError(f"repeated ride_id {ride_id!r}")
        seen_rides.add(ride_id)
        if ride_date is None:
            continue
        month = _month_of(ride_date)
        if user_id not in city_of:
            continue
        # The month is created even when the rating is missing, so it stays active.
        ratings = by_user.setdefault(user_id, {}).setdefault(month, [])
        if rating is not None:
            ratings.append(rating)

    # For each city: [first sum, first count, third sum, third count].
    totals: dict[Optional[str], list[float]] = {}
    for user_id, months in by_user.items():
        total = totals.setdefault(city_of[user_id], [0, 0, 0, 0])
        ordered = sorted(months)
        for position, slot in ((0, 0), (2, 2)):
            if position < len(ordered):
                ratings = months[ordered[position]]
                total[slot] += sum(ratings)
                total[slot + 1] += len(ratings)

    result = []
    for city in sorted(totals, key=lambda c: (c is not None, c or "")):
        first_sum, first_n, third_sum, third_n = totals[city]
        result.append((
            city,
            first_sum / first_n if first_n else None,
            third_sum / third_n if third_n else None,
        ))
    return result
