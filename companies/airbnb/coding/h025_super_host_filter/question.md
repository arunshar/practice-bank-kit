# h025: Find super hosts from listing reviews

**Metadata:** kind: coding. Topic: arrays, hashing and prefix sums. Roles: Data Engineer. Level: senior. Round: virtual onsite, coding round. Reported month: Sep 2026, and a second report in Jul 2026. Mentions: 2. Difficulty: medium (an estimate, because the source shows no tag). Frequency: untagged.

**Source:** a reported Airbnb interview (Sep 2026). Only a short summary from one candidate's memory was available, plus one line in a trend table. The source gives the task and the three conditions. It gives no input fields, threshold value, example, constraint, variant or follow-up. I wrote those parts for this bank.

## Problem

Airbnb wants to know which hosts deserve the label "super host". You receive a sequence of ratings that guests left on listings. Return the hosts that meet all three conditions:

1. The host has at least three listings.
2. The average rating of the host is above a given threshold.
3. At least 90% of the host's listings have a review from the last 30 days.

In this bank, one review has four fields:

| Field | Meaning |
|---|---|
| `host_id` | the host who owns the listing |
| `listing_id` | the listing that was reviewed |
| `rating` | whole stars from 1 to 5 |
| `review_date` | a `date`, without a time of day |

Write this function:

```python
def find_super_hosts(
    reviews, as_of, rating_threshold, *,
    min_listings=3, window_days=30, recent_percent=90,
    listing_hosts=None, average_of="reviews",
) -> list[str]
```

`as_of` is the day on which the question is asked. The answer is the list of host ids in ascending order. `listing_hosts` and `average_of` belong to variants 1 and 2, so ignore them at first.

## Examples

I wrote all of these examples. None of them comes from the source. Every example uses `as_of` = 2026-09-16, so the oldest day that counts as recent is 2026-08-17.

**Example 1:** The threshold is 4.5.

| Host | Reviews (listing, rating, date) | Super host | Reason |
|---|---|---|---|
| ana | (a1, 5, 2026-09-10), (a1, 4, 2026-07-01), (a2, 5, 2026-08-17), (a3, 5, 2026-09-15) | yes | She has 3 listings, an average of 4.75, and 3 of 3 listings are recent. |
| bo | (b1, 5, 2026-09-14), (b2, 5, 2026-09-13) | no | He has only 2 listings. |
| cy | (c1, 5, 2026-09-11), (c2, 5, 2026-09-11), (c3, 5, 2026-08-16) | no | The review of c3 is 31 days old, so only 2 of 3 listings are recent. |
| di | (d1, 5, 2026-09-15), (d2, 4, 2026-09-15), (d3, 4, 2026-09-15), (d3, 5, 2026-09-15) | no | The average is exactly 4.5, which is not above the threshold. |

The result is `["ana"]`.

**Example 2:** Host eve has one 5-star review on each listing. With 10 listings, 9 of them recent, the share is exactly 90%, so the result is `["eve"]`. With 9 listings, 8 of them recent, the share is about 88.9%, so the result is `[]`.

## Constraints

- The source gives no limits. Aim for a solution that handles millions of reviews.
- The reviews come in any order, and the input may be an iterator that can be read only once.
- A listing belongs to one host.
- A host with no qualifying data is simply absent from the answer.

## Variants

I wrote these variants. The source shows none.

1. **Listings without reviews:** The reviews alone cannot show a listing that nobody has reviewed. `listing_hosts` maps every listing id to its host id. When it is given, a listing without a review counts toward the minimum of three and toward the 90% share. Example: host flo has three listings with fresh 5-star reviews and qualifies. If the map also holds a fourth listing without a review, only 3 of 4 listings are recent, so she does not qualify.
2. **Average over listings:** With `average_of="listings"`, average each listing first, and then average those numbers. Example: host gus has two listings with one 5-star review each, and one busy listing with six 3-star reviews. The average over reviews is 3.5. The average over listings is about 4.33. With a threshold of 4, he qualifies only under the second reading.
3. **Reviews that keep arriving:** Write the class `SuperHostTracker(rating_threshold, *, min_listings=3, window_days=30, recent_percent=90)`. `record(review)` adds one review, and `super_hosts(as_of)` returns the current answer without reading old reviews again.
4. **SQL:** The role is Data Engineer, so also write the base question as one query. `super_hosts_sql()` returns the text of the query. The table is `reviews(host_id, listing_id, rating, review_date)`, and the parameters are `:as_of`, `:rating_threshold`, `:min_listings`, `:window_days` and `:recent_percent`.

## Follow-ups

I wrote these follow-ups. The source shows none.

1. How many stale listings may a host with $L$ listings have?
2. The reviews do not fit in memory, or they are spread over many machines. What changes?
3. How would you run this every day in a data pipeline?
4. What do you do about late, edited, deleted or repeated reviews?
5. Product wants the average over the last year only. What changes?
6. A host asks why the label is gone. How do you answer?

## Assumptions

1. **Input:** Each row has a host, a listing, a rating and a date. The source says only that the input is a sequence of ratings. A row is a `Review` or a plain tuple in the same field order.
2. **Threshold:** The source does not give the value, so the caller must pass it. "Above" means strictly above, and an equal average fails. The value may be an `int`, a `float` or a `Decimal`. A float is read as the decimal that was typed, so 4.6 means exactly 46/10.
3. **Average:** The average runs over all reviews of the host, and each review has equal weight. All reviews up to `as_of` count, including old ones. Variant 2 gives the other reading.
4. **Which listings count:** Without `listing_hosts`, a listing exists only if it has a review on or before `as_of`. Repeated reviews of one listing count as one listing.
5. **Last 30 days:** A review is recent when it is 0 to 30 days old, and both ends are included. With `window_days=0`, only a review from the same day is recent.
6. **90% rule:** The share must be at least 90%, so exactly 90% passes. The count is never rounded. A host with 3 to 9 listings therefore needs a recent review on every one.
7. **Future dates:** A review dated after `as_of` is ignored. This lets you ask about a past day. The row is still checked for errors.
8. **Repeated rows:** Two equal rows count as two reviews, because the input has no review id.
9. **No reviews at all:** A host with listings but no reviews has no average and never qualifies. In variant 2, a listing without a review is left out of the average.
10. **Bad data:** The function raises `ValueError` for an empty id, a rating that is not a whole number from 1 to 5, and a value that is not a plain `date`. It does the same for a listing with two hosts. A review that disagrees with `listing_hosts`, or whose listing is missing there, also raises it.
11. **Options:** `min_listings` is at least 1, `window_days` is at least 0, and `recent_percent` is a whole number from 0 to 100. Anything else raises `ValueError`.
12. **Tracker:** Reviews may arrive in any date order. `super_hosts(as_of)` raises `ValueError` when `as_of` is earlier than a recorded review. The tracker uses the base rules only.
13. **SQL:** The table is clean, and dates are text such as `2026-09-16`. The query does not repeat the input checks.
14. **Mentions:** The Jul 2026 report has only a title, so I assume that it is the same question.
