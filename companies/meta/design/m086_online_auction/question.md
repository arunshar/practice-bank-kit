# m086: Online auction with concurrent bids

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng | level not stated | round onsite system design, 45 minutes | reported May 2026 | mentions 4 | reported frequency medium | difficulty medium

**Source:** a reported Meta interview (May 2026)

## Problem

Design the backend of an online auction marketplace. A seller puts an item up for auction with an end time. Many buyers can bid on the same item at the same moment, and everyone who is watching the item should see the new price almost at once. When the auction ends, the system must accept no more bids and must name exactly one winner.

The design must support these actions:

1. A seller lists an item for auction.
2. A user places a bid on a live auction.
3. A user watches an auction and receives price changes in real time.
4. The system ends each auction at the right moment.
5. The system declares the winner.

## Examples

The source gives no examples. The timeline below was written for this bank, and it fixes the expected behavior. The start price is 50.00, the minimum raise is 1.00, and the anti-sniping window is 60 seconds.

| Order | Time | Event | Result | Price | End time |
|---|---|---|---|---|---|
| 1 | 11:58:00 | A bids 50.00 | accepted | 50.00 | 12:00:00 |
| 2 | 11:58:01 | B bids 50.00 | rejected, too low | 50.00 | 12:00:00 |
| 3 | 11:59:30 | B bids 55.00 | accepted, end time moves | 55.00 | 12:00:30 |
| 4 | 12:00:00 | the first close timer fires | ignored, the end time has moved | 55.00 | 12:00:30 |
| 5 | 12:00:30 | the second close timer fires | auction closes | 55.00 | 12:00:30 |
| 6 | 12:00:31 | A bids 60.00 | rejected, auction closed | 55.00 | 12:00:30 |

B wins at 55.00.

## Constraints

- The round lasts 45 minutes.
- The source gives no scale, latency target or storage limit, so you must propose them.
- The interviewer asks for a request-rate estimate. A rough figure is enough, built from the number of auctions, the bidders per auction at peak and the bids per second from each bidder.
- Bids on one auction can arrive at the same time, and the result must still be correct.
- Price updates must reach watchers in real time.
- Each auction must have a clear closing rule and one winner.

## Variants

The source reports no variants.

## Follow-ups

1. Which would you use to push prices to watchers: server-sent events, WebSocket or long polling? Defend the choice.
2. A bid arrives at the same instant that the auction closes. Who decides whether it counts, and how?
3. Add anti-sniping: a bid in the last N seconds moves the end time later. What changes in the closing job?
4. You propose optimistic locking. Show with contention arithmetic that it works at your bid rate.
5. Retries under optimistic locking grow out of control on a very popular item. What is your fallback?
6. A celebrity item draws far more bids than any other. Would you use pessimistic locking on its bid path?
7. How do you keep all bids of one auction in order? Draw the partitioning and state the invariant.

## Assumptions

- **Scale:** The source gives none. This entry assumes 10 million live auctions, a peak of 10,000 bids per second, and a hottest auction with 1,000 bids per second and 1 million watchers.
- **Auction type:** The auction is an open ascending auction, and the winner pays the winning bid. Automatic bidding up to a private maximum is out of scope.
- **Bid order:** The position of a bid in the auction's log partition decides the order. An equal later bid loses.
- **Deadline clock:** The log broker stamps each bid when it appends it, and that stamp decides whether the bid is in time. The clock on the user's device never counts.
- **Minimum raise:** The first bid must reach the start price. Every later bid must beat the current price by at least 1.00. Money is stored as whole cents.
- **Anti-sniping:** N is 60 seconds. An accepted bid inside the window moves the end time to 60 seconds after that bid. The number of extensions has no cap.
- **Bid withdrawal:** Users cannot withdraw a bid, so the price never falls during an auction.
- **Reserve price:** A seller may set a hidden reserve. The auction ends unsold when the top bid is below it.
- **Latency:** A bidder gets a result within 500 ms at p99. Watchers see a new price within 1 second at p99.
- **Consistency:** Bid results and the winner are strongly consistent. Prices shown to watchers may be up to 1 second old.
- **Out of scope:** Search, payment, shipping and fraud models are separate systems. This design sends them events.
