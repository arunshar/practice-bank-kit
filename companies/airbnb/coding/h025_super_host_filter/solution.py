"""Find super hosts from listing reviews: the filter, a running version and a SQL version."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple

MIN_RATING = 1
MAX_RATING = 5


class Review(NamedTuple):
    """One guest review of one listing. A plain tuple in the same field order also works."""

    host_id: str
    listing_id: str
    rating: int
    review_date: date


class _ListingStats:
    """Running totals for one listing. The reviews themselves are not kept."""

    __slots__ = ("rating_sum", "review_count", "last_review")

    def __init__(self) -> None:
        self.rating_sum = 0
        self.review_count = 0
        self.last_review: date | None = None  # None means that there is no review yet

    def add(self, rating: int, day: date) -> None:
        self.rating_sum += rating
        self.review_count += 1
        if self.last_review is None or day > self.last_review:
            self.last_review = day


class _Rules(NamedTuple):
    threshold: Fraction
    min_listings: int
    window_days: int
    recent_percent: int


def _check_id(value: object, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


def _check_date(value: object, name: str) -> None:
    # datetime is a subclass of date, but the two types cannot be compared.
    if not isinstance(value, date) or isinstance(value, datetime):
        raise ValueError(f"{name} must be a plain date, got {value!r}")


def _check_int(value: object, name: str, low: int, high: int | None = None) -> None:
    # bool is a subclass of int, so True would pass as the rating 1.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")


def _exact(threshold: int | float | Decimal) -> Fraction:
    """Read the threshold as the decimal that a person typed, so 4.6 means 46/10."""
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float, Decimal)):
        raise ValueError(f"rating_threshold must be a number, got {threshold!r}")
    try:
        return Fraction(str(threshold))
    except ValueError as error:  # covers nan and inf
        raise ValueError(f"rating_threshold must be a finite number, got {threshold!r}") from error


def _make_rules(
    rating_threshold: int | float | Decimal,
    min_listings: int,
    window_days: int,
    recent_percent: int,
) -> _Rules:
    _check_int(min_listings, "min_listings", 1)
    _check_int(window_days, "window_days", 0)
    _check_int(recent_percent, "recent_percent", 0, 100)
    return _Rules(_exact(rating_threshold), min_listings, window_days, recent_percent)


def _checked(row: Review | tuple[str, str, int, date]) -> Review:
    try:
        review = Review(*row)
    except TypeError as error:
        raise ValueError(f"a review needs four fields, got {row!r}") from error
    _check_id(review.host_id, "host_id")
    _check_id(review.listing_id, "listing_id")
    _check_int(review.rating, "rating", MIN_RATING, MAX_RATING)
    _check_date(review.review_date, "review_date")
    return review


def _qualifies(
    listings: Iterable[_ListingStats], as_of: date, rules: _Rules, average_of: str = "reviews"
) -> bool:
    """Apply the three rules to all listings of one host."""
    total = recent = rating_sum = review_count = reviewed = 0
    sum_of_averages = Fraction(0)
    for stats in listings:
        total += 1
        if stats.last_review is None:
            continue
        reviewed += 1
        rating_sum += stats.rating_sum
        review_count += stats.review_count
        if (as_of - stats.last_review).days <= rules.window_days:
            recent += 1
        if average_of == "listings":
            sum_of_averages += Fraction(stats.rating_sum, stats.review_count)

    if total < rules.min_listings or reviewed == 0:
        return False
    # Whole-number comparison: recent / total >= percent / 100, without a division.
    if 100 * recent < rules.recent_percent * total:
        return False
    if average_of == "listings":
        return sum_of_averages > rules.threshold * reviewed
    return rating_sum > rules.threshold * review_count


def find_super_hosts(
    reviews: Iterable[Review | tuple[str, str, int, date]],
    as_of: date,
    rating_threshold: int | float | Decimal,
    *,
    min_listings: int = 3,
    window_days: int = 30,
    recent_percent: int = 90,
    listing_hosts: Mapping[str, str] | None = None,
    average_of: str = "reviews",
) -> list[str]:
    """Return the ids of all super hosts on the day `as_of`, sorted in ascending order.

    A super host has at least `min_listings` listings, an average rating strictly above
    `rating_threshold`, and a review from the last `window_days` days on at least
    `recent_percent` percent of the listings. Reviews dated after `as_of` do not count.

    `listing_hosts` maps every listing id to its host id. When it is given, listings
    without a review also count as listings. When it is None, only reviewed listings exist.
    `average_of` is "reviews" (every review has equal weight) or "listings" (every
    reviewed listing has equal weight).

    Raise ValueError for a bad review, a bad option, a listing with two hosts, or a
    review that does not agree with `listing_hosts`.
    """
    _check_date(as_of, "as_of")
    rules = _make_rules(rating_threshold, min_listings, window_days, recent_percent)
    if average_of not in ("reviews", "listings"):
        raise ValueError(f'average_of must be "reviews" or "listings", got {average_of!r}')

    host_of: dict[str, str] = {}
    by_host: dict[str, dict[str, _ListingStats]] = {}
    if listing_hosts is not None:
        for listing_id, host_id in listing_hosts.items():
            _check_id(listing_id, "listing_id")
            _check_id(host_id, "host_id")
            host_of[listing_id] = host_id
            by_host.setdefault(host_id, {})[listing_id] = _ListingStats()

    for row in reviews:
        host_id, listing_id, rating, day = _checked(row)
        if listing_hosts is not None and listing_id not in host_of:
            raise ValueError(f"listing {listing_id!r} is not in listing_hosts")
        if host_of.setdefault(listing_id, host_id) != host_id:
            raise ValueError(f"listing {listing_id!r} has two hosts")
        if day > as_of:
            continue
        listings = by_host.setdefault(host_id, {})
        listings.setdefault(listing_id, _ListingStats()).add(rating, day)

    return sorted(
        host_id
        for host_id, listings in by_host.items()
        if _qualifies(listings.values(), as_of, rules, average_of)
    )


class SuperHostTracker:
    """Accept reviews one at a time, in any date order, and report super hosts on request.

    The rules match `find_super_hosts` without `listing_hosts` and with the average over
    reviews. Bad options raise ValueError.
    """

    def __init__(
        self,
        rating_threshold: int | float | Decimal,
        *,
        min_listings: int = 3,
        window_days: int = 30,
        recent_percent: int = 90,
    ) -> None:
        self._rules = _make_rules(rating_threshold, min_listings, window_days, recent_percent)
        self._host_of: dict[str, str] = {}
        self._by_host: dict[str, dict[str, _ListingStats]] = {}
        self._newest: date | None = None

    def record(self, review: Review | tuple[str, str, int, date]) -> None:
        """Add one review. Raise ValueError for a bad review and leave the tracker unchanged."""
        host_id, listing_id, rating, day = _checked(review)
        if self._host_of.get(listing_id, host_id) != host_id:
            raise ValueError(f"listing {listing_id!r} has two hosts")
        self._host_of[listing_id] = host_id
        listings = self._by_host.setdefault(host_id, {})
        listings.setdefault(listing_id, _ListingStats()).add(rating, day)
        if self._newest is None or day > self._newest:
            self._newest = day

    def super_hosts(self, as_of: date) -> list[str]:
        """Return the sorted ids of the super hosts on the day `as_of`.

        Raise ValueError when `as_of` is earlier than a recorded review, because the
        tracker cannot answer questions about its past.
        """
        _check_date(as_of, "as_of")
        if self._newest is not None and as_of < self._newest:
            raise ValueError(f"as_of {as_of} is earlier than a recorded review ({self._newest})")
        return sorted(
            host_id
            for host_id, listings in self._by_host.items()
            if _qualifies(listings.values(), as_of, self._rules)
        )


def super_hosts_sql() -> str:
    """Return one SQLite query that lists the super hosts in a column named host_id.

    The table is reviews(host_id TEXT, listing_id TEXT, rating INTEGER, review_date TEXT)
    with dates such as 2026-09-16. The query is sorted by host_id. It takes the named
    parameters :as_of, :rating_threshold, :min_listings, :window_days and :recent_percent,
    and it follows the default rules of `find_super_hosts`.
    """
    return """
    WITH listing_stats AS (
        SELECT host_id,
               listing_id,
               SUM(rating)      AS rating_sum,
               COUNT(*)         AS review_count,
               MAX(review_date) AS last_review
        FROM reviews
        WHERE review_date <= :as_of
        GROUP BY host_id, listing_id
    )
    SELECT host_id
    FROM listing_stats
    GROUP BY host_id
    HAVING COUNT(*) >= :min_listings
       AND 1.0 * SUM(rating_sum) / SUM(review_count) > :rating_threshold
       AND 100 * SUM(CASE WHEN last_review >= date(:as_of, '-' || :window_days || ' days')
                          THEN 1 ELSE 0 END) >= :recent_percent * COUNT(*)
    ORDER BY host_id
    """
