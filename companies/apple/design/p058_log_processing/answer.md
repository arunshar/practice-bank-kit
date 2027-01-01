# p058: Design answer

**Short version:** Host agents send batches to a stateless ingest tier, which writes them to a replicated, partitioned log. Three independent consumer groups read that log. One keeps the counts, one evaluates alerts and one archives raw data. The counting job writes the absolute value of each small time bucket, so a replay repeats the same write and does not add twice.

**Suggested pacing for 60 minutes:** Spend 7 minutes on requirements, 6 on scale, 7 on the API and data model, 12 on the architecture, 20 on deep dives and 8 on failures and trade-offs. The phone variant shares its hour with two coding problems, so give the diagram and the counting method first.

**Clarify:**

I would ask these questions and state my default for each.

| Question | Default |
|---|---|
| What counts as an error? | Level ERROR or FATAL |
| Which delay matters most? | An error reaches counts and alerts within 5 seconds |
| May we lose logs? | Never silently, and any loss must have a limit and a report |
| Must counts be exact? | They may be slightly off for seconds, and then they converge |
| Is the window on event time or arrival time? | Event time, with late corrections |
| Is an alert a count or a ratio? | Both are supported |
| Do we need text search? | No |

The main priority is that ingest stays up when anything after it fails.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Peak bytes in | 1M/s x 500 B | 500 MB/s |
| Average events per day | 300k/s x 86,400 s | about 26 billion |
| Raw data per day | 26B x 500 B | about 13 TB |
| Raw data for 7 days | 13 TB x 7 | about 91 TB, or 9 to 18 TB after 5x to 10x compression |
| Log storage for 72 h | 150 MB/s x 259,200 s x 3 replicas | about 117 TB before compression |
| Events per host at peak | 1M / 500k hosts | 2 per second |
| 1-minute rows, worst case | 1M keys x 1,440 x 50 B | about 72 GB per day |
| Alert checks | 10k rules / 30 s | about 333 per second |

**The flush policy matters:** Each host sends only about 2 events per second. If every agent flushed every 500 ms, 500,000 hosts would send 1 million requests per second, and batching would save almost nothing. I therefore flush within 500 ms when the buffer holds an error, and every 5 seconds otherwise. That gives about 100,000 regular requests per second. At a 1% error share there are 10,000 errors per second, so error flushes add at most 10,000 requests per second. In an incident with a 20% share, they add at most 200,000. The total of 300,000 requests per second is about 12,500 per node with 24 nodes left, and the load test must cover that case.

**Fleet sizes:** The per-node rates below are planning guesses that a load test must confirm.

- **Ingest:** At 50,000 events per second per node, the peak needs 20 nodes. I run 36 nodes over three zones. Losing one zone leaves 24 nodes, which still covers the peak.
- **Partitions:** At a cautious 10 MB/s per partition, 500 MB/s needs 50 partitions. I create 256, so each one carries about 2 MB/s and there is room to grow.
- **Brokers:** Three replicas turn 500 MB/s into 1.5 GB/s of writes. At 150 MB/s per broker that needs 10 brokers. I use 18, which also covers the loss of a zone.
- **Stream workers:** At 50,000 events per second per slot, the peak needs 20 slots. I run 64, for a capacity of 3.2M per second.
- **Catch-up time:** A 30-minute outage at peak leaves 1.8 billion events. The spare capacity is 2.2M per second, so the job catches up in about 14 minutes.

Writes run at a million per second and reads at about a thousand per second. The system should therefore aggregate once at write time and keep reads cheap.

**API:**

