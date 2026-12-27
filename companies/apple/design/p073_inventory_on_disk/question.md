# p073: Inventory service on spinning disks with little RAM

**Kind:** system-design | **Topic:** ML system design | **Roles:** Senior ASE, Core Services | **Level:** senior | **Round:** interview 4 of 4, after three behavioral questions, in a report labeled as a technical phone screen | **Difficulty:** untagged | **Frequency:** untagged | **Reported:** May 2026 (the interviews took place between Oct and Dec 2025) | **Mentions:** 1

**Source:** a reported Apple interview (May 2026). The candidate's own account gives the prompt in one sentence. The six areas below come from an expanded summary of the same question, so the interviewer may not have asked for each one.

## Problem

You have one machine that must serve inventory requests while users wait. The machine has spinning hard disks and a very small amount of RAM. It has no SSD.

Design a service that can look up stock and change stock on this machine. Nobody expects code. The interviewer wants a design that a team could really build, and wants to hear why you chose each part.

A full answer should cover six areas:

1. **Layout:** Decide how the records and their index sit on disk.
2. **Reads:** Explain how a lookup finds its record with as few disk seeks as possible.
3. **Writes:** Explain how an update becomes durable, and how the service recovers after a crash.
4. **Memory:** Decide what earns a place in the small RAM.
5. **Correctness:** Explain what happens when requests touch the same item at the same time.
6. **Upkeep:** Explain how the system stays healthy as the data grows and ages.

## Examples

The report shows no examples. This short sequence was written for this bank, so that you can test a design against it.

| Step | Request | Expected result |
|---|---|---|
| 1 | Stock for item A at store 7 is 5 on hand and 0 reserved. | 5 are available. |
| 2 | Two requests arrive together, and each asks to reserve 3. | One succeeds. The other is refused, because only 2 remain. |
| 3 | The winner's reply is lost, and that client sends the same request again. | The client gets the original success, and stock does not change again. |
| 4 | The machine loses power and restarts. | 5 are on hand, 3 are reserved and 2 are available. |

## Constraints

| Item | What the report says |
|---|---|
| Machines | One |
| Storage | Spinning disks only, with no SSD |
| RAM | Very limited, with no size given |
| Number and type of disks | Not given |
| Number and size of records | Not given |
| Read and update rates | Not given |
| Latency target | Not given |
| Consistency and durability needs | Not given |
| Code | Not needed |

## Variants

The report shows no variants.

## Follow-ups

The expanded summary names these options and topics inside the six areas:

1. Compare a B+ tree, an LSM tree and segmented files for the layout and index.
2. Limit random IO on the read path. Discuss how a record is located, and what an in-memory index or Bloom filters add.
3. Make writes durable. Discuss batching, sequential writes, and crash recovery from a write-ahead log.
4. Choose between index pages, hot keys and metadata for the limited cache.
5. Explain concurrency control and the consistency that callers see.
6. Plan for growth through compaction, reindexing and archiving.

These extra practice follow-ups were written for this bank, and answer.md answers each one:

7. What happens right after a restart, when the cache is empty?
8. One item suddenly gets 1,000 updates per second. What breaks?
9. RAM drops to 256 MB. What do you give up first?
10. One data disk fails. Can the service still carry its peak load?
11. When would you pick the B+ tree after all?
12. How would you grow beyond one machine?

## Assumptions

Each choice below settles a point that the report leaves open. The numbers are practice values and do not describe an Apple system.

1. **Disks:** There are four 4 TB disks at 7,200 RPM. Each does about 80 random reads per second and 150 MB/s of sequential transfer.
2. **RAM:** The service may use 1 GB in total.
3. **Data:** There are 100 million rows, one per item and location. A row takes 200 bytes, so live data is 20 GB.
4. **Load:** The peak is 240 lookups and 160 updates per second. The daily average is 40% of the peak.
5. **Popularity:** Requests are skewed toward popular items and roughly follow a Zipf curve with exponent 1.
6. **Updates:** Most updates are conditional. A reservation succeeds only if enough stock is available.
7. **Correctness:** Stock is never oversold. An acknowledged update survives a crash or the loss of one disk.
8. **Latency:** A lookup should finish within 250 ms at p99, and an update within 300 ms.
9. **Queries:** Callers look up one item at one location, or one item at all its locations. Text search and reports are out of scope.
10. **Retries:** A client can safely retry a request for seven days.
11. **Availability:** One machine means that a machine failure is an outage. A standby is a follow-up.
