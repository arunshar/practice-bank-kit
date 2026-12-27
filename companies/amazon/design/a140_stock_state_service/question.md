# a140: Distribution-center stock state service

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** SDE II | **Round:** onsite system design, in a four-round virtual loop | **Reported:** Sep 2026 | **Mentions:** 1 (single report) | **Difficulty:** untagged

**Source:** a reported Amazon interview (Sep 2026).

## Problem

Distribution centers send your service a stream of stock updates. Design the service so that it always holds the current stock record for each combination of a location and an item.

The service has these jobs:

1. It takes in stock updates from the distribution centers.
2. It keeps the most recent state of each (location, item) pair.
3. It answers quick lookups for one pair. A lookup returns the quantity, the availability and the time of the last update.
4. It stays correct when an update arrives twice or arrives after a newer one. You must explain the consistency that you promise.
5. It grows with load. You must explain how you partition the data and why.
6. It keeps past changes so that analysts can study them.

The prompt leaves several terms open. Ask about them before you draw anything.

## Examples

The report shows no examples. This small illustration was written for the bank, and it only shows the shape of a lookup.

| Request | Response data |
|---|---|
| Look up location `DC-17`, item `SKU-88` | quantity `40`, available `35`, last update `2026-09-18T10:00:05Z` |
| Look up location `DC-17`, item `SKU-99`, which was never stocked there | not found |

## Constraints

- There are thousands of locations.
- There are millions of items.
- Updates arrive at tens of thousands per second.
- Lookups must be fast. The report gives no latency target and no read rate.
- Behavioral questions came first in the reported round, and their detailed follow-ups cut into the design time. Plan for a design that you can present in 25 to 30 minutes.

## Variants

The report does not say which kind of update the interviewer meant, so prepare both.

- **Absolute snapshots:** Each update states the full stock level of the pair at one moment.
- **Quantity deltas:** Each update states a change, such as minus 3, and the service must add the changes up.

A second choice applies to both kinds. Availability may or may not subtract units that are already reserved.

## Follow-ups

The report lists no separate follow-up questions. Its notes and practice tasks point to these topics, restated here as questions.

1. Are updates snapshots or deltas, and how does the answer change your write path?
2. Where does the version of a pair come from, and why is a wall-clock time not enough to order updates?
3. What happens when two different payloads carry the same version?
4. Why does dropping an older delta lose stock, when dropping an older snapshot is safe?
5. Trace a duplicate, an out-of-order update, and a crash after the state write but before the acknowledgement. Which durable write stops a double application?
6. Why does the delivery guarantee of the message transport not solve this alone?
7. Which partition key do you pick? Name one fix for a hot key and its trade-off.
8. How would you serve a query for a whole location? When does a secondary index pay for itself?
9. How many pairs really exist, given that no location stocks every item?
10. What do you promise a reader about consistency and freshness?
11. How do analysts read history without slowing the lookups, and how does history help you recover?

## Assumptions

These choices resolve the open points. State them aloud and let the interviewer change them.

1. **Update type:** Updates are absolute snapshots by default. The answer also covers deltas in full.
2. **Writer:** The warehouse management system (WMS) of a location is the only writer for that location's pairs.
3. **Version:** The WMS raises a per-pair counter in the same database transaction that changes the stock. An epoch number covers a WMS that is restored from a backup.
4. **Quantity and availability:** Quantity means units on hand. Available means on hand minus the units that the WMS has reserved or put on hold, with a floor of zero.
5. **Customer orders:** A separate order service owns the promise to a customer. This service informs that decision, and it does not reserve stock.
6. **Scale:** The design uses 5,000 locations, 10 million items and about 100,000 stocked items per location. It uses 20,000 updates per second on average and 50,000 at peak.
7. **Reads:** The peak is 200,000 pair lookups per second. The latency target is 20 ms at p99 inside the region.
8. **Freshness:** An update is visible within 2 seconds at p99 after the service accepts it.
9. **History:** The service keeps every accepted update for two years, and analysts accept a delay of about 10 minutes.
10. **Queries:** Version 1 serves one pair or a batch of known pairs. A live listing of a whole location is a later addition.
11. **Region:** Version 1 runs in one region across several availability zones.
