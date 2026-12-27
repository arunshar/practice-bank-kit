# u077: Distributed file system for structured data (answer)

**Short version:** A small replicated metadata service holds the namespace and the block map. Storage nodes hold checksummed blocks, and clients move bytes directly to and from those nodes. Closed files never change, so caching and repair stay simple. The scheduler asks for block locations and places tasks near them, with a short limit on how long it waits.

**Clarify:**

Ask these questions first, and state the default if the interviewer has no preference.

| Question | Default used here |
|---|---|
| Is the load batch scans or random small reads? | Batch scans. Throughput matters more than latency. |
| Do files change after they are written? | No. A file has one writer and is sealed at close. |
| How large is a typical file? | 256 MB on average, in 128 MB blocks. |
| How much data, and how fast does it grow? | 10 PB logical, with 10 TB of net growth per day. |
| Which failures must it survive? | Any two nodes, or one rack. |
| May a reader see a half-written file? | No. Close publishes the file in one step. |
| Do we own the job scheduler? | We design its contract with storage and its queue rules. |

I leave out random writes, full POSIX behavior and writes that span regions. Each one would add cost that batch jobs do not need.

**Scale:** All units are decimal, and the inputs are the assumptions in `question.md`.

*Storage and nodes*

- The raw size is 10 PB x 3 replicas = 30 PB.
- Disks should stay near 70% full, so the cluster needs 30 / 0.7 = 42.9 PB.
- A node with 12 disks of 8 TB has 96 TB. The cluster needs 42.9 PB / 96 TB = 447 nodes, so I use 450 nodes in 15 racks of 30.
- Each node then holds 30 PB / 450 = 66.7 TB.
- Net growth is 10 TB per day, or 3.65 PB per year. That needs 3.65 x 3 / 0.7 = 15.6 PB of raw disk, or about 163 more nodes per year.

*Throughput*

- Reads average 5 PB / 86,400 s = 58 GB/s, and the peak is about 174 GB/s.
- Ingest averages 100 TB / 86,400 s = 1.16 GB/s, and the peak is about 3.5 GB/s. Three replicas turn the peak into 10.4 GB/s of disk writes.
- Twelve disks at 150 MB/s give 1.8 GB/s per node, or 810 GB/s for the cluster. Peak reads use about 21% of that, so disks have room for repair and uneven load.
- A 25 Gb/s network card carries 3.1 GB/s, so the disks are the limit on one node.

*Rack network*

- One rack has 30 x 25 = 750 Gb/s of node bandwidth. With 5:1 oversubscription, its uplink carries 150 Gb/s, or 18.75 GB/s.
- All 15 uplinks together carry about 281 GB/s. If every peak read crossed racks, reads alone would use 62% of that.
- If 90% of reads stay in the rack, cross-rack reads fall to about 17 GB/s, or 6%. This is the main reason to run tasks near their data.

*Metadata*

- 10 PB / 128 MB = 78 million blocks, and 10 PB / 256 MB = 39 million files.
- I estimate 300 bytes per file and 200 bytes per block with three locations. The total is 11.7 GB + 15.6 GB = about 27 GB, which fits in memory on one machine.
- If the average file were 1 MB, there would be 10 billion files and 10 billion blocks. The same estimate gives 5 TB, which does not fit. Small files break this design before data size does.
- New blocks arrive at 100 TB / 128 MB = 781,000 per day, or about 9 per second. Listings and opens dominate, so I plan for 10,000 metadata reads and 1,000 writes per second.

*Background messages*

- Each node holds 78 million x 3 / 450 = about 520,000 replicas.
- A heartbeat every 3 seconds from 450 nodes is 150 messages per second.
- A full block report every 6 hours at 24 bytes per replica is 12.5 MB per node. One report arrives about every 48 seconds.

*Repair time*

- A dead node leaves 66.7 TB to copy again. Its blocks are spread over the whole cluster, so 449 peers can each copy at a capped 50 MB/s.
- That gives 22.5 GB/s, and the repair takes about 50 minutes.
- A node with 24 disks of 16 TB would take about 13.5 hours at the same cap, because each node holds more data and fewer peers exist to share the work. This is why I prefer more, smaller nodes.

