# l059: Single-machine key-value store that spills to files (answer)

**Short answer:** Build a small LSM tree (log-structured merge tree) with a full key index in memory. A put goes to a log and to an in-memory table. A full table is written out as a sorted 1 GB segment file, and compaction reclaims dead records. A get needs at most one disk read, because the index gives the file, offset and length.

The numbers below are design estimates from the assumptions in `question.md`. None of them is a measurement.

**Clarify:**

Ask these questions in the first five minutes, and state the default if the interviewer has no preference.

| Question | Why it matters | Default |
|---|---|---|
| Is "MB-scale" the average value or the maximum? | It changes the data from 16 TB to 1 PB. | Maximum 1 MB, average 16 KB |
| How much memory is there, and how large is a key? | They decide whether the index fits. | 128 GB, 32-byte keys |
| How much may a crash lose? | It decides when we call `fsync`. | About 1 second |
| Are range queries needed? | They decide between a hash index and a sorted one. | Not yet |
| What are the read and write rates? | They set the I/O and compaction budgets. | 20,000 gets/s and 5,000 puts/s |

Say the capacity conflict out loud. The limit of 100,000 files of 1 GB allows under 100 TB. One billion values of 1 MB need 1 PB.

**Scale:**

Data and files:

- Live values take 10^9 x 16 KB = 16 TB.
- We keep segments about 70 percent live, so they take 16 / 0.7 = 23 TB. Two 15.36 TB drives hold 30.7 TB.
- That is about 23,000 segment files of 1 GB, which is well under 100,000.
- With a 1 MB average the data is 1 PB, or 1.43 PB at 70 percent live. It breaks both the file limit and this machine.

Index:

- The simple estimate is 10^9 x (32 + 16) bytes = 48 GB.
- A real layout has an 8-byte hash slot per key at 80 percent load, which is 10 GB.
- Each key record holds the key (32), a length byte (1), the location (12) and a count of stale copies (2). That is 47 bytes, or 47 GB.
- The total is about 57 GB, and I plan for 64 GB.
- It fits in 128 GB. With 1 KB keys it would be over 1 TB and would not fit.

Memory budget:

| Part | Size |
|---|---|
| Key index | 64 GB |
| Memtables, one active and up to two waiting to be written | 3 GB |
| Value cache (block cache) | 48 GB |
| Buffers, filesystem and slack | 13 GB |
| Total | 128 GB |

Traffic:

- Puts write 5,000 x 16 KB = 80 MB/s.
- Gets read 20,000 x 16 KB = 320 MB/s before cache hits, in about 20,000 random reads per second. NVMe drives can do this.
- A 1 GB memtable fills in about 12.5 seconds at 80 MB/s.
- A one-second loss window holds about 5,000 writes, or 80 MB.

Compaction cost:

- Suppose compaction rewrites segments that are still 70 percent live. This is pessimistic, because it picks the emptiest segments first.
- Freeing 1 byte means reading 1 / 0.3 = 3.3 bytes and rewriting 0.7 / 0.3 = 2.3 bytes.
- To keep up with 80 MB/s of new data, compaction reads about 267 MB/s and writes about 187 MB/s.
- Total writes are 80 (log) + 80 (flush) + 187 (compaction) = 347 MB/s. That is 30 TB a day, or about one full drive write per day. Check this against the endurance rating of the drives.

**API:**

```text
open(path, options) -> Store
put(key, value, sync=false) -> ok | NoSpace | TooLarge | IOError
get(key) -> value | NotFound | Corruption
delete(key, sync=false) -> ok          # deleting a missing key is also ok
scan(lo, hi) -> iterator               # range variant only
close()
```

- `put` replaces the whole value.
- `get` separates `NotFound` from `Corruption`, so a damaged record never looks like a missing key.
- With `sync=true` the call returns only after `fsync`.

**Data model:**

Log record and segment record share one format:

```text
| crc32c | type (PUT or DELETE) | seq | key_len | val_len | key | value |
```

Segment file, written once from front to back:

