# q039: Wallet for virtual currency

**Metadata:** kind system-design | topic ML system design | roles SWE and Infra Eng | level untagged | round system design, stage and length untagged | reported month untagged | mentions 1 (single report, no linked discussions) | difficulty untagged, and this bank treats it as hard

**Source:** a reported Roblox interview (month untagged). The report is a short summary only. The Problem section restates it, and the Assumptions section marks everything that this bank adds.

## Problem

Design the wallet that holds a user's virtual currency (Robux) on a large game platform. The report names five parts that the design must cover:

1. **Balances:** The wallet knows how much currency each user has.
2. **Ledger entries:** The wallet keeps a record of every change to a balance.
3. **Transfers that are safe to retry:** Currency moves from one account to another. A repeated request must not move it twice.
4. **Reconciliation:** The system checks its records and finds any amount that does not match.
5. **Fraud controls:** The system limits and catches abuse.

The report also carries four topic tags: payment, transactions, idempotency and database. Expect the discussion to go deep on those subjects.

## Examples

The report gives no example data. This bank wrote the trace below for practice. It assumes a 30% platform fee on item sales, and that fee is only an example.

**Starting balances:** A = 500, B = 20, creator C = 0, platform fees = 0.

| Step | Request | Result | A | B | C | Fees |
|---|---|---|---|---|---|---|
| 1 | A sends 100 to B with key `k1` | completed | 400 | 120 | 0 | 0 |
| 2 | The client times out and repeats step 1 with key `k1` | the same transfer is returned | 400 | 120 | 0 | 0 |
| 3 | A sends 200 to B with key `k1` | rejected, because the key belongs to a different request | 400 | 120 | 0 | 0 |
| 4 | A buys an item from C for 250 with key `k2` | completed | 150 | 120 | 175 | 75 |
| 5 | A sends 200 to B with key `k3` | declined for insufficient funds | 150 | 120 | 175 | 75 |
| 6 | The payment provider reports a top-up of 1,000 for A, and it sends the report twice | credited once | 1,150 | 120 | 175 | 75 |

**Check on the total:** The wallet starts with 520 in circulation and issues 1,000 more. The final sum is 1,150 + 120 + 175 + 75 = 1,520, which matches.

## Constraints

- **From the report:** It gives no traffic numbers, latency targets, currencies or cash-out rules. Ask for them.
- **Implied by the parts above:** A user can never spend more than the available balance, and a retry can never apply twice.
- **Platform context:** General guidance on Roblox design rounds asks for designs that handle millions of concurrent players, very hot experiences and latency between regions.
- **Time:** This report has no length. Other system design rounds in this bank take 60 minutes, so plan for 60.

## Variants

The report holds one form of the question and no variants. These two neighbors in the bank share parts with it:

1. **Scheduled transfer (q031):** The user picks a future time for a transfer. That question goes deep on durable scheduling, and it can sit on top of this wallet.
2. **Online fraud detection (q040):** Another listed design question asks for a pipeline that scores user actions in near real time. This question needs only the wallet side of fraud.

## Follow-ups

The report lists no follow-ups. These are likely probes that this bank wrote from the five parts and the tags:

1. The client times out after a transfer. How does it learn the result, and what does a retry do?
2. Two devices spend the same balance at the same moment. What stops an overdraft?
3. The sender and the receiver live on different database shards. How do you keep the transfer correct if a process dies halfway?
4. A popular creator sells a limited item, and 5,000 purchases per second all credit one account. What breaks first?
5. Why keep a stored balance if the ledger can compute it?
6. Reconciliation finds a mismatch. What do you do in the first ten minutes, and how do you fix the record?
7. A card payment is charged back after the user has spent the currency. What happens to the wallet?
8. The fraud service is down. Do you let transfers through?
9. A region fails. Can a balance move back in time?
10. How do you add scheduled transfers, a second currency or a cash-out?
11. How do you refund a purchase?
12. How do you test this system?

## Assumptions

1. **Scale:** The platform has 100 million daily users and 50 million completed money movements per day. These are planning numbers from this bank.
2. **Peak:** Peak writes are 10 times the average, because releases and sales happen at set times.
3. **Currency:** There is one virtual currency, stored as a whole number with no fractions. The tables carry a currency code so that a second one can be added.
4. **Movements in scope:** The wallet supports top-ups, item purchases, transfers between users, refunds and holds. Cash-out is designed at the interface level only.
5. **Transfers between users:** The prompt asks for transfers, so the design allows them. Product rules may limit who can send, and the policy check owns those rules.
6. **Real money:** An outside payment provider charges cards. This wallet starts when the provider confirms the payment.
7. **Fee:** The platform takes 30% of an item sale as an example. The fee is rounded down, and the seller receives the rest.
8. **Overdraft:** Available balance never goes below zero. A chargeback on spent currency creates a separate debt record.
9. **Freshness:** The sender sees the debit at once. The receiver sees the credit within 5 seconds at p99.
10. **Seller earnings:** Sale earnings wait in a pending balance for a set number of days before they can be spent. This gives fraud checks time to work.
11. **Accounts:** A user has at most one wallet, and one user's accounts all live on one shard.
12. **Latency:** A transfer request takes under 200 ms at p99 inside its home region, and a balance read takes under 50 ms.
13. **Out of scope:** Card processing, tax, the item catalog and the fraud model itself are named and not designed.
