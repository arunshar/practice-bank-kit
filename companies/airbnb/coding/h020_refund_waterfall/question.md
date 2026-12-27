# h020: Refund waterfall across payment methods

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** 45 minutes, stage not shown | **Reported:** month not shown | **Mentions:** 2 | **Difficulty:** medium (our estimate) | **Frequency:** low

**Source:** a reported Airbnb interview. Only a short summary was available, and its last sentence is cut off. The rule that orders the payments, the signatures and all examples below are ours.

## Problem

A guest paid for one booking with several payments. You are given the payment history in order. Each payment has a method, a date and an amount. You may also be given refunds that were already issued against those payments.

A new refund amount arrives. Decide how much of it goes back to each payment. A payment must be refunded in full before any money goes to the next payment, so at most one payment in the result is left partly refunded.

Write this function:

`allocate_refund(payments, prior_refunds, amount, method_priority)`

- `payments` is a list of `Payment(payment_id, method, paid_on, amount)`. The date `paid_on` is a `datetime.date`, and `amount` is a whole number of cents.
- `prior_refunds` is a list of `Refund(payment_id, amount)`. It may be empty.
- `amount` is the new refund in cents.
- `method_priority` lists the payment methods, and the first method is refunded first.

Payments are used in this order (our choice, because the source text is cut off):

1. The method that comes earlier in `method_priority` goes first.
2. Within one method, the payment with the latest date goes first.
3. For the same method and date, the payment that appears later in the history goes first.

Return a list of `Refund` entries in the order in which the payments are used. Leave out every payment that receives nothing.

## Examples

All examples are ours. They share this history and the priority `["credit", "card", "paypal"]`.

| payment_id | method | paid_on | amount |
|---|---|---|---|
| P1 | card | 2026-03-01 | 5000 |
| P2 | credit | 2026-03-02 | 2000 |
| P3 | card | 2026-03-05 | 3000 |
| P4 | paypal | 2026-03-06 | 4000 |

**Example 1:** There are no prior refunds, and the amount is 6000. The result is `[(P2, 2000), (P3, 3000), (P1, 1000)]`.

**Example 2:** The prior refunds are `[(P2, 2000), (P3, 500)]`, and the amount is 3000. The result is `[(P3, 2500), (P1, 500)]`.

**Example 3:** There are no prior refunds, and the amount is 14000. The result is `[(P2, 2000), (P3, 3000), (P1, 5000), (P4, 4000)]`.

**Example 4:** There are no prior refunds, and the amount is 14001. The function raises `ValueError`, because only 14000 can be refunded.

## Constraints

The source states no limits. We design for these:

- The history holds up to 100,000 payments and up to 100,000 prior refunds.
- Every amount is a positive integer number of cents, up to $10^{12}$.
- Payment ids are unique within one history.

## Variants

1. **No earlier refunds (source):** The history of refunds can be missing. Pass an empty list.
2. **History order (ours):** The payments are refunded in the order of the list, and the method and date are ignored. Write `allocate_refund_in_history_order(payments, prior_refunds, amount)`. In Example 1 the result becomes `[(P1, 5000), (P2, 1000)]`.
3. **Live ledger (ours):** Payments and refunds arrive over time. Write a class `RefundLedger(method_priority)` with `add_payment(payment)`, `refund(amount)` and `refundable()`. Each refund follows the base rule on the payments added so far, and `refundable()` returns the cents that are left.

## Follow-ups

The source shows no follow-ups. We expect these:

1. What should happen when the refund is larger than what is left?
2. How would you handle many refunds on the same booking?
3. How do you stop a client retry or two parallel requests from refunding twice?
4. What happens when the provider rejects one part of the refund, for example because the card was closed?
5. How would the code change if the business wanted a split in proportion to each payment?
6. How would you handle several currencies?

## Assumptions

- **Order of payments:** The source does not show the rule. We use method priority, then latest date, then later position. The priority is an argument, so the rule can change without a code change.
- **Same method and date:** The later entry in the list counts as newer, because the source calls the history ordered. Payment ids never break a tie.
- **Date order:** The base function trusts `paid_on` and does not require the list to be sorted by date.
- **Refund larger than the rest:** The function raises `ValueError` and allocates nothing. A refund equal to the rest is allowed.
- **Zero or negative amounts:** The function raises `ValueError` for payments, prior refunds and the new refund.
- **Prior refunds:** Each one names its payment. Several can name the same payment, and they add up. They do not have to follow the current priority.
- **Bad prior refunds:** An unknown payment id raises `ValueError`. So does a total above the amount of the payment.
- **Methods:** Method names are compared exactly. A payment whose method is missing from `method_priority` raises `ValueError`, even when the refund would not reach it. A repeated method in `method_priority` also raises `ValueError`. A priority method that no payment uses is fine.
- **Duplicate payment ids:** They raise `ValueError`.
- **Money:** Amounts are `int` cents in one currency. Floats and booleans raise `ValueError`.
- **Inputs:** The functions do not change their inputs. A rejected call on the ledger leaves the ledger unchanged.
