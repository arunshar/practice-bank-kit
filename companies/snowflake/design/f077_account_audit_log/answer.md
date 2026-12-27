# f077: Audit log service with per-account queries (answer)

**Main idea:** The service keeps two forms of the data. A durable append-only log is the source of truth, and it is built for writing. An index partitioned by account and time answers queries, and an asynchronous indexer builds it from the log. The index can always be rebuilt, so it may lag or fail without losing an event. The account ID comes from the verified login, so a request cannot choose another account.

**Suggested pacing for 60 minutes:** Spend 6 minutes on questions, 5 on scale, and 10 on the API and data model. Spend 10 on the architecture and 20 on two or three deep dives. Use the last 9 for failures, compliance and trade-offs.

**Clarify:**

- **Purpose:** Is this a security record or a debugging log? I assume a security record, so losing an event is worse than showing it late.
- **Producers:** Do events come from our own services only? I assume yes, so customers cannot write events directly.
- **Volume and skew:** How many events arrive each day, and how large is the largest account?
- **Queries:** Which filters matter most? I assume time first, then actor and resource.
- **Freshness:** Must a new event be visible at once? I assume 10 seconds at p99, plus an option to wait for one event.
- **Retention:** How long must we keep events, and who may delete them? I assume 90 days fast and 7 years in total.
- **Roles:** May every user in an account read its log? I assume that an audit reader role is required.

**Out of scope:** I leave out alerting on suspicious events, free-text search and dashboards.

**Scale:**

All inputs are assumptions, because the source gives no numbers.

- **Write rate:** 1,000,000,000 / 86,400 is about 11,600 events per second. The peak is five times that, or about 58,000 per second.
- **Write bandwidth:** 58,000 x 1 KB is about 58 MB per second at peak.
- **Raw volume:** 1 billion x 1 KB is 1 TB a day.
- **Archive log:** I assume 3:1 compression, so the archive grows by about 333 GB a day. Seven years is 2,555 days, which gives about 850 TB.
- **Cold query copy:** Columnar files compress better, and I assume 5:1. That is 200 GB a day and about 511 TB in 7 years.
- **Hot index, main table:** 90 days x 1 TB / 3 is 30 TB.
- **Hot index, two secondary tables:** Each row is about 200 bytes. That is 1 billion x 200 B x 2 x 90 / 3, or 12 TB.
- **Hot index, total:** 42 TB x 3 replicas is 126 TB. At 2 TB per node, I need about 63 nodes.
- **Index writes:** 58,000 events x 3 tables x 3 replicas is about 522,000 replica writes per second. That is about 8,300 per node at peak.
- **Largest account:** It creates 50 million events a day. That is about 580 per second on average and 2,900 at peak.
- **Typical account:** The average is 10,000 events a day, and most accounts have far fewer.
- **Reads:** I assume 2,000 queries per second at peak. Writes dominate, and hot storage sets the node count.

**API:**

Producers call an internal endpoint or use a shared library:

```text
POST /internal/v1/audit-events:batch
  { events: [ { event_id, account_id, event_time, actor_id, action,
                resource, metadata, schema_version } ] }
  -> 202 after the durable log has replicated the batch
```

Users call one read endpoint:

```text
GET /v1/audit-events
    ?start=...&end=...            required, at most 90 days per request
    &actor_id=...&action=...&resource=...
    &limit=100                    at most 1000
    &page_token=...
    &wait_for=...                 optional token for one new event
  -> { events: [...], next_page_token, indexed_through, pending }

POST /v1/audit-exports           starts a job for old or very large ranges
GET  /v1/audit-exports/{id}
```

- **No account parameter:** The gateway takes `account_id` from the verified session. A user who belongs to several accounts must first switch the session. A request that still names another account gets a 403 and creates an audit event.
- **Bounded work:** Every query has a time range, a page limit and a scan budget. A page may hold fewer rows than the limit and still carry a token. The client stops only when the token is absent.
- **Safe page token:** The token holds the last `(event_time, event_id)`, the filters and an expiry time. The server signs it and binds it to the account. The server also repeats the permission check on every page.
- **Honest freshness:** `indexed_through` says that every event the durable log accepted before that time is searchable. A user can then see when the index is behind. It does not cover an event that still waits in a producer's outbox, so I alert on the oldest outbox row.

