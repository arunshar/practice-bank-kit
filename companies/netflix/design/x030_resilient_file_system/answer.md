# x030: File system that recovers after a crash (answer)

**Short version:** New data never overwrites old data. The system writes new chunks to free space, flushes them, and then commits one small record to a write-ahead log. The log record decides whether the write happened. After a crash, recovery loads the last checkpoint and replays the log from there. Old versions are cheap because old chunks stay in place. Production replaces the local log with a log that three machines agree on.

**What the source suggests:** The page sketches a journal that is replayed after a crash, RAID for redundancy, periodic snapshots, and reads and writes on several threads. This answer covers all four, and it says where each one falls short.

**Clarify:**

I confirm the promise with small cases before I draw anything. The guide says that this round rewards clarification with examples.

| Question | Default used here |
|---|---|
| Which crash do we mean? | Process, kernel or power failure first. Disk, machine and zone loss come in the production part. |
| "I write `v1`, get a success reply, and the power fails. Must `v1` be there?" | Yes. A reply means that the data is durable. |
| "The power fails before the reply to `v2`. May I see half of `v2`?" | No. The file holds all of `v1` or all of `v2`. |
| Do users need old versions? | Yes. We keep 7 days and named snapshots. |
| Is this a kernel file system or a service? | A storage engine behind an API, without full POSIX behavior. |
| How big and how busy is it? | One volume has 4 TB live and 2,000 writes per second at peak. |

I also state what a disk promises. A finished write call may only have reached a cache. Data is safe only after a flush returns, and the disk may reorder writes between two flushes. A large write can also be cut in the middle, which is called a torn write. The whole design follows from these facts.

**Scale:** All units are decimal, and the inputs are the assumptions in `question.md`.

*Space for one volume*

- Average new data is 200 writes/s x 64 KB = 12.8 MB/s, or 1.11 TB per day.
- Seven days of history is 7.74 TB. With 4 TB of live data, the total is 11.7 TB.
- Disks should stay below 70% full, so one copy needs 11.7 / 0.7 = 16.8 TB.

*Metadata for one volume*

- Live data has 4 TB / 64 KB = 62.5 million chunks. History adds 7.74 TB / 64 KB = 121 million chunks.
- These counts assume that writes line up with chunk borders. A 64 KB write that does not line up touches two chunks and adds two rows.
- About 184 million chunk entries at 48 bytes take 8.8 GB.
- History also has 200 x 604,800 = 121 million version rows. At 100 bytes each, they take 12.1 GB.
- The index is about 21 GB, or 30 GB with pages that are 70% full. It lives on disk as a B-tree, and its busy pages stay in memory.

*Flush rate*

- A commit needs two flushes in a row, one for the data and one for the log record. At 1 ms each, that is 2 ms.
- One commit at a time gives 1 / 2 ms = 500 commits per second. The peak is 2,000, so this fails by a factor of four.
- Group commit fixes it. All writes that arrive during one 2 ms cycle share the next cycle, so each cycle carries about 2,000 / 500 = 4 commits.
- A write waits 0 to 2 ms for the current cycle and then takes 2 ms. The expected latency is about 3 ms on one machine.

*Bandwidth and log size*

- Peak writes are 2,000 x 64 KB = 128 MB/s, and peak reads are 10,000 x 64 KB = 640 MB/s. One NVMe drive can usually serve both, so flushes are the first limit.
- A log record is about 300 bytes. Five minutes at peak gives 600,000 records, or 180 MB.
- If replay handles 100,000 records per second, it takes 6 seconds. The log kept on disk can reach back two checkpoints, so the worst case is about 512 MB and 17 seconds. That still leaves a wide margin under the 60-second target.

**API:**

```text
create(path, request_id)                                  -> file_id, version
write(path, [(offset, bytes)...], expected_version?, request_id) -> version   # durable on return
truncate(path, size, request_id)                          -> version
read(path, offset, length, as_of = latest)                -> bytes, version
rename(src, dst, request_id)                              -> version
delete(path, request_id)                                  -> version          # history stays
list(path, page_token, as_of = latest)                    -> entries
list_versions(path, page_token)                           -> [(version, size, time)]
restore(path, version, request_id)                        -> version          # a new version with old contents
snapshot(name) / delete_snapshot(name)                    -> version
write_buffered(handle, offset, bytes) ; sync(handle)      -> version          # durable only after sync
```

- `expected_version` rejects a write if somebody else changed the file first.
- `request_id` makes a retry safe. The log record holds the id, so the system still knows it after a crash. A repeated id returns the first result for 24 hours.

**Data model:**

The commit number in the log is called the LSN (log sequence number). I use it as the version number for the whole volume.

