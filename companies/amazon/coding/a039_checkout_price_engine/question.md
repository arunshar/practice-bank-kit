# a039: Checkout price engine with discounts

- **Kind:** coding, asked as an object-oriented design exercise
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium
- **Roles:** SWE
- **Level:** the source gives no level
- **Round:** onsite coding
- **Reported month:** Oct 2026
- **Mentions:** 1 (a single report)
- **Source:** a reported Amazon interview (Oct 2026)

**What the source holds:** The full page was available. It lists the requirements, the follow-ups in order and some preparation notes. It has no worked examples and no numeric limits.

## Problem

An online store needs an engine that prices a cart at checkout. Design the classes, then write part of the code. The engine receives a cart and a customer, takes the discounts off, and returns the amount to pay.

- **Cart line:** It has a `productId`, a `unitPrice` and a `quantity`.
- **Customer:** The customer has a tier, which is `standard` or `premium`.
- **Discount kinds:** The engine supports `PERCENT_OFF`, `FIXED_OFF` and `BUY_X_GET_Y`.
- **Expected shape:** The interviewer expects a `Discount` abstraction with `isEligible` and `apply`, and a `PriceEngine` that coordinates the discounts.
- **Coding order:** You write the percentage discount first and buy-X-get-Y second.

**What to write here:** Use Python names for the same parts. All money is in whole cents.

| Call | Result |
|---|---|
| `LineItem(product_id, unit_price, quantity)` | one cart line with a `subtotal` |
| `Customer(tier)` | a customer with `Tier.STANDARD` or `Tier.PREMIUM` |
| `discount.is_eligible(item, customer)` | whether the discount may be used |
| `discount.apply(item)` | the cents to take off this line |
| `PercentOff(percent, product_ids, tiers)` | the `PERCENT_OFF` kind |
| `FixedOff(amount, product_ids, tiers)` | the `FIXED_OFF` kind, per line |
| `BuyXGetY(x, y, product_ids, tiers)` | the `BUY_X_GET_Y` kind |
| `PriceEngine(discounts).compute_total(items, customer)` | the final total |
| `PriceEngine(discounts).quote(items, customer)` | the total with a breakdown per line |

A discount without `product_ids` covers every product, and one without `tiers` covers every tier.

## Examples

The source shows no examples. All five below are mine.

**Example 1, a full cart:**

| Line | Unit price | Quantity | Discount |
|---|---|---|---|
| book | 1250 | 2 | 10 percent off, premium only |
| mug | 800 | 6 | buy 2 get 1 |
| pen | 199 | 3 | 500 off |

A premium customer pays 2250 + 3200 + 97 = 5547. A standard customer pays 2500 + 3200 + 97 = 5797.

**Example 2, buy 3 get 2 at 100 cents per unit:**

| Quantity | Free units, complete groups only | Free units, partial groups allowed |
|---|---|---|
| 2 | 0 | 0 |
| 3 | 0 | 0 |
| 4 | 0 | 1 |
| 5 | 2 | 2 |
| 9 | 2 | 3 |
| 10 | 4 | 4 |

**Example 3, two discounts on one line of 1000:** The discounts are 10 percent off and 200 off.

| Stacking rule | Total, percent listed first | Total, fixed listed first |
|---|---|---|
| `ADD` | 700 | 700 |
| `BEST` | 800 | 800 |
| `SEQUENTIAL` | 700 | 720 |

**Example 4, rounding and the floor at zero:** 10 percent off a line of 5 cents gives a total of 4. 10 percent off a line of 4 cents gives 4. A discount of 500 on a line of 300 gives 0.

**Example 5, a premium member price of 700:** Two units at 900 cost a premium customer 1400 and a standard customer 1800. Two units at 600 cost 1200 for a premium customer.

## Constraints

The source gives no limits. This entry uses the following ones.

- Prices and amounts are integers in cents. A unit price is at least 0, and a fixed amount is at least 1.
- A quantity is an integer of at least 1. It may be large.
- A percent is an integer from 1 to 100. X and Y are integers of at least 1.
- Each `productId` is a non-empty string and appears on at most one line.
- The cart and the discount list may be empty.
- A bad value raises `ValueError`.

## Variants

The source names no separate variants. These three come from its open questions and its practice advice, and the exact rules are mine.

1. **Stacking rules:** Pass `Stacking.ADD`, `Stacking.BEST` or `Stacking.SEQUENTIAL` to the engine. `ADD` works out each discount on the full line price and adds the amounts. `BEST` keeps only the largest one. `SEQUENTIAL` works out each discount on what the earlier ones left, so `apply` also accepts the amount still owed.
2. **Partial groups:** `BuyXGetY(..., allow_partial=True)` also gives free units from an incomplete last group, once its X units are paid.
3. **A fourth, tier-only kind:** `TierUnitPrice(tier, unit_price, product_ids)` caps the unit price for one tier. Add it without a change to the engine.

## Follow-ups

The interviewer asked these in this order.

1. How do the classes work together?
2. How is `isEligible` used?
3. Which function exactly applies a discount?
4. Give an example of `isEligible` for the percentage discount.
5. Write `apply` for the percentage discount.
6. Implement buy-X-get-Y.

The page also advises you to raise four points yourself.

7. Can several discounts stack on one line, and in which order?
8. Does the customer tier limit which discounts qualify?
9. Can a fixed discount make a line negative?
10. How would you add a fourth discount type without touching the engine?

**Round context:** The same round starts with three behavioral questions. Each one goes down to what you would do differently today. The coding part is therefore shorter than an hour.

## Assumptions

- **Scope:** Every discount works on one line. There is no discount on the whole cart.
- **Fixed amount:** `FIXED_OFF` applies once per line, and it does not multiply by the quantity.
- **Floor:** A line never goes below 0. Unused discount does not move to another line.
- **Default stacking:** All eligible discounts add up on the full line price (`ADD`), because the source describes an engine that sums the discounts and subtracts them.
- **Order:** The order of the discount list decides the order in `SEQUENTIAL`. It does not change the total in `ADD` or `BEST`.
- **Ties in `BEST`:** The earliest discount in the list wins when two amounts are equal.
- **Rounding:** Each discount amount is rounded to a whole cent, and exactly half a cent rounds up. Rounding happens once per discount and line.
- **Buy X get Y:** Only a complete group of X + Y units earns Y free units, unless `allow_partial` is set. With exactly X units nothing is free. The free units are units of the same product, and they must already be in the cart.
- **Buy X get Y in `SEQUENTIAL`:** Each unit is worth an equal share of what is still owed.
- **Tier:** The tier matters only for a discount that lists tiers.
- **Duplicate lines:** Two lines with the same product raise `ValueError`. The cart must merge them first, because a split line would lose free units.
- **Breakdown:** `quote` lists only discounts that took off at least one cent. In `ADD`, the last one is cut to what was still owed, so the listed amounts match the discount.
- **Empty limits:** An empty product list or tier list raises `ValueError`, because such a discount could never apply.
- **Out of scope:** Tax, shipping, currency conversion, coupon limits and date windows are left out.
