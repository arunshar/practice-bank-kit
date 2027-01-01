# l065: Error message counter, design answer

**Core idea:** Count on each host first, send small count records through a durable log, and sum them into time buckets. After counting on the host, the load depends on the number of hosts and distinct errors, so a storm of one repeated error barely changes it. A storm of many new errors does raise it, and limits on new groups contain that case.

The report gives only the one-line task. Every number below is an assumption from question.md, and you should say so in the room.

**Clarify:**

Ask these six questions, and offer a default for each one so the talk keeps moving.

1. What makes two messages the same error? The default is a fingerprint per service.
2. Which windows matter? The default is the last minute, hour and day, all sliding.
3. Do users need exact counts or only the top errors? The default is exact counts for accepted events.
4. How fresh must the answer be? The default is 30 seconds at the 95th percentile.
5. Which filters do users need? The defaults are service, region and version.
6. Do users need the full error text? The default is a few samples per error, with full search left to the logging system.

**Functional scope:** The system ingests errors, groups them, counts them per window, ranks them and shows samples. Alerting is a follow-up that reads the same stream.

**Non-functional priorities:** The reporting service must stay safe first. Availability of recent counts comes second, and perfect accuracy comes third.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Raw events per day | 200,000/s x 86,400 s | 17.28 billion |
| Raw bytes at peak | 1,000,000/s x 1 KB | 1 GB/s |
| Raw bytes per day | 17.28 billion x 1 KB | 17.28 TB before replication |
| Count records, normal | 50,000 hosts x 5 distinct errors / 10 s | 25,000/s |
| Count record bytes | 25,000/s x 200 B | 5 MB/s |
| Count records, bad storm | 50,000 hosts x 50 distinct errors / 10 s | 250,000/s, or 50 MB/s |

Shipping every raw event would cost 1 GB/s at peak. Counting on the host cuts the normal load to 5 MB/s. If one error fires a million times per second, each host still sends one record for it every 10 seconds.

**Storage:** I assume 60,000 active series per 10 seconds, 120,000 per minute and 200,000 per hour. A series is one error group in one region and one version. One row takes about 50 B.

| Tier | Rows | Kept for | Size per copy |
|---|---|---|---|
| 10 seconds | 6,000/s x 10,800 s = 64.8 million | 3 hours | 3.2 GB |
| 1 minute | 120,000 x 1,440 x 7 = 1.21 billion | 7 days | 60.5 GB |
| 1 hour | 200,000 x 24 x 400 = 1.92 billion | 400 days | 96 GB |

The total is about 160 GB per copy, or 480 GB with three copies. A small cluster holds it, so the hard parts are grouping, correctness and safety during an incident.

**Samples:** Each host sends at most one sample per error per minute. That gives 50,000 x 5 / 60 = 4,167 samples per second. At 2 KB each this is 8.3 MB/s, or 720 GB per day, and 7 days take 5 TB in object storage. A cap per error group reduces this further.

**API:**

The agent sends one batch every 10 seconds.

```
POST /v1/error-counts
{ "host": "h123", "batch_id": "h123:boot7:4812", "rules_version": 12,
  "counts": [ { "service": "payments", "fingerprint": "a91f", "version": "2.4.1",
                "region": "east", "bucket_start": "10:00:00", "count": 742 } ] }
202 Accepted   the batch is stored in the durable log
429            the agent keeps the batch on disk and retries with backoff and jitter
```

Engineers and dashboards use these read calls.

```
GET /v1/errors/{group_id}/count?window=1h&region=east
GET /v1/errors/{group_id}/series?from=...&to=...&step=1m
GET /v1/errors/top?service=payments&window=1h&k=20
GET /v1/errors/{group_id}/samples?limit=5
POST /v1/error-groups/merge   { "from": "a91f", "into": "b22c" }
```

Every read returns `as_of` and `complete`. The first field gives the time that the data covers. The second is false when a region or a partition is behind, so nobody reads a missing count as a healthy zero.

**Data model:**

