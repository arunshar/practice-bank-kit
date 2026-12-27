# s122 answer: Product price update API with one change per 24 hours

**Short version:** The primary database enforces the 24 hour rule inside one transaction on one product row. The same transaction writes history and an outbox event. Events refresh Redis and precomputed launch page bundles, and a CDN serves those bundles. Checkout ignores every cache and reads the primary database.

**Clarify:**

I would ask these questions first, and I state the default that I use if the interviewer has no preference.

1. Is the window rolling, or is it a calendar day? I assume a rolling 24 hours from the last applied change.
2. Can a caller schedule a future price? I assume yes, with one pending change per product.
3. How stale may the launch page be? I assume 60 seconds in normal operation, and zero staleness at checkout.
4. May an administrator fix a wrong price inside the window? I assume yes, with a special role and an audit record.
5. Does price depend on the shopper or the region? I assume one public price per product.
6. How large are the catalog and the launch? I assume 100 million products, a 5,000 product launch, and 200,000 page views per second at peak.

The targets are 50 ms at p99 for a CDN hit, 100 ms at p99 for a bulk read, and 300 ms at p99 for an update. Reads need 99.99% availability, and updates need 99.9%.

**Scale:**

All inputs below are assumptions, and the arithmetic follows from them.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average updates | 100M x 10% / 86,400 s | about 116 per second |
| Peak updates | 116 x 20 | about 2,300 per second |
| Highest sustained rate the rule allows | 100M / 86,400 s | about 1,157 per second |
| Current price rows | 100M x 200 bytes | 20 GB |
| History | 10M per day x 250 bytes | 2.5 GB per day, about 0.9 TB per year |
| Redis data | 100M x 150 bytes | 15 GB, or 30 GB with one replica |
| Launch lookups with no precomputation | 200,000 pages x 100 prices | 20M per second |
| Launch bundles | 5,000 products / 100 per bundle | 50 bundles |
| Bundle size | 100 x 80 bytes | 8 KB before compression |
| Edge bandwidth | 200,000 x 8 KB | 1.6 GB per second, about 13 Gbps |
| Requests from edge to shield | 200 sites x 50 bundles / 10 s | 1,000 per second |
| Requests from shield to origin | 10 shields x 50 bundles / 10 s | 50 per second |

Two facts shape the design. The rule caps the average write rate, so writes are modest. Precomputed bundles turn 20 million lookups per second into about 50 origin requests per second.

**API:**

```
PUT /v1/products/{productId}/price
{ "newPrice": 129.99, "currency": "USD",
  "effectiveAt": "2026-07-07T10:00:00Z", "idempotencyKey": "uuid" }

200 { "productId": "p1", "price": "129.99", "currency": "USD", "version": 8,
      "changed": true, "nextChangeAllowedAt": "2026-07-08T10:00:00Z" }
```

| Status | Meaning |
|---|---|
| 200 | The change was applied, or the price was already equal to the requested value. |
| 202 | The change was accepted for a future effectiveAt. |
| 400 | The price, currency or timestamp is invalid. |
| 403 | The caller may not change this product. |
| 404 | The product does not exist. |
| 409 | The product changed within 24 hours, or a pending change exists. The body holds an error code and, for the window case, nextChangeAllowedAt. |
| 422 | The same idempotency key arrived with a different body, or the change is large enough to need approval. |
| 429 | The caller passed its rate limit. The response has a Retry-After header. |

The other endpoints are below.

```
GET    /v1/products/{id}/price              one price
POST   /v1/prices:batchGet                  up to 200 ids, returns prices[] and missing[]
DELETE /v1/products/{id}/price/pending      cancels a scheduled change
POST   /v1/products/{id}/price:rollback     privileged, needs a reason
POST   /v1/prices:batchUpdate               returns 202 and a job id, with one result per item
GET    /v1/launches/{id}/bundles/{n}        precomputed prices, cached by the CDN
```

The bulk update is not atomic across products. One product inside its window must not block the other items. The service parses money as a decimal and stores integer minor units, because floating point cannot represent 129.99 exactly.

**Data model:**

All transactional tables use product_id as the shard key, so one product's transaction stays on one shard.

