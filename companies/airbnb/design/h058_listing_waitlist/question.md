# h058: Design a waitlist for listings

**Metadata:** kind system-design | topic ML system design | roles SWE | level not shown | round 45 minutes, stage not shown | reported month not shown | mentions 1 | difficulty untagged

**Source:** a reported Airbnb interview (month not shown). Only a two-sentence summary card was visible, so the details below the summary are marked as choices of this bank.

## Problem

A guest wants a listing that has no room, so the guest joins its waitlist. Later, space opens up. Design the subsystem that remembers who is waiting and tells them about the opening, with the highest-priority guest first.

A booking system already exists, and you may integrate with it. You do not design booking or payment. Spend your time on these three parts:

- **API:** Define the calls that guests and other services use.
- **Schema:** Define the tables, the keys and the states that they hold.
- **Notification fan-out:** Explain how one opening becomes messages to many waiting guests in priority order.

The card carries the tags scaling, schema design, notification and queueing. One more tag is hidden in the source page.

## Examples

The source shows no examples. The cases below were made for this bank, and they follow the choices in Assumptions. A stay is written as the nights it covers.

Four guests wait for one listing, in this priority order:

| Priority | Guest | Nights wanted |
|---|---|---|
| 1 | A | 10, 11, 12 |
| 2 | B | 12, 13, 14 |
| 3 | C | 14, 15 |
| 4 | D | 16, 17 |

| Case | Event | Expected result |
|---|---|---|
| 1 | Nights 10 to 17 open together. | A and D get offers at once. B waits because A holds night 12. C waits because C would take night 14 from B. |
| 2 | A's offer then expires without a booking. | B gets an offer. C still waits. |
| 3 | Only night 13 opens, and every other night is still booked. | Nobody gets an offer, because no waiting stay is fully free. |
| 4 | The opening event is delivered twice. | The second copy changes nothing, and each guest gets at most one offer for that opening. |
| 5 | A pays in the same second that the offer expires. | The booking system decides. Either A has the booking or the next guest gets an offer, and never both. |

## Constraints

- The listing card gives 45 minutes for this round.
- Notifications must follow priority order.
- The booking integration can be assumed to exist.
- The source gives no traffic, latency or storage numbers. Agree on them with the interviewer.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-up questions. The questions below were written for this bank as extra practice, and they were not reported.

1. Would you notify one guest at a time or everyone at once?
2. How do you keep strict priority order when push and email can arrive out of order?
3. What happens when an offer expires while the guest is paying?
4. What stops a guest in ordinary search from taking the nights before the waitlist sees them?
5. A famous event leaves 100,000 people waiting for one listing. What breaks first?
6. What changes for an Experience with 10 seats per session?
7. Guests ask to see their position in line. What do you show?
8. How would you design it if the booking system could not hold nights?

## Assumptions

- **What a guest waits for:** The guest waits for one listing and one exact stay, with a check-in date, a check-out date and a guest count. Flexible dates are a later extension.
- **Capacity:** A listing is one unit, so each night has a capacity of one.
- **What opens space:** A booking is cancelled, a host unblocks nights, or an ordinary checkout hold lapses.
- **Priority rule:** The source does not give one. This bank orders by a small policy tier, then by join time, then by entry ID. By default every guest has the same tier, so the line is first come, first served.
- **One guest or a group:** Each opening produces one exclusive offer at a time for any given night. Stays that do not conflict can get offers in parallel.
- **Strict order:** A lower-priority stay may not take a night that a higher-priority eligible guest still needs.
- **Offer length:** An offer lasts between 15 minutes and 4 hours, depending on how soon the stay starts. The whole waitlist period for an opening is also capped.
- **After the cap:** The nights go on public sale, and the remaining matching guests get a plain alert with no hold.
- **Booking contract:** The booking system can keep opened nights off public sale for a short time, place an expiring hold and turn a hold into a booking. It is the only authority on who owns a night.
- **A missed offer:** The guest keeps the same place for future openings. After two missed offers in a row, the entry is paused until the guest confirms interest.
- **Payment:** The guest is not charged when joining. An offer must be accepted and paid for through normal checkout.
- **Delivery:** The existing notification platform sends push, email and in-app messages. It delivers at least once and accepts an idempotency key.
