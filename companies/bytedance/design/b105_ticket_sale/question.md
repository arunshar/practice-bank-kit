# b105: Ticket sale for a sudden rush of buyers

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** 2027 new grad | **Round:** onsite system design, second round | **Reported month:** Oct 2026 | **Mentions:** 1

**Difficulty:** medium

**Source:** a reported ByteDance interview (Oct 2026)

## Problem

You run the sale for a popular event. The stock is fixed and small, and a very large crowd presses the buy button at almost the same moment the sale opens. Design the system that sells these tickets.

The interviewer wants depth in two areas and discusses them one at a time.

1. **The spike at opening:** Show how load balancing, a queue or waiting room, and rate limits work together. Explain what stops the burst from reaching the backend services and the database at full strength.
2. **Stock under concurrency:** A ticket may never belong to two buyers. Walk through how stock goes down, how a ticket is held while the buyer pays, and how it comes back when the payment times out. Explain why the design never oversells. Say what the cache does, what the database does, and how stock updates behave when many of them hit the same record together.

## Examples

The report gives no example.

## Constraints

- The report gives no numbers for users, tickets or request rate.
- A useful starting point is that every buyer arrives within the same second. Size the waiting room and the rate limits from that case.
- One ticket can be sold to at most one buyer.
- A held ticket must return to sale if the buyer does not pay in time.
- The confirmed scope is purchase, hold and release on timeout. Search, seat selection and refunds are not confirmed, so ask about them.
- The report says that this round came after a coding round on graphs and topological sort.

## Variants

The report describes one version of this question. A second, shorter summary of the same question calls it ticket booking under a flash sale, and it adds no new requirement.

## Follow-ups

**Reported:** The interviewer probes the two areas above separately. The report lists no other follow-up.

**Suggested by the source as points to prepare:**

1. Name the component that enforces each change of state from `available` to `held` to `sold`, and from `held` back to `available`.
2. Compare a conditional database update, optimistic versioning, and an atomic cache counter that is saved to the database later. State the risk of overselling and underselling for each one.
3. Describe the admission token, the queue position that a waiting buyer sees, and the way the admission rate follows the remaining stock.
4. Compare a delayed queue, a key with a time to live, and a sweeper job as ways to expire a hold.
5. Explain what happens when the payment confirmation arrives after the hold has expired.

**Practice probes written for this bank, not reported:**

6. The cache cluster of the waiting room loses a shard in the middle of the sale. What do buyers see, and what do you lose?
7. The database primary fails just after a buyer gets a hold. Is the hold safe?
8. Buyers must now choose exact seats. What changes?
9. Bots make up half of the traffic. What do you change?
10. How do you prove before the sale that the system does not oversell?

## Assumptions

The report leaves these points open. Each choice below is made for this bank and is not a reported fact.

- **Crowd:** 2,000,000 buyers want tickets, and the worst case is that all of them press buy in the same second.
- **Stock:** One event has 50,000 general admission tickets in a few price tiers. The arithmetic treats them as one tier, which is the most contended case.
- **Tickets per buyer:** A signed-in buyer can hold or own at most 4 tickets for the event. The average order has 2 tickets.
- **Hold length:** A hold lasts 5 minutes. A buyer who starts to pay before that time gets up to 2 more minutes for the payment to finish.
- **Payment:** An external provider handles payment and accepts about 300 new payments per second. It supports an authorization that is captured later, and cards behave this way.
- **Completion rate:** 80% of holds end in a sale, and the other 20% expire.
- **Fairness:** Everyone who arrives before the opening or in the first 10 seconds is placed in random order. Later buyers are served in order of arrival.
- **Correctness choice:** Underselling for a few minutes is acceptable. Overselling is never acceptable.
- **Seat selection:** It is out of scope for the main design. The answer covers it as a follow-up.
- **Search and refunds:** Search is out of scope. A refund of a finished order is also out of scope, except for the late payment case.
- **Region:** One region with three zones owns the stock. A content delivery network serves buyers around the world.
