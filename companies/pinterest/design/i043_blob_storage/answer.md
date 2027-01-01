# i043 answer: Design blob storage with upload, download and delete

**Short version:** I split the system into a small, strongly consistent index and a large, append-only byte store. An upload writes the bytes to three zones first and then commits one index row, and that commit makes the object visible. A download reads the row and then the bytes. A delete changes only the row, and a background process reclaims the bytes later. Fresh data has three copies, and older data is erasure coded to cut cost.

**Plan for 45 minutes:** Spend 5 minutes on questions, 5 on scale and API, 5 on the data model and 10 on the diagram with the three request paths. Spend 15 on deep dives and 5 on failures. If the interviewer gives no direction, go deep on the commit order, erasure coding and garbage collection.

## **Clarify:**

| Question | Answer that I assume | Why it matters |
|---|---|---|
| How large are the objects? | 1 MB mean, 100 KB median, 5 TB maximum | Small objects need packing, and large ones need multipart upload. |
| What is the read to write ratio? | 10 to 1 at the store | It sets the frontend count and the caching plan. |
| Can an object change in place? | No, an overwrite is a new version | Immutable bytes make caching, repair and retries simple. |
| Is read after write required? | Yes, also after a delete | It forces one ordered writer per key in the index. |
| Do we need listing or versions? | Not now, but probably later | It affects how the index is partitioned. |
| How fast must a delete be? | Hidden at once, and unreadable even from the raw disks within 30 days | It lets the space be reclaimed later in the background. |
| How many regions? | One region with three zones | It keeps the commit path short. |

**Not in scope:** Image resizing, search, billing and a file sync client belong to other services.

## **Scale:**

All inputs are assumptions from the question file, and one year means 365 days.

| Quantity | Arithmetic | Result |
|---|---|---|
| Uploads | 500M / 86,400 s | about 5.8K per second, 17.4K at peak |
| Downloads | 5B / 86,400 s | about 58K per second, 174K at peak |
| Deletes | 50M / 86,400 s | about 580 per second |
| Peak bytes in | 17.4K x 1 MB | 17.4 GB/s, or about 139 Gbps |
| Peak bytes out | 174K x 1 MB | 174 GB/s, or about 1.4 Tbps |
| New data | 500M x 1 MB | 500 TB per day, 182.5 PB per year before deletes |
| Raw disk with three copies | 182.5 PB x 3 | about 548 PB per year |
| Raw disk with 9 + 6 erasure coding | 182.5 PB x 15/9 | about 304 PB per year |
| Disks at 70% full, 20 TB each | 304 PB / 0.7 / 20 TB | about 21,700 disks |
| Storage nodes with 36 disks each | 21,700 / 36 | about 600 nodes |
| Index rows | 182.5B x 500 bytes | about 91 TB per year, 274 TB with three copies |
| Index shards by size | 91 TB / 500 GB | about 183 |
| Index shards by load | (174K + 17.4K + 1.7K) / 5K per second | about 39 |
| Frontends | (174 + 3 x 17.4) GB/s sent / 1.9 GB/s usable on a 25 Gbps card | about 119, or 180 so that two zones can carry the peak |

**Conclusions:**

- Disk is the main cost. Erasure coding saves about 243 PB of raw disk per year, so it is worth its complexity.
- The index is about 0.05% of the data size. It can live on fast SSDs with a costly, strict protocol.
- Index size sets the shard count, and request rate does not. I would start with 256 shards.
- The average disk sees only 174K / 21,700, or about 8 reads per second at peak. A hard disk can serve roughly 100 random reads per second, so the real risk is a hot spot and not the average.
- A frontend sends each uploaded byte three times, once to each copy. That adds 52 GB/s to the 174 GB/s of downloads, so uploads count in the frontend plan.

## **API:**

```
PUT /{bucket}/{key}
  Content-Length: 1048576
  x-checksum-crc32c: <client checksum>
  If-None-Match: *            (optional, create only)
  -> 200 { etag, version }    409 on a conflict with a concurrent request
                              412 if the condition fails

GET /{bucket}/{key}           Range: bytes=0-65535 (optional)
  -> 200 or 206 with bytes, ETag    404 if absent or deleted

HEAD /{bucket}/{key}          -> metadata only

DELETE /{bucket}/{key}        If-Match: <etag> (optional)
  -> 204, also when the object is already gone    412 if the ETag differs

Multipart, for large objects:
POST /{bucket}/{key}?uploads                    -> { upload_id }
PUT  /{bucket}/{key}?upload_id=U&part=7         -> { part_etag }
POST /{bucket}/{key}?upload_id=U  [part, etag]  -> { etag, version }
DELETE /{bucket}/{key}?upload_id=U              -> 204 (abort)
```

