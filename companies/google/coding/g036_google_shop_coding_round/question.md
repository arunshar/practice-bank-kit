# g036: Google Shop order and revenue analytics (reconstructed)

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE and Applied AI, level Senior, round onsite coding 2, reported Oct 2026 (interview between Jul and Sep 2026), mentions 1.

**Source:** a reported Google interview (Oct 2026). The candidate named the problem "Google Shop" and gave no statement. The interviewer let the candidate finish every follow-up without interrupting.

**Reconstruction notice:** The report gives only the title. Everything below is a practice problem built to match the title, the round type and topic arrays, hashing and prefix sums. Treat it as a likely shape of the round, and do not treat it as the real prompt.

## Problem

You are building the order backend for a small online store called Google Shop. The store has a catalog that maps each item id to a unit price in integer cents. A customer cart is a list of `(item_id, quantity)` pairs, and the same item may appear more than once in a cart.

**Part 1 (base):** Write `checkout(cart)` that returns the total price of the cart in cents. The function must reject an unknown item id and a quantity that is not positive.

**Part 2 (promotions):** Some items carry a "buy k, get one free" promotion. For such an item, every group of `k + 1` units costs only `k` units. The promotion applies to the total quantity of that item across the whole cart, so repeated lines merge first.

**Part 3 (daily revenue queries):** The store records one revenue number per day in an array `revenue`, where `revenue[i]` is the total for day `i`. Answer many queries of the form "total revenue from day `l` to day `r`, inclusive" in $O(1)$ each after preprocessing.

**Part 4 (exact-target windows):** Revenue values can be negative on days with refunds. Count how many contiguous runs of days have a total exactly equal to a target `T`. Also return the longest such run.

**Part 5 (gift pair):** Given a budget `B` in cents, find two different items whose prices add up to exactly `B`. Return their ids, or report that no pair exists.

## Examples

Catalog: `{"pixel": 50000, "case": 2000, "cable": 1500}`.

- Cart `[("pixel", 1), ("case", 2)]` gives `54000`.
- Cart `[("cable", 1), ("cable", 2)]` gives `4500`, because the two lines merge into 3 cables.
- Cart `[]` gives `0`.
- Cart `[("watch", 1)]` raises an error because `watch` is not in the catalog.

Promotion: `cable` has "buy 2, get 1 free".

- Cart `[("cable", 3)]` gives `3000`, because 3 units form one group that costs 2 units.
- Cart `[("cable", 7)]` gives `7500`. Seven units form 2 full groups (4 paid) plus 1 leftover unit, so 5 units are paid.

Daily revenue: `revenue = [3, 4, -7, 1, 3, 3, 1, -4]`.

- The range query `(0, 2)` returns `0`, and `(1, 4)` returns `1`.
- With `T = 7`, the matching runs are `[3, 4]`, `[3, 4, -7, 1, 3, 3]`, `[1, 3, 3]` and `[3, 3, 1]`, so the count is `4`. The longest run has length `6` and covers days 0 to 5.

Gift pair: with budget `3500`, the answer is `("case", "cable")`. With budget `100`, no pair exists.

## Variants

1. **Floating prices:** Prices arrive as decimal strings such as `"19.99"`. Convert them to integer cents before any arithmetic.
2. **Percent coupons:** A coupon takes `p` percent off the cart total, applied after item promotions, and rounded half up to the nearest cent.
3. **Range updates:** Revenue for a past day can be corrected later. Range queries must still be fast when updates interleave with queries.
4. **At-most budget windows:** All daily values are non-negative, and the task is the longest run of days whose total is at most `T`.

## Follow-ups

1. How would you return the top `k` best-selling items across a stream of orders?
2. How does the design change when the catalog has 100 million items and does not fit in memory on one machine?
3. How do you keep money arithmetic exact, and where can rounding go wrong?
4. How would you test this code before it ships?
5. What changes if two promotions can apply to the same item?

## Assumptions

- **Money:** All prices and totals are integer cents, so no floating point appears in the core code.
- **Validation:** An unknown item raises `KeyError`, and a quantity of zero or less raises `ValueError`.
- **Promotion scope:** A promotion applies to the merged quantity of one item in one cart. Promotions never span different items.
- **Promotion value:** `k` is a positive integer. One promotion at most applies to each item in the base problem.
- **Revenue indexing:** Days are 0-indexed, queries are inclusive on both ends, and a query with `l > r` or an out-of-range index raises `IndexError`.
- **Empty inputs:** An empty cart costs `0`, and an empty revenue array has no windows, so the count is `0` and the longest window is `None`.
- **Longest-run ties:** When two runs share the longest length, the earliest start day wins.
- **Gift pair:** The two items must have different ids. When several pairs match, the function returns the first pair found in catalog insertion order of the second item.
- **Coupon rounding:** The discount amount rounds half up to the nearest cent, and the customer pays the rest.
