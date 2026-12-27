# p059: Ad click aggregation across web, mobile and TV

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng, MLE | level not tagged | round phone screen and onsite system design, 45 minutes | difficulty medium | frequency low | reported Apr 2026 (last asked 18 Apr 2026) | mentions 2, both before May 2026, with none from May to Oct 2026

**Source:** a reported Apple interview (Apr 2026).

## Problem

Ads run on websites, in mobile apps and on TV devices. Design the pipeline that collects every click on those ads and turns the clicks into counts. The Apple version of this known question puts its weight on two points. The clicks come from several kinds of device, and the counts must be right.

The system must do five things:

1. It takes in click events from web, mobile and TV.
2. It gives counts within a short delay, so that dashboards and campaign decisions can use them.
3. It keeps accurate click records that billing and audit can rely on.
4. It counts a retried event once, and it handles events that arrive late or out of order.
5. It answers queries by campaign, creative, source and time window.

## Examples

The source shows no examples. The data below was made for this bank to pin down requirements 4 and 5.

| Event | Source | Campaign | Creative | Clicked at | Received at |
|---|---|---|---|---|---|
| e1 | web | c7 | cr1 | 10:00:05 | 10:00:06 |
| e1 (retry) | web | c7 | cr1 | 10:00:05 | 10:00:09 |
| e4 | web | c7 | cr1 | 10:00:58 | 10:01:01 |
| e3 | tv | c7 | cr2 | 10:01:02 | 10:01:03 |
| e5 | web | c9 | cr5 | 10:01:10 | 10:01:11 |
| e2 | mobile | c7 | cr1 | 10:00:40 | 10:04:10 |

Final counts by minute of the click:

| Minute | Campaign | Creative | Source | Clicks |
|---|---|---|---|---|
| 10:00 | c7 | cr1 | web | 2 |
| 10:00 | c7 | cr1 | mobile | 1 |
| 10:01 | c7 | cr2 | tv | 1 |
| 10:01 | c9 | cr5 | web | 1 |

- A query for c7 from 10:00 to 10:02, over all sources, returns 4 in the end.
- The same query at 10:03 returns 3, because e2 has not arrived yet.
- The retry of e1 never changes a count.

## Constraints

- Write volume is high, and traffic comes in bursts.
- A few campaigns are hot and receive far more clicks than the rest.
- Correct counts matter more than a rough live view, because billing or ranking may use them.
- The source gives no traffic, latency or retention figures. The candidate must propose them.
- The answer must take a position on four decisions:
  - The first is what the streaming path does and what a batch correction path does.
  - The second is event-time windows with watermarks against simpler processing-time windows.
  - The third is the idempotent event key and where the dedupe state lives.
  - The fourth is prebuilt aggregates in an OLAP store against replay of the raw log.

## Variants

The source describes one version and gives no separate variants. It says that the Apple version differs from the common one in its many sources and its stress on accuracy.

## Follow-ups

The source records no follow-up questions from an interviewer. Its preparation notes point to these four topics:

1. Draw the whole pipeline in five boxes.
2. Name the dedupe key, and defend it against a server-issued impression or click id.
3. Tell the full story of one late event, from its click time to its effect on the dashboard and on the bill.
4. Explain how you notice that the live counts and the batch counts have drifted apart.

These extra probes were written for this bank, and nobody reported them:

5. One campaign takes 10 percent of all clicks. What breaks first?
6. The stream job was down for an hour. What do users see, and how does the system recover?
7. A bug miscounted TV clicks for three days, and one of those days is already billed. What do you do?
8. The same click is retried in two regions. How do you avoid a double count?
9. An advertiser disputes a bill. What evidence can you show?
10. A ranking model wants click features. Which counts should it read?

## Assumptions

- **Traffic:** The system takes 2 billion clicks per day, and the peak is 5 times the average.
- **Freshness:** A click reaches the dashboard within 30 seconds at the 95th percentile. Query latency is under 500 ms at the 95th percentile.
- **Billable click:** The ad server issues a signed impression token with each ad. One impression can produce at most one billable click. A second tap stays in the raw log and is not billed.
- **Source:** Source means the surface that showed the ad. If a person scans a TV ad with a phone, the source is TV, and the phone is stored as the click device.
- **Time:** Counts use the time of the click, corrected for device clock error. All windows are in UTC.
- **Window sizes:** The smallest window is one minute. Longer windows are sums of minutes, hours or days.
- **Lateness:** The live path accepts a click up to 24 hours late. A billing day closes 72 hours after it ends. A click that arrives after the close, with a valid token, becomes a separate adjustment.
- **Token life:** An impression token expires after 7 days, and later clicks are never billed.
- **Retention:** Raw clicks and hourly counts stay for 13 months. Minute counts stay for 30 days.
- **Invalid clicks:** Simple validity rules run in the live path. A separate fraud system can mark clicks invalid later, and the design accepts that input.
- **Scope:** Ad serving, conversion attribution, prices and invoices are outside the design. Billing reads closed counts from this system.
