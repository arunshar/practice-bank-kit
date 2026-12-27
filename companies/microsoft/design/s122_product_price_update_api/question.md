# s122: Product price update API with one change per 24 hours

**Metadata:** kind system-design | topic ML system design | role Software Engineer | level SDE2 | round 4 of a hiring event | reported Jul 2026, for an interview in the Apr to Jun 2026 period | mentions 1 | difficulty untagged

**Source:** a reported Microsoft interview (Jul 2026). The trend guide also counts this question once and gives it the keywords API design and consistency.

## Problem

Design a service that lets callers change the price of individual products. One business rule applies to every change. After a product's price changes, that product cannot change price again until 24 hours have passed.

A launch page reads from the same system. It shows the prices of many products at once, it receives heavy traffic, and it must load quickly.

Your answer should cover these points.

1. Define the API that updates a price, and the APIs that read one price or many prices.
2. Explain how the system enforces the 24 hour rule.
3. Give the database schema or the core data model.
4. Keep updates consistent, idempotent and safe when many reads and writes run at the same time.
5. Make the launch page reads fast, and show how they scale.
6. Explain how the cache, the CDN, precomputed data and asynchronous events fit together.
7. Cover monitoring, rate limiting, rollback and failure handling.

## Examples

These payloads are data from the source. The source gives no traffic figures.

A price update looks like this.

```
PUT /products/{productId}/price
{
  "newPrice": 129.99,
  "currency": "USD",
  "effectiveAt": "2026-07-07T10:00:00Z",
  "idempotencyKey": "uuid"
}
```

A bulk read looks like this.

```
POST /prices:batchGet
{ "productIds": ["p1", "p2", "p3"] }
```

The table below is a worked example for the rule. It was written for this bank and is not from the source. All rows concern product p1, and each request asks for an immediate change.

| Time | Request | Expected result |
|---|---|---|
| Day 1, 10:00 | Set 129.99 with key A | 200, version 2 |
| Day 1, 10:01 | Set 129.99 with key A again, as a retry | 200, the same stored response, version 2 |
| Day 1, 15:00 | Set 119.99 with key B | 409, next change allowed on day 2 at 10:00 |
| Day 2, 10:00 | Set 119.99 with key C | 200, version 3 |

## Constraints

- One product can have at most one price change in any 24 hour period.
- The launch page shows a large number of products under high traffic, and its reads need low latency.
- Reads and writes both arrive at a high rate, so concurrent updates to one product must not break the rule.
- The source gives no numbers for products, traffic, latency or allowed staleness. The Assumptions section sets them.

## Variants

- **Short form:** The candidate's own summary is brief. It asks for a price update API with one change per product every 24 hours, then asks how to scale it for a launch page.
- **All products:** The launch page covers the whole catalog and not only a chosen set of products.

## Follow-ups

1. How do you scale the design for the launch page?
2. How do you lower the latency of the launch page?
3. How does the design change when the launch page covers all products?

## Assumptions

| Open point | Choice for this answer |
|---|---|
| Meaning of 24 hours | It is a rolling window measured from the last applied change. It is not a calendar day. |
| Exact boundary | A change is allowed when exactly 24 hours have passed. |
| Clock | The database clock decides. Client and application server clocks are never trusted. |
| Initial price | The price set at product creation does not start the window. |
| Failed attempts | A rejected request does not use up the window. |
| Same price sent again | The service returns 200 with "changed" set to false, and the window does not move. |
| Order of checks | The service checks the idempotency key before the 24 hour rule, so a safe retry gets its first response and not a 409. |
| Missing or past effectiveAt | A missing value means now. A value more than 5 minutes in the past returns 400, and a smaller gap is treated as now. |
| Future effectiveAt | The service stores one pending change per product and applies it at that time. The source does not explain this case. |
| Rule for a scheduled change | The effective time must be at least 24 hours after the last applied change. Other changes return 409 until the pending one is applied or cancelled. |
| Currency | Each product has one price in one fixed currency. A different currency returns 400. |
| Rollback of a mistake | A privileged role may bypass the rule with a written reason. Confirm this with the interviewer, because a strict reading forbids it. |
| Staleness | The launch page may lag by up to 60 seconds in normal operation. Checkout always reads the primary database. |
| Scale | The catalog has 100 million products, and 10% of them change each day. A curated launch has 5,000 products and peaks at 200,000 page views per second. |
| Personal prices | All shoppers see the same price, so a CDN can cache it. |
