# f073: Distributed key-value store, design answer

**Summary:** Split the hash space into shards, and make each shard a Raft group with one replica in each of three zones. Keep small records in an LSM tree, and write large values once to separate blob files. Upload the large value first without a lock. Then commit a small pointer to it, so no lock is ever held during a large disk write.

All sizes and rates are assumptions from `question.md`. Limits for one machine are planning guesses that a benchmark must confirm.

## **Clarify:**

1. How large are the values, on average and at most? This changes the storage engine more than any other answer.
2. Must a read see the latest write? This decides between a consensus design and a leaderless design.
3. During a network partition, should the store refuse requests or risk stale data?
4. What are the peak rate and the read share?
5. Do many callers write the same key? Do they replace the value, or do they read, change and write it back?
6. Do callers need parts of a value, scans, or transactions across keys?
7. What may we lose, and how long may we be down?

### Non-functional requirements

The keywords ask for this list, so write it on the board first. Give each line a target and the part of the design that meets it.

| Requirement | Target | How the design meets it |
|---|---|---|
| Consistency | Linearizable for each key | Raft in each shard, with checked leader reads |
| Durability | Survive the loss of a node or a zone | Two of three replicas on disk before the reply |
| Availability | 99.95% | Automatic failover inside each shard |
| Latency | p99 of 20 ms for reads and 40 ms for writes at 100 KB | One disk read for each large value, and short locks |
| Throughput | 20,000 operations per second at peak | Shards spread over nine nodes |
| Scalability | Grow from 10 TB to 20 TB without downtime | Shards split and replicas move |
| Fairness | One caller or one large value must not slow the rest | Quotas, byte limits and separate queues |
| Recoverability | RPO of 5 minutes and RTO of 4 hours | Snapshots and an archived log |
| Security | Known callers and encrypted data | TLS, access rules for each namespace, encrypted disks |
| Operability | Replace a node without a person | Control plane, metrics and rolling upgrades |

Three pairs conflict. Consistency conflicts with availability during a partition. Durability conflicts with write latency, because each write waits for a second disk. Cost conflicts with durability, because three copies need three times the disk. I rank durability and consistency first.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| One copy | 100 M x 100 KB | 10 TB |
| Three copies | 10 TB x 3 | 30 TB |
| With 25% dead space in blob files | 30 TB / 0.75 | 40 TB |
| Raw disk at 60% full | 40 TB / 0.6 | 67 TB, so nine nodes with 8 TB each |
| Data on each node | 40 TB / 9 | 4.4 TB, or 56% full |
| Reads to clients | 18,000/s x 100 KB | 1.8 GB/s, or 14.4 Gbit/s |
| Reads per node | 18,000 / 9 | 2,000/s and 200 MB/s |
| Reads per node with one zone lost | 18,000 / 6 | 3,000/s and 300 MB/s |
| New values from clients | 2,000/s x 100 KB | 200 MB/s |
| Replica writes per node | 200 MB/s x 3 / 9 | 67 MB/s before cleanup |
| Key records, one copy | 100 M x 200 bytes | 20 GB |
| Key records per node | 20 GB x 3 / 9 | 6.7 GB, which fits in memory |
| Blob positions per node | 100 M x 40 bytes x 3 / 9 | 1.3 GB, which also fits in memory |

**What the numbers say:** Bytes set the size of this cluster, and the request count is modest. The key records and the blob positions fit in memory, so a large read needs only one trip to the disk.

**Shard count:** Use 256 shards of about 39 GB each. One replica is about 52 GB on disk, so copying it at 200 MB/s takes about 260 seconds. Each node holds about 85 replicas and leads about 28 shards.

**Loss of a node:** The other two nodes in its zone must take 4.4 TB, or 2.2 TB each. At 400 MB/s for each node, that takes about 1.5 hours. They would then be 83% full, so replace the lost machine soon.

## **API:**

```text
Get(ns, key, range?, consistency = LINEARIZABLE | STALE_OK)
    -> stream of bytes, version, length | NotFound

Put(ns, key, stream of bytes, checksum, request_id, expected_version?,
    fence_token?)
    -> version | VersionMismatch(current_version)

Delete(ns, key, request_id, expected_version?)
    -> version | VersionMismatch(current_version)

Routing errors:   NotLeader(leader_hint), WrongEpoch(new_shard_info)
Overload errors:  ResourceExhausted(retry_after)
Unclear result:   DeadlineExceeded
```

