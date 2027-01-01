# l066: Answer

**In one line:** Append events to a durable log keyed by user, write them idempotently to a wide-column store partitioned by user and day, and answer a window of up to one day by reading one or two sorted partitions.

All traffic and capacity numbers below are assumptions for the exercise. The report gives none.

**Clarify:**

I would ask these questions first, and I give the default that I would use.

| Question | Default |
|---|---|
| Does the query return events or counts? | It returns events, newest first, in pages. |
| Is a query always about one user? | Yes. This decides the storage key. |
| How far back can a query go? | It can go back 7 days. The common windows are 1 minute, 1 hour and 1 day. |
| How fresh must results be? | They are visible within 5 seconds at p99, with optional read-your-writes. |
| May we lose events? | We may not lose an event after the API accepts it. |
| Which clock defines the window? | Event time defines it, with a check for bad device clocks. |
| Who may read this data? | The user may, and approved internal services may. |

The functional scope is batch ingest, a window query, retention and deletion. Analytics over all users is out of scope, but the log leaves room for it.

**Scale:**

*Ingest*

- Events per day are 200M users x 50 = 10 billion.
- The average rate is 10B / 86,400 s = about 116,000 events/s.
- The peak rate is 4 x 116,000 = about 463,000 events/s.
- Peak bytes are 463,000 x 300 B = about 139 MB/s.
- With 10 events per batch, the API sees about 46,000 requests/s. At an assumed 2,000 requests/s per server that needs 24 servers, so I would run 36 across three zones. Two zones then still hold 24.

*Log*

- Raw volume is 10B x 300 B = 3 TB/day.
- Three days of retention with three replicas need 3 x 3 x 3 = 27 TB before compression.
- I would start with 256 partitions. Each one carries 463,000 / 256 = about 1,800 events/s at peak.

*Query store*

- Seven days with three replicas need 3 x 7 x 3 = 63 TB before compression. Assumed 2x compression gives about 32 TB, and I would provision 63 TB to leave room for compaction and growth.
- Peak replica writes are 463,000 x 3 = about 1.39M/s.
- Recovery sets the node count. To drain a backlog, writers should reach 1.5 times peak, which is about 2.08M replica writes/s. At an assumed 40,000 writes/s per node that is 52.1, so at least 53 nodes. I would use 54, or 18 in each zone.
- Each node holds 63 / 54 = about 1.2 TB of provisioned space.

*Reads*

- A day query for an average user returns 50 events, or about 15 KB.
- For a normal user, a window of up to 1 day touches at most two day partitions. A rare 7-day query touches up to eight. Planning with two gives 20,000 x 2 = 40,000 partition reads/s.
- Quorum reads use two replicas, so the cluster serves 80,000 replica reads/s, or about 1,500 per node.

The arithmetic shows that writes dominate. Each read is small if the storage key is right.

**API:**

```
POST /v1/events:batch
  { "events": [ { "event_id": "uuid", "event_type": "click",
                  "event_time": "...", "metadata": {...} } ] }   up to 500 events
  -> 202 { "results": [ { "event_id": "...", "status": "accepted" | "rejected",
                          "reason": "..." } ],
           "write_token": "opaque" }

GET /v1/users/{user_id}/activity?window=1h&limit=100&cursor=...&after=<write_token>
  -> 200 { "window_start": "...", "window_end": "...", "events": [...],
           "next_cursor": "...", "may_be_stale": false }

DELETE /v1/users/{user_id}/activity        privacy deletion, asynchronous
```

- For end users, the server takes `user_id` from the login session and ignores any id in the body. Trusted services may name the user.
- The client creates `event_id` and `event_time` once and stores them with the event. Every retry sends the same values.
- Each event gets its own status, so one bad event does not fail the batch.
- The API returns 202 only after the log has committed the accepted events. If the log is down it returns 503, and the client keeps the batch and retries with random backoff.
- The cursor holds the fixed window start and end plus the last `(event_time, event_id)`. The window therefore does not slide between pages.

**Data model:**

```
activity_by_user
  partition key : (user_id, bucket_start, bucket_size, shard)
  clustering key: event_time DESC, event_id
  columns       : event_type, metadata, received_at
  TTL           : event_time + 7 days - now

bucket_layout                       only for very active users
  partition key : (user_id, day)
  clustering key: effective_from
  columns       : bucket_size, shard_count
```

- The default bucket is one UTC day with one shard. A missing layout row means the default.
- The partition key places one user's day together. The clustering key keeps it sorted, so the last minute is a short read from the start of the partition.
- The full key contains `event_id`, so writing the same event twice overwrites the same row.
- The cold copy is a columnar table in object storage, partitioned by date and grouped by a hash of the user id. It serves offline jobs only.

The bucket size is the main choice in this model:

| Bucket | Partitions for a 1-day query | Average user | 100,000 events/day |
|---|---|---|---|
| No bucket | 1 | grows to 350 rows over 7 days | 210 MB, too large |
| Hour | up to 25 | about 2 rows each | about 1.3 MB each |
| **Day** | **up to 2** | **50 rows, 15 KB** | **30 MB, acceptable** |

A rolling day nearly always crosses midnight, so it touches two day buckets. I aim to keep each partition below about 100 MB.

**Architecture:**

```
 clients (SDK buffers, batches, retries)
    |
    v
 load balancer --> ingest API  (auth, schema, clock check, rate limit)
                      |
                      v
          durable log, key = hash(user_id), 3 replicas
             |                 |                    |
             v                 v                    v
       store writers     archive writers     other consumers
       (idempotent)            |             (counts, abuse, ML)
             |                 v
             v           object storage (90 days)
      wide-column store
      (7 days, 3 zones)
             ^
             |
        query service <-- load balancer <-- callers
             |
             +-- writer progress per log partition (freshness)
```

*Write path*

1. The SDK stamps the event and adds it to a local batch.
2. The API checks identity, schema, size and clock. It adds `received_at` and appends the event to the log, keyed by user.
3. The log confirms after at least two in-sync replicas in different zones hold the event. The API then returns 202.
4. A writer reads a batch, writes it to the store at local quorum, and only then commits its log offset.
5. A separate consumer group writes the archive. A slow archive cannot delay the query store.

*Read path*

1. The query service checks access and fixes `window_end` as the current time.
2. It lists the buckets that overlap the window. For very active users it reads the layout rows for those days.
3. It reads those partitions in parallel at local quorum, with a time range and the page limit pushed down to the store.
4. It merges the sorted lists with a heap, drops repeated event ids and returns one page with a cursor.

For k partitions and page size p, the merge handles at most k x p rows and costs O(k p log k).

**Deep dives:**

**1. Duplicates:** Every hop can deliver an event more than once. A client may retry after a lost response, and a writer may crash between the store write and the offset commit. The log therefore gives at-least-once delivery, and the store key turns a repeat into an overwrite. This works only if a retry carries the same `event_time`, because that field is part of the key. The server must reject an impossible time instead of replacing it with the current time, since a replaced time would differ on each retry.

**2. Late events and bad clocks:** An event from an offline phone goes into the bucket of its event time, so it appears in the correct place. The API rejects events that are older than 7 days or more than 2 minutes in the future. The SDK learns its clock offset from server responses and applies it once, when it stamps the event. We also keep `received_at` for audits. The TTL counts from event time, so a late event still expires on schedule.

**3. Very active accounts:** A scripted account with 10 million events in a day would create a 3 GB day partition. Hour buckets with 8 shards reduce that to about 10M / 24 / 8 = 52,000 rows, or 16 MB, per partition. The shard is `hash(event_id) mod shard_count`.

The layout must change without hiding data. A detector writes the new layout row with a start time 5 minutes ahead, and readers and writers refresh layouts every minute. Writers choose the layout by the `received_at` value in the log record, so a replay lands in the same place. Readers query the default layout and every layout listed for the day, and then merge the results. The default layout is always included because events received before the first layout row took effect are stored there. A client retry across the switch can leave two copies, and the reader removes them by `event_id`. A new day would start with the default layout, so the detector also writes the next day's row in advance for accounts that stay busy.

A last-day query then reads up to 25 x 8 = 200 hour partitions, plus at most two default day partitions. I accept that cost for a few accounts, and I read the newest hours first so that a page can finish early. A rate limit per user at the API stops real abuse before it reaches the log.

**4. Read-your-writes:** Most callers accept a delay of a few seconds. A caller that needs its own write sends back the `write_token`, which holds the log partitions and offsets. The query service compares it with the published writer progress and waits up to 300 ms. If the writers are still behind, it answers with `may_be_stale: true`. Callers that use this option accept a longer latency target. The guarantee also needs quorum writes and quorum reads, since 2 + 2 > 3 replicas.

A recent-event cache is the other option. It removes the wait, but it adds about 463,000 cache writes/s at peak and a second copy that can disagree with the store.

**5. Caching:** I would launch without a cache, because the common query is a small read from one or two sorted partitions. If traffic shows repeated queries for the same user, I would add a cache with a lifetime of 1 to 2 seconds. A request with a write token would skip it. A longer lifetime would make a 1-minute window visibly wrong. The store remains the source of truth.

