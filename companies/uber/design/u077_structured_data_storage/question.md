# u077: Distributed file system for structured data

**Kind:** system-design | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, infrastructure backend | **Level:** L5a | **Round:** virtual onsite, system design | **Difficulty:** untagged | **Reported month:** Sep 2026 | **Mentions:** 1 (May to Oct 2026)

**Source:** a reported Uber interview (Sep 2026). The candidate reported only a one-line prompt and a list of topics. The detailed requirements and the six main follow-ups come from the write-up on the same page.

## Problem

Design a file system that holds very large structured datasets across many machines, in the style of HDFS (the Hadoop Distributed File System). The main users are batch jobs that read and write whole files from start to end.

The system must do the following:

1. It stores structured data files whose sizes run from terabytes to petabytes.
2. It cuts each file into blocks and spreads the blocks over many storage nodes. The block size is either fixed or configurable.
3. It handles large sequential writes and reads, and it gives batch jobs high total read throughput.
4. It keeps several replicas of each block, and it restores missing replicas without human help after a node fails.
5. It has a metadata layer that knows the directories, the files, where each block lives and the state of each replica.
6. It works with a job queue and scheduler, so that computation runs close to the data it needs.
7. It caches data at several levels, balances load, detects failures and grows when new machines are added.

Start with a simple architecture. Then be ready to write out each process step by step. The candidate said that the interviewer moved quickly from the overview to details and trade-offs. The topics were caching at each level, job queue management, node failures and load balancing.

## Examples

The source gives no example. These cases were written for this bank, and they use 128 MB blocks and three replicas.

| Case | Input | Expected behavior |
|---|---|---|
| Split | A client writes a 300 MB file. | The file has three blocks of 128 MB, 128 MB and 44 MB. The cluster stores 900 MB. |
| Commit | A writer has sent two of the three blocks and has not closed the file. | A reader of that path sees no file. After a successful close, it sees all 300 MB. |
| Node loss | A node that holds one replica of block 2 stops responding. | Readers use another replica at once. The system later makes a new third replica on a healthy node. |
| Damaged replica | A reader finds a checksum mismatch. | It reads another replica and reports the bad one. The system copies a good replica and then deletes the bad one. |
| Locality | A task needs block 1, and a node that holds block 1 has a free slot. | The scheduler runs the task on that node, so the block does not cross the network. |

## Constraints

- The source gives only the size range, terabytes to petabytes. It gives no node count, throughput, latency or durability target.
- Large sequential access is the target workload.
- Data must survive node failures, network partitions and damaged replicas.
- The working numbers for this bank are in the Assumptions list.

## Variants

- **Trend guide title:** The guide lists the question as distributed file storage for structured data, with the keywords storage and distributed systems.
- **Short prompt:** The candidate was asked only for a file system for large structured data, like Hadoop. You must supply the requirements yourself.
- **Full prompt:** The write-up lists the seven requirements above and the first six follow-ups below.
- **Block size:** Blocks are either one fixed size or configurable for each file.

## Follow-ups

These six come from the source:

1. How do you design the metadata service, scale it and keep it highly available?
2. What happens from the start of an upload, through block replication, to the commit of the file?
3. How does a reader find the replicas, choose a node and use the caches?
4. How do you detect and repair node failures, network partitions and damaged replicas without losing data?
5. Where do you give up consistency or availability, and how do you balance fast writes and high read rates against the price of storage?
6. How do you run jobs near their data without creating hot nodes or heavy traffic between racks?

The next one comes from the candidate's topic list:

7. How do you manage the job queue itself, including priority, retries and slow tasks?

The source's suggested answer also asks for these:

8. How large is the metadata, and how do you back it up and restore it?
9. What do you monitor?

These practice follow-ups resolve gaps that the source leaves open:

10. What changes when users store billions of small files?
11. How do you support appends?
12. How does the system know that the data is structured, and what does that change?
13. How likely is data loss with three replicas, and what lowers the risk most?

## Assumptions

1. **Scale:** The cluster holds 10 PB of logical data. It takes in 100 TB of new data per day and serves 5 PB of reads per day. Deletions keep net growth at 10 TB per day.
2. **Peak:** Peak traffic is three times the average.
3. **Block size:** The default is 128 MB, and a file can choose another size when it is created. The size then stays fixed for that file.
4. **Replication:** Hot data has three replicas on two racks. Cold data can move to erasure coding.
5. **File semantics:** A file has one writer and cannot change after it is closed. Random updates in place are not supported. The base design has no append, and follow-up 11 adds it.
6. **Visibility:** A file becomes visible only when its close succeeds.
7. **Consistency:** Namespace changes are linearizable, which means that every reader who asks the leader sees the latest committed state.
8. **Durability:** A committed block survives any two node failures once it has all three replicas. It also survives the loss of one full rack.
9. **Small files:** The average file is 256 MB. Small files are allowed, but quotas limit them and a background job merges them.
10. **Structured data:** Files use a columnar format such as Parquet. The file system stores bytes, and a table catalog above it stores schemas and partitions.
11. **Scope:** The cluster is in one data center with 15 racks. A second region holds metadata backups and copies of selected datasets.
12. **Jobs:** The scheduler is a separate service. The design covers how it uses storage, how its queue works and how job output is committed.