- **Streaming:** Values move in 1 MB chunks, so a server never holds 64 MB in memory for one request.
- **Conditional write:** `expected_version = 0` means that the key must not exist. The server checks the version before the upload starts, and again at commit. The first check avoids a wasted transfer, and the second one gives the guarantee.
- **Safe retry:** A timeout does not tell the client whether the write committed. The client retries with the same request ID, and the shard returns the stored result.
- **Fence token:** This optional number stops an old lease holder from writing. Deep dive 3 explains it.
- **Version:** Each shard has a counter that rises with every applied write. Versions of a key never go backward, even after a delete.

## **Data model:**

```text
Replicated state (the same on every replica of a shard)
  record:  (ns, key) -> version, kind = INLINE | BLOB | TOMBSTONE,
                        inline bytes, or blob_id + length + checksum,
                        highest fence token seen
  dedup:   (client_id, request_id) -> payload_hash, result, log_time
  meta:    shard_id, hash_range, epoch, version_counter, applied_index

Local state (each replica has its own)
  blob_index:  blob_id -> segment, offset, length
  segments:    append-only files of 1 GB. Each blob has a checksum
               for every 64 KB, counted from its own first byte.

Control plane
  shards:  shard_id -> hash_range, epoch, replicas, leader hint
  nodes:   node_id  -> address, zone, disk used, load
```

- **Partitioning:** Take a 64-bit hash of the namespace and key. Each shard owns one continuous range of hash values. This spreads keys evenly, and it gives up ordered scans.
- **Two kinds of value:** A value up to 4 KB stays in the LSM record. A larger value goes to a blob file, and the record holds its `blob_id`.
- **Values never change in place:** A new write creates a new blob. An old reader can therefore finish while a new version commits.
- **Local position:** Replicas agree on the `blob_id`. Each one decides where the bytes sit on its own disk, so cleanup on one node needs no agreement.

## **Architecture:**

```text
        +--------------------------------+
        | Service + KV client library    |
        | cached shard map, retries      |
        +---+------------------------+---+
            | Get / Put / Delete     | map refresh only
            v                        v
  +--------- DATA PLANE ----------+  +--- CONTROL PLANE ---+
  | Zone A    Zone B    Zone C    |  | small Raft group    |
  | 3 nodes   3 nodes   3 nodes   |<-| placement, epochs,  |
  | s1 LEAD   s1 foll   s1 foll   |  | moves, quotas       |
  | s2 foll   s2 LEAD   s2 foll   |  +---------------------+
  +---------------+---------------+
                  |
     inside each node:
     +------------v-----------------------------------+
     | Raft log   -> LSM tree (records, small values) |
     | Blob segments (large values, written once)     |
     | Blob index, cache, cleanup worker              |
     +------------+-----------------------------------+
                  | snapshots, sealed segments, archived log
                  v
        Object store in a separate account
```

Clients call shard leaders directly. If the control plane is down, traffic continues with cached maps, and only moves and splits stop.

### Write path for a large value

1. The leader checks the caller, the quota, the request ID and the expected version.
2. The client streams the value. The leader writes the chunks to a blob segment and forwards them to both followers. No lock is held.
3. Each replica flushes the blob to disk and checks the checksum.
4. The leader proposes a log entry of about 200 bytes with the key, `blob_id`, length, checksum, request ID and expected version.
5. A replica adds the entry to its log only after it has the blob on disk. If the blob is missing, it fetches the bytes from a peer first.
6. The entry commits when two of three replicas have it on disk. Replicas apply entries in log order. They check the request ID first and the expected version second, and then they change the record.
7. The leader replies.

Step 5 is the key rule. It means that every committed pointer has its bytes on a majority of the replicas, so a new leader never finds a pointer to nothing.

A small value travels inside the log entry and skips steps 2 and 3.

### Read path

