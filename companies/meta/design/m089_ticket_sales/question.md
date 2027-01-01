# m089: Ticket purchasing system

**Metadata:** kind system-design | topic ML system design | roles SWE, MLE, Infra Eng | level not stated | round onsite system design, 45 minutes | reported Mar 2026 and Apr 2026 | mentions 2 | difficulty medium | frequency low

**Source:** a reported Meta interview (Mar 2026 and Apr 2026). The full question page was available. It gives the functions, one scale figure, the main decisions and several warnings. The text marks what was reported and what this bank filled in.

## Problem

Design the backend of a service that sells tickets for live events.

The source lists five functions. A buyer can look through the events, open the map of seats, reserve seats for a limited time (the source writes N minutes) and finish the purchase. When the time runs out first, the system gives the seats back.

The source names three parts that the design must cover:

1. **Seat inventory:** The system knows every seat for every event and whether that seat can still be bought.
2. **Hold flow:** A buyer picks seats, and the system reserves them for a limited time. The seats return to sale if the buyer does not finish.
3. **Flash-sale concurrency:** A popular event opens at a fixed time, and a very large crowd tries to buy the same small set of seats at once.

The source describes the main trade-off as the choice of the hold lifetime together with the way the system locks seats across servers. Inventory must be strongly consistent within one event.

**A reported change of scope:** In one reported failure, the interviewer interrupted in the middle of the design. The new task was much smaller: one school sells its tickets from one machine. Practice dropping your diagram and starting again from the simplest version that works.

## Examples

The source shows no examples. This timeline was written for practice, and it shows the behavior that a correct design must have. Hold time is 8 minutes.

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

The source gives one number: a concert sale brings more than 100,000 concurrent holds within seconds. It leaves the hold time open as N minutes, and it gives no latency target. Ask the interviewer for these values, or state your own:

- the number of seats in the largest event, and whether the 100,000 are attempts or active holds
- the length of a hold and the largest number of tickets per buyer
- whether seats are numbered, general admission, or both
- the latency target for a hold request
- how old the seat map may be when a buyer looks at it

One rule is fixed in the standard form: a seat has at most one valid ticket at any time.

## Variants

The first variant comes from the source. The others are common changes of the standard form, added by this bank:

- **Three sizes:** Design the system for 1 server, then for 10 servers, and then for several regions. The source suggests practicing each redesign in 2 minutes.
- **General admission:** Tickets have no seat number, so inventory is a count.
- **Best available:** The buyer gives a quantity and a price range, and the system picks adjacent seats.
- **Waiting room:** The system must stay fair and stable when the crowd is far larger than the inventory.

## Follow-ups

The source page raises the first five. The others are likely probes, written for this bank:

1. Compare three ways to hold a seat: a database row lock, an optimistic check on status and version, and a Redis lock with a lifetime. Which one do you choose?
2. What happens when a hold expires while the payment is still running?
3. A cart holds several tickets. How do you take all the locks together?
4. How can a lock with a lifetime fail? Think of clock skew and of a client that crashes.
5. How do you keep search and browsing fast while a sale overloads the booking path?
6. Why is a lock with a lifetime in a cache not enough to prevent a double sale?
7. What happens when the payment provider times out and you do not know whether the buyer was charged?
8. How do you choose the hold time, and what does a longer or shorter value cost?
9. How do you keep one very popular event from slowing down every other event?
10. How do you sell general admission tickets when every buyer updates the same counter?
11. How do you limit bots and enforce a ticket limit per person?
12. What happens when the primary database for a hot event fails in the middle of a sale?
13. How would you support resale or refunds?
14. How do you serve buyers in several regions?

## Assumptions

Each open point is settled with a stated choice, and `answer.md` uses these values:

1. **Event size:** The largest event has 50,000 numbered seats in 50 sections of 1,000 seats.
2. **Crowd:** Two million people arrive in the first minute of the largest sale. We read the 100,000 concurrent holds of the source as hold attempts within about 10 seconds.
3. **Yearly volume:** The service sells 100 million tickets per year across all events.
4. **Hold time:** A hold lasts 8 minutes and cannot be extended by the buyer. The value is set per event.
5. **Order size:** A buyer may take at most 6 tickets per event, and an average order has 2.5 tickets.
6. **All or nothing:** A request for several seats succeeds for every seat or fails for every seat.
7. **Consistency:** Holds and sales are strongly consistent. The seat map may be about 2 seconds old.
8. **Latency:** A hold request finishes within 500 ms at the 99th percentile, measured after the buyer leaves the waiting room.
9. **Payment:** An external provider handles cards. It supports idempotency keys, a separate authorize and capture step, and a status lookup.
10. **Regions:** Each event has one home region for writes. Browsing is served close to the user.
11. **Search:** Search and browsing are part of the design, but only as a separate read path. Ranking of search results is left out.
12. **Out of scope:** Dynamic pricing, resale and venue entry are left out unless the interviewer asks.
13. **One school:** For the reduced task, we assume 600 seats, one event at a time and 600 buyers within 10 seconds.
