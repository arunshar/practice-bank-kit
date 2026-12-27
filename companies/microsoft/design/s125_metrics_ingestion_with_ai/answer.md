# s125 answer: Metrics ingestion pipeline and where AI helps

**Short version:** Agents and SDKs send batches to stateless gateways, which append them to a replicated log. Stream processors clean and aggregate the data, and a time-series store serves queries. AI helps people write, test, operate and question this pipeline. AI never sits between a metric and its storage, and it never holds the only path to an alert. Every failure below has a fixed, tested response that works when all AI is switched off.

All loads come from the Assumptions in `question.md`. Rates per core, node and partition are planning figures that need a benchmark.

## **Clarify:**

| Question | Assumed answer |
|---|---|
| Do you want the pipeline design, the use of AI, or both? | Both, with about half of the time on failure modes |
| Who produces metrics? | 50,000 hosts and 10 million devices |
| How fresh must the data be? | 10 seconds at p99 for services, about 3 minutes for device windows |
| May we lose points? | Not after we reply with success, and any earlier loss is counted |
| Are any counters used for billing? | No |
| Can metric labels hold personal or customer data? | They should not, but we assume that mistakes happen |
| May operational data go to an external model? | Only to an approved endpoint, after redaction |

**Opening for the AI talk:** "I let AI produce drafts and hypotheses. I decide how I will check the result before I ask for it. If I cannot check it, I do not give it to AI." Then give one real example from your own week, and name the mistake that your check caught.

## **Scale:**

**Points and requests:**

```text
service series     = 50,000 hosts x 400              = 20,000,000
service points     = 20M / 10 s                      = 2.00M points/s
device points      = 10M x 20 / 60 s                 = 3.33M points/s
total average      = 2.00M + 3.33M                   = 5.33M points/s
total peak         = 5.33M x 3                       = 16M points/s

service requests   = 50,000 / 10 s                   =   5,000 requests/s
device requests    = 10M / 60 s                      = 166,667 requests/s
request peak       = 171,667 x 3                     = 515,000 requests/s
gateways           = 515,000 / 10,000 per node       = 52 nodes
with one zone lost = 52 x 3 / 2                      = 78 nodes in 3 zones
```

**Log, at 24 bytes per point (series id 8, time 8, value 8):**

```text
average bytes      = 5.33M x 24                      = 128 MB/s
peak bytes         = 128 x 3                         = 384 MB/s
partitions         = 384 / 5 MB/s each               = 77, rounded up to 120
24 hours kept      = 128 MB/s x 86,400               = 11.1 TB, or 33.2 TB with 3 copies
```

**Storage:** Device points are aggregated before storage. They collapse to about 500,000 series at one point per minute, which is 8,333 points per second. Compressed points take about 2 bytes. A rollup row holds a minimum, maximum, sum and count in about 8 bytes.

```text
stored points      = 2.00M + 0.008M                  = 2.01M points/s
raw, 15 days       = 2.01M x 86,400 x 2 B x 15       =  5.2 TB per copy
1-min, 90 days     = 20.5M x 1,440 x 8 B x 90        = 21.3 TB per copy
1-hour, 2 years    = 20.5M x 24 x 8 B x 730          =  2.9 TB per copy
three copies       = 29.4 TB x 3                     = 88 TB, or 2.5 TB on each of 36 nodes
index memory       = 20.5M x 4 KB                    = 82 GB per copy
```

**Lesson 1:** Storage bytes are modest, and the number of active series is the real limit. If `device_id` became a label, 10 million devices with 20 metrics each would create 200 million series. That is about 10 times the whole plan.

**Lesson 2:** A language model cannot read the stream. At 50 tokens per point, 5.33 million points per second would need about 267 million tokens per second. AI must work on summaries, incidents and code.

## **API:**

```text
POST /v1/metrics:batch
  { source_id, boot_id, batch_seq, sent_at, schema_version, points[] }
  point = { name, type, time, value, tags{} }

  202  the log has stored the batch on two of three replicas
  207  some points were rejected, with an index and a reason for each
  400  the batch cannot be read, so do not retry
  413  the batch is too large, so split it
  429 or 503  retry after the given delay, with jitter

GET  /v1/query_range ?expr=&start=&end=&step=
  -> { series[], resolution, partial, last_complete_time }

POST /v1/schemas                 register or change a metric definition
POST /v1/backfills               { range, tenants, reason, dry_run }
POST /v1/ask                     { question } -> { proposed_query, estimated_cost, explanation }
```

