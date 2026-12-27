# u075: Stock trading system

**Metadata:** kind system-design | topic heaps, top-k, intervals and sweep line | roles SWE (full time) | level not stated | round onsite system design | reported May 2026 | mentions 1 | difficulty untagged

**Source:** a reported Uber interview (May 2026). The page lists the parts to cover, but it gives no scale numbers, examples or solution.

## Problem

Design the backend and the main interfaces of a system that lets people trade stocks. The report asks the candidate to cover these parts:

- **Scope:** Agree on the features first. The candidates are placing an order, canceling it, reading its status, matching buyers with sellers, publishing market data and trades, and keeping accounts and positions.
- **Interfaces:** Define the main HTTP or gRPC calls with their request and response fields. The report names four calls: place an order, cancel an order, get an order and get positions.
- **Data model:** Give the key fields and indexes for orders, trades (also called fills), accounts and positions.
- **Order path:** Follow one order from submission to execution. Cover idempotency, retries, partial fills, cancellation and races.
- **Correctness:** Show why the system never debits an account twice, never applies a fill twice and never loses an order.
- **Growth:** Explain how the work is split by symbol, by user or by both, and how more machines add capacity.
- **Performance:** Take a peak request rate, a latency target and an order book size, and design for them.

The trend guide lists the same question as a stock trading or exchange system, with the keywords order book and matching. Matching therefore belongs in the answer.

## Examples

The source gives no examples. We made the three cases below to fix the expected behavior. Fees are zero in all of them.

**Example 1 (partial fills and price improvement):** Two sell orders rest in the book. S1 offers 40 shares at $10.00, and S2 offers 100 shares at $10.02. Account A has $2,000.00 and sends a limit buy for 100 shares at $10.05.

| Step | Effect |
|---|---|
| Reserve | 100 x 10.05 = $1,005.00 is held, so $995.00 stays available |
| Fill 1 | 40 shares at $10.00 cost $400.00 |
| Fill 2 | 60 shares at $10.02 cost $601.20 |
| End | A owns 100 shares, paid $1,001.20 and has $998.80 available. The unused $3.80 is released. S2 has 40 shares left. |

**Example 2 (cancel after a partial fill):** Account B sends a limit buy for 100 shares at $10.00, and $1,000.00 is held. A seller fills 30 shares at $10.00. B then cancels. The order ends as canceled with 30 shares filled, and $700.00 is released. If a fill for the other 70 shares is sequenced before the cancel, the order ends as filled and the cancel is refused.

**Example 3 (retry):** A client sends an order, loses the connection and sends the same order again with the same client order id. Both calls return the same order id, and cash is held once.

## Constraints

The source says that a peak request rate, a latency target and a book size are given, but it does not show the values. We use these numbers:

- There are 10 million accounts, 1 million concurrent viewers and 10,000 symbols.
- Each trading day has 60 million new orders, 40 million cancels and 30 million trades, over 6.5 hours.
- The peak is 25 times the average, because activity bunches at the open.
- The hottest symbol takes 10% of all traffic, and up to 10 million orders are open at once.
- The client gets a durable acknowledgment within 50 ms at p99 inside the region. The matching step takes under 1 ms at p99 after its command is committed.
- An acknowledged order must survive the loss of any one machine or availability zone.

## Variants

1. **Exchange (trend guide wording):** The system owns the order book and matches orders. Our main answer includes this part.
2. **Broker only (ours):** The system keeps accounts and positions, and it routes orders to outside exchanges. The answer shows what changes.
3. **One million orders at once (ours):** Reports of other Uber design rounds say that a requirement like this can appear in the middle. We work it through for this system.

## Follow-ups

1. When do you need strong consistency, and where is eventual consistency enough? (source)
2. Which steps are synchronous, and which are asynchronous? (source)
3. Would you match on a single node or on several nodes? (source)
4. What happens when a cancel and a fill race? (ours, from the report's list of race conditions)
5. One symbol suddenly takes most of the traffic. What do you do? (ours)
6. The matching leader dies in the middle of a trade. What does each user see? (ours)
7. How do you support market orders? (ours)
8. How do you prove at the end of the day that no money was created or lost? (ours)

## Assumptions

- **Exchange or broker:** The system does both. It holds customer accounts, and it runs its own matching engine. The report lists matching, accounts and positions together, so this choice covers all of them.
- **Order types:** The base system has limit orders that last for the day. Market orders and immediate-or-cancel orders are a follow-up.
- **Matching rule:** The best price goes first, and the oldest order goes first within a price. A trade happens at the resting order's price.
- **Funds:** Buyers pay in full from cash, and sellers must own the shares. There is no margin and no short selling.
- **Units:** Quantities are whole shares. Prices and cash are integers in units of $0.0001, so no floating-point value touches money.
- **Currency and region:** The system uses one currency and one primary region with three availability zones. A second region is for disasters.
- **Acknowledgment:** The first response means that the order is durable and funded. It does not mean that the order has traded.
- **Out of scope:** We leave out tax lots, corporate actions, opening auctions, identity checks and bank transfers. We name them to the interviewer and move on.
