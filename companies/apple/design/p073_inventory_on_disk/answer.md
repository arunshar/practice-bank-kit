# p073: Answer

**Short version:** A disk seek is the scarce resource, so I count seeks before I count bytes. I store rows in an LSM tree, which turns updates into sequential writes. The sparse index and Bloom filters stay in RAM, so a cold lookup costs about one seek. Updates commit in groups to a write-ahead log on its own pair of disks. The remaining RAM holds hot rows. After a restart I reload that cache before I accept full traffic, because the disks cannot carry the peak load with an empty cache.

All sizes and rates are practice assumptions from question.md. A load test on the real disks must confirm them.

**Clarify:**

| Question | Assumed answer | What a different answer changes |
|---|---|---|
| How many rows, and how large? | 100 million rows of 200 bytes, or 20 GB. | If all rows fit in RAM, a log plus snapshots is enough. |
| How much RAM? | 1 GB for the service. | It sets the hit rate, and the hit rate decides whether the disks survive. |
| How many disks? | Four, used as two mirrored pairs. | With one disk, the log and the data compete for one disk head. |
| What is the mix of reads and updates? | 240 lookups and 160 updates per second at peak. | A load of mostly reads favors a B+ tree. |
| Are updates conditional? | Yes. A reservation must check stock first. | Blind writes would skip the read completely. |
| Can we lose an acknowledged update? | No. | If losing one second is fine, the log can sync once per second. |
| How skewed is the traffic? | A Zipf curve with exponent 1. | Uniform traffic would make the row cache almost useless. |
| Which queries exist? | One item at one location, or at all its locations. | Large range reports need a different layout or a copy of the data. |

**Scale:**

*The disk budget*

- **One random read:** The seek takes about 8.3 ms, and half a rotation at 7,200 RPM takes 4.2 ms. The total is 12.5 ms, so one disk does about 80 random reads per second.
- **The data pair:** Either mirror member can serve a read, so the pair gives 2 x 80 = 160 random reads per second.
- **Sequential speed:** One disk moves 150 MB/s. A full scan of 20 GB takes 20,000 / 150 = 133 seconds.
- **Log syncs:** One rotation takes 8.3 ms, so a disk can finish at most about 120 log syncs per second. One sync per update cannot carry 160 updates per second. Group commit is required.

*Cold reads at peak*

- **Requests that need a row:** 240 lookups + 160 conditional updates = 400 per second.
- **Cache hit rate:** The row cache is 400 MB. A row with overhead takes 264 bytes, so it holds about 1.5 million rows, or 1.5% of the table. The ideal hit rate under the Zipf assumption is (ln 1.515M + 0.577) / (ln 100M + 0.577) = 14.8 / 19.0 = 78%. A real cache will do slightly worse.
- **Disk reads:** 400 x 22% x 1.05 = 92 per second. The 1.05 covers Bloom filter mistakes. The data pair is 92 / 160 = 58% busy.
- **Latency:** A simple M/M/1 queue model gives a mean of 12.5 / (1 - 0.58) = 30 ms and a p99 of about 136 ms for cold reads. Compaction takes about 10% more disk time while it runs, and the p99 then rises to about 180 ms.
- **Danger line:** The disks saturate when 400 x miss rate x 1.05 reaches 160. That happens at a hit rate of 62%.

*Writes*

- **New data:** Each update writes a 200-byte row and a 100-byte operation record. At peak this is 160 x 300 = 48 KB/s. A 64 MB memtable fills in 1,333 seconds, or 22 minutes.
- **Compaction:** Rows are rewritten about 26 times at most: once at the flush, about 9 times into L1 and about 16 times into L2. That is 32 KB/s x 26 = 0.8 MB/s of writes, plus about the same amount of reads.
- **Operation history:** 64 updates per second on average x 86,400 = 5.5 million records per day, or 553 MB. Seven days take 3.9 GB, and a year takes about 202 GB.

*RAM budget*

| Use | Size | How I got it |
|---|---|---|
| Bloom filters for rows | 134 MB | 107 million entries x 10 bits, for about 1% false positives |
| Sparse index for rows | 42 MB | 1.3 million blocks of 16 KB x 32 bytes |
| Filters and index for operations | 56 MB | Seven days of records |
| Two memtables | 192 MB | 2 x 64 MB x 1.5 for overhead |
| Row cache | 400 MB | The largest share goes to hot rows |
| Compaction buffers | 16 MB | About eight buffers of 2 MB |
| Connections and threads | 50 MB | Estimate |
| **Total** | **890 MB** | This leaves 110 MB spare. |

**API:**

