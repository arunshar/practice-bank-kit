# i035 answer: Design single and bulk merchant catalog updates

**Short version:** Both paths call the same versioned write on one partitioned catalog store. Every field stores an order stamp, which records when the merchant asked for the current value. All rows of a bulk job carry the time when the job started, so a late or repeated bulk row can never replace a newer single update. Bulk work is cut into small chunks with leases, and a scheduler limits its write rate. Images use a separate pool, and an image goes live only if the product still wants that exact revision.

All service rates below are assumptions that I would check with a load test. The traffic and size inputs come from the question.

**Clarify:**

I would ask these questions first, and I state my default for each.

1. When a single update and a bulk update disagree, who wins? I assume the newest merchant intent wins for each field.
2. May a job finish with some failed rows? I assume yes, with a file that lists the failures.
3. Does a whole-catalog file delete products that are missing from it? I assume no, unless the merchant asks for replace mode.
4. How fresh must price and stock be for readers? I assume 5 seconds at p99 for single updates. An image may take up to 1 hour.
5. Does the 100,000 writes per second include bulk rows? I assume it covers single calls only.
6. Do we store absolute stock or stock changes? I assume absolute values.

The targets are 200 ms at p99 for a single write and 50 ms at p99 for a read. A job must survive the loss of any worker.

**Scale:**

Attributes:

| Quantity | Arithmetic | Result |
|---|---|---|
| Attribute data | 1B x 1 KB | 1 TB |
| With indexes and three copies | 1 TB x 2 x 3 | 6 TB |
| Average catalog | 1B / 50,000 | 20,000 products per merchant |
| Peak single write traffic | 100,000 x 1 KB | 100 MB/s |
| Read traffic | 100,000 x 1 KB | 100 MB/s |
| Total write capacity needed | 100,000 single + 30,000 bulk rows | 130,000 per second |
| Load on each of 64 primaries | 130,000 / 64 | about 2,030 per second |
| Use, if one primary handles 4,000 per second | 2,030 / 4,000 | 51% |
| Reads that miss a cache with a 90% hit rate | 100,000 x 10% | 10,000 per second |

The data is small, at about 31 GB per primary with indexes. The write rate decides the number of primaries.

Bulk jobs:

| Quantity | Arithmetic | Result |
|---|---|---|
| Rows in the worst case | 100 jobs x 500,000 | 50 million |
| File data | 50M x 1 KB | 50 GB, or 500 MB per job |
| Chunks of 1,000 rows | 50M / 1,000 | 50,000, or 500 per job |
| Time to finish at peak traffic | 50M / 30,000 per second | about 28 minutes |
| Time to finish in quiet hours | 50M / 100,000 per second | about 8 minutes |
| Worker slots at peak | 30,000 / 2,000 rows per second per slot | 15 |

Fifteen slots are enough at peak. The store is the limit, so adding more workers would only overload it.

Images:

| Quantity | Arithmetic | Result |
|---|---|---|
| Originals | 1B x 500 KB | 500 TB |
| Resized copies, at 150 KB for all sizes | 1B x 150 KB | 150 TB |
| Daily changes, if 1% change | 10M / 86,400 | about 116 per second, or 58 MB/s |
| Processor need at 0.5 core-seconds each | 116 x 0.5 | 58 cores |
| Images in 100 jobs, if 5% of rows have one | 50M x 5% | 2.5 million |
| Time for those on 400 cores | 2.5M x 0.5 / 400 | about 52 minutes |
| Time if every row has a new image | 50M x 0.5 / 400 | about 17 hours |

The last row shows why images need their own pool. A burst of images takes hours, and a price change must not wait behind it.

**API:**

```
PUT /products/{id}
Idempotency-Key: r1            the client's request_id
If-Match: "41"                 optional, asks for a strict version check
{ "price": "15.00", "currency": "USD", "stock": 12 }

200 { "id": "p1", "version": 42 }
```

| Status | Meaning |
|---|---|
| 200 | The change is saved. A true retry returns the same stored body. |
| 400 | A field is invalid. |
| 403 or 404 | The merchant does not own the product, or it does not exist. |
| 412 | The If-Match version is old. The client must read again. |
| 422 | The same request_id arrived with a different body. |
| 429 | The merchant is over its rate limit. The response has Retry-After. |

The service looks up the request_id before it checks If-Match. Otherwise a retry of a saved change would get a 412, because the first attempt already raised the version.