1. The leader confirms with a majority that it still leads. One check covers a batch of reads. This method is called ReadIndex. A new leader must first commit an empty entry in its own term, because only then does it know the latest commit point.
2. It waits until it has applied everything up to that point.
3. It looks up the record and pins the blob, so cleanup cannot remove it.
4. It reads the requested blocks, checks them, streams them and removes the pin.

## **Deep dives:**

### 1. Consistency and availability

During a partition, a replica that cannot reach a majority must refuse, or it must answer with data that may be wrong. The CAP theorem describes only this case.

| During a split | Side with a majority | Side without a majority |
|---|---|---|
| Write | Works, after an election if needed | Refused |
| Fresh read | Works | Refused |
| Read with `STALE_OK` | Works | Works, and returns the version so the caller can judge |

I choose consistency for three reasons. Callers can build a safe read, change and write cycle on a version check. There are no conflicting copies of a 40 MB value to merge. The store still survives the loss of one zone, so most failures cost only a short pause.

**Cost:** A leader failure pauses its shards for about 2 to 3 seconds with an election timeout of 1 to 2 seconds. Each write waits for the faster of two followers.

**The other choice:** A leaderless store with N=3, W=2 and R=2 has no election pause. It can also keep accepting writes on both sides of a split if W is 1. In return, two callers can both succeed and one update can be lost. I would choose it for a shopping cart, a session or a cache. Overlapping quorums alone do not make reads linearizable, so I would not promise that.

**Without a partition:** The choice is between latency and consistency. A stale read from a nearby replica skips the leader check and the trip to another zone.

### 2. Large values on disk

**Why not keep them in the LSM tree:** An LSM tree rewrites data each time it merges files. If the tree writes each byte about 10 times, 67 MB/s of new data becomes 670 MB/s of disk writes on each node. Separate blob files avoid most of that.

**Cost of blob files:** An overwrite or a delete leaves dead bytes. A cleanup worker copies the live blobs out of a segment that is half dead, and then deletes the segment. It copies one live byte for each dead byte that it frees, so the total is about 2 writes for each new byte. That is about 133 MB/s on each node.

**Read amplification:** This is the number of bytes read from disk for each byte returned. A large read looks up the record in memory and then does one continuous read, so the ratio is close to 1. This holds because the checksum blocks start at the first byte of the blob, and the last block may be short. For a range of 10 bytes, the store reads one 64 KB block, or two if the range crosses a boundary. It does not read the whole 64 MB. Small values stay inline, because a second lookup would cost more than it saves.

**Cleanup rules:**

- Copy the live blob, flush the copy, and then switch `blob_index` to the new position. The key record does not change, so cleanup never takes a key lock.
- Delete the old segment only when no reader has a pin on it.
- Keep a dead blob while a log entry that names it is still in the log. A follower that is catching up may need it. After the log is cut, that follower uses a snapshot.
- An upload that never commits leaves an orphan blob. Remove it after one hour. If a late log entry names a blob that a replica has removed, step 5 of the write path fetches it again. The leader pins the blob before it proposes, so one copy always exists.
- Give each upload attempt its own `blob_id`. A late retry then cannot touch the blob of the attempt that won.

**Protect small requests:** Limit upload bytes in memory to about 2 GB on each node. Use separate queues for small and large requests, and cap the bandwidth of cleanup and replica moves.

### 3. Lock contention, with pseudocode

Start with one machine, because the lock question is easiest to see there. Then show what replication changes.

**The lock table:** One global lock makes every key wait for every other key. One lock object for each of 100 million keys wastes memory. This table keeps a lock only while somebody uses it.

```python
class LockTable:
    def __init__(self, stripes=1024):
        self.stripes = [(Lock(), {}) for _ in range(stripes)]

    def acquire(self, key, timeout):
        mutex, entries = self.stripes[hash(key) % len(self.stripes)]
        with mutex:                         # held for a few instructions
            e = entries.setdefault(key, Entry(lock=Lock(), refs=0))
            e.refs += 1                     # a waiter keeps the entry alive
        if not e.lock.acquire(timeout=timeout):
            self._unref(key, e)             # a failed wait must clean up too
            raise LockTimeout(key)
        return e

    def release(self, key, e):
        e.lock.release()
        self._unref(key, e)

    def _unref(self, key, e):
        mutex, entries = self.stripes[hash(key) % len(self.stripes)]
        with mutex:
            e.refs -= 1
            if e.refs == 0:
                del entries[key]
```

