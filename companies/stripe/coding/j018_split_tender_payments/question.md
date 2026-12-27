# j018: Split tender payments with gift cards, surcharges and refunds

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged, with a note about the 2026 to 2027 university assessment | **Round:** online assessment | **Reported:** Nov 2026 (last asked 2 Nov 2026) | **Mentions:** 3

**Source:** a reported Stripe interview (Nov 2026). The page gives the rules of all four parts, the function signature and five worked examples.

## Problem

A shopper at a store terminal can pay for one purchase with several payment methods. Gift card money is spent first, and a credit card pays whatever is left. Write this function:

```python
def process_events(events: list[str], surcharge_rates: list[str]) -> list[str]: ...
```

`events` is in time order. Each entry has one of these formats:

```text
timestamp,ADD_GIFTCARD,customer_id,card_id,amount,valid_before
timestamp,CHARGE,charge_id,customer_id,amount,zip_code
timestamp,REFUND,charge_id,refund_amount
```

`surcharge_rates` lists ZIP ranges as `start_zip-end_zip:rate`. Both ends are inclusive, and the ranges do not overlap. For example, `90000-99999:0.05` means 5%.

Return exactly one string per event.

- A `CHARGE` returns `CC_CHARGE_AMOUNT,CARD_ID:AMOUNT_USED,...`. When no gift card paid anything, it returns the credit card amount alone.
- Every other event returns `""`, until Part 4 gives `REFUND` an output.

The task arrives in four parts, and each part builds on the one before.

**Part 1, basic split:** Every balance starts at 0. `ADD_GIFTCARD` adds money for a customer, who has at most one active gift card in this part. If the gift balance covers a charge, the credit card pays 0. Otherwise the whole gift balance is used, and the credit card pays the rest.

**Part 2, expiry dates:** A customer may now hold several cards, and each card has its own balance.

- A card works at time `T` only while `T < valid_before`. From `valid_before` onward its remaining money is lost.
- Spend the card that expires earliest first, and empty it before touching the next one.
- Cards without an expiry date come after all cards that have one.
- When two cards expire at the same time, spend the one with the lexicographically smaller `card_id` first.
- The output lists the cards that paid in lexicographic `card_id` order. This can differ from the order in which they were spent.

**Part 3, surcharges:** Split the charge first. Then find the rate for the charge's ZIP, which is 0 when no range holds it. The credit card pays `portion + portion * rate`. Gift card money carries no surcharge.

**Part 4, refunds:** `refund_amount` is the full amount to give back, and it includes any surcharge being returned.

- Refund the credit card first, up to what it really paid for that charge with the surcharge included.
- Put the remainder on a new gift card for the same customer. Its id is `REFUND_{charge_id}`, it never expires, and later charges can spend it like any other card without an expiry.
- `REFUND` returns `CC_REFUND,GC_REFUND`.

## Examples

All five examples come from the source.

**Example 1 (Part 1):** No surcharge ranges are given.

```text
events = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,ADD_GIFTCARD,cust2,gc2,2000,15",
          "3,CHARGE,chg1,cust2,3000,10000", "4,CHARGE,chg2,cust1,3000,10000"]
output = ["", "", "1000,gc2:2000", "0,gc1:3000"]
```

**Example 2 (Part 2):** No surcharge ranges are given. Card `gc2` expires first, so it is spent first. Both cards have expired by time 11.

```text
events = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,ADD_GIFTCARD,cust1,gc2,4000,5",
          "3,CHARGE,chg1,cust1,6000,10000", "11,CHARGE,chg2,cust1,1000,10000"]
output = ["", "", "0,gc1:2000,gc2:4000", "1000"]
```

**Example 3 (Part 3):**

```text
events          = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,CHARGE,chg1,cust1,15000,90210"]
surcharge_rates = ["80000-89999:0.02", "90000-99999:0.05"]
output          = ["", "10500,gc1:5000"]
```

**Example 4 (Part 4):**

```text
events          = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,CHARGE,chg1,cust1,15000,90210",
                   "3,REFUND,chg1,12000"]
surcharge_rates = ["90000-99999:0.05"]
output          = ["", "10500,gc1:5000", "10500,1500"]
```

