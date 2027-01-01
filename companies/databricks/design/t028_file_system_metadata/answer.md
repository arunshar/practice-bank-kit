# t028 answer: Distributed file system metadata layer with strong consistency

**The design in four sentences:** Each directory has a permanent ID, and its children are rows under that ID in a strongly consistent database. File content is immutable, so a put uploads new chunks first and then switches one row in a transaction. A recursive delete removes one row to detach the tree and cleans up the rest later. The metadata servers hold no permanent state, so any of them can fail.

**Plan for a 60-minute round:** Spend 5 minutes on scope, 5 on scale, 10 on the API and tables, 10 on the put, get and list paths, and 25 on consistency, deletes, large files and failures. Keep 5 minutes for a summary.

**Clarify:**

Ask these questions first, and say the default that you will take.

1. **Does "strong" cover all clients, or only the writer?** I assume all clients. Any list that starts after a successful put must show it.
2. **What should happen when two people replace the same file?** I assume that the second one gets an error and decides what to do. The prompt rules out last-writer-wins.
3. **Can file content change in place?** I assume that it cannot. An update creates new content under the same name.
4. **Must a recursive delete be atomic to readers?** I assume yes for visibility and no for cleanup.
5. **Do we need rename?** It is not in the prompt. I will choose a schema that leaves room for it.
6. **How big are the files and the directories?** I assume files up to 5 TB and a few directories with millions of children.

**Scale:**

All inputs here are assumptions, because the prompt gives none.

| Quantity | Arithmetic | Result |
|---|---|---|
| Entry rows | 1.0 billion files + 0.1 billion directories | 1.1 billion |
| Entry storage | 1.1 billion x 300 bytes | 330 GB before replication |
| Chunk rows | about 1.3 per file x 1 billion | 1.3 billion |
| Chunk storage | 1.3 billion x 150 bytes | 195 GB before replication |
| Chunks in a 5 TB file | 5 x 10^12 / 67,108,864, rounded up | 74,506 |
| Chunk rows of that file | 74,506 x 150 bytes | about 11 MB |

The peak is 50,000 operations per second. I split it into 35,000 gets, 10,000 lists and 5,000 writes.

- **Path lookups:** Each operation resolves about 5 parent directories, so the peak is 50,000 x 5 = 250,000 parent lookups per second. The first path component is a hot row. This load needs a safe cache, which deep dive 3 covers.
- **Reads after a 95% cache hit rate:** Parents cost 12,500 reads. Gets cost 35,000 reads of the final entry. A list page of 100 entries is about 30 KB, which is 8 read units of 4 KB, so lists cost 80,000. The total is about 127,500 read units per second.
- **Writes:** I assume that 3,000 of the 5,000 writes are puts. One put costs about 10 write units, as counted under the write path, so puts need about 30,000 write units per second.
- **Partitions:** One DynamoDB partition serves up to 3,000 read units or 1,000 write units per second. That gives about 43 partitions for reads and 30 for puts, which is a modest table.
- **One big in-memory server:** A common HDFS estimate is 150 bytes of heap per object. Our 1.1 billion entries and 1.3 billion chunks would need about 360 GB of heap. That number argues for a partitioned store over a single namenode.

**API:**

```text
mkdir(path)                                   -> dir_id | ALREADY_EXISTS | PARENT_NOT_FOUND
list(path, limit, page_token)                 -> entries[], next_page_token
begin_put(path, size, checksum_type, request_id)
                                              -> upload_id, chunk_size, upload URLs (paged)
record_chunks(upload_id, [(chunk_num, length, checksum)])
commit_put(upload_id, expected)               -> file_id | CONFLICT(current_file_id)
get(path, range?, file_id?)                   -> file_id, size, chunk list with signed URLs (paged)
delete_file(path, expected_file_id)           -> OK | CONFLICT
delete_dir(path, recursive)                   -> OK | NOT_EMPTY
```

- **`expected`:** It is either `MUST_NOT_EXIST` or the `file_id` that the caller believes is current. The API has no blind overwrite, so no write is lost silently.
- **Why a `file_id` and not a version number:** Suppose that a file is deleted and created again. Its version number could return to 1, and a stale client could then overwrite the new file. A unique ID never repeats.
- **Bytes:** Clients send and fetch bytes directly from the blob store with signed URLs. The metadata service never carries file content.

