# u074: Stock price alert notification system

**Kind:** system-design | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, SDE II | **Level:** SDE II in the candidate report, untagged on the question page | **Round:** onsite high-level design | **Reported month:** Jul 2026 (last asked 28 Jul 2026) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Uber interview (Jul 2026)

## Problem

Design a service that watches live stock prices and tells a user when a condition that they chose becomes true. Think of the price alerts in a retail brokerage app.

The question has two forms. Ask which one the interviewer wants, because they need different state.

**Form A, fixed price:** The user names a price, such as "tell me when AAPL goes above $220". The system must do these jobs:

1. A user can create, pause, resume and delete alerts. The two alert types are `price_above` and `price_below`.
2. The system takes in live quotes for every supported symbol.
3. It detects quickly that a quote has crossed a user's price.
4. It notifies the user by push, email or SMS.
5. A user can list active alerts and look through past ones.

**Form B, percentage move in a rolling window:** The user names a stock, a percentage X and a window length. The system must do these jobs:

1. It takes in price events continuously. Each event has a symbol, a price, an event time and an event ID.
2. A subscription holds a symbol, a window, a threshold X and a direction (up, down or either).
3. It sends one logical alert the first time that the price has moved by at least X percent from the price at the start of the window.
4. It removes the subscription after that alert. It also removes a subscription that has gone one month since creation without an alert.
5. A user can list and cancel active subscriptions.
6. The design states what happens to repeated events, events out of order, and failed deliveries.

The window always counts back from the current event time. It never snaps to a calendar day or week.

In both forms, one quote must not cause a scan of every subscription. The service only sends alerts. It does not match orders, execute trades or settle them.

## Examples

**Reported examples:**

| Case | Input | Expected result |
|---|---|---|
| A large jump (form A) | AAPL moves from $215 to $223 in one quote | The `price_above` alerts at $216, $220 and $222 all fire. |
| Staying above (form A) | An alert above $220, and the price stays above $220 | The alert fires once, at the crossing. |
| Rolling window (form B) | A one-week window, evaluated on Wednesday at 15:00 | The window starts on the previous Wednesday at 15:00. |
| Window lengths (form B) | 5 minutes, 2 hours, 1 day, 1 week, 1 month, 1 year | All of them are valid settings. |

**Reported payloads (form A):** A create request carries these values.

```json
{"symbol": "AAPL", "condition_type": "price_above", "threshold_price": 220.00, "channels": ["push", "email"]}
```

A normalized quote carries these values.

```json
{"symbol": "AAPL", "price": 220.15, "quote_ts": "2025-12-18T15:30:02.120Z", "source_sequence": 99887766, "market_session": "regular"}
```

**Added by this bank:** The next two cases fix the behavior that the answer assumes.

| Case | Events | Expected result |
|---|---|---|
| Re-arming (form A, above $220) | 219, 221, 222, 219, 220 | It fires at 221 and at the final 220. |
| One shot (form B, up 5% in 5 minutes) | $100.00 at 10:00:00, $104.90 at 10:04:00, $105.00 at 10:05:00, $110.00 at 10:06:00 | It fires once, at 10:05:00. The subscription is gone by 10:06:00. |

## Constraints

These targets come from the form A report. The form B report gives one traffic fact, which is that exchanges send updates every second.

| Item | Target |
|---|---|
| Users | 10 million |
| Active alerts | 50 million |
| Symbols | 8,000 |
| Quotes | 40,000 per second on average, 200,000 per second at peak |
| Alert latency | for 95% of alerts, less than 3 seconds between receiving the quote and queuing the notification |
| Availability | at least 99.9% during market hours |
| Correctness | One crossing is neither missed nor reported twice. |
| Operations | Replay, debugging and provider retries are supported. |

The form B report also asks for a discussion of these topics: load and total delay, how much data is kept and for how long, growth by adding machines, busy symbols, event order, repeated events and alerts, at-least-once processing, monitoring, retries, dead letter queues and recovery.

## Variants

1. **Fixed price (form A):** The alert fires once per crossing. It can fire again only after the price returns to the other side.
2. **Rolling percentage (form B):** This is the form in the candidate's own report, and the question page calls it the newer one. The alert fires once and disappears.
3. **One window unit only:** In the candidate's words, the user picks a single unit from minute, hour, day, week, month or year. A second description allows a number with the unit, such as 5 minutes.
4. **A different reference price:** The threshold may be measured from the price at the window start, or from the lowest or highest price inside the window.
5. **Later extensions:** Watchlist digests, options alerts and rules over a whole portfolio are natural additions. Percentage alerts are also an extension when the round starts with form A.

## Follow-ups

1. When exactly does an alert fire, and when can it fire again?
2. Compare several architectures for form B. How do they differ in storage space and alert latency? The candidate said that the round focused on this.
3. One symbol has far more alerts and quotes than the rest. What do you change?
4. A user creates an alert at nearly the same moment as a quote arrives. Does that quote count?
5. One market move triggers hundreds of thousands of alerts. How do you deliver them?
6. Why can you not promise exactly-once delivery to the phone?
7. The evaluator had a bug. How do you replay the past and find the alerts that were missed?
8. Quotes arrive twice or out of order. What happens?
9. A stock splits. What happens to its alerts?
10. A subscription triggers and expires at the same moment. Which one wins?

## Assumptions

The reports leave these points open. Each choice below is ours, and you should confirm it with the interviewer.

1. **Which form:** This bank covers form A first and then form B. If the interviewer gives form B only, concentrate on the rolling window.
2. **Boundary:** "Above $220" fires when the price goes from below 220 to 220 or more. "Below" is the mirror image.
3. **Condition already true at creation:** Form A does not fire. It waits for a new crossing. Form B is a level test, so it fires at the first evaluation after creation if the move is already large enough.
4. **Reference price in form B:** It is the last price at or before the event time minus the window. The minimum and maximum rule is a follow-up.
5. **Reference precision:** For windows of up to one day, the reference may be up to one second older than the exact window start. For longer windows, it may be up to one minute older.
6. **Window lengths:** The menu is 1 to 59 minutes, 1 to 23 hours, 1 to 6 days, 1 to 4 weeks, 1 to 11 months, or 1 year. That makes 104 choices. A month is 30 days and a year is 365 days.
7. **Expiry:** A form B subscription lives for 30 days from creation. Form A alerts do not expire.
8. **Price used:** We use the last trade price from a normalized feed that already exists. We do not build the exchange connection.
9. **After-hours quotes:** They count, because each quote names its market session. A user could later choose regular hours only.
10. **Short history:** A form B subscription waits when the stock has no price as old as the window.
11. **Late events:** We wait up to 200 ms to fix the order. A later event can correct the stored history, but it cannot fire or withdraw an alert.
12. **Quiet hours:** An alert inside a user's quiet hours is stored in the history, and it is not pushed.
13. **End of the latency target:** "Enqueue" means that the trigger is stored durably in the trigger topic. Provider time is measured separately.
