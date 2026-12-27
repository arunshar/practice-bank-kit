# h050: Distributed key-value store, design answer

**Summary:** Place keys on a consistent hash ring with virtual nodes, and keep one replica in each of three zones. Any replica can accept a request, so no leader election interrupts service. A write waits for two replicas, and a default read uses the nearest one. Each value carries a version and an absolute expiry time, so replicas can agree on the winner and on when it dies.

All sizes and rates are assumptions from `question.md`. Limits for one machine are planning guesses that a benchmark must confirm.

## **Clarify:**

1. May a read return a value that is slightly old? This is the most important question, because it decides between a leaderless design and a consensus design.
2. During a network partition, should the store refuse requests or risk stale data?
3. How much data is there, how large are the values, and what is the peak rate?
4. Is this a cache in front of another database, or the only copy? This decides how strict durability must be.
5. How is the TTL used? Sessions of 30 minutes and records of 90 days create very different cleanup work.
6. Do callers need conditional writes, scans or transactions?

**Scope I would state:** One region, point operations, durable writes, eventual consistency by default, and quorum reads on request. The prompt stresses availability and read latency, so I lean toward availability. I would say plainly that a booking or a payment should not rely on this mode.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Live data, one copy | 500 M x 1.1 KB | 550 GB |
| Three copies | 550 GB x 3 | 1.65 TB |
| On disk, with 30% overhead | 1.65 TB x 1.3 | 2.15 TB |
| Peak reads and writes | 500,000 x 0.9 and x 0.1 | 450,000/s and 50,000/s |
| Read traffic to clients | 450,000 x 1 KB | 450 MB/s, or 3.6 Gbit/s |
| Replicated write traffic | 50,000 x 1 KB x 3 | 150 MB/s |

**Node count:** Assume that one node can serve 40,000 replica operations per second. I size for the worst case, where every read asks two replicas.

- In normal use, the load is 450,000 x 2 + 50,000 x 3 = 1.05 million replica operations per second.
- With one zone lost, it is 450,000 x 2 + 50,000 x 2 = 1.0 million, on two thirds of the nodes.
- With 45 nodes, 15 in each zone, 30 nodes remain. Each one serves about 33,300/s, or 83% of its limit. A node with 20% more load than the average is then at the limit.

**Memory:** Each node holds 1.65 TB / 45 = 37 GB of live data. A machine with 128 GB of memory can cache all of it today, with room to double. Most reads then never touch the disk.

**What the numbers say:** Request rate sets the number of machines, and storage does not. Default reads ask only one replica, so real load is well below this worst case.

## **API:**

```text
get(ns, key, consistency = ONE | QUORUM)
    -> value, version, expires_at | NotFound

set(ns, key, value, ttl?, version)      -> OK | Unavailable | Timeout
delete(ns, key, version)                -> OK | Unavailable | Timeout

Other errors: StaleRing(epoch), Throttled(retry_after), VersionRejected
```

- **Version:** The client library creates it once for each write. It is a hybrid logical clock value plus a client ID. That clock follows real time, and it also moves past every version that the client has read.
- **Safe retry:** `Timeout` means that the result is unknown. The library retries with the same version, so a late retry cannot overwrite a newer write from another client.
- **TTL:** `expires_at` is the version's wall time plus the TTL. Every replica and every retry computes the same value.
- **Bad clocks:** A replica rejects a version that is more than 500 ms ahead of its own clock. The library corrects its offset from server replies.
- **Write level:** The namespace sets it. The default is two of three replicas.

## **Data model:**

```text
cell:       (ns, key) -> version, expires_at?, kind = VALUE | TOMBSTONE,
                         value, checksum
ring:       epoch, list of (token, node_id), pending ownership changes
node:       node_id -> address, zone, state
namespace:  default_ttl, max_ttl?, write_level, quota, allowed callers
hint:       target_node, cell, created_at
```

