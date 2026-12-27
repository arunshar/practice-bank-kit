# l064: Internal distributed key-value store, design answer

**Summary:** Split the hash space into shards. Make each shard a Raft group with one replica in each of three zones. Clients cache a versioned shard map and call shard leaders directly, so the small metadata service stays off the request path. Start with three machines, and grow by splitting shards and moving replicas.

All sizes and rates here are assumptions from `question.md`. Per-machine limits are planning guesses, and a benchmark must confirm them.

## **Clarify:**

Ask these questions first, and say why each one matters.

1. Can we use a managed store or a database that we already run? A small company should build only when cost, control or a missing feature justifies it.
2. How much data is there, how fast does it grow, and how large are the values? These set the shard and disk plan.
3. What are the peak rate and the read share? These decide whether the limit is disk, network or CPU.
4. Must a read see the latest write? This decides between a consensus design and a leaderless design.
5. What may we lose, and for how long may we be down? These are the RPO and RTO, and they shape replication and backup.
6. How many independent zones do we have? Three replicas in one rack do not survive a rack failure.
7. Do callers need scans, TTL or transactions? Each one changes the partitioning or adds cost.

Then state the scope: one region, point operations, durable writes and per-key linearizability. Linearizable means that once a write finishes, every later read sees it or something newer.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Logical data now | 250 M keys x 2 KB | 500 GB |
| With three replicas | 500 GB x 3 | 1.5 TB |
| With 30% LSM space overhead | 1.5 TB x 1.3 | 1.95 TB |
| Per node on 3 nodes | 1.95 TB / 3 | 650 GB, or 33% of a 2 TB disk |
| Peak reads and writes | 20,000 x 0.9 and x 0.1 | 18,000/s and 2,000/s |
| Read traffic to clients | 18,000 x 2 KB | 36 MB/s |
| Write traffic from clients | 2,000 x 2 KB | 4 MB/s |
| Leader to follower traffic | 4 MB/s x 2 followers | 8 MB/s |
| Disk writes per node on 3 nodes | 4 MB/s x write amplification of 10 | about 40 MB/s |
| Leader reads per node | 18,000 / 3 | 6,000/s, or 9,000/s with one node down |

**Growth to 2 TB:** The disk need is 2 TB x 3 x 1.3 = 7.8 TB. At a target of 50% full, that needs 15.6 TB of raw disk, which is eight 2 TB nodes. Use nine nodes, three in each zone. Each node then holds about 870 GB, or 43% of its disk.

**Shard count:** Start with 32 shards of about 15.6 GB each. Split them to 128 shards by 2 TB, which keeps the size at 15.6 GB. One replica takes about 20 GB on disk, so copying it at a limited 100 MB/s takes about 200 seconds.

**What the numbers say:** Three machines can hold the first version. The design is distributed because the company needs availability, and load alone does not require it yet. This point should keep the design small.

## **API:**

```text
Get(ns, key, consistency = LINEARIZABLE | STALE_OK)
    -> value, version | NotFound

Put(ns, key, value, request_id, expected_version?)
    -> version | VersionMismatch(current_version)

Delete(ns, key, request_id, expected_version?)
    -> version | VersionMismatch(current_version)

Routing errors:   NotLeader(leader_hint), WrongEpoch(new_shard_info)
Overload errors:  ResourceExhausted(retry_after)
Unclear result:   DeadlineExceeded
```

- **Version:** Each shard keeps a counter that rises with every applied write. The new value becomes the version of the key. A split copies the counter, so versions of a key never go backward.
- **Conditional write:** `expected_version = 0` means that the key must not exist. A caller that reads, changes and writes a value passes the version it read, so it cannot erase another caller's update.
- **Request ID:** A timeout does not tell the client whether the write committed. The client retries with the same ID, and the shard returns the stored result.
- **Dedup cost:** Keep results for 10 minutes. At the peak that is 2,000 x 600 = 1.2 million records. At about 64 bytes each, it is 77 MB per copy across all shards. The client library stops retrying long before 10 minutes.
- **Delete on a missing key:** It succeeds, so a retry is safe.

## **Data model:**

**Shard state on each replica:**

```text
data:   (ns, key)               -> version, value or tombstone, checksum
dedup:  (client_id, request_id) -> key_hash, payload_hash, result, log_time
meta:   shard_id, hash_range, epoch, version_counter, applied_index
```

**Metadata service:**

```text
shards: shard_id -> hash_range, epoch, replica list, leader hint
nodes:  node_id  -> address, zone, state, disk used, load
moves:  move_id  -> shard, source, target, step
quotas: ns       -> rate, storage, allowed callers
```