```text
POST /v1/logs                      (gzip, batched)
  X-Agent-ID: host-123
  {"stream": {"service": "checkout-api", "epoch": 7, "first_seq": 91001},
   "events": [{"timestamp", "host", "level", "message", "trace_id?", "attributes?"}]}
  202 {"accepted": 128, "rejected": 0, "acked_through": 91128}
  429 or 503 with Retry-After      (the agent keeps the batch and retries)

GET /v1/metrics/errors?service=&host=&start_time=&end_time=&granularity=
  200 {"series": [...], "as_of": "...", "complete_through": "...", "partial": false}

GET /v1/metrics/errors/rolling?service=&host=&window=1m|5m|1h

POST   /v1/alerts   {"service", "kind": "count|ratio", "threshold", "window", "min_events",
                     "notification_channel"}
GET    /v1/alerts?service=
DELETE /v1/alerts/{rule_id}

GET /v1/keywords/{keyword}/count?start=&end=&service=      (keyword variant)
  200 {"count": 1234, "as_of": "...", "complete_through": "...", "active_from": "..."}
```

- Ingest returns 202 only after the log has stored the batch on enough replicas. The code is 202 because counting happens later.
- Bad events go to a dead-letter topic with a reason, and the response counts them as rejected. One bad event does not block its batch.
- `complete_through` is the event time up to which we expect the data to be complete. It is an estimate, because a disconnected host can still hold old data.
- Plain HTTP is enough because the data flows in one direction.

**Data model:**

| Data | Key | Store | Retention |
|---|---|---|---|
| Raw events in motion | partition by hash(service, host_bucket) | Kafka or a similar log, 3 replicas | 72 h |
| Raw events at rest | day / hour / service group | Parquet in object storage | 7 days, configurable |
| `error_count_10s` | service, host, bucket_start | Columnar store such as ClickHouse | 2 h |
| `error_count_1m` | service, host, bucket_start | Same store | 48 h |
| `error_count_5m`, `error_count_1h` | service, host, bucket_start | Same store | 30 days, 90 days |
| `service_total_*` | service, partition_id, bucket_start | Same store, with errors and all events. A service spans many partitions, so a query takes the maximum within each partition and then sums. | Same as above |
| Alert rules and incidents | rule_id, incident_id | PostgreSQL | Until deleted |

Each count row holds `count`, `run_version` and `last_updated`. The event identity is `(agent_id, service, epoch, seq)`, and the agent assigns it before the first send. The epoch rises when an agent loses its local state.

In the worst case the count tables stay small. The 10-second table needs 1M x 720 x 50 B = 36 GB. The 1-minute table needs 144 GB, the 5-minute table 432 GB and the hourly table 108 GB. The total is about 720 GB per replica. Most keys have no errors in most buckets, so real use is much lower.

**Architecture:**

```text
 host agent (tail, redact, number, batch, disk spool)
      |  HTTP/2, gzip
      v
 L4 load balancer --> ingest tier (stateless: validate, clamp time, quota)
                          |  acks=all, min in-sync replicas = 2
                          v
            +---------------------------------+
            |  partitioned log (RF=3, 72 h)   |
            |  key = hash(service, host_bucket)|
            +---------------------------------+
               |               |              |
        group: counts    group: alerts   group: archive
               |               |              |
        dedupe, bucket   1 s partials     Parquet files
        emit every 1 s   per service          |
               |               |              v
               v          merge by service  object storage
        columnar store    2 active copies     |
        (10s,1m,5m,1h)         |              |
          ^    |               v              |
          |    v          notifier --> Slack, PagerDuty, email
          | query API + 1 s cache             |
          |    |                              |
          |    v                              |
          | dashboards                        |
          +------- correction job <-----------+
```

1. The agent reads log files, removes known secrets and numbers each event. It writes batches to a disk spool and deletes them only after a 202.
2. The ingest node validates the batch, adds `ingest_timestamp` and appends to the log.
3. The counting job removes duplicates, puts errors into 10-second and 1-minute buckets, and writes changed buckets once per second.
4. The alert job reads the same log through its own consumer group and keeps only recent counters in memory.
5. The archive job writes Parquet files. An object-storage outage slows only this group.
6. The query API adds up stored buckets and caches popular results for about 1 second.

