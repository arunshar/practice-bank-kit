# o057: Design answer

**The answer in four sentences:** Each device numbers its logs and keeps them on disk until the platform confirms them. The platform confirms a batch only after a replicated stream holds it, and it removes repeats by remembering which number ranges it has seen from each device. Metrics are grouped by the time of the event, so a late log corrects its old bucket. Collection requests are stored as the desired settings of each device, so an offline device picks them up when it returns.

**How to spend a 60-minute round:** Use 8 minutes on questions and scale, and 12 on one end-to-end diagram. Use 25 on the request path, the reconnect storm and late logs, because those were the reported follow-ups. Keep the rest for trade-offs and failures.

## **Clarify:**

Ask these questions first, then state a default for each one.

| Question | Default used here |
|---|---|
| How many devices are there, and how much do they log? | 10 million devices, 1,000 logs a day each |
| How long can a device stay offline? | hours is common, weeks is possible |
| Does a request mean "start recording" or "send what you have"? | start recording |
| How fresh must metrics be? | within 1 minute of arrival |
| May an old report change? | yes, with a visible revision number |
| Is any loss acceptable? | only on the device, and disk-full loss must be reported |
| Are status values only success and failure? | others are stored and kept out of the rates |

**Functional scope:** The platform ingests batches, stores raw logs, sends collection requests, tracks each request and serves metrics by log type and time.

**Quality goals:** A confirmed log is never lost, a repeat never counts twice, and live metrics stay fresh while a backlog drains.

## **Scale:**

All inputs are assumptions, so say them aloud and let the interviewer change them.

| Quantity | Arithmetic | Result |
|---|---|---|
| Logs per day | 10M x 1,000 | 10 billion |
| Average rate | 10B / 86,400 s | about 116K logs/s |
| Peak rate | 3 x average | about 350K logs/s |
| Upload requests | 8M online / 300 s | about 27K requests/s |
| Logs per batch | 1,000 / 288 uploads a day | about 3.5 |
| Raw size | 10B x 500 B | 5 TB a day |
| Stored size at 5 to 1 compression | 5 TB / 5 | 1 TB a day, 365 TB a year |
| Open connections | 8M / 100K per gateway | 80 gateways, so run about 100 |
| Device buffer | 1,000 x 500 B | 0.5 MB a day, so 64 MB holds about 128 days |

**The storm:** Suppose that 2 million devices are dark for 6 hours. Each holds 250 logs, so the backlog is 500 million logs, or about 50 GB compressed. The size is small, and the arrival rate is the problem. If all of it arrives within 60 seconds, the rate is 8.3 million logs/s, plus 33K new connections/s.

**Capacity choice:** Provision the pipeline for 600K logs/s. At peak that leaves 250K logs/s spare, so the backlog drains in 500M / 250K = 2,000 s, or about 33 minutes. At average load it drains in about 17 minutes.

**Metric rows:** With 100 tenants and 50 log types, minute buckets for 30 days need at most 100 x 50 x 1,440 x 30 = 216 million rows. Hourly buckets for 2 years need about 88 million. The metrics are tiny next to the raw logs.

## **API:**

**Device upload:**

```
POST /v1/logs:batch                       (device certificate gives device_id)
{ boot_id, first_seq, last_seq, sent_at_device, uptime_ms,
  config_version, covered_through, dropped_ranges: [...], finished_boots: [...],
  logs: [{seq, log_type, event_time, uptime_ms, status,
          collection_ids, sample_rate, schema_version, payload}] }

200 { acked_ranges: [[1837, 1840]], quarantined: [], latest_config_version: 42,
      server_time, next_upload_after_ms }
429 { retry_after_ms, max_batch_bytes }
```

- `acked_ranges` tells the device what it may delete. It covers only the batch in this request, because the ingest service keeps no memory of earlier batches.
- `finished_boots` lists old boots that have nothing left to send. Deep dive 1 uses it to free memory.
- `latest_config_version` rides on every reply, so each upload is also a chance to notice a new request.
- `covered_through` means that the device has already sent everything that it recorded before that time.

