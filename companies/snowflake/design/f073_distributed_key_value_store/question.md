# f073: Distributed key-value store

**Metadata:** kind system-design | topic ML system design | roles not shown | level not shown | round not shown (the guide places system design in the onsite) | reported month May 2026 (date of the guide) | mentions 3 | difficulty not shown | source: a reported Snowflake interview (May 2026)

**Record status:** The source shows only a title, a count and a few keywords. Text that was added for practice is marked as such below.

## Problem

Design a key-value store that runs on many machines. Clients store a value under a key, read it back and delete it. Some values are large, so they must live on disk.

The reported discussion covers four areas:

1. **Requirements:** List the non-functional requirements before you draw anything. Give each one a target that can be measured.
2. **Consistency and availability:** Compare the two, choose one for this store, and say what callers see during a network partition.
3. **Large values on disk:** Explain how a large value is written, found, read and removed.
4. **Lock contention:** Explain what happens when many callers use the same key while a slow disk write is running. Write pseudocode that takes and releases the lock. A diagram alone is not enough.

The guide also says that design interviewers at this company ask in depth about replica and sharding policy, and that a memorized template does not pass.

## Examples

The source shows no example. This table was written for practice. It assumes the API in the Assumptions list, and the version numbers are made up.

| Step | Call | Result |
|---|---|---|
| 1 | `Get("report:7")` | `NotFound` |
| 2 | `Put("report:7", <40 MB file A>)` | `OK, version 101` |
| 3 | `Get("report:7", range=0-9)` | the first 10 bytes of A, version 101 |
| 4 | A slow reader starts to stream version 101 | bytes of A begin to arrive |
| 5 | Two clients call `Put(..., expected_version=101)` with files B and C | One gets `OK, version 102`. The other gets `VersionMismatch(102)`. |
| 6 | The reader from step 4 finishes | It received all of A, with no bytes from B or C. |
| 7 | `Delete("report:7")` | `OK, version 103` |
| 8 | `Get("report:7")` | `NotFound` |

## Constraints

- The store must run on many machines.
- Large values are stored on disk.
- The source gives no API, data size, request rate, latency target or consistency target. Ask for them, and state your own numbers if the interviewer leaves them open.
- Expect to write lock pseudocode.

## Variants

The source shows no variant of this design question. One related question in this bank covers the same ground from the coding side:

- **f006 (nested_transaction_store), senior variant:** The store has transactions, and its values are large blobs on disk. The talk covers a lock for each key around the disk write, read amplification, a disk write that fails in the middle of a commit, and recovery with a write-ahead log.

The guide counts 3 mentions of this design question and 3 of the coding version. It also says that the coding version often turns into a talk about sharding and replicas.

## Follow-ups

The source shows no follow-ups for this question. These practice follow-ups come from its keywords, from the guide and from f006:

1. Which non-functional requirements conflict with each other, and which one wins?
2. What happens to reads and writes when the network splits? When would you choose the other side?
3. Why not keep a 40 MB value inside the LSM tree?
4. Write the code that takes and releases a lock for one key. What if the holder throws an error, times out or crashes?
5. How do you avoid holding the lock during the disk write?
6. What if the disk write fails in the middle of a commit?
7. What is the read amplification of your design, and how do you lower it?
8. How do you choose the shard key, the shard count and the replica placement?
9. How do you handle one very hot key?
10. A client must hold a lock across several calls. How do you stop a client that paused and lost its lock?
11. How would you add transactions across keys?

## Assumptions

None of these values came from the interviewer.

| Open point | Choice |
|---|---|
| Operations | `Get`, `Put` and `Delete` for one key, with an optional byte range and an optional expected version |
| Region | One region with three availability zones |
| Data size | 100 million keys with an average value of 100 KB, so 10 TB for one copy |
| Value limit | 64 MB. A larger object goes to an object store, and the value holds a pointer. |
| What counts as large | More than 4 KB. Smaller values stay next to their key. |
| Peak traffic | 20,000 operations per second, with 90% reads |
| Latency | For a 100 KB value inside the region, p99 of 20 ms for reads and 40 ms for writes |
| Large transfers | At least 100 MB/s for one stream, so 64 MB takes about 0.64 seconds |
| Availability | 99.95%, which allows about 22 minutes of downtime in 30 days |
| Consistency | Linearizable for each key. A caller can ask for a stale read. |
| Partition choice | Consistency wins. The side without a majority refuses writes and fresh reads. |
| Durability | An acknowledged write survives the loss of any one node or zone |
| Concurrent writes | The store puts them in one order. An expected version prevents a lost update. |
| Disaster recovery | RPO of 5 minutes and RTO of 4 hours, restored from backup |
| Scans, TTL and transactions across keys | Not in the first version |
| Language for pseudocode | Python style, because the source names no language |