**Retries:** All three basic calls can be repeated. One danger remains. A delayed retry of DELETE can remove an object that somebody uploaded in the meantime. `If-Match` closes that gap, because the retry then names the version that it meant to delete.

**Signed URLs:** An application server can sign a URL for one method, one key and a short time. Its users then move bytes directly to and from the store, and the application servers never carry them.

## **Data model:**

**Object row (index, strongly consistent):**

| Field | Example | Note |
|---|---|---|
| bucket, key, version | `pins`, `img/42.jpg`, 1807 | Primary key. Newest version sorts first. The shard leader assigns the version at commit. |
| state | LIVE or DELETED | The newest row decides what a reader sees. |
| size, etag, checksum, content type | 1 MB, ... | The service returns these on HEAD. |
| segments | list of (extent_id, offset, length) | One entry for a small object, and many for a large one |
| wrapped data key | 32 bytes plus overhead | It decrypts this object's bytes and is stored nowhere else. |
| created_at, purge_after | time | `purge_after` is set on delete or overwrite. |

**Bucket row:** It holds the owner, access policy, quota and default retention. Frontends cache it for a few seconds.

**Upload session row:** It holds upload_id, the target key, the wrapped data key, the expiry and the finished parts with their segments. The complete call copies the wrapped key into the object row and then erases it from this row, so a finished object keeps its key only in the index row.

**Extent row (placement service):** An extent is an append-only file of about 1 GB that holds many objects. The row stores its state (OPEN, SEALED or CODED), its length and the disks that hold its copies or fragments. One year of data gives about 182.5M extents. At 500 bytes each, that is about 91 GB, so a small replicated database can hold it.

**Record inside an extent:** Each record has a header with the blob ID, bucket, key, write time, length and checksum, followed by the bytes. The header lets a cleaner find the owner of any record.

**Why there are two levels:** The object row points to an extent, and the extent row points to disks. When a disk dies, repair updates one extent row and leaves the object rows alone. An average 1 GB extent holds about 1,000 objects, so this saves about 1,000 index writes for each repaired extent.

## **Architecture:**

```
          client (signed URL)            CDN for public reads
                 |                              |
                 +--------------+---------------+
                                v
                        load balancer
                                |
                 +--------------v---------------+
                 |  Frontends (stateless)       |
                 |  auth, throttle, checksum,   |
                 |  stream bytes, cache hot data|
                 +---+-----------+----------+---+
         commit,     |           |          |  append / read
         lookup      v           |          v
     +------------------+        |   +---------------------------+
     | Index            |        |   | Storage nodes             |
     | range shards,    |        |   | zone A | zone B | zone C  |
     | Raft over 3 zones|        |   | append-only extents       |
     +--------+---------+        |   +-------------^-------------+
              |                  v                 |
              |        +--------------------+      |
              |        | Placement service  |------+
              |        | extent map, health |
              |        +---------^----------+
              v                  |
     +-------------------------------------------+
     | Background: erasure coder, repair,        |
     | scrubber, purger, compactor, orphan sweep |
     +-------------------------------------------+
```

**Upload path:**

1. The frontend checks the signature, the bucket policy and the quota.
2. It picks an open extent. The placement service gives each frontend a set of open extents in advance, so this step needs no network call.
3. It streams the bytes to three storage nodes in three zones and computes the checksum as they pass. Each node appends the record, flushes it to stable storage and replies.
4. When all three nodes have replied and the checksum matches, the frontend sends the object row to the index shard.
5. The shard leader checks the condition headers, assigns the version and commits through Raft. The object is now visible.
6. The frontend returns 200. An older version, if any, gets a `purge_after` time in the same transaction.

**Download path:**

1. The frontend checks access and reads the newest row for the key from the shard leader. A missing or DELETED row gives 404.
2. It finds the disks for the extent. This mapping changes rarely, so the frontend caches it.
3. It reads only the needed byte range from the nearest healthy copy or fragment, verifies the checksum and streams the bytes.
4. If the node is slow, the frontend starts a second read elsewhere. If data is damaged or missing, it uses another copy or rebuilds the range from other fragments.

**Delete path:**

1. The shard leader commits a new row with state DELETED and sets `purge_after` on the old version.
2. The service returns 204. Every later read goes through the same leader, so it returns 404.
3. Background work reclaims the bytes. Deep dive 4 covers it.

## **Deep dives:**

### 1. Commit order and crashes

The rule is that bytes come first and the index row comes last. The index must never point to bytes that are not durable.