**Collection requests:**

```
POST /v1/collections        (Idempotency-Key header)
{ selector: {device_ids | fleet_id | tags}, log_types, level, sample_rate,
  starts_at, ends_at, expires_at, max_bytes_per_device }  -> { collection_id }
GET  /v1/collections/{id}   -> counts of devices by state, logs received
POST /v1/collections/{id}:cancel
GET  /v1/device-config?since=41          (device reads its current settings)
POST /v1/device-config/ack  { config_version, result, reason }
```

**Metrics:**

```
GET /v1/metrics?log_type=door_open&from=...&to=...&step=1h
-> [{ bucket, success_count, failure_count, other_count,
      success_rate, failure_rate, completeness, revision, updated_at }]
```

A rate is null when success plus failure is zero. To roll buckets up, add the counts and then divide. Averaging hourly rates gives a wrong answer when the hours have different volumes.

## **Data model:**

| Data | Key | Store | Reason |
|---|---|---|---|
| Device registry | `device_id` | relational, sharded | tenant, tags, model and status |
| Collection | `collection_id` | relational | needs transactions and an audit trail |
| Desired settings | `device_id` -> `config_version`, active rules | key-value | one small read on each reconnect |
| Collection progress | (`collection_id`, `device_id`) | key-value | one row for each target device |
| Batch stream | partition by `device_id` | replicated log, 3 days | absorbs bursts and allows replay |
| Raw archive | ingest date, tenant, hash | object storage, 1 year | exact copy of accepted batches |
| Clean logs | event date, `log_type` | columnar files on object storage, 90 days | repeats removed, used for backfill |
| Metrics | (`tenant_id`, `log_type`, bucket) | OLAP store | counts, epoch and update time |
| Corrections | (metric key, `run_id`) | OLAP store | additions from very late logs |

**Identity of a log:** `log_id` is (`device_id`, `boot_id`, `seq`). The device draws a random `boot_id` at each start, and `seq` counts up from 0. A counter alone is unsafe, because a factory reset would restart it and new logs would look like repeats.

## **Architecture:**

```
CONTROL PATH
 operator -> Collection API -> collections DB + outbox
                                   |
                              Planner (expands the selector)
                                   |
                         Desired settings store  <--- read on reconnect ---+
                                   |                                       |
                              Notifier -> connection gateways (MQTT) -> DEVICE
                                                                           |
DATA PATH                                                                  |
 disk queue on the device <------------------------------------------------+
      |  batch upload over HTTPS
      v
 Ingest service (stateless: check identity, quota, format)
      |  write first, then confirm to the device
      v
 Replicated stream: [live topic] [backlog topic]
      |                         |
      v                         v
 Archiver                  Stream processor, state keyed by device_id
      |                      1. drop repeats   2. fix clocks   3. add to buckets
      v                         |            |              |
 Raw archive                Clean logs   Metrics store   Collection progress
      |                         |            ^
      +--- replay / backfill ---+------------+
                                             |
                                       Report API -> dashboards
```

**One log from start to end:** The device appends the log to disk and sends it in its next batch. The ingest service writes the batch to the stream and waits until at least two of three replicas have it. Only then does it confirm, and the device deletes its copy. The processor drops repeats and adds the log to its event-time bucket. The report API reads that bucket.

## **Deep dives:**

### 1. Uploading so that a retry never counts twice

- The device writes to disk before it sends. It flushes failures at once and other logs once a second, so a power cut loses at most about one second of ordinary logs.
- A batch is one unbroken range of sequence numbers. On a timeout, the device sends the same range again.
- The ingest service does not check for repeats. This keeps it stateless, and a repeat in the stream does no harm.
- The processor remembers the ranges that it has seen for each (`device_id`, `boot_id`). It counts only the part of a new batch that falls outside those ranges, so partly overlapping batches are also safe.

