# h050: Distributed key-value store, design answer

**Summary:** Place keys on a consistent hash ring with virtual nodes, and keep one replica in each of three zones. Any replica can accept a request, so no leader election interrupts service. A write waits for two replicas, and a default read uses the nearest one. Each value carries a version and an absolute expiry time, so replicas can agree on the winner and on when it dies. Nodes find failures by gossip. When memory is full, expired keys leave first and the least recently used keys leave next.

All sizes and rates are in the Assumptions table of `question.md`, which marks the source's minimum values. Limits for one machine are planning guesses that a benchmark must confirm.

## **Clarify:**

1. May a read return a value that is slightly old, and must a client see its own writes at once? This is the most important question, because it decides between a leaderless design and a consensus design. The source accepts eventual consistency and says to ask about the second half.
2. During a network partition, should the store refuse requests or risk stale data?
3. How much data is there, how large are the values, and what is the peak rate?
4. Is this a cache in front of another database, or the only copy? This decides how strict durability must be, and what LRU eviction may throw away.
5. How is the TTL used? Sessions of 30 minutes and records of 90 days create very different cleanup work.
6. Do callers need conditional writes, scans or transactions?

**Scope I would state:** One region, point operations, durable writes, eventual consistency by default, and quorum reads on request. The prompt stresses availability and read latency, so I lean toward availability. I would say plainly that a booking or a payment should not rely on this mode.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Live data, one copy | 1 billion x 1.1 KB | 1.1 TB |
| Three copies | 1.1 TB x 3 | 3.3 TB |
| On disk, with 30% overhead | 3.3 TB x 1.3 | 4.3 TB |
| Peak reads and writes | 500,000 x 0.9 and x 0.1 | 450,000/s and 50,000/s |
| Read traffic to clients | 450,000 x 1 KB | 450 MB/s, or 3.6 Gbit/s |
| Replicated write traffic | 50,000 x 1 KB x 3 | 150 MB/s |

**Node count:** Assume that one node can serve 40,000 replica operations per second. I size for the worst case, where every read asks two replicas.

- In normal use, the load is 450,000 x 2 + 50,000 x 3 = 1.05 million replica operations per second.
- With one zone lost, it is 450,000 x 2 + 50,000 x 2 = 1.0 million, on two thirds of the nodes.
- With 45 nodes, 15 in each zone, 30 nodes remain. Each one serves about 33,300/s, or 83% of its limit. A node with 20% more load than the average is then at the limit.

**Memory:** Each node holds 3.3 TB / 45 = 73 GB of live data. A machine with 128 GB of memory can hold all of it today, and 100 GB is a sensible limit for data. Most reads then never touch the disk. LRU eviction starts when a node reaches that limit.

**The source's minimum:** At 100,000 requests per second, the load after a zone loss is 90,000 x 2 + 10,000 x 2 = 200,000 replica operations per second. Six remaining nodes can serve that at 33,300/s each, so nine nodes are enough for the requests. The same nine nodes would need 3.3 TB / 9 = 367 GB of memory each. With 100 GB per node, memory asks for 33 nodes.

**What the numbers say:** At the planned 500,000 requests per second, the request rate sets the number of machines. At the source's minimum, memory sets it. Default reads ask only one replica, so real load is well below this worst case.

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
namespace:  mode = STORE | CACHE, replicas (N), write_level (W),
            default_ttl, max_ttl?, quota, allowed callers