```
count_record   (Kafka)   host, batch_id, service, fingerprint, region, version, bucket_start, count
error_count    (OLAP)    PK (group_key, region, version, tier, bucket_start) -> count, revision, updated_at
error_group    (SQL)     group_key, service, exception_type, template, first_seen, last_seen, owner
group_alias    (SQL)     from_group_key -> into_group_key
error_sample   (object)  group_key / minute / host -> message, stack trace, trace_id
```

- `group_key` is a hash of the service and the fingerprint. All partitioning uses it.
- `error_count` holds the full value for its bucket. A replay writes the same value again, so writes are idempotent.
- `group_alias` is applied at read time. Merging two groups therefore needs no rewrite of history.
- A columnar store fits the counts because queries scan a few columns over a time range. Apache Pinot is one choice that supports upserts from Kafka, and ClickHouse is another option.

**Architecture:**

```
 service -> local log -> host agent (mask, fingerprint, count per 10 s, disk spool)
                              |                         |
                       count batches                 samples (capped)
                              v                         v
                      ingest gateway             object storage
                    (auth, quota, 202)                  |
                              v                         |
                  Kafka: count records                  |
                 key = group_key, 64 partitions         |
                    |                  \                |
                    v                   v               |
          stream aggregator       archive of records    |
       (dedupe, 10 s and 1 min    (object storage)      |
        buckets, 5 min lateness)        |               |
              |          \              v               |
              v           \      hourly repair job      |
      OLAP count store <---\--- (1 hour rows, late data)|
              |             \                           |
              |              -> alert evaluator         |
              v                                         v
        query service (aliases, tier choice, cache) ----+
              |
        dashboards, on-call tools
```

**Write path:** The service writes to its local log and continues. The agent masks the text, computes the fingerprint and adds one to a local counter. Every 10 seconds it saves the batch to disk and sends it. The gateway checks the quota and stores the records in Kafka before it answers 202. The aggregator sums the records per bucket and writes updated totals every 5 seconds.

**Read path:** The query service picks the coarsest tier that fits each part of the window. A one-day query uses hour rows for the middle and minute rows for the two edges. It also uses minute rows for any recent hour that the hourly job has not finished. It then sums per group, applies aliases and returns the result.

**Freshness budget:** The agent adds up to 10 seconds, transport adds about 1 second, the aggregator adds up to 5 seconds and the store adds about 2 seconds. The total is about 18 seconds, which leaves room under the 30-second target.

**Deep dives:**

### 1. Grouping messages into one error

Raw text cannot be the key. "Timeout for user 17" and "Timeout for user 94" would become two series, and the number of series would grow with the number of users.

1. If the event has a stack trace, hash the exception type and the top five frames inside company code. Leave out line numbers, because they change with every release.
2. If the event has a logging template, hash the template before its values are filled in.
3. Otherwise, mask UUIDs, numbers, IP addresses, quoted strings and long hex strings, and then hash the result.

The agent computes the fingerprint so that counting can happen on the host. The rules are a versioned file that agents download. A rule change can split a group into an old and a new key, so an alias links the two.

**Series limit:** Masking will miss some patterns. The gateway lets each service create 10,000 groups per day, and further ones go to a group named `other`. The total for the service stays correct, and the owner receives a warning with example text.

### 2. Sliding windows from buckets

In one process, a ring buffer solves this. Each error owns 60 one-minute slots, and each slot stores its minute and its count. A write clears the slot if the slot's minute is old, and it drops an event that is older than the slot's minute. A read sums the slots that are still inside the window. A write takes O(1) time, and a read takes O(60) time.

The distributed version uses the same idea with rows in place of slots. Keeping one running total per window would need a subtraction when each event expires, and it would support only fixed windows. Buckets support any window. The cost is a small error at the edges, which is at most one 10-second bucket for recent windows.

### 3. Counting each event once

Duplicates can enter at three places, and each one needs its own rule.

