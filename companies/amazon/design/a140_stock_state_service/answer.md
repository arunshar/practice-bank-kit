# a140: Distribution-center stock state service, design answer

**Short version:** Each distribution center sends versioned snapshots into a durable, partitioned log. A consumer writes each one to a key-value table with a condition that accepts only a newer version for that pair. Lookups read the table by its composite key. A second consumer copies the log into columnar files for analysts. Duplicates and late updates fail the condition, so replay is always safe.

**Plan for a short round:** Spend 4 minutes on questions, 3 on scale, 4 on the API and data model, and 6 on the diagram. Give the remaining 10 or so minutes to the ordering and crash traces, because they are the center of this question.

**Clarify:**

| Question to ask | Choice in this answer | What changes with the other choice |
|---|---|---|
| Is an update a snapshot or a delta? | It is a snapshot. | Deltas need every event applied exactly once, so the write path changes. |
| Does availability subtract reservations? | Yes. The WMS sends both numbers in one update. | If another service owns reservations, it needs its own field and its own version. |
| Who can write a pair? | Only the WMS of that location can write it. | Several writers need one shared sequencer or a merge rule. |
| Which time is the "last update"? | The response returns the source time and the time we received it. | One time alone hides a slow link. |
| Which reads must be fast? | Reads of one pair and batches of known pairs must be fast. | Location-wide or item-wide reads need a second projection. |
| How fresh must a read be? | It is visible within 2 seconds at p99 after acceptance. | A stricter need calls for strong reads and no cache. |

Reservations for customer orders are out of scope. An order service must confirm stock with its own atomic step, because our answer can be seconds old.

**Scale:** The prompt fixes only the orders of magnitude. The exact inputs below are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Possible pairs | 5,000 locations x 10,000,000 items | 50 billion |
| Pairs that exist | 5,000 locations x 100,000 stocked items | 500 million, or 1% of the possible pairs |
| State size | 500 million x 400 bytes with overhead | 200 GB |
| Peak ingest | 50,000/s x 300 bytes | 15 MB/s |
| Updates per day | 20,000/s x 86,400 s | 1.73 billion |
| Raw history per day | 1.73 billion x 300 bytes | 518 GB |
| Columnar history per day | 518 GB / 5 (assumed compression) | about 104 GB |
| History for two years | 104 GB x 730 | about 76 TB |
| Seven days of log | 518 GB x 7 | about 3.6 TB before replication |

The state is small, so throughput decides the shard count. I use the published DynamoDB limits per partition, which are 1,000 write units, 3,000 read units and about 10 GB.

- **Writes:** One conditional write of an item under 1 KB costs 1 write unit. The peak needs 50,000 / 1,000 = 50 partitions.
- **Reads:** One eventually consistent read under 4 KB costs half a read unit. The peak of 200,000 lookups needs 100,000 / 3,000 = 34 partitions.
- **Size:** The data needs 200 GB / 10 GB = 20 partitions.
- **Total:** Reads and writes share each partition, so I plan for about 84 partitions at an even peak. I then size writes for 100,000 per second, so that the consumer can catch up after an outage. That raises the plan to 100 + 34 = 134 partitions.
- **Log:** A Kinesis shard takes 1,000 records or 1 MB per second. The record limit needs 50 shards, and the byte limit needs 15. I use 100 shards, which matches the catch-up rate.

**API:**

```text
POST /v1/locations/{location_id}/stock-updates
  body: { "updates": [ { "event_id", "item_id", "epoch", "seq",
                         "on_hand", "reserved", "status", "source_time" } ] }   # up to 100
  202:  { "results": [ { "event_id", "result": "ACCEPTED" | "INVALID" | "RETRY", "reason"? } ] }

GET  /v1/stock/{location_id}/{item_id}?min_version=...
  200:  { "on_hand": 40, "reserved": 5, "available": 35, "status": "ACTIVE",
          "version": "3.1042", "source_time", "received_at", "feed_status": "CURRENT" }
  404:  the pair was never stocked, which differs from a quantity of zero
  409:  the store has not reached min_version yet, so the caller retries

POST /v1/stock:batchGet          body: up to 100 (location_id, item_id) keys
POST /v1/history/queries         an asynchronous job against the history table
```

- `ACCEPTED` means that the update is durable in the log. It does not mean that a lookup already shows it.
- A stream client may accept part of a batch, so the response has a result for each update. The sender retries only the updates marked `RETRY`, which did not reach the log.
- Each location has its own credential, and it can write only its own `location_id`.
- Full batches of 100 would turn 50,000 updates per second into 500 requests per second. An average location sends only 10 updates per second at peak, so a relay that sends once per second makes about 5,000 requests per second in total. I size the API for the larger number.

**Data model:**

`stock_state` is the lookup table, with one row per existing pair.