hint:       target_node, cell, created_at
```

- **Storage engine:** Each node uses an LSM tree. It appends a write to a log, keeps it in a sorted memory table, and later flushes sorted files. This suits a steady write load, and the background merge is a natural place to remove expired data.
- **Two modes:** A STORE namespace writes the log and the disk files described here. A CACHE namespace lives in memory only. It skips the log and relies on its replicas, so it loses data if all replicas of a key fail together.
- **Memory:** A large cache holds hot blocks. Bloom filters let a lookup skip files that cannot hold the key.
- **Durability:** In STORE mode, nodes group many writes into one disk flush. A replica acknowledges after the flush, so losing power in one zone does not lose an acknowledged write.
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
  |  (nodes gossip about who is alive)       |   |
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

The data plane favors availability. The control plane uses consensus, because two different ideas of who owns a key are dangerous. If the control plane is down, traffic continues with the cached ring, and only ownership changes stop. Gossip between the nodes decides who is alive right now. It never changes who owns a key.

### Write path

1. The library hashes the key, finds its three replicas, and sends the write to the one in its own zone.
2. That replica coordinates. It checks the quota and the ring epoch, writes locally, and sends the cell to the other two in parallel.
3. Each replica keeps the cell only if its version is higher than the stored one. Equal clock values are broken by client ID.
4. The coordinator replies OK after two replicas have the write on disk, or in memory for a CACHE namespace.
5. If the third replica is down, the coordinator stores a hint and delivers it later. A hint does not count toward the two.

A write that reaches only one replica returns `Timeout`. It may still become visible later, so the client must retry or read again.

### Read path

- **ONE (default):** The replica in the caller's zone answers. If it is slow, the library also asks a second replica.
- **QUORUM:** The coordinator reads two replicas and picks the higher version. It writes that version back to the older replica before it replies.
- **Order of checks:** Choose the winning version first, and then check whether it is expired or deleted. Reversing this order would return an older value when the newest one has expired.

## **Deep dives:**

### 1. CAP and what callers really get

CAP is about the time when the network is split. A replica that cannot reach the others must either refuse or answer with data that may be stale. The source expects the second choice by default, in the style of Dynamo. It names Spanner as the example of the first choice, which gives up availability for linearizable reads and writes.

| During a split | Side with two zones | Side with one zone |
|---|---|---|
| Read ONE | Works | Works, but can be stale |
| Read QUORUM | Works | Fails |
| Write with two replicas | Works | Fails |
| Write with one replica | Works | Works, and may later lose to a higher version |

**The quorum numbers:** N is the number of replicas, W is how many must confirm a write, and R is how many a read asks.

| Setting | Reads its own writes? | Strength | Weakness |
|---|---|---|---|
| N=3, W=2, R=2 | Yes, because 2 + 2 > 3 | Any one replica can be down or slow | Every read waits for two replicas |
| N=3, W=2, R=1 (default here) | Not promised, because 2 + 1 = 3 | The fastest read, and a write survives a zone loss | A read can hit the one replica that missed the write |
| N=3, W=1, R=1 | Not promised | Works with one live replica, so it leans fully toward availability | An acknowledged write can be lost with one node |

- **A cheaper way to read your own writes:** The client library remembers the version of its last write to a key. If a ONE read returns a lower version, the library asks the other replicas. This protects one client only, and it is often all that a user session needs.
- **Configurable replication:** N belongs to the namespace. W and R must not exceed N, and W + R > N is checked for a namespace that promises quorum reads. Raising N from 3 to 5 works like a node join. New replicas receive writes first, then copy old data, and only then count for reads.
- **Quorum overlap:** With N=3, W=2 and R=2, any read set shares a replica with any write set, because 2 + 2 > 3. A quorum read therefore sees the last completed write, or a cell with a higher version.
- **Limit of this promise:** This is still not linearizable. Versions come from clocks, so a later write from a slow clock can lose to an earlier one. I would say this before the interviewer does.
- **Outside a partition:** The choice is between latency and consistency. ONE is fast and can be stale, usually for a few milliseconds. It can be stale for longer when a replica has just returned.
- **Why no leader:** In a Raft group, losing a leader pauses that shard until an election ends, often for a few seconds. Here the coordinator needs any two replicas, so losing one node only costs a retry.

### 2. Consistent hashing

With `hash(key) mod N`, going from 15 to 16 nodes changes the owner of 15/16, or about 94%, of the keys. On a ring, a new node takes only its fair share, which is 1/16 or about 6%.

**The sketch to draw:** Use eight points on a ring from 0 to 99, and say that the real ring has 128 points per node. Letters are zones.

```text
position:  5    18   30   44   52   63   77   90   (then back to 5)
node:      A1   B1   A2   A1   C1   B2   C2   B1

hash(key) = 21, walk clockwise:
  30 -> A2  first replica (the "primary")
  44 -> A1  skipped, because zone A is already used
  52 -> C1  second replica
  63 -> B2  third replica
