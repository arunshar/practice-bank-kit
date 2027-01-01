# h020: Refund waterfall across payment methods

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding and tech screen, 45 minutes | **Reported:** Apr 2026 (last asked) and Feb 2026 | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** low

**Source:** a reported Airbnb interview (Apr 2026). The source gives the input and output format, the order of the payments, one worked example and a list of edge cases. The function names, the error rules, the limits and the parts marked as ours come from the bank. The source suggests a target of under 20 minutes. It says that the interviewer often questions or changes the ordering rule in the middle of the round. It also suggests that you practice this together with a bank account class (h024 in this bank).

## Problem

A guest paid for one booking with several payments. Some of that money may already have been refunded. A new refund amount arrives, and you decide how much of it goes back to each payment.

Write this function:

`allocate_refund(payments, prior_refunds, refund_amount, short_fill=False)`

- `payments` is a list of `(payment_id, method, date, amount)`. The method is `CREDIT`, `CREDIT_CARD` or `PAYPAL`.
- `prior_refunds` is a list of `(refund_id, payment_id, amount)`. Each entry was already refunded against the named payment.
- `refund_amount` is an integer, and it is the amount to allocate now.
- `short_fill` is ours. Variant 2 explains it.

The source gives these rules:

1. The methods go in this order: `CREDIT` first, then `CREDIT_CARD`, then `PAYPAL`.
2. Within one method, the more recent payment goes first.
3. A payment gives back everything that is left on it before the next payment is used. Only the last payment in the result may be refunded in part.
4. The work stops when the whole refund amount is allocated.

Return a list of `(refund_label, payment_id, method, amount)` in the order in which the payments are used. The labels are `a`, `b`, `c` and so on, and they start again at `a` in every call. Leave out every payment that gives nothing.

## Examples

**Example 1 (source):** The payments are:

| payment_id | method | date | amount |
|---|---|---|---|
| 1 | CREDIT | 2023-01-15 | 40 |
| 2 | PAYPAL | 2023-01-10 | 60 |
| 3 | PAYPAL | 2023-01-20 | 40 |

The prior refund is `(R1, 1, 20)`, and the refund amount is 50. The result is `[(a, 1, CREDIT, 20), (b, 3, PAYPAL, 30)]`. Payment 1 has only 20 left after the prior refund, and payment 3 is newer than payment 2.

Examples 2 to 4 are ours. They share this history:

| payment_id | method | date | amount |
|---|---|---|---|
| P1 | CREDIT_CARD | 2026-03-01 | 50 |
| P2 | CREDIT | 2026-03-02 | 20 |
| P3 | CREDIT_CARD | 2026-03-05 | 30 |
| P4 | PAYPAL | 2026-03-06 | 40 |

**Example 2:** There are no prior refunds, and the amount is 60. The result is `[(a, P2, CREDIT, 20), (b, P3, CREDIT_CARD, 30), (c, P1, CREDIT_CARD, 10)]`.

**Example 3:** The prior refunds are `[(R1, P2, 20), (R2, P3, 5)]`, and the amount is 30. The result is `[(a, P3, CREDIT_CARD, 25), (b, P1, CREDIT_CARD, 5)]`.

**Example 4:** There are no prior refunds, and the amount is 141. Only 140 can be refunded, so the function raises `ValueError`. With `short_fill=True` it returns the same parts as for 140.

## Constraints

The source states no limits. We design for these:

- The history holds up to 100,000 payments and up to 100,000 prior refunds.
- Every amount is an integer from 0 to $10^{12}$. The code does not enforce the upper limit.
- Payment ids are unique within one history.

## Variants

1. **No earlier refunds (source):** The history of refunds is optional. Pass an empty list when there is none.
2. **Short fill (source):** The source tells you to ask what happens when the refund is larger than the total that is left. It can be an error, or the function can allocate what is there. `short_fill=True` chooses the second.
3. **Another ordering rule (source):** The interviewer may change the rule in the middle of the round. Write `allocate_refund_by_key(payments, prior_refunds, refund_amount, order_key)`, in which the payment with the smaller `order_key(payment)` goes first. In Example 2, the oldest payment first gives P1 50 and P2 10. The largest payment first gives P1 50 and P4 10. This function and the one in Variant 4 also take `short_fill=False` as a last argument, and it works as in the base problem.
4. **Another method list (this bank's older version):** Write `allocate_refund_with_priority(payments, prior_refunds, refund_amount, method_priority)`, where the caller passes the order of the methods. With `["PAYPAL", "GIFT", "CREDIT_CARD", "CREDIT"]` and the amount 45, the history above gives P4 40 and P3 5.
5. **History order (ours):** The payments are refunded in the order of the list, and the method and date are ignored. Write `allocate_refund_in_history_order(payments, prior_refunds, refund_amount)`. In Example 2 the result becomes P1 50 and P2 10.
6. **Live ledger (ours):** Payments and refunds arrive over time. Write a class `RefundLedger(method_priority=METHOD_ORDER)` with `add_payment(payment)`, `refund(refund_amount)` and `refundable()`. Each refund follows the base rule on the payments added so far, and `refundable()` returns the amount that is left.

## Follow-ups

The source names the first two as points that the interviewer raises. The others are ours.

1. Why is this the right order for the payments? What changes in your code if I change the rule?
2. What should happen when the refund is larger than what is left?
3. How would you handle many refunds on the same booking?
4. How do you stop a client retry or two parallel requests from refunding twice?
5. What happens when the provider rejects one part of the refund, for example because the card was closed?
6. How would the code change if the business wanted a split in proportion to each payment?
7. How would you handle several currencies?

The source also suggests four tests: one payment covers the whole refund, the refund crosses two methods, a prior refund lowers what is left, and the refund is above the total.

## Assumptions

- **Same method and date:** The payment that comes first in the list goes first. The source only says to ask about this tie.
- **Dates:** A date is a `datetime.date`. Any other type raises `ValueError`, and so does a `datetime`. The list does not have to be sorted by date.
- **Labels after z:** The labels continue with `aa`, `ab` and so on, like the columns of a spreadsheet.
- **Refund larger than the rest:** The function raises `ValueError` and allocates nothing, unless `short_fill` is `True`. A refund equal to the rest is allowed.
- **Amounts:** Amounts are `int` values in one currency. A negative number, a float or a boolean raises `ValueError`.
- **Zero amounts:** A payment of 0 is valid and never appears in the result. A refund of 0 returns an empty list. A prior refund of 0 changes nothing.
- **Prior refunds:** Several can name the same payment, and they add up. They do not have to follow the current order. The refund id is not checked, so a repeated id counts as another refund.
- **Bad prior refunds:** An unknown payment id raises `ValueError`. So does a total above the amount of the payment.
- **Methods:** Method names are compared exactly. In the base problem, Variant 4 and the ledger, a payment with a method outside the list raises `ValueError`, even when the refund would not reach it. A repeated method in `method_priority` also raises `ValueError`. Variants 3 and 5 accept any method name.
- **Duplicate payment ids:** They raise `ValueError`.
- **Inputs:** The functions do not change their inputs. A rejected call on the ledger leaves the ledger unchanged.
