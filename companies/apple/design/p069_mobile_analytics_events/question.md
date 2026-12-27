# p069: Mobile app analytics event collection

**Metadata:** kind system-design | topic ML system design | roles Data Engineer (the report describes a management position) | level not tagged | round onsite panel, technical round with an engineer from the same department | difficulty and frequency not tagged | reported Aug 2026 | mentions 1

**Source:** a reported Apple interview (Aug 2026).

## Problem

The candidate reported a short prompt: design an API that gathers data from a mobile app. The source then expands it into the full design problem below. Prepare for both sizes, because the interviewer may give only the short one.

An iPhone app and an Android app record what their users do. The recorded actions are launching the app, viewing a page, tapping a button, searching, buying something and crashing. Design the whole path from the phone to the analyst. It must gather these events dependably, carry them to the backend, process them and store them, so that analysts and dashboards can query them later.

Your answer should cover seven areas:

1. **Client library:** Explain the event format, grouping into batches, retries and storage while the phone is offline. Say how old app versions keep working.
2. **Delivery faults:** Handle poor networks, events that arrive twice, events that arrive in the wrong order and phones whose clocks are wrong.
3. **Ingestion:** Show how the entry tier scales, limits traffic and decides which callers to trust.
4. **Two workloads:** Serve analytics that are close to live, and also feed an offline warehouse.
5. **Data handling:** Cover validation, deduplication, cleaning, storage and the data model.
6. **Privacy:** Cover user consent, requests to delete data and masking of sensitive fields.
7. **Monitoring:** Detect lost data, slow data and bad data.

## Examples

The source shows no examples. The data below was made for this bank to pin down area 2.

Install i1 has a clock that runs 48 minutes fast. Install i2 has a correct clock. The server never got to answer the first batch from i1, so the phone sent it again.

| Request | Install | Event | Name | Sequence | Event time on phone | Sent time on phone | Received by server |
|---|---|---|---|---|---|---|---|
| r1 | i2 | b1 | page_view | 1 | 09:12:40 | 09:12:45 | 09:12:45 |
| r2 | i1 | a1 | app_launch | 1 | 10:00:00 | 10:30:00 | 09:42:00 |
| r2 | i1 | a2 | search | 2 | 10:00:20 | 10:30:00 | 09:42:00 |
| r3 | i1 | a1 | app_launch | 1 | 10:00:00 | 10:31:00 | 09:43:00 |
| r3 | i1 | a2 | search | 2 | 10:00:20 | 10:31:00 | 09:43:00 |
| r3 | i1 | a3 | purchase | 4 | 10:05:00 | 10:31:00 | 09:43:00 |

Expected results:

- The server receives six rows and keeps four distinct events.
- The corrected times are 09:12:00 for a1, 09:12:20 for a2, 09:17:00 for a3 and 09:12:40 for b1.
- The window from 09:10 to 09:15 holds three events, and the window from 09:15 to 09:20 holds one.
- A dashboard read at 09:20 shows one event in the first window. The same window shows three after r2 is processed.
- Install i1 is missing sequence 3, so its completeness is 3 of 4, or 75 percent.

## Constraints

- The prompt lets you assume tens of millions of daily active users.
- It lets you assume a peak of hundreds of thousands of events per second.
- It lets you assume that data becomes visible within minutes.
- The network, the phone clock and the arrival order cannot be trusted.
- The source's sample solution, which is unverified, uses a peak of 200,000 events per second, 1 KB per event, visibility within 5 minutes and at least one year of raw data.

## Variants

- **Short version:** Only the collection API is asked. Spend most of the time on the client contract, the batch endpoint, response codes and retries.
- **Full version:** All seven areas above are in scope.

The same onsite also asked for a data dashboard system, and the source lists a general analytics pipeline (p070) as a separate question.

## Follow-ups

The source records no follow-up questions. These probes were written for this bank, and nobody reported them:

1. The API returned success, but an event never reached the dashboard. How do you find it?
2. A phone comes back online after ten days. What happens to its events?
3. A new app release sends one event in a loop. How do you protect everyone else?
4. A user asks for deletion, and then an old offline batch from that user arrives. What happens?
5. The live dashboard and the warehouse disagree on daily active users. Which one is right?
6. A product team renames a field. How do you stop dashboards from breaking?
7. How would you prove that you lose less than 0.1 percent of events?
8. Which parts would you drop for a first version with a team of three?

## Assumptions

- **Scope:** I design the client library, ingestion, processing and storage. Dashboard screens are a separate design.
- **Users and volume:** There are 50 million daily active users, and each makes 100 events per day.
- **Peak and size:** The peak is 200,000 events per second, and an event averages 1 KB before compression.
- **Freshness:** 95 percent of events from connected phones are visible within 5 minutes of the action. Offline phones are measured separately.
- **Late data:** The live path accepts events up to 24 hours old, and the batch path accepts them up to 7 days old. Older events are counted and dropped.
- **Delivery:** Delivery is at least once, and stored results hold each event ID once.
- **Allowed loss:** Purchases, crashes and consent changes outrank taps when space runs out. Every deliberate drop is counted and reported.
- **Money:** Purchase events support product analysis only. The server-side order system stays the record for revenue.
- **Identity:** The client sends a random install ID. A signed-in account ID is replaced with a token on the server.
- **Consent:** Optional analytics stay off until the user agrees. The legal team decides which events, if any, are allowed without consent.
- **Retention:** The log keeps 3 days, the live store keeps 30 days and the lake keeps one year.
- **Deletion:** Live stores are cleaned within 24 hours and the lake within 30 days. Legal must confirm these limits.
- **Regions:** I start with one region and three zones. Data residency rules would add a regional copy of the same stack.