**Data model:**

The event has the fields `(account_id, event_time, actor_id, action, resource, metadata)`. I add `event_id`, `ingest_time` and `schema_version`.

| Table | Partition key | Sort key | Serves |
|---|---|---|---|
| `events_by_time` | account_id, bucket_start, shard | event_time desc, event_id | Time range, full event |
| `events_by_actor` | account_id, actor_id, day | event_time desc, event_id | Filter by actor |
| `events_by_resource` | account_id, resource_id, day | event_time desc, event_id | Filter by resource |
| `bucket_directory` | account_id, month | bucket_start desc, action | Skips empty buckets |
| `account_layout` | account_id | valid_from | Bucket width and shard count |

- **Secondary tables:** They hold the short fields that a result list shows. The detail view reads the full event from the main table.
- **Busy actors:** One service user can create most events of a large account. The `day` bucket is therefore only the default, and `account_layout` can shorten or shard it as in the main table.
- **Action filter:** Actions have few distinct values, so an index on them selects poorly. The directory lists which actions occur in each bucket, and the reader skips the other buckets.
- **Two filters together:** The reader uses the actor or resource table first. It applies the other filter to those rows within the scan budget.
- **Metadata:** It is stored but not indexed. Its keys are open-ended, and indexing them would multiply the writes.
- **Store choice:** I choose a wide-column store such as Cassandra, or DynamoDB as a managed option. The access pattern is a key plus a sorted range, and the write rate is high.
- **Expiry:** Rows in the hot index expire after 90 days. The archive keeps its own retention period.

**Architecture:**

```text
 WRITE PATH
 product service
   | same database transaction: change + outbox row
   v
 outbox relay ---> durable log (3 replicas, 7 days, 128 partitions)
                      |                          |
                      v                          v
                  archiver                    indexer (upserts)
                      |                          |
                      v                          v
        locked object storage         hot index (90 days)
        segments + signed digests       main, actor, resource,
                      |                 directory, layout
                      v                          ^
        columnar files, sorted by                |
        account and time (cold)                  |
              ^                                  |
 READ PATH    |                                  |
 user -> gateway (verify login) -> query service (role check,
                                   account scope, planner)
```

1. **Capture:** The product service writes its change and an outbox row in one transaction. A relay sends the row to the log and marks it sent only after the log confirms it. A crash can therefore cause a duplicate, but it cannot lose the event.
2. **Events without a transaction:** A login or a data read may have no database change. Sensitive actions write to the log first, and they fail if that write fails. High-volume reads use a local disk queue, and a lost host can lose its unsent part. I state this gap openly.
3. **Durable log:** A replicated log such as Kafka confirms a write after at least two of three replicas have it. The partition key is a hash of the account and a small spread number.
4. **Archiver:** It writes a segment for each log partition every minute to object storage with a write-once lock. The archive is the long-term truth, and the replicated log holds its newest part.
5. **Indexer:** It writes the directory row first and then the event rows. It remembers the directory rows that it has already written, so they add few writes to the count above. It commits its log offset last. A repeat writes the same keys again, so it creates no duplicates.
6. **Query service:** It checks the role, reads the layout and the directory, and then reads the newest matching buckets. It stops when the page is full.
7. **Cold path:** A job sorts each hour into columnar files by account and time. Old ranges run there as slower queries or exports.

**Deep dives:**

**1. Sharding and the hot account**

The partition key starts with the account, so one query touches one account and usually one partition. A cap of about 100 MB of compressed data per partition keeps reads and repairs predictable.

- **Small account:** One bucket per day holds 10,000 x 1 KB, or about 10 MB raw. This needs no split.
- **Largest account, first step:** I make its buckets shorter. At peak it writes 2,900 x 300 = 870,000 events in 5 minutes. That is 870 MB raw and 290 MB compressed, which is still too large.
- **Largest account, second step:** I split each 5-minute bucket into 4 shards by a hash of `event_id`. Each shard then holds about 73 MB compressed at peak.

