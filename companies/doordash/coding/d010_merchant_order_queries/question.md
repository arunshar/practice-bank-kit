# d010: SQL screen on merchants, menus, orders and dashers

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** DS (data engineer, analytics engineer) | **Level:** untagged | **Round:** phone screen, 60 minutes together with the Python half (d009) | **Reported month:** Mar 2026 | **Difficulty:** medium | **Frequency:** low | **Mentions:** 2 (counted for the whole screen)

**Source:** a reported DoorDash interview (Mar 2026).

**What the source shows:** A full question page was available. The screen has one Python task (d009) and four SQL queries, and the candidate chooses which part to do first. The target for a pass is three of the four queries. The page names the tables for merchants, menus, orders and dashers, and possibly customers. A diagram of the tables is given in the interview, with no sample rows. It gives no columns and no thresholds.

The page describes the SQL tasks like this:

- The first task puts each merchant, or each order, into a bucket by some threshold.
- The second task selects a top five. Its examples are merchants by number of orders and dashers by completion rate.
- The third task asks for the percentage of vegetarian merchants among all active merchants.
- The fourth task is open-ended, and many candidates only get to attempt it.

The columns, the exact rules, the fourth query, the function names and the example rows below are mine.

## Problem

You work with the database of a food delivery company. Write one SQL query for each of the four tasks. Each query lives inside a Python function that takes an open `sqlite3` connection and returns the rows as a list of tuples.

The tables are these:

| Table | Columns |
|---|---|
| `merchants` | `merchant_id` (key), `name`, `city`, `active` (0 or 1) |
| `menu_items` | `item_id` (key), `merchant_id`, `name`, `is_vegetarian` (0 or 1) |
| `dashers` | `dasher_id` (key), `name` |
| `orders` | `order_id` (key), `merchant_id`, `dasher_id` (NULL for a pickup order), `status` (`placed`, `delivered` or `cancelled`), `delivered_at` (NULL unless delivered) |
| `order_items` | `order_id`, `item_id`, `quantity`, `unit_price_cents`, with the key (`order_id`, `item_id`) |

The total of an order is the sum of `quantity * unit_price_cents` over its lines.

1. **Size of each order:** `order_sizes(conn, medium_from=1500, large_from=3500)` labels every delivered order. An order is `small` below `medium_from`, `medium` from there up to but not including `large_from`, and `large` from `large_from` up. Return `(order_id, total_cents, size)` by `order_id`.
2. **Top five merchants:** `top_merchants(conn, limit=5)` returns `(merchant_id, name, revenue_cents)` for the merchants with the highest revenue from delivered orders. The highest revenue comes first.
3. **Vegetarian merchants:** `vegetarian_merchant_percentage(conn)` returns the percentage, from 0 to 100, of active merchants whose whole menu is vegetarian.
4. **Dasher activity (my choice for the open-ended task):** `dasher_delivery_counts(conn, start, end)` returns `(dasher_id, name, deliveries)` for every dasher, by `dasher_id`. It counts the orders delivered from `start` up to but not including `end`. A dasher with no delivery in that period must appear with 0.

## Examples

The source shows no examples. All rows here are mine.

Merchants:

| merchant_id | name | city | active |
|---|---|---|---|
| 1 | Green Bowl | Minneapolis | 1 |
| 2 | Taco Stop | Minneapolis | 1 |
| 3 | Leaf Cafe | St Paul | 1 |
| 4 | Burger Barn | St Paul | 0 |
| 5 | Noodle Nook | Minneapolis | 1 |
| 6 | Sushi Go | St Paul | 0 |
| 7 | New Place | St Paul | 1 |

Menu items (merchant 7 has none):

| item_id | merchant_id | name | is_vegetarian |
|---|---|---|---|
| 11 | 1 | Falafel bowl | 1 |
| 12 | 1 | Lentil soup | 1 |
| 21 | 2 | Beef taco | 0 |
| 22 | 2 | Bean taco | 1 |
| 31 | 3 | Garden salad | 1 |
| 41 | 4 | Burger | 0 |
| 51 | 5 | Tofu noodles | 1 |
| 52 | 5 | Chicken noodles | 0 |
| 61 | 6 | Salmon roll | 0 |

Dashers: 1 Ana, 2 Ben, 3 Cam.

