# t026: Answer

**Short version:** Start with one host. A request changes memory only after its log record is on disk, and one fsync covers many records. No thread holds a lock while it waits for the disk. Snapshots keep the log short, so a restart takes minutes. Then split the keys into shards and replicate each shard's log to three nodes, with an acknowledgment after two disks have the record. The hard parts are the exact acknowledgment point and the way eviction, deletes and snapshots interact with the log.

**Clarify:**

I would ask these questions first, because each answer changes the design.

1. **Is the cache the source of truth?** I assume that the backing store owns old data, and that the cache is the authority for a write until it is flushed.
2. **What does "acknowledged" promise?** On one host, it means the record survives a crash or a power loss. In the cluster, it also survives the loss of one node.
3. **One machine or many?** The prompt says one machine, so I design that first. I then ask before I add shards.
4. **How stale may a read be?** Leader reads are strong. Follower reads are optional and may lag.
5. **What are the sizes and rates?** I use 10 million hot keys, 1 KB values, 500k reads per second and 100k writes per second.

I would then list my topics on the board: single host, WAL and recovery, locks, shards and replicas, failures. I return to that list after each interruption.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Entry size | 32 + 1,024 + 150 B | 1,206 B, about 1.2 KB |
| Working set | 10M × 1.2 KB | 12 GB |
| Three replicas | 12 GB × 3 | 36 GB |
| Log record | 32 + 1,024 + about 44 B of header | 1.1 KB |
| Log rate | 100k × 1.1 KB | 110 MB/s |
| Log traffic on the network | 110 MB/s in, plus 2 × 110 MB/s to followers | 330 MB/s |
| Read traffic | 500k × about 1.1 KB | 550 MB/s, about 4.4 Gbit/s |
| Downtime allowed | 0.05% of a 30-day month | 21.6 minutes |

**What the numbers say:** The working set fits in one server. A 12 GB hash table, 110 MB/s of log and 4.4 Gbit/s of reads are each possible on a large machine. The request rate of 600k per second is the uncertain part, so I would load test it. One machine still cannot survive its own loss, and a slow repair would spend the 21.6 minutes. Replication is therefore the first reason to add machines, and throughput is the second.

**Why fsync needs batching:** Assume that one fsync takes 0.1 ms on a good NVMe drive. At 100k writes per second, one fsync per write needs 10 seconds of disk time in each second. A 1 ms batch window holds about 100 records, or 110 KB, and needs about 1,000 fsyncs per second. That is 0.1 seconds of disk time in each second.

**Cluster size:** Writes need 100k / 10k = 10 leaders, and reads need 500k / 50k = 10 leaders. I start with 24 shards for headroom, so there are 72 replicas. I put them on 18 nodes, six in each of three zones, with four replicas per node.

- **Normal load:** Each shard takes 20.8k reads and 4.2k writes per second. A node leads at most two shards, so it serves at most 41.7k reads and 8.3k writes.
- **One zone lost:** Twelve nodes remain and each one leads two shards. The load is still 41.7k reads and 8.3k writes, which fits the assumed node limits.

These figures treat the read limit and the write limit as separate budgets. If the two share one budget, a node that leads two shards is at 41.7 / 50 + 8.3 / 10 = 1.67 of its capacity. I would then use 36 nodes with two replicas each and balance the leaders. A node then leads at most one shard, even after a zone is lost, and it is at 0.83. The per-node limits are assumptions, so a load test must confirm them. That test must include the log appends of all three replicas, which come to 300k / 18 = 16.7k per second on each node. If each of the four replicas on a node fsyncs every 1 ms, the drive sees 4,000 fsyncs per second. At 0.1 ms each, that is 0.4 seconds of disk time in each second. If the test shows a problem, I let the replicas on one node share a log file and one fsync.

**API:**

I use gRPC or a small binary protocol over long-lived connections. Requests are small, so the cost of a heavier protocol would show.

```text
Get(key, require_leader_read, min_lsn?)
    -> found, value, version, expires_at_ms, applied_lsn
Put(key, value, ttl_ms?, idempotency_key)
    -> version, committed_lsn
Delete(key, idempotency_key)
    -> committed_lsn

Internal, per shard:
AppendWal(shard_id, term, prev_lsn, prev_term, records[], commit_lsn)
AckWal(shard_id, term, durable_lsn)
InstallSnapshot(shard_id, term, snapshot_id, object_path, max_lsn)
Heartbeat(shard_id, term, commit_lsn, flushed_lsn)
```

