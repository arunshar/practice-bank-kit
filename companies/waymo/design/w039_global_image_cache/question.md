# w039: Global service for small images

**Metadata:** kind system-design | topic nearest available topic, because no id covers general system design | roles SWE | level not stated | round onsite system design | reported Jul 2026 | mentions 1 | difficulty hard

**Source:** a reported Waymo interview (Jul 2026)

## Problem

You are asked to design a worldwide service that returns small images to clients. Users sit in several regions, and together they send hundreds of thousands of image requests per second. All images live in one database.

Your design must cover these points:

1. Reads must be fast, and you must name each cache layer that a read passes through.
2. An image can be replaced in the database at any time. You must say how caches learn about the change or refresh themselves.
3. A reader may receive the old image for a short time after a change.
4. You must explain what happens when the database fails, and what happens when each cache layer fails.

## Examples

The source gives no example inputs or outputs.

## Constraints

- Traffic is hundreds of thousands of image requests per second, spread over several regions.
- There is exactly one backing database. You may not replace it or redesign the source of truth.
- Brief staleness after an update is allowed. The source does not say how brief.
- The source does not state the image size, the catalog size, the update rate or a latency target. Ask about them.

## Variants

The source reports no variants.

## Follow-ups

1. What is the longest time that a reader can see an old image? Give a formula and a number.
2. What happens to freshness and to origin load when you make the TTL longer or shorter?
3. How does allowing brief staleness help read latency and protect the database?
4. How do you stop a cold edge or a flushed cache from flooding the database?
5. Walk through one failure at the edge, one at the regional tier and one at the database. What does the user see in each case?
6. Can you draw the read path and the update path on one diagram and explain both in less than three minutes?

## Assumptions

The source leaves these points open. Each line states the choice that `answer.md` uses.

1. **Peak traffic:** The peak is 500,000 requests per second, measured where requests reach the edge. Requests that a client cache answers are not counted.
2. **Regions:** There are 5 regions with equal load and 50 edge sites. The database sits in one of the regions.
3. **Image size:** The average image is 20 KB, and the service rejects images above 100 KB.
4. **Catalog:** There are 50 million images, which is 1 TB of image bytes.
5. **Updates:** The service receives 50 updates per second at peak.
6. **Staleness:** The target is that no reader sees an old image more than 60 seconds after the update commits, while the system is healthy.
7. **Staleness in a failure:** During a database outage, an old image is better than an error. Cached images may be served for up to 24 hours.
8. **Database capacity:** The database can safely serve 2,000 image reads per second. This number is invented for the exercise, and a real design would measure it.
9. **Single database:** The design adds no database replicas and no second place that accepts writes. Caches are allowed because they can be rebuilt from the database.
10. **Database standby:** Failover inside the database product is the database owner's concern. The design must survive the database being fully unavailable.
11. **Access:** Images are public to any client that holds the image id. Writers must be authenticated.
12. **Processing:** The service returns stored bytes. It does not resize or convert images.