I prefer shorter buckets over more shards. Shorter buckets add no fan-out, because a page read stops after the newest few. Every shard of a bucket must answer before the results can be merged. Suppose each read is slow 1% of the time. With 4 shards, 0.99^4 is about 96% of pages with no slow read. With 64 shards, 0.99^64 is only about 53%.

The rows in `account_layout` control this split. A new layout applies only to event times after a future hour, so the reader and writer pick the same layout for any event. Old data does not move. A controller watches the partition size and proposes the next layout before the cap is reached.

A short time bucket still sends the newest writes of one account to a few nodes. Here that is 2,900 events per second over 4 shards, or 725 per shard, which one node can handle. More shards are needed only when a single shard exceeds what a node can write.

**2. Authorization**

I use four layers, because a leak between accounts is the worst failure.

1. The gateway verifies the login and builds an account scope. The scope never comes from a query parameter.
2. The query service checks the audit reader role. The check is cached for a short time, so removing a role takes effect within about one minute.
3. The storage library accepts only calls that carry an account scope. It adds the partition key itself, so no developer can write a query without one.
4. The cold files are encrypted with one key per account. The query service can use only the key that matches the scope.

Cache keys and page tokens include the account ID. Every audit query creates an audit event of its own. Support staff use a separate path that needs approval and a time limit, and the customer can see that access.

**3. Index lag and reading a new event**

The default is eventual consistency with a visible limit. The indexer tracks its position in each log partition, and `indexed_through` is the oldest position over the partitions that carry the account. An idle partition that is fully read reports the current time, so quiet accounts do not look stale.

Some screens need the event that the user just caused. The product API returns a token with the account, the event time and the event ID. The layout turns the event time and ID into a bucket and a shard, so the service has the exact key. The query passes it as `wait_for`. The service checks that one key for up to 2 seconds. If the event is still missing, it returns the page with `pending: true`.

This promises only that one event. `indexed_through` covers all the others. I do not make every write wait for the index, because an index failure would then block the product itself.

**4. Late events and stable pages**

An event can arrive late after an outage. Sorting is by event time, so a late event lands in the middle of old results. The page token stores the time of the first page, and later pages skip events that were ingested after it. A new search shows the late event.

A customer who copies events to a security tool must not poll by event time, because it would miss late events. The export feed follows ingest order for this reason. Producer clocks can also be wrong, so I keep both times. Rejecting a committed event would lose it. If an event time is more than 5 minutes in the future, the archive keeps the original value. The indexer sorts that event by its ingest time and marks it.

**5. Replay and backfill**

I rebuild the index into new tables while the old ones serve users.

1. Note log position X. The live indexer writes both the old and new tables from X onward.
2. An offline job reads the archive up to X and builds sorted table files.
3. The new tables load those files at a limited rate.
4. A checker compares the event count and a hash per account and day.
5. Reads move over in groups of accounts. The old tables stay until the new ones prove correct.

Bulk loading matters here. The index holds 126 TB on 63 nodes. At 200 MB per second per node, the load takes 126 TB / 12.6 GB per second, or about 2.8 hours. A limit of 25% of that rate protects live traffic and takes about 11 hours. Sending 90 billion events through the normal write path at 100,000 per second would take about 10 days.

**6. Tamper evidence, retention and deletion**