- **`Get`** returns a miss when the key is absent, deleted or expired. For a key that is only absent from memory, the server first loads it from the backing store.
- **`Put` and `Delete`** return success only after the acknowledgment point. A timeout means that the outcome is unknown, so the client retries with the same `idempotency_key`.
- **`min_lsn`** lets a client read its own write from a follower. The follower waits briefly or sends the client to the leader when it is behind.
- **Errors:** `NOT_LEADER` carries the new leader's address. `RESOURCE_EXHAUSTED` tells the client to back off.

**Data model:**

```text
CacheEntry        key, value_ref, version, expires_at_ms, size_bytes,
                  is_tombstone, access_bits
WALRecord         length, crc32c, lsn, term, batch_no, op (PUT | DELETE), key,
                  value, expires_at_ms, created_at_ms, idempotency_key
SnapshotManifest  shard_id, snapshot_id, max_lsn, end_lsn, flushed_lsn,
                  object_path, checksum, created_at
ShardAssignment   shard_id, hash_range, leader, replicas, config_version
```

- **LSN:** The log sequence number (LSN) counts records inside one shard. It is also the version of the key, so versions keep rising even after a key is evicted and written again.
- **Durable state:** The key, value, version, expiry time, tombstones and recent request IDs must survive a restart.
- **Disposable state:** The eviction structure and access counts can be rebuilt from traffic, so I never log them.
- **`flushed_lsn`:** Every committed change at or below this number has reached the backing store. An entry is "dirty" when its version is higher. This one number replaces a dirty flag on each entry.

**Architecture:**

Step 1 and step 2 are one host.

```text
 clients
    |
 I/O threads --- GET ---> striped hash map (memory) ---> reply
    |                         ^            |
    | PUT, DELETE             | apply      | miss
    v                         | in order   v
 log queue --> log writer --> durable?   loader --> backing store
               (one thread)      |                      ^
                    |            +--> reply             |
                    v                                   |
              WAL segments ----> flusher (coalesces) ---+
                    ^
                    | truncate old segments
              snapshot writer <--- reads the map stripe by stripe
```

Step 3 repeats that host as a replicated shard.

```text
 client library (caches the shard map) <---- placement service
    |                                        (small consensus group)
    v
 leader of shard 7 (zone A) --- log records ---> follower (zone B)
    |          |                                 follower (zone C)
    |          +--- acknowledge after 2 of 3 disks
    v
 backing store              snapshots ---> object storage
```

**Write path:**

1. The client hashes the key and sends the request to the shard leader.
2. The leader checks the size limits, the memory budget and the request ID.
3. The log writer gives the record the next LSN and adds it to the current batch.
4. The leader writes and fsyncs the batch. It sends the same batch to the followers at the same time.
5. Each follower fsyncs the batch and then replies with its durable LSN.
6. The record is committed when two of the three replicas have it on disk.
7. One applier thread per shard updates memory in LSN order. The leader then replies.

On one host, steps 5 and 6 disappear, and the local fsync is the commit point. Step 7 must come after the commit. If memory changed first, another client could read a value that a crash then erases.

**Read path:**

1. The I/O thread hashes the key and takes a short read lock on one stripe.
2. It copies a counted reference to the immutable value and releases the lock.
3. It checks the expiry time. An expired entry is a miss and is queued for removal.
4. On an absent key, one loader fetches the row and other callers for that key wait for it.

A hit does no disk work and sends no message to other replicas.

**Deep dives:**

**1. The log format and the end of the log:** Each record starts with its length and a CRC32C checksum. A crash can leave half a record at the end. Replay stops at the first bad record and looks at what follows it. The log writer starts a new batch only after the fsync of the last batch succeeds. If no record from a later batch follows, the bad record belongs to an unfinished batch. That batch was never acknowledged, so replay cuts the file there. If a later batch does follow, the bad record was once safely on disk and has been damaged since. The node must then refuse that log and copy the shard from a peer. A single host has no peer, so it must raise an alert and not cut the log silently. I preallocate 64 MB segments and fsync the directory after creating one.

**2. A failed fsync:** I treat an fsync error as fatal for that replica. Some systems mark the failed pages as clean, so a second fsync can report success without saving the data. The process stops, and the shard fails over.

