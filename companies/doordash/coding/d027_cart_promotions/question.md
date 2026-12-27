# d027: Best promotion for a cart

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level untagged, round phone screen Code Craft (object design, 60 minutes), medium difficulty, reported month Dec 2025, single report, 1 mention. The source is a reported DoorDash interview (Dec 2025).

**What the source gives:** The full question page was available. It states the two promotion types and names the edge cases that the later parts add. It shows no examples, limits or tests, and its design hints are not verified. The class names below and everything marked as mine fill those gaps.

## Problem

A shopping cart holds items with prices, and the order also has one shipping fee. You receive a list of promotions, and each one has one of two types:

- A **percentage promotion** lowers the item total by a percentage. It never lowers the shipping fee.
- A **fixed promotion** takes a set amount of money off the items plus shipping. The payment never goes below zero.

The customer uses one promotion. Find the lowest final payment. Ask the interviewer whether the customer may also use none when no promotion helps.

The round comes in several parts, and each part adds an edge case.

This is an object design round, so sketch your own classes before you read on. The tests use the names below, and they are mine.

- `CartItem(name, unit_price_cents, quantity=1)` and `Cart(items, shipping_cents)` describe the order. A cart has the properties `subtotal_cents` (items only) and `total_cents` (items plus shipping).
- `PercentagePromotion(name, basis_points)` stores the percentage in hundredths of a percent, so 1250 means 12.5%.
- `FixedPromotion(name, amount_cents)` stores the amount in cents.
- Every promotion is a `Promotion` and answers `discount_cents(cart)`. It also answers `applies_to(cart)`, which is `True` unless the offer has a condition that the cart does not meet.
- `best_promotion(cart, promotions)` returns a `Quote` with the fields `total_cents` and `promotion`. The second field is `None` when no promotion is used.

More promotion types are likely to come later, so the design counts as well as the result.

## Examples

The source shows no examples. All of these are mine, and amounts are in cents.

| Items | Shipping | Promotions in order | Payment | Promotion used | Reason |
|---|---|---|---|---|---|
| 2 at 1200, 1 at 600 | 500 | 20%, fixed 500 | 2900 | 20% | The percentage saves 600, and the fixed one saves 500. |
| 1 at 1000 | 500 | 30%, fixed 400 | 1100 | fixed 400 | The percentage saves only 300, because shipping is excluded. |
| 1 at 800 | 300 | 100%, fixed 1000 | 100 | fixed 1000 | The percentage leaves all the shipping. The fixed one also pays for part of it. |
| 1 at 800 | 300 | fixed 2000 | 0 | fixed 2000 | A payment stops at zero. |
| 1 at 2000 | 0 | 25%, fixed 500 | 1500 | 25% | Both save 500, and the first one in the list wins. |
| 1 at 700 | 200 | none | 900 | `None` | The customer pays the full price. |

## Constraints

The source gives no limits. These are my working limits.

- A cart has up to 10,000 item lines, and there are up to 100,000 promotions. Either list may be empty.
- Prices, fees and fixed amounts are whole numbers of cents that are 0 or larger.
- A quantity is at least 1.
- A percentage lies between 0 and 10,000 basis points.

## Variants

Variants 1 to 4 are the successive parts that the source names. Variant 5 comes from the wording of its output rule. Variants 6 to 9 are mine.

