# s123: Distributed key-value store

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** a Principal position, exact level unknown to the candidate | **Round:** virtual onsite, third of four rounds over two days, behavioral and design together | **Difficulty:** untagged | **Reported month:** Jun 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Jun 2026). The candidate named only three topics: sharding, rebalancing and failure modes. The source adds the wider topic list below. Everything that this bank added is marked.

## Problem

Design a key-value store that spreads its data over many machines. It supports three operations:

- `get(key)` returns the value stored under the key.
- `put(key, value)` creates the value or replaces it.
- `delete(key)` removes the key.

The interviewer steers the discussion toward three topics:

1. **Sharding:** How are keys divided among machines, and how does a request find the right one?
2. **Rebalancing:** What data moves when a machine joins or leaves, and how do requests keep working during the move?
3. **Failure modes:** What happens when a machine dies, a disk fails or the network splits?

The written-up version in the source also expects these areas:

- The API and the data model.
- Replication, for availability and fault tolerance.
- The consistency model that callers can rely on.
- Faster read and write paths, and how data is made persistent.
- Monitoring and capacity planning.

## Examples

The source shows no example. The table below was written for this bank. It uses the versioned API from the Assumptions list, and the version numbers are made up.

| Step | Call | Result |
|---|---|---|
| 1 | `get("user:7")` | `NotFound` |
| 2 | `put("user:7", "blue")` | `OK, version 101` |
| 3 | `get("user:7")` | `"blue", version 101` |
| 4 | Two clients call `put(..., expected_version=101)` with `"red"` and `"green"` | One gets `OK, version 102`. The other gets `VersionMismatch`. |
| 5 | `delete("user:7")` | `OK, version 103` |
| 6 | `get("user:7")` | `NotFound` |

## Constraints

- The report gives no data size, request rate, latency target or consistency rule.
- The source's reference design assumes horizontal scaling, high availability, low latency, durable writes and consistency that can be configured.
- The round also holds behavioral questions, so the design gets less than the full hour.

## Variants

The source reports no variant of this question.

**Related entries, added by this bank:** LinkedIn l064 asks for the same store inside a small company, and it stresses the choice of routing style.

## Follow-ups

The source lists no separate follow-ups. This bank added the likely probes below, based on the three reported topics.

1. How do you choose between consistent hashing and range partitioning?
2. How much data moves when nodes join, and how long does it take?
3. How do you serve reads and writes for a shard while it moves?
4. What happens to requests when a node dies, and how is the lost copy rebuilt?
5. What happens on each side of a network partition?
6. How do you handle a failed disk or silent corruption?
7. Would you pick a leader for each shard, or quorums with `R + W > N`?
8. How do you handle one very hot key?
9. How would you support callers that accept stale reads?

## Assumptions

The report left every number open. The values below are choices made for this bank, and none of them came from the interviewer.

| Open point | Choice |
|---|---|
| Build or buy | Mention an existing managed store first. Then assume that the task is to build one. |
| Region | One region with three availability zones. |
| Data size | 5 billion keys with 2 KB values, so 10 TB of logical data. It grows to 30 TB in two years. |
| Value limit | 1 MB. Larger objects go to an object store, and the value holds a pointer. |
| Peak traffic | 500,000 operations per second, with 80% reads. |
| Latency | p99 of 10 ms for reads and 20 ms for writes, measured inside the region. |
| Availability | 99.99% per month, which allows about 4.3 minutes of downtime. |
| Consistency | Linearizable for each key by default. A caller may choose stale reads. |
| Durability | An acknowledged write survives the loss of any one node or zone. |
| Concurrent writes | The shard leader puts them in one order. An optional expected version prevents lost updates. |
| Failover | Service for the affected shards returns within about 5 seconds. |
| Disaster recovery | RPO of 5 minutes and RTO of 4 hours, restored from backup. |
| TTL | Supported as an optional field, because the source lists it as value metadata. Expiry is approximate. |
| Scans and transactions | Not in the first version. |