**3. Lock contention:** The first rule is that no lock is held during disk or network work. Suppose that a 0.5 ms fsync ran under one global lock. The cache could then do only 2,000 writes per second. Group commit removes that limit. The remaining steps come in this order:

- **Short critical sections:** Values are immutable, so a reader copies a pointer under the lock and copies the 1 KB later.
- **Stripes:** I split the map into 256 parts with one lock each. Two random keys share a lock with a chance of 1 in 256.
- **Cheap reads:** Updating a recency list on every hit turns a read into a write. I record hits in small per-thread buffers and apply them in batches, and I may drop some under load.
- **One owner per core:** If profiles still show lock time, each core owns some stripes and other cores pass it messages. This removes locks, but one busy key can then fill one core.

I would build stripes first and move to core ownership only with a profile in hand.

**4. Snapshots that do not stop writes:** The snapshot writer notes the current applied LSN as `max_lsn`. It then walks the stripes one at a time and copies each under a short lock. Different stripes are captured at slightly different moments, up to `end_lsn`. Recovery fixes this by replaying every record after `max_lsn` in order, at least through `end_lsn`. Each record sets or removes a whole key, so replaying one twice is harmless. I run snapshots on a follower to protect the leader. I avoid `fork`, because heavy writes during a copy-on-write fork can nearly double memory use. If full uploads cost too much, I upload only the stripes that changed since the last snapshot.

**5. Publishing a snapshot and trimming the log:** The writer uploads the files, checks their checksums and publishes the manifest last. A crash before the manifest leaves only garbage. The node deletes a log segment only after the manifest is durable, and only when the segment is below both `max_lsn` and `flushed_lsn`. The second limit matters because the flusher reads the log. It costs little disk, since a node writes about 4 × 4.6 = 18 MB/s of log. The snapshot keeps tombstones that are not flushed yet, together with `flushed_lsn`. A follower that falls behind the trimmed log receives the snapshot instead. That follower may lack log records that are not flushed yet. If it becomes the leader, its flusher first writes every entry and tombstone whose version is above `flushed_lsn`.

**6. Recovery time:** Each shard holds about 0.5 GB and writes 110 / 24 = 4.6 MB/s of log. With a snapshot every five minutes, the log tail is about 1.4 GB. I assume 100 MB/s for downloads and 200 MB/s for replay.

| Case | Arithmetic | Time |
|---|---|---|
| Shard on a new node | 5 s snapshot + 14 s log copy + 7 s replay | 26 s |
| New node, four shards in sequence | 4 × 26 s | about 1.7 minutes |
| One host with all data | 12 GB at 1 GB/s + 33 GB of log at 200 MB/s | 12 s + 165 s, about 3 minutes |

A returning node always joins as a follower. It serves reads only after it has caught up.

**7. Eviction must respect durability:** A plain cache may evict anything. Here, an entry that has not reached the backing store may be the only copy in memory. If it were evicted, the next read would load an older value from the backing store. An acknowledged write would seem to vanish. The rule is that eviction may remove an entry only when `version <= flushed_lsn`.

- **Eviction:** It is not logged, because it changes no logical state. Replay may bring back an evicted entry, and that is safe because later changes to that key are also in the log.
- **Delete of an absent key:** It is still logged. The key may exist in an old snapshot or in the backing store, so skipping the record could bring it back.
- **Tombstone:** It stays in memory until it is flushed. Without it, a read would miss and load the deleted row.
- **Expired dirty entry:** It must still be flushed, or an older row could be loaded later. The backing row carries `expires_at_ms`, and the loader rejects expired rows.

**8. The flusher:** It reads committed records in batches of LSNs and keeps only the last change for each key. It writes rows with the condition that the stored version is lower. It advances `flushed_lsn` only after the whole batch succeeds. After a crash it repeats the last batch, and the version condition makes the repeat harmless. A delete writes a marker row with its version, and a cleanup job removes the marker a day later. Without the marker, a late flush from an old leader could bring the deleted row back.

**9. When the backing store is down:** Dirty data grows by at most 100k × 1.2 KB = 120 MB/s. Suppose that each node gives 16 GB to the cache. The cluster then holds 18 × 16 / 3 = 96 GB of logical data, which leaves 84 GB above the working set. That lasts about 700 seconds if every write uses a new key, and much longer when keys repeat. After that point, the leader rejects writes with `RESOURCE_EXHAUSTED`. It never drops a dirty entry to make room.