**Why ranges beat a table of ids:** Seven days of ids is 70 billion entries, or about 1.7 TB at 24 bytes each. The ranges need about 200 bytes for each device, which is 2 GB for the fleet. The ranges also have no time limit, so a repeat that arrives after 60 days is still caught.

**Keeping the ranges short:** A device that dropped logs sends `dropped_ranges`, so the gap is explained and can be closed. When every log of an old boot is confirmed, the device marks that boot as finished. The processor removes its state after 7 more days, because the device has nothing left to resend.

**Full disk:** The device drops the oldest successes first and keeps failures and requested logs longest. It reports how many it dropped by type and status. Without those numbers, the failure rate would look too high.

### 2. From a request to the matching logs (reported follow-up)

| Step | What happens | How it is retried |
|---|---|---|
| 1. Create | The API saves the collection and an outbox row in one transaction. | The client repeats the call with the same idempotency key. |
| 2. Expand | The planner finds the matching devices and raises `config_version` for each. | Work is split into chunks, and each chunk can run again safely. |
| 3. Notify | An online device gets a short message such as "version 42 exists". | Resend after 30 s, 2 min and 10 min with random spread, then stop. |
| 4. Fetch | The device reads its full settings and saves them to disk. | The device compares versions on every reconnect and upload reply. |
| 5. Apply | It starts recording and confirms version 42 with a result. | It repeats the confirmation until the server accepts it. |
| 6. Record | Each matching log carries the `collection_id`. | The disk queue protects the logs. |
| 7. Upload | The normal upload path carries them. | The same range is sent again until it is confirmed. |
| 8. Finish | At `ends_at` the device sends a closing log with its final count and drops. | The closing log travels through the same queue. |

**States for each device:** pending, notified, applied, receiving and complete. The side exits are expired, rejected and unreachable. A device is complete when the platform holds as many logs as the closing log reports. This is a real check that the logs came back, and it does not depend on a timer.

**Why settings beat a queue of commands:** A device that was away for a week needs only the current settings. A queue would make it replay old starts and stops in order. The version number also makes repeated and reordered messages harmless, because the device ignores any version that it already has.

**Expired requests:** The device checks `expires_at` against server time before it applies a rule. The planner also removes expired rules from the settings, so a returning device normally never sees them.

**Overlapping requests:** The device records the union of all active rules and attaches every matching `collection_id`. A byte limit for each device stops one request from filling the disk or the network link.

**Fan-out speed:** At 20K notifications a second, a request to 1 million devices takes about 50 seconds. This limit also keeps the fetches in step 4 at a safe rate.

### 3. Everyone comes back at once (reported follow-up)

The defense has five layers, and the first one must already be in the device software.

1. **Random delay on the device:** After an outage, the device waits a random time of up to 10 minutes before it connects. That lowers 33K connections/s to about 3.3K/s.
2. **Admission control:** The ingest service gives each tenant and region a token budget. A device over budget gets a 429 with a `retry_after_ms` that the server spreads out. Nothing is lost, because the logs stay on the device's disk.
3. **Two lanes:** A batch whose newest log is over 15 minutes old goes to the backlog topic. The processor reads the live topic first and gives the backlog the spare capacity. Dashboards stay fresh while history fills in.
4. **Stream buffer:** The stream takes whatever the processor cannot yet handle. Three days of retention is far longer than the 33-minute drain.
5. **Cheap reconnects:** The gateways reuse TLS sessions, and a reconnect reads one small settings row.

The two lanes can deliver one device's batches in any order. This is safe because the range check does not depend on order.

Automatic scaling helps with a long storm. It is too slow for the first minute, so the first two layers carry that part.

### 4. Metrics and late logs (reported follow-up)

**Buckets use event time:** A log from 10:30 that arrives at 16:00 is added to the 10:00 bucket. Arrival order then has no effect on the final count.

**Hot keys:** One busy log type could overload one worker. Each worker first adds up its own devices for a few seconds, and a second step merges those partial counts by bucket.

