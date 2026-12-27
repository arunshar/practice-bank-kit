# m092: Distributed queue service like Kafka, design answer

**Short answer:** Split each topic into partitions, and make each partition an append-only log with one leader and two followers in different zones. A write is acknowledged after every in-sync replica has it, and there must be at least two of them. Consumers pull by offset and commit their own position, so one stored copy of the log serves many groups. A small Raft group holds the cluster metadata, and old log segments move to object storage.

**Time plan for 45 minutes:** Spend 5 minutes on scope, 5 on numbers, 5 on the API and data model, 10 on the architecture, 15 on two or three deep dives and 5 on failures. The prompt is one line, so narrow it early and say which parts you leave out.

**Clarify:**

I would ask these questions first and state a default when the interviewer has no preference.

| Question | Default I would state | Why it matters |
|---|---|---|
| Is this a replayable log or a job queue? | Replayable log | It decides whether the broker tracks an offset or each message. |
| What order do we need? | Order per key | Global order would force all traffic through one partition. |
| Can we lose an acknowledged message? | No, for one broker or one zone lost | It decides the replica count and the acknowledgment rule. |
| Are duplicates acceptable? | Yes, and consumers are idempotent | It lets us use at-least-once delivery. |
| How long do we keep data? | 7 days | It drives the storage cost. |
| What latency do we need? | p99 below 100 ms end to end | It leaves room for batching and for replication across zones. |

**Functional scope:** The service lets users create topics, produce messages, consume them in groups, commit positions, and replay from an offset or a time.

**Out of scope:** I leave out stream processing, a schema registry and active-active regions.

**Scale:**

All inputs are my assumptions. They are 1 million messages per second on average, 1 KB per message, a peak factor of 3, 3 replicas, 3 consumer groups and 7 days of retention.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average ingest | 1,000,000 x 1 KB | 1 GB/s |
| Peak ingest | 1 GB/s x 3 | 3 GB/s |
| Peak disk writes | 3 GB/s x 3 replicas | 9 GB/s |
| Peak network out | 6 GB/s to followers + 9 GB/s to 3 groups | 15 GB/s |
| Data per day, one copy | 1 GB/s x 86,400 s | 86.4 TB |
| 7 days, three copies | 86.4 x 7 x 3 | about 1,814 TB |
| Disk to buy at 70% full | 1,814 / 0.7 | about 2,592 TB |

**Brokers with local disks only:** A broker with 24 TB of disk gives 2,592 / 24 = 108 brokers. A safe rate of 300 MB/s of disk writes per broker gives 9,000 / 300 = 30 brokers. Storage therefore sets the fleet size, and most of the machines would have idle CPU and network.

**Brokers with tiered storage:** Keep 6 hours on local disk and move older segments to object storage. Local data is 1 GB/s x 21,600 s x 3 = 64.8 TB, or about 93 TB at 70% full. Four brokers could hold that, so throughput now sets the size at 30. I would run 36 brokers, with 12 in each zone. Uploading one copy adds up to 3 GB/s, so peak network out becomes 18 GB/s, which is 0.5 GB/s per broker.

**Loss of one zone:** The 24 remaining brokers hold two copies. Peak writes become 3 x 2 = 6 GB/s, which is 250 MB/s per broker and still below the 300 MB/s limit.

**Partitions:** Suppose one consumer instance handles 2,000 messages per second. Peak traffic then needs 3,000,000 / 2,000 = 1,500 partitions across all topics. I would create 3,000 to allow for skew and growth. That gives 9,000 replicas, or 250 per broker, and about 1 MB/s per partition at peak.

**Requests:** With full 64 KB batches, 3 GB/s is about 46,000 produce batches per second, or about 1,300 per broker. Sending every message alone would mean 3 million per second. Keyed traffic that spreads over many partitions fills smaller batches, so the real rate falls between these numbers and needs a load test.

**API:**

