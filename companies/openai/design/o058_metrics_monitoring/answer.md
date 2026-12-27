# o058 answer: Metrics monitoring system

**Short version:** An agent on each host pushes batches to stateless gateways, which append them to a replicated log. Time-series storage and a streaming alert path both read that log. Dashboards query storage. Critical alerts never wait for storage, and that is how they meet 2 seconds. Host heartbeats use their own path to three detectors, so a slow log cannot make the fleet look dead.

**How to use this page:** The reported interviewer wanted one or two areas in depth and did not want a full design. Give the scope, the numbers and one complete flow in about 18 minutes. Then offer deep dives 1 and 2, and let the interviewer change the choice. The candidate suspected that the overall design was graded too, so do not skip the outline.

All sizes and latency targets below are assumptions from `question.md`, because the report gives none. Rates per core, per node and per operation are planning figures that need a benchmark.

## **Clarify:**

Ask these questions first, and write the answers where the interviewer can see them.

| Question | Assumed answer |
|---|---|
| What sends the metrics: servers, devices or an application? | Servers, and the variant table below covers the rest |
| Which one or two areas do you want in depth? | Alert path, then storage and cardinality |
| How many hosts and series are there? | 20,000 hosts with 500 series each |
| How fresh must data be? | 1 second for critical series and 10 seconds for the rest |
| Is there a latency target, and what does it measure? | Under 2 seconds at p99, for queries and for condition to notification |
| Is a duplicate page worse than a missed page? | A missed page is worse |
| Does "worker" mean a host or a process? | Both |
| Can the instrumented code be latency sensitive? | Yes, some code runs on the request path of a live service |
| How long do we keep data? | 15 days raw, 90 days at one minute, two years at one hour |

**Say this aloud:** "I will sketch the whole flow first, so that we agree on the parts. Then I suggest the alert path and the storage engine as the two areas to explore. Would you like a different pair?" This sentence gives the interviewer an early chance to redirect you.

**If the prompt is a variation:** Keep the same flow, and say which part changes.

| Variation | What stays | What changes | Best focus areas |
|---|---|---|---|
| Dashboard first | Ingestion and storage | Live charts read the stream, and closed time ranges come from a cache | Rollups, and query fan-out (deep dive 4) |
| Alerting first | Ingestion | Rules, state and delivery become the core | Alert path (deep dive 1), failure detection (deep dive 3) |
| IoT or grid devices | Log, storage and queries | Devices are often offline, so silence is normal and old points are normal | Late data and device state |
| Model-serving fleet | The full design | New signals: time to first token, tokens per second, queue depth, GPU memory and GPU errors | Histograms, and labels for model and version |

**Numbers for the device case:** One million devices that report every 10 seconds send 100,000 samples per second, so the rate is easy. A mass reconnect is the hard part. If every device returns after one hour offline, each brings 360 points, which is 360 million points in total. Devices should wait a random time of up to 10 minutes before they upload. That spreads the backlog to about 600,000 points per second, on top of live traffic. The one-hour limit on late points in deep dive 2 must also grow to the longest outage that reports have to correct.

## **Scale:**

**Series and samples:**

```text
active series    = 20,000 hosts x 500                  = 10,000,000
standard rate    = 20,000 x 450 / 10 s                 =    900,000 samples/s
critical rate    = 20,000 x  50 /  1 s                 =  1,000,000 samples/s
total                                                  =  1,900,000 samples/s
per host         = 450/10 + 50                         =         95 samples/s
batches          = 20,000 hosts x 1 per second         =     20,000 requests/s
```

The batches are not spread evenly over the second. Deep dive 1 aligns the critical samples to the clock and spreads the sends over 100 ms. The gateways therefore see bursts of about 20,000 / 0.1 s = 200,000 requests per second, and I would size them for the burst.

**Network and log, before compression:** One point is 24 bytes (series id 8, timestamp 8, value 8).

```text
one host         = 95 x 24                             = 2.28 KB/s
fleet            = 1.9M x 24                           = 45.6 MB/s
agent buffer     = 2.28 KB/s x 3,600 s                 = 8.2 MB for one hour
log, 6 hours     = 45.6 MB/s x 21,600 s                = 0.98 TB, or 2.95 TB with 3 copies
```

**Storage:** Delta-of-delta timestamps and XOR-coded values usually compress a sample to between 1 and 2 bytes. The plan uses 2 bytes.

