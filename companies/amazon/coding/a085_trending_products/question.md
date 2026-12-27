# a085: Top-K trending products in a time window

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** SDE II | **Round:** hiring manager coding round, virtual onsite | **Reported month:** Nov 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Amazon interview (Nov 2026). It is a single report, and the round also covered the principles Deliver Results and Bias for Action. The full problem page was available, but its answers were not. The stream of purchases, the two method names, their arguments, the read-heavy follow-up and the concerns in follow-up 2 come from the source. Everything else here is a stated choice of this bank.

## Problem

An online store receives a stream of purchases. Each purchase has a product ID and a timestamp in seconds. Build an object that records purchases and can tell which products sold most often in the recent past.

Implement two operations:

- `recordPurchase(productId, timestamp)` stores one purchase.
- `getTopK(k, windowSeconds)` returns the `k` products with the most purchases during the last `windowSeconds` seconds, with the best seller first.

Each query brings its own `k` and its own window length. Purchases and queries can be mixed in any order.

The bank uses Python names. Write a class `TrendingProducts` with `record_purchase(product_id, timestamp)` and `get_top_k(k, window_seconds, now=None)`. The optional `now` is my addition, because the reported signature does not say where the current time comes from. When it is missing, the current time is the latest recorded timestamp.

## Examples

The source shows no examples, so all of these are mine. Record these six purchases first.

| Timestamp | 1 | 2 | 3 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|
| Product | book | lamp | book | mug | lamp | mug |

| Query | Result | Reason |
|---|---|---|
| `get_top_k(1, 3)` | `["mug"]` | Timestamps 8 to 10 count. The mug sold twice and the lamp once. |
| `get_top_k(5, 3)` | `["mug", "lamp"]` | Only two products sold, so the list is shorter than `k`. |
| `get_top_k(2, 8)` | `["mug", "book"]` | The lamp sale at 2 is exactly 8 seconds old and does not count. The book and the lamp tie at one sale, and `book` comes first. |
| `get_top_k(3, 9)` | `["lamp", "mug", "book"]` | The lamp sale at 2 now counts, and the book sale at 1 does not. |
| `get_top_k(3, 10)` | `["book", "lamp", "mug"]` | All three products sold twice. |
| `get_top_k(2, 8, now=17)` | `["mug"]` | Only the sale at 10 is less than 8 seconds old at time 17. |

## Constraints

The source gives no limits and no tie rule. These are my working limits.

- There are up to $10^5$ purchases, and timestamps are integers from 0 to $10^9$.
- `k` and `window_seconds` are positive integers.
- Product IDs are non-empty strings.

## Variants

The source lists no variants. This one is mine.

1. **Limited history:** No query will ever ask for more than `max_window_seconds`, and the service must not keep purchases forever. Some purchases also arrive late and out of order. The bank's name is `BoundedTrending(max_window_seconds)` with the same two methods. Its `record_purchase` returns `True` when the purchase is kept and `False` when it is already too old to matter.

## Follow-ups

1. **Far more reads:** This follow-up comes from the source. Traffic becomes about 100 times heavier on the read side. Change the design so that `getTopK` becomes cheap. The bank's name is `ReadHeavyTrending(windows)`, where `windows` lists the window lengths that callers may use. It has the same two methods.
2. **Skewed clocks and old events:** The source names these as points to raise. Purchase timestamps come from machines whose clocks disagree. Some are late, and some are in the future. What can go wrong, and what do you do? How do you show that old purchases stop counting?
3. **Quiet periods:** This one is mine. No purchase arrives for ten minutes. Does the read-heavy design still give the right answer, and who pays for the cleanup?
4. **Many threads:** This one is mine. How do you keep reads fast and correct while purchases arrive on other threads?
5. **Many machines:** This one is mine. One machine cannot take all purchases. How do you compute the global answer?
6. **Meaning of trending:** This one is mine. A product that always sells well fills the list every day. How would you find products that are rising?

## Assumptions

- **Window length:** The source does not say whether `window_seconds` is the same on every call. The base problem lets it differ on each call.
- **Clock skew:** Timestamps are taken as correct. No class guesses or repairs a skewed clock, and follow-up 2 discusses it.
- **Current time:** `now` defaults to the latest recorded timestamp. A caller who has a clock passes `now`.
- **Window edges:** A purchase at time `t` counts when `now - window_seconds < t <= now`. A purchase that is exactly `window_seconds` old does not count. A window of 1 covers only the second `now`.
- **Ties:** Products with equal counts are ordered by product ID, and the smaller string comes first in Python string order.
- **Return value:** The result is a list of product IDs without counts. It holds fewer than `k` IDs when fewer products sold in the window, and it is empty when none did.
- **One purchase, one unit:** Each call adds one to the count. The same product may be bought many times in the same second.
- **Order of events:** `TrendingProducts` and `ReadHeavyTrending` expect timestamps that never decrease, and equal timestamps are fine. An earlier timestamp raises `ValueError`. Only `BoundedTrending` accepts late purchases.
- **Too late:** With `latest` as the largest timestamp seen, `BoundedTrending` drops a purchase when `t <= latest - max_window_seconds`.
- **Use of `now`:** `TrendingProducts` accepts any `now`, including one in the past. The other two classes raise `ValueError` when `now` is earlier than their latest time.
- **Clock of the read-heavy class:** A query with a later `now` moves its clock forward. A missing `now` then means this clock, which can be later than the latest purchase. A purchase before that clock then raises `ValueError`. In the other two classes a query changes nothing.
- **Allowed windows:** `BoundedTrending` raises `ValueError` for a window above its limit. `ReadHeavyTrending` raises `ValueError` for a window that was not listed, and for an empty list of windows.
- **Invalid input:** A timestamp or `now` must be an int of at least 0. `k` and every window length must be an int of at least 1. A bool is rejected. A product ID must be a non-empty string. Every violation raises `ValueError` and leaves the object unchanged.