**Data model:**

I choose DynamoDB as the concrete store. It offers strongly consistent reads within a region, conditional writes and multi-item transactions, and it replicates across zones. A range-partitioned SQL database such as Spanner or CockroachDB also fits, and the trade-off section says when I would switch.

| Table | Partition key | Sort key | Main fields |
|---|---|---|---|
| `entries` | `dir_id` of the parent | `name` | type (FILE or DIR), child `dir_id`, or `file_id`, `entry_id`, size, chunk size, chunk count, modified time |
| `dir_guard` | `dir_id#n` | none | state (ACTIVE or DELETING) |
| `files` | `file_id` | none | state (UPLOADING, COMMITTED or ABORTED), size, chunk size, expiry |
| `chunks` | `file_id` | `chunk_num` | blob key, length, checksum |
| `versions` | `entry_id` | commit time + `file_id` | size, author |
| `gc_queue` | shard number | eligible time + `file_id` | reason |
| `delete_jobs` | shard number | job ID | `dir_id`, lease owner, lease expiry, cursor |

- **Why the parent directory is the partition key:** All children of one directory sit together, sorted by name. A list is one range query, and a point lookup needs only the parent ID and the name.
- **Why an ID and not the full path:** With full paths as keys, a delete of `/a` must touch every row below it before the tree is gone. With IDs, the subtree hangs from one row. The cost is one lookup per path level.
- **Why `name` is the sort key:** It makes a name unique inside a directory. A key such as `type#name` would allow a file and a folder with the same name. The source also accepts a `file_id` as the sort key, because it helps with versions. I keep versions in their own table, so the main table can enforce unique names.
- **Why there is no secondary index:** The base table already supports strongly consistent queries. A Local Secondary Index on type would help a "folders only" list. However, it limits all items under one partition key to 10 GB, and I want directories to grow past that. A filter on type is enough here. A Global Secondary Index would be wrong for lists, because its reads are always eventually consistent.
- **What `dir_guard` does:** Every write into a directory checks this row in its transaction. It lets the cleaner close a directory to new children. It lives in its own table so that lists never read it. A `mkdir` transaction checks the parent's guard, inserts the new entry if the name is absent, and creates the new directory's guard row. A missing guard row counts as closed.

**Architecture:**

```text
                    metadata calls                      strong reads, transactions
  +--------+     +---------------+     +------------------+     +------------------------+
  | Client | --> | Load balancer | --> | Metadata servers | --> | Metadata database      |
  +--------+     +---------------+     | (no saved state, |     | (replicated in 3 zones)|
      |                                |  3 zones)        |     +------------------------+
      |                                +------------------+          ^             ^
      |  chunk bytes with signed URLs                                |             |
      v                                                      +--------------+ +----------+
  +------------+            delete old chunks                | Tree cleaner | | Blob GC  |
  | Blob store | <------------------------------------------ +--------------+ | workers  |
  +------------+                 (blob GC only)                               +----------+
```

*Write path for a put:*

1. The client calls `begin_put`. The server writes a `files` row in state UPLOADING with an expiry, and it returns upload URLs.
2. The client uploads chunks in parallel to keys such as `file_id/chunk_num`. It records the length and checksum of each chunk.
3. The client calls `commit_put`. The server checks that every chunk exists, resolves the path again and runs one transaction.
4. The server replies only after the transaction commits.

```text
transaction commit_put:
  check   dir_guard[dir_id#n].state == ACTIVE
  check   files[file_id].state == UPLOADING, then set COMMITTED
  check   entries[dir_id, name] is absent                (expected = MUST_NOT_EXIST)
          or type == FILE and its file_id == expected
          then point it to the new file_id
  insert  versions[entry_id, time#file_id]
```

DynamoDB charges two write units for each item of up to 1 KB in a transaction. The four items above cost 8 units, and the upload row and chunk rows add about 2 more. That is the source of the 10 units used under scale.

*Read path for a get:* The server resolves the parent directories and then reads the final entry with a strong read. That row already holds the size and chunk size. The server then returns signed URLs for the chunks that the client asked for.