- **Storage engine:** Each node uses an LSM tree. It appends a write to a log, keeps it in a sorted memory table, and later flushes sorted files. This suits a steady write load, and the background merge is a natural place to remove expired data.
- **Memory:** A large cache holds hot blocks. Bloom filters let a lookup skip files that cannot hold the key.
- **Durability:** Nodes group many writes into one disk flush. A replica acknowledges after the flush, so losing power in one zone does not lose an acknowledged write.
- **Tombstone:** A delete writes a marker with a version. Removing the row at once would let an old replica bring the value back.

## **Architecture:**

```text
   Service + client library (cached ring, versions, retries)
        |  get / set / delete                    ^ ring refresh only
        v                                        |
  +------------------ DATA PLANE ------------+   |
  |  Zone A        Zone B        Zone C      |   |
  |  15 nodes      15 nodes      15 nodes    |   |
  |  replica 1 <-> replica 2 <-> replica 3   |   |
  |  (any replica can coordinate a request)  |   |
  +------------------+-----------------------+   |
          |          ^ ring epochs               |
          |          |                           |
          |   +------+---------------------------+---+
          |   | CONTROL PLANE: small Raft group      |
          |   | ring, epochs, joins, namespaces      |
          |   +--------------------------------------+
          v
   Object store: snapshots
```

The data plane favors availability. The control plane uses consensus, because two different ideas of who owns a key are dangerous. If the control plane is down, traffic continues with the cached ring, and only membership changes stop.

### Write path

1. The library hashes the key, finds its three replicas, and sends the write to the one in its own zone.
2. That replica coordinates. It checks the quota and the ring epoch, writes locally, and sends the cell to the other two in parallel.
3. Each replica keeps the cell only if its version is higher than the stored one. Equal clock values are broken by client ID.
4. The coordinator replies OK after two replicas have the write on disk.
5. If the third replica is down, the coordinator stores a hint and delivers it later. A hint does not count toward the two.

A write that reaches only one replica returns `Timeout`. It may still become visible later, so the client must retry or read again.

### Read path

- **ONE (default):** The replica in the caller's zone answers. If it is slow, the library also asks a second replica.
- **QUORUM:** The coordinator reads two replicas and picks the higher version. It writes that version back to the older replica before it replies.
- **Order of checks:** Choose the winning version first, and then check whether it is expired or deleted. Reversing this order would return an older value when the newest one has expired.

## **Deep dives:**

### 1. CAP and what callers really get

CAP is about the time when the network is split. A replica that cannot reach the others must either refuse or answer with data that may be stale.

| During a split | Side with two zones | Side with one zone |
|---|---|---|
| Read ONE | Works | Works, but can be stale |
| Read QUORUM | Works | Fails |
| Write with two replicas | Works | Fails |
| Write with one replica | Works | Works, and may later lose to a higher version |

- **Quorum overlap:** With N=3, W=2 and R=2, any read set shares a replica with any write set, because 2 + 2 > 3. A quorum read therefore sees the last completed write, or a cell with a higher version.
- **Limit of this promise:** This is still not linearizable. Versions come from clocks, so a later write from a slow clock can lose to an earlier one. I would say this before the interviewer does.
- **Outside a partition:** The choice is between latency and consistency. ONE is fast and can be stale, usually for a few milliseconds. It can be stale for longer when a replica has just returned.
- **Why no leader:** In a Raft group, losing a leader pauses that shard until an election ends, often for a few seconds. Here the coordinator needs any two replicas, so losing one node only costs a retry.

### 2. Consistent hashing

With `hash(key) mod N`, going from 15 to 16 nodes changes the owner of 15/16, or about 94%, of the keys. On a ring, a new node takes only its fair share, which is 1/16 or about 6%.

- **Placement:** Hash each node to 128 points on the ring. Start at the hash of the key and walk clockwise until you find three nodes in three different zones.
- **Why virtual nodes:** They smooth the load. They also spread the work of a dead node over all of its peers in the zone.
- **Remaining imbalance:** I ran the ring code below with nodes `n0` to `n44`, assigned to the three zones in turn, and keys `key0` to `key19999`. Node load ranged from 0.84 to 1.20 times the average. Adding `n45` moved 6.3% of its zone's copies. Other node names give slightly different figures. More virtual nodes give a smoother load, at the cost of a larger ring and more ranges to repair.
- **Alternative:** Fixed partitions with an explicit table give better control over balance. I would switch if operators need to move single partitions by hand.

