# i036: Design ads event aggregation and reporting

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round onsite system design, 60 minutes | difficulty medium | frequency medium | reported Aug and Oct 2026 (last asked 1 Oct 2026) | mentions 2

**Source:** a reported Pinterest interview (Oct 2026). A second report from Aug 2026 has only a short summary.

## Problem

Advertisers pay to show ads, and they want to see how those ads perform. Every ad produces three kinds of events. An impression means that a person saw the ad, a click means that the person opened it, and a conversion means that the person later bought something or signed up. Together these events number in the billions each day.

Design the pipeline that takes in these events and serves a reporting dashboard to advertisers. The dashboard needs numbers from the last few minutes and also numbers from far back in time.

The design must cover six points:

1. It takes in events through Kafka or a similar log, and it survives changes to the event schema.
2. It aggregates by advertiser, campaign, ad group, time bucket and audience segment.
3. It has a hot store for recent data and a cold store for long history.
4. It has a query layer. The candidate must choose between counts built in advance and free-form analytical (OLAP) queries.
5. It handles late events and corrections. For example, a conversion may be credited to a click that happened an hour earlier.
6. It has a cost per event that the candidate can defend with arithmetic.

## Examples

The source shows no examples. The data below was made for this bank to pin down the counting rules.

All events belong to advertiser a1 and campaign c1.

| Event | Type | Ad group | User | Segments | Happened at | Received at |
|---|---|---|---|---|---|---|
| i1 | impression | g1 | u1 | s1, s2 | 09:00:10 | 09:00:12 |
| i1 (retry) | impression | g1 | u1 | s1, s2 | 09:00:10 | 09:00:20 |
| i2 | impression | g1 | u2 | s1 | 09:00:30 | 09:00:31 |
| k1 | click on i1 | g1 | u1 | s1, s2 | 09:00:50 | 09:00:52 |
| i3 | impression | g2 | u1 | s2 | 09:01:05 | 09:01:06 |
| i4 | impression | g1 | u3 | s1 | 09:00:40 | 09:07:00 |
| v1 | conversion credited to k1, value 40 dollars | g1 | u1 | s1, s2 | 10:00:50 | 10:00:55 |

This table shows how the row for ad group g1 and minute 09:00 changes over time.

| Dashboard read at | Impressions | Clicks | Conversions |
|---|---|---|---|
| 09:05 | 2 | 1 | 0 |
| 09:30 | 3 | 1 | 0 |
| 10:05 | 3 | 1 | 1 |

This table shows the final numbers for the day.

| Group | Impressions | Clicks | Conversions | Unique users |
|---|---|---|---|---|
| campaign c1 | 4 | 1 | 1 | 3 |
| segment s1 | 3 | 1 | 1 | 3 |
| segment s2 | 2 | 1 | 1 | 1 |

- The example is tiny, so it ignores the 100-user privacy rule in the assumptions.
- The retry of i1 never changes a count.
- The segment rows add up to 5 impressions and 4 users. Both sums are larger than the campaign row, because u1 belongs to two segments.
- The conversion appears in minute 09:00, which is the time of the click. A report by conversion time would show it in minute 10:00.

## Constraints

- The volume is billions of events per day. The source gives no exact rate, event size, freshness target or retention.
- Delivery is at least once, so a replay must not raise a count.
- The candidate must confirm the event source, the query range and the accuracy target before drawing anything. Candidates who drew a memorized design without this check were rejected.
- The answer must take a position on four decisions:
  - The first is the split of work between a stream path and a batch path.
  - The second is which counts are built in advance and which queries go to the data lake.
  - The third is a waiting window for late events against new aggregation at query time. This is the most likely deep dive.
  - The fourth is the daily cost, computed from event rate, event size, copies, retention and price per GB.

## Variants

1. **Ad click aggregator:** Count only ad clicks. This version differs from the common memorized one in two ways.
   - Queries can cover any range up to the last year, so a design for a short recent window is not enough.
   - The events come from an existing logging API. The candidate cannot assume a clean Kafka topic that their team owns.
   - The required features and the scale also differ from the usual template, so the candidate must restate them first.

## Follow-ups

The source names these extensions and likely probes:

1. Advertisers want reports by user group, including unique users. How does the design handle the much larger number of distinct keys?
2. A query covers a full year. How does it stay fast?
3. The source of events is an external logging API. What changes at the front of the pipeline?
4. A conversion arrives one hour after the click. Walk through every step until the dashboard is right.
5. What does the system cost per day, and where does the money go?

These extra probes were written for this bank, and nobody reported them:

6. One advertiser produces 5 percent of all events. What breaks first?
7. The stream job is down for an hour. What do users see, and how does it recover?
8. The segment rows add up to more than the campaign total, and an advertiser reports a bug. What do you say?
9. A new field, such as ad placement, must become a report dimension. How do you add it?
10. How do you prove that the dashboard numbers are right?
11. An advertiser in India wants daily totals. What goes wrong with UTC days?

## Assumptions

- **Main prompt:** The full version with three event types is the main question. The click version is answered as a separate section.
- **Event source:** The team owns the collectors and the log in the main version. In the click version, the team only calls an API that another team owns.
- **Traffic:** The system takes 10 billion events per day. These are about 9.78 billion impressions, 200 million clicks and 20 million conversions. The peak is 4 times the average.
- **Event size:** One event is 400 bytes before compression.
- **Accounts:** There are 100,000 active advertisers, 300,000 active campaigns and 1 million active ad groups per day.
- **Freshness:** Impressions and clicks reach the dashboard within 60 seconds at the 95th percentile. Segment and unique user panels may be 2 hours behind.
- **Query speed:** Common reports return in 500 ms at the 95th percentile, and a one-year report returns in 2 seconds. Free-form queries may take minutes.
- **Query range:** A report covers at most the last 13 months, so a full year always fits. Unique users by segment cover only the last 90 days.
- **Accuracy:** Live counts may be off by a small amount. Counts that the batch path has rebuilt are exact with respect to the events in the raw archive. Unique users are always an estimate.
- **Billing:** Invoices are outside the design. A billing system can read rebuilt counts, and it freezes its own copy.
- **Attribution:** A separate attribution service decides which click or impression gets credit for a conversion. The window is 30 days after the click. This design takes its decisions and later corrections as input.
- **Conversion time:** Conversions are reported at the time of the ad event by default, so results line up with the spend that caused them. Conversion time is stored as a second option.
- **Segments:** The ad server stamps each event with the user's reportable segments at the moment of the impression. A user can be in several segments, and the average is 3.
- **Time zone:** Each ad account has one fixed reporting time zone. Event times are stored in UTC.
- **Privacy:** Advertisers never see one person's data. A segment row is hidden when it covers fewer than 100 users.