```text
CreateTopic(topic, partitions, replication_factor, retention, min_in_sync)
Produce(topic, partition, producer_id, producer_epoch, first_sequence,
        records[{key, value, headers, timestamp}], acks)
    -> base_offset | NOT_LEADER | NOT_ENOUGH_REPLICAS | THROTTLED
Fetch(topic, partition, offset, max_bytes, min_bytes, max_wait_ms)
    -> records[], high_watermark | NOT_LEADER | OFFSET_OUT_OF_RANGE
OffsetForTime(topic, partition, timestamp) -> offset
GetMetadata(topics[]) -> partition leaders, leader epochs, broker addresses

JoinGroup(group, member_id, topics[]) -> generation, assigned partitions
Heartbeat(group, member_id, generation) -> OK | REBALANCE
CommitOffset(group, member_id, generation, topic, partition, next_offset)
```

- The client library picks the partition as `hash(key) mod partition_count`. Messages without a key stay on one partition until a batch fills, and then the client moves to another.
- The client caches the metadata and talks directly to the leader. A `NOT_LEADER` reply makes it refresh the cache and retry.
- `Fetch` is a long poll. The broker holds the request until `min_bytes` are ready or `max_wait_ms` has passed.
- A committed offset means the next offset to read.

**Data model:**

**Partition log on disk:** Each partition replica is a directory of segment files. The broker appends only to the newest segment, and it closes a segment at 1 GB or after a time limit.

```text
orders-0/
  00000000000000000000.log        record batches in offset order
  00000000000000000000.index      sparse map: offset -> byte position
  00000000000000000000.timeindex  sparse map: timestamp -> offset
  00000000000001048576.log        active segment
```

- **Batch header:** It holds the base offset, leader epoch, record count, checksum, compression type, producer id, producer epoch and first sequence number.
- **Sparse index:** One 8-byte entry per 4 KB of log gives about 262,000 entries, or 2 MB, for a 1 GB segment. A read finds the segment by its name, runs a binary search on the index, and scans at most a few kilobytes.
- **Retention:** The broker deletes whole closed segments, so expiry never rewrites live data. A compacted topic keeps the latest value for each key instead.

**Metadata (in the controller log):** It holds topics, settings, access rules, live brokers, the replica list, the leader, the leader epoch and the in-sync set.

**Group state:** Offsets are stored in an internal compacted topic with the key `(group, topic, partition)`. The queue replicates its own offsets, so we need no second database.

**Architecture:**

```text
 Producers                                             Consumer groups
 (batch, compress,                                     (pull, process,
  hash key)                                             commit offset)
     |                                                        ^
     | Produce to leader                      Fetch by offset |
     v                                                        |
 +---------------- Broker fleet, three zones -----------------------+
 |  Zone 1               Zone 2               Zone 3                |
 |  +-------------+      +-------------+      +-------------+       |
 |  | P0 leader   |----->| P0 follower |      | P0 follower |       |
 |  |             |-------------------------->|             |       |
 |  | P1 follower |<-----| P1 leader   |----->| P1 follower |       |
 |  | group coord |      | group coord |      | group coord |       |
 |  +-------------+      +-------------+      +-------------+       |
 +-------|--------------------------------------------^-------------+
         | closed segments                            | leaders, epochs,
         v                                            | in-sync sets
   Object storage                         Controller quorum (Raft, 5 nodes)
```

The arrows between brokers show the direction of the data. Followers start each transfer with a fetch request.

**Write path:**

1. The producer groups records by partition for up to about 10 ms, compresses each batch and sends it to the leader.
2. The leader checks access, quota, leader epoch and sequence number. It then assigns offsets and appends the batch.
3. Followers fetch from the leader with the same protocol that consumers use, and they append the same bytes.
4. The leader moves the high watermark forward. This is the offset below which every in-sync replica has the data.
5. The leader acknowledges the producer once the high watermark passes the batch.

**Read path:**

1. The consumer sends a fetch with its next offset, and the broker returns records only below the high watermark. A consumer therefore never sees a record that a failover could remove.
2. Recent data comes from the operating system page cache, and the broker can send it to the socket without copying it through the process. Encryption in the broker process removes much of that saving.
3. The consumer processes the batch and then commits the next offset.

**Deep dives:**

**1. Replication and leader failover**