**Deep dives:**

**1. Rolling windows from small buckets:** A rolling 1-minute count is the sum of the six newest 10-second buckets, including the open one. It therefore covers between 50 and 60 seconds. The 5-minute count adds 30 such buckets. The hour count adds 1-minute buckets, plus 10-second buckets at the edge. Waiting for a 1-minute window to close would add up to a minute of delay, so the job writes the open bucket every second.

**2. Correct counts after retries and crashes:** Duplicates enter in three places, and each needs its own fix.

- **Agent retries:** All events of one (agent, service) stream go to the same partition, and the agent sends them in order. The job stores the highest sequence number and a bitmap of the last 4,096 numbers for each stream. A batch holds at most 1,000 events, and a stream has at most 4 unconfirmed batches, so a normal retry always falls inside the bitmap. The state is about 512 bytes x 1M streams = 512 MB over the whole job. A set of 16-byte IDs for only 10 minutes at peak would need 9.6 GB before overhead. A number older than the bitmap goes to the late path, where the correction job can check it against the archive.
- **Ingest retries:** The ingest node may also resend a write to the log. An idempotent producer removes those copies inside one producer session, and the sequence check catches the rest.
- **Processor replays:** The job checkpoints offsets, sequence state and open buckets together every 10 seconds. After a crash it restores all three and replays. It writes the absolute bucket value, such as `count = 42`, and never writes `+1`.

One detail is easy to miss. Right after a restore, the job can briefly write a lower value than the one already stored. Within one `run_version`, a deduplicated count only grows, so the store keeps the maximum. The query reads the newest `run_version` and takes the maximum count for each key. It must do this itself, because a merge-based store such as ClickHouse removes old rows in the background and not at once. A correction run uses a higher `run_version`, so it can also lower a count.

This gives effectively-once counts inside the dedupe horizon. I would not claim exactly-once delivery across the whole system.

**3. Partitioning and hot keys:** Partitioning by service alone sends a crash-looping service to one partition. I use `hash(service, host_bucket)` with 64 host buckets, so a large service spreads over up to 64 partitions. Workers add up counts locally before any shuffle. A million errors for one key then become one small update per worker per second.

A single very noisy host still lands on one partition. The agent has a byte limit for that case. Above the limit it drops DEBUG first, then samples INFO, and it sends a summary with the exact number dropped at each level. The totals stay right even when the text is gone.

**4. The alert path:** A service is spread over many partitions, so no single consumer sees its full count. Each alert worker makes 1-second partial counts per service, and a second step merges them by service. State is small. A 60-second window with two 8-byte counters needs 60 x 16 B x 50k services = 48 MB. Longer windows use 10-second buckets.

- **Rules:** Workers receive rule changes from PostgreSQL as a stream and keep them in memory. The engine evaluates every second, which is better than the 30-second interval in the prompt, because a 30-second check would break the 5-second target.
- **Ratio rules:** The rule needs a minimum event count, so one error out of two events does not page anyone. Regular events can be 5 seconds late under my flush policy, so a ratio is evaluated on a window that ended a few seconds ago. A service that needs a fast ratio alert can use a shorter flush interval.
- **Noise control:** A rule fires at its threshold and resolves only at a lower level that holds for some time.
- **Duplicates:** The alert workers read the raw log, so they run the same sequence check as the counting job. Without it, one retried batch could push a service over its threshold.
- **Old data:** The window uses event time. A host that reconnects and sends an hour of old errors does not cause a false page.
- **Availability:** Two copies run in different zones, because a restart from a checkpoint can take longer than 5 seconds. Both may try to notify. A unique key on `(rule_id, incident_start_bucket)` in PostgreSQL blocks most repeats. The two copies can choose different start buckets, so the insert also checks for an open incident on that rule.