**10. The loader race:** A loader reads version 5 from the backing store and is then delayed. A client writes version 9, which is flushed and evicted. The late loader must not install version 5. Each load therefore registers its key in the stripe, and any applied change to that key cancels the load. The caller then retries.

**11. Leader election:** Each shard is a Raft group, and its Raft log is the WAL. The placement service stores only shard ownership and membership. A new leader must have the most complete durable log among a majority. The sample answer picks the follower with the highest committed LSN, and that wording can lose data. Suppose follower B has records up to 100 but has heard of commits only up to 90. Follower C has records up to 95 and has heard of commits up to 92. The leader acknowledged record 100, because its own disk and B had it, and then it died. B is the only safe choice, although C reports the higher commit number. Raft compares the last term and the last LSN, so it chooses B.

**12. An old leader:** A paused leader can wake up and believe that it still leads. Its writes fail because followers reject its old term. Its reads need a separate guard, so it serves strong reads only while it holds a time lease from a majority. A new leader waits for that lease to end and commits an empty record before it serves reads.

**Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| Acknowledgment point | Two of three disks | One network round trip | Local disk only, if losing the last few milliseconds is acceptable |
| Batch window | 1 ms, or earlier at 256 KB | Up to 1 ms added to a write | Shorter under light load |
| Backing-store mode | Write-behind | Dirty data and a flusher | Cache-aside, when the database must be right first |
| Default read | Leader | Reads do not spread over replicas | Follower reads, for data that may lag |
| Locks | 256 stripes | Some waiting on busy stripes | One owner per core, after profiling |
| Eviction | TinyLFU admission with segmented LRU | It is approximate | Plain sampled LRU, if simplicity matters more |
| Partitioning | Hash ranges in 24 shards | No ordered scans | Key ranges, if scans are required |
| Snapshot interval | Five minutes | About 40 MB/s of snapshot writes in total | Longer, if restart time has room |

**Failure modes and monitoring:**

| Failure | What happens | Why it is safe |
|---|---|---|
| Crash after the append, before the memory update | Replay applies the record if it is committed | The log is the truth, and memory is rebuilt from it |
| Crash after the local fsync, before the quorum | The client gets no success. The new leader may keep or drop the record | The outcome was never promised. A retry with the same request ID settles it |
| Slow follower during compaction | It receives a snapshot and then the newer log | The other two replicas still form a quorum |
| Partial record at the end of the log | Replay cuts it off | It was never acknowledged by that disk |
| Client retry after a timeout | The server returns the first result, or waits for it when the first try is still running | Request IDs are in the log and in snapshots |
| One zone lost | Shards elect new leaders within seconds | Each zone holds one replica of each shard |
| Two replicas of a shard lost | The shard stops accepting writes | It prefers an outage to data loss. Permanent loss of both disks can lose a recent write |
| Disk full | The replica stops accepting appends and alerts early | A write without a log record is never acknowledged |

**The cost of request IDs:** With a 60-second window, the table holds 100k × 60 = 6 million IDs. At about 48 B each, that is about 290 MB before replication.

**Metrics to watch:**

- **Requests:** p50, p99 and p99.9 for reads and writes, plus error rate and hit rate, for each shard.
- **Log:** fsync time, batch size, queue length and age of the oldest waiting record.
- **Replication:** follower lag in records and in seconds, elections per hour.
- **Recovery:** age of the last good snapshot, size of the log tail and time of the last restore drill.
- **Dirty data:** `commit_lsn - flushed_lsn`, dirty bytes and rejected writes.
- **Balance:** the hottest keys, the hottest shard and lock wait time.

**Pages and tests:** I page on dirty bytes above 50% of the budget, on a snapshot older than 15 minutes and on any checksum error outside the log tail. I also run a test that kills the process at random points and checks that every acknowledged write is still there. A second test cuts the log at every byte of the last record.

**Follow-ups:**

**1. How do you meet the write latency target?** The local fsync and the replication run in parallel, so only the slower one counts. A planning budget at p99 is 2 ms from the client, 2 ms of queue and batch wait, 2 ms of zone round trip, 2 ms of follower fsync and 1 ms to apply and reply. The total is 9 ms against a target of 15 ms. These are estimates to check in a load test. The quorum also helps, because one slow disk does not delay the commit. I keep one log writer per shard and separate the replication threads from request threads. A larger batch raises throughput and also raises tail latency.