- **Partitioning:** Compute a 64-bit hash of the namespace and key. Each shard owns one continuous range of hash values. Hashing spreads keys evenly, and the cost is that ordered scans are not possible.
- **Storage engine:** Each node uses an LSM tree, which buffers writes in memory and flushes sorted files. The Raft log acts as the write-ahead log for data. All shards on a node share one physical log device, so one fsync can cover many writes.
- **Deletes:** A delete writes a tombstone. Compaction can drop it once it hides no older value and no open snapshot needs it. Every replica applies the same log, so an old replica cannot bring the key back.
- **Source of truth:** The shard's own Raft state decides its range and epoch. The metadata map is a routing hint, so a stale map causes a retry and never a wrong answer.

## **Architecture:**

### Compare three options before choosing

| Option | Strength | Cost |
|---|---|---|
| Central coordinator on each request | Clients are simple, and policy lives in one place. | It adds a hop. It must be replicated and scaled, or it becomes a bottleneck and a single point of failure. |
| Decentralized routing, with peers sharing the ring by gossip | No central service sits on the request path. | Nodes can disagree about ownership. Clients or peers must handle stale placement, and debugging is harder for a small team. |
| Separate control and data planes | One place decides placement, and requests go straight to the data nodes. | It needs cached maps, epochs and careful changes of ownership. |

Choose the third option. A small team gets one clear view of placement, and a metadata outage does not stop normal traffic. Consistent hashing is a way to place data, so any of the three options could use it.

A thin client library may be hard to support in many languages. A stateless gateway can then hold the routing code, at the cost of one more hop.

```text
        +-------------------------------+
        | Service + KV client library   |
        | cached shard map, retries     |
        +---+-----------------------+---+
            | Get / Put / Delete    | map refresh only
            v                       v
  +-------- DATA PLANE --------+   +---- CONTROL PLANE ----+
  | Zone A   Zone B   Zone C   |   | Metadata Raft group   |
  | node 1   node 2   node 3   |<--| 3 members, one a zone |
  | s1 LEAD  s1 foll  s1 foll  |   | placement, epochs,    |
  | s2 foll  s2 LEAD  s2 foll  |   | moves, quotas         |
  | s3 foll  s3 foll  s3 LEAD  |   +-----------------------+
  +-------------+--------------+
                | snapshots + archived log
                v
        Object store in a separate account
```

In the first version, the metadata group runs on the same three machines as a separate process. It gets its own machines when the cluster grows.

### Write path

1. The client hashes the key, finds the shard in its cached map and calls the leader with the shard epoch.
2. The leader checks the caller, the quota and the epoch. It then appends the command to its Raft log.
3. The leader sends the entry to both followers. The entry commits when two of the three replicas, usually including the leader, have it on durable storage.
4. Replicas apply committed entries in log order. The apply step checks the request ID first and the expected version second, and then it writes.
5. The leader replies after it applies the entry.

The order in step 4 matters. A retry of a successful conditional write would otherwise fail its own version check.

### Read path

1. The leader notes its current commit index. It must already have committed an entry in its own term.
2. It confirms with a majority that it is still the leader. One round of messages can cover a batch of reads. This method is called ReadIndex.
3. It waits until its local state has applied that index, and then it reads.

A node that only believes it is the leader could return old data, so step 2 is necessary.

## **Deep dives:**

### 1. Consistency and concurrent writes

The log gives all writes to a shard one order. Two plain Puts to a key both succeed, and the later one in the log wins. Two conditional Puts with the same expected version cannot both succeed.

A leaderless design with N=3, R=2 and W=2 stays writable in some cases where Raft pauses. However, overlapping quorums alone do not give linearizable reads. Concurrent writes also need conflict handling, and last-write-wins can drop an acknowledged update. I choose Raft because internal services are easier to write against a strong rule.

### 2. Failure detection and failover

- Leaders send heartbeats every 100 ms. A follower starts an election after a random wait of 1 to 2 seconds. Service for the affected shards should return in about 2 to 3 seconds, which fits the 5-second goal.
- A missed heartbeat only suggests a failure. Safety comes from the majority vote and the term number, so a wrong guess costs time and not data.
- An old leader cannot commit, because it cannot reach a majority in its old term. It also steps down when it loses contact with the majority.
- A pre-vote step stops a node with a bad network link from forcing repeated elections.
- A slow disk can hurt more than a dead node, because heartbeats still pass. Watch fsync time and move leadership away from a slow node.

### 3. Network partition