**API:**

Metadata calls go to the metadata service:

```text
Create(path, block_size=128MB, replication=3, request_id) -> {file_id, lease_id, lease_epoch}
AllocateBlock(file_id, lease_epoch, prev_block{id, gen, length, checksum}, exclude_nodes[])
        -> {block_id, gen, targets[3], access_token}
UpdatePipeline(block_id, old_gen, live_targets[], lease_epoch) -> {new_gen, access_token}
RenewLease(client_id)
Complete(file_id, lease_epoch, last_block, request_id) -> OK | RETRY_NOT_ENOUGH_REPLICAS
Open(path, offset, length) -> {file_id, length, blocks[{id, gen, offset, length, locations[]}], access_tokens}
List(path, page_token)
Rename(src, dst, expected_dst=ABSENT, request_id)
Delete(path, recursive, request_id)          # goes to trash first
GetSplits(paths[]) -> [{block_id, offset, length, locations[]}]   # for the scheduler
```

Data calls go directly to storage nodes:

```text
WriteBlock(block_id, gen, targets[], token, stream of 64 KB packets with checksums) -> acks
ReadBlock(block_id, gen, offset, length, token) -> bytes + checksums
CopyBlock(block_id, gen, source_node, token)                      # repair and balancing
Heartbeat(node_id, capacity, load, disk_errors) -> commands stamped with leader_epoch
BlockReport(node_id, [{block_id, gen, length}])                   # full, plus small updates
```

- `request_id` makes a retried create, rename or complete safe. The service keeps recent results and returns the first answer again.
- `lease_epoch`, `gen` and `leader_epoch` are fencing numbers. They let the receiver reject an old writer, an old replica or an old leader.
- Access tokens are signed and short-lived. A storage node can check permission without calling the metadata service.

**Data model:**

| Record | Main fields | Where it lives |
|---|---|---|
| Inode | `inode_id, parent_id, name, type, owner, acl, block_size, replication, state (OPEN or SEALED), length` | Replicated log and snapshot |
| File blocks | `file_id, index -> block_id, gen, length, checksum` | Replicated log and snapshot |
| Lease | `file_id, client_id, epoch, expiry` | Epoch in the log, expiry in leader memory |
| Quota | `directory, bytes_used, objects_used, limits` | Replicated log and snapshot |
| Replica location | `block_id -> {node, gen, state}` | Memory only, rebuilt from block reports |
| Node | `node_id, rack, capacity, load, last_heartbeat, state` | Membership in the log, live values in memory |

Replica states are `WRITING`, `FINALIZED`, `CORRUPT` and `EXCESS`.

Replica locations stay out of the log on purpose. The storage nodes know what they hold, and a logged copy could disagree with the disks. Every metadata replica receives heartbeats and block reports, so a new leader already has a nearly current map.

On a storage node, each replica is one data file plus one checksum file. The checksum file has a CRC32C value for every 64 KB chunk.

The data is structured, so files use a columnar format such as Parquet. I line up each row group with one block. A task can then process one block without a remote read. The file footer stores minimum and maximum values, which let a query skip row groups. Schemas and partitions live in a table catalog above the file system.

**Architecture:**

```text
                         +------------------------------------+
   job submit ---------> |  Job queue + scheduler             |
                         +---------+------------------+-------+
                          GetSplits|                  | start task near block
                                   v                  v
+----------+  open/create  +-------------------+    +-----------------------+
|  Client  | ------------> |  Metadata service |    | Workers, on the same  |
|  library |  (no bytes)   |  L  F  F  F  F    |    | hosts as storage nodes|
| + caches |               |  Raft, 5 racks    |    +-----------+-----------+
+----+-----+               +----+---------^----+                | local read
     |                          |         | heartbeats,         |
     |                 repair   |         | block reports       |
     | file bytes      commands v         |                     v
     |             +----------------------+---------------------------------+
     +-----------> | Storage nodes: rack 1 | rack 2 | ... | rack 15         |
                   | checksummed blocks, page cache, SSD cache              |
                   +--------------------------------------------------------+
        Metadata snapshots and log ------> object storage in a second region
```