**2. How do you handle a hot key?** Adding shards does not help, because one key always hashes to one shard. For a hot read, a near-cache in the client works best. With 200 clients and a 100 ms lifetime, the leader sees at most 200 × 10 = 2,000 reads per second for that key. Follower reads give up to three times the capacity. Both options return slightly old data, so the caller must accept that. Concurrent misses are merged into one load. For a hot counter, the application can split it into subkeys and add them up on read.

**3. What is the snapshot strategy?** Each shard takes one every five minutes or after 1.5 GB of log, whichever comes first. A follower walks the stripes and uploads the files, and it publishes the manifest last. More frequent snapshots shorten a restart, but they use CPU, memory bandwidth and network.

**4. What are the consistency trade-offs?** Leader reads are the strongest and load the leader. Follower reads are cheaper and may be stale. An acknowledgment after the local log is faster, but it can lose data when that node dies. I choose quorum writes, leader reads by default and follower reads on request. The backing-store mode matters too. Write-through adds the slower store to each write, and it needs a rule for a write that reaches only one of the two. Cache-aside keeps the database first, and the WAL then only keeps the cache warm. In that mode, the application sends a logged delete after each database write, so a restart cannot bring back an old value.

**5. How do you manage memory and eviction?** I store values in slab classes, which limits fragmentation and avoids pressure on a garbage collector. A byte counter covers keys, values and metadata, and eviction starts at 90% of the budget. TinyLFU compares the estimated use of a new key with that of the victim, so one large scan does not push out hot items. TTL is separate. It decides whether a value is correct to return, while eviction only frees memory. Expired items are removed on read and by a background sweep of small samples.

**6. How would you add regions?** Each shard keeps one write region and ships its log to other regions without waiting. Local reads there may be stale. A quorum across distant regions would add a long round trip to each write. At 60 ms, it would break the 15 ms target. The cost is that a lost region can lose the last moments of writes. A 1-second lag puts up to 100k writes at risk, so I would tell the interviewer that number.

**7. What happens in each failure case?** The table above covers all five cases from the question. The common rule is that an acknowledgment follows the commit, and memory follows the log.

**8. How do you scale by sharding?** The client library hashes the key and finds its range in a cached shard map. To move a shard, a new replica loads the snapshot, follows the log, joins the group and then takes leadership. To split a shard, the leader logs a split record. Both children continue from that LSN, so versions still rise. A client with an old map gets `NOT_LEADER` or a newer `config_version` and refreshes. Sharding also divides the locks and the logs, so it helps contention inside a node as well.

**9. Does a quorum remove the need for a WAL?** It does so only under a weaker promise. Three copies in memory survive one crash. They do not survive a power event or a bad release that restarts all three nodes. There is also a quieter problem. Suppose that A and B hold a record in memory and acknowledge it. B restarts empty and then votes with C, which never had the record. That pair is a majority, and the record is gone although only one node crashed and A was merely unreachable. Memory-only replication needs a special rejoin protocol to prevent this. The WAL is the simpler answer, and it also makes restarts fast.

**What a strong answer shows at each level:**

- **Mid level:** The candidate builds a correct single host. The record is durable before the acknowledgment, replay works, a snapshot limits the log, and TTL is separate from eviction.
- **Senior:** The candidate defines the acknowledgment point without being asked. They batch fsyncs with arithmetic, keep locks away from disk work, handle deletes across snapshots and reason through each crash point. They add shards and replicas for a stated reason.
- **Staff:** The candidate sees where the parts conflict. Examples are eviction of unflushed data, a backing store that is down for ten minutes, an old leader that still serves reads, and an unsafe election rule. They also say what they would measure before adding complexity, and how they would test crashes.

The report does not state a level, so these bands are my own judgment.

**Mistakes to avoid:**

- Do not draw a cluster before the single host works. The prompt starts with one machine.
- Do not say that a WAL means no data loss. State which failure and which acknowledgment point you mean.
- Do not hold a map lock during an fsync.
- Do not evict an acknowledged value that exists nowhere else but the log.
- Do not answer a hot-key question with more shards.

**A plan for the round:** Spend 5 minutes on questions, 5 on data and API, and 15 on the single host with its log and recovery. Spend 5 minutes on locks, 15 on shards and replicas, and 10 on failures. Keep the last 5 minutes for questions.
