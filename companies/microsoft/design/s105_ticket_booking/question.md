# s105: Ticket booking for high-traffic event sales

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** Azure or Office virtual onsite, system design, 60 minutes | **Difficulty:** untagged | **Reported frequency:** low | **Reported month:** untagged | **Mentions:** 2

**Source:** a reported Microsoft interview. The answer is adapted from the meta bank (m089). Only a short summary card was available, so the text below marks what was reported and what was filled in from the standard form of this problem. The trend guide says that this question did not reappear from May to October 2026.

## Problem

**Reported part:** Design a ticket booking service for popular events, where a large crowd arrives when a sale opens. The main question is how the system locks seats when many buyers compete for them at the same time. The card's tags name distributed locks, Redis, concurrency and scaling.

**Filled in from the standard form:** The design should cover these parts.

1. **Seat inventory:** The system knows every seat for every event and whether a buyer can still take it.
2. **Hold flow:** A buyer picks seats, and the system reserves them for a limited time while the buyer pays. The seats return to sale if the buyer does not finish.
3. **Concurrency:** Two buyers can ask for the same seat at the same moment, and exactly one of them may get it.
4. **Rush at opening:** The service stays correct and responsive when the crowd is far larger than the number of seats.

## Examples

The source shows no examples. This timeline was written for practice, and it shows the behavior of a correct design. The hold time is 8 minutes.

| Time | Actor | Action | Expected result |
|---|---|---|---|
| 10:00:00 | Buyer A | Holds seats 12 and 13 | The hold succeeds and expires at 10:08:00 |
| 10:00:01 | Buyer B | Asks for seats 13 and 14 | The whole request fails, and seat 14 stays available |
| 10:03:00 | Buyer B | Holds seats 14 and 15 | The hold succeeds and expires at 10:11:00 |
| 10:08:00 | System | Buyer A never started checkout | Seats 12 and 13 can be bought again |
| 10:08:05 | Buyer C | Holds seats 12 and 13 | The hold succeeds |
| 10:08:06 | Buyer A | Tries to pay with the old hold | The request is refused and no money moves |
| 10:10:50 | Buyer B | Starts checkout, and the payment provider answers at 10:11:20 | Buyer B still gets the seats, because checkout began before the hold expired |

## Constraints

The source gives no scale, hold time, payment rule or latency target. Ask the interviewer for these values, or state your own:

- the number of seats in the largest event and the size of the crowd at opening time
- the length of a hold and the largest number of tickets per buyer
- whether seats are numbered, general admission, or both
- the latency target for a hold request
- how old the seat map may be when a buyer looks at it

One rule is fixed in the standard form: a seat has at most one valid ticket at any time.

## Variants

The source reports no variants. The standard form often changes in these ways, so practice them:

- **General admission:** Tickets have no seat number, so inventory is a count.
- **Best available:** The buyer gives a quantity and a price range, and the system picks adjacent seats.
- **Waiting room:** The system must stay fair and stable when the crowd is far larger than the inventory.

## Follow-ups

The source reports no follow-ups. These are likely probes, written for this bank:

1. Why is a lock with a lifetime in a cache not enough to prevent a double sale?
2. What happens when a hold expires while the payment is still running?
3. What happens when the payment provider times out and you do not know whether the buyer was charged?
4. How do you choose the hold time, and what does a longer or shorter value cost?
5. How do you keep one very popular event from slowing down every other event?
6. How do you sell general admission tickets when every buyer updates the same counter?
7. How do you limit bots and enforce a ticket limit per person?
8. What happens when the primary database for a hot event fails in the middle of a sale?
9. How would you support resale or refunds?
10. How do you serve buyers in several regions?
11. How exactly would you build the seat lock in Redis, including release and holds of several seats?
12. What changes if the product team refuses a waiting room?

## Assumptions

Each open point is settled with a stated choice, and `answer.md` uses these values. None of them is a reported fact.

1. **Event size:** The largest event has 50,000 numbered seats in 50 sections of 1,000 seats.
2. **Crowd:** Two million people arrive in the first minute of the largest sale.
3. **Yearly volume:** The service sells 100 million tickets per year across all events.
4. **Hold time:** A hold lasts 8 minutes and cannot be extended by the buyer. The value is set per event.
5. **Order size:** A buyer may take at most 6 tickets per event, and an average order has 2.5 tickets.
6. **All or nothing:** A request for several seats succeeds for every seat or fails for every seat.
7. **Consistency:** Holds and sales are strongly consistent. The seat map may be about 2 seconds old.
8. **Latency:** A hold request finishes within 500 ms at the 99th percentile, measured after the buyer leaves the waiting room.
9. **Payment:** An external provider handles cards. It supports idempotency keys, a separate authorize and capture step, and a status lookup.
10. **Regions:** Each event has one home region for writes. Browsing is served close to the user.
11. **Out of scope:** Event search, dynamic pricing, resale and venue entry are left out unless the interviewer asks.