- **Tenant identity:** The gateway takes the tenant from the credential. It never trusts a tenant field in the body.
- **Honest reads:** `partial` and `last_complete_time` tell a dashboard that data is missing. Without them, an ingestion delay looks like a real traffic drop.
- **AI endpoint:** `/v1/ask` returns a proposed query and does not run it. The user sees the query first, and it runs with that user's own permissions.

## **Data model:**

| Entity | Key | Main fields | Store |
|---|---|---|---|
| Metric definition | (tenant, name, version) | type, unit, allowed tags, owner, priority | relational registry |
| Series | hash(tenant, name, sorted tags) | full tag set, type, unit | time-series index |
| Point | (series id, time) | value | time-series blocks |
| Rollup | (series id, window start, resolution) | min, max, sum, count, revision | time-series blocks |
| Raw archive | (day, tenant, source, boot, sequence) | whole batch, event time and receive time | object storage, 30 days |
| Dead letter | (batch id, point index) | payload, reason, validator version | log topic, then object storage |
| AI action record | action id | input references, model version, output, approver, result | append-only audit store |

- **Service counters are cumulative:** The agent sends a running total. A lost point costs detail, but the next point still carries the full count.
- **Device counters are deltas:** A phone app restarts often, so it sends the change since the last batch. A lost or repeated delta changes the sum, so this path needs strict deduplication.
- **Latency is a histogram:** Bucket counts can be added across hosts. An average of p99 values is not a fleet p99.

## **Architecture:**

```text
 services          clients and devices
    |                     |
 host agent            SDK (batch, compress, local buffer)
    |                     |
    +----------+----------+
               v
     +--------------------+    definitions    +-----------------+
     | ingestion gateways |<------------------| schema registry |
     | auth, quota, check |                   +-----------------+
     +---------+----------+
               v
     +--------------------+
     | replicated log     |----> raw archive (30 days) ---+
     | critical, standard,|                               |
     | device topics      |----> critical alert rules     |
     +---------+----------+                               |
               v                                          v
     +--------------------+                      +----------------+
     | stream processors  |---> dead letters     | backfill jobs  |
     | normalize, dedupe, |                      | build blocks   |
     | window, late data  |                      +-------+--------+
     +---------+----------+                              |
               v                                         |
     +--------------------+                              |
     | time-series store  |<-----------------------------+
     | hot, rollups, cold |
     +---------+----------+
               v
     query API ---> dashboards, standard alert rules
               |
 ==============|============ AI side, read only by default =========
               v
     +---------------------------------------------------+
     | anomaly scorer | incident assistant | query helper |
     +-------------------------+-------------------------+
                               v
              proposal -> fixed checks -> person -> action
```

**Collection:** Agents batch, compress and buffer on disk. One host makes 40 points per second, or 960 bytes per second, so a six-hour buffer needs only 21 MB.

**Gateway:** It checks identity, quota, size, types, time range and tag limits. It replies with 202 only after the log commit. It holds no state, so any node can serve any request.

**Log:** Service data is partitioned by a hash of tenant and series, which keeps each series in order. Device data is partitioned by a hash of the device, because deduplication needs all batches of one device together. The log absorbs spikes and lets storage, archive and alert consumers fail independently.

**Growth:** Gateways grow with requests, partitions and processors grow with bytes, and storage nodes grow with active series. Each part grows without a change to the others. Adding partitions changes the key mapping, so I start with 120 and move to a new topic when that number is too small.

## **Deep dives:**

### 1. Duplicates, late points and disorder

**Delivery promise:** The base is at-least-once delivery. A reply can be lost after the log commit, so producers must resend. The design makes the repeat harmless.

- **Service points:** The store key is (series, time). Writing the same point again changes nothing.
- **Device deltas:** The processor keeps, for each device and boot, the highest sequence number and a 64-bit map of recent ones. At about 100 bytes each, 10 million devices need 1 GB in total. The map covers 64 minutes of batches.
- **Atomic progress:** The checkpoint saves the deduplication state, the open windows and the log offset together. After a crash, the processor returns to one consistent point.
- **Idempotent output:** The first stage sends an absolute partial sum for each (series, window, partition). The second stage replaces the old partial and never adds to it. The store then overwrites the window with a higher revision.

