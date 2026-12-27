# p108: Design answer

**The answer in four sentences:** A stateless receiver appends each signal to a replicated log and confirms it only after that append succeeds. A sink worker reads the log, buffers records in memory and writes one compressed object when the buffer is old enough or large enough. The worker moves its saved read position forward only after the object exists, so a crash just means reading the same records again. A compaction job later merges small objects into larger columnar files and removes repeats.

**How to spend the time:** This was half of a round, so plan for about 25 minutes. Use 4 on questions and scale, 6 on the diagram, 12 on the crash window and the acknowledgment, and 3 on file layout.

## **Clarify:**

| Question | Default used here |
|---|---|
| Is 100 QPS the average or the peak, and will it grow? | average, and plan for 10 times |
| How big is one signal? | 1 KB |
| What does "accepted" promise? | it survives the loss of a whole server |
| Can a device resend? | yes, and each signal has a sequence number |
| May the store hold a repeat for a while? | yes, compaction removes it |
| How soon must data be readable? | within 2 minutes |
| Who reads it, and how? | batch jobs by time range |

Say this early: 100 QPS is small, so throughput is not the hard part. The hard part is the time between accepting a signal and writing it.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Byte rate | 100 x 1 KB | 100 KB/s |
| Burst rate | 10 x 100 KB/s | 1 MB/s |
| Signals per day | 100 x 86,400 | 8.64 million |
| Raw bytes per day | 8.64M x 1 KB | 8.64 GB |
| Stored per day at 5 to 1 | 8.64 / 5 | 1.73 GB |
| Stored per year | 1.73 x 365 | about 630 GB |
| Buffer after 60 s | 100 KB/s x 60 | 6 MB, or 60 MB in a burst |
| Log retention of 7 days | 8.64 GB x 7, then x 3 replicas | 60 GB, about 181 GB stored |

**Flush triggers:** Each partition (an independent slice of the log) flushes at 64 MB of raw data or at 60 seconds, whichever comes first. The time trigger fires at both the average and the burst rate. The size trigger protects memory if the load goes higher.

**Object count:** Use 4 partitions. Each flushes once a minute, so there are 4 x 1,440 = 5,760 objects a day. An average object is 1.5 MB raw and about 300 KB compressed.

**Request cost:** 5,760 writes a day is about 173,000 a month. At an assumed $0.005 per 1,000 writes, that is under $1 a month. One object per signal would be 259 million writes a month, or about $1,300.

**Servers:** One small instance can carry this load. Run two receivers and two sink workers in different zones for failover.

## **API:**

```
POST /v1/signals                      (device certificate gives device_id)
{ boot_id, signals: [ {seq, device_time, type, payload}, ... ] }   up to 500

200 { accepted: [seq, ...] }          sent only after the replicated append
400 { reason }                        bad record, do not resend unchanged
429 / 503 + Retry-After               keep the data and send it later
```

- A `200` means that the service now owns the data, and the device may delete its copy.
- A timeout means that the outcome is unknown, so the device sends the same `seq` again.
- The reply does not mean that the data is in object storage yet. Say this plainly.

## **Data model:**

**Record in the log:** `device_id`, `boot_id`, `seq`, `device_time`, `received_at`, `type`, `schema_version` and `payload`. The partition is a hash of `device_id`. The `boot_id` is a random id that the device draws at each start, because a reset may restart `seq` at 0.

**Raw object key:**

```
raw/p=2/first=000000184200.jsonl.gz
metadata: last_offset, record_count, min_time, max_time, checksum
```

The key depends only on the partition and the first position in the batch. A retry after a crash therefore builds the same key. A small index, updated after each write, lists the raw objects by hour for readers that cannot wait for compaction.

**Compacted file:** `clean/dt=2026-11-01/hour=13/part-000.parquet`, sorted by `device_id` and then `device_time`.

**Manifest:** One small record per hour lists the files that readers should use. Compaction switches it in one step.

## **Architecture:**