```text
samples per day  = 1.9M x 86,400                       = 164 billion
raw per day      = 164B x 2 bytes                      = 328 GB per copy
raw, 15 days     = 328 GB x 15                         = 4.9 TB per copy, 14.8 TB with 3 copies
1-min rollups    = 10M x 1,440 x 8 bytes               = 115 GB/day, or 10.4 TB for 90 days
1-hour rollups   = 10M x 24 x 8 bytes                  = 1.9 GB/day, or 1.4 TB for 2 years
```

A gauge rollup stores the minimum, maximum, sum and count, so it costs about 4 x 2 = 8 bytes. A counter rollup stores the first value, the last value and the increase after correcting for restarts, and it fits in the same 8 bytes. Those fields matter because a minimum and a maximum cannot give a correct rate across a restart.

```text
local disk       = (4.9 + 10.4 + 1.4) TB x 3 / 24 nodes = 2.1 TB per node
```

That fits on local SSD, so every retained block stays on the storage nodes. Object storage holds a second copy for recovery and for large offline scans.

**Hot memory:** The last two hours stay in memory.

```text
samples          = 1.9M x 7,200 s x 2 bytes            = 27 GB
series overhead  = 10M x 4 KB (labels, index, buffers) = 41 GB
three copies     = 68 GB x 3                           = 205 GB
24 storage nodes = 205 / 24                            = 8.5 GB and 237,500 samples/s per node
```

**Lesson from the numbers:** The bytes are modest. The number of active series costs more memory than the samples do, so label cardinality is the main scaling risk.

## **API:**

**In-process library:** The handle is resolved once at startup, so the hot call does no lookup.

```text
Counter   c = registry.counter("requests_failed", {service: "chat"})
c.add(1)
gauge.set(value)
histogram.observe(value)
```

**Services:**

```text
POST /v1/write          {host_id, boot_id, batch_seq, series_defs[], samples[]}
     202 only after the log has committed the batch
     429 with retry_after when the tenant is over quota
     400 lists the rejected samples, and the agent does not retry them

GET  /v1/query_range    ?expr=&start=&end=&step=
     {series[], resolution_used, partial: bool, missing_shards[]}

PUT  /v1/rules/{id}     {expr, op, threshold, for, interval, class, no_data, labels, policy_id}
POST /v1/silences       {matchers, start, end, reason}
GET  /v1/alerts         ?state=firing
POST /v1/heartbeat      {host_id, boot_id, seq, workers: [{id, state, progress}]}
```

**Query example:** The sample rule becomes `sum(rate(errors[1m])) by (service) / sum(rate(requests[1m])) by (service) > 0.01 for 5m`.

The `partial` flag matters. A chart that silently drops a shard looks like a real fall in traffic.

## **Data model:**

| Entity | Key | Fields | Store |
|---|---|---|---|
| Series | `series_id` = hash(tenant, name, sorted labels) | labels, type, unit | time-series index |
| Sample | (`series_id`, `timestamp`) | value | time-series blocks |
| Label index | (tenant, label name, label value) | sorted list of series ids | time-series index |
| Host inventory | `host_id` | zone, rack, owner, state (active, draining, retired) | relational |
| Rule | `rule_id` | tenant, expression, threshold, for, interval, policy | relational, versioned |
| Alert state | (`rule_id`, group labels) | state, since, episode id, version | replicated store with compare-and-set |
| Notification | (`episode_id`, transition, receiver) | status, attempts | same store, used as an outbox |

- **Counters are cumulative:** The agent sends the running total. A lost sample then costs detail and does not lose the count. The query detects a restart when the value falls.
- **Order of operations:** Compute the rate of each series first and sum the rates after that. The other order treats a restart of one process as a large drop.
- **Histograms use shared bucket boundaries:** Bucket counts add across hosts, so the platform can compute a fleet p99. Averages of per-host p99 values are not a fleet p99.
- **Hash collisions:** The index stores the full label set and compares it when a series is created.

## **Architecture:**