*List path:* The server resolves the directory and runs a strongly consistent range query. The page token holds the `dir_id` and the last name. Each page resolves the path again, so a page after a delete returns NOT_FOUND.

**Deep dives:**

**1. Why a list is correct right away:**

- The put changes the same row that the list reads. There is no second copy to update, so nothing can lag behind.
- The put replies after its transaction commits. A list that starts later uses strong reads, so it must see that commit.
- The chunks are durable before the commit. A listed file can therefore always be downloaded.
- A long list is not a snapshot. DynamoDB gives no snapshot across a whole query. Each page shows all puts that succeeded before the page began, and changes during the scan may or may not appear.
- If the product needs a frozen list, I would use a database with snapshot reads at a timestamp. A counter on each directory could also detect changes, but it would force all writes in that directory through one row.

**2. Competing writers:**

Ana and Ben both read `f1`. Ana commits `f2` with `expected = f1`, and the check passes. Ben commits `f3` with `expected = f1`, but the row now says `f2`, so his transaction fails. He receives CONFLICT with `f2`, and his client can ask him what to do. His uploaded chunks expire unless he retries the commit with the new value.

A retry after a lost reply is safe. The server sees that the `files` row for this upload is already COMMITTED, and it returns the saved result.

**3. Path lookups without stale answers:**

An ordinary cache with a timeout would break the main promise, because a server could keep serving a deleted directory. I use short leases and cache only directory entries.

1. A metadata server may use a directory entry for 2 seconds, counted from just before it sent the read.
2. A directory delete first marks the parent's entry as "no new leases". Readers still see the directory, but they cannot cache it.
3. The delete waits for 2 seconds plus a small margin for clock drift. Every old lease has then expired.
4. The delete removes the entry, on the condition that its own mark is still there, and replies.

The mark carries the ID of the delete. If the server crashes in the middle, a later delete or a sweeper replaces or clears an old mark. The condition in step 4 then stops the first delete if it wakes up late.

The delete takes about 2 seconds, and in return the hot upper directories are served from memory. The servers do not need synchronized clocks, because each one measures only a length of time. A file entry and a "not found" answer are never cached.

**4. Recursive delete:**

A simple approach walks the tree with several threads and marks each folder as deleted. Readers would then see a half-deleted tree for minutes. I split the work into two parts.

*Detach, which the user waits for:* After the lease wait, one transaction removes the row for `/logs` from its parent and inserts a `delete_jobs` row. Every path below `/logs` now fails to resolve. The number of writes is the same for 10 folders and for 10,000.

*Clean up, which runs later:*

1. The job waits 10 minutes, which is longer than any request may run. Requests that had already resolved the old path finish first.
2. A worker takes a lease on the job and sets every `dir_guard` row of that directory to DELETING. No new child can appear after this point.
3. The worker pages through the children. For a folder, it inserts a new job and then removes the entry. For a file, it inserts a `gc_queue` row and removes the entry in one transaction.
4. When the directory is empty, the worker removes its guard rows and the job.

The jobs form a durable queue, so many workers can process sibling folders in parallel. Each step can run twice without harm. If a worker crashes, its lease expires and another worker continues.

*A put that races with the delete:* Suppose that a put resolved `/logs/x` just before the detach and commits just after it. The two calls overlapped, so the result equals "put, then delete". The file is unreachable, and the cleaner finds it. The guard check makes sure that no row is added after the cleaner has scanned the folder.

*Time for a large tree:* One million files need two transactional writes each, which is 4 million write units. At a cap of 10,000 units per second, the cleanup takes about 400 seconds. The cap protects user traffic.

*Delete of an empty directory only:* With `recursive = false`, the server closes the guard, checks for one child with a strong read, and then either detaches the directory or opens the guard again. The closed state has an expiry, so a crash cannot block the directory forever.

**5. Files that wait for cleanup:**