```

Interviewers often call the first node the primary. In this design it has no special role, because any of the three can coordinate. If A2 dies, the keys that used it move to A1 at 44, which is the next point of zone A.

- **Placement:** Hash each node to 128 points on the ring. Start at the hash of the key and walk clockwise until you find three nodes in three different zones.
- **Why virtual nodes:** They smooth the load. They also spread the work of a dead node over all of its peers in the zone.
- **Remaining imbalance:** I ran the ring code below with nodes `n0` to `n44`, assigned to the three zones in turn, and keys `key0` to `key19999`. Node load ranged from 0.84 to 1.20 times the average. Adding `n45` moved 6.3% of its zone's copies. Other node names give slightly different figures. More virtual nodes give a smoother load, at the cost of a larger ring and more ranges to repair.
- **Alternative:** Fixed partitions with an explicit table give better control over balance. I would switch if operators need to move single partitions by hand.

**Adding a node safely:**

1. The control plane publishes an epoch that lists the new node as pending for its ranges. It waits until every live storage node confirms this epoch, and then it closes the old one. A coordinator always uses its own ring to choose replicas.
2. New writes go to the old owners and to the pending node. A write needs its normal two old owners plus the pending node.
3. The new node copies existing ranges from several peers. It receives 1.1 TB / 16 = 69 GB, and at a limit of 100 MB/s this takes about 11 minutes.
4. The control plane publishes a second epoch that moves reads to the new owners. Writes keep the rule from step 2.
5. After all live nodes confirm, a final epoch sends writes only to the new owners. The old owner deletes its copy after everyone confirms this epoch too.

Reads and writes must not move in one step. Suppose that the owners change from A, B, C to B, C, D. A coordinator with the new ring could then write to C and D, while one with the old ring reads A and B and misses the write.

Replicas refuse a coordinator that uses a closed epoch, so an unreachable node must load the current ring before it can help again. Each range has one change at a time. These rules keep the read and write sets overlapping. If the pending node fails during the copy, the control plane cancels the join, because writes to those ranges need it.

### 3. TTL and deletes without old values coming back

This part separates this question from a plain key-value store.

**Three cleanup layers:** A read hides an expired value at once. A small background sweep then drops expired entries from memory. It visits a few hash buckets at a time and never scans all keys at once. A node with 67 million cells that visits 1/600 of its buckets each second finishes a round in 10 minutes. Compaction removes them from disk later. Correct results depend only on the first layer.

**The danger:** Version 1 has no TTL. Version 2 has a TTL of one minute, and replica C misses it. If A and B remove version 2 completely after a minute, C still has version 1. The next repair then copies version 1 back to everyone.

**The fix:** After expiry, drop the value but keep a small header of about 100 bytes. It acts as a tombstone. There are two safe ways to remove the header.

1. **Repair first:** Run a full repair of each range every day. Suppose that a repair started at time S on all three replicas and finished. Headers with versions older than S minus 4 hours can then go. Replicas also refuse any write or hint below that line, and hints live for only 3 hours. No older value can appear again.
2. **Maximum TTL:** A namespace can require a TTL of at most M on every write. Any older version then dies by itself, no later than M after the newer version was written. A header can go at version time + M plus a clock margin, with no repair needed. This is ideal for sessions.

**Cost of headers:** Assume an average of 25,000 writes per second, and that every write creates a key with a short TTL. With the first rule, a header can live for about 28 hours, plus the time that the repair takes. The first figure below is this peak.

- First rule: 25,000 x 100,800 s x 100 bytes = 252 GB for each copy, which is 23% on top of the live data.
- Second rule with M of 30 minutes: 25,000 x 1,800 s x 100 bytes = 4.5 GB.

This gap is a good reason to let each namespace declare a maximum TTL. Files in such a namespace can also be grouped by write time, so that a whole file is dropped at once.

**Many keys expiring together:** If a job loads a million keys with the same TTL, they all vanish in the same second. The database behind them then receives all the misses. Add random jitter of about 10% to the TTL in the client library, and allow only one refresh per key in each process.

### 4. Eviction when memory is full

The source asks for two policies in a fixed order. TTL removes dead keys, and LRU is the second policy, used only when memory is full.

- **Order:** The node first frees expired entries. Only when that is not enough does it evict the least recently used live key.
- **What is lost:** In STORE mode, eviction drops the copy in memory, and the next read takes it from disk. In CACHE mode, the key is gone, and the caller loads it again from its own database.
- **How a node tracks use:** An exact LRU list needs two pointers per key and a lock on every read. I split the memory into segments by hash, and each segment has its own list and lock. Sampling five random keys and evicting the oldest of them is a common cheaper choice.
- **Replicas evict on their own:** Reads at level ONE hit one replica, so each replica has its own idea of recent use. One replica can evict a key that another one still holds. A miss at ONE in CACHE mode therefore asks a second replica before it returns `NotFound`.
- **No old value may return:** Suppose that A evicts version 2 while C still holds version 1. An evicted cell keeps its small header with the version, as an expired cell does in deep dive 3. A quorum read then knows that version 1 is old. It asks the third replica for version 2, and it returns `NotFound` if nobody has it. The maximum TTL of the namespace decides when the header can go.
- **Alert:** Evictions of live keys mean that the cluster is too small or that one namespace uses too much. Each namespace has its own memory quota, so one caller cannot evict the keys of another.

### 5. Low read latency

- Keep the working set in memory, and read inside the caller's own zone.
- Send a second request to another replica when the first passes its p95 time. This adds at most about 5% more reads and hides a slow node. Turn it off when the cluster is overloaded.
- Limit compaction and repair bandwidth, because they compete with reads.
- Rank replicas by recent latency, so clients avoid a node before it is declared dead.

### 6. Membership, failure and repair

**Finding a failure:** Nodes use a gossip protocol in the style of SWIM. Each second, a node probes one random peer. If the peer does not answer, the node asks three others to probe it too, so one bad link does not condemn a healthy node. After that the peer is marked as suspected, and the news travels on the next probes. If nobody hears from it within 5 seconds, it counts as dead. These times are planning values.

**Stopping the flapping:** Every node carries a counter that only the node itself can raise. A suspected node that is alive raises its counter and says so. News with a higher counter wins, so an old rumor cannot mark the node as dead again. The ring has its own epoch counter, which only the control plane raises.

**The recovery flow to say aloud:**

1. A node dies. Requests to it time out, and coordinators use the other two replicas at once.
2. Gossip marks the node as dead, usually within about 10 seconds, and everybody stops sending to it.
3. Coordinators route around it. Each write still needs two confirmations, and the coordinator stores a hint for the dead node.
4. The node returns. The hints replay its missed writes. This step is called hinted handoff.
5. Repair compares the replicas and fixes what the hints missed.
6. If the node stays away for 10 minutes, the control plane gives its ranges to other nodes with a new ring epoch.

| Outage | What brings the replica back |
|---|---|
| A few minutes, up to 3 hours | Hints replay the missed writes |
| Longer than 3 hours | Anti-entropy repair compares ranges and copies differences |
| Longer than the header lifetime, or a lost disk | Wipe the node and copy its ranges again. It must not rejoin with old data. |
| Dead for 10 minutes | The control plane can replace it. Its peers in the zone then hold about 1/14, or 7%, more data. |

**Anti-entropy:** Each replica builds a Merkle tree for each range, which is a tree of hashes. Two replicas compare the roots and descend only where hashes differ. One range holds about 1.1 TB / (15 x 128) = 573 MB. A tree with 32,768 leaves covers about 17 KB per leaf, so a difference costs little to fix. Trees leave out headers that may already be removed, or replicas would keep copying them back and forth.

### 7. Hot keys

**The one-minute answer:** "First I find the key. Each node samples its requests and keeps a small count of its top keys. If the load is reads, I use three steps, from cheap to expensive. The client library caches the value for about a second. Each process sends only one request for a key at a time, and the other callers wait for that answer, which is called request coalescing. If that is not enough, I place extra copies of this key on more nodes. If the load is writes, more copies make it worse, so I batch the writes or split the key into several parts."

- **Client cache:** If 200 processes use the key and each refreshes it once per second, the store sees about 200 reads per second for it. Stale data for one second must be acceptable.
- **Extra copies:** First spread the ONE reads of this key over all three replicas, and not only over the one in the caller's zone. Beyond that, the control plane can list a hot key with a few more nodes that hold a read copy. Writes go to the normal replicas, which pass them on, and a short TTL limits how old an extra copy can be.
- **Many writes to one key:** All three replicas must store each write, so more nodes do not help. Batch in the client, or split a counter over several keys and add them on read.
- **Protection:** A node limits a key or a namespace that harms the others.

### 8. Two writes at the same time

| | Highest version wins (used here) | Vector clocks |
|---|---|---|
| Idea | One timestamp orders all writes | One counter per writer shows whether one write knew about the other |
| Concurrent writes | One is lost silently | Both are kept, and the caller merges them |
| Cost | Clocks must stay close | More metadata, and every caller needs a merge rule |
| Good for | Sessions, caches, whole records | Shopping carts, sets, anything that can be merged |

I use one version because TTL keys are usually replaced as a whole. I would offer mergeable values to a caller that cannot lose an update.

### 9. The coding version

The source says that this prompt is sometimes a 45 minute coding round: a store for one process with TTL and LRU, `get` and `set` in O(1), and a correct eviction order. It uses three structures:

- **A dictionary** finds the entry of a key.
- **A doubly linked list** keeps the entries in order of use. Moving an entry to the newest end and removing the oldest one both take O(1).
- **A heap of expiry times** finds the dead entries when the store is full, without a scan over all keys.

Save the first block as `kv.py`. The `Ring` class at the end belongs to the design round.

```python
import bisect, collections, hashlib, heapq, threading, time