- **Tamper evidence:** Each archive segment groups its events into one encrypted block per account. The segment has a Merkle root, which is one hash built from the hashes of all these encrypted blocks. A signed manifest holds this root and the digest of the previous manifest. The signing key and a copy of the digests live in a separate security account.
- **Proof for one customer:** An account can prove that its block of events is in a segment without seeing the data of other accounts. It needs only its own block and the hashes on the path to the root.
- **Limit of the proof:** The chain shows changes made after archiving. It cannot show that a producer never sent an event. A reconciler covers that case by comparing the outbox with the archive for each producer and hour.
- **Immutable storage:** The object lock stops everyone, including administrators, from deleting a segment before its retention period ends.
- **Deletion:** Immutability and privacy law can conflict. I keep personal data out of events and store internal actor IDs. Each account's records are compressed and then encrypted with that account's key. Destroying the key makes the archived data unreadable, and a job deletes the account's rows from the hot index. The replicated log clears itself after 7 days. The archive hashes still verify, because they cover the encrypted bytes.
- **Legal hold:** A hold blocks key destruction and expiry for that account. Legal staff must confirm the retention rules, because they differ by contract and country.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Separate log and index | Each side fits its own load, and the index can be rebuilt | Lag, and more parts to run | At small scale, one partitioned PostgreSQL table is enough |
| Partition by account first | Queries stay local and isolation is simple | Large accounts need special layouts | Never for user queries |
| Partition by time first | Expiry is easy | All writes hit the newest partition, and accounts mix | Only for internal reports over all accounts |
| Duplicate secondary tables | Fast filters on actor and resource | Three writes per event | If few users filter, I would drop one table |
| Wide-column store | Cheap writes and predictable range reads | No flexible search | If text search becomes a requirement, I would add a search index |
| Warehouse tables only | Cheap, and good for large scans | Small lookups can be slower, and loading adds delay | If seconds of latency are acceptable, I would skip the hot index |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Durable log is down | Events wait in the outbox | The relay retries. Sensitive actions without an outbox stop. |
| Indexer is down | Results become stale | `indexed_through` stops moving. The log holds 7 days for catching up. |
| Hot index is down | Queries fail | The API returns 503. It never returns an empty page that looks like "no events". |
| Archiver is down | The archive falls behind | An alert fires after 10 minutes, long before the 7-day limit. |
| One bad event blocks a partition | Lag grows for some accounts | The event moves to a side queue with an alert. The watermark notes the gap. |
| One account floods the system | Other accounts slow down | Read quotas apply per account. Its writes spread over more log partitions, and none are dropped. |
| Region is lost | The service is unavailable there | The archive has a copy in a second region with the same residency rules. The index is rebuilt or kept on standby. |

I watch these signals:

- **Completeness:** Committed outbox rows must match distinct archived events for each producer and hour. The target difference is zero.
- **Freshness:** I track the lag from acceptance to searchable, with an alert above 10 seconds at p99.
- **Latency:** I split query latency by account size and by hot or cold path. An overall average hides the largest accounts.
- **Isolation:** A test account tries to read another account every minute. Any success is a top-priority incident.
- **Integrity:** A daily job checks the hash chain and samples events from the archive against the index.
- **Capacity:** I track the largest partitions, the oldest outbox row and disk use.

**Follow-ups:**

1. **How do you shard a hot account?** I shorten its time buckets first and add a few hash shards second. A versioned layout tells the reader and the writer which split applies.
2. **How do you replay or backfill?** I bulk load new tables from the archive, write live events to both versions, compare them, and then move readers in groups.
3. **What happens when the index lags?** Writes continue and no event is lost. Users see an older `indexed_through`, and the indexer catches up from the log.
4. **Must a new event be visible at once?** By default it need not be. A caller who needs one event passes `wait_for`, and the service waits for that key for up to 2 seconds.
5. **What if events grow ten times?** Log partitions, indexers and index nodes grow roughly in line. I would first shorten the hot period, because hot storage sets the node count.
6. **What if accounts grow ten times but events do not?** The keys spread well. The archive then holds many small account blocks, so I would group small accounts by a hash and use a shared compression dictionary.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate separates the log from the index, partitions by account and time, requires a time range, and checks permission on the server.
- **Senior:** The candidate also shows the arithmetic, handles the hot account and duplicates, defines freshness, and explains a safe backfill.
- **Staff:** The candidate also covers completeness from the producer onward, states what a hash chain cannot prove, and resolves immutability against deletion. The candidate names what to leave out of a first version.

**First version:** I would ship the outbox, the durable log, the archive, the main table and the permission layers. Secondary tables, custom layouts and customer proofs can follow when the usage shows a need.