- A replaced or deleted file gets a `gc_queue` row in the same transaction that made it unreachable. This is the "dirty" mark, and it cannot be lost.
- When version history is on, a replaced file is queued only after its version expires. Deleting a file also starts the expiry of its older versions.
- The row becomes eligible after 7 days. Download URLs last at most 24 hours, so no active reader loses its data.
- The worker deletes the blobs first, then the chunk rows, then the `files` row, and the queue row last. A crash at any point leaves enough information to continue.
- An abandoned upload has an expiry. A sweeper finds it with a slow daily scan of `files`. At 150 bytes per row, 1 billion rows are 150 GB, which costs about 210 read units per second with eventually consistent reads. The sweeper changes the row from UPLOADING to ABORTED with a condition, and only then queues it. The commit requires UPLOADING, so exactly one of the two can win.

**6. Large files:**

- A file is cut into chunks of 64 MiB. The chunk for a byte offset is `offset // chunk_size`, so a range read goes straight to the right chunk.
- Upload speed grows with parallel chunks. With 16 streams at an assumed 50 MB/s each, a 1 TB file takes 10^12 / (800 x 10^6) = 1,250 seconds, which is about 21 minutes.
- A failed chunk costs one retry of 64 MiB. To resume, the client asks which chunk numbers are recorded.
- The commit must not send 74,506 separate lookups. The server verifies each chunk against the blob store when it is recorded. Before the commit transaction, it reads the chunk rows in pages of 1 MB, which is about 11 pages for a 5 TB file. A recorded chunk row is never changed, so this check stays valid until the commit.
- The commit transaction stays at four rows, or five when it also queues the replaced file, for any file size. This works because chunk rows are written earlier and stay invisible until then. This matters because a DynamoDB transaction holds at most 100 items.

**7. Immutable content and versions:**

Content under a `file_id` never changes. To enforce this, each signed upload URL requires a conditional write that fails if the key already exists (`If-None-Match: *` on S3), so a client cannot overwrite a chunk after the server has checked it. If a retry fails for this reason, the client records the chunk as usual, and the server checks the stored bytes. A reader who started on `f1` keeps reading `f1`, and new readers get `f2`. Nobody needs a lock during a long download. Chunks can be cached anywhere without invalidation, and checksums stay valid. The cost is that a one-byte change writes a new file. Sharing unchanged chunks between versions would reduce that cost, but the GC would then need reference counts.

**8. Hot directories:**

- **Many writes to one directory:** Each put uses 2 units on its entry row and 2 on the guard row. One guard row would therefore cap a directory at about 500 puts per second, and transactions on the same row can also conflict. For a busy directory, I use 16 guard rows. A put checks one of them, chosen by a hash of the name, and the cleaner closes all 16. The directory entry stores the guard count, and the detach step copies it into the delete job. To raise the count, I create the new guard rows first and change the entry second.
- **Many entries in one directory:** Without a Local Secondary Index, DynamoDB can split one directory across partitions by name. Names that always increase, such as timestamps, still hit the last partition.
- **Last step:** Such a directory can be spread over N hash buckets. A list then reads all N with strong reads and merges them. It stays correct but costs N queries.

**9. High availability and CAP:**

- The metadata servers keep only leased caches, so the load balancer replaces a failed one. There is no namenode to fail over.
- The database keeps copies in three zones and commits on a majority. It survives the loss of one zone.
- Under a network partition, this design chooses consistency. A side without a majority refuses requests, and clients see errors instead of old lists.
- Without a partition, the design still pays for consistency with slower strong reads and the 2-second directory delete.
- **If the interviewer asks for a single control node:** I would run one active and one standby server on a replicated log. The active server replies only after the log has the change on a majority. The standby replays the log and takes over. Each takeover raises an epoch number, and the log rejects writes with an older epoch, so an old active server cannot do damage.
- **ZooKeeper or etcd:** The main design does not need either one, because workers take leases with conditional writes in the database. The active and standby version does need a majority-based service to elect one leader. Two servers alone cannot tell a crash from a network cut.

**Trade-offs:**