**6. Retention:** The table uses time-window compaction, which groups files by the time they were written. Whole files can be dropped after all their rows expire, so expiry does not require heavy rewrites. Log retention is only 3 days because the archive serves older replays.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Log before the store | It absorbs spikes and lets each consumer fail alone. | Visibility is delayed by up to seconds. | Small traffic could write directly to the database. |
| Wide-column store | It takes heavy writes and reads one user's range cheaply. | It has weak support for other query shapes. | Below roughly tens of thousands of writes/s, a partitioned relational table is simpler. |
| Search index | It offers rich filters. | Each write costs more. | I would add it from the log as a secondary index for text search. |
| Day bucket | A day query reads two partitions. | Very active users need special handling. | I would use hour buckets if most users were very active. |
| 202 after log commit | Ingest works while the store is down. | Accepted does not mean visible. | I would write synchronously for a legal audit record. |
| Local quorum | One lost zone is harmless and own writes are readable. | It is slower than reading one replica. | I would read one replica if only latency mattered. |
| Event-time window | The answer matches what the user did. | Late events change past windows. | I would use receive time for security logs, since clients cannot forge it. |

On availability and consistency, I put ingest availability first. A stale query is acceptable for a few seconds, but an event lost at ingest cannot be recovered.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One zone is lost | Two of three replicas remain. | Quorum still works. Traffic moves to the other API servers. |
| The store is slow or down | Lag grows, and no accepted event is lost. | Writers back off, and queries set `may_be_stale` or fail clearly. |
| The log is unavailable | Ingest returns 503. | Clients buffer up to a size limit and retry with jitter. |
| A malformed event passes validation | A partition could stop on it. | After a few tries it goes to a dead-letter topic, and an alert fires. |
| A writer crashes | Another writer replays recent events. | Idempotent writes make the replay safe. |
| A bad writer release corrupts rows | Queries are wrong. | Roll back and replay up to 3 days from the log. |

*Backlog example:* A store outage of 1 hour at peak leaves 463,000 x 3,600 = 1.67 billion events. Writers at 1.5 times peak handle about 694,000 events/s. If traffic stays at peak, the spare 231,000 events/s clears the backlog in about 2 hours. At average traffic it takes about 48 minutes.

I would watch these signals:

- **Main signal:** The time from log append to visibility, measured by a synthetic user that writes an event and queries for it.
- **Ingest:** The rates of accepted, rejected and 503 responses, and p99 latency.
- **Log:** Consumer lag in seconds per partition, under-replicated partitions and dead-letter count.
- **Store:** p99 read and write latency, largest partition size, pending compactions and disk use.
- **Query:** p99 latency, partitions read per query and the share of stale answers.
- **Correctness:** An hourly job compares event counts in the log, the store and the archive.

Alerts should fire on user-facing targets such as 5 seconds of visibility delay. They should not fire on every CPU spike.

**Follow-ups:**

1. **How do you stop a retry from appearing twice?** The client fixes the id and time, and the store key contains both. The reader also removes repeated ids, which covers a layout change.
2. **What if one account is far busier than the rest?** Move it to hour buckets with shards, and apply a rate limit. The log itself is fine, because 10 million events a day is only about 116 events/s on one partition.
3. **How does a user see an action at once?** The app can show it locally. For a server guarantee, use the write token.
4. **What about a phone that was offline?** Its events go into the buckets of their event times if they are at most 7 days old. The SDK caps its buffer and spreads out its retries.
5. **How do you delete one user?** Add the user to a block list with a deletion time. Writers then drop older events from the log for that user. Delete the user's partitions, remove the rows from the archive, and keep the block entry for at least 10 days. An offline phone can still upload an old event for 7 days, and that event can then stay in the log for 3 more. Without the block list, a late upload or a replay could bring the data back.
6. **How do you support counts over all users?** Add a stream job on the same log that keeps counts per event type and minute. Hour and day answers sum those minutes. The per-user table would need a full scan for this query.
7. **How do you run several regions?** Each region accepts writes to its own log and store, and the stores replicate asynchronously. Event ids are unique, so merging two regions is a simple union. A user who switches region may miss a few seconds of events, and a write token is valid only in its own region.
8. **How do you filter by event type?** First filter while reading, since a normal user has few rows. If a rare type on a busy account reads too many rows, add a second table with `event_type` in the partition key. That table doubles the writes for the types that it covers.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate draws the full path, explains why a queue sits before the store, and picks a key of user and time. The basic arithmetic is correct.
- **Senior:** The candidate compares bucket sizes with numbers and makes retries safe from end to end. They handle late events and very active users, and they say when 202 is returned and what it promises.
- **Staff:** The candidate treats the log as a shared platform for several teams, with schema rules, quotas, ownership and cost. They cover regional failure, deletion across every copy, and a migration plan with dual writes and a comparison step. They also say what they would leave out of the first release.

The reports for this bank say that a design that stays inside one service tends to cap the result at Senior. I would leave time for the archive, the other consumers and deletion.

*Plan for 60 minutes:* Spend about 8 minutes on questions and scale, 7 on the API and data model, 10 on the architecture, 25 on two or three deep dives and 10 on failures and follow-ups.