**Time rules for device windows:**

| Arrival | Action |
|---|---|
| Up to 2 minutes after the window ends | Included in the first published value |
| 2 to 60 minutes late | The window is corrected with a new revision |
| More than 60 minutes late | Saved in the archive and applied by backfill |
| More than 5 minutes in the future | Quarantined and counted |

**Wrong device clocks:** The batch carries its send time, and the gateway adds the receive time. The difference corrects the clock offset of the device. Both original times stay in the archive.

**One silent partition must not stop time:** The watermark is the lowest event time among the active partitions. A partition with no data for 30 seconds is marked idle, so it does not hold back every window.

### 2. Schema changes

- A new optional tag is allowed after a cardinality check.
- A change of type or unit is not compatible. The team registers a new version and publishes both until all readers move.
- Removing a tag changes the series identity, so it follows the same two-step process.
- Processors accept the current and the previous version. A point with an unknown version goes to quarantine, and it can be replayed after a fix.
- The registry runs the check in the build of the producing service, so most mistakes never reach production.

### 3. Backfill

1. Choose the range and the reason, and run a dry run that reports the number of changed windows.
2. Read the raw archive and remove duplicates by batch identity, because the live map has already forgotten old batches.
3. Build new blocks on separate workers with their own limit, so live traffic is not slowed.
4. Compare counts and sums with the old blocks. Hold any window that changes by more than an agreed limit.
5. Swap the block version in one step, and keep the old version for rollback.
6. Rebuild the rollups from the corrected data and clear the query cache.

Backfill never sends old points through the live alert rules, because nobody should be paged for yesterday.

### 4. Where AI helps

**My four-question test:** Can we check the output before it takes effect? Can we undo the effect? Is it outside the hot path? Does the pipeline still work without it? AI fits well when all four answers are yes.

| Phase | Use of AI | How the result is checked |
|---|---|---|
| Design | List missing requirements, compare options and attack the failure plan | I redo the arithmetic and test the key claims with a benchmark |
| Development | Draft SDK samples, validation rules, parsers and pipeline code | Review, type checks, and property tests written from the specification |
| Testing | Suggest odd inputs, fault cases and replay scenarios | Each test must fail on a version with a known bug |
| Capacity | Forecast load from past traffic and launch dates | Compare with a simple growth line, and keep fixed headroom |
| Operations | Correlate metrics, logs, traces and deployments, and draft a summary | Every claim links to a query or an event that a person can open |
| Runbooks | Draft from past incidents | The owner runs it in a drill before it is published |
| Analysis | Turn a plain question into a query, and suggest panels or SLOs | Parser, permission check, cost limit, and the query shown to the user |

**The property test that I would insist on:** Take any set of batches. Repeat some, shuffle them within the lateness limit, and restart the processor at random points. The final windows must equal the result of one clean run. This test does not care who wrote the code, so it is a strong check on generated code.

### 5. Where AI is unsafe

| Unsafe use | Reason | What I use |
|---|---|---|
| Deciding for each point whether to keep, fix or drop it | It is too slow and costly, and a wrong choice hides data forever | Fixed validation rules and quarantine |
| Filling gaps with predicted values | A made-up point looks like a measurement, so an outage disappears | A visible gap and the `partial` flag |
| Being the only trigger for a critical page | A model can miss an event or be offline | Fixed thresholds and SLO burn-rate rules |
| Changing quotas, retention, schemas or deleting data alone | One wrong step can cause wide or permanent loss | A proposal, policy checks and human approval |
| Silencing alerts alone | It can hide the incident that it failed to understand | Grouping with a time limit, visible to the operator |
| Naming the root cause as a fact | Correlation is not cause, and fluent text sounds certain | Ranked hypotheses with evidence for and against |

**Levels of authority:** At level 0, AI only reads. At level 1, it proposes a change as a normal reviewed request. At level 2, it may start an action from a short approved list, such as adding consumers up to a fixed limit. Level 2 needs an automatic undo, a rate limit and an off switch. Deletion, retention and access changes never go above level 1.

**Data protection:** Tags and log lines can hold names, tokens or customer identifiers. An allow-list decides which fields leave the store, and redaction runs before the model call. The model endpoint must follow the data region and retention rules of the tenant.

