# s123: Distributed key-value store, design answer

**Summary:** Hash each key into one of 512 shards. Make each shard a Raft group with one replica in each of three zones. Clients cache a versioned shard map and call shard leaders directly. A small control plane decides placement and runs rebalancing, and it stays off the request path.

The sizes and rates are assumptions from `question.md`. The per-machine limits are planning guesses, and a benchmark must confirm them.

## **Clarify:**

Ask these questions first, and say why each one matters.

1. Must a read see the latest write? This decides between a leader for each shard and a leaderless quorum design.
2. How much data is there, how fast does it grow, and how large are the values? These set the shard and disk plan.
3. What are the peak rate and the read share? These show whether disk, network or CPU is the limit.
4. During a network split, should the store refuse some requests or return old data?
5. How many independent zones do we have? Three replicas in one rack do not survive a rack failure.
6. Do callers need scans, TTL or transactions? Scans change the partitioning, and the others add cost.
7. Could a managed store do this job? I would raise the point once and then design the system.

Then state the scope: one region, point operations, durable writes and per-key linearizability. Linearizable means that once a write finishes, every later read sees it or something newer.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Logical data | 5 B keys x 2 KB | 10 TB |
| Disk need | 10 TB x 3 replicas x 1.3 LSM overhead | 39 TB |
| Nodes with 4 TB disks at 50% full | 39 / (4 x 0.5) = 19.5, rounded up to a multiple of 3 | 21 nodes, 7 in each zone |
| Data on each node | 39 TB / 21 | 1.86 TB, or 46% of the disk |
| Peak reads and writes | 500,000 x 0.8 and x 0.2 | 400,000/s and 100,000/s |
| Leader reads on each node | 400,000 / 21 | about 19,000/s |
| Same, with one zone lost | 400,000 / 14 | about 28,600/s |
| Client write traffic | 100,000 x 2 KB | 200 MB/s |
| Replica writes on each node | 200 MB/s x 3 / 21 | about 29 MB/s |
| Disk writes on each node | 29 MB/s x write amplification of 10 | about 290 MB/s, plus the log |
| Bloom filters on each node | 5 B x 3 copies x 10 bits / 21 | about 0.9 GB of memory |

**Shard count:** 512 shards hold about 19.5 GB of logical data each. That makes 1,536 replicas, or about 73 on each node, and each node leads about 24 shards. One replica takes about 25 GB on disk. Copying it at a limited 100 MB/s takes about 4 minutes.

**Growth to 30 TB:** The disk need is 30 x 3 x 1.3 = 117 TB. At 50% full, that is 58.5 nodes, so plan for 60. Splitting every shard twice gives 2,048 shards of about 15 GB.

**What the numbers say:** Disk space sets the node count. Compaction writes are the next number to test, because they compete with reads for the disk.

## **API:**

```text
GET    /kv/{key}?consistency=strong|stale
    -> value, version | 404

PUT    /kv/{key}     body: value, request_id, expected_version?, ttl_seconds?
    -> version | 409 VersionMismatch(current_version)

DELETE /kv/{key}     params: request_id, expected_version?
    -> version | 409 VersionMismatch(current_version)

Routing errors:   NotLeader(leader_hint), WrongEpoch(new_shard_info)
Overload:         429 with retry_after
Unclear result:   timeout, so the client retries with the same request_id
```

- **Version:** Each shard keeps a counter that rises with every applied write. The new counter value becomes the key's version.
- **Conditional write:** A caller that reads, changes and writes a value passes the version it read. It cannot erase another caller's update. The value 0 means that the key must not exist.
- **Request ID:** A timeout does not tell the client whether the write happened. The shard remembers recent IDs and returns the stored result for a retry.
- **Dedup cost:** Keeping IDs for 10 minutes means 100,000 x 600 = 60 million records at the peak. At about 64 bytes each, that is 3.8 GB per copy, or about 7.5 MB for each shard.
- **Delete on a missing key:** It succeeds, so a retry is safe.

## **Data model:**

```text
Shard state on each replica
  data:   key         -> value or tombstone, version, write_time, expires_at?, checksum
  dedup:  request_id  -> key_hash, result, log_time
  meta:   shard_id, hash_range, epoch, version_counter, applied_index

Control plane
  shards: shard_id -> hash_range, epoch, replica list, leader hint
  nodes:  node_id  -> address, zone, state, disk used, load
  moves:  move_id  -> shard, source, target, step
```