The `refs` count matters. Without it, one thread could delete the entry while a second thread waits on it. A third thread would then create a new lock, and two threads would hold "the lock" for one key.

**Version 1 holds the lock during the disk write:** It is correct and slow.

```python
def put_v1(key, value, timeout):
    e = locks.acquire(key, timeout)
    try:
        ptr = blobs.append_and_sync(value)      # slow, and everyone waits
        version = next_version()
        wal.append_and_sync(key, version, ptr)  # commit point
        index[key] = Record(version, ptr)
        return version
    finally:
        locks.release(key, e)                   # runs on every error
```

**Version 2 moves the slow part out of the lock:** I would use this one.

```python
def put_v2(key, value, timeout, expected=None):
    ptr = blobs.append_and_sync(value)          # slow, no lock held
    try:
        e = locks.acquire(key, timeout)
    except LockTimeout:
        blobs.mark_dead(ptr)                    # never committed, safe to drop
        raise
    try:
        old = index.get(key)
        current = old.version if old else 0
        if expected is not None and current != expected:
            blobs.mark_dead(ptr)
            raise VersionMismatch(current)
        version = next_version()
        wal.append_and_sync(key, version, ptr)  # small record, commit point
        index[key] = Record(version, ptr)       # readers now see the new value
    finally:
        locks.release(key, e)
    if old:
        blobs.mark_dead(old.ptr)                # cleanup waits for pins
    return version

def get(key, timeout):
    e = locks.acquire(key, timeout)
    try:
        rec = index.get(key)
        if rec is None:
            return None
        blobs.pin(rec.ptr)                      # cleanup must keep this blob
    finally:
        locks.release(key, e)
    try:
        return blobs.read_and_check(rec.ptr), rec.version   # no lock held
    finally:
        blobs.unpin(rec.ptr)
```

`next_version()` is an atomic counter. A shared-exclusive lock, or an atomic swap of the record, would let many readers enter `get` at once. A log flush error is different from the other errors. Its result is unknown, so the code must not mark the blob dead. The node stops and recovers from its log.

**What this buys for one key:**

| Design | Time under the lock | Writes per second to one key |
|---|---|---|
| Version 1, 64 MB at 500 MB/s | 128 ms | about 8 |
| Version 2, one log flush of about 1 ms | 1 ms | about 1,000 |
| Version 2, lock held for a 3 ms Raft commit | 3 ms | about 330 |
| Raft log order, no lock during commit | a pointer swap in memory | limited by the log, in batches |

**What replication changes:** The Raft log already puts the writes of a shard in one order. The leader can propose many writes without waiting for each one. The version check runs when an entry is applied, so no lock is held during the network trip. Only a very short memory lock around the pointer swap remains. This also handles failover, because a lock in the memory of a dead leader protects nothing.

**When version checks are not enough:** With many writers on one key, one writer wins each round and the others repeat their work. Repeating a 64 MB upload is expensive. Three fixes help. Check the version before the upload. Retry with a random delay. For a key that is always busy, give writers a turn through a lease.

**A lease across several calls:** A client that must hold a lock across calls uses a small record in the store.

```python
def acquire_lease(lock_key, owner, ttl):
    holder, version = kv.get(lock_key)          # (None, 0) if missing
    if holder and holder.expires_at > now():
        return None                             # busy, retry with random delay
    try:
        return kv.put(lock_key, Lease(owner, now() + ttl),
                      expected_version=version) # new version = fencing token
    except VersionMismatch:
        return None                             # somebody else won

def release_lease(lock_key, token):
    try:
        kv.delete(lock_key, expected_version=token)
    except VersionMismatch:
        pass                                    # it expired and has a new owner
```

A client can pause for longer than its lease and then continue to write. The fencing token handles this case. The client sends the token with each write, and the store rejects a token that is lower than the highest one seen for that data key. The record keeps that number, and a tombstone must keep it too. The new owner should register its token on the data key before it reads. An old owner cannot write after that point. For a single key, `expected_version` alone already prevents a lost update, and the lease only saves wasted work.