**Example 5 (all parts):** The refund card is spent by two later charges.

```text
events          = ["1,ADD_GIFTCARD,cust_1,gc_1,10000,10", "2,CHARGE,chg_1,cust_1,20000,15000",
                   "3,REFUND,chg_1,21000", "15,CHARGE,chg_2,cust_1,5000,15000",
                   "16,ADD_GIFTCARD,cust_1,gc_2,3000,20", "17,CHARGE,chg_3,cust_1,9000,15000"]
surcharge_rates = ["10000-20000:0.10"]
output          = ["", "11000,gc_1:10000", "11000,10000", "0,REFUND_chg_1:5000", "",
                   "1100,REFUND_chg_1:5000,gc_2:3000"]
```

## Constraints

- Every amount is a non-negative whole number of cents.
- Surcharges come out as whole cents, so no rounding rule is needed.
- Events are well formed and in time order.
- Each `charge_id` and each `card_id` is unique.
- Every `REFUND` names an earlier `CHARGE`, and a charge has at most one refund. The refund is never more than what was paid.
- ZIP codes are five-digit strings.
- The source gives no limits on the input size and no round length.
- The source says that the 2026 to 2027 university assessment needs the camera on and full screen, and that it checks for more than one monitor.

## Variants

The source shows no variants. This one is ours.

1. **Several refunds per charge:** Write `process_partial_refund_events(events, surcharge_rates) -> list[str]`. A charge may now be refunded many times, as long as the refunds together do not exceed what was paid. Each refund still fills the credit card first. All store credit from one charge goes to the single card `REFUND_{charge_id}`.

## Follow-ups

The source shows no follow-ups. All six are ours.

1. How does your solution behave when one customer holds very many gift cards, or when there are very many ZIP ranges?
2. What changes when a surcharge does not come out as whole cents?
3. The terminal retries a request after a timeout. How do you avoid charging or refunding twice?
4. The credit card is declined after the gift cards were debited. What should happen?
5. Two terminals charge the same customer at the same moment. How do you keep the balances right?
6. How would you prove to an auditor that no money appeared or vanished?

## Assumptions

- **Final behavior:** One function covers all parts. Part 1 shows `valid_before` without using it, so the final code follows the Part 2 expiry rule.
- **Cut-off example:** The refund amount of Example 4 is cut off in the source. We read it as 12000. This fits the visible digits, and it equals the printed total of 10500 plus 1500.
- **Expiry edge:** A charge at exactly `valid_before` cannot use the card. A card added at or after its own `valid_before` is accepted and can never pay.
- **Card with no expiry in an event:** The source mentions such cards but shows no format for adding one. We accept an empty last field, as in `1,ADD_GIFTCARD,c,g,100,`.
- **Tie rule:** Two cards without an expiry are also ordered by `card_id`. The refund card has no priority of its own.
- **Lexicographic order:** Ids compare by character code, so uppercase sorts before lowercase and `gc10` sorts before `gc9`.
- **Times:** Timestamps and `valid_before` are non-negative whole numbers and compare as numbers. Equal timestamps run in input order. A timestamp that goes backwards raises `ValueError`.
- **Zero amounts:** A charge of 0 returns `0`. A card with 0 cents is never listed. A refund of 0 returns `0,0` and counts as the one refund of that charge.
- **Refund card:** It is created only when its amount is above 0. If its id already belongs to another card, the refund raises `ValueError`.
- **Expired source card:** Gift money that is refunded after the original card expired still becomes store credit without an expiry.
- **ZIP ranges:** The ends are five-digit strings, so `00501` keeps its zeros. The ranges may come in any order. Ranges that share even one ZIP, or that run backwards, raise `ValueError`.
- **Rate:** It is a non-negative decimal such as `0.05` or `1`, and it is read exactly. A surcharge that is not a whole number of cents raises `ValueError`.
- **Bad input:** The source promises good input. Our tests also check that `ValueError` is raised for an unknown event, a wrong field count, an empty id, a repeated id, a negative or non-ASCII number, a bad ZIP, an unknown charge, a refund above what was paid, and a second refund in `process_events`.
- **Variant:** An extra refund that lands on `REFUND_{charge_id}` adds to that card, even when the card was already emptied.