- **Control plane:** The metadata service decides where blocks go, who may write, and which files exist. File bytes never pass through it.
- **Data plane:** Storage nodes store, serve and copy blocks. Bandwidth grows with each added node.
- **Background workers:** The repair manager, balancer, scrubber and cold-data converter take work from the metadata leader. Each has its own bandwidth limit.

**Deep dives:**

*1. Metadata service: design, scale and availability*

- One Raft group has five replicas in five racks, so it survives the loss of any two. The leader handles writes, and a write commits when three replicas have it on disk.
- The full namespace stays in memory. The leader groups many small log writes into one disk flush, so 1,000 writes per second is easy.
- The leader serves strong reads. A follower can serve listings if the client sends the last log position it saw, and the follower waits until it has reached that position. Clients then always see their own writes.
- When the leader dies, a follower wins an election within seconds. Clients retry with the same `request_id`.
- A new leader waits for fresh heartbeats before it declares any node dead. It also deletes no extra replica until that node has sent a full report. Both rules stop decisions based on old information.

I scale it in this order:

1. Reduce objects by merging small files and setting object quotas.
2. Move listings to followers.
3. Shard the namespace by directory subtree when one group nears its memory or write limit. A small mount table maps `/warehouse/trips` to a shard, and clients cache that table.

Subtree sharding keeps a directory and its files together, so listing and rename stay on one shard. Its weakness is a hot subtree, which must be split or moved. Hashing by inode spreads load better, but listings touch many shards and rename needs a two-phase commit. I would refuse atomic renames across shards at first and offer copy plus delete.

*2. Write path: upload, replication and commit*

1. The client calls `Create`. The leader checks permission and quota, reserves the path in state `OPEN`, and grants a lease with an epoch.
2. The client calls `AllocateBlock`. The leader picks three nodes. The first is the writer's own node or a lightly loaded one. The other two are on two different nodes in a second rack.
3. The client sends 64 KB packets to the first node. That node writes and forwards to the second, which forwards to the third. The block crosses racks once, and the client sends each byte once.
4. Each node verifies the checksum. The acknowledgment travels back only after every live node in the pipeline has the packet.
5. At the end of a block, each node flushes it to disk, marks it `FINALIZED` and reports it. The client then asks for the next block.
6. The client calls `Complete`. The leader checks that the epoch is current and that every block has at least two finalized replicas on two racks. It then writes one log entry that changes the file to `SEALED`, and the file becomes visible.
7. If a block has only two replicas, the repair manager adds the third in the background.

When a pipeline node fails in the middle of a block:

1. The client stops, keeps the unacknowledged packets, and calls `UpdatePipeline`.
2. The leader raises the block's generation number. The surviving nodes adopt it.
3. If fewer than two nodes or two racks remain, the leader adds a replacement, which first copies the bytes so far.
4. The client sends the unacknowledged packets again and continues. The failed node still has the old generation, so its partial replica is rejected and deleted when it returns.

When the writer dies, its lease expires. The leader raises the lease epoch and either discards the open file or, for append files, recovers the last block. To recover, it takes the shortest length among replicas with the current generation. Every acknowledged byte is on all of those replicas, so no acknowledged byte is lost.

*3. Read path and caches*

1. The client calls `Open` and gets the block list with locations. It caches this list.
2. For each block, it prefers the same host, then the same rack, then another rack. Within one group it picks the lower queue depth and recent error rate.
3. It streams data and checks each chunk's checksum. It also reads ahead one block.
4. If a node is slow or the checksum fails, the client continues from the same offset on another replica. It reports a checksum failure to the leader.
5. For a slow tail, the client may send a second (hedged) request to another replica after a delay near the p95 latency. A small budget, such as 2% of reads, keeps hedging from adding load to a busy cluster.
6. If all locations fail, it asks the leader for new ones, because repair or balancing may have moved the block.