```text
GET  /v1/items/{item}/locations/{loc}
  -> 200 {on_hand, reserved, available, version} | 404

GET  /v1/items/{item}/locations?cursor=...
  -> 200 {rows[], next_cursor}

POST /v1/operations
  {op_id, type, lines: [{item, loc, qty}], reservation_id?, hold_seconds?}
  type = RESERVE | CONFIRM | RELEASE | RECEIVE | ADJUST
  -> 200 {op_id, result, versions[]}
   | 409 insufficient_stock | 409 op_id_reused_with_other_body
   | 410 op_id_too_old      | 503 overloaded, retry_after
```

- **Changes are deltas:** A caller sends "reserve 3". A caller never sends "set stock to 2", because two such calls would erase each other.
- **Safe retries:** The client creates `op_id` as a date plus a random ID. The service stores the result under that ID, so a retry returns the first result.
- **Multi-line orders:** All lines succeed or fail together. This is simple on one machine, because one log record covers the whole operation.

**Data model:**

| Record | Key | Value |
|---|---|---|
| Stock row | (item, location) | on_hand, reserved, version, small attributes, checksum |
| Operation | (day, op_id) | type, lines, result, body hash, reservation state |
| Hold expiry | (expiry minute, op_id) | empty |

- **Key order:** The item comes first in the key, so all locations of one item sit next to each other on disk. One 16 KB block holds about 80 rows.
- **Available stock:** The service computes `available = on_hand - reserved`. It never stores that number, so the values cannot disagree.
- **Large attributes:** Descriptions and images live elsewhere. Small rows make the cache and compaction cheaper.
- **Expired holds:** A sweeper reads one minute of the expiry keys as a short sequential scan. It releases each hold through the normal update path.

**Architecture:**

```text
            clients
               |
     +---------v----------+
     | API + admission    |  limits cold reads in flight
     +----+----------+----+
     read |          | update
     +----v----------v----+      +--------------------+
     | row cache 400 MB   |      | per-key locks      |
     | memtables 2 x 64MB |<---->| check, then apply  |
     | filters + index    |      +---------+----------+
     +----+----------+----+                | group commit
    miss  |          | flush       +-------v--------+
     +----v----------v----+        | disks 1 + 2    |
     | disks 3 + 4        |        | mirrored log   |
     | mirrored segments  |        | append only    |
     | L0 -> L1 -> L2     |        +----------------+
     | ops by day, archive|
     +--------------------+
```

The log has its own disks so that its head stays on the current track. A shared head would move away for each cold read, and every commit would then pay for a seek.

*Read path*

1. Look in the row cache, and then in the two memtables.
2. Check the Bloom filter of each segment from newest to oldest. There are at most six sorted runs: four in L0, one in L1 and one in L2.
3. Use the sparse index in RAM to find the exact 16 KB block, and read that block once.
4. Verify the block checksum. If it fails, read the other mirror copy and repair the bad one.
5. Put the row into the cache. Requests that miss on the same row share one disk read.

*Write path*

1. Look up `op_id`. If it exists, return the stored result. For a new ID the filters almost always answer "absent" with no disk read.
2. Bring every needed row into RAM before taking any lock.
3. Lock `op_id` and the row keys in sorted order, so two copies of one request cannot both run. Check `op_id` again. If a row was evicted, unlock, reload it and try again. Then check the stock.
4. Append one log record with the new rows and the result. Update the memtable and the cache, and then release the locks.
5. Reply only after the sync that covers this log record has finished on both log disks.

**Deep dives:**

*1. LSM tree or B+ tree*

People often say that an LSM tree wins because its writes need no read. That reason fails here, because a reservation must read the stock first. Both designs pay the same cold read, so the write-back decides the choice.

| Design | Cold read | Cost of writing back | Result at this load |
|---|---|---|---|
| B+ tree, updated in place | About 1 seek with inner pages in RAM | A random page write on both mirror members | Overloaded |
| LSM tree | About 1 seek with filters and index in RAM | Sequential merges at about 1.6 MB/s in total | Fits |
| Segmented files with a hash index | 1 seek | Sequential writes | The index needs every key in RAM. 100 million keys x 32 bytes = 3.2 GB, so it does not fit. |

Here is the B+ tree arithmetic. Suppose the buffer pool merges half of the 160 page writes per second. Each mirror member then does 80 random writes, plus 46 reads. That is 126 operations per second on a disk that can do about 80. Sorting the writes by position helps, but it leaves little margin.

*2. Block size*