```text
 HOST
 +---------------------------------------------+
 | process: per-thread counters in shared mem  |
 |        | read once per second or 10 s       |
 | agent: batch, compress, 1 h disk buffer     |
 +----+----------------------------------+-----+
      | samples (push)                   | heartbeat, 1 per second
      v                                  v
 +-----------+                   +------------------+   probe
 | gateways  | auth, validate,   | failure detectors|---------> host
 | stateless | quota             | one per zone     |
 +-----+-----+                   +--------+---------+
       v                                  | verdict by 2 of 3
 +---------------------------+            |
 | replicated log, 3 zones   |            |
 | critical | standard topic |            |
 +----+-----------------+----+            |
      |                 |                 |
      v                 v                 |
 +-----------+   +--------------+         |
 | storage   |   | stream       |         |
 | nodes x24 |   | aggregators  |         |
 | (hot 2 h) |   | 1 s buckets  |         |
 +--+-----+--+   +------+-------+         |
    |     |             v                 v
    |     |      +-------------------------------+
    |     +----->| alert evaluators (two active) |
    |   slow     +---------------+---------------+
    |   rules                    v
    |            +-------------------------------+
    |            | alert state + outbox (CAS)    |
    |            +---------------+---------------+
    v                            v
 +--------------+        +----------------+
 | query service|        | notifier: group|--> PagerDuty, Slack, email
 | dashboards,  |        | silence, retry |
 | API          |        +----------------+
 +--------------+

 Storage nodes also upload each finished block to an object store.
```

**Write path:** The agent sends one batch per second. A gateway checks identity, schema and quota. It then appends the batch to the log and returns 202 after two of three log replicas have it.

**Read path:** The query service finds series through the label index, sends the work to the shards, and merges partial aggregates. It picks raw data or a rollup from the requested step.

**Two alert paths:** Critical rules run on the stream. Standard rules run as queries against hot storage every 15 seconds. Both paths write to one alert state store and share one notifier.

## **Deep dives:**

The first two dives are my suggested focus. The other four are ready if the interviewer prefers them.

### 1. The alert path, with a 2 second target

The 2 second target is our own assumption. It is strict on purpose, because it shows which steps cost time. A rule on a 10 second series cannot meet a 2 second limit, because the data itself is too old. Say this early if the interviewer asks for fast alerts. The promise covers rules on critical series only.

**Budget for a critical rule:**

| Step | Upper limit |
|---|---:|
| Wait for the next 1 second sample | 1,000 ms |
| Agent flush with up to 100 ms of send jitter, network and gateway | 160 ms |
| Log commit on two of three replicas | 50 ms |
| Consumer read | 50 ms |
| Wait for late points before a bucket closes | 250 ms |
| Evaluate the rule | 50 ms |
| Commit the state change and the outbox row | 20 ms |
| Notifier call until the provider accepts it | 200 ms |
| **Total** | **1,780 ms** |

The budget leaves 220 ms. Percentiles do not add exactly, so the platform also measures the full path with a test metric. If the margin is too small, sampling every 500 ms saves 500 ms and doubles the critical rate to 2 million samples per second.

**Samples are aligned to the clock:** Each agent takes its critical samples on the whole second of a synchronized clock. All samples in one bucket then share a timestamp, and the bucket can close 250 ms after they start to arrive. If each host sampled at a random phase, a sample could wait up to one more second for its bucket to end. The total would then reach about 2,780 ms and miss the limit.

**Aggregation in two stages:** The critical topic has 32 partitions keyed by series, so each one carries 1M / 32, or about 31,000 samples per second. The first stage computes a partial sum for each rule group. The second stage collects the partial sums for one group and closes the bucket.

**Duplicates:** The first stage keeps the latest (timestamp, value) for each series and bucket. It sets a slot and never adds to it, so a repeated batch changes nothing.

**Silent hosts:** The evaluator does not wait for every host. It closes the bucket after 250 ms and records coverage, which is the share of expected series that arrived. If coverage is below 90%, the rule keeps its current state, its timer freezes, and a separate `NoData` alert is raised after one minute. The heartbeat path explains why the hosts are missing.

**State machine:**

```text
          true                 true for 5 min
   OK ------------> Pending ------------------> Firing
    ^                  |                          |
    |      false       |                          | false for 1 min
    +------------------+                          v
    +----------------------------------------- Resolved (sends recovery)

   Low coverage in any state: keep the state, freeze the timer, raise NoData after 1 min.
```

**One caution for the interviewer:** The sample rule can never page sooner than five minutes after the errors start. A severe outage needs a second rule, such as error rate above 20% for 10 seconds.

### 2. Storage engine and cardinality

**Short comparison:** Metrics are appended in time order, are almost never updated, and are read as ranges of one series. I want an engine that writes in sequence and keeps each series together. An SSTable is a file of key-value pairs that is sorted by key and never changed after it is written.