- **Tombstone:** A delete writes a marker that hides older values. Compaction removes the marker once no older value or open snapshot needs it.
- **Epoch:** This number rises whenever a shard's range or replica set changes. A request with an old epoch is rejected, so a stale map causes a retry and never a wrong answer.
- **TTL:** The leader writes the expiry time and the current time into the log, so every replica decides conditional writes in the same way. Reads compare the expiry time with the leader's clock, so expiry is only as exact as the clocks.

## **Architecture:**

```text
        +----------------------------------+
        | Client library or gateway        |
        | cached shard map, retries        |
        +---+--------------------------+---+
            | get / put / delete       | map refresh only
            v                          v
  +--------- DATA PLANE ---------+   +----- CONTROL PLANE ------+
  | Zone A    Zone B    Zone C   |   | Metadata Raft group      |
  | 7 nodes   7 nodes   7 nodes  |<--| 5 members in 3 zones     |
  | s1 LEAD   s1 foll   s1 foll  |   | placement, epochs, moves |
  | s2 foll   s2 LEAD   s2 foll  |   +--------------------------+
  | s3 foll   s3 foll   s3 LEAD  |
  +--------------+---------------+
                 | snapshots + archived log
                 v
         Object store in a separate account
```

**Routing choice:** Clients hold the shard map and go straight to the leader. A gateway can hold the same code when many languages must be supported, at the cost of one more hop. A coordinator on every request would add a hop and a bottleneck. Peers that gossip about ownership need no control plane, but they can disagree for a while.

### Write path

1. The client hashes the key, finds the shard and calls its leader with the shard epoch.
2. The leader checks the epoch and appends the write to its Raft log. This log is also the write-ahead log.
3. The leader sends the entry to both followers. The entry commits when two of the three replicas have it on durable storage.
4. Replicas apply committed entries in order. They check the request ID first and the expected version second, and then they update the memtable, which is a sorted table in memory.
5. The leader replies after it applies the entry. Full memtables are later flushed to sorted files called SSTables.

**Faster writes:** All shards on a node share one log device, so one fsync covers many writes. The leader also batches entries and sends them before earlier ones are confirmed.

### Read path

1. The leader notes its commit index. It must already have committed an entry in its own term.
2. It confirms with a majority that it is still the leader. One round of messages covers a whole batch of reads. This method is called ReadIndex.
3. It waits until its local state has applied that index.
4. It looks in the memtable, then the block cache, and then the SSTables from newest to oldest.

**Faster reads:** A Bloom filter for each SSTable skips files that cannot hold the key. At 10 bits per key, it gives a wrong "maybe" about 1% of the time. A stale read can go to the nearest replica and skip steps 1 to 3.

## **Deep dives:**

### 1. Sharding

| Scheme | Strength | Weakness |
|---|---|---|
| `hash(key) mod N` | It is very simple. | Going from 21 to 24 nodes moves 87.5% of keys. |
| Consistent hashing with virtual nodes | Only a fair share of keys moves. Any peer can compute the owner. | Placement follows the ring, so it is hard to move one hot piece on purpose. |
| Fixed hash ranges with a shard map | Only a fair share moves. The control plane can place, split and move any shard. | It needs a map and a service that owns it. |
| Ordered key ranges | Scans work. | Sequential keys all hit the last range, which becomes hot. |

I choose hash ranges with a map. Each shard owns one continuous range of a 64-bit hash. The interviewer may expect consistent hashing, so say how the two relate: a shard plays the part of a virtual node, and the map replaces the ring walk. If scans were required, I would switch to ordered ranges with automatic splits.

### 2. Rebalancing

**Which shards move:** Going from 21 to 24 nodes gives the new nodes 3/24 = 12.5% of the replicas. That is about 4.9 TB in total, or 1.6 TB for each new node. At 100 MB/s into each node, the move takes about 4.5 hours. Add nodes in groups of three, so the zones stay balanced.

**How one replica moves:**

1. The control plane records the move, so a crash can resume it.
2. The new node joins the Raft group as a learner. It receives data but does not vote.
3. The leader sends a snapshot and then streams the log until the learner is close behind.
4. A joint membership change swaps the old voter for the learner. If the old voter led the shard, leadership moves first.
5. The epoch rises, the map is published, and the old copy is deleted.

The leader serves reads and writes the whole time. Clients see at most a redirect or a short pause when leadership moves.

**Compared with dual reads:** Many designs copy the data, read from both owners during the move, and then switch. That works for a leaderless store. It is risky here, because two owners could both accept writes. Raft membership changes keep one ordered log, so no dual-read period is needed.

**Limits on a move:** Cap the copy rate for each node, and allow only a few moves at once. Pause moves when p99 latency rises or when any shard has fewer than three healthy replicas. Repair always goes before balancing. The balancer should also ignore small differences, or it will move shards back and forth.

