# r022 answer: Logging and log aggregation system

**Short version:** An agent on each host batches logs, keeps a copy on disk and sends them to a stateless gateway. The gateway appends them to Kafka and only then says yes. Three independent consumers read Kafka. One builds compressed columnar segments for search, one keeps per-minute counts and alerts, and one serves live tail. Segments live in object storage, a small catalog in PostgreSQL says which segments exist, and query nodes cache the newest 7 days on SSD.

**Main judgment:** Logs are written all the time and read rarely. I therefore keep the write path cheap, build a light index and let queries scan a small amount of data. A full inverted index would make every write pay for a search that almost never happens.

**How to use 60 minutes:** Spend 7 minutes on questions, 6 on scale, 7 on the API and schemas, 12 on the diagram with both paths, 20 on two deep dives and 8 on failures and trade-offs. Reports about Rippling design rounds stress table schemas and the path of a query, so do not stop at boxes.

All sizes are assumptions from `question.md`. Rates per core and per node are planning figures that need a load test.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Does "aggregation" mean gathering logs or counting them? | Both | Counting needs its own path |
| Who reads the logs? | Internal engineers | Customer access would need hard isolation |
| How much data arrives? | 400,000 events/s, peak 1.2 million | It sets the size of every tier |
| Do people search free text or known fields? | Both, nearly always with a service and a time range | It decides the index |
| How fresh must search be? | 10 seconds | It sets the segment interval |
| May logs be lost? | Not after an acknowledgment | It sets replication |
| How long do we keep them? | 30 days, with 7 days fast | It dominates the cost |
| Can logs hold personal data? | They should not, but it happens | It needs redaction and access control |

**Priority order:** The services being logged come first, then ingestion, then alerts, then search. When something must give way, search slows down first.

## **Scale:**

**Traffic:**

- Average: 400,000 events/s x 500 B = 200 MB/s raw. Peak: 1.2 million x 500 B = 600 MB/s.
- Per day: 200 MB/s x 86,400 s = 17.28 TB raw, or about 34.6 billion events.
- Per host: 400,000 / 20,000 = 20 events/s, or 10 KB/s.
- Requests: with one batch per host per second, 20,000 requests/s. If a host sends one batch for each of its three services, the requests hold several batches and their number stays the same.

**Kafka (batches compress about 3 to 1):**

- Peak in: 600 / 3 = 200 MB/s. With three replicas, disks write 600 MB/s.
- I run 9 brokers over three zones. Each broker then writes about 67 MB/s at peak. After a zone is lost, two replicas remain on 6 brokers, so the figure per broker stays about 67 MB/s.
- Retention of 24 hours: 66.7 MB/s x 86,400 s x 3 = 17.3 TB.
- 128 partitions carry about 4.7 MB/s raw each at peak.

**Segments (columnar data compresses about 8 to 1, and the index adds 15%):**

- Per day: 17.28 / 8 x 1.15 = 2.48 TB.
- Object storage for 30 days: 74.5 TB.
- Audit class: 1% x 2.48 TB x 365 = 9.1 TB.
- SSD cache for 7 days with two copies: 2.48 x 7 x 2 = 34.8 TB. On 12 query nodes that is 2.9 TB each.

**Comparison with a full inverted index:** If the index and the stored document together equal the raw size, 7 days with two copies need 17.28 x 7 x 2 = 242 TB of SSD. That is about 7 times more.

**Queries (12 nodes x 16 cores = 192 cores, 1 GB/s of raw data scanned per core):**

| Search | Raw data in range | Core time without any skipping |
|---|---|---|
| Typical service, 1 hour (0.1 MB/s) | 360 MB | 0.36 s |
| Largest service, 1 hour (5% of traffic) | 36 GB | 36 s, or 0.19 s on all cores |
| All services, 24 hours | 17.28 TB | 17,280 s, or 90 s on all cores |

In an incident, 500 engineers who each search every 10 seconds make 50 searches/s. Typical searches then use 50 x 0.36 = 18 cores. Five searches per second on the largest service would use 180 cores and fill the cluster. The query tier therefore needs block skipping and limits per user.

**Conclusion:** Ingest bandwidth is modest. The hard parts are the cost of storage, wide searches, one noisy service and correct counts after retries.