- **Commit rule:** Use 3 replicas, `acks=all` and `min_in_sync=2`. Every acknowledged record is on at least two brokers in two zones.
- **In-sync set:** A follower leaves the set when it stays behind for longer than a limit, for example 30 seconds. The controller records each change, and it can only elect a leader from this set.
- **Failover:** The controller stops receiving heartbeats, picks an in-sync replica, and raises the leader epoch. Followers cut off any records that do not match the new leader's history. Brokers reject requests with an old epoch, so an old leader that returns cannot accept writes.
- **Limit of the guarantee:** If only one replica is in sync, the partition refuses `acks=all` writes and still serves committed reads. If every in-sync replica is gone, the partition stays offline until one returns. Electing a stale replica would restore service and lose acknowledged data, so I turn it off by default and allow it per topic.
- **Disk flush:** The broker acknowledges from memory on two or more machines and flushes to disk in the background. Separate zones protect against a local power loss. A power loss in every zone at once could still lose the last few seconds, so I would state that risk openly.

**2. Ordering, retries and duplicates**

- A single leader assigns offsets, so order holds inside one partition.
- A producer can time out after the leader has stored the batch, and the retry would then create a duplicate. The leader keeps the last sequence numbers for each producer id and partition. It accepts the next expected number, acknowledges a repeat without appending it, and rejects a gap.
- These numbers are part of the batch header, so a new leader can rebuild the table from its log.
- A producer that restarts receives a new id, so this check does not cover a message that the application sends again. A stable event id in the message lets the consumer remove that duplicate.

**3. Consumer groups**

- **Assignment:** Each partition belongs to one member of a group at a time. The partition count is therefore the upper limit on useful consumers in the group.
- **Coordinator:** One broker manages each group, chosen by a hash of the group name. It tracks heartbeats and raises the generation number at each rebalance.
- **Fencing:** A paused consumer may wake up after its partitions have moved. Its commit carries an old generation, and the coordinator rejects it. The consumer may still have written to an outside database, so that write must be idempotent as well.
- **Short pauses:** Sticky assignment moves only the partitions that must move, and the other members keep reading. Static member ids avoid a rebalance during a quick restart.
- **Commit order:** Committing after processing gives at-least-once delivery. Committing before processing gives at-most-once delivery.

**4. Tiered storage and slow readers**

- The leader uploads closed segments and their indexes, and records each upload in a replicated metadata log. Local copies are deleted only after that record is committed.
- A reader that is two days behind reads from object storage through a separate thread pool and a separate quota. It cannot push recent data out of the page cache for the live readers.
- A replacement broker copies only the local hours. The average is 64.8 TB / 36 = 1.8 TB per broker, compared with 1,814 / 108 = 16.8 TB in the design without tiering.

**Trade-offs:**

| Choice | What we gain | What we give up |
|---|---|---|
| Consumers pull | Each consumer sets its own pace, and replay is simple | An idle consumer needs a long poll |
| Offset per partition | Broker state is very small | One slow message blocks those behind it in the partition |
| In-sync set, not majority quorum | Three copies survive two failures if the in-sync set was full | One slow follower delays writes until it leaves the set |
| `min_in_sync=2` | An acknowledged write survives one broker loss | Writes stop when two of three replicas are down |
| Many partitions | There is more parallel work and smaller hot spots | Batches are smaller, failover is longer and there is more metadata |
| Tiered storage | The fleet falls from 108 to 36 brokers in this estimate | Old reads are slower, and we pay for object storage and requests |
| Batching for about 10 ms | Far fewer requests and better compression | Each message can wait up to 10 ms longer |

I use a majority quorum (Raft) for the metadata, because that data is small and must stay consistent. I use the in-sync set for the messages, because it needs fewer copies for the same number of failures.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Broker crash | Its partitions have no leader for a few seconds | The controller elects in-sync replicas, and producers retry safely |
| Zone loss | Every partition keeps two replicas | Writes continue with no spare replica, so page the on-call engineer |
| Slow follower | It delays `acks=all` writes | It leaves the in-sync set after the limit |
| Controller loses its majority | Existing leaders keep serving, but no leader or topic can change | Run 5 nodes over 3 zones, with at most 2 in a zone |
| Disk full | Appends fail | Alert at 70%, throttle producers, and move replicas |
| Corrupt batch | The checksum fails | Fetch the batch again from another replica |
| Object storage outage | Uploads stop and local disks fill | Keep spare disk for several hours, and never delete a segment before upload |
| Bad consumer release | Lag grows, or results are wrong | Roll back, reset the offset, and replay |

