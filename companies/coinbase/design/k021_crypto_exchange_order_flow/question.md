# k021: Place-order flow of a crypto exchange

**Metadata:** kind system-design | topic ML system design | roles untagged, treated as SWE | level untagged | round system design | reported May 2026 | mentions 1 | difficulty untagged

**Source:** a reported Coinbase interview (May 2026). The source gives only a summary of the task. It shows no scale numbers, examples or solution.

## Problem

Design the path that an order takes on a crypto exchange, from the moment a user presses "buy" or "sell". The source names two things that the answer must cover:

- **Failure handling:** Say what happens to the order, and to the user's money, when a step fails, times out or runs twice.
- **Fault tolerance of each component:** Go through the parts one at a time. For each part, say how it survives a crash and what the rest of the system does while it is down.

The guide also advises candidates to practice this prompt and to state clearly where each failure boundary lies. A failure boundary is the line between what is already safe and what must be tried again.

The source has no more detail. We filled in the usual form of the problem, so a full answer also covers these parts:

- The interface covers placing an order, canceling it and reading its status.
- The data model covers balances, holds, orders and fills.
- The order moves through checks, a hold on funds, matching and settlement.
- The user learns the result, even after a lost connection.

## Examples

The source gives no examples. We made the cases below to fix the expected behavior. The fee is 0.5% of the traded value and is paid in dollars. All prices are invented.

**Example 1 (hold, two fills and a refund):** Account A has $40,000 and sends a limit buy for 0.5 BTC at $60,000. The book has 0.2 BTC for sale at $59,900 and 0.3 BTC at $59,950.

| Step | Effect |
|---|---|
| Hold | 0.5 x 60,000 = $30,000, plus a fee of $150. The hold is $30,150, and $9,850 stays available. |
| Fill 1 | 0.2 BTC at $59,900 costs $11,980.00 plus a fee of $59.90 |
| Fill 2 | 0.3 BTC at $59,950 costs $17,985.00 plus a fee of $89.925 |
| End | A owns 0.5 BTC and paid $30,114.825. The unused $35.175 returns, so $9,885.175 is available. |

**Example 2 (cancel after a partial fill):** Account B sends a limit buy for 0.4 BTC at $50,000, and $20,100 is held. A seller fills 0.1 BTC at $50,000, which uses $5,025 with the fee. B then cancels. The order ends as canceled with 0.1 BTC filled, and $15,075 returns to B.

**Example 3 (lost response):** A client sends an order, and the connection drops before the reply. The client sends the same order again with the same client order id. Both calls lead to one order and one hold.

**Example 4 (matching engine crash):** The order is saved and funded, and then the engine leader dies.

| Moment of the crash | Expected result |
|---|---|
| Before the engine log has the order | The order stays pending and is sent again to the new leader |
| After the log has it, before the trade is published | The new leader produces the same trade, once |

## Constraints

The source shows no numeric limits. We use these numbers, and we would confirm them with the interviewer:

- Trading runs all day, every day, so there is no nightly window for repairs.
- There are 400 trading pairs. The busiest pair takes 40% of all traffic.
- Each day has 40 million new orders, 30 million cancels and 20 million trades.
- The peak is 50 times the average, because price moves bring bursts.
- Up to 5 million orders are open at once.
- The client gets a durable answer within 100 ms at p99 inside the region.
- An acknowledged order must survive the loss of any one machine or any one availability zone.

## Variants

The source reports no variants. We prepared these three:

1. **Exchange with its own matching engine (added for practice):** This is the main answer.
2. **Broker boundary (added for practice):** The app holds user balances and sends orders to an outside exchange. The answer shows how an unknown result from the outside is resolved.
3. **Smallest first version (added for practice):** One database and one engine with a standby serve a new exchange. The answer names the number that forces the next step.

## Follow-ups

The source reports no follow-ups. We expect these questions, and all of them were written for this bank:

1. The request times out. How does the client learn whether the order exists?
2. The matching engine is down for one minute. What do users see, and what happens to orders that wait?
3. A cancel and a fill arrive at nearly the same time. Which one wins?
4. One order makes the engine crash every time it is processed. What do you do?
5. The balance database loses its primary. Can a hold disappear?
6. How do you support market orders?
7. The price moves fast, and traffic becomes ten times the planned peak. What do you drop first?
8. How do deposits and withdrawals on a blockchain interact with this flow?
9. How do you prove that no money was created or lost when the exchange never closes?

## Assumptions

- **Matching engine:** It is in scope, because fault tolerance of the flow depends on it. We keep its data structures short.
- **Order types:** The base system has limit orders that stay open until they are canceled. Market orders are a follow-up.
- **Matching rule:** The best price goes first, and the oldest order goes first within a price. A trade happens at the price of the resting order.
- **Funds:** Accounts are funded in advance. There is no margin, and a user cannot sell coins that the account does not hold.
- **Settlement:** A trade changes balances in the exchange's internal ledger. No blockchain transaction happens for a trade.
- **Custody:** Wallets, keys, deposits and withdrawals belong to another system. We define only the boundary with it.
- **Fees:** Both sides pay the same flat rate of 0.5%, which we invented for the examples. The seller's fee comes out of the dollars received.
- **Units:** All amounts are integers in the smallest unit of an asset. No floating-point value touches money.
- **Meaning of the first answer:** It says that the order is saved and funded. It does not say that the order has traded.
- **Region:** There is one primary region with three availability zones. A second region is for disasters.
- **Price display:** Live prices for viewers are a separate question in this bank (k020), so we only feed that system.