## **API:**

```text
POST /v1/logs                                   (zstd, called by agents)
  { "agent_id": "h-123", "batches": [
      { "service": "payroll-api", "epoch": 7, "first_seq": 91001,
        "events": [ { "ts": "...", "level": "ERROR", "message": "bank gateway timeout",
                      "trace_id": "t2", "attrs": { "company_id": "c9" } } ] } ] }
  202 { "results": [ { "service": "payroll-api", "acked_through": 91128, "rejected": 0 } ] }
  429 or 503 with Retry-After                   (the agent keeps the batch)

POST /v1/search
  { "from": "...", "to": "...", "service": ["payroll-api"], "level": ["ERROR"],
    "text": "gateway timeout", "attrs": { "company_id": "c9" }, "limit": 100, "cursor": null }
  200 { "events": [...], "next_cursor": "...", "searchable_through": "...",
        "partial": false, "scanned_bytes": 41200000 }

POST /v1/search-jobs   -> 202 { "job_id": "..." }        (wide searches, result in object storage)
GET  /v1/counts?service=&level=ERROR&from=&to=&step=60
GET  /v1/tail?service=payroll-api&level=ERROR            (server-sent events)
POST /v1/alert-rules   { "service", "level", "kind": "count|ratio|no_logs", "threshold",
                         "window_s", "channel" }
PUT  /v1/services/{service}/policy   { "retention_class", "daily_quota_gb", "sample_debug" }
```

- **Meaning of 202:** Kafka holds the batch on at least two replicas. Search sees it a few seconds later.
- **`searchable_through`:** The answer says how fresh the index is. An engineer must be able to tell "no errors" from "the index is behind".
- **`partial`:** This is true when a query node failed or the time limit was reached.

## **Data model:**

**Event row, stored by column inside a segment:**

```text
ts            event time, set by the host
ingest_ts     set by the gateway
service, host, level
message       text
trace_id      optional
attrs         map of string to string
agent_id, epoch, seq      identity together with service, set once by the agent before the first send
```

Rows in a segment are sorted by `(service, ts)`. Each block has about 8,000 rows. A block stores the minimum and maximum time, and Bloom filters over message words, `trace_id` and `attrs` values. A Bloom filter can say "this word is certainly not here", so the query skips the block.

**Catalog in PostgreSQL:**

```sql
CREATE TABLE segments (
  segment_id       uuid PRIMARY KEY,
  retention_class  text NOT NULL,           -- normal | audit
  service_group    int,                     -- hash(service) % 64, null before compaction
  min_ts           timestamptz NOT NULL,
  max_ts           timestamptz NOT NULL,
  level_no         int NOT NULL,            -- 0 = 5 s, 1 = 1 min, 2 = 1 hour
  object_key       text NOT NULL,
  bytes            bigint NOT NULL,
  added_version    bigint NOT NULL,         -- catalog version that added it
  removed_version  bigint                   -- set when compaction replaces it
);
CREATE INDEX ON segments (min_ts, max_ts);
-- A search at version v keeps rows with added_version <= v
--   AND (removed_version IS NULL OR removed_version > v).

CREATE TABLE ingest_progress (
  partition_id     int PRIMARY KEY,
  next_offset      bigint NOT NULL,
  dedupe_state     bytea NOT NULL           -- last seq of each (agent, service) stream
);

CREATE TABLE log_counts (                   -- in the columnar store
  service text, level text, minute timestamptz, partition_id int,
  count bigint,                             -- the full value, never a "+1"
  PRIMARY KEY (service, level, minute, partition_id)
);

CREATE TABLE alert_rules     (rule_id, service, level, kind, threshold, window_s, channel, owner);
CREATE TABLE alert_incidents (incident_id, rule_id, opened_at, resolved_at);
-- a partial unique index on rule_id WHERE resolved_at IS NULL allows one open incident per rule
CREATE TABLE service_policy  (service, team, retention_class, daily_quota_gb, sample_debug);
```

**Size of the catalog:** After hourly compaction, a day has 2.48 TB / 256 MB, or about 9,700 segments. Thirty days are about 291,000 rows, which one PostgreSQL primary with a standby handles easily. Replaced level 0 rows stay for one more hour, which adds about 92,000 rows.

