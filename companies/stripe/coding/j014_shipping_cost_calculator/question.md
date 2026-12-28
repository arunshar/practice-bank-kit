# j014: Shipping cost calculator

**Metadata:** coding | topic arrays, hashing and prefix sums | roles: SWE | level: untagged | round: phone or team screen, 60 minutes | reported month: untagged, counted in Q1 2026 | mentions: 5 (the listing itself calls it a single report) | difficulty: untagged

**Source:** a reported Stripe interview (counted in Q1 2026). Only a short summary was available, and its last line was cut off. The source gives the three steps and the keywords CSV, cost tiers and multi-part. The signatures, the data shapes, the exact rules and all of the examples below are mine.

## Problem

An online store ships products to several countries. The shipping price of one unit depends on the product and on the destination country. Given one order and a table of rates, return the total shipping cost in whole cents.

An order names one country and lists its lines:

```python
order = {"country": "US", "items": [{"product": "mug", "quantity": 7},
                                    {"product": "lamp", "quantity": 2}]}
```

The problem arrives in three parts, and each part changes the shape of the rates.

**Part 1, flat price per unit:** `rates[country][product]` is the price of one unit in cents.

```python
def flat_shipping_cost(order: dict, rates: dict) -> int
```

**Part 2, quantity tiers:** `rates[country][product]` is now a list of tiers. A tier is `{"min": 1, "max": 3, "cost": 500}`.

- `min` and `max` are unit numbers, and both ends belong to the tier. The first unit of a product is unit 1.
- `max` is `None` when the tier has no upper end.
- Each unit is charged at the cost of the tier that holds its own unit number. The units in the first tier keep the first price even when the order is large.

```python
def tiered_shipping_cost(order: dict, rates: dict) -> int
```

**Part 3, mixed tiers:** A tier may now carry a `type`, and one product may mix both types.

- `"incremental"` means that every unit inside the tier pays `cost`. This is the default when `type` is missing.
- `"fixed"` means that the tier adds `cost` once when at least one unit falls inside it. The number of units inside does not matter.

```python
def mixed_shipping_cost(order: dict, rates: dict) -> int
```

An order that breaks the rules, or a rate that is missing or badly formed, raises `ValueError`.

## Examples

The source shows no examples, so all of these are mine. Every order goes to `US`.

**Part 1**, with mug at 500 and lamp at 1200:

| # | items | cost | why |
|---|---|---|---|
| 1 | 7 mugs, 2 lamps | 5900 | 7 x 500 + 2 x 1200 |
| 2 | no items | 0 | there is nothing to ship |

**Part 2**, with mug tiers 1 to 3 at 500, 4 to 6 at 400, and 7 and up at 300:

| # | items | cost | why |
|---|---|---|---|
| 3 | 3 mugs | 1500 | 3 x 500 |
| 4 | 4 mugs | 1900 | 3 x 500 + 1 x 400 |
| 5 | 8 mugs | 3300 | 3 x 500 + 3 x 400 + 2 x 300 |
| 6 | 2 mugs, then 2 mugs on another line | 1900 | the lines add up to 4 mugs |

**Part 3**, with lamp tiers 1 to 2 fixed at 1000, 3 to 5 incremental at 900, and 6 and up fixed at 2000:

| # | items | cost | why |
|---|---|---|---|
| 7 | 1 lamp | 1000 | the fixed tier is charged once |
| 8 | 2 lamps | 1000 | it is still charged once |
| 9 | 4 lamps | 2800 | 1000 + 2 x 900 |
| 10 | 50 lamps | 5700 | 1000 + 3 x 900 + 2000 |

## Constraints

- The source states no size limits. Assume up to $10^5$ lines in an order and up to $10^3$ tiers for a product.
- A quantity can be very large, for example $10^{12}$, so the running time must not grow with the quantity.
- Costs are whole cents and are zero or more. No floating-point money is needed.
- Use the Python standard library only.

## Variants