```sql
CREATE TABLE product_price (
  product_id       TEXT PRIMARY KEY,
  merchant_id      TEXT NOT NULL,
  price_minor      BIGINT NOT NULL CHECK (price_minor >= 0),
  currency         CHAR(3) NOT NULL,
  version          BIGINT NOT NULL,
  last_changed_at  TIMESTAMPTZ,          -- NULL until the first change
  pending_minor    BIGINT,
  pending_at       TIMESTAMPTZ,          -- indexed for the scheduler
  updated_by       TEXT NOT NULL
);

CREATE TABLE product_price_history (     -- append only, partitioned by month
  product_id TEXT, version BIGINT, old_minor BIGINT, new_minor BIGINT,
  currency CHAR(3), changed_at TIMESTAMPTZ, changed_by TEXT,
  change_type TEXT,                      -- NORMAL, SCHEDULED, ROLLBACK
  reason TEXT, idempotency_key TEXT, job_id TEXT,  -- job_id is set for bulk updates
  PRIMARY KEY (product_id, version, changed_at)    -- includes the partition column
);

CREATE TABLE price_idempotency (         -- kept for 7 days
  product_id TEXT, idempotency_key TEXT, request_hash TEXT,
  response JSONB, created_at TIMESTAMPTZ,
  PRIMARY KEY (product_id, idempotency_key)
);

CREATE TABLE price_outbox (
  event_id UUID PRIMARY KEY, product_id TEXT, version BIGINT,
  payload JSONB, created_at TIMESTAMPTZ
);
```

The read side holds two derived copies. Redis maps `price:{product_id}` to price, currency, version and change time. Object storage holds the launch bundles. Both copies can be rebuilt from product_price.

**Architecture:**

```
WRITE PATH
 admin or merchant
      |
 API gateway (auth, rate limit)
      |
 Price service ----> Primary DB, sharded by product_id
      ^               [price + history + idempotency + outbox]
      |                         |
 Scheduler                 Outbox relay
 (due pending rows)             |
                          Event bus, keyed by product_id
                            |                  |
                     Cache updater       Bundle builder
                            |                  |
                          Redis          Object storage --> CDN purge
READ PATH                   |                  |
 launch page  --> CDN edge --> CDN shield ------+
 product page --> Read service --> Redis --> DB replica on a miss
 checkout     --> Price service --> Primary DB
```

The write path and the read path scale separately. This split is called CQRS, which means that commands and queries use different models. On Azure, natural choices are Front Door for the CDN, Event Hubs for the bus, a managed Redis cache, and a sharded relational database.

**Deep dives:**

**1. Enforcing the rule:** One database transaction does all the work.

```sql
BEGIN;   -- READ COMMITTED
-- 1. Claim the key. A concurrent duplicate waits here until the first commits.
INSERT INTO price_idempotency (product_id, idempotency_key, request_hash, created_at)
VALUES (:pid, :key, :hash, now()) ON CONFLICT DO NOTHING;
-- 0 rows: read the stored row. Same hash returns the stored response,
-- and a different hash returns 422.

-- 2. Lock the product row and read the old price.
SELECT price_minor, currency, version, last_changed_at, pending_at
FROM product_price WHERE product_id = :pid FOR UPDATE;
-- Return 404, 400, pending 409 or the unchanged 200 from this row.

-- 3. Apply the change. The rule stays in the WHERE clause.
UPDATE product_price
SET price_minor = :new, version = version + 1,
    last_changed_at = clock_timestamp(), updated_by = :caller
WHERE product_id = :pid AND pending_at IS NULL
  AND (last_changed_at IS NULL
       OR last_changed_at <= clock_timestamp() - INTERVAL '24 hours');
-- 0 rows: roll back and return 409.

-- 4. Insert the history row and the outbox row, then store the response.
COMMIT;
```