| Record | Key | Value |
|---|---|---|
| Name | `(parent_id, name, lsn)` | `file_id`, or a deleted marker |
| File version | `(file_id, lsn)` | size, time, deleted flag |
| Chunk | `(file_id, chunk_no, lsn)` | disk address, length, checksum, or a hole marker |
| Snapshot | `name` | `lsn` |
| Request | `request_id` | result `lsn`, expiry |
| Log record | `lsn` | epoch, type, changed rows, `request_id`, checksum |
| Superblock (two slots) | slot 0 or 1 | generation, index root, checkpoint `lsn`, checksum |

- This is the snapshot array idea on disk. That puzzle keeps a list of (snapshot, value) pairs for each cell. A read finds the newest pair that is not after the requested snapshot.
- Here each chunk number is a cell. A read as of version `v` seeks to the largest `lsn <= v` for each chunk that it needs.
- A write that touches 1 chunk of a 1,000-chunk file adds 1 chunk row. It does not copy the file.
- A snapshot saves one number, so it takes constant time.
- Truncation adds hole markers for the dropped chunks. A file that later grows again then reads zeros there, and old bytes do not come back.

**Architecture:**

I start with one machine, because its commit rule stays the same in production.

```text
 client
   |  write / read
   v
+------------------- storage engine ---------------------+
|  API + request ids + per-file write locks              |
|     |                                  |               |
|     v write path                       v read path     |
|  chunk writer --> group committer   index cache        |
|     |                  |               |  chunk cache  |
+-----|------------------|---------------|---------------+
      | 1 data, flush    | 2 log, flush  |
      v                  v               v
+-----------+   +----------------+   +--------------------+
|  chunk    |   | write-ahead log|   | index (copy-on-    |
|  area     |   | (journal)      |-->| write B-tree) and  |
|           |   |                | 3 | two superblocks    |
+-----------+   +----------------+   +--------------------+
      ^            checkpointer moves log changes to index
      |
  garbage collector and scrubber
```

*Write path*

1. The engine locks the file, checks `request_id` and checks `expected_version`.
2. It writes the new chunks to free space. For a partial chunk, it reads the old chunk, merges the new bytes and writes a full new chunk.
3. It flushes the data.
4. It appends one log record with the new addresses and checksums, and it flushes the log. **This flush is the commit point.**
5. It applies the change to the index in memory, releases the lock and replies.

Readers see a change only after step 4. A reader can therefore never see data that a crash would remove.

*Recovery path*

1. Read both superblocks, and pick the valid one with the highest generation.
2. Open the index at that root.
3. Read the log after the checkpoint `lsn`, and check the epoch, the sequence and the checksum of every record.
4. Apply each good record. A record says "this row has this value", so applying it twice gives the same result.
5. Stop at the torn tail, and discard it.
6. Load the free space map that the checkpoint saved, and update it with the replayed records. Space taken by unfinished writes was never recorded as used, so it is free again.
7. Start a new log epoch, write a checkpoint and accept traffic.

**Deep dives:**

*1. A crash at each step*

| Crash point | State on disk | Result |
|---|---|---|
| While writing data | Some new chunks, no log record | The old version stays. The new chunks have no reference, so their space is free. |
| After the data flush | All new chunks, no log record | The result is the same as above. |
| While writing the log record | A record with a bad checksum | Recovery discards it. The old version stays. |
| After the log flush, before the reply | A complete record | The new version exists. A retry finds the `request_id` and returns the same version. |
| During a checkpoint | New index pages, old superblock | Recovery uses the old superblock and a longer part of the log. |
| During recovery | The log is unchanged | Recovery runs again from the start. |

*2. Why data must be flushed before the log record*

Suppose both go out together and the disk saves only the log record. The record then points at old bytes in free space, and the file is corrupt. The data flush prevents this.

One flush can be enough if recovery also checks the chunk checksums named in the log tail. A record whose chunks do not match was never acknowledged, so it can be dropped. I start with two flushes because that rule is simpler. I would move to one flush if commit latency becomes the limit.

*3. A torn tail or real damage*

A bad record at the end of the log is normal after a crash. A bad record in the middle can mean that acknowledged data is damaged. Recovery must not cut the log there without a warning.

- Each batch header stores the highest `lsn` that was already durable when the batch was written.
- If a bad record is newer than every durable number that recovery finds, it belongs to the last batch, which was never acknowledged. The system drops the bad record and everything after it.
- If a later valid batch says that the bad record was durable, the disk lost acknowledged data. The machine stops and gets that part from a replica.
- With only one machine, this check can miss damage in the very last batch, because no later batch vouches for it. A replica closes that gap.

*4. Checkpoints*

The log cannot grow forever. A checkpoint writes changed index pages to new places, flushes them, and then writes the older superblock slot and flushes again.