**Catalog version:** Each commit raises one counter row in the same transaction. Commits therefore become visible in version order, and a reader at version v can never miss an earlier commit that is still open. About 26 short commits per second are a light load for that row.

**Size of the counts:** Closed minutes are merged into one row for each service and level. With 5 levels, that is 2,000 x 5 x 1,440 = 14.4 million rows per day at most, or about 720 MB at 50 B per row.

## **Architecture:**

```text
 host: service -> stdout or file -> agent (parse, redact, number, batch, disk spool)
                                      | HTTPS, 1 s batches
                                      v
                        gateway (auth, validate, redact, quota)     stateless
                                      | acks=all, 2 in-sync replicas
                                      v
              +--------------------------------------------------+
              | Kafka: 128 partitions, 3 replicas, 24 h          |
              | key = hash(service, host)                        |
              +--------------------------------------------------+
                 |                     |                    |
          segment builders       counter job           tail gateways
          dedupe, sort,          per-minute counts     filter, SSE
          write every 5 s          |        |               |
             |       |             v        v               v
             |       |        count store  alert engine   engineer
             v       v             ^        |
     object storage  catalog       |        +--> pager, chat, email
     (segments) <--- compactor     |
          |          |             |
          v          v             |
     query nodes (SSD cache) <- query API <- UI
```

**Write path:**

1. The service writes to standard output or a local file, so it never waits for the network.
2. The agent parses the line, removes known secrets and gives each event a sequence number. It writes the batch to its disk spool and sends it.
3. The gateway checks identity and quota and appends the batch to Kafka. It answers 202 after two replicas have it, and the agent then deletes its copy.
4. A segment builder reads its partitions, removes repeats, sorts the rows and writes one segment to object storage every 5 seconds.
5. The builder commits the segment row and its new Kafka offset in one PostgreSQL transaction. The segment is now searchable.
6. The compactor merges small segments every minute and again every hour.

**Read path for a search:**

1. The query API checks which services the user may read and adds that filter itself.
2. It reads the catalog version and picks segments whose time range and service group match.
3. It sends work to the query nodes that hold those segments, newest first.
4. Each node finds the service in the sort order, checks the Bloom filters and scans only the blocks that remain.
5. The API merges results by time and stops as soon as it has 100 events and no unread segment can hold a newer one.
6. The cursor holds the catalog version and the last `(ts, agent_id, service, epoch, seq)`. The next page therefore sees the same data, even while new logs arrive.

**Freshness budget:** The agent takes 1 s, the gateway and Kafka 0.1 s, the segment interval 5 s, the upload 1 s and the catalog refresh 1 s. The sum is about 8 s, which is inside the 10 s target.

## **Deep dives:**

### 1. How to index logs

| Option | Write cost | Search cost | Fits when |
|---|---|---|---|
| Full inverted index (Elasticsearch, OpenSearch) | High in CPU and disk | Fast for rare words over any range | Search is constant and the volume is moderate |
| Labels only, then scan (the Loki approach) | Very low | Slow for a rare word over a wide range | People always pick a service |
| Columnar blocks with Bloom filters | Low | Fast with a service or a rare word, slow for a common word everywhere | Volume is high and queries vary |

I choose the third option, because nearly every search has a time range and a service. Sorting by service makes that case cheap.

**Finding a rare word:** Suppose a trace id appears in few blocks, and the filters give 1% false positives. The search over 24 hours for all services then scans about 1% of 17.28 TB, which is 173 GB. That is 0.9 s on 192 cores.

**Cost of the filters:** Reading them is not free. A day has 34.6 billion / 8,000 = 4.3 million blocks. At about 10 bits per value, a `trace_id` filter takes 10 KB per block, or 43 GB for the day. That is 3.6 GB per node, or 1.2 s at 3 GB/s from SSD. I store the filters of each column separately, because reading all of them would cost about 324 GB (the 15% index share).

**Where filters do not help:** A common word such as `timeout` is in most blocks. The newest-first order often fills a page early. When it does not, the time limit returns a partial result and offers a background job. Bloom filters over words also do not support a search for part of a word, and I would say so in the UI.