Orders, with each line written as item x quantity at unit price:

| order_id | merchant_id | dasher_id | status | delivered_at | lines |
|---|---|---|---|---|---|
| 101 | 1 | 1 | delivered | 2026-03-01 12:30:00 | 11 x1 at 1200 |
| 102 | 2 | 1 | delivered | 2026-03-01 18:40:00 | 21 x2 at 400, 22 x2 at 350 |
| 103 | 3 | 2 | delivered | 2026-03-02 13:00:00 | 31 x3 at 1500 |
| 104 | 4 | 2 | delivered | 2026-03-03 19:15:00 | 41 x2 at 1100 |
| 105 | 5 | 1 | delivered | 2026-03-08 00:00:00 | 51 x1 at 1300, 52 x1 at 1400 |
| 106 | 6 | 2 | cancelled | NULL | 61 x5 at 1600 |
| 107 | 6 | 1 | delivered | 2026-03-08 19:00:00 | 61 x1 at 1600 |
| 108 | 2 | NULL | delivered | 2026-03-04 12:00:00 | 21 x7 at 400, 22 x2 at 350 |
| 109 | 1 | 3 | placed | NULL | 12 x3 at 800 |

Expected results:

- **Task 1:** `(101, 1200, small)`, `(102, 1500, medium)`, `(103, 4500, large)`, `(104, 2200, medium)`, `(105, 2700, medium)`, `(107, 1600, medium)`, `(108, 3500, large)`.
- **Task 2:** `(2, Taco Stop, 5000)`, `(3, Leaf Cafe, 4500)`, `(5, Noodle Nook, 2700)`, `(4, Burger Barn, 2200)`, `(6, Sushi Go, 1600)`.
- **Task 3:** 40. Five merchants are active, and merchants 1 and 3 qualify.
- **Task 4:** From `2026-03-01 00:00:00` to `2026-03-08 00:00:00` the result is `(1, Ana, 2)`, `(2, Ben, 2)`, `(3, Cam, 0)`.

## Constraints

- The source gives no sizes. My choice is a design that would still work with millions of orders.
- The screen lasts 60 minutes for the Python task and all four queries.
- Money is stored in integer cents, and quantities are at least 1.
- Every timestamp is UTC text in the zero-padded form `YYYY-MM-DD HH:MM:SS`.
- A bad argument raises `ValueError`. The Assumptions section lists what counts as bad.

## Variants

The page prompts Variants 2, 3, 8, 9, 10 and 11: equal-size buckets, the two readings of a tie, merchant buckets and its two top five examples. It gives them no statement, so the exact contracts are mine. The other variants are mine entirely.

1. **Orders per size:** `order_size_counts(conn, medium_from=1500, large_from=3500)` returns `(size, orders)` for small, medium and large, in that sequence. A size with no orders appears with 0. The example gives 1, 4 and 2.
2. **Equal groups:** `equal_order_groups(conn, groups)` splits the delivered orders into groups whose sizes differ by at most one. It returns `(order_id, total_cents, group)`, sorted by total and then by `order_id`. Group 1 holds the lowest totals, and earlier groups take the extra orders.
3. **Keep ties:** `top_merchants_with_ties(conn, limit=5)` returns `(merchant_id, name, revenue_cents, place)`. A merchant's place is one plus the number of merchants with strictly higher revenue. Every merchant with a place up to `limit` stays, so more than `limit` rows can come back.
4. **Top five in each city:** `top_merchants_per_city(conn, limit=5)` returns `(city, place, merchant_id, revenue_cents)`, sorted by city and place. Places run 1, 2, 3 with no repeats.
5. **Any vegetarian option:** `vegetarian_option_percentage(conn)` counts an active merchant when at least one item is vegetarian. The example gives 80.
6. **Recent deliveries:** `rolling_deliveries(conn, days=7)` returns `(dasher_id, day, deliveries)` for every day on which a dasher delivered something. The number covers that day and the `days - 1` calendar days before it. The rows are sorted by `dasher_id` and day.
7. **Make it faster:** A colleague counts one day of deliveries with `SELECT COUNT(*) FROM orders WHERE date(delivered_at) = ?`, and the query reads the whole table. Write `deliveries_on_day(conn, day)` and `add_indexes(conn)` so that the database no longer has to do that. The answers must stay the same.