class _Entry:
    __slots__ = ("key", "value", "expires", "seq", "older", "newer")

class LocalKV:
    """One process, one lock, at most `capacity` keys."""

    def __init__(self, capacity, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity, self._clock = capacity, clock
        self._lock = threading.Lock()
        self._data = {}          # key -> entry
        self._heap = []          # (expires, seq, key), may hold stale rows
        self._seq = 0
        # A circle around one dummy entry: end.newer is the least recently
        # used entry, and end.older is the most recently used one.
        self._end = end = _Entry()
        end.older = end.newer = end

    def get(self, key, default=None):
        with self._lock:
            entry = self._live(key)
            if entry is None:
                return default
            self._unlink(entry)
            self._link_newest(entry)
            return entry.value

    def set(self, key, value, ttl=None):
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive")
        with self._lock:
            now = self._clock()
            if key in self._data:
                self._remove(self._data[key])
            if len(self._data) >= self._capacity:
                self._drop_expired(now)              # first the dead keys
            if len(self._data) >= self._capacity:
                self._remove(self._end.newer)        # then the LRU key
            entry = _Entry()
            self._seq += 1
            entry.key, entry.value, entry.seq = key, value, self._seq
            entry.expires = None if ttl is None else now + ttl
            self._data[key] = entry
            self._link_newest(entry)
            if ttl is not None:
                heapq.heappush(self._heap, (entry.expires, entry.seq, key))
                if len(self._heap) > 2 * self._capacity:
                    self._heap = [(e.expires, e.seq, e.key)
                                  for e in self._data.values()
                                  if e.expires is not None]
                    heapq.heapify(self._heap)        # drop the stale rows

    def delete(self, key):
        """Return True when a live key was removed."""
        with self._lock:
            entry = self._live(key)
            if entry is not None:
                self._remove(entry)
            return entry is not None

    def __len__(self):
        """Count the stored keys, including expired ones not yet removed."""
        with self._lock:
            return len(self._data)

    def _live(self, key):
        entry = self._data.get(key)
        if entry is None or entry.expires is None or self._clock() < entry.expires:
            return entry
        self._remove(entry)
        return None

    def _drop_expired(self, now):
        while self._heap and self._heap[0][0] <= now:
            _, seq, key = heapq.heappop(self._heap)
            entry = self._data.get(key)
            if entry is not None and entry.seq == seq:   # skip stale rows
                self._remove(entry)

    def _remove(self, entry):
        self._unlink(entry)
        del self._data[entry.key]

    def _unlink(self, entry):
        entry.older.newer, entry.newer.older = entry.newer, entry.older

    def _link_newest(self, entry):
        entry.older, entry.newer = self._end.older, self._end
        self._end.older.newer = entry
        self._end.older = entry

def h64(text):
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")

class Ring:
    def __init__(self, zone_of, vnodes=128):      # zone_of: node -> zone
        self.zone_of = zone_of
        self.tokens = sorted((h64(f"{n}#{i}"), n)
                             for n in zone_of for i in range(vnodes))

    def replicas(self, key, n=3):
        """Walk clockwise, and give no zone more replicas than needed."""
        if not 1 <= n <= len(self.zone_of):
            raise ValueError("n must be between 1 and the number of nodes")
        zones = collections.Counter(self.zone_of.values())
        # The fewest replicas per zone that still give n in total.
        limit = next(c for c in range(1, n + 1)
                     if sum(min(c, size) for size in zones.values()) >= n)
        start = bisect.bisect_left(self.tokens, (h64(key), ""))
        chosen, used = [], collections.Counter()
        for step in range(len(self.tokens)):
            node = self.tokens[(start + step) % len(self.tokens)][1]
            zone = self.zone_of[node]
            if node not in chosen and used[zone] < limit:
                chosen.append(node)
                used[zone] += 1
                if len(chosen) == n:
                    break
        return chosen
```

**Cost:** `get` and `delete` take O(1) expected time. They look only at the expiry time of their own key, so they never touch the heap. `set` without a TTL also takes O(1) expected time, except for the removal of dead entries, which is charged to the `set` that created them. `set` with a TTL takes O(log c) amortized time for a capacity of c, because of the heap. I would say this aloud, because the prompt asks for O(1). To reach O(1) for every `set`, group the expiry times by whole second in a dictionary and drop one group at a time. This is the idea of a timing wheel, and its price is that memory is freed up to one second late.

**Why each part is there:**

- **The sequence number:** An overwritten or deleted key leaves an old row in the heap. The number shows that the row is stale, so it cannot remove the new value.
- **The rebuild:** Many overwrites with long TTLs would grow the heap without limit. The heap is rebuilt from the live entries when it holds more than twice the capacity, so its size stays O(c).
- **The order in `set`:** The old value of the same key leaves first, so an overwrite never evicts another key. Then the dead keys leave, and only then the LRU key.
- **The lock:** `get` changes the list, so readers need the lock too. For more throughput, split the keys by hash into several stores with their own locks. The eviction order is then correct only inside each part.
- **A shortcut:** `collections.OrderedDict` with `move_to_end` replaces the linked list in Python. Ask whether the interviewer wants the list written by hand.

**Tests:** Save this block as `test_kv.py` beside `kv.py`, and run `python3 -m unittest test_kv`.

```python
import random, threading, unittest
from kv import LocalKV

class FakeClock:
    def __init__(self):
        self.now = 0
    def __call__(self):
        return self.now

class LocalKVTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.kv = LocalKV(2, self.clock)

    def test_overwrite_replaces_value_and_ttl(self):
        self.kv.set("a", 1, ttl=5)
        self.kv.set("a", 2)
        self.clock.now = 99
        self.assertEqual(self.kv.get("a"), 2)

    def test_expiry_is_exact(self):
        self.kv.set("a", 1, ttl=5)
        self.clock.now = 4
        self.assertEqual(self.kv.get("a"), 1)
        self.clock.now = 5
        self.assertIsNone(self.kv.get("a"))
        self.assertFalse(self.kv.delete("a"))

    def test_get_protects_a_key_from_eviction(self):
        self.kv.set("a", 1)
        self.kv.set("b", 2)
        self.kv.get("a")
        self.kv.set("c", 3)
        self.assertEqual([self.kv.get(k) for k in "abc"], [1, None, 3])

    def test_an_expired_key_leaves_before_a_live_one(self):
        self.kv.set("a", 1)
        self.kv.set("b", 2, ttl=5)      # newer than "a", but soon expired
        self.clock.now = 5
        self.kv.set("c", 3)
        self.assertEqual([self.kv.get(k) for k in "abc"], [1, None, 3])

    def test_delete_then_set(self):
        self.kv.set("a", 1, ttl=5)
        self.assertTrue(self.kv.delete("a"))
        self.kv.set("a", 2, ttl=50)
        self.clock.now = 5              # the old heap row is due now
        self.kv.set("b", 3)
        self.kv.set("c", 4)
        self.assertEqual([self.kv.get(k) for k in "abc"], [None, 3, 4])

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            LocalKV(0)
        for ttl in (0, -1):
            with self.assertRaises(ValueError):
                self.kv.set("a", 1, ttl)

    def test_expiry_under_concurrent_reads(self):
        kv, clock, wrong = LocalKV(100, self.clock), self.clock, []
        start = threading.Barrier(5)

        def reader():
            start.wait()
            for _ in range(3000):
                before = clock.now
                value = kv.get("a")
                after = clock.now
                if (before >= 10 and value is not None) or (after < 10 and value != 1):
                    wrong.append((before, value, after))

        kv.set("a", 1, ttl=10)
        threads = [threading.Thread(target=reader) for _ in range(4)]
        for thread in threads:
            thread.start()
        start.wait()
        for now in range(1, 21):
            kv.set(f"other{now}", now, ttl=1)
            clock.now = now
        for thread in threads:
            thread.join()
        self.assertEqual(wrong, [])
        self.assertIsNone(kv.get("a"))

    def test_random_calls_against_a_simple_model(self):
        rng = random.Random(50)
        for _ in range(500):
            capacity, clock = rng.randint(1, 4), FakeClock()
            kv, model = LocalKV(capacity, clock), []   # [key, value, expires], oldest first
            for step in range(40):
                clock.now += rng.randint(0, 2)
                key, action = rng.choice("abcdef"), rng.random()
                live = [row for row in model if row[2] is None or row[2] > clock.now]
                row = next((r for r in live if r[0] == key), None)
                if action < 0.5:
                    ttl = rng.choice([None, 1, 2, 5])
                    kv.set(key, step, ttl)
                    model = [r for r in model if r[0] != key]
                    if len(model) >= capacity:
                        model = [r for r in model if r in live]
                    if len(model) >= capacity:
                        model.pop(0)
                    model.append([key, step, None if ttl is None else clock.now + ttl])
                elif action < 0.9:
                    self.assertEqual(kv.get(key), row and row[1])
                    model = [r for r in model if r[0] != key] + ([row] if row else [])
                else:
                    self.assertEqual(kv.delete(key), row is not None)
                    model = [r for r in model if r[0] != key]
                self.assertEqual(len(kv), len(model))

if __name__ == "__main__":
    unittest.main()
```

The reader threads note the clock before and after each `get`. A value is wrong if the key was already dead before the call, and a miss is wrong if the key was still alive after it. Any other result is allowed, because the clock moved during the call.

**Status:** Both blocks were copied out of this page and run with Python 3.14. All 8 tests passed.

## **Trade-offs:**

| Decision | Gain | Cost | When I would change it |
|---|---|---|---|
| Leaderless replicas | No election pause, and any zone can serve | Conflicts, repair work and weaker promises | Callers need conditional writes or strict order |
| Highest version wins | Simple, with one value for each key | One of two concurrent writes is lost silently | Callers can merge values, so version vectors or CRDTs fit |
| Read ONE by default | Lowest latency | Stale reads | Most callers need to read their own writes |
| Two replicas for a write | Survives one zone loss | One trip to another zone | A cache namespace can accept one replica |
| Consistent hash ring | Little data moves | Some imbalance, and no ordered scans | Scans become a main use, so range partitions fit |
| LSM tree in STORE mode | Fast writes and cheap expiry | Merges use disk and can raise tail latency | Data is a pure cache, so CACHE mode without a log is enough |
| LRU as the second eviction policy | Simple, and it keeps the keys in use | One large scan can push out useful keys | A few keys are used often but not recently, so counting uses (LFU) fits |
| Gossip for liveness, consensus for ownership | Fast detection, and one clear owner for each key | Two mechanisms to run | The cluster is small, so the control plane can check health alone |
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
| Memory is full | More misses in CACHE mode, and slower reads in STORE mode | Alert on evictions of live keys, check quotas, then add nodes |
| A node flaps between alive and dead | Extra hints and retries | The counter in the gossip stops old rumors. Drain the node if it continues. |
| Retry storm | Higher latency | Use retry budgets, backoff with jitter, and early rejection |

**Page on:** Success rate and p99 latency for each operation and namespace, ranges with fewer than two live replicas, and clock drift.

**Watch:** Hint queue age, time since the last full repair, header bytes against live bytes, compaction backlog, cache hit rate, expired keys per second, evictions of live keys per second, load per node and top keys. Also sample keys with QUORUM reads to measure how often ONE is stale.

**Backups:** Replication copies a bad delete everywhere, so it is not a backup. Take daily snapshots to an object store. Expiry times are absolute, so a restored key that should be dead stays dead. Reading 1.1 TB at a total of 500 MB/s takes about 37 minutes.

**Correctness tests:** Inject crashes, partitions and clock jumps. Check that deleted and expired keys never return, that replicas agree after repair, and that acknowledged writes survive one zone loss.

## **Follow-ups:**

**Reported topics:**

1. **Sketch the ring and the paths:** Use the drawing in deep dive 2. Show the walk, the skipped node and the three replicas. Then draw a write that waits for two replicas and a read that asks one or two.
2. **Justify the quorum:** W=2 and R=2 with N=3 let a client read its own writes, because every read set meets every write set. I default to R=1 because the source accepts eventual consistency and asks for fast reads. A client that needs its own writes asks for QUORUM or remembers its last version.
3. **Explain hot keys in one minute:** Use the spoken answer in deep dive 7.
4. **Walk through a node failure:** Use the six steps in deep dive 6: failure, detection by gossip, new routing, hinted handoff, repair, and replacement.

**Practice follow-ups:**

5. **What happens in a partition?** The side with two zones works normally. The side with one zone serves ONE reads and rejects default writes.
6. **How much data moves for a new node?** It takes its fair share, about 6% of its zone's copy when the zone goes from 15 to 16 nodes. Hashing modulo N would move about 94%.
7. **How do keys expire everywhere?** The expiry time is part of the cell. A small header stays until repair, or the namespace's maximum TTL, proves that no older value can return.
8. **What if two clients write at once?** All replicas keep the higher version. The other write is lost, so a caller who cannot accept this needs mergeable values or the Raft mode.
9. **How do you handle one slow replica?** Send a delayed second read, and prefer replicas with better recent latency.
10. **How does a node catch up?** Hints cover up to 3 hours, repair covers longer gaps, and a full copy covers a very long outage or a lost disk.
11. **What does LRU mean with three replicas?** Each replica evicts on its own. In STORE mode only memory is freed. In CACHE mode a miss asks a second replica, and the header of the evicted cell stops an older version from winning.
12. **What if one caller needs strong consistency?** Put that namespace on Raft groups. Raising R and W alone does not make conditional writes safe.
13. **How do you add a region?** Copy cells asynchronously, and keep the write quorum local. Versions decide conflicts. A region failure can lose the last seconds of writes, and header removal must wait for the other region too.

## **What a strong answer shows at each level:**

The source does not give a rubric. These levels are coaching guidance.

- **Mid-level:** The candidate defines the API, the TTL rule and the LRU rule, draws the ring with three replicas and explains quorums.
- **Senior:** The candidate picks a side of CAP from the caller's needs and says what each request type does in a partition. They size the system, and they explain tombstones, repair and hot keys without a prompt.
- **Staff:** The candidate names the limits of quorums and clocks. They link header removal to repair, plan safe ring changes, and offer a clear path to strong consistency. They also ask whether an existing store would do the job.

**Plan for 60 minutes:** Spend 8 minutes on questions and numbers, 7 on the API and the TTL rule, 15 on the ring and the read and write paths, and 20 on CAP, node recovery, and TTL or hot keys. Use 5 minutes for failures and monitoring, and keep 5 for questions.