```
POST /bulk-jobs                       { "mode": "merge", "webhook_id": "w1" }
                                      -> 201 { job_id, upload_url }
PUT  <upload_url>                     the CSV goes straight to object storage
POST /bulk-jobs/{job_id}/start        { "sha256": "..." }  -> 202
GET  /bulk-jobs/{job_id}              state and counts
GET  /bulk-jobs/{job_id}/failures     presigned link to a CSV of failed rows
POST /bulk-jobs/{job_id}/cancel       stops the chunks that have not started
POST /products/{id}/images            -> 201 { image_rev, upload_url }
POST /products/{id}/images/{image_rev}/complete   -> 202
DELETE /products/{id}/images/{image_rev}
GET  /products/{id}                   attributes and live image addresses
GET  /products/{id}/history?cursor=
```

A status response looks like this.

```
{ "job_id": "J1", "state": "RUNNING", "rows_total": 500000, "rows_done": 320000,
  "applied": 318900, "superseded": 700, "failed": 400,
  "images_pending": 15200, "percent": 64 }
```

"Superseded" means that a newer update already owned every field that the row wanted to change. It is a normal result and not an error. The counts add up: 318,900 + 700 + 400 = 320,000.

The create call for a job also accepts an idempotency key, and `start` can be repeated safely.

**Data model:**

I would use a sharded relational database, such as MySQL or PostgreSQL behind a routing layer. These needs drive the choice.

- Nearly every access uses a product key.
- One write must change the product, the retry record, the history and the event together. That is a small transaction on one shard.
- The write needs a condition on each field.
- Merchants need isolation, and most merchants fit on one shard.

A key-value store with conditional writes and a change stream also works. I would pick it if the team already runs one at this scale. A search index serves filters, because the main store should not scan by category.

```sql
CREATE TABLE product (
  merchant_id BIGINT, sku_hash BINARY(12),     -- product_id = both parts
  sku TEXT, version BIGINT,                    -- version rises on each real change
  price_minor BIGINT, currency CHAR(3), stock BIGINT,
  title TEXT, description TEXT, custom JSON,
  stamps JSON,            -- field -> (time in microseconds, job_id, row)
  deleted BOOLEAN, updated_at TIMESTAMP,
  PRIMARY KEY (merchant_id, sku_hash)
);
CREATE TABLE product_image (
  merchant_id BIGINT, sku_hash BINARY(12), slot INT,
  desired_rev TEXT, desired_stamp TEXT, original_key TEXT,
  live_rev TEXT, state TEXT,                   -- PENDING, LIVE, FAILED
  change_no BIGINT NOT NULL DEFAULT 0,         -- rises on each publish
  PRIMARY KEY (merchant_id, sku_hash, slot)
);
CREATE TABLE request_dedupe (                  -- kept for 24 hours
  merchant_id BIGINT, sku_hash BINARY(12), request_id VARCHAR(128),
  body_hash TEXT, response JSON,
  PRIMARY KEY (merchant_id, sku_hash, request_id)
);
CREATE TABLE product_history (                 -- append only
  merchant_id BIGINT, sku_hash BINARY(12), version BIGINT,
  changes JSON,                                -- old value, old stamp, new value
  source TEXT,                                 -- request_id, or job_id and row
  PRIMARY KEY (merchant_id, sku_hash, version)
);
CREATE TABLE outbox (event_id BIGINT PRIMARY KEY, product_key TEXT,
  version BIGINT, lane TEXT, payload JSON);

-- Job database, partitioned by job_id
CREATE TABLE bulk_job (job_id VARCHAR(64) PRIMARY KEY, merchant_id BIGINT, state TEXT,
  object_key TEXT, object_version TEXT, order_ts BIGINT, rows_total BIGINT);
CREATE TABLE bulk_chunk (job_id VARCHAR(64), chunk_no INT, first_row BIGINT,
  byte_start BIGINT, byte_end BIGINT, state TEXT, lease_token TEXT,
  lease_until TIMESTAMP, attempts INT, applied INT, superseded INT, failed INT,
  result_key TEXT, PRIMARY KEY (job_id, chunk_no));
```

- The product id holds the merchant id and a 96-bit hash of the SKU. The router can find the shard from the id alone, and creating the same SKU twice gives the same id.
- A deleted product stays as a marker with its stamps for 30 days. Jobs may live for at most 7 days, so an old bulk row cannot bring the product back.
- Retry records are not small. An average of 10,000 single writes per second makes 864 million records a day, or about 173 GB at 200 bytes. I keep one table for each day and drop a whole table once all its rows are older than 24 hours. A lookup checks the tables for today and yesterday while it holds the product row lock.