| Crash point | State | Result |
|---|---|---|
| During the byte writes | Partial records and no row | The object does not exist. The sweeper removes the bytes. |
| After the bytes, before the commit | Durable bytes and no row | This is the same case. The client sees an error and retries. |
| During the commit | The outcome is unknown to the client | The client retries. If both attempts commit, the later one wins with the same content. |
| After the commit, before the reply | The object is visible | A retry is harmless when no other writer uses the key. With other writers, the client should send a condition header. |

The opposite order would create a visible object whose bytes might be missing. That is data loss from the client's view, while an orphan record only wastes space.

### 2. Small objects and extents

One file per object is a poor fit for 182.5B objects a year. The file system would need several disk reads to find each small file, and its own metadata would not fit in memory. Appending objects to large extents fixes this. The index already knows the exact offset, so a small read costs about one disk seek. Writes are sequential, which suits hard disks.

A slow or failed node must not block an open extent. The frontend asks the placement service to seal the extent at the last length that all three copies share. It then writes the record again to a new extent. Sealed extents never grow, so copies cannot drift apart.

### 3. Replication, erasure coding and durability

| | Three copies | Erasure coding, 9 data + 6 parity |
|---|---|---|
| Raw disk per byte | 3.0x | 1.67x |
| Survives | Loss of any 2 copies | Loss of any 6 fragments |
| Zone loss | Yes | Yes, with 5 fragments per zone and one more loss allowed |
| Write cost | One append per copy | Encode, then 15 fragment writes |
| Repair of 1 lost byte | Read 1 byte | Read 9 bytes |
| Good for | Fresh and hot data | Older data, which is most of the bytes |

**Plan:** New records go to three copies, because that gives a fast commit for objects of any size. After an extent is sealed, a worker encodes it into 15 fragments of about 111 MB, verifies them, updates the extent row and then drops the copies. If this takes one day, the extra copies cover only about 500 TB of new data.

I split the extent into contiguous fragments. A small object then usually sits inside one fragment, and a normal read touches one disk.

**Repair time:** A 20 TB disk at 70% full holds 14 TB. Its fragments belong to many extents, so all nodes can help. Repair reads 14 TB x 9 = 126 TB. If 600 nodes each give 100 MB/s, that is 60 GB/s, and repair takes about 35 minutes. At a 2% yearly failure rate, 21,700 disks give about 434 failures per year, or a little more than one per day. Repair is therefore normal daily work.

**Durability estimate:** Assume a slow 24-hour repair. One fragment is lost in that window with probability 0.02 / 365, or about 5.5 x 10^-5. Data loss needs 7 of 15 losses. The chance is about 6,435 x (5.5 x 10^-5)^7, or roughly 10^-26 per window for one extent. The first day on three copies is the weaker phase. All three disks must fail in that day, which has a chance of about (5.5 x 10^-5)^3, or 1.6 x 10^-13. Both numbers pass 11 nines if disks fail independently.

They do not always fail independently. Shared racks, bad disk batches, software bugs and wrong deletes cause real losses. I would protect against those with spread placement, slow rollouts, checksum scrubbing and a delay before any physical delete.

### 4. Delete and garbage collection

A delete is one index write, but the bytes sit in the middle of a 1 GB extent. Three background jobs handle them.

1. **Purger:** It finds versions whose `purge_after` has passed. It marks their records dead in the extent's counters and then removes the rows, which also destroys the wrapped data keys. A 7-day delay leaves time to undo a mistaken delete.
2. **Compactor:** When 25% of an extent is dead, it copies the live records to a new extent, updates each object row and retires the old extent.
3. **Orphan sweeper:** It reads record headers and looks up the owner of each one. A record with no index row and no upload session is an orphan.

**Compaction cost:** At 25% dead, the job rewrites 0.75 GB to free 0.25 GB, so it writes 3 bytes for each byte freed. Deletes free 50 TB per day, which gives 150 TB of rewrites per day, or about 1.7 GB/s before redundancy. That is acceptable background load. The estimate assumes that deletes cluster, so that some extents do reach 25%. If the 10% of deleted objects are spread evenly, most extents stop near 10% dead. I would then either accept about 10% of wasted disk or lower the threshold to 10%, which writes 9 bytes for each byte freed.

**Races that need care:**