**5. Late data:** The live job keeps 1-minute buckets open for 1 hour. The state is at most 1M x 60 x 16 B = 960 MB. A record later than that goes to a late topic. The correction job recomputes the affected buckets from the archive and writes them with a higher `run_version`. The 5-minute and hourly rollups are recomputed from changed 1-minute buckets, so they never drift through repeated additions. Data older than 7 days is counted and rejected, because the archive no longer holds its neighbors.

**6. No silent loss:** Sequence numbers show gaps. If the job sees 91001 to 91128 and then 91200, it reports 71 missing events for that stream. A heartbeat from each agent carries its last sequence number and the time of its oldest unsent event. This catches the case where the last events are missing and nothing follows them. A 1 GB disk spool holds about 11 days for a normal host at 1 KB/s, but only about 33 minutes for a host at 500 KB/s.

**7. The keyword variant:** The same pipeline works with a different counting step.

- **Matching:** The worker splits the text on whitespace and looks up each token in a hash set of up to 1,000 keywords. The cost is linear in the text length. Substring or phrase matching would need an Aho-Corasick automaton.
- **Key:** Counts use `(keyword, service, minute, shard)`. The shard is the partition ID, so each worker writes its own rows and a hot word such as `error` never meets in one worker. The query takes the maximum within a shard and then sums over shards.
- **Storage:** I assume 100,000 active (keyword, service) pairs. Before the split into shards, that is 100k x 1,440 x 50 B = 7.2 GB per day, or 216 GB for 30 days. Shards multiply the rows for busy pairs, so a background job merges the shards of closed minutes.
- **Exact edges:** Minute buckets cannot answer a range that starts at 12:00:17.250. I keep small occurrence records of `(keyword, service, event_time_ms, count)`, also deduplicated, for 30 days. If 2% of records match, that is 20k/s x 40 B = 800 KB/s, or about 2.1 TB for 30 days at sustained peak. The query uses minute buckets for full minutes and occurrence records for the two edges.
- **Raw size:** At 1 KB per record the peak is 1 GB/s. Seven days at sustained peak is about 605 TB before replication. I would double the brokers and partitions checked above.
- **New keywords:** Counting starts when the keyword becomes active, and the response shows `active_from`. A backfill can read the 7-day archive. At 10 GB/s, a full scan of 605 TB takes about 17 hours, so backfills are scheduled work.
- **Progress:** The response carries the lowest watermark over the partitions. Idle partitions are left out so they do not hold it back.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Producer acknowledgment | `acks=all`, 2 in-sync replicas | A few milliseconds more per write | `acks=1` for DEBUG logs whose owners accept rare loss |
| Window type | Small buckets, updated each second | More writes than closed windows | Closed windows if a 1-minute delay is fine |
| Alert path | Separate consumer group | A third read of the log and two code paths | One path if alerts can wait for the store |
| Exactness | Dedupe state plus absolute writes | State and checkpoints | Plain at-least-once if small overcounts are fine |
| Host-level counts | Up to 1M keys | More rows | Top hosts only if the key count grows 10x |
| Raw log storage | One tier for 7 days | Old logs cost as much as new ones | Tiers of 24 hours hot, 7 days warm and 30 days cold, if users need longer retention |
| Count store | Columnar store | One more system to run | Managed metrics store if host-level counts are dropped |

The reference solution on the question page uses `acks=1` by default. I choose `acks=all` because the prompt forbids silent loss, and a few milliseconds hardly matter in a 5-second budget.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Ingest node dies | The agent gets no 202 and retries elsewhere | Dedupe removes the repeats |
| Broker or zone is lost | Replicas take over with short extra delay | Two in-sync replicas are still required |
| The whole log is down | Ingest returns 503 and agents write to disk | The spool limits the loss, and gaps are reported |
| Counting job crashes | It restores a checkpoint and replays | Dashboards show an older `as_of` |
| Count store is down | The job stops writing and its lag grows | The log holds 72 hours, and alerts continue |
| Object storage is down | Only the archive group falls behind | Page someone well before 72 hours of lag |
| Bad deployment changes counts | Counts are wrong | Replay with a new `run_version`, compare, then switch |
| Agent dies | The service seems to have zero errors | A missing heartbeat raises its own alert |