1. **Empty cart:** There are no items, but the shipping fee remains. A percentage saves nothing. A fixed promotion can still lower the fee.
2. **Fixed amount above the bill:** The payment is zero and never negative.
3. **Promotion that does not apply:** An offer may need a minimum purchase. Check this before you use it. `MinimumSpendPromotion(inner, minimum_cents)` gives the discount of `inner` only when the item total reaches the minimum.
4. **Ties:** Two promotions may give the same payment. The source accepts either one, and says the interviewer may ask for a fixed rule.
5. **Exactly one promotion:** `best_required_promotion(cart, promotions)` returns a `Quote` and must name a promotion whenever at least one applies, even if it saves nothing.
6. **Fixed amount for items only:** `FixedPromotion(name, amount_cents, covers_shipping=False)` can lower the item total to zero, but it never touches shipping.
7. **Largest saving:** `CappedPromotion(inner, cap_cents)` gives the discount of `inner`, but never more than the cap.
8. **One of each type:** The customer may now combine at most one percentage promotion and at most one fixed promotion. The percentage is taken from the original item total first. The fixed amount then comes off what is left. `best_pair(cart, promotions)` returns a `PairQuote` with the fields `total_cents`, `percentage` and `fixed`.
9. **Many carts:** `PromotionCatalog(promotions)` holds one list and answers `lowest_total_cents(cart)` for many carts. It handles percentage and fixed promotions only.

## Follow-ups

Follow-ups 1 to 4 are the edge cases from the source, put as questions. The others are mine.

1. What do you return for an empty cart?
2. What happens when a fixed amount is larger than the bill?
3. Where do you check whether a promotion applies to the cart?
4. Two promotions tie. Which one do you return, and is that choice repeatable?
5. The same promotion list now serves millions of carts. How do you avoid reading the whole list each time?
6. Product asks for a free-shipping promotion next week. What do you have to change?
7. Why are amounts stored in whole cents, and where does rounding happen?
8. In variant 8, what would change if the fixed amount came off first?
9. How would you handle expiry dates and a coupon that can be used only once?
10. How would you test this code?

## Assumptions

- **Return value:** The source asks for the final amount. I return a `Quote` that holds the amount and the promotion, so a test can check the choice.
- **Fixed promotions and shipping:** The source takes a fixed amount off items plus shipping, and it keeps shipping out of percentages. Variant 6 is my own change to the first rule.
- **Percentage input:** The source passes a percent and multiplies the item total by $(1 - percent/100)$. I pass basis points, so a percent of 20 is 2000.
- **Floor:** A payment never falls below zero, and unused value is lost.
- **No promotion:** The source says exactly one and then asks you to clarify the case where none helps. In `best_promotion` the customer may use none, and a promotion that saves nothing is never reported. Variant 5 covers the strict reading. No discount is negative, so both readings give the same payment.
- **Nothing applies:** In variant 5, the field is `None` when the list is empty or no promotion applies.
- **Eligibility:** `applies_to` is checked before the discount is read. A promotion that does not apply is never reported.
- **Ties:** When two promotions give the same payment, the earlier one in the list wins. The source allows any of them, and a fixed rule makes the result repeatable.
- **Rounding:** The percentage discount is computed once on the whole item total. It is rounded to the nearest cent, and exactly half a cent rounds up. A 10% discount on 5 cents is therefore 1 cent, and on 4 cents it is 0. The source says to round only the output. Rounding the payment with halves going up would differ from my rule by one cent at an exact half.
- **Touching rules:** An item total equal to the minimum spend qualifies. A discount equal to the cap is allowed in full. Shipping does not count toward the minimum.
- **Empty cart:** It is valid. The customer pays the shipping fee, minus any fixed amount that covers shipping. One line in the source says the result is the shipping fee, and the same line says a fixed amount can still apply. I follow the second statement.
- **One of each type:** `percentage` is the earliest promotion with the largest percentage discount, or `None` when that discount is 0. `fixed` is the earliest one that saves the most on what is left, or `None` when it saves 0. `best_pair` and `PromotionCatalog` accept only `PercentagePromotion` and `FixedPromotion`.
- **Bad input:** An amount, percentage or quantity outside its range raises `ValueError`. So does a `bool`, a float or a string in place of a whole number. A list entry that is not an item or a promotion of an accepted type also raises `ValueError`.
- **Broken promotion types:** `best_promotion` raises `ValueError` when a promotion reports a discount below 0 or above the total of the cart.
- **Taxes and tips:** They are outside this problem.