**Architecture:**

```
 SINGLE PATH (synchronous)
 merchant -> API gateway -> Catalog write service ----------+
             auth, limits                                   |
                                                            v
 BULK PATH (asynchronous)                          versioned write library
 merchant -> Job API -> job DB                              |
    |                     |                                 v
    +-> object storage    v                         Catalog store, 64 primaries
          CSV file --> Splitter -> bulk_chunk       product + dedupe + history
                                      |             + outbox in one transaction
                                      v                     |
                              Fair scheduler                v
                       merchant and shard limits       Outbox relay
                                      |                 |          |
                                      v            single lane  bulk lane
                              Bulk workers              |          |
                     (use the same write library)       +----+-----+
                                                             v
 IMAGE PATH (low priority)                        cache, search index, ads catalog
 originals -> image queue -> resize pool -> resized copies -> CDN
                                  |
                                  +-> conditional publish in product_image

 READ PATH
 pin and ads services -> cache -> store replicas on a miss
```

1. **Single write:** The service checks the request and runs one transaction on the primary. It returns after the commit reaches a second copy.
2. **Bulk write:** The merchant uploads the file directly to object storage, so API servers never carry 500 MB. The start call records the exact object version and queues a "bulk job ready" message.
3. **Splitting:** The splitter reads the file once and writes chunk rows with byte ranges and row numbers. A CSV field can contain a line break inside quotes, so cutting the file at arbitrary bytes would be wrong. At 100 MB/s, one pass over 500 MB takes 5 seconds.
4. **Chunks:** A worker takes a lease on a chunk, validates its rows, and writes in batches of 100 rows per shard. It then stores a result file and marks the chunk done.
5. **After the commit:** The relay sends outbox events to the cache, the search index and the ads catalog. Consumers keep the highest version that they have seen, so repeated or reordered events are harmless.

**Deep dives:**

**1. Retry identity and write order are different problems:** The retry identity answers "have I already done this operation?" The order stamp answers "is this operation newer than the current value?" A design needs both.

These are the keys for the cases in the question.

| Operation | Key | Result |
|---|---|---|
| Single call | (m1, p1, r1) | It applies. |
| Two retries of that call | (m1, p1, r1) both times | Both return the stored response. |
| A later update to p1 | (m1, p1, r2) | It applies, because the key is new. |
| Row 7 of job J1 | (m1, J1, 7) | It applies. |
| Row 8 of job J1, also for p1 | (m1, J1, 8) | It applies and wins over row 7. |
| Row 7 again after a crash | (m1, J1, 7) | Nothing changes. |

A key of only the product id would wrongly drop r2. A key of only the job id would drop row 8.

**2. The order stamp:** A stamp has three parts, (time, job id, row number), and stamps compare from left to right. The job id only breaks a tie between two jobs that start in the same microsecond.

- A single update uses `max(now, newest stamp among the touched fields + 1)` as its time, with an empty job id and row number 0. The service computes it while it holds the row lock. A new single call therefore always beats the values that are already stored.
- Every row of a job uses `(order_ts, job_id, row_number)`. The system fixes order_ts once, when the job starts.

```
apply(row, op):                          # inside the transaction, row is locked
  won = []
  for field, value in op.fields:
    if op.stamp > row.stamps[field]:     # an equal stamp is a retry
      row[field], row.stamps[field] = value, op.stamp
      won.append(field)
  if won: version += 1, write history, write outbox
  return "applied" if won else "already applied or superseded"
```

An equal stamp on a bulk row means that an earlier attempt committed it, so the worker counts it as applied. The stamp makes bulk retries safe without 50 million retry records. This works only because every value is absolute. A relative change such as "minus 3" would also need a stored retry record.

If a newer update lands between the first attempt and the retry, the retry sees higher stamps and reports "superseded". The data is still right, and only the label differs. The history row holds the job id and row number if a merchant asks.

**3. The race, step by step:** This is Exercise A. J1 starts at 10:00:00.

| Event | Price | Description | Reason |
|---|---|---|---|
| J1 starts | 20.00 | Blue mug | No row has been applied. |
| r1 sets 15.00 at 10:00:30 | 15.00 | Blue mug | The price stamp becomes 10:00:30. |
| r1 arrives again | 15.00 | Blue mug | This is a true retry, so the stored response returns. |
| Row 7 at 10:01:00 | 15.00 | Blue ceramic mug | The row's stamp is 10:00:00. It loses on price and wins on description. |
| Row 7 again | 15.00 | Blue ceramic mug | This is a true retry. The description stamp is equal, so nothing changes. |
| r2 sets 16.00 | 16.00 | Blue ceramic mug | This is a new operation. |