- The checkpoint also saves the free space map. Rebuilding the map from the 30 GB index would take most of the 60-second recovery target, so a full scan runs only as a background check.
- The two slots protect against a torn superblock.
- The system keeps the log back to the older of the two checkpoints. If the newest slot is damaged, the older slot and the longer log still give the full state.
- A page or chunk becomes reusable only after neither superblock refers to it.
- A checkpoint runs every 5 minutes or after 256 MB of log, whichever comes first.

*5. Versions and garbage collection*

A chunk row is valid from its own `lsn` until the next row for the same chunk. The collector may drop the row when both of these are true:

- The next row is at or before the 7-day horizon.
- No named snapshot needs the row. A snapshot needs it when its `lsn` is at or after this row and before the next one.

Example: Chunk 0 has rows at 5, 9 and 20, the horizon is 15, and one snapshot sits at 7. Row 5 stays because the snapshot at 7 needs it. Row 9 stays because a read as of 15 needs it. If the user deletes the snapshot, row 5 can go.

The collector writes its deletions to the log like any other change. It frees the disk space only after the checkpoint rule above allows it and no running read still uses the chunk.

*6. Bottlenecks*

| Bottleneck | Sign | Fix |
|---|---|---|
| Flush rate | Commit latency grows while the disk is not full | Use group commit, a separate log device, and drives with power-loss protection. |
| Small random writes | A 4 KB write rewrites a 64 KB chunk, which is 16 times the data | Store small changes inside the log record, and merge them into chunks at checkpoint time. |
| One busy file | Writers wait on one lock | Let writers prepare chunks in parallel and lock only for the commit. An append API can assign offsets. |
| One busy volume | One log orders every write | Split the data into more volumes, each with its own log. |
| Index reads | Cache misses add disk reads | Add memory, group rows by file, and join neighboring chunks into one row. |
| Checkpoint bursts | Latency spikes every 5 minutes | Spread the page writes over the whole interval, and cap their bandwidth. |
| Garbage collection | Disk fills faster than space returns | Cap background work, and raise its share as free space falls. |
| Long recovery | The log is too long | Checkpoint more often, and replay different files on different threads. |

Threads help with reads, checksums and chunk writes. They do not raise the commit rate alone, because the log still has one order. Group commit raises it.

*7. The production design*

One machine is still a single point of failure. I make each volume a group of three replicas in three zones.

```text
                 volume map (small replicated service)
                              |
 client --> gateway --> leader of volume 17 (zone A)
                          |  chunks + log entry  |
                          v                      v
                  follower (zone B)      follower (zone C)
                          \                      /
                   history older than 1 day --> object storage
                                                 (erasure coded)
                   daily backup --> second region, separate account
```

- **Commit rule:** The log becomes a Raft log. A follower acknowledges an entry only after it has flushed both the entry and its chunks. The leader replies when two of the three replicas have it.
- **Failover:** If a leader fails, a replica that has every committed entry wins the election. The new term number blocks late writes from the old leader.
- **Reads:** The leader confirms that it still leads before it serves the latest version. Any replica that has applied version `v` can serve a read as of `v`.
- **Latency:** The local path takes about 3 ms. A round trip between zones adds 1 to 2 ms, so the median stays near 5 ms and under the 10 ms target.
- **Sharding:** The unit is a volume, which is one directory tree. Rename stays inside one log and needs no distributed transaction.
- **Size:** 1 PB / 4 TB = 250 volumes and 750 replicas. A machine with eight 7.68 TB drives has 61 TB and holds three replicas of 16.8 TB. The service needs about 250 machines before spares.
- **Network:** At its peak, a leader sends 2 x 128 = 256 MB/s to followers and up to 640 MB/s to readers. The total is about 7.2 Gb/s, which fits a 25 Gb/s card. There are 250 leaders on 250 machines, so I would spread them to about one leader per machine.
- **Cheaper history:** Three full copies take 50.3 TB per volume. If history older than one day moves to erasure-coded storage at 1.5 times its size, the total is 21.9 + 10.0, or about 32 TB. That saves about 37%.
- **Operations:** I would add access control, encryption, quotas, rate limits, rolling upgrades with a versioned log format, and restore drills.

*8. RAID, replication and backup*

| Tool | Protects against | Does not protect against |
|---|---|---|
| Log and checkpoint | Process, kernel and power failure | Loss of the disk |
| RAID | Failure of one or two disks in a machine | Loss of the machine, bugs, deletion by mistake |
| Replication | Loss of a machine or zone | A bad delete, which all replicas copy faithfully |
| Versions and snapshots | A bad write or delete by a user | Loss of all replicas, or a bug that damages the volume |
| Backup in another region and account | Region loss, bugs and stolen credentials | Changes made since the last backup |

