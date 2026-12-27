# r024: Package tracking widget for an email inbox

**Metadata:** kind system-design | topic ML system design | roles Software Engineer, also listed as frontend | level applied for Staff | round technical phone screen (60 minutes is the usual length) | reported month Oct 2026 (interview period tagged Jul to Sep 2026) | mentions 1 | difficulty untagged

**Source:** a reported Rippling interview (Oct 2026). A trend guide dated Nov 2026 also lists the title once, with keywords that describe a frontend component. The candidate in the full report did not pass and received no feedback.

## Problem

You work on an email product that resembles Gmail. Many messages in an inbox are about parcels. Design a small widget inside the inbox that tells each user where their current parcels are.

The system has three jobs:

- **Find shipments:** It reads incoming mail, pulls out tracking numbers, and decides which carrier each number belongs to.
- **Show shipments:** The widget lists the user's active shipments. Each entry shows details such as the carrier, the present status, the expected delivery time, and the time of the last update.
- **Stay current:** The widget changes when a new message arrives, when the carrier reports a new status, and when a shipment is delivered or expires.

One constraint shapes the whole design. The feature may add only a very small delay to mail ingestion and to the inbox read.

Your design should explain these areas:

1. **Write path:** Follow a message from arrival through parsing, number extraction and carrier identification.
2. **Read path:** Explain how the widget's data is looked up, combined and returned.
3. **Freshness:** Explain how shipment states stay fresh while both paths stay fast.
4. **Messy input:** Handle repeated emails, several emails about one order, text that only looks like a tracking number, carrier updates that arrive in the wrong order, and the archiving of delivered shipments.
5. **Operations:** Cover storage, indexes, asynchronous work, caching, retries, observability and scaling.

## Examples

The report gives no examples. The data below is invented for practice, and the tracking numbers are fake.

```text
Mail for user U1
  09:00  M1  from shop.example       "Order 5512 confirmed"          no tracking number
  12:00  M2  from shop.example       "Order 5512 shipped"            FAKE-A-001, carrier A
  12:00  M2  delivered to the pipeline a second time
  12:05  M3  from carrier-a.example  "Your parcel is on its way"     FAKE-A-001
  12:30  M4  from shop.example       "Order 5512, second parcel"     FAKE-B-777, carrier B
  13:00  M5  from bank.example       "Reference 400012345678"        looks like a number of carrier C

Carrier A events for FAKE-A-001, in arrival order
  event time 14:00  OUT_FOR_DELIVERY  ETA 18:00
  event time 09:30  IN_TRANSIT        ETA 20:00     (late arrival of an older scan)
  event time 17:10  DELIVERED

Expected widget after all the events
  carrier A  DELIVERED at 17:10       one row, linked to M2 and M3
  carrier B  status from carrier B    a separate row, same order 5512
  no row for M5
```

## Constraints

- The prompt gives no request rate, data volume, service level or carrier API limit. You may state reasonable assumptions.
- Extra latency on mail ingestion and on the widget read must stay small.
- Carriers are outside systems. The design cannot assume that they are fast, always up, or consistent with each other.

## Variants

1. **Full-stack or backend form:** This is the full report. It centers on the event pipeline, the stored view and freshness.
2. **Frontend form:** The trend guide describes the question as a frontend component for tracking packages inside the inbox. Only the title and the keywords are known. Expect component structure, client state, loading and error states, live updates and accessibility.

## Follow-ups

The report lists no separate follow-ups beyond the discussion areas in the problem. The questions below are likely probes that I wrote.

1. A carrier's API is down for three hours. What does the user see?
2. A carrier webhook is lost. How do you find out?
3. Two users receive the same tracking number. Do you poll twice?
4. A carrier reuses an old tracking number. What breaks?
5. A scam email contains a fake tracking link. How do you protect the user?
6. The user deletes the email that created the shipment. What happens to the widget?
7. How do you launch for users who already have shipping mail in the inbox?
8. How do you measure extraction quality without letting staff read private mail?
9. One warehouse scan updates a million parcels at once. What happens?

## Assumptions

Each item settles a point that the report leaves open.

- **Scale:** I assume 200 million mailboxes, 100 million daily users, 40 delivered messages per mailbox per day, and 20 million new shipments per day.
- **Added latency:** Mail delivery waits for nothing new. The widget read has a p99 budget of 50 ms on the server, and the message list never waits for it.
- **Freshness:** A new shipment appears within 30 seconds of the email at p95. A webhook update appears within 10 seconds at p95. Polled shipments follow a schedule that depends on their state.
- **Consistency:** Eventual consistency is acceptable for the widget. A user's own dismissal must be visible to that user at once.
- **Active:** A shipment is active from its first confident sighting, or from carrier validation when the match is uncertain, until 24 hours after delivery. It expires after 30 days without a carrier event.
- **Orders:** The widget tracks shipments. An order email with no tracking number creates no row, but its order number helps to group later shipments.
- **Carriers:** About 70% of shipments have webhooks, directly or through an aggregator. The other 30% need polling.
- **Mail scope:** Spam is never parsed. Attachments and OCR are left for a later version.
- **Consent:** The user can turn the feature off, and turning it off deletes the derived data.
- **Ownership:** The mail store, mail delivery and the client sync channel already exist.
- **Form asked:** The answer covers the full-stack form first and gives the frontend form its own deep dive.
