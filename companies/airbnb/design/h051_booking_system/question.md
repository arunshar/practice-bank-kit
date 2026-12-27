# h051: Design a home booking system

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged, and related to an L6+ deep dive on search and availability | **Round:** onsite system design, 60 minutes | **Reported month:** Jun 2026 (last on 17 June 2026), also May 2026 | **Mentions:** 3 on the listing card, 2 in the trend window

**Difficulty:** medium | **Frequency:** low

**Tags:** scaling, schema design, concurrency, distributed lock, transactions

**Source:** a reported Airbnb interview (Jun 2026)

## Problem

Guests rent whole homes for a range of nights. Design the path that takes a guest from a search to a confirmed stay. The interviewer cares most about what happens when several guests want the same home on the same night.

The system must do four things.

1. **Search:** A guest gives a location, a date range and a number of guests. The system returns homes that fit and are free.
2. **Hold:** When the guest starts checkout, the system reserves the home for those nights for about 10 minutes. Nobody else can book them during that time.
3. **Confirm or release:** A successful payment turns the hold into a booking. In every other case the nights go back on sale.
4. **Cancel:** A guest can cancel a booking and receive a refund.

The system must also have these qualities.

- **One winner:** When many guests try to book one home for the same night at once, exactly one of them ends with a confirmation.
- **Two kinds of traffic:** Search has many reads and can show slightly old data. Booking has many writes and must be consistent.
- **Global users:** Guests are spread around the world, so the system should serve reads from a place near them.

## Examples

The source gives no worked example. It gives one number, which is a hold of about 10 minutes.

This example is mine. A stay is written as check-in to check-out, and the check-out day is not a paid night.

| Time | Event | Result |
|---|---|---|
| 12:00 | Ada holds home 7 for 10 to 13 July | The nights of the 10th, 11th and 12th are held until 12:10 |
| 12:03 | Ben tries home 7 for 12 to 14 July | Refused, because the 12th is held |
| 12:04 | Cy holds home 7 for 13 to 15 July | Accepted, because Ada leaves on the 13th |
| 12:10 | Ada has not started a payment | Her three nights return to sale |
| 12:11 | Ben tries again for 12 to 14 July | Refused, because Cy holds the 13th until 12:14 |
| 12:12 | Cy pays | Cy's booking is confirmed |

## Constraints

- The source gives no traffic, storage or latency numbers.
- A hold lasts about 10 minutes.
- One home on one night can belong to at most one confirmed booking.
- A payment that is retried must not charge the guest twice.
- The round lasts 60 minutes.

## Variants

1. **Normal design round:** The question appears as a complete round in regular loops, and not only at staff level. One candidate had it as the only design round, next to coding, behavioral and code review.
2. **Search and availability deep dive:** Onsites at L6 and above have a related round that goes deeper into search and availability. The source suggests practicing this question together with the home page prompt (h055), because both use the same inventory and search systems.

## Follow-ups

**Reported:** The end of the round often turns to the read path. The source says that candidates lose points here even when the rest of the design is good.

1. How does the read path scale?
2. How do you page through search results or listings efficiently? The expected topic is keyset pagination, also called cursor pagination.
3. Which indexes in a relational database support the date and location filters? The expected topic is composite indexes.

**Suggested by the source as points to prepare:**

4. Write the inventory table and the atomic update in SQL from memory.
5. A stay covers several nights. What do you do when the store has no transaction over several rows?
6. How does an idempotency key made from the booking id stop a double charge?
7. What happens to a very popular home during a festival weekend?

**Practice probes written for this bank, not reported:**

8. The hold expires while the payment is running. What happens?
9. The payment provider times out, and you do not know whether the guest was charged. What do you do?
10. Why is a Redis lock alone not enough?
11. A guest's first card is declined, and the guest tries a second card. Does your idempotency key still work?
12. A host blocks dates in the calendar at the same moment as a guest books them. Who wins?

## Assumptions

The source leaves these points open. Each choice below is made for this bank and is not a reported fact.

- **Scale:** There are 8 million active homes and 1 million confirmed bookings per day. These round numbers are for sizing only, and they are not Airbnb figures.
- **Unit:** Each listing is one whole home, so one night has one unit to sell.
- **Dates:** A night is a calendar date in the home's local time zone. The check-out day is free for the next guest.
- **Booking window:** Guests can book up to 365 nights ahead.
- **Booking mode:** Every home allows instant booking. Requests that need the host's approval are out of scope.
- **Hold:** A hold lasts 10 minutes and cannot be extended. One guest can have at most 3 active holds.
- **Price:** The hold saves the quoted price, so the price cannot change during checkout.
- **Cancellation:** A guest gets a full refund up to 5 days before check-in, half after that, and nothing after check-in. The booking stores a copy of the policy. A host who cancels triggers a full refund.
- **Payment:** An outside provider supports authorize, capture, void, refund and status lookup, and it accepts idempotency keys.
- **Freshness:** Search may be about 10 seconds old. The hold request makes the real decision.
- **Out of scope:** Ranking models, reviews, messaging, taxes and host payouts are not covered.