The side with two replicas elects a leader and keeps working. The side with one replica rejects writes and linearizable reads. If no side has a majority, the shard is unavailable. This is the price of the consistency promise, and the API should report it clearly.

If the metadata group loses its majority, clients keep using cached maps and shards keep electing leaders. Splits, moves and new placements stop until it recovers.

### 4. Replica recovery

- **Short outage:** The replica returns and receives the log entries that it missed.
- **Long outage:** The log has been truncated, so the leader sends a snapshot and then the later entries.
- **Lost disk:** The node must join under a new replica ID. If it returned with an empty disk and its old ID, it could forget a vote or an entry that it had confirmed.
- **Dead node:** After about 10 minutes, the control plane builds a replacement on another node in the same zone. With only three nodes there is no spare, so an operator replaces the machine. Until then, one more failure stops writes.

### 5. Growth and data movement

**Split:** The split is an entry in the shard's own log. Every replica applies it at the same point and creates two shards on the same nodes. The data does not cross the network. The epoch rises, and the dedup records follow their key hash.

**Move a replica:**

1. Add the new node as a learner, which receives data but does not vote.
2. Send a snapshot, and then stream the log until the learner is close to the leader.
3. Swap the old voter for the learner with a joint membership change.
4. If the old voter was the leader, transfer leadership before removing it.
5. Delete the old copy after the change commits.

The leader serves reads and writes through the whole process. Clients see at most a redirect or a short pause for the leader transfer.

**How much data moves:** Going from 9 to 12 nodes moves about 3/12 = 25% of the replicas, which is the smallest balanced amount. Placing keys with `hash mod N` would move about 90% of keys when going from 9 to 10 nodes. Add nodes in groups of three, so each zone stays balanced.

**Move between two groups:** This is needed only for cases such as a shard merge or a new cluster.

1. Record the move and its step in the metadata service, so a crash can resume.
2. Copy a snapshot to the target while the source still owns the range. Include the dedup records, or a retry after the move could apply twice. Stream later writes and deletes.
3. When the lag is small, commit a fence entry in the source log. The source rejects all requests for the range from that point.
4. Let the target apply everything up to the fence. Raise its version counter to at least the source's value, so versions never go backward. Only then activate it.
5. Publish the new epoch. Clients with the old epoch get `WrongEpoch` and refresh.
6. Keep the old copy until the rollback window ends.

There is a short gap between steps 3 and 5. I accept it because two active writers could lose data. Rollback is simple before activation. After activation it needs a move in the other direction, because the target has new writes.

### 6. Hot keys and skew

First decide which problem you have, because the fixes differ.

- **Many warm keys in one shard:** Split the shard, or move its leader to a quieter node.
- **One key with many reads:** A split cannot help. If 100 client processes cache the key for 1 second, they send at most about 100 reads per second for it, even if callers ask 50,000 times per second. This needs one shared fetch per process. The caller must accept data that may be 1 second old.
- **One key with many reads that must be fresh:** Batch the leadership checks and serve from memory. After that, the limit is one leader.
- **One key with many writes:** One leader must order them, so more replicas do not help. Batch the log entries. If the value is a counter, the application can spread it over several keys and add them on read, but it gives up an exact atomic total.
- **Protection:** Each node tracks its top keys with a small sketch. It applies limits to a key and a namespace, so one service cannot harm the others.

### 7. Backup and restore

Replication copies a bad delete to every replica in milliseconds, so it is not a backup. Take a daily snapshot of each shard, and archive the committed log to an object store every minute. LSM files do not change after they are written, so later snapshots upload only new files.

If the average write rate is half the peak, the log is about 2 MB/s, or 173 GB per day. Seven days need about 1.2 TB before compression.

Restoring 500 GB at a combined 500 MB/s takes about 17 minutes. Log replay and checks come on top, and the 2-hour RTO must cover them. Restore each shard to a chosen point, and tell callers that different shards may stop at slightly different moments. Run a restore drill every month.

## **Trade-offs:**

| Decision | Gain | Cost | When I would change it |
|---|---|---|---|
| Build at all | Control over features and cost | On-call work and years of upkeep | A managed store meets the needs |
| Raft in each shard | Clear consistency and automatic failover | A cross-zone trip on each write, and no service without a majority | Callers prefer availability and can merge conflicts |
| Leader reads with ReadIndex | Correct without trusting clocks | One majority check per batch | Leases are faster if clock drift has a proven bound |
| Hash ranges | Even spread and simple splits | No ordered scans | Scans become a main use |
| LSM tree | Fast writes and good compression | Compaction uses disk and can raise tail latency | Reads dominate and values are small, where a B-tree may fit |
| Smart client | One less hop | Library upgrades in every service | Many languages are in use, where a gateway fits |
| 32 shards at the start | Low heartbeat and metadata load | Splits come later | A benchmark shows one shard is a limit |
| Request ID dedup | Safe retries | Extra state in each shard | All callers use conditional writes |