**Safe writes:** The processor saves its state and its stream position together in a checkpoint. It writes the full count of a bucket, never "+1". After a crash it repeats some work and may briefly compute a smaller count. The store keeps the row with the larger (`epoch`, `total_count`), so an old value never replaces a new one. Only a backfill raises `epoch`.

| How late | What happens | Delay before the report is right |
|---|---|---|
| up to 7 days | The live processor updates the bucket. | under 1 minute, apart from backlog delay |
| 7 to 90 days | An hourly job writes a correction row for the bucket. | about 1 hour |
| over 90 days | The log is stored and counted as too late. | only a manual backfill changes the report |

- The processor closes a bucket after 7 days and drops its state. It sends each later log to the late table, so a log takes exactly one of the paths.
- The hourly job reads a fixed slice of the late table and uses the slice id as `run_id`. Running it twice writes the same rows.
- The report API adds the base count and the corrections. A nightly job folds them together.

**How a reader knows that a number may change:** Every bucket carries a completeness value. It is the share of expected devices whose `covered_through` is past the end of the bucket. The processor accepts a new `covered_through` only after it has processed every earlier log from that device or seen it declared dropped. A live batch that overtakes the backlog lane therefore cannot raise completeness early. A single fleet-wide watermark would fail here, because one device in a drawer could hold it back forever. The dashboard marks a bucket as provisional until completeness reaches a target such as 99%.

**Bias to mention:** Offline devices are not a random sample. A failing device may be offline because it is failing, so an early success rate can look too good. Completeness makes this visible.

**Published reports:** A dashboard always shows the current value. A report that was sent to someone is saved with a revision number. A later change creates a new revision and keeps the old one.

### 5. Device clocks

A wrong clock puts logs into the wrong bucket. Each log carries the device's `event_time` and its uptime counter, and each batch carries the uptime at sending. For logs from the current boot, the platform computes the age from the two uptime values and subtracts it from the arrival time. If that differs from `event_time` by more than 5 minutes, the corrected time is used and both are stored. For an earlier boot the uptime cannot be compared, so the log keeps its own time and gets a low-quality mark.

### 6. Sampling

A request may record 1% of successes and every failure. Raw counts would then show a false failure rate. Each log carries its `sample_rate`, and the processor adds 1 / `sample_rate` to the count. The report marks such values as estimates.

### 7. Security and privacy

Each device has its own certificate, and the server takes `device_id` from it. A stolen device can therefore spoof only itself. Requests to collect sensitive log types need a second approval, and every request is audited. Fields marked as sensitive are removed on the device where possible. Data is encrypted in transit and at rest.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Delivery | at least once, repeats removed later | exactly once from the device | A lost reply always leaves the device unsure, so it must be able to resend. |
| When to confirm | after the replicated stream write | after the object storage write | It is faster, and small batches would create billions of tiny objects. |
| Repeat check | ranges for each device | table of all ids | It needs about 2 GB in place of 1.7 TB and has no time limit. |
| Requests | desired settings with a version | queue of commands | An offline device catches up in one read. |
| Late window | 7 days live, then hourly | 90 days live | A longer window keeps more state open for very few logs. |
| Metrics | computed ahead of time | computed from logs on each query | One day has 10 billion logs, so a live scan is slow and costly. |
| Upload every 5 minutes | fewer requests and longer battery life | upload every few seconds | Faster uploads give fresher metrics at a higher network and battery cost. |

**Consistency statement:** Raw logs are durable once they are confirmed. Metrics are eventually consistent, and each number states how complete it is.