- **Agent to gateway:** The agent writes the batch to disk with a fixed `batch_id` before it sends it. A retry sends the same bytes and the same ID. The log offset moves forward together with the saved batch, so a restart neither skips lines nor counts them twice.
- **Kafka to aggregator:** The aggregator remembers each record ID for 10 minutes. The ID joins `batch_id`, group, version and bucket, because one batch can hold several records for the same group. At 25,000 records per second this is 15 million entries. At 50 B each they take 750 MB across all tasks. A bad storm brings 10 times as many records, or 7.5 GB, so the state should be able to spill to local disk. The ID always uses the group and bucket that the agent sent. The gateway may rewrite either one, and an ID built from rewritten values could drop a real record or count a retry twice.
- **Aggregator to store:** The aggregator checkpoints its input offsets together with its state. After a crash it replays from the checkpoint and overwrites the same rows with full bucket values. A row may show an older value for a few seconds until the replay catches up.

An agent that was offline for more than 10 minutes can fall outside the memory of IDs. The aggregator sends all records later than 5 minutes to the repair path, and the hourly job removes duplicates by the same record ID over the full archive.

### 4. Late data

The aggregator keeps buckets open for 5 minutes of event time. This state is small. It holds 60,000 x 31 ten-second entries and 120,000 x 6 one-minute entries, which is about 2.6 million entries or 260 MB at 100 B each.

Older records go to the archive only. The hourly job recomputes the affected minute and hour rows from the archive and overwrites them. A repaired row carries a higher revision, so an aggregator that replays old input cannot replace it with a smaller count. The archive is the source of truth, and the same job can rebuild counts after a bug.

### 5. Hot keys and error storms

A single error can dominate the raw traffic, but host counting limits its record rate. If every host reports the same error group, its partition receives 50,000 / 10 = 5,000 records per second. That is 1 MB/s, which one partition can handle. The largest service has far fewer hosts, so its rate is lower.

The remaining risk is a storm of new distinct errors. The agent bounds its own map to 1,000 groups per flush and sends the rest as `other`. The gateway applies a quota per service, so one noisy service cannot delay the others.

### 6. Top errors in a window

Adding up the top 100 lists of each minute gives wrong answers. An error that ranks 101st in every minute could rank first over the hour, and it would never appear in any list.

The query must first sum counts per group over the whole window and then rank them. This is cheap here for two reasons.

- One service averages 120,000 / 2,000 = 60 series per minute. An hour is then 3,600 rows.
- The whole company over one day is 200,000 x 24 = 4.8 million hour rows. A columnar store scans this quickly in parallel.

All rows of one group live in the same partition. Each partition can therefore return its own top K, and merging those lists is exact. Groups that users merged by alias may live in different partitions. Each partition therefore also returns its sum for every aliased group, and the query service adds those sums before it ranks. Company-wide lists for the standard windows are computed every 10 seconds and cached.

If the number of groups grew to hundreds of millions, I would use Space-Saving or a Count-Min Sketch with a heap. Exact counts are affordable at this scale, so approximation would add error without a benefit.

### 7. Several data centers

Each region runs the full path and keeps working when the link to other regions fails. Regions copy their minute and hour rows to a global store. Region is part of the row key, so copies never conflict. A company-wide query reads the global store and reports `complete=false` when one region is behind.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Count on the host | The load does not follow the error rate | Up to 10 seconds of delay, and agents need upgrades | Hosts cannot run an agent, so a library or gateway must count |
| Fingerprint in the agent | Small records and private text stays local | Rules change slowly across the fleet | Rules must change within minutes |
| Stream plus hourly repair | Fast answers and correct history | Two code paths must agree | Late data proves negligible |
| Exact counts | Simple to explain and test | Storage grows with the number of groups | The group limit is no longer enough |
| Columnar store | Fast filters and ranking | Another system to operate | A small company can use one SQL database |
| Keep counting during a store outage | No loss of data | Dashboards become stale | Never, because Kafka holds the backlog |