| | Time-series engine on sorted immutable blocks | Relational with B-tree indexes | General key-value or wide-column |
|---|---|---|---|
| Write path | Append to memory and a log, then flush whole blocks | Updates table and index pages for each row | Also append first, so it handles the rate |
| Size of a sample | About 2 bytes | About 48 bytes with a row header, before indexes | Between the two, since keys repeat |
| One day of raw data | 0.33 TB | About 7.9 TB before indexes | Depends on the encoding |
| Compaction | Merges by time window, and retention drops a whole block | Deletes leave dead rows to clean up | Generic compaction rewrites data that will soon expire |
| Range scan | One sequential read per series | Good for one series, costly across thousands | Good if the row key is series then time |
| Labels, rate, percentile | Built in | Joins and custom SQL | We build them ourselves |

**Decision:** Use the time-series engine for samples. Use a relational database for rules, users and the host inventory, because those need transactions, constraints and joins at a tiny write rate. I would change the choice if the fleet were 100 times smaller. A relational database partitioned by time would then be simpler to run.

**Layout:**

- **Sharding:** The shard is a hash of the full series id. A shard by metric name alone would send one popular metric to one node. The cost is that a query for one metric contacts every shard of the tenant.
- **Replicas:** Three storage nodes in three zones each consume the same log partition in the same order. They reach the same contents without a write quorum. A query reads the replica with the smallest lag.
- **Head and blocks:** New samples go to a compressed in-memory head. Every two hours the node writes an immutable block with its own label index. It keeps the block on local SSD for queries and uploads a copy to object storage.
- **Out-of-order points:** A separate buffer accepts points up to one hour old and merges them during compaction. Older points are rejected and counted.
- **Duplicates:** The key is (series id, timestamp). An equal value is dropped. A different value keeps the first one in log order and raises a counter.

#### Cardinality and tenants

A label such as `user_id` or `request_id` creates a new series for each value. At 4 KB of overhead per series, one million new values cost about 4 GB on each of the three copies. One bad deploy can then use all the index memory.

- The gateway enforces a limit on active series for each tenant and each metric.
- At the limit, existing series continue and new series are rejected. The owner gets an alert that names the label.
- Each tenant also has limits on ingest rate, query cost and number of rules.
- A tenant can be placed on a subset of storage nodes, so one team cannot slow every other team.

### 3. Detecting a failed worker

**One-sentence answer:** "Each agent sends a heartbeat every second to a detector in each zone, three missed beats make the host a suspect, and a failed probe seen by two of three zones makes it dead."

**Specification:**

| Item | Choice |
|---|---|
| Interval | 1 second, sent directly to detectors and never through the metrics log |
| Content | host id, boot id, sequence number, and a state and progress counter for each worker |
| Clock | The detector uses its own monotonic receive time, so a wrong host clock has no effect |
| Suspect | Silence for 3.5 seconds, which is three missed beats plus 0.5 seconds of grace |
| Confirm | An immediate probe with a 0.5 second timeout |
| Verdict | At least two of three zone detectors agree |
| Expected set | The host inventory, because a host that never reported leaves no metric behind |
| Recovery | Five beats in a row, which prevents flapping |

**Time to page:** The verdict comes at 3.5 + 0.5 = 4.0 seconds after the last beat, and sending adds about 0.3 seconds. The host died up to one second after that beat, so the page goes out 3.3 to 4.3 seconds after the death. The 2 second promise starts when the silence condition holds at 3.5 seconds, and sending finishes at about 4.3 seconds.

**Faster option:** A critical host can send a beat every 250 ms with a limit of four misses. Silence is then clear after about one second. All 20,000 hosts would send 80,000 beats per second to each detector, so I would offer this to selected hosts.

**Why the probe exists:** Three misses in a row look rare, but the fleet is large.

```text
host-seconds per day                  = 20,000 x 86,400 = 1.728 billion
beat loss 1.0%, three independent misses = 0.000001     -> about 1,700 false suspects per day
beat loss 0.1%, three independent misses = 0.000000001  -> about 2 false suspects per day
```

Real losses come in bursts, so the true number is worse. The heartbeat threshold alone is therefore not enough to page someone.

**What each pattern means:**

| Heartbeat | Probe | Neighbors | Verdict and alert |
|---|---|---|---|
| Missing in all zones | Fails | Healthy | `HostDown` page |
| Missing in all zones | Host answers | Healthy | `AgentDown` ticket |
| Missing in one zone | Works from the others | Healthy | Partition near one detector, so no host page |
| Missing | Fails | Whole rack or zone is silent | One `RackUnreachable` or `ZoneUnreachable` page that suppresses the host alerts |
| Present, worker exited | Not needed | Healthy | `WorkerDown` page from the agent |
| Present, progress counter frozen while work is queued | Not needed | Healthy | `WorkerStuck` page |