| Attribute | Purpose |
|---|---|
| `pk = location_id#item_id` | This composite key is the partition key, and there is no sort key. |
| `version` | This single comparable number combines the epoch and the sequence. |
| `on_hand`, `reserved`, `status` | These fields hold the snapshot. `available` is computed as `max(0, on_hand - reserved)`. |
| `payload_hash` | This hash tells a duplicate from a conflict at the same version. |
| `source_time`, `received_at` | These fields serve readers and freshness metrics. They never decide order. |

`stock_update_log` is the durable stream. Its partition key is the same composite key, so one pair stays in one shard. It keeps seven days.

`stock_history` is an Apache Iceberg table of Parquet files on S3. It has every accepted update, partitioned by hour of receipt and by 16 location buckets. That gives 24 x 16 = 384 partitions per day at about 270 MB each, which avoids small files. Late updates land in the current hour, so old partitions are never rewritten. A query by source time must therefore scan a few extra hours.

`location_feed` has one row per location with the last heartbeat, the age of the oldest unsent update and the current epoch.

**Architecture:**

```text
  Distribution center (x 5,000)
  +----------------------------------+
  | WMS database                     |
  |  one transaction:                |
  |   stock row, seq+1, outbox row   |
  |          |                       |
  |       relay, retries per update  |
  +----------|-----------------------+
             v
      Ingest API  --invalid-->  quarantine queue
      (auth, schema check)
             |
             v
      stock_update_log   100 shards, key = location#item, 7 days
        |                         |
        v                         v
   State consumer            History consumer
   (keyed lanes,             (batches to Parquet)
    coalesce per key)             |
        |                         v
        | write if            stock_history on S3 ---> analysts
        | version is newer        |
        v                         | rebuild, daily audit
    stock_state  <----------------+
        ^
        |  read by key
     Query API  (500 ms local cache)  <--- callers
```

1. The WMS changes the stock row, raises its sequence and adds an outbox row in one transaction. A crash can therefore never lose an update between the two.
2. The relay sends outbox rows and retries each one until the API answers `ACCEPTED` or `INVALID` for it. This gives at-least-once delivery, so duplicates are normal.
3. The ingest API validates the update and writes it to the log before it answers.
4. The state consumer applies the conditional write, and then it moves its checkpoint.
5. The history consumer reads the same log on its own checkpoint. A slow analyst job cannot touch the lookup path.

**Deep dives:**

**1. Ordering and duplicates for snapshots:** One conditional write does all the work.

```text
PUT stock_state[pk] = new row
IF  attribute_not_exists(pk) OR stored.version < new.version

if the condition fails, compare with the stored row that the failure returns:
  stored.version > new.version                  -> late update, count it and move on
  same version, same payload_hash               -> duplicate, move on
  same version, different payload_hash          -> conflict, keep the stored row,
                                                   quarantine the new one, alert,
                                                   ask the source to resend with a new version
```

The check and the write are one atomic step in the store. Reading the row first and writing later would let two consumers overwrite each other. Dropping a late snapshot is safe because the newer snapshot already contains its effect.

**2. Where the version comes from:** The WMS assigns it under the same row lock as the stock change, so it matches the true order. Clocks on different machines drift and can step backward, so a timestamp cannot take this role.

A restore from a backup can move the sequence backward. The service would then reject good updates as old. An operator raises the location's epoch after a restore, and the WMS republishes its pairs. The epoch is compared first, so epoch 4 with sequence 1 beats epoch 3 with sequence 1042. The text form `3.1042` is only for display. The code compares the two parts as integers, because a text comparison would put `3.999` above `3.1042`. A location with 100,000 pairs republishes in 50 seconds at 2,000 per second.

**3. Trace of the three failure cases:** The stored row starts at version 3.1041 with 43 units.

| Step | Event | Condition | Row afterward | Acknowledged |
|---|---|---|---|---|
| 1 | 3.1042, 40 units | Passes | 3.1042, 40 units | Yes |
| 2 | 3.1042 again, same payload | Fails on an equal version | 3.1042, 40 units | Yes, as a duplicate |
| 3 | 3.1040, 45 units, late | Fails on an older version | 3.1042, 40 units | Yes, as late |
| 4 | 3.1043, 38 units, then a crash before the checkpoint | Passes | 3.1043, 38 units | No |
| 5 | 3.1043 is delivered again after the restart | Fails on an equal version | 3.1043, 38 units | Yes, as a duplicate |

The version lives in the same row as the quantity, so they can never disagree. The checkpoint may lag, but it must never run ahead of the write. The transport can promise only what happens inside the transport. It cannot make a write to a different database atomic with its own checkpoint, so the store needs this guard.