**High-cardinality fields:** A label index on `company_id` or `trace_id` would create a separate stream for each value. Here those fields are ordinary columns, so a new value costs nothing special.

### 2. No loss and no duplicates

Repeats enter in two places.

- **Agent retry:** The reply was lost, so the agent sends the batch again. All events of one (agent, service) stream have the same Kafka key, and the agent keeps one batch in flight for each stream. The builder stores the last `(epoch, seq)` of each stream and drops anything at or below it. A delayed copy from a slow gateway is dropped the same way.
- **Builder crash:** The builder wrote a segment and died before the commit. The Kafka offset, the dedupe state and the segment row change in one transaction, so none of them moved. The next builder reads the same events again. The first file has no catalog row, and a cleanup job deletes it later.

**Two builders at once:** After a slow pause, an old builder may still think it owns a partition. The transaction updates `next_offset` only if it still equals the offset where the builder started. One builder wins, and the other gets zero updated rows and rolls back.

**Size of the dedupe state:** 20,000 hosts x 3 services = 60,000 streams, or about 470 for each partition. At 40 B each, that is 19 KB. With 25.6 commits per second, PostgreSQL takes about 480 KB/s.

**Gaps:** Sequence numbers also show loss. When the agent must drop events, it sends a record with the exact number of dropped events. A gap without such a record is a real defect and raises an alarm.

**The limit of the promise:** An agent that loses its disk state starts a new epoch. It may then send some old lines again as new events. I promise that retries are removed, and I do not promise exactly-once delivery from the application to the index.

### 3. Counts and alerts

The counter job is a separate Kafka consumer group, so a slow search cluster cannot delay an alert. It applies the same sequence check.

- **Safe replays:** The job saves its Kafka offsets, dedupe state and open minute buckets together in a checkpoint. After a crash it restores them and replays. It writes the full count, such as `count = 42`, and the same write twice gives the same result.
- **Why `partition_id` is in the key:** One service is spread over many partitions, so several workers count it. Each worker owns its own rows, and a query adds them.
- **Short dip after a crash:** A restored worker can briefly write an older, lower value. Within one minute bucket a correct count only grows, so the store keeps the larger value.
- **Late events:** A bucket stays open for one hour. Later events change the search index, and an hourly job recounts the affected minutes from the segments.
- **Rules:** The engine merges partial counts for each service and checks rules every 10 seconds. Agent delay, Kafka and one check take about 12 seconds, inside the 30 second target.
- **Noise:** A ratio rule needs a minimum number of events. A rule closes only after the value has stayed below the threshold for some time. The unique index allows one open incident for each rule.
- **Silence:** A `no_logs` rule catches a dead service, which otherwise looks like a service with zero errors.

### 4. One noisy service

A crash loop can make one service log 100 times more than usual.

1. **Agent:** Each service on a host has a byte limit. Above it, the agent drops DEBUG first and then samples INFO. ERROR has its own larger limit. The counts of dropped events are sent, so totals remain honest.
2. **Gateway:** Each service has a rate quota. Above it, the gateway asks agents to sample. It does not answer 429 for long, because the backlog would only move to the disks of the hosts.
3. **Kafka:** The key contains the host, so the load spreads over many partitions. A key with only the service would overload one partition.
4. **Owner:** The team sees its daily volume and gets a message when its budget is nearly used.

### 5. Compaction, tiers and retention

Builders make 128 / 5 = 25.6 segments per second, or 2.2 million per day. Search over that many files would be slow.

| Level | Made every | Files | Average compressed size |
|---|---|---|---|
| 0 | 5 s | 1,536 per minute | about 1 MB |
| 1 | 1 minute, one per service group | 64 per minute | about 27 MB |
| 2 | 1 hour, split at 256 MB | about 400 per hour | 256 MB |

- **Audit files:** The table counts the normal class only. A builder also writes a small audit file when it has audit events, and the same commit covers both files.
- **Atomic swap:** One transaction marks the old segments as removed and adds the new ones. A running search keeps its catalog version. The files are deleted one hour later, and cursors expire at that point too.
- **Pruning gets better:** Level 0 files hold most services. From level 1, a search for one service opens 1 of 64 groups.
- **Placement:** Two query nodes in different zones cache each recent segment. Object storage holds the durable copy, so a lost node loses no data.
- **Retention:** Files are separated by retention class and hour. Expiry deletes whole files and never rewrites rows.
- **Older than 7 days:** A search reads from object storage, runs as a job and takes longer.