- Two different requests for one product queue on the row lock. The second one sees the new last_changed_at and gets 409.
- The key check runs first. If the 24 hour check ran first, a client that lost the first response would retry and get a false 409.
- In PostgreSQL, `now()` returns the start time of the transaction. A change that waited 2 seconds for the lock would then record a time 2 seconds too early, and the next change could come slightly before 24 hours. `clock_timestamp()` reads the real time after the lock is held.
- A 409 rolls back the key claim, so the same key can succeed after the window opens.
- The NULL case needs its own test. A plain comparison with NULL is not true in SQL, so a new product could never change price.
- Redis with a 24 hour expiry is a poor place for this rule. A failover can lose the key, and the product could then change twice.
- A 2 second lock timeout keeps a stuck transaction from blocking the others.

**2. Scheduled changes:** A future effectiveAt writes pending_minor and pending_at on the same row, under the same lock. The service accepts it only if pending_at is at least 24 hours after last_changed_at. A scheduler scans each shard for due rows every second with `FOR UPDATE SKIP LOCKED`. It applies each change, clears the pending fields, and writes history and outbox rows in one transaction. Several scheduler workers can run safely, because a cleared row no longer matches. The window restarts at the actual apply time, so a late scheduler never shortens the gap. The apply statement repeats the 24 hour condition. A privileged rollback also cancels any pending change, because that change could now fall inside the new window. If 5,000 launch prices share one time, each of 8 shards applies about 625 rows.

**3. Getting changes to the caches:** Writing to the database and then to the bus can lose an event if the process dies between the two steps. The outbox row commits with the price, and the relay retries until the bus accepts it. Delivery is at least once, so consumers will see duplicates. The cache updater runs a small Redis script that writes only when the incoming version is higher than the stored version. A cache fill after a miss uses the same script, so a slow reader cannot replace version 8 with version 7. Keys also expire after about one hour with random jitter, which repairs a missed update.

**4. Fast launch page:** The page separates slow content from prices. Titles and images have long cache times. Prices live in bundles of 100 products, and the builder groups each bundle's changes for up to 5 seconds before it rebuilds.

```
Cache-Control: max-age=5, s-maxage=10, stale-while-revalidate=30, stale-if-error=300
```

- The builder writes the bundle and then purges its CDN address, so most changes appear within about 10 seconds.
- If the purge fails, the worst case is about 5 s of building, 10 s at the edge, 30 s of revalidation and 5 s in the browser. The total is about 50 s, which fits the 60 s limit if the event pipeline adds only a few seconds. The sum also assumes that the edge and the browser honor the Age header from the shield. Without it, each cache layer restarts the clock and the bound no longer holds.
- The CDN merges concurrent misses for one bundle into one origin request. This stops a stampede when an entry expires.
- The team builds and warms every bundle before launch, and it load tests the page at twice the expected peak.
- The first screen's bundle is placed in the HTML, so the browser needs no extra round trip for it. That HTML then uses the same short cache times.

**5. Checkout correctness:** The displayed price is a hint. Checkout reads the primary database and compares the version that the client saw. If the versions differ, the shopper confirms the new price. A signed quote that holds the price for 15 minutes is an option if the business wants to honor the displayed price.

**Trade-offs:**

| Decision | Benefit | Cost | When I would switch |
|---|---|---|---|
| Rule in the relational database | The check and the write are atomic. | One product's writes are serial. | I would use a key-value store with conditional writes if the team already runs one at this scale. |
| Eventual consistency on the launch page | Traffic barely reaches the origin. | A shopper may see an old price for up to a minute. | I would shorten the times if the law or the business requires it. |
| Purge plus short cache times | Freshness is good, and a lost purge heals itself. | The CDN refetches unchanged bundles. | I would use only cache times if purges were costly or limited. |
| Outbox relay | No committed change loses its event. | It adds a table and a relay to operate. | Change data capture on the price table can replace a custom relay. |
| One pending change per product | The rule is easy to check. | Merchants cannot queue several changes. | I would add a schedule table and check both neighbors in time. |
| Bundles of 100 products | There are few requests, and compression works well. | One change rebuilds 100 prices. | I would use smaller bundles if prices changed often. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Client times out after the commit | The client does not know the result. | It retries with the same key and gets the stored response. |
| Primary database fails | Updates stop for that shard. | A synchronous replica in another zone takes over. Cached reads continue. |
| A whole region is lost | Asynchronous copies may miss the last few seconds. | A person approves the failover, and a job then compares history across regions. |
| Redis shard fails | Misses move to database replicas. | A replica takes over. The read service merges duplicate misses and limits database concurrency. |
| Bus or relay stops | Prices grow stale on the page. | The outbox keeps the events. Alerts fire on the age of the oldest row. |
| Bundle builder fails | Bundles stop changing. | The CDN serves the last good copy, and the builder rebuilds from the database. |
| Bad price is published | Shoppers see a wrong price. | A privileged rollback writes the old price as a new version. |
| Bad bulk job | Many prices are wrong. | An operator stops the job and rolls back by its job id. |