**Planned work:** A drained or retired host changes state in the inventory, so its silence raises no alert.

### 4. Queries under 2 seconds

```text
one metric, 20,000 series, 24 hours
  at 10 s raw data   = 20,000 x 8,640 = 172.8M points
  at 1 min rollup    = 20,000 x 1,440 =  28.8M points
at an assumed 50M points per second per core, on 24 shards with one core each
  raw                = 172.8M / 50M / 24 = 0.14 s
  rollup             =  28.8M / 50M / 24 = 0.02 s
```

These figures assume that the blocks are on local SSD, as planned in the scale section. The scan is therefore not the hard part. The slowest shard and the label lookup decide the p99, so the design protects against both.

- **Push work down:** Each shard returns partial sums, counts or buckets, and the query service only merges them.
- **Hedge:** If a shard has not answered after 300 ms, the query service asks another replica.
- **Cache:** Results for closed time ranges are cached, so a dashboard refresh reads only the newest part.
- **Precompute:** Popular group-by queries run as recording rules and are stored as new series.
- **Limit:** A query above 500 million points is refused with a suggested step. At the same rate, that limit costs 500M / 50M / 24, or about 0.42 seconds of scan.
- **Deadline:** At 1.8 seconds the service returns what it has and sets `partial` to true.

### 5. Fast instrumentation

The code that records a metric may sit on the request path of a live service. The recording call must not lock, allocate, make a system call or format a string.

```cpp
struct alignas(64) CounterCell {               // one cell per thread, on its own cache line
  std::atomic<std::uint64_t> value{0};
  void add(std::uint64_t n) noexcept {         // only the owning thread writes
    value.store(value.load(std::memory_order_relaxed) + n,
                std::memory_order_relaxed);
  }
};
```

- **Why it is fast:** Each cell has one writer, so a plain load and store are enough, and no locked instruction is needed. The alignment stops two threads from sharing a cache line.
- **Who does the slow work:** The agent reads the cells from shared memory once per second and sums them. The agent has a fixed CPU and memory limit, so it cannot take resources from the service.
- **What the cost is:** I expect a few nanoseconds when the cell is in cache. I would prove it with a benchmark of the real process, with metrics on and off, and compare p50 and p99.9.
- **What we lose:** The agent sees totals and buckets, so it cannot show one individual slow event. A trace tool covers that need.

## **Trade-offs:**

| Choice | What we gain | What we pay | When I would change it |
|---|---|---|---|
| Push from a host agent | Works across firewalls, buffers during an outage and catches short jobs | Clients can overload gateways, and silence needs a separate detector | Pull, for a small fleet with good service discovery |
| Durable log in the middle | Absorbs spikes, feeds two consumers and allows replay | About 50 ms and one more system to run | Direct writes, for a small fleet without the 2 second target |
| Stream path for critical rules | Meets 2 seconds and does not depend on storage | Supports fewer expressions and adds a second engine to test | Query path only, if 30 seconds is acceptable |
| At-least-once with deduplication | Simple and available | A rare duplicate message | Never for metrics, since exactly-once costs latency |
| Flexible labels with limits | Users can slice data freely | Rejected series when a team makes a mistake | Fixed schema, if teams cannot follow limits |
| 250 ms wait for late points | Fewer wrong evaluations | 250 ms of the budget | A shorter wait for host-local rules |
| Availability over consistency for samples | Charts work during a partition | Replicas can differ for a few seconds | Alert state already uses strong consistency |

**Host-local shortcut:** A rule that needs data from one host only, such as disk full, can run in the agent. It is fast, but it cannot report the death of its own host.

## **Failure modes and monitoring:**

| Failure | What happens | Why it is safe |
|---|---|---|
| Gateway dies | Agents retry another one with backoff and jitter | Gateways hold no state, and retries are deduplicated |
| Log unreachable | Agents buffer one hour on disk and send the newest data first after recovery | Old points fill in charts but do not trigger pages |
| Aggregator dies | Another consumer takes the partition, loads the last checkpoint and replays the log | The second active path keeps evaluating during the takeover |
| Storage node dies | Queries use the other replicas, and a new node loads blocks and replays the log | The log keeps six hours |
| Evaluator dies | The other active evaluator continues | Compare-and-set on alert state allows one transition only |
| Notifier dies after sending | Another one retries the outbox row | PagerDuty removes the repeat by key, while Slack or email may show it twice |
| Provider is down | Retry, then use a second channel after 30 seconds | The outbox row stays open until a provider accepts it |
| One zone is lost | Two replicas remain, and two detectors still make a majority | Each service runs in all three zones |
| Clock is wrong on a host | The gateway rejects points more than 10 seconds in the future and raises an alert | Heartbeats use the detector's clock |