**Adding a node safely:**

1. The control plane publishes an epoch that lists the new node as pending for its ranges. It waits until every live storage node confirms this epoch, and then it closes the old one. A coordinator always uses its own ring to choose replicas.
2. New writes go to the old owners and to the pending node. A write needs its normal two old owners plus the pending node.
3. The new node copies existing ranges from several peers. At 34 GB and a limit of 100 MB/s, this takes about 6 minutes.
4. The control plane publishes a second epoch that moves reads to the new owners. Writes keep the rule from step 2.
5. After all live nodes confirm, a final epoch sends writes only to the new owners. The old owner deletes its copy after everyone confirms this epoch too.

Reads and writes must not move in one step. Suppose that the owners change from A, B, C to B, C, D. A coordinator with the new ring could then write to C and D, while one with the old ring reads A and B and misses the write.

Replicas refuse a coordinator that uses a closed epoch, so an unreachable node must load the current ring before it can help again. Each range has one change at a time. These rules keep the read and write sets overlapping. If the pending node fails during the copy, the control plane cancels the join, because writes to those ranges need it.

### 3. TTL and deletes without old values coming back

This part separates this question from a plain key-value store.

**Three cleanup layers:** A read hides an expired value at once. The cache drops expired entries with a small background sweep. Compaction removes them from disk later. Correct results depend only on the first layer.

**The danger:** Version 1 has no TTL. Version 2 has a TTL of one minute, and replica C misses it. If A and B remove version 2 completely after a minute, C still has version 1. The next repair then copies version 1 back to everyone.

**The fix:** After expiry, drop the value but keep a small header of about 100 bytes. It acts as a tombstone. There are two safe ways to remove the header.

1. **Repair first:** Run a full repair of each range every day. Suppose that a repair started at time S on all three replicas and finished. Headers with versions older than S minus 4 hours can then go. Replicas also refuse any write or hint below that line, and hints live for only 3 hours. No older value can appear again.
2. **Maximum TTL:** A namespace can require a TTL of at most M on every write. Any older version then dies by itself, no later than M after the newer version was written. A header can go at version time + M plus a clock margin, with no repair needed. This is ideal for sessions.

**Cost of headers:** Assume an average of 25,000 writes per second, and that every write creates a key with a short TTL. With the first rule, a header can live for about 28 hours, plus the time that the repair takes. The first figure below is this peak.

- First rule: 25,000 x 100,800 s x 100 bytes = 252 GB for each copy, which is 46% on top of the live data.
- Second rule with M of 30 minutes: 25,000 x 1,800 s x 100 bytes = 4.5 GB.

This gap is a good reason to let each namespace declare a maximum TTL. Files in such a namespace can also be grouped by write time, so that a whole file is dropped at once.

**Many keys expiring together:** If a job loads a million keys with the same TTL, they all vanish in the same second. The database behind them then receives all the misses. Add random jitter of about 10% to the TTL in the client library, and allow only one refresh per key in each process.

### 4. Low read latency

- Keep the working set in memory, and read inside the caller's own zone.
- Send a second request to another replica when the first passes its p95 time. This adds at most about 5% more reads and hides a slow node. Turn it off when the cluster is overloaded.
- Limit compaction and repair bandwidth, because they compete with reads.
- Rank replicas by recent latency, so clients avoid a node before it is declared dead.

### 5. Failure and repair

| Outage | What brings the replica back |
|---|---|
| A few minutes, up to 3 hours | Hints replay the missed writes |
| Longer than 3 hours | Anti-entropy repair compares ranges and copies differences |
| Longer than the header lifetime, or a lost disk | Wipe the node and copy its ranges again. It must not rejoin with old data. |
| Dead for 10 minutes | The control plane can replace it. Its peers in the zone then hold about 1/14, or 7%, more data. |

**Anti-entropy:** Each replica builds a Merkle tree for each range, which is a tree of hashes. Two replicas compare the roots and descend only where hashes differ. One range holds about 550 GB / (15 x 128) = 286 MB. A tree with 32,768 leaves covers about 9 KB per leaf, so a difference costs little to fix. Trees leave out headers that may already be removed, or replicas would keep copying them back and forth.

