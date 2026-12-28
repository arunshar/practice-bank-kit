# j003: Invoice and payment reconciliation

**Metadata:** coding | topic arrays, hashing and prefix sums | roles: SWE | level: untagged, with one intern screen | round: phone screen, tech screen and onsite integration, 60 minutes (the integration version runs 60 to 75) | reported month: Nov 2026 | mentions: 15 | difficulty: medium

**Source:** a reported Stripe interview (Nov 2026). The source gave the rules and the signature in detail, but it gave only one numeric example.

## Problem

A bank payment has arrived, and you hold a list of open invoices. Decide which invoice the payment settles, and return one sentence that reports the decision.

Implement this function:

```python
def reconcile_payment(payment: str, invoices: list[str], forgiveness: int = 0) -> str
```

**Input format:**

- `payment` is `"payment-id, amount, memo"`. The memo is free text, and it may contain commas of its own.
- Each invoice is `"invoice-id, due-date, amount"`.
- Every amount is a whole number of cents. Every due date is written `YYYY-MM-DD`.

**Finding the reference:** The memo may name an invoice. Look for the marker `paying for:` or `paying off:` in any mix of upper and lower case. Everything after the marker, with outer spaces removed, is the invoice ID. The ID keeps the letter case that the payer typed.

The problem arrives in three parts, and each part must keep the earlier parts working.

- **Part 1:** Match the payment to the invoice whose ID equals the reference in the memo.
- **Part 2:** When no ID matches, match an invoice whose amount equals the payment amount. When several have that amount, take the one with the earliest due date.
- **Part 3:** Banks take fees and amounts get rounded, so add the tolerance `forgiveness`. When the first two rules find nothing and `forgiveness > 0`, accept an invoice whose amount lies in `[payment_amount - forgiveness, payment_amount + forgiveness]`. Both ends count.

**Priority:**

1. An ID match wins, even when the amount is wrong.
2. An exact amount match comes second. It beats a tolerance match even when the tolerance match has an older due date.
3. A tolerance match comes last.

Inside every level, the earliest due date wins.

**Output format:**

- For a match, return `Payment {payment-id} paid {amount} for invoice {invoice-id} due on {date}`, where the amount is the payment amount.
- For no match, return `Payment {payment-id} could not be matched to any invoice`.

A short or malformed payment string must not make the function raise an error.

## Examples

The source gives only the situation in Example 1: 100 is owed, a fee of 2 is taken, and 98 arrives. The IDs and dates in Example 1, and all of the other examples, are mine.

| # | payment | invoices | forgiveness | result |
|---|---|---|---|---|
| 1 | `pay1, 98, March fee` | `inv1, 2026-03-01, 100` | 2 | `Payment pay1 paid 98 for invoice inv1 due on 2026-03-01` |
| 2 | `pay1, 98, March fee` | `inv1, 2026-03-01, 100` | 0 | `Payment pay1 could not be matched to any invoice` |
| 3 | `pay2, 500, Hosting, June, Paying For: INV-b` | `inv-b, 2026-01-01, 500` and `INV-b, 2026-06-01, 900` | 0 | `Payment pay2 paid 500 for invoice INV-b due on 2026-06-01` |
| 4 | `pay3, 700, thanks` | `a, 2026-05-01, 700` and `b, 2026-02-01, 700` | 0 | `Payment pay3 paid 700 for invoice b due on 2026-02-01` |
| 5 | `pay4, 1000, thanks` | `old, 2025-01-01, 995` and `new, 2026-12-01, 1000` | 5 | `Payment pay4 paid 1000 for invoice new due on 2026-12-01` |
| 6 | `pay5` | `a, 2026-05-01, 700` | 10 | `Payment pay5 could not be matched to any invoice` |

Example 3 shows three rules at once. The memo has commas, the marker has mixed case, and the ID match beats an invoice with the right amount.

## Constraints

- The source states no size limits. Assume up to $10^5$ invoices for one payment.
- Amounts are integers in cents, so no floating-point money is needed.
- `forgiveness` is an integer that is zero or more.
- Use the Python standard library only.

## Variants

The source names each variant below in a sentence or two. The exact signatures and formats are mine.

**Variant 1, Part 1 alone:** `reconcile_by_reference(payment, invoices) -> str` applies only the ID rule and returns the same two sentences.

**Variant 2, same currency preferred:** Some reports replace the tolerance rule with a currency rule. Implement `reconcile_with_currency(payment, invoices, forgiveness=0, require_same_currency=False) -> str`.