A seek costs 12.5 ms, and a 16 KB transfer costs only 0.1 ms. Larger blocks therefore add almost no read time, and they shrink the index. Blocks of 4 KB would need about 167 MB of index. Blocks of 16 KB need 42 MB. The cache still stores single rows, because one popular row should not bring 80 unpopular neighbors into RAM.

*3. Group commit*

While one sync runs, new log records collect in a buffer. The next sync writes all of them. At about 100 syncs per second, the peak of 160 updates gives fewer than two updates per sync. The batch grows by itself when load grows, so the update rate can rise far above 120 per second. An update waits about one and a half syncs, or roughly 15 ms.

The log file is allocated in advance, so a sync does not also write file metadata. The disk write cache must be off, or each sync must force it to flush. Otherwise the disk may acknowledge data that a power cut destroys.

*4. Concurrency and what callers see*

- **No lock during a sync:** The key lock covers only memory work. A hot item can therefore change many times inside one sync.
- **Order:** Log order equals commit order for each key. If a later update depends on an earlier one, it can never become durable without it.
- **Reads:** A row may be in memory before its log record is durable. A lookup of such a row waits for that sync, so no caller sees stock that a crash could undo.
- **Cache fills:** A slow disk read must not overwrite a newer row in the cache. The fill compares versions and keeps the higher one.
- **Result:** Operations on one item and location behave as if they ran one at a time. A listing across many locations is correct per row, but it may mix moments in time.

*5. Crash recovery*

1. Read the manifest, which lists the live segments. Each manifest change is written to a new file, synced and then renamed.
2. Load the filters and indexes, which take about 230 MB. This takes a few seconds.
3. Load the latest snapshot of the row cache, and then replay the log on top of it.
4. Stop the replay at the first record in the log tail with a bad length or checksum. That record was never acknowledged. A bad record in the middle is corruption, so read the other mirror copy.

At most two memtables need replay. The log since the last flush is about 150 MB, so reading it takes about one second. Segments are never changed in place, so a crash cannot leave a half-written page in old data.

*6. The empty cache after a restart*

With an empty cache, 400 requests per second need 400 disk reads, and the disks can do 160. The queue would grow until every request timed out. This is the most dangerous moment for the whole service.

- **Slow fix:** Loading 1.5 million hot rows with random reads takes 1.5M / 160 = 9,500 seconds, or 2.6 hours.
- **Better fix:** One sequential scan of all 20 GB takes 133 seconds and can pick up every hot row on the way.
- **Best fix:** Each memtable flush also saves the cached rows, about 300 MB, as one sequential file. Reading it back takes about two seconds. The log is kept from the start of that snapshot, so the replay corrects any stale row.

*7. Compaction and growth*

- **Large chunks:** Merges read and write 2 MB at a time. The 13 ms transfer then justifies the 12.5 ms seek.
- **Speed limit:** Merges run at 10 MB/s in total, which costs each data disk about 10% of its time. At peak they run about 16% of the time.
- **Priority:** Cold reads go first. If L0 grows past four runs, merges get more disk time. If it still grows, the service slows new updates.
- **Operations by day:** Each day has its own segments. The date inside `op_id` means that a lookup checks only one day. Small runs merge in groups of four, and a closed day becomes one run.
- **Archive:** After seven days, a day moves to compressed files as one unit. Nobody has to delete records one by one.
- **Reindexing:** Every merge builds a new index and a new filter for its output. A new block size or row format therefore rolls out through normal merges.
- **Outer tracks:** Live data uses under 1% of a 4 TB disk. I would place it in one small partition at the outer edge, where seeks are short and transfer is fastest. I treat the gain as spare capacity until a test measures it.

**Trade-offs:**

| Choice | What it gives | What it costs |
|---|---|---|
| LSM tree | Updates cause no random writes | Merges run in the background, and rows are rewritten up to 26 times |
| Separate log disks | Commits never wait behind cold reads | Two disks add no read capacity |
| Group commit | It removes the limit of 120 updates per second | Each update waits about 15 ms |
| Filter on the largest level | An absent key costs no disk read | It takes 125 MB. It is the first thing I would drop, because most requested keys exist. |
| Row cache | It holds many more hot rows than a block cache | It does not help listings across locations |
| Direct IO, without the OS page cache | Data is not cached twice, and memory use is predictable | The service must manage its own buffers |
| Reads wait for durability | A caller never sees stock that can vanish | A lookup of a just-changed row may wait for a sync |