| Cache level | Contents | Key | How it stays correct |
|---|---|---|---|
| Client metadata | Block lists and locations | `file_id` | Short expiry, and a failed read triggers a refresh |
| Client data | Parquet footers and small lookup files | `(block_id, gen)` | Sealed blocks never change |
| Storage node memory | OS page cache | `(block_id, gen)` | Sealed blocks never change |
| Storage node SSD | Blocks read at least twice | `(block_id, gen)` | Same rule, and eviction by frequency |
| Rack cache (optional) | Very hot blocks | `(block_id, gen)` | Same rule |
| Metadata followers | Whole namespace | log position | The client's last seen position |

With 64 GB of page cache per node, the cluster has 28.8 TB of memory cache, or 0.3% of the logical data. A 2 TB SSD per node adds 900 TB, or 9%. One full scan could push out everything useful, so a block enters the SSD only on its second read. Large scans can also skip the page cache.

*4. Failures and repair*

- **Node failure:** A node is `SUSPECT` after 30 seconds without a heartbeat. New reads and writes avoid it. It is `DEAD` after 10 minutes, and repair starts then. The delay avoids copying 66.7 TB because of a reboot.
- **Repair order:** Blocks with one replica left go first. Next come blocks whose replicas all sit in one rack. Blocks with two replicas on two racks come last.
- **Rack failure:** Every block has a replica on another rack. One rack is 30 of 450 nodes, or 6.7%, and copying it again would move about 2 PB. If a whole rack or more than 5% of nodes vanish within 10 minutes, the system assumes a network or power fault. It then pauses normal repair, copies only blocks with one replica left, and alerts a person. If the rack is truly lost, that person starts the full repair.
- **Partition:** Only the side with a Raft majority commits metadata. Storage nodes remember the highest `leader_epoch` they have seen and refuse commands from an older leader. Clients on the minority side cannot create or commit files. They can still read blocks that they have already located, until their tokens expire.
- **Damaged replica:** Readers find some damage through checksums. A scrubber also reads every replica about every three weeks, which costs 66.7 TB / 21 days = 37 MB/s per node. The leader marks the replica `CORRUPT`, copies a good one, and deletes the bad one only after the new copy is finalized.
- **Bad disk:** The node reports the lost replicas on that disk and keeps serving the others.

*5. How likely is data loss?*

Suppose a node fails for good once every three years. The cluster then sees 450 / 3 = 150 such failures per year. Data is at risk when two more nodes die during the 50-minute repair.

- The chance that a given node dies in that window is 0.825 h / 26,280 h = 3.1 x 10^-5.
- There are 449 x 448 / 2 = 100,576 pairs, so the chance per failure is about 9.9 x 10^-5.
- Over 150 failures, the yearly chance is about 1.5%.
- With 78 million blocks over 15.1 million possible node triples, such an event would lose about 5 blocks. This figure ignores the rack rule.

Repairing the most exposed blocks first helps the most. Two nodes share about 520,000 x 2 / 449 = 2,300 blocks, or 297 GB. The cluster can copy that in about 13 seconds, so the dangerous window drops from 50 minutes to well under one minute after detection. That makes detection time the larger part. For this reason, a block with one live replica is repaired when its nodes are `SUSPECT`, without the 10-minute wait.

This model leaves out the 10-minute detection delay, and it assumes independent failures. Shared power, bad firmware and operator mistakes are more likely causes of loss. Rack spread, staged rollouts, a trash folder and a copy in a second region address those.

*6. Load balancing and growth*

- **Placement:** The leader samples a few nodes that satisfy the rack rule. It picks the one with the best mix of free space, disk queue and network load. Random sampling stops all writers from choosing the same empty node.
- **New nodes:** A cap on incoming writes protects a new node, because recent data is often the hottest. The balancer then moves older blocks to it.
- **Cost of balancing:** A new rack of 30 nodes should receive 30 PB / 480 x 30 = 1.9 PB. At 100 MB/s per new node, this takes about 7 days. Capacity must therefore be ordered well before the cluster is full.
- **Safe moves:** The balancer copies a block, waits for the new replica to be finalized, and then deletes the old one.
- **Hot blocks:** The leader raises the replica count of a hot file from three to, for example, ten, and lowers it later. Small tables that every task needs are sent to workers once per job.
- **Removal:** A node being retired serves reads while its blocks are copied elsewhere. It leaves when no block depends on it.