```
 devices
    |  HTTPS
    v
 load balancer -> receiver x2 (stateless: identity, format, quota)
                     |  append, wait for 2 of 3 replicas, then reply 200
                     v
            replicated log, 4 partitions, 7 days
                     |  read
                     v
            sink worker x2: in-memory buffer per partition
                     |  flush on 64 MB or 60 s
                     |  1. write object   2. save read position
                     v
            object storage  raw/  ->  compaction (hourly)  ->  clean/ + manifest
                                                                  |
                                                               readers
 bad records -> quarantine prefix, with an alert
```

The log can be Kafka, Kinesis or a similar managed service.

## **Deep dives:**

### 1. Surviving a crash with data in the buffer (reported follow-up)

The buffer is only a cache of the log. The log keeps each record for 7 days, which is long after its normal write to object storage.

The worker follows one order:

1. Read records into the buffer and remember the first and last position.
2. Compress the buffer and write the object, only if the key does not exist yet.
3. Add the object to the hourly index. Adding it twice has no effect.
4. Save the read position as `last + 1`.

| Crash point | What happens on restart |
|---|---|
| While filling the buffer | The records are read again from the saved position. |
| During the upload | No object is visible, because an unfinished upload is not published. The worker writes it again. |
| After the upload, before saving the position | The worker rebuilds the same first position and finds that the key exists. It reads `last_offset` from the object, adds the index entry if it is missing, and continues from there. |
| After saving the position | Nothing needs repair. |

**Why the existence check matters:** A restarted worker may cut the batch at a different point, because the time trigger is not repeatable. Without the check, the next object could overlap the old one. Taking `last_offset` from the existing object closes that gap.

**Two workers on one partition:** A paused worker can wake up after another one took over. If both start at the same position, the write-only-if-absent condition lets one of them win. The loser drops its buffer, reads the winner's `last_offset` and rejoins. The log should also reject a saved position from an old group member.

**A limit of the check:** A stale worker could start a batch at a position in the middle of the new owner's range. That writes an overlapping object. Compaction removes the repeats, so no reader of `clean/` sees them.

### 2. The acknowledgment (reported follow-up)

| Confirm after | Survives process crash | Survives disk or server loss | Device waits | Note |
|---|---|---|---|---|
| Memory buffer | no | no | very short | breaks the requirement |
| Local write-ahead log, flushed to disk | yes | no | short | the disk must survive and be attached again |
| Replicated log | yes | yes, for one server | short | chosen |
| Object storage write | yes | yes | up to the flush interval | simplest set of parts |

**The simpler option is worth naming:** At 100 QPS you can skip the log. The receiver holds each request, writes one object every second and then replies to all waiting requests. That is 86,400 objects a day for each receiver, about $0.43 a day at the assumed price, and compaction cleans them up. It has few parts. The costs are replies that take about a second or more, many open requests in a burst and no replay buffer when object storage is down.

**Why I still choose the log:** Devices get a fast reply. An object storage outage does not stop intake. Other consumers can read the same stream later. If the team does not already run a log and will not pay for a managed one, I would take the simpler option.

**If the interviewer insists on no external log:** Write each record to a local write-ahead log and copy it to a second server before replying. This works, but you now own replication and failover.

### 3. File layout and later reads (reported follow-up)

- **Time in the path:** The clean files are partitioned by date and hour. A query for one day lists only that day's prefix.
- **No `device_id` in the path:** 1,000 devices would multiply the files by up to 1,000. Sort by device inside the file, so that column statistics can skip blocks.
- **Small files are slow to read:** Each file needs its own requests and footer read. Compaction turns 240 raw objects an hour into one file.
- **Size of an hourly file:** 100 KB/s x 3,600 s is 360 MB raw, or about 72 MB compressed. Columnar encoding may change this figure.
- **Append time is not event time:** A device that was offline sends old signals late. Start by partitioning on arrival time and keep `device_time` as a column. If readers mostly query by event time, partition by event date and merge late data into that day.

### 4. Compaction and repeats

The job for an hour starts only after every partition's saved position has passed the end of that hour. A fixed wait is not enough, because a lagging sink can write an old hour very late. The job reads the raw objects of that hour, removes repeated (`device_id`, `boot_id`, `seq`) keys and writes new files. It then switches the manifest and deletes raw objects after 7 days. Running it twice gives the same result.