**Two active evaluators:** Both evaluators read separate copies of the stream and compute the same transition. The first one to update the state row wins, and the second sees a newer version and stops. This avoids a failover gap, which a lease alone would create.

**The monitor needs a monitor:** A small independent system outside this platform expects a test alert every 30 seconds. If two are missing, it pages the platform team through a different provider.

**What we measure:**

- Time from sample to notification for a synthetic metric, at p50, p99 and maximum
- Log consumer lag, late points and coverage for each rule
- Query p99 and the share of partial results
- Active series for each tenant and the rate of new series
- False pages and missed pages, reviewed every week

**Rollout:** Run new rules in a silent mode first, and compare them with past incidents. Test failures on purpose by stopping an evaluator, a storage node and a zone link.

## **Follow-ups:**

1. **Which one or two areas do you choose?** "I choose the alert path, because a late or missing page is the worst failure of this system. I choose storage second, because the number of active series sets the cost." Change the pair at once if the interviewer has another preference.
2. **How do you avoid an alert storm and duplicate pages?** Group alerts by service and rack, let a parent alert suppress its children, and support silences with an end time. A compare-and-set on the alert state allows each transition once, and the episode id lets PagerDuty drop a repeat.
3. **Partition or dead host?** Compare the views from three zones, probe the host and look at its neighbors. Page once for a silent rack. Never claim certainty, and fence the old owner before moving work.
4. **What if a label has millions of values?** The gateway keeps existing series and rejects new ones at the tenant limit. The owner gets an alert that names the label. High-cardinality detail belongs in logs or traces.
5. **How do you compute a fleet p99?** Add the bucket counts from every host and interpolate inside the right bucket. The bucket width sets the error, so state it. Never average the p99 values of single hosts.
6. **What do late and duplicate points do?** Points up to one hour late still correct the charts, and any affected rollup is computed again. They do not trigger pages. Duplicates have the same series and timestamp, so storage drops them.
7. **Why not only a relational database?** "I use both, for different data. Samples go to a time-series engine because of the append rate and the range reads. Rules and inventory go to a relational database because they need transactions."
8. **Who monitors the monitor?** A small independent system expects a test alert every 30 seconds. It pages through a different provider when two are missing.
9. **What changes at ten times the hosts?** Gateways, partitions and storage nodes grow with load. The label index and the query fan-out become the limits, so use one cell per region or business unit with a thin global query layer.
10. **What would you build first?** Start with the agent, gateway, storage, query rules and heartbeats. Add the stream path when a team needs alerts within 2 seconds.

**Time plan for 60 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 6 | Requirements, the variation, and which areas to explore |
| 6 to 10 | Scale |
| 10 to 18 | API in brief, and the diagram with the data that crosses each arrow |
| 18 to 34 | First focus area, by default the alert path |
| 34 to 48 | Second focus area, by default storage and cardinality |
| 48 to 56 | Failures and trade-offs |
| 56 to 60 | A last check of the requirements, and questions |

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are our own judgment.

- **Entry level:** The candidate draws the full path and names the data on each arrow. They choose a storage engine with a reason and do simple rate arithmetic.
- **Mid level:** The candidate also handles duplicates, late data and counter resets. They define the alert states and explain what each component does when it fails.
- **Senior level:** The candidate agrees on the focus areas early and spends most of the time there. They write a latency budget, notice that 10 second samples cannot meet it, and name cardinality as the main cost.
- **Staff level:** The candidate decides who gets the fast path and what it costs. They plan the rollout, quotas, regional cells and the external watchdog, and they say which parts they would not build yet.

**Common ways to fail:**

- The candidate walks through every component at the same depth after the interviewer asked for one or two areas.
- The candidate goes deep at once and never shows how the parts connect.
- The candidate assumes the standard problem and does not ask what is different in this variation.
- The candidate names a database without comparing it with a relational one.
- The candidate sends every alert through storage and then claims 2 seconds.