This sketch calls `now()` in the client for brevity. In the real service, the shard leader should set and test `expires_at` with its own clock, so client clocks do not matter.

**Deadlock:** One operation locks one key, so a deadlock cannot occur. If an operation needs several keys, take the locks in sorted key order and use a timeout.

### 4. A disk write that fails during a commit

| Failure point | State after restart | Action |
|---|---|---|
| During the blob write | Partial blob, no log entry | The old value stays. Cleanup removes the orphan. |
| After the blob, before the log entry | Full blob, no log entry | Same as above |
| During the log entry | The last entry fails its checksum | Cut the log at the last good entry. The old value stays unless a peer has the committed entry. |
| After the log entry, before the index change | Entry is in the log | Replay applies it, if the group committed it |
| After the index change, before the reply | The write is done | The client retries with its request ID and gets the stored result |

- **Order:** Flush the blob before the log entry. The opposite order could commit a pointer to missing bytes.
- **Flush error:** Do not call the flush again and trust its success, because the system may already have dropped the failed pages. Stop the replica and rebuild it from its log or from a peer.
- **Full disk:** Reject new writes at 90%. Keep a reserve, because cleanup needs free space to copy live blobs before it can delete anything.
- **Corrupt block:** The checksum fails on read. Fetch the blob from a peer and repair it. A slow background scan finds bad blocks that nobody reads.

### 5. Shard and replica policy

- **Shard key:** Hash the namespace and key. Keys in time order then do not all land on one shard.
- **Shard limits:** Split a shard at about 80 GB of values, or when it carries too much load. The split is a log entry, so all replicas split at the same point. Blobs do not move, and only their records change owner.
- **Placement:** Put one replica in each zone. Balance by bytes, by read bandwidth and by the number of leaders. Balancing only by key count fails when values differ in size.
- **Adding nodes:** Going from 9 to 12 nodes moves about 25% of the data, or 10 TB of the 40 TB. The three new nodes take 3.3 TB each, which is about 2.3 hours at 400 MB/s.
- **Moving a replica:** Add the new copy as a learner that does not vote. Send it a snapshot and the blobs, and then let it follow the log. Replace the old voter with a joint membership change. Move leadership away first if the old copy leads.
- **Stale clients:** Each request carries the shard epoch. A node with a newer epoch returns `WrongEpoch`, and the client refreshes its map.

### 6. Hot keys

- **Many reads of one key:** Serve the blob from memory, and join identical reads into one disk read. A 100 KB value read 10,000 times per second needs 1 GB/s from one leader. That is about 8 Gbit/s, so add short client caches or follower reads if the caller accepts stale data.
- **Fresh reads from followers:** A follower can ask the leader for the current commit point and wait until it has applied it. The bytes then come from the follower, and the leader sends only a small message.
- **Many writes of one key:** One log must order them. More replicas do not help. Limit the rate, or split a counter into several keys.

## **Trade-offs:**

| Decision | Gain | Cost | When I would change it |
|---|---|---|---|
| Raft in each shard | A clear promise for each key | A pause at failover, and no writes without a majority | Callers prefer availability and can merge conflicts |
| Separate blob files | About 2 writes for each byte, against about 10 | A cleanup worker and dead space | Values are mostly under 4 KB |
| Upload before commit | Short locks and a small log | Orphan blobs, and wasted uploads when a check fails | Values are small, so version 1 is simpler |
| Optimistic version checks | No lock across the network | Repeated work under heavy contention | One key is always busy, where a lease fits |
| Three full copies | Simple reads and fast repair | 3 times the disk | Cold, large values, where erasure coding needs less disk |
| Hash shards | Even spread | No ordered scans | Scans become a main use |
| Own disks | Low latency | We run repair and balancing | Latency can be higher, where blobs fit in an object store |

**The last row deserves a mention here:** An object store could hold the blobs, and this system would keep only the records. That removes most of the repair and cleanup work. The cost is a slower first byte. Ask whether the 20 ms target is real before you build the harder version.

## **Failure modes and monitoring:**