**Growth in steps:**

1. Try a managed store or the database the company already runs.
2. Run three nodes with 32 shards.
3. Add nodes in threes, and move replicas.
4. Split shards when they pass about 20 GB or carry too much load.
5. Add stale follower reads or a second region only when a caller needs them.

## **Failure modes and monitoring:**

| Failure | What callers see | Response |
|---|---|---|
| One node dies | A pause of 2 to 3 seconds on the shards it led | Elections run, and clients retry with jitter |
| One zone is lost | The same pause, and then normal service with no spare replica | Do not place two replicas in one zone. Page the on-call engineer. |
| Metadata majority is lost | Normal traffic continues | Freeze moves and restore the group |
| Two replicas of a shard are lost for good | That shard is down | A person chooses between a restore and a forced recovery that may lose acknowledged writes |
| Disk is nearly full | Writes are rejected at 90%, before the disk fails | Alert at 70%, then add nodes |
| Silent disk corruption | None, if checksums catch it | Drop the replica and rebuild it |
| Retry storm | Higher latency | Retry budgets, backoff and early rejection |
| Bad release | Errors on one node | Upgrade one node at a time, and keep log formats readable by both versions |

**Metrics to page on:** Success rate and p99 latency by operation, shards without a leader, shards with fewer than three healthy replicas, and disk use.

**Metrics to watch:** Replication lag, elections per hour, fsync time, compaction backlog, load per shard, top keys, move progress, age of the last backup and age of the last tested restore.

**Correctness tests:** Run a client workload while injecting crashes, partitions and clock jumps. Record the history and check it for linearizability. Include splits and moves in the test, because ownership changes are the riskiest code.

## **Follow-ups:**

1. **How do you handle hot keys and skew?** Split or move a hot shard. For one hot key, use a short client cache if staleness is allowed, and otherwise batch and limit it.
2. **How do you limit data movement?** Map keys to shards and shards to nodes. A new node takes only its fair share of shard replicas.
3. **How do you detect failure and reroute?** Missed heartbeats start an election. The client follows a leader hint or refreshes its map, and it retries with the same request ID.
4. **Where do replicas go, and how do they recover?** Each zone holds one replica. A replica catches up from the log, or from a snapshot plus the log.
5. **What consistency do callers get?** Each key is linearizable. The log orders concurrent writes, and a version check prevents lost updates. Nothing is promised across keys.
6. **What happens during migration?** The leader keeps serving while a learner catches up. A move between groups has a short fenced gap.
7. **Where are the single points of failure?** There is none at the level of one node or zone, because data and metadata each have three replicas. The region, a bad release and an operator mistake remain, and backups cover part of that risk.

**Extra features and their cost:**

- **TTL:** The leader stamps an expiry time in the log, so replicas agree. Compaction then has more work.
- **Ordered scans:** Partition by key range instead of hash. New sequential keys then create a hot shard.
- **Transactions across keys:** Add two-phase commit over the Raft groups. Latency rises, and lock recovery becomes a new failure case.
- **Second region:** Asynchronous copies keep writes fast but can lose recent data. Synchronous copies add the cross-region delay to each write.

## **What a strong answer shows at each level:**

- **Mid-level:** The candidate defines the API, shards the data, keeps three replicas and explains a leader failover.
- **Senior:** The candidate asks for numbers, compares the routing options before choosing, and defines consistency exactly. They explain a lost response, a partition and a live move without a prompt. They also size the system.
- **Staff:** The candidate questions whether to build at all, and gives a staged plan with limits that trigger each stage. They cover ownership fencing, repair after a lost majority, restore drills, safe upgrades, quotas between teams and the on-call cost.

**Lesson from the report:** The candidate said that this round did not pass, although they had practiced the question. They had started with a coordinator and consistent hashing, and they compared too few options. They also named too little depth on failures, migration and hot keys. Present the three options early, list the deep topics yourself, and ask the interviewer which one to open first.

**Plan for about 60 minutes:** Spend 8 minutes on questions and numbers, 7 on the option comparison, 15 on the API and the read and write paths, 20 on two or three deep dives, and 5 on operations. Leave 5 minutes for questions.
