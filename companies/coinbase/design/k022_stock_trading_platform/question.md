# k022: Platform to buy and sell stocks

**Metadata:** kind system-design | topic ML system design | roles untagged, treated as SWE | level untagged | round system design | reported May 2026 | mentions 1 | difficulty untagged

**Source:** a reported Coinbase interview (May 2026). The source is one row in a trend guide. It gives the topic and says that the system is full-stack, and it gives nothing else. Parts of this entry are adapted from the answered stock trading question in the Uber bank (u075).

## Problem

Design a full-stack platform on which people buy and sell stocks.

The report stops there. "Full-stack" means that the answer must run from the screen that the user touches to the stored record of the trade. We read the task as these parts:

- **Client:** A user finds a stock, watches its price, fills in an order ticket, and sees the order change state.
- **Orders:** A user places a buy or a sell order, cancels it, and reads its status.
- **Portfolio:** A user sees cash, positions and order history.
- **Execution:** The platform gets each order executed and records each fill once.
- **Correctness:** The platform never spends the same cash twice, never sells the same share twice, and never loses an accepted order.

Agree on the brokerage boundary before you draw anything. The platform can send orders to outside venues, or it can match buyers with sellers itself. The two choices lead to different designs.

## Examples

The source gives no examples. We made the four cases below to fix the expected behavior. Fees are zero in all of them.

**Example 1 (market buy with a price cap):** Account A has $600.00. The best offer is $50.00. A sends a market buy for 10 shares, and the platform caps the price 5% above the offer, at $52.50.

| Step | Effect |
|---|---|
| Reserve | 10 x 52.50 = $525.00 is held, so $75.00 stays available |
| Fill 1 | 4 shares at $50.00 cost $200.00, and $10.00 of the hold is released |
| Fill 2 | 6 shares at $50.10 cost $300.60, and $14.40 of the hold is released |
| End | A owns 10 shares, paid $500.60 and has $99.40 available |

**Example 2 (cancel races with a fill):** Account B sends a limit sell for 100 shares, and 100 shares are held. B taps cancel. Before the cancel arrives, the venue fills 30 shares. The order ends as canceled with 30 shares sold, and the hold on the other 70 shares is released.

**Example 3 (lost response):** A user taps "Buy" and the phone loses its connection. The app sends the same order again with the same client order id. Both calls return the same order, and cash is held once.

**Example 4 (silent venue):** The platform sends an order to a venue and gets no reply. The order shows as pending and the hold stays. The platform asks the venue about that order id before it sends anything again.

## Constraints

The source shows no numeric limits. We propose these numbers and would confirm them with the interviewer:

- There are 10 million accounts, 2 million daily users and 1 million users online at the peak.
- There are 10,000 listed symbols.
- Each trading day has 10 million new orders, 3 million cancel requests and 12 million fills, over 6.5 hours.
- The peak is 25 times the average, because activity bunches at the open.
- The user gets a durable answer to "place order" within 200 ms at p99, measured inside the region.
- Prices on the screen refresh about once per second.
- An accepted order survives the loss of any one machine or availability zone.

## Variants

The source reports no variants. These were written for this bank:

1. **Broker that routes orders:** The platform keeps accounts and sends orders to outside venues. This is our main answer.
2. **Exchange that matches orders:** The platform also owns the order book. The answer shows what changes.
3. **Frontend emphasis:** The interviewer spends most of the round on the client. The answer has a client deep dive for this case.
4. **Crypto in place of stocks:** The market never closes, and assets settle on a blockchain. The answer lists the differences.

## Follow-ups

The source reports no follow-ups. These were written for this bank, and each one has an answer in `answer.md`:

1. What happens when a cancel and a fill race?
2. A venue stops answering in the middle of an order. What does the user see, and what do you do?
3. What happens at 9:30 when all the overnight orders go out?
4. How do you support stop orders?
5. How do you support fractional shares?
6. What changes if you match orders yourself?
7. What changes for crypto?
8. One stock suddenly takes most of the attention. Which part suffers first?
9. How would you A/B test a new order ticket?
10. How do you prove each day that no cash or shares were created or lost?

## Assumptions

- **Broker or exchange:** The platform is a broker. It routes orders to outside venues and clears through a clearing firm. The prompt says that users buy and sell, and it does not mention an order book.
- **Clients:** We design one web app and assume that mobile apps use the same API.
- **Depth of the frontend:** We cover the main screens, the client state, the order ticket and live updates. We skip visual design.
- **Order types:** The base system has market and limit orders that last for the day. Stop orders and fractional shares are follow-ups.
- **Market orders:** Every market order carries a price cap for a buy or a price floor for a sell. The cap stays fixed after the order is accepted, so the hold always covers the cost.
- **Funds:** Buyers pay in full from settled cash, and sellers must own the shares. There is no margin and no short selling.
- **Settlement:** Trades settle one business day after the trade date. Money from a sale shows as unsettled until then, and version one does not let the user spend or withdraw it.
- **Units:** Quantities are whole shares. Prices and cash are integers in units of $0.0001, and the API sends them as decimal strings.
- **Acknowledgment:** The first response means that the order is saved and funded. It does not mean that the order has traded.
- **Region:** The system uses one currency and one primary region with three availability zones. A second region is for disasters.
- **Out of scope:** We name identity checks, bank transfers, tax lots and corporate actions to the interviewer, and we treat them as separate services.
