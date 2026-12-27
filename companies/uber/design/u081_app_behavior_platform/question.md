# u081: Data platform for app user behavior events

**Metadata:** kind system-design | topic evaluation and experiment design | roles SWE | level untagged | round onsite system design, 60 minutes | reported Jun 2026 (last asked 17 Jun 2026) | mentions 1 (May to Oct 2026) | difficulty medium | reported frequency single report

**Source:** a reported Uber interview (Jun 2026). A trend table also lists the topic with 1 mention and the keywords data engineering, feature engineering and analytics dashboard.

## Problem

People use the Uber app all day, and every action can be recorded as an event. Design the platform that takes these raw events and turns them into data that other teams can use directly. The users of that data are machine learning models, analytics dashboards and business systems.

The platform must do these things:

- **Collect:** Record clicks, sessions, conversions, refunds, ratings and the final result of each order.
- **Link the journey:** Support funnel analysis that follows one user from the first action to the final outcome. Separate counters for each click are not enough.
- **Produce usable data:** Publish processed data sets that models, dashboards and business systems can read without cleaning them again.
- **Serve two speeds:** Answer questions about history, and also give fresher results where a consumer needs them.
- **Survive bad input:** Cope with changing schemas, tracking mistakes, late events and repeated events, and monitor the quality of the data.

Your design should define eight parts: the event APIs, the schemas, the data model, the ingestion path, the cleaning, the aggregation, the storage and the serving layer.

The opening prompt is broad on purpose, and the interviewer may give little direction when you ask questions. Propose concrete examples of user behavior yourself, and ask which consumer matters most.

## Examples

The source gives no example. The small data set below was made for this bank, so that you can test a design by hand. All times are UTC on 1 June unless the row says otherwise.

| Arrives | `event_id` | User | Event | Event time | Note |
|---|---|---|---|---|---|
| 10:00 | a1 | u1 | `search` | 10:00 | |
| 10:01 | a2 | u1 | `store_view` | 10:01 | |
| 10:02 | b1 | u2 | `search` | 10:02 | |
| 10:03 | a3 | u1 | `add_to_cart` | 10:03 | |
| 10:03 | a3 | u1 | `add_to_cart` | 10:03 | Repeated by a client retry |
| 10:05 | s1 | u1 | `order_placed` | 10:05 | Order o1, sent by the order service |
| 10:06 | d1 | u3 | `store_view` | 10:06 | This user opened a store from a link and never searched |
| 10:50 | b2 | u2 | `store_view` | 10:50 | 48 minutes after this user's last action |
| 15:00 | b3 | u2 | `add_to_cart` | 10:52 | The phone was offline |
| 3 June 09:00 | s2 | u1 | `order_refunded` | 3 June 09:00 | 4.00 USD for order o1 |

**Rules for this example:** A session ends after 30 minutes without a client event. A user enters the funnel with the first search of the day and has 24 hours to finish the later steps in order.

| Result for 1 June | Seen at 11:00 | Final |
|---|---|---|
| Sessions | 4 (one for u1, two for u2, one for u3) | 4 |
| Funnel: search | 2 | 2 |
| Funnel: store view | 2 | 2 |
| Funnel: add to cart | 1 | 2 |
| Funnel: order placed | 1 | 1 |

Two more results must hold. The repeated a3 never counts twice. The refund on 3 June belongs to order o1, so it changes the outcome of the 1 June journey and does not change its funnel counts.

## Constraints

The source states no traffic, storage, latency or budget numbers. State your own scale and confirm it with the interviewer. The planning values for this bank are in the Assumptions section.

## Variants

The source shows no variants.

## Follow-ups

The source lists no follow-ups beyond the requirements. It does say that collection plus a dashboard is only the starting point of the discussion. The interviewer wanted sessionization, funnel features, offline and real-time pipelines, and feature tables that several models can share.

The questions below were made for this bank from those areas.

1. A new app release stops sending `add_to_cart` on Android. How do you find out, and what happens to the data?
2. The live funnel and the daily funnel show different conversion rates. How do you find the reason?
3. A phone sends three days of events after a trip without a connection. What changes in your tables?
4. A user browses while logged out and then logs in. How do you join the two parts?
5. A model looks excellent offline and poor in production. Which data problems do you check first?
6. The product team changes the session timeout from 30 to 20 minutes. How do you change the history?
7. How do you delete one user's data from every layer?
8. A marketing system must message people who left a full cart. How do you serve that?
9. Traffic grows ten times. What breaks first?

## Assumptions

All numbers here are planning choices made for this bank. None of them comes from the report.

1. **Main consumer:** I pick machine learning models as the first consumer and dashboards as the second, because the report stresses data for models. I would confirm this choice aloud.
2. **Example journey:** I use a food order as the running example: search, store view, add to cart, order placed, order completed, then rating or refund. A ride uses the same design with other step names.
3. **Client traffic:** 40 million daily users open 2 sessions each, with 60 events per session. That is 4.8 billion client events per day at 1 KB each.
4. **Server traffic:** 40 million orders per day produce 8 outcome events each, or 320 million events per day at 1 KB each.
5. **Peak:** The peak is 4 times the average.
6. **Freshness:** Live funnels and real-time features are at most 2 minutes old at p95, measured from the tap on a connected phone. Hourly tables are ready 30 minutes after the hour.
7. **Certified numbers:** Daily event and order tables are certified at 06:00 UTC on the next day. The 24-hour funnel is certified one day later, because its window must close first.
8. **Late data:** The live path accepts events up to 1 hour late. The batch path corrects events up to 7 days late. Older events need a reviewed backfill.
9. **Accuracy:** Live counts may be slightly wrong. Orders and refunds in certified tables must match the order and payment systems.
10. **Session rule:** A session ends after 30 minutes without a client event. Server events do not extend a session.
11. **Funnel rule:** A user enters once per UTC day with the first qualifying event. Later steps must happen in order within 24 hours.
12. **Feature reads:** Models make 50,000 online feature requests per second, with p99 under 20 ms.
13. **Retention:** The message log keeps 3 days, raw data stays 90 days, clean events stay 400 days, and aggregates stay 3 years.
14. **Identity:** The app creates `event_id` before the first send, so every retry carries the same ID.
15. **Privacy:** User and device IDs are replaced by keyed tokens at ingest. A deletion request finishes within 30 days.
16. **Out of scope:** Model training, the experiment platform and the look of the dashboard are out of scope. The platform gives them data.
17. **Tools:** Named products are examples. Another product with the same role is fine.