- **Slow upload against the sweeper:** The bytes exist before the row, so they look like an orphan. A frontend must commit within 1 hour of the first append, and storage nodes sign that time into the reply. The index rejects older commits. The sweeper and the compactor leave uncommitted records alone for 24 hours. Multipart parts are safe because their session row points to them.
- **Compactor against an overwrite:** The compactor changes a row only if that version still points to the old location. If the check fails, it leaves the row alone.
- **Compactor against a reader:** A reader may hold the old location. The retired extent stays on disk for 24 hours, and a reader that finds it missing looks up the row again.
- **Wrong counters:** The dead-byte counter only chooses which extents to clean. Before removing an extent, the compactor checks every record against the index, which is the source of truth.

**The 30-day promise:** Compaction cannot give this promise, because many extents never reach 25% dead. Rewriting every extent that holds one old dead record would cost too much. After a year there are 182.5M extents, and 50M random deletes a day would touch about a quarter of them daily. Rewriting each touched extent within 21 days means about 7 PB of writes per day, or roughly 50 times the load above.

I use the data key for the promise. The purger removes the row and its wrapped key on day 7. Index logs and backups are kept for at most 21 days, so the last copy of the key is gone by day 28. The bytes that remain on disk are then unreadable, and compaction reclaims the space later. If a contract requires physical erasure, that tenant gets its own extents, and only those are rewritten on a deadline.

### 5. Large uploads

One long request would restart from zero after any network error. Multipart upload splits the object into parts, for example 64 MB each. The client sends parts in parallel and repeats only the failed ones. A single PUT is limited to 5 GB, so anything larger must use parts. With at most 10,000 parts, a 5 TB object needs parts of at least 500 MB.

Each part is stored like a small object, and its location goes in the session row. The complete call checks the list of parts and commits one object row with all the segments. No bytes are copied. Sessions expire after 7 days, and their parts then become garbage.

A 100 GB upload at 64 MB has about 1,560 parts. At 1 Gbps it needs at least 800 seconds, and one failed part costs about half a second of repeated transfer.

### 6. Index partitioning and consistency

**Partition choice:** Hashing the name would spread load evenly, and it serves all three required calls. Range partitions over (bucket, key) also keep neighbors together, so listing by prefix stays cheap to add. Changing this choice later means moving the whole index, so I choose ranges. I would say aloud that hashing is the simpler answer if listing is ruled out.

**Hot ranges:** Keys that start with a date put all new writes on the last shard. The index splits shards by load as well as by size, but a split does not help when every write goes to the end. I would advise clients to start such keys with a short hash.

**Consistency:** One Raft leader orders all changes to a key. The leader serves reads under a lease, so a read after a successful PUT or DELETE sees it. If a leader dies, a new one takes over within seconds. Requests for its shards wait or retry during that time.

### 7. Hot objects and caching

One viral image can send all its reads to one disk. The CDN takes most public reads first. Frontends then keep hot bytes in memory and on SSD under (bucket, key, version). Those bytes never change, so this cache cannot be stale. The frontend still reads the index row, which preserves the rule for deletes. Many misses for one object at the same moment are merged into one disk read. For a private object that stays hot, the placement service adds extra full copies of its extent.

The CDN is the weak point for deletes. A delete sends a purge to the CDN, and the maximum age is short for content that may be removed. Versioned URLs help with overwrites, but they do not replace the purge.

### 8. Security and tenants

- Data is encrypted in transit. At rest, each object has its own data key, which is wrapped by a bucket key in a key service. The wrapped key lives only in the index row.
- A signed URL fixes the method, key, expiry and size limit.
- Each tenant has limits on requests per second, bytes per second and stored bytes. Frontends enforce them before any disk work, and each index shard has a fair queue per tenant.
- Deduplication across tenants is off. It can reveal that another tenant holds the same file, and it makes deletes harder.

## **Trade-offs:**

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Metadata and bytes | Separate systems | One database for both | They differ by about 2,000 times in size and need different hardware. |
| Commit order | Bytes, then row | Row, then bytes | A crash leaves garbage and never a broken object. |
| Fresh data | Three copies | Erasure code at once | Commits are fast, and small objects need no padding. |
| Older data | 9 + 6 coding | Three copies | It saves 44% of raw disk but makes repair and degraded reads cost more. |
| Write reply | Wait for all three copies | Wait for two of three | The seal rule limits the delay, and all copies stay identical. |
| Index partition | Range | Hash | Listing stays possible, but sequential keys become a client concern. |
| Delete | Mark, then compact | Erase in place | Extents stay append-only, and mistakes can be undone. |
| Byte path | Through frontends | Client to storage nodes | It hides the layout and enforces access, at the cost of extra network capacity. |

