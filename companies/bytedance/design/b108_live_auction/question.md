# b108: Real-time auction bidding

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** a 60-minute slot, stage not stated | **Reported month:** not stated | **Mentions:** 1 (a single report) | **Difficulty:** not stated

**Source:** a reported ByteDance interview (month not shown). The source gives only a short summary of the task. It states no scale, no closing rule and no tie rule, so this bank sets them in the Assumptions section.

## Problem

Design the backend of an online auction service. Many people bid on the same item at the same time, and many more people watch the price change. Both the write load and the read load are heavy.

The service has these requirements:

- **Bid intake:** A client places a bid through a REST call.
- **Ordering:** The service handles the bids of an auction in a definite order, so that everyone can agree on who bid first.
- **History:** Every bid is stored durably, and the history can be read later.
- **Current price:** The service always knows the current price of each auction and can return it quickly.
- **Live updates:** The service pushes price changes to connected clients. You can choose Server-Sent Events (SSE) or WebSocket.

Your design should cover the API, the data model, the path of a bid from the client to the stored decision, and the path of a price change back to the watchers. It should also explain how an auction closes, how the service scales, and what happens when a part fails.

The source tags the question with messaging, Kafka, Redis and WebSocket. Those tags are hints about the expected discussion, and the source does not say that you must use these tools.

## Examples

The source gives no examples. These four cases were written for this bank, and they use the rules in the Assumptions section.

| Case | Events | Expected result |
|---|---|---|
| Order and ties | The starting price is 100 and the increment is 5. The service orders three bids as A 105, B 105, C 110. | A is accepted. B is rejected, because the minimum is now 110. C is accepted, and the price is 110. |
| Retry | A phone sends a bid of 120 and loses its connection before the answer arrives. It sends the same bid again with the same idempotency key. | The history holds one bid of 120. The second call returns the decision of the first call. |
| Late bid | An auction ends at 12:00:00. A bid is accepted at 11:59:50, so the end moves to 12:00:05. Another bid arrives at 12:00:05. | The last bid is rejected, because a bid must arrive before the end time. The bidder from 11:59:50 wins. |
| Reconnect | A watcher has seen version 41 and then loses the network. The auction reaches version 47 before the watcher returns. | The watcher gets the state at version 47 and then newer changes. The price on the screen never goes backward. |

## Constraints

- The source gives no numbers. It says only that reads and writes are both heavy.
- Bids arrive over REST, and updates leave over SSE or WebSocket.
- The bid history must be durable.
- State your own scale aloud, and ask the interviewer to agree. The Assumptions section holds the numbers that `answer.md` uses.

## Variants

The source reports no variants. These three were written for this bank as practice.

1. **Live-stream auction:** A host sells items one after another during a stream. Each auction lasts under a minute, and one stream can have a million watchers.
2. **Long marketplace auction:** Each auction runs for several days, and most bids arrive in the last minutes.
3. **Automatic bidding:** A bidder enters a private maximum, and the service raises the bid for them only as far as needed.

## Follow-ups

The source reports no follow-ups. The questions below were written for this bank as likely probes.

1. Two people send the same amount in the same millisecond. Who wins, and can you prove it later?
2. One auction receives 5,000 bids per second. What becomes the bottleneck, and can you split that auction?
3. The service that decides bids crashes halfway through a batch. Can a bid be lost or counted twice?
4. Redis fails over and loses its last second of writes. What do bidders and watchers see?
5. A million people watch one auction. How do you push updates without sending billions of messages?
6. The message log is unavailable for 20 seconds, and an auction was due to end in that window. What should happen?
7. Would you choose SSE or WebSocket, and why?
8. How would you add automatic bidding up to a private maximum?
9. The winner does not pay. What happens next?
10. An administrator removes a fraudulent leading bid. Which parts of the design does this break?
11. Could you build this with one SQL database and no message log? At what load would you change?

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
| What the history holds | It holds every bid that reaches the ordered log, both accepted and rejected. A bid that is below a price already announced can be refused at the entrance, and it goes only to an analytics stream. |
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