**Storage cost:** Object storage holds the raw archive for the full year, about 365 TB. The clean copy stays for 90 days, about 90 TB more, and older rebuilds start from the raw archive. Only small metric tables sit in the fast store. An indexed copy of recent payloads would help debugging, but it costs far more per byte. I would add it for a few days of data only if operators need payload search.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The reply to an upload is lost | the batch is sent again | the range check drops the repeat |
| An ingest server crashes | unconfirmed batches time out | devices retry on another server |
| The stream is down | nothing can be confirmed | return 503 and let logs wait on the devices |
| The processor crashes | metrics fall behind | restart from the checkpoint and replay |
| The processor has a counting bug | reports are wrong | rebuild from the raw archive into a new `epoch`, compare, then switch |
| A batch is malformed | the device could resend it forever | quarantine it, confirm it as quarantined and alert |
| A gateway dies | up to 100K devices reconnect | random delay and spare gateways |
| The notifier is down | requests arrive later | upload replies still carry the new version |
| One tenant floods the system | others slow down | token budgets for each tenant |
| A region is lost | devices there cannot upload | devices buffer, then use a second region if policy allows |

**Watch these signals:**

- **Ingest:** Track accepted logs/s, the 429 rate, confirm latency and quarantined batches.
- **Pipeline:** Track lag for each lane, checkpoint age, repeat rate and late logs by age.
- **Metrics:** Track the delay from arrival to report, completeness and the number of corrections.
- **Requests:** Track the time from creation to applied, and the devices stuck in each state.
- **Devices:** Track buffer fullness, dropped logs, clock error and time since last contact.

**A daily audit:** For each device and boot, compare the highest number received with the ranges counted. An unexplained gap means that logs were lost. Then compare counts from the clean logs with the metrics store.

**Page a person** when live lag passes 5 minutes, when confirmed logs are missing from the archive, or when uploads from a whole region stop. The last case matters because a silent region produces no failure logs, so its failure rate looks normal.

## **Follow-ups:**

**What if millions of devices lose power and return together?** Devices wait a random time before connecting, and the server sets the pace with `retry_after_ms`. Old logs use a separate lane, so live metrics stay fresh. With 600K logs/s of capacity, 2 million devices with 6 hours of logs drain in about 33 minutes at peak load.

**How does a request lead to the right logs, and how do retries work?** The request becomes a new settings version for each target device. The device fetches it, confirms it and tags matching logs with the `collection_id`. A closing log reports the final count, so the platform knows when it has everything. Every step can be repeated safely because it carries a key, a version or a sequence range.

**How are late logs handled?** They go into the bucket of their event time. The live processor handles 7 days, an hourly job handles up to 90 days, and every bucket shows its completeness.

**What if the device never comes back?** Its progress row becomes unreachable when the request expires. The operator sees "940 of 1,000 devices complete" and can decide whether that is enough.

**What if a request should also fetch logs that are already buffered?** Add a "send from buffer" rule with a time range. The device moves the matching logs to the front of its queue. The range check still works, because order does not matter.

**What if metrics must be fresh within seconds?** Let online devices stream over the open connection and send small counters every few seconds. Show the counters as provisional and use the logs as the final source. Sending only failures early would be cheaper, but it would make the live failure rate too high.

**What if a new grouping, such as device model, is needed?** Add it to new buckets and backfill from the clean logs. Check the row count first. With 20 models, hourly rows grow from 88 million to at most 1.75 billion.

**How is this different from power control (o046)?** There, a late command can be unsafe and its effect must be confirmed. Here, a late request only costs some missing logs, so the hard parts are durable upload and corrected reports.

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are a coaching judgment.

- **Mid level:** The candidate draws both paths, buffers on the device, uses a queue, groups by event time and removes repeats with a stable id.
- **Senior:** The candidate confirms only after a durable write, sizes the storm with numbers and explains each retry in the request path. Late logs correct old buckets without counting twice.
- **Staff:** The candidate shows that range tracking replaces a huge id table, separates live and backlog lanes, and defines completeness for a fleet that is never fully online. The candidate also covers sampling bias, clock errors, rebuilds and what the first release leaves out.

**Common mistakes:**

- The candidate starts with a list of products before agreeing on the requirements.
- The request path is one arrow, with no offline case and no proof that logs came back.
- The metrics use arrival time, so a reconnect storm looks like a spike in events.
- The design confirms the upload before the data is durable.
- The candidate claims exactly-once delivery from the device.