### 6. Live tail

Tail reads Kafka directly, so it does not wait for a segment. One service is spread over many partitions, and one gateway cannot read all the traffic for every viewer.

- **Split the work:** Tail workers share the 128 partitions. Each worker holds the filters of the open sessions and sends only matching events to the gateway that holds the viewer's connection.
- **Slow viewer:** The gateway limits each session to a few hundred events per second. Above that it drops events and shows how many it dropped, because no person can read faster.
- **Promise:** Tail is best effort and starts from now. A viewer who needs every event uses search.

### 7. Personal data and access

A company that handles payroll and employee records must plan for mistakes here.

- The agent and the gateway remove patterns such as bank account numbers and access tokens. Pattern matching misses cases, so a logging library with typed fields is the better first defense.
- Access is given per service, and the query API enforces it. Every search is itself written to the audit class.
- Data is encrypted in transit and at rest.
- To delete one person's data early, a job finds the matching segments, rewrites them without those rows and swaps them in the catalog. The 24-hour Kafka copy expires by itself.

## **Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| Kafka between gateway and storage | Storage can fail while ingestion continues, and three consumers share one write | A cluster to run | Small scale, where agents write to a managed service |
| `acks=all` | Survives a zone | A few milliseconds | DEBUG logs whose owners accept loss |
| Light index | About 7 times less SSD | Slow search for common words over all services | Search becomes the main workload |
| Object storage as the durable copy | Cheap, and query nodes can be replaced | Upload adds about a second | Search must be fresh within a second |
| 5 s segments | Meets 10 s freshness | Many small files to merge | Freshness of a minute is enough |
| Separate counting path | Alerts work when search is down | Two code paths that must agree | A small system can query the store for alerts |
| Sampling under overload | Protects everyone else | Some text is lost, with a record of how much | Audit logs, which are never sampled |

**Build or buy:** I would say aloud that a managed product or an open-source stack is the right first choice for most companies. At 17 TB per day the cost can justify a custom platform, and the interviewer probably wants to see the parts.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Host dies | Unsent events are lost | Accept it, and raise a missing-heartbeat alert |
| Gateway dies | Agents retry elsewhere | The sequence check removes repeats |
| Kafka loses a zone | Two replicas remain, and writes continue | Restore the third copy |
| Kafka is fully down | The gateway returns 503, and agents write to their spool | See the arithmetic below |
| Builders are down | Search becomes stale, and `searchable_through` shows it | Replay from Kafka, within 24 hours |
| Catalog is down | No new segments and no new searches | Fail over to the standby, while ingestion, counts and tail continue |
| Object storage is down | Builders stop committing | Kafka holds 24 hours, and cached segments can still be searched |
| Query node dies | Its second copy answers | Load the missing segments on another node |
| One very large search | It uses all the cores | Limits on scanned bytes per user, a time limit and a separate pool for jobs |
| Bad parser release | Fields are empty or wrong | Keep the raw line, watch the UNKNOWN share and roll back |

**Spool time:** A 2 GB spool at 10 KB/s raw, compressed 3 to 1, lasts 600,000 s, or about 7 days. A host that logs 5 MB/s fills it in 20 minutes. The spool then drops DEBUG first and records the number.

**Catch-up time:** Builders can process 1,200 MB/s raw. A one-hour outage at average traffic leaves 720 GB. The spare capacity is 1,000 MB/s, so they catch up in 12 minutes.

**What I watch:**

- Time from event to searchable at the 50th and 99th percentiles. A test service writes a known event every few seconds and searches for it.
- Consumer lag in seconds for each group. I page someone long before it reaches 24 hours.
- Dropped events by service and level, unexplained gaps and spool use.
- Search latency, partial results and bytes scanned by user.
- Segment count per hour, which shows a compactor that falls behind.
- An hourly comparison of counts from segments with counts from the counter job.

