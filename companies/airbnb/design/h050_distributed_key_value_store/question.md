# h050: Design a distributed key-value store

**Metadata:** kind system-design | topic ML system design | roles SWE, MLE | level untagged | round onsite system design, phone screen or onsite coding, 60 minutes for the design round and 45 minutes for the coding version | reported May 2026 (last asked 8 May 2026), also Apr 2026, Jan 2026 and Nov 2025 | mentions 4 | difficulty medium | frequency medium | source: a reported Airbnb interview (May 2026)

**Source note:** The operations, the limits marked "source" below, the coding version and the first four follow-ups come from the source. The example, the other numbers and the other follow-ups were written for this bank.

## Problem

Design a key-value store that runs on many machines and grows when you add more of them. Clients need three operations:

- `get(key)` returns the current value, or says that there is none.
- `set(key, value)` creates or replaces the value. The caller can choose a time to live (TTL), and the key disappears after that time.
- `delete(key)` removes the key.

Expired keys leave the store first. When memory is full and no expired key is left, the store evicts the least recently used (LRU) key.

**What the source requires:**

- The number of replicas per key (the replication factor) is configurable.
- A `get` has a p99 latency under about 10 ms.
- One cluster serves at least 100,000 requests per second and holds at least 1 TB of data.
- The store survives the loss of one node and the loss of one availability zone.
- Eventual consistency is acceptable. Ask whether a client must be able to read its own writes.

The design round puts weight on the CAP trade-off and on how keys are placed on nodes. Be ready to say what the store does during a network partition and why.

## Examples

The source shows no example. This table was written for practice, and it assumes the rules in the Assumptions list.

| Time | Call | Result |
|---|---|---|
| 0 s | `get("session:7")` | not found |
| 1 s | `set("session:7", "blue", ttl=10)` | OK |
| 5 s | `get("session:7")` | `"blue"` |
| 6 s | `set("session:7", "green", ttl=20)` | OK, and the key now expires at 26 s |
| 12 s | `get("session:7")` | `"green"`, because the second call replaced the first TTL |
| 26 s | `get("session:7")` | not found |
| 27 s | `delete("session:7")` | OK, although the key is already gone |

## Constraints

- The store must scale horizontally, and the TTL must be configurable.
- The limits in the Problem section are the source's minimum. The Assumptions table plans for more, and it marks which values are ours.

## Variants

1. **Coding version (reported, 45 minutes):** Write a key-value store for one process, with `set(key, value, ttl)`, `get(key)` and `delete(key)`, where the TTL is optional. It holds a limited number of keys. An expired key is never returned. When the store is full, expired keys leave first, and then the least recently used key leaves. The source expects `get` and `set` in O(1) and a correct eviction order. Write at least 5 tests, and let one of them check expiry while other threads read. The code and the tests are in `answer.md`.
2. **Full design round (reported, 60 minutes):** Design the distributed system, with emphasis on CAP, consistent hashing and replication.

The introduction of the source listing names a key-value store among the questions that are worth practicing for this company. The chat design page places it in one family with the booking and notification designs.

The trend report says that this question fell from 4 mentions to 0 in its latest window (8 May to 4 Nov 2026). Keep it prepared, but give the booking, chat and job scheduler designs more time.

## Follow-ups

**Reported topics:** The source asks candidates to prepare these four.

1. Sketch the ring on paper in under 5 minutes. Show how one key maps to its first node and its other two replicas, and draw the read and write paths.
2. Justify your quorum numbers. When can a client read its own writes, and when is plain eventual consistency enough?
3. Explain in one minute how you handle a key that receives far more requests than the others.
4. Walk through the recovery of a failed node, from its detection to the last repair.

**Practice follow-ups written for this bank:**

5. What happens to reads and writes when the network splits?
6. Why use consistent hashing, and how much data moves when a node joins?
7. How does a key expire on every replica, and how do you stop an old value from coming back?
8. What happens when two clients set the same key at the same time?
9. How do you keep p99 read latency low when one replica is slow?
10. How does a node catch up after ten minutes, one day or a lost disk?
11. What does LRU eviction mean when a key has three replicas?
12. How would the design change if one caller needs strong consistency?
13. How would you add a second region?

## Assumptions

Values marked "source" are requirements. All other values are choices made for this bank.

| Open point | Choice |
|---|---|
| Region | One region with three availability zones. The source requires that the loss of one zone is survived. |
| Replicas | 3 for each key by default. Each namespace can set another number (source: configurable). |
| Live data | 1 billion keys, with 1 KB values and 100 bytes of key and header, or 1.1 TB (source: at least 1 TB) |
| Value limit | 1 MB. A larger object goes to an object store, and the value holds a pointer. |
| Peak traffic | 500,000 operations per second, with 90% reads (source: at least 100,000) |
| Latency | p99 under 10 ms for a default `get` (source) and 15 ms for a write, inside the region |
| Availability | 99.99%, which allows about 4.3 minutes of downtime in 30 days |
| Default consistency | Eventual (source: acceptable). A caller can ask for quorum reads on each request. |
| CAP choice | Stay available where possible. Each namespace sets how many replicas a write needs. |
| Concurrent writes | The highest version wins. Conditional writes are not in the first version. |
| Durability | A write acknowledged at the default level survives the loss of one node or one zone |
| TTL rule | Optional for each key, from 1 second to 90 days, with a default for each namespace |
| TTL on overwrite | Each `set` replaces the old TTL. Reading a key does not extend it. |
| TTL precision | No replica returns a value past its expiry by that replica's clock. Clocks may differ by a small, monitored amount. |
| Delete of a missing key | It succeeds, so a retry is safe |
| Scans and transactions | Not supported |
| Store or cache | Each namespace picks a mode. A store namespace also keeps its data on disk, and LRU eviction frees only memory there. A cache namespace lives in memory only, and LRU eviction removes the key (source: LRU when memory is full). |
