# b108: Real-time auction bidding

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design, 60 minutes | **Reported month:** May 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** medium

**Source:** a reported ByteDance interview (May 2026). This entry uses the full page. The page gives the requirements and the points to clarify. It states no scale, no closing rule and no tie rule, so this bank sets them in the Assumptions section. The page for b076 has the same date, and its one linked report has the same title. The two questions therefore probably come from one onsite, but no page says so.

## Problem

Design the backend of an online auction service. Many people bid on the same item at the same time, and many more people watch the price change. Both the write load and the read load are heavy.

The service has these requirements:

- **Bid intake:** A client places a bid through a REST call.
- **Validation and ordering:** The service checks each bid, keeps the bids of one auction in order, and updates the highest bid.
- **Live updates:** Connected clients receive the highest price and the bid history in real time. The source gives a rule for the channel. Server-Sent Events (SSE) are enough for normal updates, and WebSocket can be kept for the end of a very busy auction, for example the last 30 seconds.
- **Durable records:** The service stores every bid durably. It also stores the state machine of each auction, which means every state that the auction passes through. A record of only the final sale is not enough.
- **Hot auctions:** Many users bid at the same time on the same `auction_id`, and the service must handle that.

Your design should cover the API, the data model, the path of a bid from the client to the stored decision, and the path of a price change back to the watchers. It should also explain how the service scales and what happens when a part fails.

The source expects you to settle three points early:

1. How does the service reject a stale bid, which is a bid that was made against an old price or that arrives too late?
2. How does it handle a client that sends the same bid again?
3. How does it close an auction exactly once?

## Examples

The source gives no examples. These four cases were written for this bank, and they use the rules in the Assumptions section.

| Case | Events | Expected result |
|---|---|---|
| Order and ties | The starting price is 100 and the increment is 5. The service orders three bids as A 105, B 105, C 110. | A is accepted. B is rejected, because the minimum is now 110. C is accepted, and the price is 110. |
| Retry | A phone sends a bid of 120 and loses its connection before the answer arrives. It sends the same bid again with the same idempotency key. | The history holds one bid of 120. The second call returns the decision of the first call. |
| Late bid | An auction ends at 12:00:00. A bid is accepted at 11:59:50, so the end moves to 12:00:05. Another bid arrives at 12:00:05. | The last bid is rejected, because a bid must arrive before the end time. The bidder from 11:59:50 wins. |
| Reconnect | A watcher has seen version 41 and then loses the network. The auction reaches version 47 before the watcher returns. | The watcher gets the state at version 47 and then newer changes. The price on the screen never goes backward. |

## Constraints

- The source gives no traffic numbers. It says only that reads and writes are both heavy.
- Bids arrive over REST. Updates leave over SSE, and WebSocket is an option for the final window of a busy auction.
- All bids and all state changes of an auction must be durable.
- State your own scale aloud, and ask the interviewer to agree. The Assumptions section holds the numbers that `answer.md` uses.

## Variants

The source reports no variants. These three were written for this bank as practice.

1. **Live-stream auction:** A host sells items one after another during a stream. Each auction lasts under a minute, and one stream can have a million watchers.
2. **Long marketplace auction:** Each auction runs for several days, and most bids arrive in the last minutes.
3. **Automatic bidding:** A bidder enters a private maximum, and the service raises the bid for them only as far as needed.

## Follow-ups

The source reports no exact follow-up from the interviewer. Numbers 2, 7, 12, 13 and 14 come from its notes and its preparation list. The others were written for this bank as likely probes.

1. Two people send the same amount in the same millisecond. Who wins, and can you prove it later?
2. One auction receives 5,000 bids per second. What becomes the bottleneck? Would you use dedicated workers or finer queues, and can you split that auction?
3. The service that decides bids crashes halfway through a batch. Can a bid be lost or counted twice?
4. Redis fails over and loses its last second of writes. What do bidders and watchers see?
5. A million people watch one auction. How do you push updates without sending billions of messages?
6. The message log is unavailable for 20 seconds, and an auction was due to end in that window. What should happen?
7. Would you choose SSE or WebSocket, and when would you switch between them during an auction?
8. How would you add automatic bidding up to a private maximum?
9. The winner does not pay. What happens next?
10. An administrator removes a fraudulent leading bid. Which parts of the design does this break?
11. Could you build this with one SQL database and no message log? At what load would you change?
12. How do you reject a stale bid, and how do you treat a repeated request from the same client?
13. How do you make sure that an auction closes exactly once?
14. What would change if bids also went over WebSocket?

## Assumptions

| Open point | Choice |
|---|---|
| Auction type | It is an open ascending auction. The highest accepted bid wins, and the winner pays that amount. |
| Minimum bid | The first bid must be at least the starting price. Each later bid must be at least the current price plus a fixed increment. |
| Equal bids | The bid that the service ordered first wins. A later equal bid is below the new minimum, so it is rejected. |
| Raising your own bid | The current leader cannot bid again until another person takes the lead. |
| Which time counts | It is the time when the ordered log stores the bid. The client's clock is never used. |
| Closing rule | A bid must arrive strictly before the end time. A bid accepted in the last 15 seconds moves the end to 15 seconds after that bid. |
| Limit on extensions | These extensions can add at most 10 minutes in total. |
| Reserve price | A seller can set a hidden reserve. If the final price is below it, the item is unsold. |
| Withdrawn bids | Bidders cannot withdraw. Only an administrator can void a bid. |
| What the history holds | It holds every bid, both accepted and rejected. A bid that is below a price already announced can be refused at the entrance. It is still stored durably, but it gets no place in the order of decided bids. |
| What a live update holds | It holds the current price, the end time, the status and the 5 newest accepted bids. A client can read the full history with a separate call. |
| Auction states | `SCHEDULED`, `OPEN`, `SOLD`, `UNSOLD` and `CANCELLED`. Payment has its own state in another service. |
| Busy final window | It is the last 30 seconds of an auction that has more than 10,000 watchers or more than 20 price changes per second. |
| Money | Amounts are integers in the smallest currency unit, and each auction has one currency. |
| Who can bid | A bidder registers for an auction and passes payment and risk checks before the first bid. |
| Volume | There are 2 million auctions per day, and each one lasts 10 minutes on average. |
| Bids | An auction gets 100 bids on average. The peak rate is 10 times the daily average. |
| Active auctions at peak | About 70,000 auctions run at once, which is 5 times the average. |
| Watchers | An auction has 100 watchers on average. The hottest one has 1 million watchers and 5,000 bids per second. |
| Latency targets | The 99th percentile (p99) is 300 ms for a bid decision and 1 second for a watcher to see a new price. |
| Durability | The service never loses a bid after it reports a decision, even if one availability zone fails. |
| Availability target | It is 99.95% for bidding. |
| Regions | Each auction has one home region. |
| Out of scope | The design leaves out video streaming, chat, search, shipping and the payment provider. |