**Rollback:** A rollback never deletes history. It adds a new version with the earlier price, a reason and the operator's name. It also restarts the 24 hour window. If the business forbids this bypass, the safe action is to take the product off sale until the window opens.

**Rate limiting:** The gateway uses a token bucket per merchant, for example 50 updates per second with a burst of 500. It limits reads per client at the edge. Bulk jobs run in a separate queue, so they cannot starve single updates. A change of more than 50% needs approval, which catches a misplaced decimal point.

**Monitoring:** These signals matter most.

- The end-to-end delay runs from commit to a visible price. A probe reads the public page, and an alert fires when p99 passes 60 seconds.
- The oldest unsent outbox row and the consumer backlog show a stuck pipeline.
- Update counts by status show the 409, 422 and 429 rates. A jump in 409 often means a client has a retry bug.
- The CDN and Redis hit ratios warn of a coming load spike on the database.
- Database p99 latency, lock waits and overdue pending changes show write trouble.
- A daily query searches history for two normal or scheduled changes less than 24 hours apart. The expected count is zero.
- A reconciler samples products and compares versions in the database, Redis and the bundles.

**Follow-ups:**

1. **How do you scale it for the launch page?** I stop reading prices per product. The builder writes 50 bundles, the CDN serves them, and the origin sees about 50 requests per second. More shoppers add load to the edge and almost none to the database.
2. **How do you lower the latency?** I serve from the nearest edge site, warm the bundles before launch, and place the first bundle in the HTML. The browser loads later bundles as the shopper scrolls. I measure p99 by region, because a global average hides distant users.
3. **What if the page covers all products?** One response cannot hold 100 million prices. At 100 products per bundle there are 1 million bundles, or about 8 GB, so storing them is cheap.
   - The page uses cursor pagination, and each category has its own list of bundles.
   - Bundle membership is stable and does not depend on price, so one price change rebuilds one bundle for each list that holds the product.
   - Only popular bundles are warmed. The read service builds the others on the first request, and the CDN then caches them.
   - Sorting or filtering by price uses a search index that consumes the same events. The index supplies the product ids, and the read service supplies the displayed price.
4. **What if each region has its own price?** The key becomes (product_id, market_id), and the rule applies per pair. The bundle address includes the market.
5. **What if prices are personal?** The CDN still caches the page layout and the base prices. A separate uncached bulk call fetches the shopper's offers.
6. **How do you test the rule?** I send 100 parallel updates for one product, each with its own key and its own new price, and expect one 200 and 99 responses of 409. The prices must differ, because a request that matches the current price returns an unchanged 200. I repeat the test with one shared key and expect 100 identical 200 responses. An injected clock tests one second before 24 hours, exactly 24 hours and the NULL case.
7. **Why not let the event bus put updates in order?** The caller needs an immediate yes or no. A queue would accept the request first and reject it later.

**What a strong answer shows at each level:**

- **SDE2, the reported level:** The candidate gives a clear API, a working schema and one atomic update for the rule. They add an idempotency key, a bulk read, a cache and a CDN without much help. They explain what a shopper sees when the cache is stale.
- **Senior:** The candidate also puts the key check before the window check and explains why. They use an outbox and versioned cache writes, set a staleness budget with numbers, and handle scheduled changes and rollback.
- **Principal:** The candidate questions the rule itself, including who may override it and which price the law or the business must honor. They plan for region loss, migration, cost and ownership between the pricing, catalog and checkout teams. They also define the audit that proves the rule holds.
