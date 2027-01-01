# k033: Food delivery system in levels

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 60 minutes | **Reported month:** Apr 2026 | **Mentions:** 4 (family count)

**Source:** a reported Coinbase interview (Apr 2026). The page rates the difficulty as medium. The count of 4 covers the food delivery family and may include the drone task (k034).

## Problem

Build a `FoodDeliverySystem` class one level at a time. It serves one user who stands at a fixed point on a plane. The interviewer decides how many levels to ask. A clean finish of levels 1 to 3 is the realistic bar, and level 4 is a bonus. No starter file is given in the room.

**Level 1, finding food:**

- `FoodDeliverySystem(user_x, user_y, restaurants, menu)` receives the user position, rows `(restaurant_id, x, y)` and rows `(restaurant_id, item_name, price)`.
- `find_cheapest(item_name)` returns `(restaurant_id, price)` for the lowest price of that item.
- `find_nearest(item_name)` returns `(restaurant_id, distance)` for the closest restaurant that sells the item. The distance is the straight-line (Euclidean) distance from the user.
- Both methods return `None` when nobody sells the item.

**Level 2, order statistics:**

- `load_orders(orders)` receives rows `(order_id, item_id, total_price, timestamp)`. One order can span several rows.
- `get_order_analytics(start, end)` returns `(order_count, total_revenue, average_order_value)` for the time range $[start, end]$. Both ends are included.
- The count is the number of different order ids. The revenue is the sum of all row prices in the range. An empty range gives `(0, 0.0, 0.0)`.

**Level 3, best orders:**

- `top_k_orders(start, end, k)` returns up to `k` pairs `(order_id, total_revenue)` from the range, with the highest revenue first.

**Level 4, best items (bonus):**

- `top_k_items(start, end, k)` returns up to `k` pairs `(item_id, volume)` from the range, with the highest volume first. The volume of an item is the sum of its row prices. It is not a count of units.

## Examples

All of the data and results below come from the source. The source prints the average rounded to two decimals, and it elides the two distances. The distance values in the table are my own calculation.

```python
user_x, user_y = 3.0, 1.5
restaurants = [(1, 4.5, 6.8), (2, 3.11, 8.89), (3, 34.5, 6.2), (4, 21.4, 7.23)]
menu = [(1, "Burger", 8), (1, "Pizza", 10), (2, "Burger", 6), (2, "Sushi", 15),
        (3, "Burger", 9), (3, "Pizza", 7), (4, "Sushi", 12)]
orders = [(1, 101, 10.0, 1), (1, 102, 5.0, 1), (2, 101, 30.0, 3),
          (3, 103, 20.0, 5), (4, 101, 15.0, 8)]
```

| Call | Result |
|---|---|
| `find_cheapest("Burger")` | `(2, 6)` |
| `find_cheapest("Sushi")` | `(4, 12)` |
| `find_cheapest("Taco")` | `None` |
| `find_nearest("Burger")` | `(1, 5.508...)` |
| `find_nearest("Sushi")` | `(2, 7.390...)` |
| `get_order_analytics(1, 5)` | `(3, 65.0, 21.67)` |
| `get_order_analytics(10, 20)` | `(0, 0.0, 0.0)` |
| `top_k_orders(1, 8, 2)` | `[(2, 30.0), (3, 20.0)]` |
| `top_k_items(1, 8, 2)` | `[(101, 55.0), (103, 20.0)]` |

## Constraints

The source states no size limits. The rules below are my practice choices, and the Assumptions section explains them.

- Ties in price, distance, revenue or volume go to the smaller id.
- Every price has at most two decimals and is not negative.
- Restaurant ids are unique, and every menu row names a listed restaurant.
- All rows of one order carry the same timestamp.
- A new call to `load_orders` replaces the earlier orders.
- `start > end` is an empty range. `k = 0` gives an empty list, and `k < 0` is an error.
- Bad input raises `ValueError`.

## Variants

The source only names these in its summary and candidate notes. It gives no exact rules, so every signature and rule here is a practice assumption.

1. **Registration by calls:** `add_restaurant(restaurant_id, x, y)`, `add_menu_item(restaurant_id, item_name, price)` and `add_order(order_id, lines, timestamp)`, where `lines` holds pairs `(item_id, price)`.
2. **Average price of a dish:** `record_price(item_name, price, timestamp)` stores one observation. `get_average_price(item_name, start, end)` returns the mean of the observations in $[start, end]$, or `None` when there are none. The candidate notes spell it `getAveragePrice`.
3. **Delivery route:** `shortest_route(item_names, courier=None)` returns `(length, restaurant_ids)`. The courier starts at `courier` (the user's point by default), collects every wanted item and ends at the user. It returns `None` when some item is not sold.
4. **Budget basket, exact:** `best_basket(budget, values)` receives an integer value for each wanted item name. It returns `(total_value, total_cost, item_names)` with the highest total value within the budget. Each item is bought at most once, at its lowest price.
5. **Budget basket, quick rule:** `ratio_basket(budget, values)` has the same output. It buys in order of value per unit of price and skips what no longer fits. Items with price 0 come first. Among equal ratios, the lower price comes first, and then the smaller name.

## Follow-ups

1. Should the data be put in order when it is loaded or when it is queried?
2. When is a heap better than a full sort for the top `k`?
3. How does the design change when new orders arrive every second?
4. With a budget of 20 dollars, which set of items is the best to buy?

## Assumptions

1. **Tie rule:** The source states none. The smaller restaurant id, order id or item id wins.
2. **Money:** A price is a whole number of cents, so sums and ties are exact. A price with a third decimal raises `ValueError`.
3. **Average value:** The method returns the unrounded quotient. The source's `21.67` is that value rounded.
4. **Order time:** The source does not cover rows of one order with different timestamps. This version rejects them.
5. **Reload:** `load_orders` replaces all orders, as the page's sample code does. A rejected load leaves the old orders in place.
6. **Repeated menu rows:** A second row for the same restaurant and item is a second offer, and the lower price counts.
7. **Id spaces:** The menu names items by text, and orders use numeric item ids. The source links the two nowhere, so the code does not link them.
8. **Names:** Item names match exactly, including letter case. The page's skeleton uses snake_case, so this version does too.
9. **Empty and reversed ranges:** A range with `start > end` holds nothing.
10. **Route:** The length is the sum of straight-line legs. Any one shortest route is acceptable. At most 15 different items may be asked for.
11. **Basket:** Values are non-negative integers, because the source never says what makes a basket "best". The exact method prefers the lower cost among equal values. Items that nobody sells are ignored, and items of value 0 are never bought.
12. **Duplicate order ids:** `add_order` rejects an order id that already exists.