**Alternative:** A general metrics platform could store each error group as a labelled counter. This works for a small, fixed set of error codes. It works badly when free text creates new groups all the time, and it does not link a count to a sample.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Gateway is down | Agents cannot send | Agents spool to disk up to a fixed limit, then drop the oldest samples first |
| Agent spool is full | Counts are lost | The agent keeps a dropped total and reports it, so the gap is visible |
| Agent crashes | A short delay | It resumes from the saved batch and log offset |
| Kafka partition loses its leader | A brief pause | Replication factor 3, acks=all and min.insync.replicas set to 2 keep acknowledged records when one broker fails |
| Aggregator crashes | Counts become stale | It restores the checkpoint and replays |
| OLAP store is slow | Dashboards become stale | Kafka keeps 3 days, and the aggregator catches up |
| A bad masking rule ships | Groups explode or merge wrongly | Release rules to 1% of hosts first, and roll back on a jump in new groups |
| A host clock is wrong | Counts land in the wrong bucket | The gateway moves future times to its receive time and flags the host |

**Backlog check:** An outage of one hour leaves 25,000 x 3,600 = 90 million records. If the aggregator can process 100,000 records per second, it has 75,000 per second to spare and catches up in 20 minutes. During catch-up it handles each partition in order, and the API reports the older `as_of` time.

**Monitoring:** I would watch the following signals.

- End-to-end delay, measured by a test service that sends a known number of errors every minute. A wrong count or a late count pages the owner.
- Consumer lag, the share of late records and the number of records removed as duplicates.
- New groups per service and the share of counts in `other`.
- The difference between the streamed value and the repaired value for the same hour.
- The number of hosts that report. Each agent sends a heartbeat, even with no errors, so silence is different from health.

This system must not depend on itself. Its own alerts run on a separate monitoring path.

**Privacy and access:** The agent masks emails, tokens and IDs before any text leaves the host. Samples need service-level permission, while counts are open to all engineers.

**Follow-ups:**

1. **How do you group similar messages?** Use the exception type and stack frames first, the logging template second and masked text last. Deep dive 1 covers the details.
2. **What happens when one error dominates?** Host counting limits one group to 5,000 records per second. If that were still too much, I would split the key into several sub-keys and sum them in a second step.
3. **How do you avoid double counting?** Use a fixed batch ID, a checkpoint that covers offsets and state, and writes that replace the full bucket value.
4. **What about an error that is ten minutes late?** The aggregator skips it, and the hourly job adds it from the archive.
5. **How do you rank a window of any length?** Sum per group over the window and then rank. Never merge short top lists.
6. **How does it work across data centers?** Each region counts on its own, and the global store combines the regional rows.
7. **How do you show a full example?** Keep a few capped samples per group and minute, with the trace ID as the link to the log system.
8. **How do you know that the counter is broken?** A test service sends known counts, and agent heartbeats show missing hosts.
9. **How would you add alerts?** The evaluator reads bucket totals. It fires when a group is new after a deploy, or when its error rate stays above its usual level for the same hour for three buckets. It divides errors by requests, because a raw count also rises with traffic.
10. **How would you start small?** One gateway, one SQL table with upserts and minute buckets serve a small company. I would add host counting first, then the log, then the columnar store.

**What a strong answer shows at each level:**

- **Mid level:** The candidate stores counts per error and minute, draws a queue and a consumer, and answers simple window queries.
- **Senior:** The candidate defines what one error is before drawing anything. They count on the host, show the arithmetic, handle duplicates and late data, and explain why short top lists cannot be merged.
- **Staff:** The candidate treats the system as a product that many teams share. They cover quotas, rule rollout, regional failure, ownership of groups, the link to logs, traces and alerts, and a migration plan. Reports say that a design that stays inside one service limits the result to Senior.

**Common mistakes:** Weak answers use the raw message as the key, or increment one database row per event. Others promise "exactly once" without naming the mechanism. Some spend the hour on sketches when exact counting is affordable.

**A plan for the 60 minutes:** Spend 8 minutes on questions, 5 on scale, 7 on API and data, 12 on the diagram and 20 on two or three deep dives. Keep the last 8 minutes for failures and questions.