For a single machine, I would mirror the disks. RAID 5 can also leave data and parity out of step after a power loss, which is called the write hole. In production, three replicas already cover disk loss, so I would skip RAID for the chunks.

*9. How I prove that recovery works*

- A test disk records every write and flush. The test then builds each disk state that a crash could leave, including reordered and torn writes between flushes.
- Recovery runs on each state. The test compares the result with a simple in-memory model.
- It checks these rules: every acknowledged write exists, no write is half applied, versions only increase, and no live chunk is in free space.
- A second test crashes recovery itself and runs it again.
- In staging, a job kills leaders and cuts networks under load. A weekly job restores a random volume from backup and compares checksums.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Copy-on-write chunks | No torn overwrites, cheap versions | Fragmentation and garbage collection | A workload with heavy in-place updates and no versions |
| Log only addresses, not data | Data is written once | Two ordered flushes | Small writes go inside the log |
| Durable reply by default | A simple promise | About 3 ms per write | Clients that accept loss use buffered mode |
| 64 KB chunks | Small rewrites | More index rows than 4 MB chunks | Large media files, where 4 MB or more fits better |
| One order per volume | Simple snapshots and rename | A limit on writes per volume | Split the volume |
| Majority commit | Survives one zone | Added network latency | Scratch data that can be rebuilt |

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| A flush returns an error | The engine stops accepting writes and restarts through recovery. It never just retries, because the operating system may have dropped the failed pages. |
| A chunk has a bad checksum | The read uses another replica and repairs the bad copy. A scrubber reads every chunk once every two weeks. |
| The disk is nearly full | Writes stop at 95%, while deletes and garbage collection keep a reserved space. |
| One replica is slow | The leader commits with the other two. The slow one catches up from the log or from a checkpoint copy. |
| Two replicas are lost | The volume becomes read-only from the survivor, marked as possibly stale. An operator restores the group. The system does not pretend that writes are safe. |
| A bad release corrupts data | Releases go to one replica of a few volumes first. Background checks compare checksums between replicas. |

- **User metrics:** I track write and read latency at p50 and p99, the error rate and availability.
- **Safety metrics:** I track replication lag, volumes with fewer than three healthy replicas, checksum errors and the age of the last tested backup.
- **Early warnings:** I track flush latency, commits per batch, log bytes since the last checkpoint, estimated replay time, free space and garbage collection lag.
- **Pages for a person:** An alert fires at once if a volume has one healthy replica, if a flush fails, or if recovery finds damage before the tail.

**Follow-ups:**

1. **Where are the bottlenecks?** The flush rate comes first, at 500 cycles per second. Next come small random writes and the single order of the log. Deep dive 6 gives the sign and the fix for each one.
2. **What changes for production?** The log is replicated across three zones, data is split into volumes, and backups go to another region. Deep dive 7 has the numbers.
3. **What does the disk promise?** A write call promises little. A successful flush promises that earlier finished writes are safe. If the engine uses normal files, it must also flush the directory after it creates a file.
4. **What happens at each crash point?** The log flush is the only commit point. Deep dive 1 walks through all six cases.
5. **How do you tell a torn tail from damage?** Batch headers carry the last durable number. Deep dive 3 explains the check.
6. **How do versions and deletion work?** A delete adds a marker, so old versions stay readable. The collector removes a row only when no reader, snapshot or retention rule can need it.
7. **Is RAID enough?** No. It covers disk failure in one machine. Deep dive 8 compares the tools.
8. **How do you survive the loss of a data center?** The other two zones together hold every committed write, because a commit needs two of the three replicas. A replica that has every committed entry wins the election within the 15-second target.
9. **What if a flush fails?** The engine stops and recovers. A second flush may report success although the data is gone.
10. **How do you prove recovery?** The test builds every crash state and compares it with a model. Deep dive 9 lists the rules.
11. **How do you support many small writes?** The engine puts writes under 8 KB into the log record. The log flush makes them durable, so they need no data flush. A checkpoint later merges them into chunks.

**What a strong answer shows at each level:**

The report states no level, so these bars are this bank's own judgment.

- **Mid level:** The candidate asks what a crash means. The answer has a write-ahead log, replay and snapshots, and it says that a reply comes after the log is durable.
- **Senior:** The candidate explains the order of flushes and walks through each crash point. The answer uses checksums, checkpoints and group commit, and it supports the bottleneck claims with arithmetic.
- **Staff:** The candidate separates crash recovery, replication and backup. The answer covers flush errors, damaged logs, safe reuse of space, crash testing and operations. The candidate also says which guarantees each user can give up for lower cost.