**Prompt injection:** Any producer can write text into a tag or a log line. That text can try to give orders to the assistant. The assistant therefore treats telemetry as data, uses read-only tools, and holds only the permissions of the person who asked.

### 6. The one model worth designing: anomaly detection

- **Framing:** Score each service-level signal once a minute, and decide whether it departs from its expected range in a way that needs attention.
- **Labels:** Use confirmed incidents with start and end times, plus operator feedback. Labels are few and biased, because nobody labels a missed incident until later. Injected faults add known positives.
- **Features:** Use recent values, the same minute on past days and weeks, the slope, the request volume, deployment and holiday markers, and the data completeness. Low completeness blocks the score, so late data is not called an anomaly.
- **Baseline:** Use the median for the same hour of the week, with a band based on the median absolute deviation. It is cheap, and an operator can understand it.
- **Model:** Try a forecasting model with prediction intervals only where the baseline fails. Ship it only if it beats the baseline on held-out weeks.
- **Offline metrics:** Split by time, never at random. Report incident recall, precision per page, time to detection and false pages per week.
- **Online metrics:** Run in silent mode for four weeks. Then track the share of alerts that led to action, the time to acknowledge, and incidents found first by customers.
- **Serving:** A separate consumer scores rollups and writes the score as a new series. If it stops, the fixed rules continue.
- **Feedback loop:** If operators mute the model, the missing feedback looks like success. I therefore sample muted and unflagged periods for review. Confirmed incident windows are kept out of the baseline so that an outage does not become normal.
- **Safety:** The model can add a warning, but it cannot remove a page from a fixed rule. Model versions roll out slowly and can be rolled back.

**Why the scope is small:** A false alarm rate of 0.1% sounds good, but the number of checks is large.

```text
100,000 series x 1,440 minutes x 0.001 = 144,000 false flags per day
    200 signals x 1,440 minutes x 0.001 =     288 false flags per day
```

Even 200 signals need more filtering. I require several bad minutes in a row and group related signals into one event.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Durable log between gateway and store | Absorbs spikes, allows replay and separates consumers | One more system and some delay | Direct writes for a small fleet |
| At-least-once with idempotent writes | Simple recovery and high availability | Deduplication state and revisions | Billing data would need a stricter ledger |
| Aggregate devices before storage | Keeps the series count near 20.5 million | No live view of one device | Send selected devices to an event store |
| Two-minute wait for windows | Few corrections | Slower first value | Publish an early value marked as provisional |
| Shed low-priority data first | Critical signals stay fresh | Gaps in debug metrics | Never drop silently in any case |
| Simple anomaly baseline first | Clear, cheap and easy to operate | Misses complex patterns | A model that proves its gain offline and in silent mode |
| Human approval for AI actions | Limits the damage of a wrong answer | Slower response | Approved, reversible actions with tight limits |

## **Failure modes and monitoring:**

This section matters most, because the reported follow-up questions went here.

| Failure | Response | What can be lost |
|---|---|---|
| Producer cannot reach the gateway | Buffer on disk, and retry with exponential backoff and jitter | Oldest points when the buffer is full, with a count of them |
| Reply lost after commit | Producer resends, and deduplication removes the copy | Nothing |
| Gateway overloaded | Return a retryable error, enforce quotas and shed by priority | Debug data first, and the drop is counted |
| Log loses a zone | Two replicas remain, and writes continue with both required | Nothing that was acknowledged |
| Log fully unavailable | Gateways return 503 and never reply with success | Only what overflows the producer buffers |
| Queue backlog grows | Add consumers up to the partition count, serve critical topics first and alert on lag | Freshness |
| Processor crashes | Restart from the checkpoint and replay | Nothing |
| Store unavailable | Data waits in the log, dashboards show stale data, and critical rules read the log | Freshness |
| Poison message | Quarantine after three failed attempts and continue the partition | Nothing, since it can be replayed |
| Tag explosion | Reject new series for that metric, keep existing ones and notify the owner | New series of one metric |
| Bad processor release | Test on a copy of live traffic, stop the rollout, and backfill the damaged range | Accuracy until the backfill ends |
| One tenant floods the system | Separate quotas for rate, series and query cost | Only the data of that tenant |
| AI service down | Hide its panels, and leave every rule and query working | Convenience |
| AI answer wrong | Checks reject it, or the approver does, and the audit record feeds an evaluation set | Operator time |

