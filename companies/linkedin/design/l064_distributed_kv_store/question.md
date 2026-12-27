# l064: Internal distributed key-value store for a small company

**Metadata:** kind system-design | topic ML system design | roles SWE, infrastructure | level Senior | round virtual onsite, system design | reported Oct 2026 | mentions 1 | source: a reported LinkedIn interview (Oct 2026)

## Problem

A small company wants one key-value store that its internal services can share. Design it as a distributed system.

Callers need at least three operations:

- `Get(key)` returns the stored value.
- `Put(key, value)` creates or replaces the value.
- `Delete(key)` removes the key.

Stored data must be persistent. The service must handle the loss of a node, and it must have a clear way to grow later.

The interviewer gives no numbers and no consistency rule. Your first job is to ask questions and then say which assumptions you are designing for.

Your answer should cover these areas:

1. Weigh three routing styles against each other. They are a central coordinator on the request path, decentralized routing, and a control plane that is separate from the data plane. Pick one, and tie the choice to the size of the company and the cost of running it.
2. Specify the API, the data model and the partitioning scheme. Explain how a client finds the nodes that own a key.
3. Decide where replicas live, how reads and writes flow, and what consistency callers get. Include two clients that write the same key at once.
4. Explain how failures are noticed, how a new leader takes over, what happens in a network partition, and how a replica catches up.
5. Explain how data moves when nodes join or leave, and how requests are served during the move.
6. Discuss hot keys, uneven traffic, single points of failure and bottlenecks.
7. Plan for monitoring, backup, restore and growth in small steps. State the main trade-offs.

## Examples

The source shows no example. The table below is an illustration written for this bank. It assumes the versioned API from the Assumptions list, and the version numbers are made up.

| Step | Call | Result |
|---|---|---|
| 1 | `Get("svc-a/user:7")` | `NotFound` |
| 2 | `Put("svc-a/user:7", "blue")` | `OK, version 101` |
| 3 | `Get("svc-a/user:7")` | `"blue", version 101` |
| 4 | Two clients call `Put(..., expected_version=101)` with `"red"` and `"green"` | One gets `OK, version 102`. The other gets `VersionMismatch`. |
| 5 | `Delete("svc-a/user:7")` | `OK, version 103` |
| 6 | `Get("svc-a/user:7")` | `NotFound` |

## Constraints

- No target was given for data size, throughput, latency or consistency.
- The users are internal services of a small company, so operating cost matters.
- Persistence, tolerance of node failure and room to grow are required.
- Operations that span several keys do not need transactions.
- You do not need to write a full implementation.
- If you add a feature beyond the three operations, you must explain what it costs.

## Variants

The source reports no variant. The trends report lists the same question with only three keywords: KV store, replication and partitioning.

The related bank entry l059 (single_machine_kv_store) covers the storage engine on one machine.

## Follow-ups

The candidate listed these topics as the places where the discussion should go deeper:

1. How does the store cope with a hot key or with skewed traffic?
2. How do you keep data movement small when nodes are added or removed?
3. How do you detect a failed node, send its requests elsewhere and restore full service?
4. Where do replicas go, and how does a lost replica recover?
5. What do reads and writes promise, and what happens to concurrent writes?
6. How are live reads and writes handled while data is moving?
7. How do you avoid single points of failure and keep serving when some nodes are down?

## Assumptions

The report left every number open. The values below are choices made for this bank, and none of them came from the interviewer.

| Open point | Choice |
|---|---|
| Build or buy | Mention an existing or managed store first. Then assume that the company has decided to build. |
| Region | One region with three availability zones. |
| Data size | 250 million keys with 2 KB values, so 500 GB of logical data. It grows to 2 TB in two years. |
| Value limit | 1 MB. Larger objects go to an object store, and the value holds a pointer. |
| Peak traffic | 20,000 operations per second, with 90% reads. |
| Latency | p99 of 10 ms for reads and 20 ms for writes, measured inside the region. |
| Availability | 99.95% per month, which allows about 22 minutes of downtime. |
| Consistency | Linearizable for each key. Weaker reads are an explicit option. |
| Durability | An acknowledged write survives the loss of any one node or zone. |
| Concurrent writes | The shard leader puts them in one order. An optional expected version prevents lost updates. |
| Failover | A node failure loses no acknowledged write, and service returns within about 5 seconds. |
| Disaster recovery | RPO of 5 minutes and RTO of 2 hours, restored from backup. |
| Scans and TTL | Not in the first version. |
| Transactions | None across keys. |
| Trust | Callers are internal, but they still need authentication and a quota for each namespace. |
