# j051: Design a ledger service with transaction recording and merchant balance

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged (the guides place design rounds at senior and above) | round phone screen and onsite system design, 60 minutes | reported Aug 2026 (last asked 2026-08-29) | difficulty hard | mentions 5 related discussions, and a count of 3 in the Q4 2026 trend report | frequency medium

**Source:** a reported Stripe interview (Aug 2026).

## Problem

Design the ledger of a payments platform. One API writes financial events for a merchant, and another API reads that merchant's balance.

1. **Record a transaction:** `record_transaction(merchant_id, amount, currency, txn_id, ...)` adds one financial event. An event is never edited after it is recorded.
2. **Read a balance:** `merchant_balance(merchant_id, currency, as_of=...)` returns the balance now. When the caller gives `as_of`, it returns the balance at that past time.
3. **Stay correct:** A balance read includes every write that the service has acknowledged. One `txn_id` is never recorded twice.

The interviewer usually fixes the API signatures before any architecture. One reported form looks like this:

```java
void recordTransaction(String merchantId, Transaction transaction)
//   Transaction(String txnId, long amountCents, String type, Instant occurredAt)
//   type: "payment_received", "payout", "refund", and others

Balance getBalance(String merchantId)
//   Balance { long available; long pending; }
```

- **Available:** This money has settled, and the merchant can withdraw it.
- **Pending:** This money is recorded, but it has not cleared yet.

Your answer should defend four decisions:

- It should say how money and prices are represented in the API and in storage. One report says that this topic took about half of the round.
- It should say how `txn_id` makes a repeated write safe.
- It should say how a balance is computed: a scan of all events, a snapshot plus the newer events, or a stored running result.
- It should say how data is split by `merchant_id`, and what happens when money moves between two merchants.

Expect an interviewer who challenges each modeling choice several times before moving on. Reports also mention questions on double-entry bookkeeping, refunds and disputes.

## Examples

The first row comes from the source. The other rows were written for this bank, and they continue from the row above. Amounts are in USD cents.

| Step | Event | Available | Pending |
|---|---|---|---|
| 1 | A payment of 5000 is recorded, and it has already settled. | 5000 | 0 |
| 2 | A payment of 2000 is recorded, and it clears in two days. | 5000 | 2000 |
| 3 | The merchant refunds 500 of the second payment. | 5000 | 1500 |
| 4 | The second payment clears. | 6500 | 0 |
| 5 | A payout of 6000 is recorded. | 500 | 0 |
| 6 | The payout request arrives again with the same `txn_id`. | 500 | 0 |
| 7 | A customer disputes the first payment of 5000. | -4500 | 0 |
| 8 | The merchant wins the dispute. | 500 | 0 |

A query with `as_of` set between steps 3 and 4 must still return `{ available: 5000, pending: 1500 }` after step 8.

## Constraints

- **Write load:** The merchant fleet produces thousands of transactions per second (TPS), and a large platform records millions of transactions per day.
- **Read load:** Balance reads are more frequent than writes.
- **Money type:** Amounts are integers in the minor unit of the currency. Floats are not allowed.
- **Currency:** Each currency has its own balance.
- **Consistency:** An acknowledged write is visible to the next balance read.
- **Time:** The round lasts 60 minutes. Reports say that the design is often written in a shared document.

## Variants

1. **Requirement-list form:** The balance query takes a currency and an optional past time.
2. **Fixed-signature form:** `getBalance` takes only the merchant ID and returns `available` and `pending`. `recordTransaction` takes a transaction object with a type and an event time, and it returns nothing.

## Follow-ups

1. **Double entry:** Each money movement posts a debit and a credit. Does the API enforce this, or does a layer above the raw events do it?
2. **Idempotency:** Which unique key makes a repeated transaction count once, and when is that key saved?
3. **Request keys:** How would an `Idempotency-Key` header work on every call that changes data? What happens when the same key arrives with a different body, and how should clients retry?
4. **History:** What was the balance at time T?
5. **Snapshots:** If you take a snapshot every N events and replay the rest, which N do you choose? Defend it with numbers, for example N = 10,000.
6. **Concurrency:** Two transactions reach the same merchant at once. How do you avoid a lost update or a double count?
7. **Hot merchant:** One merchant receives far more writes than the others. What do you change?
8. **Partitioning:** How do you shard as data grows, and what does a query across merchants cost?
9. **Transfers:** How does money move between two merchants on different shards?
10. **Reconciliation:** How do you compare the ledger with bank settlement files and report a difference?
11. **Audit trail:** How do you keep records append-only and retain them for legal and compliance rules?
12. **Failures:** What happens when the system fails in the middle of a transaction? How do you undo a recorded event?
13. **Live migration:** How do you change the storage layout without downtime?
14. **Money edge cases:** How do addition, partial refunds, fees and rounding work for a `{amount_in_minor_units, currency}` type?

## Assumptions

1. **Balance signature:** The service supports both forms. A call without a currency returns one `{available, pending}` pair per currency, and a call without `as_of` returns the current balance.
2. **Pending to available:** The source gives no rule. A transaction carries an optional `available_on` date. Without that date the money is already settled, and it goes straight to `available`. This choice matches the source example.
3. **Release:** Pending money becomes available through its own ledger transaction, and not through a silent change over time.
4. **Double entry:** The public API takes one business event. The ledger service turns it into balanced entries, and the storage layer rejects entries that do not balance.
5. **Amount sign:** The caller always sends a positive amount. The type decides the direction.
6. **Scope of `txn_id`:** It is unique per merchant and is kept for as long as the ledger is kept.
7. **Repeated `txn_id`:** The same body returns the first result. A different body returns an error.
8. **Meaning of `as_of`:** It uses the time when the ledger recorded the event. A separate report uses the time when the event occurred.
9. **Negative balance:** Refunds and disputes may push `available` below zero. A payout may not.
10. **Load:** The plan uses 50 million transactions per day, a peak of 5,000 TPS, and five balance reads per write. The source gives only ranges.
11. **Region:** Each merchant has one home region for writes.
12. **Out of scope:** Card authorization, fraud checks, merchant onboarding and tax are named and not designed. The ledger records money movements, and other services talk to banks.
