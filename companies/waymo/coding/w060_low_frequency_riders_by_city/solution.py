"""w060: Low-frequency users in each city, run against an in-memory SQLite database."""

import sqlite3
from datetime import date
from typing import List, Optional, Sequence, Tuple

User = Tuple[int, str]  # (user_id, city)
Ride = Tuple[int, str, Optional[float], Optional[int]]  # (ride_id, ride_date, ride_rating, user_id)

# NOT NULL UNIQUE is used on the ids because an "INTEGER PRIMARY KEY" column in
# SQLite silently replaces a NULL with a fresh number.
_SCHEMA = """
CREATE TABLE users (user_id INTEGER NOT NULL UNIQUE, city TEXT NOT NULL);
CREATE TABLE rides (
    ride_id     INTEGER NOT NULL UNIQUE,
    ride_date   TEXT NOT NULL,
    ride_rating REAL,
    user_id     INTEGER
);
"""

# One row per registered user with that user's ride total. COUNT(r.ride_id)
# skips the NULL that the LEFT JOIN produces for a user with no ride.
_PER_USER = """
WITH per_user AS (
    SELECT u.user_id, u.city, COUNT(r.ride_id) AS ride_count
    FROM users AS u
    LEFT JOIN rides AS r ON r.user_id = u.user_id {extra_on}
    GROUP BY u.user_id, u.city
)
"""

# The filter sits inside SUM, so a city with no match still gets a row with 0.
_COUNT_SELECT = """
SELECT city,
       SUM(CASE WHEN ride_count <= :max_rides THEN 1 ELSE 0 END)
           AS low_frequency_user_count
FROM per_user
GROUP BY city
ORDER BY city
"""

# Here the filter removes rows first, so a city with no match disappears.
_NONZERO_SELECT = """
SELECT city, COUNT(*) AS low_frequency_user_count
FROM per_user
WHERE ride_count <= :max_rides
GROUP BY city
ORDER BY city
"""

# The average of a 0/1 flag is the share. Every group has at least one user.
_SHARE_SELECT = """
SELECT city,
       SUM(CASE WHEN ride_count <= :max_rides THEN 1 ELSE 0 END)
           AS low_frequency_user_count,
       COUNT(*) AS user_count,
       AVG(CASE WHEN ride_count <= :max_rides THEN 1.0 ELSE 0.0 END) AS share
FROM per_user
GROUP BY city
ORDER BY city
"""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_date(value: object) -> None:
    """Raise ValueError unless value is a real calendar date written YYYY-MM-DD."""
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError(f"not a YYYY-MM-DD date: {value!r}")


def _run(
    users: Sequence[User],
    rides: Sequence[Ride],
    select: str,
    max_rides: int,
    extra_on: str = "",
    **params: str,
) -> list:
    """Validate the input, load it into SQLite and run one query."""
    users, rides = list(users), list(rides)  # each is read twice
    if not _is_int(max_rides) or max_rides < 0:
        raise ValueError("max_rides must be a non-negative integer")
    for user_id, city in users:
        if not _is_int(user_id) or not isinstance(city, str):
            raise ValueError(f"bad user row: {(user_id, city)!r}")
    for ride_id, ride_date, _rating, user_id in rides:
        if not _is_int(ride_id) or not (user_id is None or _is_int(user_id)):
            raise ValueError(f"bad ride row with ride_id {ride_id!r}")
        _check_date(ride_date)

    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(_SCHEMA)
        try:
            conn.executemany("INSERT INTO users VALUES (?, ?)", users)
            conn.executemany("INSERT INTO rides VALUES (?, ?, ?, ?)", rides)
        except sqlite3.IntegrityError as error:
            raise ValueError(f"duplicate id: {error}") from error
        except OverflowError as error:
            raise ValueError("ids must fit in a signed 64-bit integer") from error
        # No user can have more rides than there are ride rows, so a larger
        # threshold means the same thing. This also keeps it in SQLite's range.
        max_rides = min(max_rides, len(rides))
        query = _PER_USER.format(extra_on=extra_on) + select
        return conn.execute(query, {"max_rides": max_rides, **params}).fetchall()
    finally:
        conn.close()


def low_frequency_users_by_city(
    users: Sequence[User], rides: Sequence[Ride], max_rides: int = 1
) -> List[Tuple[str, int]]:
    """Return (city, low_frequency_user_count) for every city in users, sorted by city.

    A user counts when that user's total number of rides is at most max_rides.
    """
    return _run(users, rides, _COUNT_SELECT, max_rides)


def cities_with_low_frequency_users(
    users: Sequence[User], rides: Sequence[Ride], max_rides: int = 1
) -> List[Tuple[str, int]]:
    """Return (city, low_frequency_user_count) only for cities whose count is at least 1."""
    return _run(users, rides, _NONZERO_SELECT, max_rides)


def low_frequency_users_in_window(
    users: Sequence[User],
    rides: Sequence[Ride],
    start_date: str,
    end_date: str,
    max_rides: int = 1,
) -> List[Tuple[str, int]]:
    """Return the per-city counts when only rides from start_date to end_date count.

    Both dates are inside the window. Every city in users appears, sorted by city.
    """
    _check_date(start_date)
    _check_date(end_date)
    if start_date > end_date:
        raise ValueError("start_date is after end_date")
    # The date test belongs in ON. In WHERE it would drop users with no ride.
    return _run(
        users,
        rides,
        _COUNT_SELECT,
        max_rides,
        extra_on="AND r.ride_date BETWEEN :start_date AND :end_date",
        start_date=start_date,
        end_date=end_date,
    )


def low_frequency_share_by_city(
    users: Sequence[User], rides: Sequence[Ride], max_rides: int = 1
) -> List[Tuple[str, int, int, float]]:
    """Return (city, low_frequency_user_count, user_count, share) sorted by city."""
    return _run(users, rides, _SHARE_SELECT, max_rides)