```text
| record | record | ... | record | footer: (key, seq, offset, length) per record | footer size, crc |
```

In memory:

```text
memtable : sorted map   key -> (seq, value or TOMBSTONE)
index    : hash table   key -> (segment_id, offset, length, stale_copies)
cache    : LRU          (segment_id, offset) -> value
```

- A reserved `length` value in the index marks a tombstone, so the entry needs no extra flag.
- `seq` grows by one with each client write. Compaction keeps the original `seq` of a record it moves.
- The footer lets a restart rebuild the index without reading the values. A footer inside the segment also keeps the file count at one per segment.
- The **manifest** is an append-only file that lists the live segments and logs.
- The index points only into segments that are durable and listed in the manifest.

**Architecture:**

```text
   put / delete                                        get
        |                                               |
        v                                               |
  +---------------+   insert    +------------+          |
  | single writer |-----------> | memtables  | <--------+ 1. look here
  +---------------+             +------------+          |
        | append                      |                 | 2. then the key index (all keys)
        |                             |                 | 3. then the value cache
        |                             |                 | 4. else one disk read
 =======|=============================|=================|==========  memory / disk
        v                             v flush           v
  +-----------+              +------------------------------+
  | write log |              | sorted segment files, 1 GB   |
  +-----------+              +------------------------------+
  deleted after its flush           |            ^
                                    +------------+
                                      compaction

  manifest: the append-only list of live segments and logs
```

Write path:

1. The writer thread assigns `seq` and appends the record to the current log with `write()`.
2. It inserts the record into the memtable and returns to the caller.
3. A second thread calls `fsync` on the log at least once a second.
4. Before the log reaches 1 GB, the writer calls `fsync` on it, creates a new log, records it in the manifest and syncs the directory. The old memtable is frozen and a new one starts. The old log must be durable first, or a power loss could tear it while newer writes survive. The log rotates early enough that a segment's records and footer stay under 1 GB.
5. A background thread writes the frozen memtable as a sorted segment, appends the footer and calls `fsync` on the file and its directory.
6. One manifest record adds the segment and removes the old log. The thread calls `fsync` on the manifest, updates the index, and only then deletes the old log. Flushes run in order.

A delete follows the same path and writes a tombstone, which is a record that says the key is gone.

Read path:

1. Look in the active memtable, then in the frozen ones, newest first.
2. Look in the index. A missing entry or a tombstone returns `NotFound`.
3. Look in the value cache. An overwrite gets a new location, so the cache cannot return an old value.
4. On a miss, do one `pread`, check the checksum and the key, and return the value.

**Deep dives:**

*1. Why the full index changes the usual LSM picture.*

A standard LSM tree may check several files for one key, so it needs Bloom filters and careful levels. Here the index names the exact location. Point reads cost one disk read whatever the compaction style. Compaction then exists mainly to reclaim space.

*2. Is the memtable needed at all?*

A simpler design appends each put straight to the active segment and updates a hash index. This is the Bitcask style. It writes each value once before compaction, which saves 80 MB/s. The memtable costs that extra write and gives sorted segments, which help range scans. The report says the interviewer expects the memtable design. I would draw it and name the simpler option.

*3. Compaction, and size-tiered against leveled.*

| | Size-tiered | Leveled |
|---|---|---|
| Method | Merges several files of similar size into a bigger one | Keeps non-overlapping files in each level, each level about 10 times the one above |
| Write amplification | Low, often under 10 | High, often 10 to 30 |
| Files to check for a key | Many | About one per level |
| Extra space | High | About 10 percent |
| Best for | Heavy writes | Heavy reads and range scans without a full index |

These ranges are textbook rules of thumb. With a full index, the read column hardly matters for point gets. I therefore pick segments by their share of dead bytes. This behaves like the low-write side of the table and respects the 1 GB file cap.

One compaction round:

1. Pick sealed segments with the most dead bytes, enough to fill about one output file.
2. Read them in order. A record is live only if the index points to exactly that location.
3. Write live records to a new segment, sorted by key, with a footer. Call `fsync` on the file and its directory.
4. Append one manifest record that adds the output and removes the inputs, and call `fsync` on the manifest.
5. Update each index entry with a compare-and-set, which changes the location only if it still equals the old one.
6. Delete the inputs when no reader holds them.

The index only points into durable segments. So compaction never discards the last durable copy of a key because of a newer write that a crash could still lose.

*4. Deletes and tombstones.*

A tombstone cannot be dropped while an older put of the same key is still on disk. After a restart, that put would bring the key back. The index keeps `stale_copies`, the number of outdated records for the key that are still in segments. A flush or compaction that leaves an old record behind adds one. Deleting an input file subtracts one for each stale record in it. Compaction drops a tombstone and its index entry only when the count is zero.

*5. Recovery.*

1. Read the manifest and delete files that it does not list.
2. Read every footer. For each key keep the record with the highest `seq`, and count the others as stale copies.
3. Replay the remaining logs, oldest first, into a memtable.
4. Stop at a torn record at the end of the newest log. It was inside the allowed loss window, unless the caller asked for `sync`.
5. Report corruption for a bad record anywhere else. Do not discard the valid records after it.

The footers hold about 1.43 billion entries (live and stale) x 56 bytes = 80 GB. Reading them at 6 GB/s takes about 13 seconds. Inserting them on 32 threads, at one million inserts per second each, takes about 45 seconds. A restart is therefore about one minute. A periodic snapshot of the index would cut this time.

*6. Concurrency.*

- One writer thread owns the end of the log, so writers never compete for a file offset.
- The index is split into shards, each with its own lock. Flush and compaction take the same lock to update an entry.
- Readers take a reference to a segment before reading it, and they hold no lock during disk reads.
- Compaction shares the drives with client traffic through a rate limiter.

*7. Bursts.*

Sequential log appends absorb a burst well. Up to three memtables give 3 GB of buffer. If flushes fall behind, the writer slows callers before memory grows. Compaction can lower its rate during a burst and catch up later.

*8. When the index does not fit (16 GB).*

- A full index needs about 57 GB, so it no longer fits.
- One option is a compact hash table of 8-byte slots, each with a short fingerprint and a location. It needs 10^9 / 0.8 x 8 = 10 GB. A put must read the stored key to confirm a fingerprint match, and it gives no range scans.
- The other option keeps sorted index files on disk, with a Bloom filter and a sparse block index in memory. Filters take 10^9 x 10 bits = 1.25 GB. The block index takes 56 GB / 4 KB = 14 million blocks x 40 bytes = 0.56 GB. A get costs about two disk reads.
- For the second option I would store only locations in the sorted files and keep values in value logs that are not deleted at flush. Compaction then rewrites 56-byte entries and not 16 KB values. The value logs then need their own garbage collector, and the report suggests this split only if the interviewer asks for it.

**Trade-offs:**

- **Full index or memory for cache:** The index uses half of memory and buys one-read gets.
- **Periodic `fsync` or strict:** Periodic sync is fast and may lose a second. Strict sync with group commit adds about a millisecond per put.
- **Space or write cost:** At 70 percent live we spend 7 TB of extra disk. At 85 percent live the pessimistic read cost doubles from 3.3 to 6.7 bytes per byte freed.
- **Values inline or in a separate log:** Inline values are simple and match what the report expects. A separate value log avoids rewriting values when compacting the index, but it needs its own garbage collector.
- **1 GB files or smaller:** Large files keep the count low. Smaller files compact in finer steps. Files of 256 MB would need about 90,000 files, which is too close to the limit.

**Failure modes and monitoring:**

