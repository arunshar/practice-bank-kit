# a038: Object-oriented shopping cart with pricing rules

- **Kind:** coding (object-oriented design with working code)
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Software Engineer, AI infrastructure
- **Level:** not given
- **Round:** phone screen
- **Reported month:** Sep 2026
- **Mentions:** 2
- **Source:** a reported Amazon interview (Sep 2026)

**What the source holds:** Only a title and a few keywords were available. The trend guide lists a shopping cart object design with pricing rules. One report says that the phone screen asked for a simulated shopping cart, and the candidate later confirmed that code was required. Another copy of that report calls the round an onsite, but the original wording says phone screen. The source gives no operations, rules or examples, so the scope below is mine.

## Problem

Design and code an in-memory shopping cart for an online store. A customer adds and removes products, and the cart can show a priced receipt at any time. The store runs promotions, and the team expects to add new kinds of promotion often.

**Prices:** All money is a whole number of cents. A catalog holds each product's SKU (its unique code), name and unit price. The store can change a price while the product is in a cart.

**Promotions on one product:**

| Rule | Meaning |
|---|---|
| `PackPrice(sku, size, price)` | every full group of `size` units costs `price` in total, and leftover units cost the unit price |
| `BuyXGetY(sku, buy, free)` | after each `buy` paid units, the next `free` units cost nothing |
| `VolumePercent(sku, min_quantity, percent)` | the whole line gets `percent` off when it has at least `min_quantity` units |

**Promotion on the whole order:** `SpendAndSave(threshold, percent)` takes `percent` off the subtotal when the subtotal is at least `threshold`.

**How promotions combine:** Each line uses the one choice that gives the lowest line total, and the regular price is one of the choices. The subtotal is the sum of the line totals. After that, at most one order promotion applies, and it is the one with the largest discount.

**What to write:** Implement the rules above and these calls.

| Call | Result |
|---|---|
| `Catalog(products)` | a catalog with `get(sku)` and `set_price(sku, unit_price)` |
| `Cart(catalog, item_rules, order_rules)` | an empty cart |
| `add(sku, quantity=1)` | adds units |
| `remove(sku, quantity=1)` | takes units out |
| `set_quantity(sku, quantity)` | sets the exact count, and 0 deletes the line |
| `clear()` | empties the cart |
| `quantity_of(sku)` | units in the cart, or 0 |
| `receipt()` | the lines, subtotal, order discount and total |
| `total()` | the amount to pay |

The team must be able to add a new kind of promotion without editing `Cart`.

## Examples

The source shows no examples. All of these are mine. The catalog is APPLE 50, BREAD 300, SOAP 250 and RICE 1000, in cents. The rules are `PackPrice(APPLE, 3, 120)`, `BuyXGetY(SOAP, 2, 1)`, `VolumePercent(RICE, 5, 10)` and `SpendAndSave(5000, 5)`.

**Example 1, item promotions:**

| Line | Regular | Charged | Reason |
|---|---|---|---|
| APPLE x 4 | 200 | 170 | one pack for 120, and one apple for 50 |
| SOAP x 3 | 750 | 500 | the third bar is free |
| BREAD x 1 | 300 | 300 | no rule |

The total is 970.

**Example 2, exactly at the order threshold:** RICE x 5 costs 4500 and SOAP x 2 costs 500. The subtotal is 5000, so the order discount is 250 and the total is 4750.

**Example 3, just below the threshold:** Remove one SOAP from example 2. The subtotal is 4750, no order discount applies, and the total is still 4750.

**Example 4, two rules on one product:** APPLE has `PackPrice(APPLE, 3, 120)` and `VolumePercent(APPLE, 6, 25)`. Five apples cost 220 through the pack. Six apples cost 225 through the percentage, because two packs would cost 240.

## Constraints

The source gives no limits. I plan for these sizes:

- A cart has up to 1,000 lines, and a line has up to 10,000 units.
- A store has up to 1,000 active rules.
- One process and one thread use a cart.

## Variants

The source shows no variants. Both of these are mine.

1. **Several pack sizes for one product:** A product has more than one pack offer, and a customer may mix them. Return the lowest cost for exactly `quantity` units. Implement `best_pack_total(unit_price, packs, quantity)`, and make it usable in the cart as the rule `PackMix(sku, packs)`. With unit price 200 and packs 3 for 450 and 4 for 620, 6 units cost 900, 7 units cost 1070 and 8 units cost 1240.
2. **Undo:** Implement `UndoableCart`. Its `undo()` reverses the most recent change to the cart and returns True, or returns False when nothing is left to reverse.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. How do you add a new kind of promotion?
2. What changes if several promotions may stack on one line?
3. How would you support a bundle across products, such as bread and soap together for 500?
4. What happens when a price changes between adding and paying?
5. Where do stock limits belong?
6. How do you make the cart work for many users and several devices?
7. The page shows the total after every click. Can you avoid pricing the whole cart again?
8. A customer returns one unit of a pack. How much do you refund?

## Assumptions

- **Scope:** Tax, shipping, coupons typed by the customer and payment are out of scope.
- **Price source:** The cart uses the catalog price at the moment of the receipt. A receipt that was already made never changes.
- **Boundaries:** A quantity equal to `min_quantity` qualifies, and a subtotal equal to `threshold` qualifies.
- **Partial free groups:** `BuyXGetY` gives free units as soon as they are reached. With buy 2 get 2, three units cost two unit prices.
- **Rounding:** A percent discount is computed on the whole amount and rounded to the nearest cent. An exact half cent rounds the discount up.
- **Ties:** The regular price wins a tie against a rule. Between rules, the one listed first wins.
- **Order of steps:** Line prices are settled first, without looking at the order threshold. A customer can therefore miss an order promotion because a line became cheaper.
- **Errors:** An unknown SKU, a rule for an unknown SKU, a duplicate SKU, an empty SKU, removing more than the cart holds, and any value out of range raise ValueError. The cart stays unchanged after an error.
- **Ranges:** Prices are at least 0. Added and removed quantities are at least 1. Percents are from 1 to 100. Pack sizes and minimum quantities are at least 2 and 1. `buy` and `free` are at least 1. The threshold is at least 0. Booleans and floats are rejected.
- **Broken promotions:** `receipt()` raises ValueError if a promotion returns a value that is not an integer, is negative, or takes off more than the subtotal.
- **Line order:** Lines appear in the order in which each product entered the cart. A product that leaves and returns goes to the end.
- **Undo:** A failed call, or a call that changes nothing, is not an undo step. `clear()` is one step. Undo covers quantities only, so it does not reverse a catalog price change. A line that undo brings back goes to the end. There is no redo.
- **Exact quantity:** `best_pack_total` never buys extra units, even if a bigger pack would be cheaper. Zero units cost 0.
