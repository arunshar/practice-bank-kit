# u016: Food delivery cart and pricing engine

- **Kind:** coding (object-oriented design, then a data model and concurrency)
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** hard
- **Roles:** SWE and EM
- **Level:** Senior, L5 and above
- **Round:** onsite coding, 60 minutes. Some teams run it as an onsite system design round.
- **Reported month:** May 2026
- **Mentions:** 1 (the trend guide counts 1 for May to Oct 2026)
- **Source:** a reported Uber interview (May 2026)

**What the source holds:** The page was available in full. It lists requirements, suggested classes, two pricing orders and preparation notes. The only method it spells out is `apply(Cart)` on a pricing rule, which returns a `PricingDelta`. It has no worked examples and no numeric limits except the scale follow-up. The other calls and the worked numbers below are mine.

## Problem

Design the main classes and interfaces for the cart of a food delivery app, and for the engine that prices it.

- **Customizations:** An item can carry any number of customizations, such as extra cheese, no onions or a larger size. Each one changes the item price by a positive, negative or zero amount.
- **Pricing rules:** The rules must compose, and a new rule must not require a change to the cart.
  - Surge multiplies the subtotal, for example by 1.2.
  - Membership gives subscribers a fixed percent off the subtotal, for example 5 percent, and a delivery fee of 0.
  - Promotions are coupon codes with a flat amount or a percent off, buy-one-get-one offers, and delivery fees with tiers.
- **Receipt:** It lists base price, add-ons, fees, surge, discounts and the final total.
- **Shared cart:** Several devices can edit one cart at the same time. Checkout must not lose an update.

**Try the design first:** The table below shows one possible class split, which the tests use. Sketch your own classes on paper before you read it.

**What to write here:** All money is in whole cents. A rate is in basis points, so 500 is 5 percent and 12,000 is 1.2x.

| Call | Result |
|---|---|
| `Customization(option_id, name, price_delta)`, `Item(item_id, name, base_price, customizations)` | a priced choice, and an item with its choices |
| `Menu(items)` with `configure(item_id, option_ids)` and `set_price(item_id, base_price)` | the merchant's current items |
| `LineItem(item, quantity)` | a line with `base_total`, `add_on_total` and `line_price` |
| `BuyOneGetOne`, `CouponPromotions`, `SurgePricing`, `MembershipDiscount`, `DeliveryFee`, `SalesTax` | pricing rules with `apply(context)` that return a `PricingDelta` |
| `PricingEngine(strategies).price(lines, coupon_codes=, is_member=, now=)` | a `Receipt` |
| `CartService(menu, engine, is_member, charge)` | the shared carts |
| `open_cart(customer_id, merchant_id)`, `get(cart_id)` | the active cart, and its current view |
| `add_item(cart_id, item_id, option_ids, quantity, expected_version)` | the new cart version |
| `set_quantity(cart_id, line_id, quantity, expected_version)` | the new cart version, and 0 deletes the line |
| `apply_coupon` and `remove_coupon` `(cart_id, code, expected_version)` | the new cart version |
| `quote(cart_id, now)` | a `Quote` with the version and the receipt |
| `checkout(cart_id, expected_version, seen_total, now)` | an `Order` |

A cart is open, locked during payment, or checked out. `expected_version` is the cart version that the device last saw. A change made from an older version raises `VersionConflict`.

## Examples

The source gives only sample settings: surge 1.2x, 5 percent off with a delivery fee of 0 for members, and coupons for 5 dollars or 10 percent off. The worked numbers are mine.

The menu has a burger at 1000 and fries at 400. The burger options are cheese +150, no onions 0, large +300 and small -200. Delivery costs 499 below a subtotal of 1500, 299 below 3000, and 99 from 3000 up. Tax is 8 percent.

**Example 1, a full receipt:** The cart holds two burgers with cheese and the large size, and one fries. The code TEN takes 10 percent off, and surge is 1.2x.

| Row | Member | Non-member |
|---|---|---|
| Base price | 2400 | 2400 |
| Add-ons | 900 | 900 |
| Coupon TEN | -330 | -330 |
| Surge | 594 | 594 |
| Membership | -178 | no row |
| Delivery fee | 0 | 99 |
| Tax | 271 | 293 |
| **Total** | 3657 | 3956 |