A rule based on arrival at the database would set the price back to 18.00 at 10:01:00. The merchant would see an old price return without a warning. One version for the whole row would avoid that, but it would also throw away the new description.

**4. Clocks:** The stamps come from different servers, so clock error matters when a job starts close to a single call. Assume that every clock is within 10 ms of true time.

- The Job API sets order_ts to its local time plus 20 ms. This is later than the stamp of any single call that finished before the start.
- The API then waits 50 ms before it answers 202. After that, every server's clock has passed order_ts, so any later single call gets a higher stamp.

The wait costs nothing that a merchant would notice. If a server's clock error grows past the limit, the server stops taking writes. A counter for each merchant is an alternative with no clock assumption, but every write of a busy merchant would then wait on one row.

If a single call and a job start overlap, neither came first. The stamps still give one fixed result on every retry.

**5. Partial failure and retries:**

- **Bad rows:** A row with an invalid price goes into the result file with its row number, SKU, error code and message. The other rows continue. The merchant can fix the failure file and upload it as a new job.
- **Bad file:** A missing header or wrong encoding fails the job before any write. If more than half of the first 10,000 rows are invalid, the job also stops, because the file probably has the wrong format.
- **Temporary errors:** The worker retries with exponential backoff and random jitter. After five failed attempts, the scheduler splits the chunk into smaller ones to isolate the row that causes the failure. That row is then marked failed.
- **Dead worker:** Its lease expires, and another worker repeats the chunk. The stamps make the repeat safe.
- **Slow worker that wakes up late:** Its rows are safe because of the stamps. Its "chunk done" update names an old lease token, so the job database refuses it.

**6. Progress:** Each chunk stores its own counts when it finishes. A job with 500,000 rows has only 500 chunk rows, so the status call can add them up, and a one-second cache absorbs frequent polling. A file with 50 million rows has 50,000 chunk rows, so for such a job a background task saves the sum every few seconds. A shared counter would be a hot row, and a repeated chunk would count twice. Each chunk also writes a result file with one status per row.

```
CREATED -> SPLITTING -> RUNNING -> SUCCEEDED
               |           |-----> COMPLETED_WITH_ERRORS
               |           |-----> CANCELLED
               +-> FAILED
```

The job becomes complete when all chunks are done. The attribute state and the image count are separate, so a merchant can see that prices are live while images are still pending.

**7. Webhooks:** The system sends one event when the job ends. The body has an event id and a timestamp, and an HMAC signature covers the whole body, including both. Failed calls retry with backoff for 24 hours and then move to a dead-letter queue that the merchant can replay. The receiver may see an event twice and should use the event id. `GET /bulk-jobs/{job_id}` is always the source of truth.

**8. Partitioning and hot merchants:**

- **Catalog store:** The routing key is `(merchant_id, sku_hash mod F)`. It maps to one of 4,096 virtual buckets, and the buckets map to 64 primaries. F is 1 for most merchants, so a merchant's rows stay together and bulk batches are efficient.
- **Hot merchant:** The system raises F when a merchant passes 500,000 products or 1,000 writes per second. For example, a merchant with 50 million products gets F = 256, or about 195,000 products in each part.
- **Changing F:** The migration copies the rows and follows the change log until it catches up. It then blocks that merchant's writes for a short moment and switches the routing entry. Shards refuse requests that carry the old routing version.
- **Hot product:** F cannot split one product. The rate limit for a product handles this case, and the cache handles heavy reads.
- **Job queue:** The job database uses job_id as its partition key, and the scheduler groups ready chunks by merchant. It takes chunks from merchants in turn, so a small job does not wait behind a file with 50 million rows. A plain first-in, first-out queue would make it wait.

**9. Protecting single updates from bulk work:** The scheduler holds two token buckets.

- Each shard gives bulk work at most about 30% of its measured capacity at peak, or 1,200 rows per second. This is a ceiling for one shard, and the plan of 30,000 per second needs only about 470 on each. Bulk may use more when single traffic is low.
- Each merchant may write 1,000 bulk rows per second for each part F, up to 10,000. A normal job with 500,000 rows then takes about 8 minutes at best. A file with 50 million rows takes about 83 minutes.