An existing engine such as RocksDB already provides the segments, filters, merges and log. In a real project I would configure one and build only the inventory rules, the admission control and the cache snapshot.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Power loss | The unsynced log tail is lost, and it was never acknowledged. | Replay the log, load the snapshot, and then open traffic. |
| A log sync returns an error | The state of the unsynced data is unknown. | Stop the process and recover from the log. Never retry the sync and assume success. |
| One log disk fails | Commits continue on the other disk with no second copy. | Alert at once and replace the disk. |
| One data disk fails | Read capacity falls from 160 to 80 per second. | Shed low-priority cold reads and rebuild. |
| Hit rate falls | The disk queue grows without limit below about 62%. | Admission control returns 503 early for cold requests, while hot requests still work. |
| Disk space runs low | A merge cannot write its output. | Keep free space for a full copy of the live data, and alert early. |
| Bad block | The checksum fails. | Read the mirror copy. A slow weekly scrub finds bad blocks early. |

- **Alert on:** cold reads per second against capacity, row cache hit rate, disk queue depth, log sync p99, number of L0 runs, free space, and the state of both mirrors.
- **Business check:** `reserved` must equal the sum of open reservations, and `available` must never be negative. A slow nightly scan checks both.
- **Backup:** Mirroring does not protect against a software bug or a lost machine. Copy the immutable segments and the closed log files to another site.
- **Crash test:** Kill the process and cut the power at random points under load. Then check that every acknowledged operation is present exactly once.

**Follow-ups:**

1. **Which layout and index?** I choose the LSM tree with a sparse index in RAM. Deep dive 1 shows that a B+ tree runs out of random IO at this update rate.
2. **How do you limit random reads?** The filters rule out segments, the sparse index names the exact block, and the row cache removes about 78% of the disk lookups. A cold row costs about one seek.
3. **How are writes durable?** One log record covers one operation. Group commit syncs it to both log disks before the reply. Recovery loads the snapshot and replays the log.
4. **What goes in the cache?** Filters and the sparse index come first, because each cold lookup would need extra seeks without them. All remaining RAM goes to hot rows. An admission filter keeps one-time lookups from pushing out popular rows.
5. **What consistency do callers see?** Each row is linearizable, and a multi-line operation is atomic. A listing is not a snapshot.
6. **How does it age?** Merges remove old row versions, daily segments expire as whole units, and history moves to the archive.
7. **What happens after a restart?** The cache snapshot loads in about two seconds, and the log replay fixes stale rows. Admission control stays strict until the hit rate recovers.
8. **What if one item gets 1,000 updates per second?** The row is already in RAM, so the disks do no extra reads. About ten updates share each sync. The key lock is short because it never covers disk work. If all updates are reservations, most fail quickly once stock is gone.
9. **What if RAM drops to 256 MB?**
   - I drop the L2 filter, use 64 KB blocks and shrink each memtable to 16 MB. I also keep operation filters for only two days.
   - About 110 MB remains for hot rows, which gives an ideal hit rate near 71%. That needs 400 x 29% x 1.05 = 122 cold reads per second, so the disks are 76% busy before any merge.
   - Smaller memtables also cause more merges. I would say plainly that the latency target is at risk, and ask for more disks or a lower peak.
10. **Can one data disk carry the peak?** No, by this arithmetic. The peak needs 92 cold reads per second, and one disk gives about 80. Shorter seeks on the outer tracks may close the gap, but I would plan to shed load. A third mirror member is the clean fix. Copying the 24 GB live partition takes about three minutes at full speed. Copying a whole 4 TB disk takes over seven hours.
11. **When does the B+ tree win?** It wins when updates are rare or when range scans dominate. Each data disk has about 80 - 46 = 34 operations per second left for page writes. Below that rate the B+ tree fits, and it needs no merges.
12. **How do you grow past one machine?** First ship the log to a standby, which gives failover. Wait for the standby before each reply if no acknowledged update may be lost. Then shard by item, so all locations of an item stay together. An order that spans shards needs a reservation on each shard and a release if one of them fails.

**What a strong answer shows at each level:**

- **Mid level:** The candidate knows that random IO is slow on a hard disk. The design has an index, a log and a cache, and the candidate can walk through one read and one write.
- **Senior:** The candidate computes seeks per second and finds two limits without help: about 160 random reads and about 120 syncs. The layout choice follows from those numbers. The answer covers group commit, conditional updates, retries and crash recovery.
- **Beyond senior:** The candidate sees that conditional updates remove the usual LSM advantage, and then finds the real reason to choose it. The candidate raises the empty cache after a restart and the loss of one mirror member. The candidate also says when the design stops working and suggests an existing engine.

**Forty-five-minute plan:** Spend 5 minutes on questions, 7 on the arithmetic, 10 on layout and the read path, and 10 on the write path and recovery. Use 8 minutes for caching and restart, and keep 5 for trade-offs and your own questions.