**4. The delta variant:** Every distinct delta must count exactly once, in any arrival order. Suppose 50 units receive -3 and then a late +10. The right total is 57. A newest-version rule would drop the +10 and show 47.

- **Simple version:** One transaction inserts `event_id` into a dedupe table and adds the delta to the row. The insert fails if the ID exists, so the whole transaction fails. This costs 2 items x 2 write units = 4 units per event, or 200,000 units per second at peak. Fourteen days of IDs is 24.2 billion rows, or about 3.6 TB at 150 bytes each. That is 18 times the state itself.
- **Better version for one writer per pair:** The row stores `applied_through`, which is the highest sequence with no gap below it. It also stores a small set of sequences applied above that point. The consumer reads the row, checks the sequence, adds the delta, and writes everything back if the row has not changed. The dedupe data and the total share one row, so one conditional write covers both. This costs about 1 write unit and 1 strong read unit.
- **Gaps:** The set is capped at 64 sequences. Above the cap, new deltas go to a durable parking table before they are acknowledged. The service then asks the source to resend from `applied_through + 1`.
- **Physical counts:** A cycle count is a snapshot inside a delta stream. It must be applied in sequence order, because later deltas count and earlier ones are already included.
- **Temporary negatives:** A late receipt can make a total negative for a moment. The row keeps the true sum, and the API shows zero and marks the value as provisional.

The ID expiry in the simple version is a real risk, because a duplicate that arrives after 14 days would count twice. The second version has no expiry. I would still ask for periodic snapshots, because one lost delta makes a total wrong forever.

**5. Partition key:** I hash `location_id#item_id`, which spreads one busy location across many partitions. Partitioning by location alone would be risky. An average location sends 50,000 / 5,000 = 10 updates per second, but a location with 10% of the traffic sends 5,000. That is five times the write limit of one partition. Partitioning by item alone would put a popular item on one partition for all locations.

**6. Hot keys:** One pair can become hot for writes or for reads.

- **Hot writes:** The consumer holds updates for up to 100 ms and writes only the newest version of each pair. One pair then costs at most 10 writes per second. The trade-off is 100 ms of extra delay, and the table skips the middle versions. History still has all of them. This works for snapshots, while deltas in a window must be summed with all their sequences recorded. It protects the table only. One pair still lives in one log shard, so a pair near 1,000 updates per second must be combined at the source.
- **Hot reads:** Each query host caches a row for 500 ms. With 100 hosts, one pair costs at most 200 table reads per second at any traffic level. The trade-off is up to 500 ms of extra staleness, which fits the 2-second target.

**7. Consumer speed:** At peak, each of the 100 shards gets 500 updates per second. A write of about 5 ms done one at a time gives only 200 per second. The consumer therefore runs 16 lanes per shard and hashes each pair to one lane, which keeps a pair in order. It moves the checkpoint only to the oldest update that is not finished. After a one-hour outage at the average rate, the backlog is 72 million updates. The net drain rate is 100,000 - 20,000 = 80,000 per second, so recovery takes 15 minutes.

**8. The read promise:** I would state it in these terms.

- The stored version of a pair never goes backward.
- A default read is eventually consistent, so two reads can briefly return an older version from another replica or cache. A caller that needs its own update passes `min_version`, and the API then skips the cache and uses a strong read.
- Reads across pairs are not one atomic view. A transfer between two locations can appear at both or at neither for a short time.
- An old `source_time` does not prove that data is stale, because a slow item may not change for a week. The relay sends a heartbeat every 10 seconds with the age of its oldest unsent update. `feed_status` turns to `DELAYED` when heartbeats stop, that age grows, or the consumer lags.

**9. Location-wide queries:** Version 1 has no secondary index, because an index that copies every update doubles the write cost. Analysts and exports use the history table. If a live location view becomes a requirement, I add an index keyed by `location_id#bucket`, where the bucket is a hash of the item into 16 parts. A reader queries all 16 buckets and merges them. The buckets spread a location with 5,000 updates per second to about 313 per bucket.

**10. History and rebuild:** The history consumer can write an update twice after its own crash. A merge job removes duplicates by pair and version, and it keeps both sides of a conflict with a flag. To rebuild the state, I take the row with the highest version per pair, load a new table, replay the recent log on top, and then switch readers. The version rule makes the overlap harmless. History expires after two years, but a quiet pair may not change for longer than that. The expiry job therefore keeps the newest row of every pair, or a rebuild would lose those pairs. Loading 500 million rows at 50,000 per second takes 10,000 seconds, or about 2.8 hours.

**Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| Snapshots over deltas | They repair themselves, and late ones can be dropped. | The source must know its full state. | The source can send only changes. |
| A log before the table | It absorbs bursts and allows replay and a second consumer. | It adds delay, and `ACCEPTED` does not mean visible. | A small system with strict read-after-write could write the table directly. |
| Key-value table over a relational database | It splits easily and has cheap conditional writes. | It has no joins and few query shapes. | A few thousand updates per second would fit PostgreSQL with the same version check. |
| Composite partition key | It spreads load evenly. | A whole-location read needs another path. | Most reads list a location. |
| Short local cache | It protects against hot reads. | It adds up to 500 ms of staleness. | Callers need strong reads. |
| History from the log | The lookup path stays separate. | Two consumers can disagree, so an audit is needed. | Analysts need the exact table contents, so I would use the table's change stream. |

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Location loses its link for 4 hours | The outbox keeps about 144,000 updates at 10 per second. Reads show `DELAYED`. | The relay sends the newest snapshot per pair first and then the older ones for history. A per-location rate limit protects the others. |
| Consumer crashes | Another worker takes the shard and repeats some updates. | The version condition turns repeats into no-ops. |
| Old worker still runs after a takeover | Two workers write the same pair. | The condition decides, so the newest version wins. |
| Table throttles | The consumer retries with backoff and jitter, and the lag grows. | The log keeps seven days. An alert fires on the age of the oldest unprocessed update. |
| One malformed update | It could block its shard. | After 3 failed tries, it goes to quarantine and the source is asked to resend that pair. |
| Item is removed from a location | Deleting the row would let a late update bring it back. | The row stays as a tombstone with `status = REMOVED` and its version. |
| WMS is restored from a backup | The sequence goes backward, and good updates look late. | A spike in late rejections for one location triggers the epoch change. |

- **Service targets:** I track lookup p99 latency against 20 ms, availability, and accept-to-visible delay against 2 seconds.
- **Pipeline signals:** I track the oldest unprocessed update per shard, write throttles, the busiest pairs and the age of the last history commit.
- **Correctness signals:** I count duplicates, late updates, same-version conflicts and quarantined updates by location. A conflict should be close to zero, so any one raises a ticket.
- **Audit:** A daily job compares the highest version per pair in history with the table. A second job compares a sample of locations with a full WMS export. The first finds our bugs, and the second finds updates that never reached us.

I would release the design by running it beside the current system and comparing answers. I would then move readers location by location.

**Follow-ups:**

1. **Snapshot or delta:** I pick snapshots, because one conditional write handles repeats and late arrivals. Deltas need durable deduplication in the same atomic write as the total.
2. **Version source:** The WMS raises a per-pair sequence in the stock transaction, with an epoch for restores. Clocks drift, so times are for display only.
3. **Two payloads with one version:** The first one stays, the second goes to quarantine, and the source resends with a new version. Choosing one silently would hide a source bug.
4. **Dropping older updates:** A newer snapshot includes everything before it. A delta contains only its own change, so dropping it loses stock.
5. **Crash after the write:** The update is delivered again, its version equals the stored version, and the write is refused. The conditional write prevents the double application.
6. **Transport guarantees:** They end at the edge of the transport. Our table is a separate system, so the table itself must reject repeats.
7. **Partition key and hot key:** I use the composite key. Coalescing for 100 ms limits hot writes, and it costs 100 ms of freshness.
8. **Whole-location reads:** I use the history table first. I add a bucketed index only when a live view justifies twice the write cost.
9. **Real number of pairs:** I estimate 500 million of the 50 billion possible pairs. I would replace that figure with a measured count.
10. **Read promise:** Reads are eventually consistent, with 2 seconds at p99 after acceptance. The version, two times and the feed status let the caller judge the answer.
11. **History:** It is a separate copy built from the log. It serves analysts, daily audits and full rebuilds.
12. **Growth to ten times the load:** At 500,000 updates per second, the same keys need about 500 table partitions and at least 500 log shards. Packing several updates into one record would cut the shard count, because bytes reach only 150 MB/s.
13. **A second region:** Each location keeps one home region for writes, and the table replicates to the other. Relays keep sent outbox rows for seven days. After a failover they resend those rows, and the version rule discards what already arrived.

**What a strong answer shows at each level:**

- **SDE I:** The candidate draws a queue, a consumer, a table and an API. They pick the composite key and notice that duplicates can happen.
- **SDE II (the reported level):** The candidate asks about snapshots and deltas before drawing. They write the conditional update, trace the duplicate, late and crash cases without help, and size shards from throughput. They keep history off the lookup path and name one hot-key fix with its cost.
- **SDE III:** The candidate questions where the version comes from and handles restores, tombstones and same-version conflicts. They give a precise read promise and separate a quiet item from a broken feed. They also plan the audit, the rebuild and a safe rollout.
- **Common weak spots:** Weak answers order updates by timestamp or claim that the queue gives exactly-once results. Others apply the newest-version rule to deltas, or size the table for all 50 billion pairs.