Workers cut the bulk rate when the shard's write latency rises. Bulk events also use their own event lane, so a price change from a single call does not wait behind 50 million bulk events. The version check makes the two lanes safe, because consumers ignore an older version. Bulk workers never skip the versioned write, even though a direct load would be faster.

**10. Images:** Each requested image gets its own revision id, and its resized files never change.

```sql
-- the publish step of a resize worker
UPDATE product_image
SET live_rev = :rev, state = 'LIVE', change_no = change_no + 1
WHERE merchant_id = :m AND sku_hash = :s AND slot = :slot
  AND desired_rev = :rev;
```

This is Exercise B.

| Event | desired_rev | live_rev | Product version |
|---|---|---|---|
| Image A is requested | A | none | 10 |
| Stock changes | A | none | 11 |
| Image B is requested | B | none | 11 |
| Resize of B finishes | B | B | 11 |
| Resize of A fails and is retried | B | B | 11 |
| Resize of A finishes | B | B | 11 |

The last update changes zero rows, because the product wants B. A cleanup task removes the files of A later. The condition uses the image revision and never the product version. If it used the product version, the stock change would block a valid image. The image tables also keep their own revisions, so a finished resize does not cause a 412 on a merchant's price edit.

- The choice of desired_rev follows the same stamp rule, so an old bulk row cannot replace a newer image request.
- The old live image stays visible until the new one is ready.
- A CSV row names an uploaded object or a public image address. The fetcher refuses private network addresses, limits the size and limits the request rate for each host.
- The worker checks the real file type and scans the file before it resizes it. A CDN serves the copies.
- An image failure appears in the job result and does not undo the price change of that row.
- The request that sets desired_rev also writes an outbox row, so a crash cannot lose the resize work. The publish step writes one too, and it carries live_rev and the image row's own change counter.

**11. Whole-catalog replace:** This mode merges all rows first. It then compares the SKUs in the file with the merchant's products and marks the missing ones as deleted. The delete uses the job's stamp, so it spares a product that has any newer change. The SKU of an invalid row still counts as present. The job stops and asks for confirmation if more than 20% of the catalog would disappear, because a cut-off file is a common mistake.

**Trade-offs:**

| Decision | Benefit | Cost | When I would switch |
|---|---|---|---|
| Newest intent wins for each field | An old bulk row never hides a new price. | Every row stores stamps, and a result can mix two updates. | I would use one version per row if fields depend on each other. Price and currency already move together as one field. |
| Last arrival wins | It is the simplest rule. | A long job overwrites newer edits. | It is fine if merchants never use both paths together. |
| Strict If-Match on every call | No edit is lost silently. | Clients must read first and retry, and bulk files have no versions. | I offer it as an option for merchant tools with several users. |
| Sharded relational store | It gives transactions and conditions on one shard. | The team must run shards and move buckets. | I would use a managed key-value store if the team has one. |
| Partition by merchant with F parts | Listing and batching are cheap. | Hot merchants need a split. | I would hash every product evenly if most merchants were huge. |
| Rows are independent | One bad row does little harm. | A catalog is half updated while a job runs. | See the all-or-nothing follow-up. |
| Leased chunks in a table | Progress, fairness and cancel are easy. | The scheduler is our own code. | A workflow engine helps if jobs gain many steps. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The client times out after a commit | It does not know the result. | It repeats the request_id and gets the stored response. |
| A primary fails | Writes to 1/64 of the buckets stop. | A synchronous copy takes over. Bulk chunks for that shard wait, and the others continue. |
| All bulk workers stop | Jobs pause. | Chunks stay in the table. Single updates are not affected. |
| The job database fails | New jobs and progress stop. | Single updates continue. Workers finish the current batch and wait. |
| The outbox relay stops | Readers see old prices. | The outbox keeps the events, and an alert fires on the age of the oldest one. |
| The cache fails | 100,000 reads per second reach the replicas. | The service merges equal misses and limits load. Replicas must be sized for a partial cache loss. |
| A merchant uploads a wrong file | Many prices are wrong. | A rollback job restores old values from the history. It changes a field only if its stamp still belongs to the bad job. |
| An image burst arrives | Image delay grows. | The image queue absorbs it. Price updates use other machines. |

These signals matter most.