**Example 2, a coupon with surge only:** The subtotal is 2000. With 500 off, the total is (2000 - 500) x 1.2 = 1800. With 10 percent off, the total is 2160.

**Example 3, two coupons:** The subtotal is 2000 and no other rule is active. Ten percent off plus 500 off gives 1300, whichever code was typed first.

**Example 4, buy one get one:** An item costs 1000 plus 150 of add-ons.

| Units | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Total | 1150 | 1300 | 2450 | 2600 |

**Example 5, two devices:** Both devices see version 2. The first one adds fries and gets version 3. The second one sends its change with version 2 and gets `VersionConflict`, and the cart keeps the fries.

## Constraints

The source gives no limits for the coding part. I use these.

- Prices are integers of at least 0, and quantities are integers of at least 1.
- Rates are integers in basis points. Percents go from 1 to 10,000, and surge is at least 10,000.
- A cart has up to a few hundred lines, and a quantity may be large.
- Many threads may call one `CartService`.
- A bad value raises `ValueError`, and a failed change leaves the cart as it was.

## Variants

1. **Different lines from different devices (source):** Two devices change different items at the same moment, and both changes should succeed. Implement `set_line_quantity(cart_id, line_id, quantity, expected_line_version)`.
2. **System design round (source):** The same prompt is run as a design discussion, with the data model, concurrency and scale as the main topics. Question u083 covers a design round on the same product.

## Follow-ups

All of these come from the source.

1. Two devices add items at the same moment. What happens?
2. A price changes while the cart is open. What does the customer pay?
3. A promotion expires between viewing and checkout. What happens?
4. How do you fix the price at checkout, so that the order shows the total that the customer saw?
5. A checkout is retried. How do you avoid a second order or a second charge?
6. In which order do the pricing rules run, and why does it matter?
7. What tables would you use, and how do you find the active cart quickly?
8. How does this scale to 10 million concurrent orders in several regions?

## Assumptions

- **Pricing order:** The source gives two orders that disagree on membership. One is discounts, surge, fees. The other is promotions, surge, membership, delivery fee, tax. I use the second one, with buy-one-get-one before coupon codes. Rules run in this order even if the engine receives them in another order.
- **Percent base:** Each percent applies to the running amount left by the earlier rows. The surge multiplier does the same.
- **Several coupons:** They stack. Percent codes run first and flat codes second, and the code text breaks ties.
- **Coupon minimum:** It is compared with the subtotal before discounts, and an equal subtotal qualifies.
- **Refused coupon:** It gives no discount and leaves a note on the receipt. Codes are case-sensitive.
- **Expiry:** An offer is valid while `now < expires_at`, so it is already expired at `expires_at`. `now` is an integer from the server clock.
- **Buy one get one:** Units of the same item count together across lines. Half of them, rounded down, get a free base price, and those are the cheapest ones. Add-ons stay payable. A unit that costs less than its base price gives a credit of only what it costs.
- **Delivery tiers:** The tier depends on the subtotal before discounts, so a coupon does not raise the fee. A subtotal equal to a minimum reaches that tier.
- **Surge:** It applies to the food amount after promotions. It does not multiply the delivery fee.
- **Tax:** It applies to the whole running amount, including delivery. Real tax rules depend on the place.
- **Rounding:** Each row is rounded to a whole cent, and an exact half cent rounds up.
- **Floor:** A unit price and a running amount never go below 0. The add-on amount or the flat coupon is cut to fit.
- **Empty cart:** It costs 0 with no fee, and it cannot be checked out.
- **Options:** The same option may be chosen twice. The order of the options does not matter, so the same choices join one line.
- **Active cart:** A customer has at most one active cart per merchant. The cart stays active until checkout finishes.
- **Versions:** A new cart has version 1, and each successful change adds 1, even if the quantity stays the same. Locking and finishing do not change the version.
- **Price source:** An open cart uses current menu prices. The receipt is fixed when checkout locks the cart.
- **Changed total:** Checkout refuses any total that differs from `seen_total`, including a lower one. It compares only the total.
- **Payment call:** `charge(order_id, amount)` returns `True` for paid and `False` for declined. The payment provider gives the same answer when it sees the same `order_id` again.
- **Declined payment:** The cart opens again at the next version.
- **Unknown payment result:** The cart stays locked, and a repeated checkout with the same version finishes it.