**Recovery arithmetic:** Suppose the store is down for two hours, and the consumers can process the peak rate.

```text
backlog     = 5.33M points/s x 7,200 s     = 38.4 billion points
spare rate  = 16M - 5.33M                  = 10.67M points/s
drain time  = 38.4B / 10.67M               = 3,600 s, or one hour
```

The log keeps 24 hours, so this outage fits. If the backlog passes 12 hours of log, the on-call engineer is paged, because the remaining time is now the main risk.

**Retry storms:** Ten million devices that return at the same moment can cause a second outage. Clients use full random jitter, a retry budget and the delay that the server sends. Gateways admit traffic slowly after a recovery.

**Reduced mode, in order:**

1. Stop debug metrics.
2. Reduce standard service metrics from one point per 10 seconds to one per 30 seconds. Cumulative counters keep correct totals.
3. Ask devices to combine points into larger, less frequent batches. Deltas are summed before sending, so the totals stay correct.
4. Limit expensive queries.
5. Keep critical metrics at full rate until the end.

**What we monitor:**

- The age of the newest complete window for each tenant, which is the main freshness signal
- Points accepted, stored, corrected, quarantined and dropped, which must balance at each stage
- Log lag in seconds, checkpoint age and dead-letter rate
- Active series and new series per minute, by tenant and metric
- A test metric with a known value, sent every 10 seconds and read back through the query API
- For AI, the acceptance rate, rejected proposals, wrong answers found in review, latency and cost

**The monitor needs a monitor:** This pipeline cannot report its own total outage. A small independent system in another failure domain watches the test metric and pages by a separate route.

## **Follow-ups:**

1. **Why ask failure questions in an AI round?** I read it as a test of ownership. AI can suggest failure cases, but I must still know what is lost, who is told and how the system recovers.
2. **How do you verify an AI result?** I choose the check first: a property test, a benchmark, a hand calculation or the primary document. I then own the result as if I had written it.
3. **What if the AI service is down?** Nothing on the path from producer to page depends on it. We test this in a drill by blocking the AI endpoint.
4. **Which actions may an agent take alone?** It may read, and it may start a few reversible actions with fixed limits. Adding consumers is one example. It may not delete data, change retention or mute a page.
5. **How do you stop a wrong root cause from misleading people?** The assistant must show evidence, give more than one hypothesis and say when data is missing. We replay past incidents and score how often the true cause appears.
6. **What if generated code looks right but is wrong?** Typical errors here are averaging percentiles, adding a repeated partial sum and using arrival time for windows. Property tests and a comparison with old output catch these cases.
7. **Can we get exactly-once?** The network may deliver twice. We get an exactly-once effect inside the lateness limit through atomic checkpoints and overwriting writes.
8. **What if traffic grows 10 times?** Split the system into cells by region or tenant group, each with its own log and store. A thin query layer joins them. The series index is the first limit to watch.
9. **What would you build first?** I would build the agent, gateway, log, store, quotas and the test metric. The first AI feature would be the query helper, because its output is visible and safe to reject.

**Time plan for 45 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 7 | AI use in daily work, with one checked example |
| 7 to 11 | Requirements and scale |
| 11 to 20 | Pipeline diagram and messy data |
| 20 to 29 | Where AI helps, where it is unsafe, and the four questions |
| 29 to 42 | Failure modes, recovery arithmetic and reduced mode |
| 42 to 45 | Summary and first release |

## **What a strong answer shows at each level:**

- **SDE II:** The candidate draws the correct flow, explains batching, the log and rollups, and handles duplicates. They name a few useful AI tasks and say that a person reviews them.
- **Senior:** The candidate uses numbers to find the cardinality limit. They separate cumulative and delta counters, define late-data rules and explain recovery. They pair each AI use with a specific check.
- **Principal:** The candidate sets a clear rule for where AI may act and who is responsible. They keep the pipeline and its alerts independent of AI. They reason about failure domains, retry storms, data protection and rollout across teams. They also move to pure reliability questions without returning to AI.

**Common weak answers:** One weak answer lists AI features with no check. Another puts a model in the ingest path. A third treats the failure questions as off topic.