- **Single path:** I watch p99 latency, error rate and the 412, 422 and 429 counts.
- **Freshness:** I measure the time from commit to a visible price, with an alert at 5 seconds for the single lane.
- **Bulk path:** I watch the age of the oldest ready chunk, rows per second, expired leases, chunk retries and jobs with no progress for 10 minutes.
- **Conflict rate:** A jump in superseded rows often means that a merchant's integration sends old files.
- **Stores:** I watch load per shard, the busiest merchants and outbox age.
- **Images:** I watch the time from request to live, failures by cause and queue age.
- **Correctness:** A daily job compares versions in the store, the cache and the search index. It also searches the history for any field whose stamp moved backward, and the expected count is zero.

**Follow-ups:**

1. **How is the bulk path reliable?** The file version is fixed, the chunk table is durable, and leases recover dead workers. Stamps make every repeat safe. Bad rows are isolated, and overload slows bulk work down without losing it.
2. **What are the partition keys?** The store uses `(merchant_id, sku_hash mod F)`. The job database uses job_id, and the scheduler shares work fairly by merchant.
3. **How do you handle a hot merchant?** I raise F to spread the data, cap the merchant's rate to protect others, and use a separate chunk list so that its queue delays only itself.
4. **Is last write wins acceptable?** It is acceptable if "last" means the merchant's newest intent. It is not acceptable if "last" means the last arrival at the database. A merchant may also send the time when the file was exported, and the job then uses that earlier time. Edits made after the export win.
5. **How do you stop an old image?** The publish step requires that desired_rev still equals the revision that the worker resized.
6. **What if the merchant's server is down?** Webhooks retry for 24 hours and then go to a dead-letter queue. The status call always works.
7. **How do you size the two paths?** Attributes are 1 TB and are limited by writes, so I count primaries. Images are 500 TB and are limited by processor time, so I count cores.
8. **What if the update must be all or nothing?** A small job whose rows sit on one shard can use one transaction, with a limit such as 1,000 rows. A large job writes to a staging area and validates every row. One pointer change then publishes the staged set, and reads check the pointer until the rows are merged into the main table. This makes reads slower and ties up storage, so I would confirm the need first. I would avoid a distributed transaction over 500,000 rows.
9. **What if the input is a selection rule?**
   - The job saves the rule and never changes it.
   - A first step finds the matching ids through the search index and checks each one against the primary.
   - It writes the final list to a file, and the same chunk workers then apply it. The retry identity is (job_id, product_id).
   - A change such as "10% off" is computed once in the first step and stored as an absolute price with the price stamp that it was based on. The write applies only if that stamp is unchanged, so a retry cannot discount twice.
10. **How does the design change with scale?**

| Scale | Design |
|---|---|
| 1 million products, 100 writes per second | One database with a replica and a job table that workers poll. No cache is needed. |
| 100 million products, 10,000 writes per second | A few shards by merchant, an outbox, a cache and a separate image pool. |
| 1 billion products, 100,000 writes per second | 64 primaries, split merchants, fair scheduling and two event lanes. |
| Ten times more | More primaries over the same 4,096 buckets, and regional homes for merchants. |

The write rule stays the same at every step. I would start with it, because adding stamps to old data later is hard.

11. **What would an ML engineer add?** A sudden price drop of 95% is often a unit error. A simple rule on the size of the change is the baseline, and it can hold a row for confirmation. A model could later use the category, the merchant's history and the share of rows that changed. The ads and ranking features should read the same versioned events, so training and serving see the same price for the same time.

**What a strong answer shows at each level:**

The reports do not tag a level, so these are general expectations.

- **Mid level:** The candidate draws both paths into one store. They use direct upload, a job id, a queue, workers, a request_id and per-row errors. They give a partition key.
- **Senior:** The candidate separates retry identity from write order without a prompt. They trace the race, define "last", protect single writes from bulk load and size attributes and images separately. They have a plan for a hot merchant.
- **Staff:** The candidate questions the product rules, such as replace mode and who wins a conflict. They cover clock error, rollback of a bad job, moving a merchant between shards and the promises made to the ads and search teams. They also say what they would leave out of the first release.

**Signs of a weak answer:** The candidate loads the CSV straight into the table, uses the product id as the retry key, or says "exactly once" with no mechanism. Another weak sign is one queue for prices and images.

**Plan for the time:** The page lists 60 minutes, but many onsite rounds are reported as 45. For 45 minutes, I would spend 5 on questions, 5 on scale, 5 on the API and data model, and 8 on the diagram. I would then spend 12 on the race and the bulk path, 5 on images and hot merchants, and 5 on failures.