**The platform must not watch only itself:** Its own logs go to a small separate system, and so do its alerts. A gateway error that creates a log, which creates another gateway error, is a loop to prevent.

## **Follow-ups:**

**1. What happens when the queue is down?**
Agents keep batches in the disk spool and retry with growing, random waits. Services do not notice. Search, counts and tail become stale and say so. After recovery the gateway limits the rate, so the backlog does not hide fresh logs for long.

**2. How do you avoid duplicates and wrong counts?**
The agent numbers events before the first send. The builder and the counter each drop numbers that they have seen. The builder commits data and progress in one transaction, and the counter writes full values.

**3. Why not Elasticsearch for everything?**
It is a good answer at a lower volume, and it gives better text search. At this volume it needs about 7 times more SSD under my assumption, and indexing uses much more CPU. It also ties ingestion to index health unless a queue stands in front. I would choose it when rare-word search over all services is the main use.

**4. What happens when one service logs 100 times more?**
The agent samples it, the gateway applies its quota and the host in the key spreads the rest. Other services keep their capacity. Its team gets a message with the numbers.

**5. How do you search 30 days?**
The API estimates the bytes first. A small search runs directly on object storage. A large one becomes a job in a separate pool and writes its result to a file. For a question such as "how often did this happen", the counts often answer without a scan.

**6. How do you handle late events and wrong clocks?**
I store both the event time and the arrival time. The gateway replaces a time more than 5 minutes in the future with the arrival time and marks the event. Events more than an hour old go to separate late segments, so one old event does not widen the time range of a normal segment.

**7. How do you delete the data of one person or customer?**
I search for the id, rewrite the affected segments and swap them in one transaction. The old files go away after an hour. It is slow work, so I group requests and run them daily. The better plan is to log only internal ids.

**8. How do you find all logs of one request?**
The first service creates a trace id, and every service passes it on and logs it. The Bloom filter on `trace_id` skips almost all blocks. The UI also sends a narrow time range, which helps even more.

**9. How do you cut the cost in half?**
I look at the volume by service first, because a few services usually make most of it. Then I drop DEBUG at the agent, sample repeated INFO lines and shorten the fast tier from 7 days to 3. The last step cuts SSD from 34.8 TB to 14.9 TB, or by 57%, and slows searches for older logs.

**10. What changes at ten times the traffic?**
Gateways, builders and query nodes scale by adding machines. Kafka needs more brokers and more partitions. Changing the partition count moves streams, and that breaks the sequence check, so I create a new topic and drain the old one. The catalog grows to about 2.9 million rows, which PostgreSQL still handles. Above that, I would run several separate cells and assign services to them. For more regions, each region keeps its own logs, and the query API asks all of them.

**Adjustments for the variants:**

- **Counts first:** Keep the agent, the gateway, Kafka and the counter job. Replace the search path with cheap raw files in object storage.
- **Customer-facing logs:** Put the customer id first in the sort order and in the file layout. Add an encryption key and a quota for each customer.
- **Audit log:** Block the operation when the record cannot be stored. Write it in the same database transaction as the change, then ship it from an outbox table. Never sample, and use write-once storage.
- **Small scale:** 50 hosts at 10 KB/s are 0.5 MB/s, or about 43 GB per day. Use an agent and a managed log service, or one replicated search cluster. Kafka is not needed.

## **What a strong answer shows at each level:**

The source gives no level and no rubric, so these bars are this bank's judgment.

- **Mid level:** The candidate asks what aggregation means and draws agent, queue, storage and search. The design has batches, retention and a sensible partition key. The candidate can write the event schema.
- **Senior:** The candidate does the storage arithmetic and uses it to choose the index. The candidate explains a crash between writing data and saving progress, protects the platform from one noisy service and separates alerts from search. The query path goes down to blocks and pruning.
- **Staff:** The candidate also questions the need to build, plans for personal data and gives teams budgets for their volume. The answer says what is not promised, how the platform is watched from outside and how the partition count changes later.

**Common mistakes:**

- The candidate draws Kafka and Elasticsearch and cannot say what each one protects against.
- The service sends logs over the network on its request path.
- The partition key is only the service, so one noisy service fills one partition.
- The candidate says "exactly once" and has no answer for an agent retry.
- The search result does not show that the index is behind.