With no uploads, local data grows by 3 GB/s on average across the fleet, or about 83 MB/s per broker. A 24 TB broker that holds 1.8 TB would reach 70% (16.8 TB) after about 50 hours.

**Metrics that page someone:**

- Partitions without a leader, and partitions below `min_in_sync`.
- Produce and fetch errors, and p99 latency for each.
- Consumer lag in seconds, compared with the retention time. A group that lags beyond retention loses data that it never read.
- Disk use, and the age of the oldest segment that is not uploaded.

**Metrics for dashboards:** Track under-replicated partitions, in-sync set changes, rebalance counts, traffic skew between partitions and page cache hit rate.

**End-to-end check:** A small probe writes numbered messages to every broker and reads them back. It measures the real latency, and it finds lost, repeated or reordered messages.

**Safe operation:** Quotas on bytes and requests stop one client from using a whole broker. Rolling upgrades restart one broker at a time, and they wait until every partition is fully replicated before the next restart. Use TLS, access rules per topic, and encryption at rest.

**Follow-ups:**

These are my own practice follow-ups, because the report shows none.

1. **Hot key:** All messages for one key go to one leader and one consumer, so more brokers do not help. First, check whether that key really needs strict order. If it does not, add a suffix to spread the key over several partitions and merge the results later. If it does, give it a dedicated partition and make the consumer faster.
2. **Leader dies after the acknowledgment:** The message is safe under `acks=all` and `min_in_sync=2`, because at least one other in-sync replica has it and only such a replica can become leader. With `acks=1`, the message can be lost.
3. **Exactly once:** Inside the queue, a transaction can write the output records and the input offsets together, and readers skip records from aborted transactions. The guarantee ends at an outside system. There, store the offset in the same database transaction as the result, or use an idempotent write with an event id.
4. **Two days of lag:** Old reads come from object storage with their own quota. Average traffic is 1 GB/s over 3,000 partitions, or about 0.33 MB/s per partition. A consumer that handles 2,000 messages per second processes 2 MB/s, so it gains about 1.67 MB/s on one partition. Two days of lag is about 58 GB per partition, and it clears in about 10 hours. That needs one consumer per partition, and a consumer that owns two partitions gains less on each. More consumers help only up to the partition count.
5. **Adding partitions:** The hash result changes, so new messages for a key can go to a new partition while old ones wait in the old partition. Create more partitions than needed at the start. When strict order matters, create a new topic, drain the old one, and then switch the consumers.
6. **Message that always fails:** Retry a few times with a growing delay, then write it to a dead-letter topic with the error and the original offset, and continue. This breaks order for that key. A strict consumer must stop, or it must hold back later messages for the same key.
7. **Second region:** Copy topics asynchronously with a mirror service, and translate the consumer offsets. A failover can lose the last seconds and repeat some messages. Synchronous copies avoid that loss, but each write then pays the delay between regions.
8. **Delayed delivery:** Store the message in a time-ordered store with its due time, and have a scheduler publish it to the real topic when it is due. For a few fixed delays, one topic per delay is simpler, because the messages in each topic become due in order.

**Task queue version:** A job queue tracks each message by itself. A worker takes a lease on a job, and the job returns when the lease ends. This removes blocking behind a slow job and allows any number of workers. It costs more state per message, and it gives up strict order.

**Lowest-latency version:** Set the batching delay near zero, use fewer partitions, and keep the consumers' long polls open. Replication across zones then sets most of the write latency, so ask whether replicas in one zone are acceptable.

**What a strong answer shows at each level:**

- **E4:** The candidate explains topics, partitions, offsets and consumer groups. The design has replicas, and the candidate knows that order holds only inside a partition.
- **E5:** The candidate turns the one-line prompt into a clear scope and does the arithmetic without help. They define exactly when a write is acknowledged, trace a leader failure, and explain where duplicates come from. They also raise hot partitions, lag and rebalances before the interviewer does.
- **E6:** The candidate uses the numbers to change the design, for example by noticing that storage sets the fleet size and moving to tiered storage. They cover quotas, upgrades, migration and cost, and they state the remaining risk of each choice.

**Common mistakes:** Weak answers promise global order, claim exactly-once delivery without limits, or put a relational database behind the queue. Another common mistake is to describe Kafka's features without explaining why this design needs them.
