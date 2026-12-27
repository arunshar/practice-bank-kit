# d033: Live top ten restaurants over the past hour

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design | **Reported:** Aug 2026 | **Mentions:** 1 (single report) | **Difficulty tag:** medium | **Length:** not given for this question

**Source:** a reported DoorDash interview (Aug 2026).

## Problem

DoorDash wants a live board of its busiest restaurants. The board always shows ten restaurants, ranked by how many orders each one received in the past 60 minutes. The hour moves forward all the time, so an order stops counting once it is more than an hour old.

Design the whole system, from the order event to the board on the screen. It must do these things:

- It takes in a stream of order events that never stops.
- It ranks restaurants by orders in the moving hour and shows the first ten.
- It keeps the visible ranking about one second behind real life.
- It can optionally answer questions about earlier periods.

Be ready to defend three choices:

1. **The window:** Say how you store the moving hour and what each update costs.
2. **The counter:** Pick exact counts or a small approximate counter. If you pick the approximate one, say whether it errs high or low.
3. **The partitions:** Spread the work so that one very busy restaurant does not overload one worker.

## Examples

The report gives no example data.

## Constraints

- An approximate ranking is allowed if you explain what the error costs.
- A few restaurants receive far more events than the others.
- Events can arrive late or more than once. Each event has an event time and a unique event ID, and the design should use both.
- A worker can fail. The computation must recover, and it must still be able to replay the events that were kept.
- The report gives no event rate, number of restaurants, lateness limit or number of viewers.

## Variants

The report describes no other version of this question.

## Follow-ups

1. Show each user a separate top ten for their own city.
2. Explain what happens to an event that arrives late, and to one that arrives twice.
3. Explain how the stream processor recovers after a failure.
4. Let someone look up the ranking for a past period.

## Assumptions

These choices are mine, because the report leaves the points open. State them aloud and let the interviewer change them.

- **Order volume:** The platform takes 10 million orders per day. The design target is 5,000 order events per second.
- **Restaurants and cities:** There are 600,000 restaurant locations in 5,000 cities.
- **What counts:** An order counts once, when it is placed and payment is authorized. A later cancellation does not remove it.
- **What a restaurant is:** Each physical location is ranked separately. A chain is not summed across its locations.
- **Event time:** The order service stamps the time at which the order was accepted. The phone's clock is not used.
- **Repeated events:** A repeated event carries the same event ID and the same event time as the first copy.
- **Lateness:** A late event is accepted while its event time is still inside the live hour. After that, it changes only the history.
- **Freshness:** "About a second" is a target for normal operation. During recovery, the board may be older, and it shows its age.
- **Window accuracy:** Membership in the hour should be right to within about two seconds.
- **Ties:** The lower restaurant ID ranks first when two counts are equal, so the order is stable.
- **Viewers:** Up to 100,000 screens show the board at once.
- **History:** Past periods are answered at one-minute resolution, and an answer may take a few seconds.