- A payment is now `"payment-id, amount, currency, memo"`, and an invoice is `"invoice-id, due-date, amount, currency"`.
- The three priority levels stay the same. Inside one level, an invoice in the payment's currency beats an invoice in another currency, and the due date decides after that.
- When `require_same_currency` is true, the two amount levels ignore invoices in another currency. An ID match still wins in any currency.

**Variant 3, one payment over several unpaid invoices:** Implement `distribute_payment(payment, invoices) -> tuple[list[tuple[str, int]], int]`, with the base formats.

- Pay the invoice named in the memo first, and then pay the others from the earliest due date to the latest.
- Pay each invoice in full while money remains. The last one may be paid in part.
- Return the list of `(invoice-id, cents applied)` in the order paid, and the cents left over.

**Variant 4, integration round (onsite, 60 to 75 minutes):** The same matching now runs through HTTP calls. The source says that you send an `Authorization` header and POST the content of the invoice file in the request body. In Part 4, which several reports mention, you create a unique idempotency or reconciliation ID and pass it through the later calls. The source gives no addresses or reply shapes, so this practice contract is mine:

- `make_run_id(payment, invoice_text, forgiveness=0) -> str` returns 32 lowercase hexadecimal characters. The same inputs give the same ID, and different inputs are expected to give different IDs.
- `build_post(url, token, body, content_type, run_id, step) -> urllib.request.Request` builds a POST. It sets `Authorization: Bearer {token}`, `Content-Type`, `Reconciliation-Id: {run_id}` and `Idempotency-Key: {run_id}:{step}`. An empty token raises `ValueError`.
- `reconcile_over_http(base_url, token, payment, invoice_text, send, forgiveness=0, max_attempts=3) -> str` runs the flow. `send` takes a request and returns `(status, body_bytes)`.
  1. POST the invoice text to `{base_url}/invoices` as `text/csv`, with step `upload`. The reply is `{"invoices": ["invoice-id, due-date, amount", ...]}`.
  2. Match the payment against the returned rows.
  3. POST `{"reconciliation_id": ..., "payment": ..., "result": ...}` to `{base_url}/reconciliations` as `application/json`, with step `result`. Return the result sentence.
  4. Send a call again after a status of 500 or more, or after an `OSError`, up to `max_attempts` tries in total. Raise `RuntimeError` when the tries run out, or at once for any other status outside 200 to 299.

## Follow-ups

These come from the source, in my words:

1. Can you call the function on a few sample inputs to show that it works?
2. Do the first use cases still pass now that you have added the new rule?
3. Which other edge cases can you find?
4. What happens when an exact match exists while forgiveness is on, and how do you rank the two?

These are mine:

5. How would you serve many payments against the same large invoice list?
6. Some invoice files carry the due date as epoch seconds. What changes?
7. Why does the integration round need an idempotency ID, and how should it be made?

## Assumptions

The source raises the first four points as questions to ask. The answers are my choices, except where the source settles them.

- **Amount on an ID match:** The amount need not agree. The source says that the ID wins even with a wrong amount.
- **Full ties:** When two invoices tie on level and due date, the one that comes first in the input list wins. The same rule covers two rows with the same ID and date.
- **Zero and negative amounts:** Zero is an ordinary amount. A negative amount is malformed. An amount must use the ten ASCII digits only, with no sign and no thousands separator. An amount of more than 4,300 digits, counting leading zeros, is also malformed, because that is Python's default limit for converting text to an integer.
- **Date format:** A due date must be a real calendar date written `YYYY-MM-DD`. Any other date makes the row malformed.
- **Malformed payment:** The payment is split on `", "` (a comma and one space). The text before the first separator is the payment ID, even when it is empty. A missing or invalid amount gives the "could not be matched" sentence, even when the memo names a real invoice, because the success sentence needs an amount.
- **Missing memo:** `"pay1, 500"` is valid. It has no reference, so the amount rules apply.
- **Malformed invoice:** A row is skipped when it has the wrong number of fields, an empty ID, a bad date or a bad amount.
- **Reference to an unknown invoice:** The function goes on to the amount rules.
- **Text after the ID:** The reference is all of the text after the first marker. `paying for: inv1, thanks` refers to an invoice called `inv1, thanks`, so it does not name `inv1`.
- **Marker spelling:** The marker has one space between its two words and no space before the colon.
- **Letter case:** Invoice IDs are compared with exact case. Currency codes are compared without regard to case.
- **Tolerance boundary:** A difference equal to `forgiveness` qualifies. The earliest due date wins among tolerance matches, even when another amount is closer.
- **Negative forgiveness:** It raises `ValueError`.
- **One payment at a time:** The function keeps no state, so it does not mark an invoice as paid.
- **Distribution:** An invoice of zero cents is left out, because nothing can be applied to it. A malformed payment returns `([], 0)`.