| Decision | What I gain | What I give up | When I would change it |
|---|---|---|---|
| Directory IDs as keys | A delete detaches a tree with a fixed number of writes, and rename stays cheap. | A lookup walks each level. | Paths are shallow and trees are never deleted or moved. |
| DynamoDB | It is managed, and it has strong reads and transactions. | It has no snapshot lists, and the guard row can cause conflicts. | Frozen lists or large transactions are required. I would then use Spanner or CockroachDB. |
| Reject on conflict | No update is lost. | Clients must handle an error. | Only one writer exists for each file. |
| Leases on directories | Hot paths are fast and still correct. | A directory delete waits about 2 seconds. | Directory deletes must be instant. I would then use strong reads at every level. |
| Background cleanup | The user call is short. | Storage stays in use for days. | The user must have proof of erasure. I would add a tracked purge job. |
| 64 MiB chunks | There are few rows, and retries are cheap enough. | A small random write is expensive. | The workload is many small edits. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A metadata server dies during a commit | The client does not know the result. | The client retries with the same `upload_id` and gets the saved result. |
| A client dies during an upload | Chunks have no visible file. | The sweeper aborts the upload after its expiry. |
| A cleaner dies in the middle of a tree | Cleanup pauses, and users see no change. | The lease expires, and another worker continues. |
| The blob store is down | New uploads and downloads fail. | Lists, `mkdir` and deletes still work. |
| The database loses its majority | Metadata calls fail. | The service returns a retryable error and never serves old data. |
| Retries overload the database | Latency grows for everyone. | Clients back off with random delay, and servers limit each user's rate. |
| A person deletes the wrong tree | Paths vanish at once. | An operator can attach the directory again before cleanup starts. The 10-minute wait is short, so I would offer a longer trash period. |

- **Correctness probe:** A small job puts a file through one server and lists it at once through another. Any miss is an urgent alert.
- **Audit:** A daily job samples committed files and checks that every chunk exists. It also looks for entries whose directory has no guard row.
- **Service health:** I watch p50 and p99 latency for each operation, error rate, throttled requests and lease hit rate.
- **Contention:** I watch the conflict rate for each directory, and I split conflicts into user conflicts and guard-row conflicts.
- **Cleanup:** I watch the age of the oldest delete job and the oldest GC row. Age shows a stuck worker better than queue length does.

**Follow-ups:**

1. **Data model:** `entries` uses the parent `dir_id` and the name. I pick a database with strong reads, conditional writes and transactions, and I add no secondary index.
2. **Consistency and CAP:** The list reads the row that the put changed, with a strong read. The design gives up availability on the side of a partition that has no majority.
3. **Difference from S3:** The prompt describes the older S3, where a list could miss a new object. S3 has been strongly consistent for reads and lists since December 2020, so I would say this politely and move on. Two differences remain. A standard S3 bucket has flat keys, so it has no atomic delete of a folder tree. A plain S3 put also overwrites without a check, unless the caller uses a conditional write.
4. **Nested delete:** Detach one row, then clean up with a durable queue and many workers. Thousands of subfolders change only the cleanup time.
5. **Dirty files:** A `gc_queue` row is written in the same transaction that hides the file.
6. **Big files:** Fixed chunks go into a table keyed by `file_id` and `chunk_num`. They upload in parallel and become visible with one commit.
7. **Immutability:** A `file_id` always names the same bytes, so readers and writers never block each other.
8. **Namenode failure:** Stateless servers and a replicated database remove the single control node. The active and standby version needs a replicated log, an epoch check and a majority-based election.
9. **Rename, if it comes up:** A file rename moves one row in a transaction. A directory rename does the same after a lease wait. It must also check that a directory is not moved inside itself, and concurrent moves need a lock for that check.

**Mistakes to avoid:** The source warns against spending time on small files, on running out of inodes, or on a long talk about ZooKeeper. It also asks candidates to say why they made each choice. Expect deep questions on any paper or product that you name, and review the GFS, HDFS and Bigtable papers first.

**What a strong answer shows at each level:**

The source shows no level. This section is a coaching estimate.

- **Mid level:** The candidate separates metadata from bytes, keys entries by parent directory, uses strong reads and chunks large files. They need hints for the race between a delete and a put.
- **Senior:** The candidate writes the commit transaction, rejects stale writers, detaches a tree with one transaction and explains cleanup after a crash. They say what the CAP choice costs users.
- **Staff:** The candidate also defines the guarantee precisely, including what a long list does not promise. They find the hot root and hot directory problems with numbers, keep caches correct with leases, and compare databases on the limits that matter.