| Failure | What callers see | Response |
|---|---|---|
| One node dies | A pause of 2 to 3 seconds on the shards it led | Elections run, and clients retry with a random delay |
| One zone is lost | The same pause, and then no spare replica | Page the on-call engineer. Two full copies remain. |
| Slow disk on a leader | High latency, although heartbeats pass | Watch flush time and move leadership away |
| Follower lacks a blob | None, while the other two replicas are healthy | Fetch from a peer, and alert if the backlog grows |
| Cleanup falls behind | None at first, then a full disk | Give cleanup more bandwidth and slow down writers |
| Retry storm on one key | `ResourceExhausted` for that key | Limit the key, and use retry budgets |
| Two replicas of a shard are lost for good | That shard is down | A person chooses a restore or a forced recovery that may lose writes |
| Bad release or bad delete | Wrong data on all replicas | Restore from backup, because replication copies mistakes |

**Page on:** Error rate and p99 latency by operation and size class, shards without a leader, shards with fewer than three healthy replicas, and disk use above 70%.

**Watch:** Lock wait time, lock hold time, lock timeouts, version mismatch rate, top keys, flush time, dead space, orphan bytes, replication lag, read amplification and age of the last tested restore.

**Backup:** Sealed segments never change, so each one is uploaded once. Archive the log and new blobs every minute. If the average write rate is a quarter of the peak, that is 50 MB/s, or about 4.3 TB per day. Restoring 10 TB at a combined 2 GB/s takes about 83 minutes, which leaves time for replay and checks inside the 4 hours.

**Tests:** Crash the process at each row of the commit failure table and check the state. Run clients during partitions, moves and clock jumps, record the history, and check it for linearizability.

## **Follow-ups:**

1. **Which requirements conflict?** Consistency and availability conflict during a partition. Durability adds latency to each write. I rank durability and consistency first for this store.
2. **What happens when the network splits?** The majority side continues. The other side refuses writes and fresh reads, and it can serve stale reads. I would choose availability when a lost or merged update is acceptable.
3. **Why not keep 40 MB in the LSM tree?** Each merge would rewrite it. Blob files write it once, plus about one more copy during cleanup.
4. **What if the lock holder fails?** `finally` releases the lock after an error. Waiters have a timeout. After a crash the memory locks are gone, and the log decides what committed.
5. **How do you avoid a lock during the disk write?** Write the new blob first, and then lock only to check the version, log the pointer and swap it.
6. **What if the write fails in the middle?** The log entry is the commit point. Before it, the old value stays. After it, replay finishes the work.
7. **What is the read amplification?** It is close to 1 for a full large read. A small range reads one or two 64 KB blocks.
8. **How do you choose shards and replicas?** Hash ranges, 256 shards, one replica in each zone, and balance by bytes and bandwidth.
9. **How do you handle a hot key?** Use memory, joined reads and follower reads for read load. Limit or split the key for write load.
10. **How do you stop a client that lost its lock?** Each lease has a rising token, and the store rejects older tokens.
11. **How do you add transactions across keys?** Run two-phase commit over the Raft groups, and keep the transaction status in one of them. Blobs still upload first, so only pointers are locked. Latency rises, and recovery of abandoned locks becomes a new failure case.

## **What a strong answer shows at each level:**

The source shows no level for this question, so this list is a coaching guide.

- **Mid-level:** The candidate lists requirements with targets, shards the data, keeps three replicas and explains the CAP choice. They write a correct lock for each key and release it on every path.
- **Senior:** The candidate moves the disk write out of the lock without a prompt and explains why the blob must be flushed before the log entry. They size disk and network from the value size. They cover crash points, read amplification and the lock table race.
- **Staff:** The candidate asks whether an object store should hold the blobs. They connect lock scope, log order and failover in one argument. They cover cleanup debt, noisy callers, fencing, restore drills and staged growth.

**Plan for 60 minutes:** Spend 8 minutes on questions and requirements, 5 on numbers, 12 on the API and the two paths, and 7 on consistency. Spend 15 on large values and lock pseudocode, 8 on shards and failures, and 5 on questions. Write version 1 of the lock code first, and then improve it aloud.