The source shows no variants. Variant 1 covers the other common reading of a volume discount, and Variant 2 covers the CSV keyword. All of them are mine.

**Variant 1, one tier for the whole quantity:** `volume_shipping_cost(order, rates) -> int` uses the Part 3 rates. The total quantity of a product picks a single tier. An incremental tier charges `cost` for every unit of the product, and a fixed tier charges `cost` once for all of them. The other tiers add nothing.

**Variant 2, CSV rates:** `parse_rates_csv(text) -> dict` reads rates in the Part 3 shape. The header is `country,product,min,max,type,cost`. An empty `max` means that there is no upper end, and an empty `type` means incremental. Rows may come in any order.

**Variant 3, many orders:** `ShippingQuoter(rates)` takes the Part 3 rates once, and `quote(order) -> int` returns the same cost as `mixed_shipping_cost`. It must stay fast when each product has many tiers and there are many orders.

**Variant 4, CSV orders:** `quote_orders_csv(rates_text, orders_text) -> dict[str, int]` returns the cost of each order ID. The orders have the header `order_id,country,product,quantity`, with one row for each line. The result lists the order IDs in the order in which they first appear.

## Follow-ups

The source shows no follow-ups, so these are mine:

1. How do the two readings of a volume discount differ, and can a larger order cost less than a smaller one?
2. What should happen when the product or the country has no rate?
3. How would you show the customer how the total was built?
4. How would you handle several currencies and taxes?
5. Rates change over time. How do you price an old order again?
6. Which tests would you write first, and why?
7. How would you add a third tier type without breaking the first two?

## Assumptions

The source leaves all of these open. Each answer is my choice.

- **Tier ends:** Both `min` and `max` are inclusive, and units count from 1. With tiers 1 to 3 and 4 to 6, unit 3 is in the first tier and unit 4 is in the second.
- **One-unit tier:** A tier with `min` equal to `max` holds one unit. A tier with `max` below `min` raises `ValueError`.
- **Coverage:** The tiers of a product may come in any order. After sorting, they must start at 1 and leave no gap and no overlap. Only the last one may have `max` of `None`.
- **Quantity past the last tier:** When the last tier has a `max` and the quantity goes beyond it, the function raises `ValueError`.
- **Meaning of fixed in Part 3:** The summary was cut off here. A fixed tier adds its amount to the cost of the tiers below it, and it does not replace them.
- **Repeated product:** Lines for the same product are added together before the tiers apply.
- **Zero quantity:** The line costs 0, but the product must still have a rate. A zero quantity reaches no tier, so no fixed cost is charged.
- **Unknown names:** An unknown country or product raises `ValueError`. The country is checked even when the order has no items. Names match with exact case.
- **Numbers:** A quantity or a cost must be a whole number that is zero or more. Negative numbers, floats and booleans raise `ValueError`.
- **Part 2 with types:** `tiered_shipping_cost` accepts `"incremental"` and raises `ValueError` for `"fixed"`. An unknown type raises `ValueError` everywhere.
- **Keys:** Every order, line and tier has the keys shown above, apart from the optional `type`. The functions do not promise a certain error for a missing key.
- **What gets checked:** The three parts and Variant 1 check only the rates that the order uses. `parse_rates_csv` and `ShippingQuoter` check every product. The quoter is not affected when the caller changes the rates later.
- **CSV cells:** Outer spaces are removed and blank lines are skipped. A row that holds only commas is not blank, so it raises `ValueError`. A quoted cell may hold a comma, and its opening quote must be the first character of the cell, with no space before it. A quote anywhere else in an unquoted cell is an ordinary character. A quote that is never closed, or text after a closing quote, raises `ValueError`. Numbers use the ten ASCII digits only. A wrong header, a wrong number of cells or an empty name raises `ValueError`. The tiers of each product come back sorted by `min`, with all four keys.
- **CSV orders:** One order ID must have one country. A second country for the same ID raises `ValueError`.