**What I would cut first:** A first version can keep three copies everywhere and skip erasure coding. The extent row already hides the format, so coding can arrive later without touching the API or the object rows.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Disk or node loss | Some copies or fragments are missing | Read from others. Repair the extents with the least remaining protection first. |
| Zone loss | One third of the capacity is gone | Two zones hold 10 of 15 fragments and a Raft majority. New extents keep three copies across the two zones that remain. |
| Index leader loss | Its shards pause for a few seconds | Raft elects a new leader. Clients retry with random delay. |
| Placement service down | No new extents can be opened | Reads use the cached map. Uploads continue on extents that frontends already hold. |
| Silent corruption | A checksum does not match | Use another copy, repair it and count the event. A scrubber reads every disk about every two weeks. |
| Repair storm | Repair traffic slows users | Limit repair bandwidth, and wait about 15 minutes before repairing a node that may only be restarting. |
| Bug in the cleaner | Live data could be deleted | Dry-run mode, a rate limit, the 24-hour hold and one stop switch for all physical deletes |
| Disks fill up | Uploads fail | Alert at 70%, and stop placement on nodes above 85%. |

**Scrub load:** Reading 14 TB in 14 days needs about 12 MB/s per disk, which is a small part of its sequential speed.

**What I would watch:**

- Success rate and p50 and p99 latency for each operation, measured to the first byte for downloads
- The count of extents with fewer fragments than planned, and the age of the oldest one
- Checksum failures per petabyte scanned
- Lag of the erasure coder, purger, compactor and sweeper
- Load of the hottest index shard and disk against the average
- A canary client that uploads, reads, deletes and reads again every minute in each zone

**Audit:** A daily job samples object rows and checks that the bytes exist and match. This tests the durability claim directly, and the formula cannot.

## **Follow-ups:**

**1. How do you handle a 100 GB upload?** Use multipart upload. Deep dive 5 gives the part count and the retry cost.

**2. How do you store billions of small images?** Pack them into 1 GB extents and keep the exact offset in the index. Each read then costs about one seek.

**3. Replication or erasure coding?** Use both. Fresh data has three copies, and sealed extents move to 9 + 6 coding. The saving is about 243 PB of raw disk per year here.

**4. When is a delete final?** The object is hidden at the index commit. The purger destroys the object's data key after 7 days, and the last backup of that key expires by day 28. The bytes are unreadable from then on. Compaction frees the disk space later, with no fixed date.

**5. What if a crash separates the bytes from the row?** The bytes become an orphan, and the sweeper removes them after 24 hours. No reader ever sees a partial object.

**6. What if one blob goes viral?** The CDN, the frontend cache and merged misses absorb it. Extra full copies help when the reads cannot be cached at the edge.

**7. How do you add listing and versions?** The index is already sorted by (bucket, key, version). A list call scans a range and returns a token with the last key. It skips old versions and deleted keys. Versioning means that `purge_after` stays empty until a lifecycle rule sets it.

**8. How do you survive a region loss?** Copy committed objects to a second region from the index change log. Asynchronous copying keeps uploads fast, but a sudden loss can drop the last seconds or minutes of writes. Synchronous copying removes that loss and adds a cross-region round trip to every upload. Deletes must travel in the same ordered log, or a deleted object could return.

**9. How do you detect silent corruption?** The client sends a checksum, the frontend checks it, the storage nodes store it, and every full read verifies it. Records keep a checksum for each 64 KB block, so a range read can verify only what it touches.

**10. How do you isolate tenants?** Limits at the frontend and fair queues at the index come first. Extents mix tenants, so one tenant's data also spreads over many disks.

**11. How do you handle very slow clients?** A slow client can hold a frontend connection for minutes. Frontends use bounded buffers and minimum transfer rates, and they write to storage in chunks.

## **What a strong answer shows at each level:**

The report has no level tag. This guide is my own judgment.

- **Mid-level:** The candidate separates metadata from bytes and walks through all three operations. The candidate explains why three copies in three zones are needed, and names multipart upload.
- **Senior:** The candidate leads with numbers and uses them to choose the design. The commit order, crash table, small-object packing and erasure coding cost are exact. The candidate raises garbage collection without a prompt.
- **Staff:** The candidate finds the races between cleanup, uploads and compaction. The candidate explains why the durability formula is not enough, limits the damage from a faulty cleaner, and says what to leave out of the first version.

**Mistakes to avoid:**

- Do not put S3 in the diagram. S3 is the system that you were asked to design.
- Do not stop at boxes. The reported candidate described the design broadly, so prepare two areas in depth.
- Do not say "eventually deleted" without the steps and a time limit.
- Do not claim read after write while a CDN serves the reads. State where the promise holds.
- Do not quote 11 nines without a repair time and a failure rate.