**Split:** A split is an entry in the shard's own log. Every replica applies it at the same point and creates two shards on the same node. No data crosses the network. Both halves copy the version counter, so a key's version never goes backward.

### 3. Failure modes

**Node failure:**

- Followers hear a heartbeat every 100 ms, and they start an election after a random wait of 1 to 2 seconds. Service returns in about 2 to 3 seconds.
- One node leads about 24 of 512 shards, so about 5% of traffic pauses.
- With many shards on a node, combine the heartbeats between each pair of nodes into one message.
- After about 10 minutes, the control plane rebuilds the lost replicas on the other six nodes in the zone. Each receives about 1.86 TB / 6 = 310 GB, which takes about 52 minutes at 100 MB/s. Their disks rise to about 54% full.

**Two nodes in different zones fail together:** Each pair of such nodes shares about 512 / 49, or roughly 10 shards. Those shards lose their majority and stop until one node returns. All other shards keep working. Fast rebuilds shorten the time in which this can happen.

**Zone failure:** Every shard keeps two of three replicas, so all shards elect leaders and continue. The other two zones must carry the full load, which the 28,600 reads per second for each node covers. Do not put a second replica in a surviving zone by default, because each node would need 50% more disk.

**Disk failure or corruption:** A checksum on each block catches silent corruption. The node drops the bad replica and copies a good one. A node that lost its disk must rejoin under a new replica ID. Otherwise it could forget a vote or an entry that it had confirmed.

**Network partition:** The side with two replicas of a shard keeps working. The side with one replica rejects writes and strong reads, and it may serve stale reads. An old leader cannot commit, because it cannot reach a majority. A pre-vote step stops a cut-off node from forcing repeated elections when it returns.

**Slow node:** A slow disk can hurt more than a dead node, because heartbeats still arrive. Watch fsync time and move leadership away from the slow node.

**Control plane failure:** Clients keep their cached maps, and shards still elect leaders. Moves and splits stop until the metadata group recovers.

### 4. Consistency: a leader or quorums

| Question | Raft leader for each shard | Leaderless quorums, N=3, R=2, W=2 |
|---|---|---|
| Concurrent writes | The log orders them. | Replicas can hold conflicting versions. |
| Conflict handling | None is needed. | Last-write-wins, vector clocks or an application merge |
| Repair of old copies | Log replay or a snapshot | Read repair, hinted handoff and Merkle tree comparison |
| Node failure | A pause of a few seconds | No election pause |
| Minority side of a split | It rejects writes. | It can accept writes only if the quorum rules are relaxed. |

`R + W > N` means that the read and write sets overlap. It does not make the store linearizable by itself. A failed write may survive on one replica, and two reads during a write can disagree. Last-write-wins can also drop an acknowledged update when clocks differ. Deletes need care too, because a replica that was away longer than the tombstone lifetime can bring a key back.

I choose Raft because it is easier for callers to use correctly. I would choose quorums for data such as shopping carts, where accepting every write matters most and versions can be merged.

**Configurable consistency:** Offer `strong` and `stale` first. A session option is a cheap next step. The client sends the highest version it has seen for the shard, and a follower waits until it has applied that version.

### 5. Hot keys

- **Many warm keys in one shard:** Split the shard, or move its leader to a quieter node.
- **One key with many reads:** A split cannot help. Merge identical reads in flight. If the caller accepts data that is 1 second old, cache it in the client or read from followers.
- **One key with many writes:** One leader must order them, so more replicas do not help. Batch the writes. A counter can be spread over several keys and added on read, but the total is then not exact at any one moment.
- **Protection:** Track the top keys on each node, and limit the rate for each key and caller.

### 6. Backup and restore

Replication copies a bad delete to every replica at once, so it is not a backup. Snapshot each shard every 6 hours, and archive the committed log every minute. SSTables never change after they are written, so later snapshots upload only new files.

If the average write rate is half the peak, the log grows by 100 MB/s, or 8.6 TB per day. Keeping 3 days needs about 26 TB before compression.

At a combined 2 GB/s, loading 10 TB takes about 83 minutes. Replaying up to 6 hours of log, or 2.2 TB, takes about 18 more. The 4-hour RTO leaves room for checks. Run a restore drill every month, because an untested backup may not work.

## **Trade-offs:**