| Failure | Response | Signal to watch |
|---|---|---|
| Process crash or power loss | Load footers and replay logs | Recovery time |
| `fsync` returns an error | Stop writes and recover. A retry can falsely succeed, because the kernel may have dropped the data. | Any `fsync` error |
| Bad bytes in an old segment | Return `Corruption`. A background scrub finds others early. | Checksum failures |
| Drive dies | Restore from a backup, because replication is out of scope | Drive health |
| Disk almost full | Slow puts at 85 percent and reject them at 95 percent. Keep free segments in reserve, because compaction writes before it frees space. | Free space, live share |
| Compaction falls behind | Give it more I/O, then slow writers | Dead bytes, bytes moved per byte freed |
| File count climbs | Merge small segments first | File count against 100,000 |
| Slow reads during background work | Lower the background rate | p50 and p99 of get |

**Follow-ups:**

1. **Index size:** The formula gives 10^9 x 48 bytes = 48 GB. Real overhead brings it to about 57 to 64 GB, which fits in 128 GB.
2. **Size-tiered or leveled:** Size-tiered rewrites less and reads more files. Leveled reads fewer files and rewrites more. At 80 MB/s, a write amplification of 20 means 1.6 GB/s of writes. See deep dive 3.
3. **Range queries:** While the index fits, I replace the hash table with an ordered index such as a B-tree. A scan walks the keys and reads values in parallel ahead of the cursor. The other layout, which the report suggests, keeps each segment sorted with a sparse index, one entry per block. A scan then merges every segment whose key range overlaps the query. With thousands of overlapping segments that is too slow, so this layout needs leveled compaction and pays its write cost.
4. **Reclaiming space:** Compaction copies live records out of the emptiest segments and deletes the old files.
5. **Crash in the middle of a write:** The checksum exposes the torn record, and replay stops there. A restart takes about a minute, mostly to rebuild the index.
6. **Compaction against an overwrite:** The overwrite wins. The compare-and-set fails for compaction, and its copy becomes dead data.
7. **A deleted key coming back:** An older put can outlive the tombstone. The `stale_copies` count stops that.
8. **Locks:** One log writer, locks per index shard, and reference counts on segments.
9. **Full disk:** The store slows writes, then rejects puts with `NoSpace`, and keeps serving reads. It still accepts deletes from a reserved space.
10. **Crash testing:** Run random operations against the store and a plain in-memory map. A fake file layer drops unsynced bytes and tears writes. After each crash, every synced write must be present. The store must also equal the map as it stood after some prefix of the writes.
11. **Growth beyond one machine:** Split keys by hash across machines and replicate each shard. Offer this only when asked. The related entry l064 covers it.

Answers to the practice variants:

- **Index does not fit, or 2 GB:** See deep dive 8. At 2 GB, filters and the block index take 1.8 GB. Drop the filter on the largest level and load block index pages on demand. The memtables must also shrink from 1 GB each to tens of megabytes each, because three full-size memtables would need 3 GB.
- **Memory first:** Still write each put to the log before returning. Evicting a cold value then drops a cached copy, once its memtable has been flushed.
- **Small values (100 bytes):** The data is about 100 GB, and the full index is more than half that size. I would use sorted segments with a sparse index and Bloom filters, and cache whole blocks.
- **Strict durability:** Call `fsync` before returning, and batch callers for about 1 ms (group commit). At 5,000 puts per second this is at most 1,000 `fsync` calls a second.

**What a strong answer shows at each level:**

The source gives no level for this question. These bars are coaching judgment for this bank.

- **Mid level:** The candidate draws memtable, segment files and compaction. Put, get and delete work, and tombstones appear.
- **Senior:** The candidate does the index arithmetic without a prompt. They explain the log and the loss window, compare compaction styles with numbers, and rebuild the index after a restart.
- **Staff:** The candidate finds the capacity conflict at the start. They see that a full index changes what compaction is for. They show that deletes and compaction stay correct across crashes, and they budget I/O and the file count. They stay on one machine until asked to leave it.

**Plan for the 60 minutes:** Spend 5 minutes on questions, 7 on arithmetic, 8 on the API and file formats, 12 on the read and write paths, 18 on compaction and recovery, and 10 on failures and range queries. Do not discuss Raft or sharding unless the interviewer asks. Before the round, practice drawing the memtable, segment and compaction loop from memory, and read the LevelDB or RocksDB architecture overview.
