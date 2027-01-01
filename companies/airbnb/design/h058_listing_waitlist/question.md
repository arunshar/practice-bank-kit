# h058: Design a waitlist for listings

**Metadata:** kind system-design | topic ML system design | roles SWE | level not shown | round onsite system design, 45 minutes | reported Apr 2026 | mentions 1 | frequency single report | difficulty medium

**Source:** a reported Airbnb interview (Apr 2026). The source gives the two calls, the notification rule, the size, the latency target and the parts that are out of scope. The details marked as assumptions, the examples and the extension with exclusive offers come from this bank.

## Problem

A guest wants a listing that has no room, so the guest joins its waitlist. Later, space opens up. Design the subsystem that remembers who is waiting and tells them about the opening.

A booking system already exists, and you may integrate with it. Spend your time on the API, the schema and the notification fan-out, which is the step that turns one opening into messages to many guests.

The system has these functions:

- `join_waitlist(user_id, listing_id, criteria)` adds a guest. The criteria hold dates and a price limit. A repeated call must not create a second entry.
- `leave_waitlist(user_id, listing_id)` removes the guest.
- When availability appears that matches the criteria of some guests, the system notifies all of them, in priority order.

The interviewer expects you to lead the talk. One reported prompt is whether you want to cover anything else.

## Examples

The source shows no examples. The cases below were made for this bank, and they follow the choices in Assumptions.

Four guests wait for one listing. They joined in this order:

| Guest | Nights that fit | Shortest stay | Highest price per night |
|---|---|---|---|
| A | 10 to 12 | 3 nights | 120 |
| B | 12 to 14 | 3 nights | 120 |
| C | 14 to 15 | 2 nights | 90 |
| D | 16 to 17 | 2 nights | 120 |

| Case | Event | Expected result |
|---|---|---|
| 1 | Nights 10 to 17 open together at 100 per night. | A, B and D are notified, in that order. The price is too high for C. |
| 2 | After case 1, the price of nights 14 and 15 drops to 85. | Only C is notified. B matched before the change, so B gets no second message. |
| 3 | Only night 13 opens, and every other night is still booked. | Nobody is notified, because no stay is long enough. |
| 4 | The event of case 1 is delivered twice. | The second copy changes nothing. Each guest gets one message. |
| 5 | After case 1, A and B both press the booking button. Both need night 12. | The booking service accepts one of them. The other sees that the stay is gone and is still on the waitlist. |
| 6 | A calls `join_waitlist` again with the same criteria. | There is still one entry for A, and A keeps the same place. |

## Constraints

These come from the source:

- There are tens of millions of waitlist rows over the whole catalog.
- After a change in availability, the notifications go out in less than a minute.
- Storage must be cheap, because a row lives for weeks.
- The booking flow and payment are out of scope.

The source gives no request rates and no limit for the number of guests on one listing.

## Variants

1. **Exclusive offers (this bank's older main version):** The system offers an opening to one guest at a time, in strict priority order, and the booking system holds the nights until the offer ends. The source does not ask for this. It is a good extension when the interviewer pushes on fairness. Take the same four guests and ignore the prices. When nights 10 to 17 open together, A and D get offers at once. B waits because A holds night 12. C waits because C would take night 14 from B. When A's offer expires, B gets an offer and C still waits.

## Follow-ups

The source reports the first five as points that the interviewer raises or expects you to raise. The others were written for this bank as practice.

1. A notified guest presses the booking button at the same time as another one. Who wins, and which service decides?
2. When does a simple loop over the matching guests stop being enough, and what replaces it?
3. Would you send messages when the change happens, or work out the matches when the guest opens the app?
4. What does priority order mean here?
5. Near the end, the interviewer lets you choose one more topic. What do you pick, and why?
6. How do you keep the order when push and email can arrive out of order?
7. Would you offer the stay to one guest at a time? What does that cost?
8. What stops a guest in ordinary search from taking the nights before the waitlist sees them?
9. A famous event leaves 100,000 people waiting for one listing. What breaks first?
10. What changes for an Experience with 10 seats per session?
11. Guests ask to see their position in line. What do you show?

## Assumptions

- **Criteria:** The criteria hold the first and last night that fit, the shortest stay, the highest price per night, and the number of guests. A guest matches when enough nights in a row inside that window are open at or below that price. A window holds at most 90 nights.
- **One entry for a pair:** The pair of user and listing is unique, which the source suggests. A join with new criteria replaces the old ones and keeps the place in line.
- **Capacity:** A listing is one unit, so each night has a capacity of one.
- **What opens space:** A booking is canceled, a host unblocks nights, an ordinary checkout hold lapses, or a host lowers the price.
- **When to notify:** A guest is notified when a change turns no match into a match. A guest who matched before the change gets no new message.
- **Priority rule:** The line is first come, first served, by the time of joining, and the entry ID breaks ties. The source says that most interviewers accept this.
- **No promise:** A notification does not reserve anything. The message says so.
- **Life of a row:** A row expires after the last night that fits, or after 90 days, whichever comes first. It also ends when the guest leaves or books the stay.
- **Booking contract:** The booking service publishes a stream of availability and price changes with the old and the new values. It is the only authority on who owns a night.
- **Payment:** The guest is not charged when joining.
- **Delivery:** The existing notification platform sends push, email and in-app messages. It delivers at least once and accepts an idempotency key.