### 6. Hot keys

- **Many reads of one key:** Use a cache of about one second in the client library. If 200 processes use the key, the store sees at most about 200 reads per second for it. Stale data for one second must be acceptable.
- **Many reads that skip the cache:** Spread ONE reads over all three replicas.
- **Many writes to one key:** All three replicas must store each write, so more nodes do not help. Batch in the client, or split a counter over several keys and add them on read.
- **Protection:** Each node tracks its top keys with a small sketch and limits a key or a namespace that harms the others.

### 7. The coding version

This version runs on one machine. `set` and `delete` cost O(log n) amortized or less, and `get` costs O(1) plus the cost of removing expired keys. A test can pass in a fake clock.

```python
import bisect, hashlib, heapq, threading, time

class LocalKV:
    def __init__(self, clock=time.monotonic):
        self._clock, self._lock = clock, threading.Lock()
        self._data = {}          # key -> (value, expires_at or None, seq)
        self._heap = []          # (expires_at, seq, key), may hold stale rows
        self._seq = 0

    def set(self, key, value, ttl=None):
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive")
        with self._lock:
            now = self._clock()
            self._sweep(now)
            self._seq += 1
            expires = None if ttl is None else now + ttl
            self._data[key] = (value, expires, self._seq)
            if expires is not None:
                heapq.heappush(self._heap, (expires, self._seq, key))

    def get(self, key, default=None):
        with self._lock:
            self._sweep(self._clock())
            row = self._data.get(key)
            return default if row is None else row[0]

    def delete(self, key):
        with self._lock:
            self._sweep(self._clock())
            return self._data.pop(key, None) is not None

    def _sweep(self, now):
        while self._heap and self._heap[0][0] <= now:
            _, seq, key = heapq.heappop(self._heap)
            row = self._data.get(key)
            if row is not None and row[2] == seq:   # skip overwritten rows
                del self._data[key]

def h64(text):
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")

class Ring:
    def __init__(self, zone_of, vnodes=128):      # zone_of: node -> zone
        self.zone_of = zone_of
        self.tokens = sorted((h64(f"{n}#{i}"), n)
                             for n in zone_of for i in range(vnodes))

    def replicas(self, key, n=3):
        start = bisect.bisect_left(self.tokens, (h64(key), ""))
        chosen, zones = [], set()
        for step in range(len(self.tokens)):
            node = self.tokens[(start + step) % len(self.tokens)][1]
            if self.zone_of[node] not in zones:
                chosen.append(node)
                zones.add(self.zone_of[node])
                if len(chosen) == n:
                    return chosen
        raise RuntimeError("not enough zones")
```

- **Why the sequence number:** An overwritten key leaves an old row in the heap. The number shows that the row is stale, so it cannot delete the new value.
- **Known limit:** Many overwrites with long TTLs grow the heap. Rebuild it from the dictionary when it is more than twice as large.
- **Tests to say aloud:** Check an overwrite that removes a TTL, a read exactly at the expiry time, a delete followed by a new set, and two threads on one key.
- **Status:** The cache matched a simple model on 500 random call sequences with a fake clock. The threaded check was not run. There is no saved test file, because this entry is a design question.

## **Trade-offs:**

| Decision | Gain | Cost | When I would change it |
|---|---|---|---|
| Leaderless replicas | No election pause, and any zone can serve | Conflicts, repair work and weaker promises | Callers need conditional writes or strict order |
| Highest version wins | Simple, with one value for each key | One of two concurrent writes is lost silently | Callers can merge values, so version vectors or CRDTs fit |
| Read ONE by default | Lowest latency | Stale reads | Most callers need to read their own writes |
| Two replicas for a write | Survives one zone loss | One trip to another zone | A cache namespace can accept one replica |
| Consistent hash ring | Little data moves | Some imbalance, and no ordered scans | Scans become a main use, so range partitions fit |
| LSM tree | Fast writes and cheap expiry | Merges use disk and can raise tail latency | Data is a pure cache, so memory alone is enough |
| Client library routes | One less hop | An upgrade in every service | Many languages are in use, so a proxy tier fits |

