# j014: Shipping cost calculator

**Metadata:** coding | topic arrays, hashing and prefix sums | roles: SWE | level: untagged | round: phone screen, 60 minutes | reported month: Dec 2025 (last asked 19 Dec 2025), also counted in Q1 2026 | mentions: 5 (the page itself is labeled a single report) | difficulty: medium

**Source:** a reported Stripe interview (Dec 2025). The function, the data shapes, the three steps and Examples 1 to 6 come from the source. Examples 7 to 17, the variants marked as the bank's own, and the assumptions are mine. The source suggests that you finish all three steps in 35 minutes.

## Problem

An online store ships products to several countries. The shipping price of one unit depends on the product and on the destination country. Write one function that returns the total shipping cost of an order as a whole number.

```python
def calculate_shipping_cost(order: dict, shipping_cost: dict) -> int
```

The order has the same shape in every step. It names one country and lists its lines:

```python
order_us = {"country": "US", "items": [{"product": "mouse", "quantity": 20},
                                       {"product": "laptop", "quantity": 5}]}
```

`shipping_cost` maps each country to a list with one entry per product. The entry changes in each step, and the same function has to grow with it.

**Step 1, one price per unit:** An entry is `{"product": "mouse", "cost": 550}`. Every unit costs the same.

**Step 2, volume discounts:** An entry is `{"product": "laptop", "costs": [...]}`, and `costs` is a list of tiers.

```python
"costs": [{"minQuantity": 0, "maxQuantity": 2, "cost": 1000},
          {"minQuantity": 3, "maxQuantity": None, "cost": 900}]
```

- The first tier starts at `minQuantity` 0.
- `maxQuantity` is the last unit that the tier covers, and `None` means that the tier has no limit. The tier 0 to 2 prices units 1 and 2, and the tier 3 to `None` prices unit 3 and every later unit.
- Each unit pays the cost of its own tier. A larger order does not change the price of its first units.

**Step 3, mixed pricing types:** Each tier now has a `type`, and one product may switch back and forth between the two types.

- `"incremental"` charges `cost` for every unit inside the tier, as in Step 2.
- `"fixed"` charges `cost` once for the whole tier when at least one unit falls inside it. Later tiers still add their own cost.

## Examples

**From the source:** Both orders hold 20 mice and 5 laptops. One ships to `US` and the other ships to `CA`. In Steps 2 and 3, the mouse has one incremental tier from 0 to `None` at the Step 1 price.

| # | step | order | laptop cost | result | why |
|---|---|---|---|---|---|
| 1 | 1 | US, mouse at 550 | 1000 | 16000 | 20 x 550 + 5 x 1000 |
| 2 | 1 | CA, mouse at 750 | 1100 | 20500 | 20 x 750 + 5 x 1100 |
| 3 | 2 | US | 0 to 2 at 1000, 3 to `None` at 900 | 15700 | 11000 + 2 x 1000 + 3 x 900 |
| 4 | 2 | CA | 0 to 2 at 1100, 3 to `None` at 1000 | 20200 | 15000 + 2 x 1100 + 3 x 1000 |
| 5 | 3 | US | 0 to 2 fixed at 1000, 3 to `None` incremental at 900 | 14700 | 11000 + 1000 + 3 x 900 |
| 6 | 3 | CA | 0 to 2 fixed at 1100, 3 to `None` incremental at 1000 | 19100 | 15000 + 1100 + 3 x 1000 |

**Mine, three tiers:** A keyboard costs 500 for 0 to 2, 400 for 3 to 5, and 300 for 6 to `None`. The source gives this tier layout and the five quantities as a practice test, and the prices are mine.

| # | keyboards | result | why |
|---|---|---|---|
| 7 | 2 | 1000 | 2 x 500 |
| 8 | 3 | 1400 | 2 x 500 + 1 x 400 |
| 9 | 5 | 2200 | 2 x 500 + 3 x 400 |
| 10 | 6 | 2500 | 2 x 500 + 3 x 400 + 1 x 300 |
| 11 | 10 | 3700 | 2 x 500 + 3 x 400 + 5 x 300 |
| 12 | 2, then 2 on another line | 1800 | the two lines add up to 4 keyboards |

**Mine, mixed tiers:** A monitor costs a fixed 1000 for 0 to 2, an incremental 900 for 3 to 5, and a fixed 2000 for 6 to `None`.

| # | monitors | result | why |
|---|---|---|---|
| 13 | 0 | 0 | no unit reaches a tier |
| 14 | 1 | 1000 | the fixed tier is charged once |
| 15 | 2 | 1000 | it is still charged once |
| 16 | 4 | 2800 | 1000 + 2 x 900 |
| 17 | 50 | 5700 | 1000 + 3 x 900 + 2000 |

## Constraints

- The source states no size limits. Assume up to $10^5$ lines in an order and up to $10^3$ tiers for a product.
- A quantity can be very large, for example $10^{12}$, so the running time must not grow with the quantity.
- Costs are whole numbers of zero or more. No floating-point money is needed.
- Use the Python standard library only.

## Variants