| Decision | Gain | Cost | When I would change it |
|---|---|---|---|
| Raft for each shard | Clear consistency and automatic failover | A cross-zone trip on each write, and no service without a majority | Callers prefer availability and can merge conflicts |
| Hash ranges with a map | Even spread and planned placement | No scans, and a control plane to run | Scans become a main use |
| LSM tree | Fast writes and good compression | Compaction uses disk and can raise tail latency | Reads dominate, where a B-tree may fit |
| ReadIndex for strong reads | Correct without trusting clocks | One majority check for each batch | Leader leases are faster if clock drift has a proven bound |
| 512 shards | Small moves and fast rebuilds | More heartbeats and logs than with fewer shards | A benchmark shows too much overhead |
| Smart client | One less hop | Library upgrades in every service | Many languages are in use |
| Disks at 50% full | Room for rebuilds and compaction | More machines | Rebuilds prove fast and growth is steady |

## **Failure modes and monitoring:**

| Failure | What callers see | Response |
|---|---|---|
| One node dies | About 5% of traffic pauses for 2 to 3 seconds | Elections run, clients retry with jitter, and replicas rebuild |
| One zone is lost | About a third of shards pause, and then service is normal | Page the on-call engineer, because no spare replica remains |
| Metadata majority is lost | Normal traffic continues | Freeze moves and restore the group |
| Two replicas of a shard are lost for good | That shard is down | A person chooses between a restore and a forced recovery that may lose acknowledged writes |
| Compaction falls behind | Reads slow down, and then writes are limited | Slow the writers early, and move shards away |
| Disk is nearly full | Writes are rejected at 90%, before the disk fails | Alert at 65%, then add nodes |
| Retry storm | Higher latency | Retry budgets, backoff and early rejection |
| Bad release | Errors on one node | Upgrade one node at a time, and keep log formats readable by both versions |

- **Page on:** Success rate, p99 latency by operation, shards without a leader, and shards with only two healthy replicas for more than an hour.
- **Watch:** p50 and p95 latency, request rate, replication lag, elections per hour, fsync time, compaction backlog, cache hit rate, load on each shard, move progress and the age of the last tested restore.
- **Capacity plan:** Forecast disk, disk writes and peak reads for each zone. Order machines when the forecast crosses 65% within the delivery time.
- **Correctness tests:** Run client traffic while injecting crashes, partitions and clock jumps. Record the history and check it for linearizability. Include splits and moves, because ownership changes are the riskiest code.

## **Follow-ups:**

1. **Consistent hashing or ranges?** Hashing spreads load, and ordered ranges allow scans. I use hash ranges with a map, so a single shard can be moved on purpose.
2. **How much data moves?** Three new nodes take 12.5% of the replicas, which is about 4.9 TB over 4.5 hours.
3. **How are requests served during a move?** The leader keeps serving while a learner catches up. A membership change then swaps the replicas.
4. **What happens when a node dies?** Its shards elect new leaders in 2 to 3 seconds. The missing copies are rebuilt in about an hour after a 10-minute wait.
5. **What happens in a partition?** The majority side continues, and the minority side rejects writes and strong reads.
6. **What about a bad disk?** Checksums find the damage, and the replica is rebuilt from a healthy one under a new ID.
7. **Leader or quorums?** I use a leader when correctness matters, and quorums when writes must always be accepted and can be merged.
8. **What about a hot key?** Merge and cache reads. Batch or spread writes. A split helps only when many keys share the load.
9. **What about stale reads?** Followers can serve them, with a session version when a caller must see its own writes.

**If the interviewer adds a second region:** Asynchronous copies keep writes fast but can lose recent data. Synchronous copies add the delay between regions to every write.

**If the interviewer adds transactions:** Use two-phase commit over the Raft groups. Latency rises, and the recovery of locks becomes a new failure case.

## **What a strong answer shows at each level:**

- **SDE II:** The candidate defines the API, shards the data, keeps three replicas and explains what happens when a leader fails.
- **Senior:** The candidate sizes the system, defines consistency exactly, and explains a live move, a partition and a lost response. They compare Raft with quorums and pick one for a reason.
- **Principal:** The candidate leads the conversation and raises failure modes before being asked. They give rebuild times, the effect of two failures at once, limits on rebalancing, safe upgrades and restore drills. They also question whether to build the store, and they name the signals that would change the design.

**What the report suggests:** The candidate described the onsite feedback as mostly positive but was rejected four workdays later. The report gives no reason for this round. It does say that too many hints were needed in the first round, so lead the discussion yourself here.

**Plan for about 40 minutes:** The round mixes behavioral and design questions, and other reports describe 15 to 20 minutes of behavioral talk in a one-hour round. Spend 5 minutes on questions and numbers, 8 on the API and the diagram, and 6 on sharding. Then spend 8 on rebalancing and 10 on failure modes, and keep 3 for trade-offs.
