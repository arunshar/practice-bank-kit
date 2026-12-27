# h044: Top results with ties in SQL

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Data Engineer | **Level:** senior (from a second report) | **Round:** virtual onsite, SQL round | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Airbnb interview (Sep 2026). Only a one-line summary from the candidate's memory was available. It says that the task was to find the top results, and that the candidate should raise the handling of ties without being asked. The tables, the measure, the function names, the examples, the variants and all follow-ups except the first are ours.

## Problem

Write a SQL query that returns the top results by some measure. The prompt does not say what happens to ties, so settle that rule before you write the query.

In this bank, the results are listings and the measure is the number of booked nights. The tables are these:

| Table | Columns |
|---|---|
| `listings` | `listing_id` (key), `name`, `city` |
| `bookings` | `booking_id` (key), `listing_id`, `nights` (at least 1), `status` (`completed` or `cancelled`) |

The total of a listing is the sum of `nights` over its completed bookings. Write this function, which runs your query through an open `sqlite3` connection:

```python
top_listings(conn, limit, ties="with_ties")
```

It returns a list of `(place, listing_id, name, nights)` for every listing whose place is at most `limit`. The rows are sorted by place and then by `listing_id`. The `ties` argument defines the place of a listing:

| `ties` | Place of a listing |
|---|---|
| `"exact"` | Places run 1, 2, 3 and never repeat. The lower `listing_id` goes first when totals are equal. |
| `"with_ties"` | The place is one plus the number of listings with a strictly higher total. |
| `"distinct_values"` | The place is one plus the number of different totals that are strictly higher. |

## Examples

The source shows no examples. All of these are ours.

Listings:

| listing_id | name | city |
|---|---|---|
| 1 | River Loft | Lisbon |
| 2 | Tile House | Lisbon |
| 3 | Garden Flat | Porto |
| 4 | Wine Cellar | Porto |
| 5 | Hill Studio | Lisbon |
| 6 | Sea Cabin | Porto |
| 7 | Attic Room | Lisbon |

Bookings:

| booking_id | listing_id | nights | status |
|---|---|---|---|
| 101 | 1 | 5 | completed |
| 102 | 1 | 4 | completed |
| 103 | 2 | 7 | completed |
| 104 | 3 | 3 | completed |
| 105 | 3 | 4 | completed |
| 106 | 4 | 5 | completed |
| 107 | 5 | 2 | completed |
| 108 | 5 | 3 | completed |
| 109 | 6 | 3 | completed |
| 110 | 6 | 9 | cancelled |
| 111 | 7 | 6 | cancelled |

The totals are 9, 7, 7, 5, 5 and 3 for listings 1 to 6. Listing 7 has no completed booking.

**Example 1, `limit = 2`:**

- `"exact"` returns `(1, 1, River Loft, 9)` and `(2, 2, Tile House, 7)`.
- `"with_ties"` returns those two rows and `(2, 3, Garden Flat, 7)`.
- `"distinct_values"` returns the same three rows as `"with_ties"`.

**Example 2, `limit = 3`, shown as (place, listing_id):**

- `"exact"` returns `(1, 1)`, `(2, 2)`, `(3, 3)`.
- `"with_ties"` returns `(1, 1)`, `(2, 2)`, `(2, 3)`. The next place is 4, so nothing has place 3.
- `"distinct_values"` returns `(1, 1)`, `(2, 2)`, `(2, 3)`, `(3, 4)`, `(3, 5)`.

## Constraints

The source gives no constraints. These are ours.

- Any table can be empty.
- Totals fit in a signed 64-bit integer.
- `limit` can be larger than the number of listings.
- A bad argument raises `ValueError`. The Assumptions section lists what counts as bad.

## Variants

The source shows no variants. These are ours.

1. **Compare the rules:** `compare_places(conn)` returns `(listing_id, nights, exact, with_ties, distinct_values)` for every listing with a total. The last three values are its places under the three rules. Rows go from the highest total to the lowest, and then by `listing_id`.
2. **Top places in each city:** `top_listings_per_city(conn, limit, ties="with_ties")` returns `(city, place, listing_id, nights)`. Places start again in every city. Rows are sorted by city, place and `listing_id`. With `limit = 1` the example gives `(Lisbon, 1, 1, 9)` and `(Porto, 1, 3, 7)`.
3. **One value:** `nth_highest_total(conn, n)` returns the n-th highest distinct total, or `None` when there are fewer totals. The example gives 9, 7, 5, 3 and then `None`.
4. **Old database:** `top_listings_basic_sql(conn, limit, ties="with_ties")` returns the same rows as `top_listings`. The query may use only joins, `WHERE`, `GROUP BY`, `HAVING`, `DISTINCT`, `ORDER BY`, `LIMIT`, plain aggregates, subqueries and `WITH`.
5. **Warn about the cut:** `cutoff_splits_tie(conn, limit)` returns `True` when the `"exact"` rule leaves out a listing whose total equals the total of a listing that it keeps. The example gives `True` for limits 2 and 4, and `False` for 1, 3, 5 and 6.

## Follow-ups

The first one comes from the source. The others are ours.

1. How should ties be treated, and how do you decide?
2. Why can you not put the place condition in the `WHERE` clause of the query that computes the place?
3. What changes when the measure can be `NULL`, or when it is an average stored as a floating-point number?
4. The tables have billions of rows and a dashboard asks for the top 10 all day. What do you do?
5. The business wants exactly 10 results but calls the lower-id rule unfair. What do you suggest?
6. How do you test this query?

## Assumptions

1. **Measure and schema:** The source names neither one. We rank listings by nights from completed bookings.
2. **Tie:** Two listings tie when their totals are exactly equal. Totals are integers, so there is no rounding question.
3. **Default rule:** `"with_ties"` is the default, because it never drops a listing that is equal to one it returns. It can return more than `limit` rows.
4. **Exact rule:** The lower `listing_id` wins a tie. This choice is arbitrary, but it gives the same answer on every run.
5. **Listings without a completed booking:** They have no total and never appear. They do not count as zero.
6. **Same name:** Two listings with the same name are separate, because `listing_id` identifies a listing.
7. **Short results:** When fewer listings exist than `limit` asks for, all of them come back. Empty tables give an empty list, `None` or `False`.
8. **Bad arguments:** `limit` and `n` must be integers of at least 1, and a Boolean is rejected. `ties` must be one of the three names in lower case.
9. **City sorting:** Cities compare by the default SQLite text rule, which goes byte by byte.