The source mentions the first variant, because some versions of the statement describe a tier as `[min, max)`. The other variants are the bank's own.

**Variant 1, exclusive upper ends:** `exclusive_shipping_cost(order, shipping_cost) -> int` uses the same entries, but `maxQuantity` is now the first unit that the tier does not cover. Units still count from 1. The tiers 0 to 3 at 1000 and 3 to `None` at 900 price 5 laptops at 2 x 1000 + 3 x 900 = 4700.

**Variant 2, one tier for the whole quantity:** `volume_shipping_cost(order, shipping_cost) -> int` picks a single tier from the total quantity of a product. An incremental tier charges `cost` for every unit of the product, and a fixed tier charges `cost` once for all of them. The other tiers add nothing.

**Variant 3, many orders:** `ShippingQuoter(shipping_cost)` takes the costs once, and `quote(order) -> int` returns the same total as `calculate_shipping_cost`. It must stay fast when each product has many tiers and there are many orders.

**Variant 4, costs in CSV:** `parse_shipping_cost_csv(text) -> dict` reads the Step 3 dictionary from CSV text. The header is `country,product,minQuantity,maxQuantity,type,cost`. An empty `maxQuantity` means that there is no limit, and an empty `type` means incremental. Rows may come in any order.

**Variant 5, orders in CSV:** `quote_orders_csv(rates_text, orders_text) -> dict[str, int]` returns the cost of each order ID. The orders have the header `order_id,country,product,quantity`, with one row for each line. The result lists the order IDs in the order in which they first appear.

**Variant 6, nested dictionaries:** `nested_shipping_cost(order, rates) -> int` prices the data shape that this bank used before the full statement was available. `rates[country][product]` is either the price of one unit or a list of tiers such as `{"min": 1, "max": 3, "cost": 500, "type": "fixed"}`. The pricing rules do not change.

## Follow-ups

The first two come from the source, and the rest are mine.

1. Your function passes the examples. What is missing before you would run it in production?
2. What changes when the tiers of a product are not in order?
3. How do the two readings of a volume discount differ, and can a larger order cost less than a smaller one?
4. What should happen when the product or the country has no price?
5. How would you show the customer how the total was built?
6. How would you handle several currencies and taxes?
7. Prices change over time. How do you price an old order again?
8. Which tests would you write first, and why?
9. How would you add a third tier type without breaking the first two?

## Assumptions

The source tells you to ask about sorted tiers, inclusive ends, gaps, overlaps, a zero or negative quantity, an empty order and a missing product. It does not fix the answers, so each rule below is my choice.

- **Start of a tier:** A tier may start one unit after the end before it, as in 0 to 2 and 3 to 5. It may also repeat that end, as in 0 to 2 and 2 to 5. Both forms price unit 3 in the second tier. The first tier therefore starts at 0 or 1.
- **Coverage:** The tiers of a product may come in any order. After sorting, a gap or an overlap raises `ValueError`. So does a tier that covers no unit, or a tier after one with no limit.
- **Exclusive ends:** In Variant 1, each tier after the first must start exactly at the `maxQuantity` before it.
- **Quantity past the last tier:** When the last tier has a limit and the quantity goes beyond it, the function raises `ValueError`.
- **Repeated product in an order:** Lines for the same product are added together before the tiers apply. The source never shows this case, and its sample code prices every line by itself, so ask.
- **Repeated product in the costs:** Two entries for one product in the country raise `ValueError`.
- **Zero quantity and empty order:** Both cost 0, but every named product and the country must still have an entry. A zero quantity reaches no tier, so no fixed cost is charged.
- **Unknown names:** An unknown country or product raises `ValueError`. Names match with exact case.
- **Numbers:** A quantity, a cost or a tier end must be a whole number of zero or more. Negative numbers, floats and booleans raise `ValueError`.
- **Entry shape:** An entry with both `cost` and `costs`, or with neither, raises `ValueError`. Entries of both shapes may appear in one table. A missing `type` means incremental, and an unknown type raises `ValueError`.
- **Keys:** Every order, line, entry and tier has the keys shown above, apart from the optional `type`. The functions do not promise a certain error for another missing key.
- **What gets checked:** `calculate_shipping_cost` and Variants 1, 2 and 6 check the prices of the products that the order uses. `parse_shipping_cost_csv` and `ShippingQuoter` check every product. The quoter is not affected when the caller changes the costs later.
- **CSV cells:** Outer spaces are removed and blank lines are skipped. A row that holds only commas is not blank, so it raises `ValueError`. A quoted cell may hold a comma, and its opening quote must be the first character of the cell, with no space before it. A quote anywhere else in an unquoted cell is an ordinary character. A quote that is never closed, or text after a closing quote, raises `ValueError`. A cell holds at most 131,072 characters, which is the default limit of Python's `csv` module, and a longer cell raises `ValueError`. Numbers use the ten ASCII digits only. A wrong header, a wrong number of cells or an empty name raises `ValueError`.
- **CSV results:** Countries and products keep the order of their first row. The tiers of each product come back sorted by `minQuantity`, with all four keys.
- **CSV orders:** One order ID must have one country. A second country for the same ID raises `ValueError`.