*7. Job queue and scheduling near data*

The scheduler calls `GetSplits` and creates about one task per block. The queue works as follows:

1. A job enters the queue of its team. Each team has a guaranteed share and can borrow idle slots. Priority orders the jobs inside a team.
2. The queue state is stored in a replicated database, so a scheduler restart loses no job.
3. A worker with a free slot asks for work. The scheduler gives it a task with a lease and an attempt number.
4. The worker renews the lease with heartbeats. If the lease expires, the task returns to the queue with a new attempt number and a retry limit.
5. If a task runs much longer than its peers, the scheduler starts a second attempt on another replica. The first attempt to commit wins.
6. Each attempt writes to its own temporary directory. The scheduler accepts one attempt per task and then renames the job directory in one metadata operation. Duplicate attempts therefore never produce duplicate output.

*Locality with a limit:* A task first accepts only a node that holds its block. After about 3 seconds it accepts any node in those racks, and after a few more seconds it accepts any node.

A short estimate supports the 3-second limit. With 20 slots per node there are 9,000 slots, and 30-second tasks free 300 slots per second. A free slot is on one of the three replica nodes with chance 3 / 450. A task therefore sees about 2 local offers per second, and the chance of none in 3 seconds is e^-6, or 0.25%. This ignores competition, so real results are worse on a busy cluster.

*Avoiding hot nodes:* The scheduler scores each replica node by queue depth as well as distance. A cap on tasks per disk sends extra tasks to another replica. When all three replicas are busy, a read from the same rack is better than a long local queue. Shuffle and repair traffic also have per-rack limits, because they cross racks even when input reads are local.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Three replicas for hot data | Fast repair, and three places to read | 3x storage | Move data to erasure coding when it cools |
| Erasure coding RS(6,3) for cold data | 1.5x storage | A rebuild reads six pieces, and small reads are slower | Keep hot data replicated |
| 128 MB blocks | Little metadata and long sequential reads | Small files waste metadata, and tasks are coarse | Use 256 MB or more for very large files |
| Raft for metadata | Simple, strong namespace rules | A few milliseconds per write, and no writes without a majority | I would keep it |
| Acknowledge after all live pipeline nodes | No acknowledged byte is on one node only | The slowest node sets the write speed | Drop a slow node from the pipeline |
| Commit with two replicas on two racks | A single failure does not block writers | A short period with less protection | Require three for critical datasets |
| Sealed files | Easy caching and recovery | No updates in place | Use new files plus a table manifest for updates |
| Storage and compute on the same hosts | Cheap local reads | The two cannot grow separately | Separate them if the network is fast enough |

**Consistency against availability:** I choose consistency for metadata, because two owners of one path could destroy data. I choose availability for reads, because a sealed block is correct on any replica with a matching generation and checksum.

**Storage saving:** If 70% of data is cold, RS(6,3) stores 7 PB x 1.5 + 3 PB x 3 = 19.5 PB. Full replication needs 30 PB, so this saves 35%. Each stripe uses nine racks, and the cluster has 15.

**Failure modes and monitoring:**

| Failure | How it is noticed | Response |
|---|---|---|
| Storage node dies | Missed heartbeats | Readers switch at once, and repair starts after 10 minutes |
| Many nodes vanish together | Dead-node rate above the limit | Pause normal repair and page a person |
| Metadata leader dies | Raft election | Clients retry with the same `request_id` |
| Metadata majority is lost | No committed writes | Namespace writes stop, and reads with cached locations continue |
| Old writer or old leader returns | Old epoch or generation | The receiver rejects the request |
| Silent disk damage | Checksum on read or scrub | Read elsewhere, copy, then delete |
| Cluster almost full | Free space forecast | Refuse low-priority writes at 90%, and add nodes long before that |
| Bug or person deletes data | Unusual delete rate | Restore from trash or a snapshot |

*Signals to alert on*