**The strong alternative:** Make each partition a Raft group with one leader. Reads and writes for a key become linearizable, and conditional writes are simple. A leader loss pauses the partition, and the side without a majority stops. I would offer this as a separate namespace type later, instead of pretending that quorums give the same promise.

## **Failure modes and monitoring:**

| Failure | What callers see | Response |
|---|---|---|
| One node dies | A few retries, then normal service | Store hints, and replace the node after 10 minutes |
| One zone is lost | Normal service at high load, with no spare replica | Pause repair and extra reads. Page the on-call engineer. |
| Two replicas of a key are down | ONE reads work, and default writes fail | Restore a node. Do not lower the write level without the owner's consent. |
| Control plane is down | Traffic continues | Freeze joins and leaves |
| A clock drifts | Lost updates or early expiry | Alert at 100 ms of drift, and remove the node at 500 ms |
| Repair falls behind | Headers pile up | Keep the headers, slow other background work, and alert |
| Disk is nearly full | New sets are rejected at 90% | Alert at 70%, then add nodes |
| Retry storm | Higher latency | Use retry budgets, backoff with jitter, and early rejection |

**Page on:** Success rate and p99 latency for each operation and namespace, ranges with fewer than two live replicas, and clock drift.

**Watch:** Hint queue age, time since the last full repair, header bytes against live bytes, compaction backlog, cache hit rate, expired keys per second, load per node and top keys. Also sample keys with QUORUM reads to measure how often ONE is stale.

**Backups:** Replication copies a bad delete everywhere, so it is not a backup. Take daily snapshots to an object store. Expiry times are absolute, so a restored key that should be dead stays dead. Reading 550 GB at a total of 500 MB/s takes about 18 minutes.

**Correctness tests:** Inject crashes, partitions and clock jumps. Check that deleted and expired keys never return, that replicas agree after repair, and that acknowledged writes survive one zone loss.

## **Follow-ups:**

1. **What happens in a partition?** The side with two zones works normally. The side with one zone serves ONE reads and rejects default writes.
2. **How much data moves for a new node?** It takes its fair share, about 6% of its zone's copy when the zone goes from 15 to 16 nodes. Hashing modulo N would move about 94%.
3. **How do keys expire everywhere?** The expiry time is part of the cell. A small header stays until repair, or the namespace's maximum TTL, proves that no older value can return.
4. **What if two clients write at once?** All replicas keep the higher version. The other write is lost, so a caller who cannot accept this needs the Raft mode.
5. **How do you handle one slow replica?** Send a delayed second read, and prefer replicas with better recent latency.
6. **How do you handle a hot key?** Cache reads for a short time. Batch writes, or split the value over several keys.
7. **How does a node catch up?** Hints cover up to 3 hours, repair covers longer gaps, and a full copy covers a very long outage or a lost disk.
8. **What if one caller needs strong consistency?** Put that namespace on Raft groups. Raising R and W alone does not make conditional writes safe.
9. **How do you add a region?** Copy cells asynchronously, and keep the write quorum local. Versions decide conflicts. A region failure can lose the last seconds of writes, and header removal must wait for the other region too.

## **What a strong answer shows at each level:**

The source does not give a rubric. These levels are coaching guidance. Reports about the process say that G7 and above have one system design round, and that G9 and above have two, with a more open second round.

- **Mid-level:** The candidate defines the API and the TTL rule, shards with consistent hashing, keeps three replicas and explains quorums.
- **Senior:** The candidate picks a side of CAP from the caller's needs and says what each request type does in a partition. They size the system, and they explain tombstones, repair and hot keys without a prompt.
- **Staff:** The candidate names the limits of quorums and clocks. They link header removal to repair, plan safe ring changes, and offer a clear path to strong consistency. They also ask whether an existing store would do the job.

**Plan for 60 minutes:** Spend 8 minutes on questions and numbers, 7 on the API and the TTL rule, 15 on the ring and the read and write paths, and 20 on CAP, TTL cleanup and one more deep dive. Use 5 minutes for failures and monitoring, and keep 5 for questions.