A repeat that arrives in a later hour escapes this pass. A daily pass over the last few days catches most of these. Readers that need exact counts should also remove repeats by the same key.

### 5. Backpressure

The worker stops reading when its buffer reaches the memory limit. The records then wait in the log. If the log itself is unavailable, the receiver returns `503` and the data stays on the device. The service never confirms data that it cannot store durably.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Durability point | replicated log | memory only | accepted data must survive a crash |
| Delivery | at least once, repeats removed later | exactly once from the device | a lost reply forces a resend |
| Flush time | 60 s | 1 s | fewer and larger objects, at the cost of freshness |
| Raw format | compressed JSON lines | Parquet directly | simple to write and inspect, converted later |
| Partitions | 4 | 1 | allows parallel workers and burst room |
| Components | log plus worker | hold the reply until the object write | faster replies and replay |

A managed delivery service that moves a stream into object storage could replace the sink worker. Offer it, then explain the flush and recovery rules that it hides.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Receiver crashes | unconfirmed requests fail | devices resend to the other receiver |
| Sink worker crashes | its partitions pause | the other worker takes them over and reads again |
| Object storage is down | writes fail and lag grows | retry with backoff, and the log holds 7 days |
| Log is down | nothing can be accepted | return `503`, and devices keep the data |
| Outage longer than retention | accepted data would expire | alert early, extend retention or copy to a second store |
| One bad record | the batch could fail forever | validate on entry and quarantine the record |
| Compaction bug | clean files are wrong | keep raw objects and the old manifest, then rebuild |

**Watch these signals:**

- **Intake:** Track accepted signals per second, error and throttle rates, and reply latency.
- **Buffer:** Track the age of the oldest record that is not yet in object storage.
- **Sink:** Track consumer lag, flush failures, object size and restarts.
- **Correctness:** Compare the positions covered by raw objects with the log, and look for gaps. Count sequence gaps for each device.
- **Silence:** Alert when a device that normally sends goes quiet.

Open a ticket when the oldest unwritten record is older than 5 minutes. Page a person at 1 hour, and escalate at 1 day, while about six days of retention remain.

## **Follow-ups:**

**How does unwritten data survive a crash?** It is already in the replicated log. The worker saves its position only after the object exists, so it reads the records again.

**What does the device get, and when?** It gets a `200` with the accepted sequence numbers after 2 of 3 replicas hold the data. It does not wait for the object.

**How do naming and file size affect reads?** Time prefixes limit what a query lists. Hourly columnar files avoid thousands of small reads.

**What if the rate grows 100 times?** The rate becomes 10 MB/s. Add partitions and workers as needed. With 4 partitions each one takes 2.5 MB/s, so the 64 MB trigger fires at about 26 seconds.

**What if data must be readable within 5 seconds?** Add a second consumer that writes recent signals to a fast store. Keep the object path for bulk reads.

**What if losing a zone or a region matters?** The three replicas already sit in three zones. For a region, copy the log or the objects to a second region and state how much recent data could be lost.

**Can this be exactly once?** The pipeline can give each signal one visible copy in `clean/` within the window that compaction checks. It cannot promise that a signal is sent only once.

## **What a strong answer shows at each level:**

The report names ICT4. The other two bars are a coaching judgment.

- **ICT3:** The candidate draws receive, buffer, batch and write, sets size and time triggers and notices that the buffer can be lost.
- **ICT4:** The candidate does the arithmetic and says that the load is small. The candidate confirms only after a durable write, saves the position after the object write and walks through each crash point. File layout is tied to how data is read.
- **ICT5:** The candidate compares the design with the simpler one and picks by need. The candidate also covers stale workers, repeats across compaction windows, rebuilds, retention during a long outage and who operates the parts.

**Common mistakes:**

- The candidate builds a very large platform for 100 QPS.
- The design confirms the signal while it exists only in memory.
- The read position is saved before the object is written.
- The candidate claims exactly-once delivery without saying how repeats are removed.
- Every signal becomes its own object.

A much larger relative of this question adds device requests and reporting. It is entry o057 in the OpenAI bank, and this answer was written separately.