- **Data safety:** Track blocks with one replica, blocks with none, and the age of the oldest repair. Any block with no replica pages a person.
- **Metadata:** Track commit latency, follower lag, elections, memory use and object count.
- **Nodes:** Track heartbeat delay, disk errors, disk queue depth, and the spread between the fullest and emptiest node.
- **Network:** Track use of each rack uplink, split into reads, shuffle, repair and balancing.
- **Jobs:** Track queue wait per team, the share of local tasks, retries and second attempts.
- **Users:** Track read throughput per task, commit success rate and `Open` latency at p99.

*Backup and restore of metadata*

1. A follower writes a snapshot every hour, so the leader does not pause. The log is shipped continuously to a second region.
2. A restore loads the latest snapshot and replays the log. The service then stays read-only until 99.9% of blocks have been reported.
3. The restored namespace can be slightly old, so storage nodes may hold blocks it does not know. The system keeps those blocks aside for several days and never deletes them at once.
4. The team practices a restore every quarter. Raft replicas are not a backup, because they copy a mistaken delete faithfully.

**Follow-ups:**

1. **Metadata service:** One Raft group with five replicas comes first. Follower reads, object quotas and then subtree shards extend it. Deep dive 1 has the details.
2. **Upload to commit:** The steps are lease, block allocation, pipeline, finalized replicas and one log entry at `Complete`. Deep dive 2 has the details.
3. **Reading:** The client gets several locations, prefers near and lightly loaded nodes, checks checksums and switches replicas. Every data cache uses `(block_id, gen)` as its key.
4. **Failures without data loss:** Heartbeats find dead nodes, epochs stop old leaders and writers, and checksums find damage. The system always creates a good replica before it deletes a bad one.
5. **Trade-offs:** Metadata favors consistency, and block reads favor availability. Replication serves hot data, and erasure coding lowers the cost of cold data.
6. **Jobs near data:** The scheduler tries the node, then the rack, then anywhere, with a wait of a few seconds. Load scores and extra replicas prevent hot nodes.
7. **Job queue:** Use team shares, leases, attempt numbers, retry limits and an atomic rename for output.
8. **Metadata size and backup:** The size is about 27 GB for 10 PB with 256 MB files. Use hourly snapshots, a shipped log and practiced restores.
9. **Monitoring:** Start with under-replicated blocks, the age of the oldest repair, metadata commit latency and rack uplink use.
10. **Billions of small files:** Merge them into larger columnar files, set object quotas, and store very small files inside the metadata record or a container file. Sharding helps only after these steps.
11. **Appends:** Reopening takes a new lease and raises the last block's generation. Readers see data up to the length that all pipeline nodes have acknowledged. Cache keys then need the length as well, because the last block can grow.
12. **Structured data:** Row groups match blocks, footers allow a query to skip data, and a catalog stores schemas. A table commit swaps one manifest pointer, so readers see either the old set of files or the new one.
13. **Data loss:** The simple model gives about 1.5% per year for losing a few blocks. Repairing the most exposed blocks first lowers it most. Limiting which node groups may share a block makes loss events rarer, but each event then loses more blocks.

**What a strong answer shows at each level:**

- **Mid-level (L4):** The candidate separates metadata from data, splits files into blocks, and explains three replicas and heartbeats. The read and write paths are correct for the normal case.
- **Senior (L5a, the reported level):** The candidate leads the discussion and sizes the metadata and the repair time. They write out pipeline failure, lease recovery and commit step by step. They explain fencing, repair order, each cache level and the wait limit for locality, and they give a cost for every choice.
- **Staff (L6):** The candidate also covers correlated failures, repair storms, restore from an old snapshot, namespace sharding and team quotas. They plan the move to erasure coding or separate compute, and they state which measurements would trigger it.

**A 45-minute plan:**

| Minutes | Topic |
|---|---|
| 0 to 5 | Clarify the workload, file rules and scale |
| 5 to 10 | Size nodes, throughput and metadata |
| 10 to 17 | Draw the control plane and data plane |
| 17 to 27 | Write the write path, the read path and the caches |
| 27 to 37 | Cover node failure, partition, repair and balancing |
| 37 to 43 | Cover the job queue and locality |
| 43 to 45 | Summarize trade-offs and monitoring |