- **Main signals:** I track the delay from event time to visible count at p50 and p99, consumer lag in seconds per group, and watermark delay. I also track gaps, duplicates, late records, rejected events, dropped events by level, partition skew and spool use.
- **End-to-end check:** A test service writes a known number of errors each minute. A checker confirms the count and the alert. This finds problems that no single component reports.
- **Reconciliation:** An hourly job counts errors in the archive and compares the result with the stored counts.
- **Independent alerting:** The pipeline's own alerts must run on a separate system. The pipeline cannot report its own complete failure.

**Follow-ups:**

1. **How do you scale it?** I go stage by stage. The agent has CPU and byte limits. The ingest tier adds nodes. The log adds brokers, and it starts with spare partitions because changing their number remaps streams. The counting job adds workers up to the partition count and adds up locally. The store shards by hash(service, host), and the service totals live in their own table. The archive adds writers and merges small files. At 10 times the load, I would first ask whether agents can count errors themselves and send counts beside the logs.
2. **How do you reduce delay?** I start with a budget. The flush takes up to 500 ms, ingest and the log about 100 ms, the counting step up to 1 s, the store write up to 1 s and the cache up to 1 s. The sum is 3.6 s against a 5 s target. The alert path skips the store and the cache. It takes up to 500 ms to flush, 100 ms in the log, 1 s for a partial count and 1 s until the next evaluation. That is 2.6 s at worst and about 1.4 s on average, before the notification provider. The question page aims for less than 2 s. Emitting partial counts every 250 ms cuts the worst case to about 1.9 s. The next cuts are a 200 ms flush for errors, short consumer fetch waits (`fetch.max.wait.ms` and `fetch.min.bytes`), and ingest nodes that sit in the same zone as the partition leader.
3. **Why use Kafka before the store?** A direct write ties ingest availability to the store. The log absorbs an outage, lets several consumers read at their own speed and allows a replay after a bug.
4. **Why is a metrics product not enough?** It works well as the store and dashboard for the counts. A pull-based tool such as Prometheus reads numbers that are already aggregated, so something must still turn 1M raw logs per second into numbers.
5. **What about unstructured logs?** The agent or a parsing stage before the log applies versioned patterns per service. A line that fails to parse keeps its raw text and gets level UNKNOWN. I alert on the share of UNKNOWN lines, because a format change could otherwise hide errors.
6. **Can you promise exactly-once?** I promise effectively-once counts within the dedupe horizon. Transactions from log to sink are also possible, but they add delay equal to the checkpoint interval and limit the choice of store. Absolute writes avoid that delay.
7. **What if one source floods the system?** Host buckets, local adding and agent limits handle it. The ingest tier also has a quota per service, so one service cannot use the capacity of the others.
8. **How do you count an exact range?** Minute buckets cover full minutes, and occurrence records cover the edges, as in deep dive 7.
9. **What about very late records?** Up to 1 hour they change the live buckets. Up to 7 days the correction job handles them. After that they are rejected and reported.

**What a strong answer shows at each level:**

These bands are coaching guidance from this bank. The reports do not give a rubric.

- **Mid level:** The candidate draws a working pipeline with a durable log, a counting job, a store and an API. The candidate does the capacity arithmetic and avoids partitioning by service alone.
- **Senior:** The candidate also separates the three consumer groups, gives a delay budget and explains a crash between a store write and a checkpoint. The candidate handles late data and hot keys without a prompt.
- **Staff:** The candidate also questions the requirements. Examples are the request rate hidden in the flush interval, IDs that change on retry, zero errors from a dead agent, and corrections that must lower a count. The candidate plans for cost, replay, migration and ownership.
