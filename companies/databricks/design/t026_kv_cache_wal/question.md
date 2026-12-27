# t026: Low-latency in-memory key-value cache with a write-ahead log

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Difficulty:** medium | **Frequency:** Medium | **Reported:** Jul 2026 (last reported) | **Mentions:** 4 in the listing, and the May to Oct 2026 guide counts 2 of them

**Source:** a reported Databricks interview (Jul 2026). The short prompt is the reported question. The longer brief and its numbers come from a sample walkthrough on the same page, which says to settle durability and the source of truth first.

## Problem

A web service needs a key-value cache that lives in the memory of one host. The interview has three steps:

1. Design the cache on a single machine.
2. Make it persistent with a write-ahead log (WAL). A WAL is a file that records each change before the change takes effect.
3. Explain how it scales, both by sharding and by reducing lock contention.

The longer brief describes the same cache at a larger size. Applications call it in place of a slower store behind it, and it runs on many machines. An ordinary cache may forget anything at any time. This one may not forget a recent write that it has already acknowledged, even when a node restarts.

The system must do the following:

- **Read:** Return the value for a key with very low latency.
- **Write:** Insert or replace a value, with an optional time to live (TTL).
- **Delete:** Remove a key on request.
- **Recover:** Rebuild acknowledged writes from the WAL after a process crash or a node restart.
- **Partition:** Spread keys over shards so that capacity grows with machines.
- **Replicate:** Keep a shard available when one node fails.
- **Evict:** Drop cold items when memory runs short.

The brief also says that another system owns the data in the long term. The cache must still keep acknowledged writes through process and machine failures inside one region.

## Examples

The source gives sizing data and no request examples.

**Sizing inputs (source):**

| Input | Value |
|---|---|
| Hot keys | 10 million |
| Average key | 32 B |
| Average value | 1 KB |
| Metadata per item | about 150 B |
| Replication factor | 3 |
| One node, reads | 50k per second |
| One node, writes | 10k per second |
| One node, hot set | 4 to 8 GB |
| Shards to start with | about 10 for write load, so 16 to 24 with headroom |

**Behavior examples (written for this bank):**

| Step | Call or event | Expected result |
|---|---|---|
| 1 | `PUT a = "x"`, no TTL | Success, version 101 |
| 2 | `PUT b = "y"`, TTL 1,000 ms | Success, version 102 |
| 3 | `DELETE a` | Success, committed at log position 103 |
| 4 | The process crashes and restarts 2 seconds later | The log is replayed |
| 5 | `GET a` | Miss, because the delete was acknowledged |
| 6 | `GET b` | Miss, because the TTL kept running during the outage |

## Constraints

The source states these targets for the larger version.

| Item | Target |
|---|---|
| Peak reads | 500k requests per second |
| Peak writes and deletes | 100k requests per second |
| Read latency | p99 under 5 ms |
| Write latency | p99 under 15 ms |
| Availability | 99.95% inside one region |
| Durability | One node failure loses no acknowledged write, and surviving a replica failure as well is preferred |
| Consistency | Writes to one key are strongly consistent on the primary path. A replica read may be slightly stale unless the caller asks for a strong read |
| Recovery | A restarted shard is back in minutes |

**Time plan in the sample answer:** It gives about 5 minutes each to requirements, data model and API. The high-level design takes 15 to 25 minutes, and scaling with trade-offs takes 15 to 20.

## Variants

1. **Single host:** The short prompt asks for one machine with a WAL, followed by a discussion of scale. The page's own sample answer goes straight to a cluster, and a reader's comment points out this mismatch.
2. **Replicated cluster:** The longer brief asks for shards, replicas and failover.
3. **Write-through:** The write reaches both the backing store and the cache before the acknowledgment. It is easy to reason about, and each write waits for the slower store.
4. **Write-behind:** The cache commits and acknowledges first, then writes to the backing store later. It has the lowest write latency. The risk is highest because the cache tier holds the only copy for a while.
5. **Cache-aside with durable cache state:** The application writes the database first and then updates the cache. The WAL mainly gives a warm restart with fewer cold misses.

## Follow-ups

1. How do you meet the write latency target?
2. How do you stop one hot key from overloading its shard?
3. What is the snapshot strategy?
4. What are the consistency trade-offs?
5. How do you manage memory and eviction?
6. How would you extend the design to several regions?
7. What happens in each failure case? The cases are a crash after the log append but before the memory update, a crash after the local fsync but before the quorum, a slow follower during log compaction, a partial record at the end of the log, and a client that retries after a timeout.
8. How do you scale by sharding, and how do you reduce lock contention?
9. If a quorum of replicas holds every write, do you still need a WAL? This comes from the reader's comment, which claims that you do not.

## Assumptions

Each choice settles a point that the source leaves open. State them aloud before drawing anything.

1. **Order of the interview:** I design one host first, add the WAL second, and add shards and replicas third. This follows the short prompt and still reaches the full brief.
2. **Source of truth:** The backing store owns old data. The cache is the authority for a recent write until that write reaches the backing store.
3. **Backing-store mode:** The default is write-behind. All writes to these keys go through the cache. Follow-up 4 covers the other two modes.
4. **Meaning of an acknowledgment:** On one host, the record is on that host's disk. In the cluster, the record is on the disks of at least two of three replicas.
5. **Failures covered:** One host survives a process crash and a power loss, but it does not survive the loss of its disk. The cluster survives the loss of any one node or one zone.
6. **Numbers:** The sizing inputs are practice values from the sample answer. The interviewer did not state them, so confirm them.
7. **Operations:** Keys and values are opaque bytes. There are no range scans and no transactions over several keys.
8. **Size limits:** A key is at most 1 KB and a value is at most 1 MB.
9. **TTL:** The server turns a TTL into an absolute expiry time once, at write time. A TTL keeps running during an outage.
10. **Retries:** A client stops retrying after 30 seconds. The server remembers request IDs for 60 seconds.
11. **Region:** One region with three zones, unless the interviewer asks for more.