8. **Merchant sizes:** `merchant_sizes(conn, medium_from=10, large_from=100)` returns `(merchant_id, delivered_orders, size)` for every merchant, by `merchant_id`. The size follows the edge rule of task 1, applied to the number of delivered orders. With the edges 1 and 2, merchant 7 is `small`, merchant 2 is `large` and the other five are `medium`.
9. **Busiest merchants:** `top_merchants_by_orders(conn, limit=5)` returns `(merchant_id, name, delivered_orders)`, with the most delivered orders first. The example gives merchant 2 with 2 orders, then merchants 1, 3, 4 and 5 with 1 each.
10. **Completion rate:** `top_dashers_by_completion(conn, limit=5)` returns `(dasher_id, name, delivered, finished, percent)`, with the highest percentage first. A finished order is delivered or cancelled. The example gives `(1, Ana, 4, 4, 100.0)` and `(2, Ben, 2, 3, 66.67)` to two decimals.
11. **Highest revenue values:** `top_revenue_levels(conn, limit=5)` returns `(merchant_id, name, revenue_cents, level)`. Level 1 is the highest revenue value, level 2 is the next different value, and so on. Every merchant with a level up to `limit` stays. With `limit=2` the example gives merchants 2 and 3.

## Follow-ups

The first two come from points that the page raises. The page's tags include query optimization, but it lists no other follow-ups, so the rest are mine.

1. Should a top five be exactly five rows, or every row that ties within place five?
2. In the Python half (d009), should a tie return every best window?
3. Why does `order_items` store a price when the menu could store it?
4. What goes wrong if you join merchants to both `menu_items` and `orders` and then add up revenue?
5. How do you check that a query is slow, and what do you do about it?
6. A dashboard asks for the top five every few seconds. What do you change?
7. How would the vegetarian percentage work for a past date?
8. How do you test a query when nobody gives you the expected output?

## Assumptions

1. **Schema:** The source names tables for merchants, menus, orders, dashers and possibly customers, but no columns. I chose the columns and added `order_items`, because one order can hold several items. No task here needs customers, so I left that table out. The `active` column follows the page, which filters on active merchants.
2. **Counted orders:** Only orders with status `delivered` count in every task. A pickup order with no dasher counts for the merchant and for no dasher.
3. **Order without lines:** A delivered order with no lines has total 0, so it is `small`.
4. **Size edges:** A total equal to `medium_from` is `medium`, and a total equal to `large_from` is `large`. Both edges must be positive integers with `medium_from < large_from`.
5. **Measure for the top five:** The source offers examples and fixes no measure. Task 2 uses revenue in cents from delivered orders, and Variants 9 and 10 cover the two examples.
6. **Tie rule:** Task 2, Variant 4 and Variant 9 break a tie by the lower `merchant_id`. Variant 10 breaks an equal percentage by the lower `dasher_id`, whatever the number of finished orders. Variants 3 and 11 keep all tied merchants.
7. **Merchants without deliveries:** They do not appear in any top list, so a list can be shorter than `limit`. A merchant whose delivered orders total 0 does appear.
8. **Vegetarian merchant:** The source does not say how a merchant counts as vegetarian. Here every item on the menu must be vegetarian. The denominator is every active merchant, so an active merchant with no menu counts in it and does not qualify. The result is not rounded, and it is `None` when no merchant is active. The `active` flag affects only this task and Variant 5.
9. **Period edges:** `start` is included and `end` is excluded. `start` must be before `end`, so a zero-length period raises `ValueError`.
10. **Counts as arguments:** `limit`, `groups` and `days` must be integers of at least 1. A Boolean is rejected.
11. **Time arguments:** `start` and `end` must match `YYYY-MM-DD HH:MM:SS`, and `day` must match `YYYY-MM-DD`. Missing leading zeros and dates that do not exist raise `ValueError`.
12. **Calendar day:** A day runs from midnight to midnight UTC.
13. **Order or merchant buckets:** The page allows either. Task 1 labels orders, and Variant 8 labels merchants.
14. **Completion rate:** It is delivered orders divided by delivered plus cancelled orders that carry the dasher's id, times 100. A `placed` order is still open and counts in neither number. A dasher with no finished order is not listed.
