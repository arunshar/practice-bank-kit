# p057: Answer

**Short version:** Split every file into blocks of up to 4 MB and name each block by its SHA-256 hash. Keep bytes and metadata in two separate planes. Give each root folder (a namespace) one ordered change log, and commit each file change and its log entry in one transaction. Push only the latest sequence number to devices, and let them fetch what they lack. Detect conflicts with a parent revision check, and keep the losing edit as a conflicted copy.

**Clarify:**

Ask these questions first, and state a default for each one.

1. Is this file sync, or a plain object store? I assume sync, and I return to the object store at the end.
2. Do users edit documents together live? I assume no. Files are opaque bytes, and the promise is seconds.
3. Which matters most if time is short? I lead with upload, download and sync. Sharing and versions come next.
4. What does "synced" mean? I assume the clock runs from the save on device A until the file is visible on device B.
5. Can the server read the content? I assume that it holds the keys. End-to-end encryption would change the deduplication scope.
6. How long do old revisions live? I assume 30 days.

Two requirements shape the design. The first is 11 nines of durability. The second is a p95 sync time under 5 seconds without sending a large file again after a small edit.

**Scale:**

The inputs come from the question. Items marked (assumed) are my own.

| Quantity | Arithmetic | Result |
|---|---|---|
| Changes per day | 100M users x 50 | 5B |
| Average change rate | 5B / 86,400 s | about 58K per second |
| Peak change rate | given | about 500K per second, or 8.6x the average |
| New data per day | 5B x 500 KB | 2.5 PB |
| Loose upper bound | 5B x 10 MB | 50 PB |
| Average ingest | 2.5 PB / 86,400 s | about 29 GB/s, or 230 Gbps |
| Peak ingest | 29 GB/s x 8.6 | about 250 GB/s, or 2 Tbps |
| Stored per day after 3x savings (assumed) | 2.5 PB / 3 | about 0.83 PB |
| Stored per year | 0.83 PB x 365 | about 300 PB |
| Raw disk per year with 1.67x erasure coding | 300 PB x 1.67 | about 500 PB |
| Revision rows | 5B x about 400 bytes (assumed) | 2 TB per day |
| Notification gateways | 100M connections (assumed) / 1M each | 100, plus about 30% spare |

The upper bound is far too high for planning, because it treats every small edit as a new file of average size. The 300 PB per year figure ignores deletions, and it agrees with the stated "hundreds of PB".

Metadata operations at the peak come from these calls:

- There are 500K commits per second and about 500K missing-block checks per second.
- Each commit makes about two peer devices list the changes, which adds about 1M calls per second.
- The total is about 2M per second before sign-in, browsing and reconnects.

Polling would be much worse. If 100M clients polled every 5 seconds, they would send 20M requests per second, and almost all replies would be empty.

The arithmetic gives the main decision. Idle clients drive the metadata request rate, and real edits drive the bytes. The two planes need separate services, separate capacity and separate service targets.

**API:**

```text
POST /v1/blocks/missing
  {"namespace_id": 123, "block_hashes": ["sha256:aaa", "sha256:bbb", "sha256:ccc"]}
  -> {"missing": ["sha256:ccc"]}

PUT /v1/blocks/{hash}            raw bytes -> 201, even if another user stored it

POST /v1/files/commit_batch
  {"namespace_id": 123, "op_id": "device7-5512",
   "path": "/projects/report.docx",
   "block_manifest": ["sha256:aaa", "sha256:bbb", "sha256:ccc"],
   "size_bytes": 9500000, "parent_revision_id": "rev-abc",
   "client_modified_at": "2026-04-21T12:00:00Z"}
  -> 200 {"revision_id": "...", "seq": 9817301}
  -> 409 conflict {"current_revision_id": "..."}
  -> 412 missing blocks {"missing": [...]}

GET  /v1/files/{file_id}?revision_id=     -> manifest, size, signed block tokens
GET  /v1/blocks/{hash}                    -> bytes, through the CDN, token required

POST /v1/sync/list_delta {"namespace_id": 123, "cursor": "seq:9817234"}
  -> {"changes": [{"type": "add", "path": "/a.txt", "revision_id": "..."},
                  {"type": "modify", "path": "/b.txt", "revision_id": "..."},
                  {"type": "delete", "path": "/old/c.txt"}],
      "cursor": "seq:9817301", "has_more": false}

WS   /v1/sync/listen?cursor=     server pushes {"namespace_id": 123, "latest_seq": 9817301}

POST /v1/sharing/invite
  {"namespace_id": 123, "path": "/projects/report.docx",
   "invitee_email": "a@b.com", "permission": "write"}
```

The endpoints and most fields come from the report. A change entry also carries the manifest when it is short, which saves one round trip per small file. I added that field, `op_id`, `has_more`, the error replies, and `namespace_id` on the missing-block check and the invite. The 9.5 MB file in the example has three blocks of 4 MB, 4 MB and 1.5 MB, and only one needs an upload.

To restore an old revision, the client lists the retained revisions with `GET /v1/files/{file_id}/revisions`, which I also added. It then commits the manifest of the chosen revision as a new revision, with the current one as `parent_revision_id`. Nothing is uploaded, because the service still holds those blocks, and the history stays intact.

Four rules matter here:

- **Retries are safe:** A block upload is idempotent because the name is the hash. The server verifies the hash before it accepts the block. A commit is idempotent through `op_id`. Without it, a client that lost the reply would retry and create a false conflict with itself.
- **The cursor is opaque:** The server can add an epoch to it later. A client with a cursor older than the log receives a "reset" reply and lists the full folder.
- **Clocks are for display only:** `client_modified_at` never decides an order.
- **Batches are lists:** The server also accepts up to 1,000 entries per call, and each entry returns its own status. This helps when a user drops in a folder of small files.

**Data model:**

| Entity | Key | Other fields |
|---|---|---|
| User | user_id | email, created_at |
| Device | device_id | last_seen_at, platform (web, desktop, ios, android), user_id |
| Namespace | namespace_id | owner_user_id, shared, latest_seq, home_region |
| File | file_id | current_revision_id, is_deleted, namespace_id, name, parent_path |
| FileRevision | revision_id | file_id, size_bytes, content_hash, block_manifest, modified_by_device_id, created_at |
| DeltaLog | (namespace_id, seq) | file_id, change type, path, revision_id |
| Block | block_hash | size_bytes, storage_ref, refcount, last_claimed_at |
| Share | share_id | namespace_id, path, shared_with_user_id, permission |
| SyncCursor | (device_id, namespace_id) | last_delta_seq |

I added `latest_seq`, `home_region`, `last_claimed_at` and the columns of the change log. A unique index on (namespace_id, parent_path, normalized name) for live files stops two files from taking one path. Name normalization must handle Unicode forms and letter case, because file systems differ on both.

| Data | Store | Reason |
|---|---|---|
| Files, revisions, shares and the change log | SQL, sharded by namespace | One commit must update several rows together. |
| Block index | Key-value store, sharded by hash | Lookups use one key and spread evenly. |
| Block bytes | Blob store, keyed by hash | Bytes never change, so placement and caching are simple. |
| Popular blocks | CDN | Shared links are served near the reader. |
| Device connections | Memory in the gateways | The state is rebuilt when a device reconnects. |

The change log is a table in the same shard as the files. A separate Kafka log would need a second write, and a crash between the two writes would lose a change or announce one that never happened. An outbox row in the same transaction feeds the pub/sub bus.

**Architecture:**

```text
  Device A                                                    Device B
  watcher -> chunker -> local DB                     local DB <- rebuild file
     |            |                                      ^            ^
     | metadata   | bytes                       delta    |            | bytes
     v            v                                      |            |
 +----------+  +---------------+                         |        +--------+
 | Metadata |  | Block service |---------+               |        |  CDN   |
 | service  |  | (stateless)   |         |               |        +--------+
 +----------+  +---------------+         v               |            ^
     |    \            |            +------------+       |            |
     |     \           +----------->| Blob store |--------------------+
     |      \                       | multi-AZ   |       |
     |       v                      +------------+       |
     |   +-------------+                 ^               |
     |   | Block index |<----- GC sweeper and recount    |
     |   +-------------+                                 |
     v                                                   |
 +-------------------------+   outbox   +---------+   +---------+
 | SQL shard by namespace  |----------->| Pub/sub |-->| Gateway |--> push seq
 | file, revision, log     |            +---------+   +---------+
 +-------------------------+
```

**Write path:**

1. The watcher sees a change and waits about 500 ms for the file to stop changing. Many editors save to a temporary file and rename it, so the client treats that pair as one edit.
2. The client splits the file into blocks and hashes each one. It compares the hashes with the last synced revision.
3. It asks which blocks are missing and uploads only those, 4 to 8 at a time. The nearest region stores each block durably across zones before it answers.
4. It commits the manifest with the parent revision.
5. The metadata service runs one transaction on one shard. It checks permission and the parent, writes the revision, moves the file pointer, adds one to the sequence, and writes the log and outbox rows.
6. The outbox publishes the namespace and the new sequence. Reference count changes go to a queue.

**Read path:**

1. Each online device holds one idle WebSocket for all of its namespaces.
2. The gateway pushes the namespace id and the latest sequence. The message never holds file content.
3. The device lists the changes after its cursor. Short manifests arrive in the list, and it requests long ones by file id.
4. It fetches only the blocks that it lacks, in parallel, and verifies each hash.
5. It builds the file in a temporary location, replaces the old file with an atomic rename, and only then advances its cursor. A crash repeats work but never skips a change.

**Deep dives:**

**1. Blocks and small edits:** A single opaque object would force a 1 GB upload after a 10 KB edit. With 4 MB blocks, an edit in place touches one block, or two if it crosses a boundary. The client sends 4 MB, which is 0.4% of the file.

| Block size | Blocks in a 1 GB file | Manifest at 32 bytes per hash | Bytes sent for a small edit |
|---|---|---|---|
| 256 KB | about 3,900 | 125 KB | 256 KB |
| 4 MB | 250 | 8 KB | 4 MB |
| 16 MB | about 63 | 2 KB | 16 MB |

Fixed blocks have one real weakness. If a user inserts one byte at the front, every later boundary moves and every hash changes. Content-defined chunking solves this. A rolling hash picks the boundaries from the content, so blocks after the insertion keep their hashes. I would launch with fixed blocks, measure the reuse rate, and then add variable blocks with a 1 MB minimum and an 8 MB maximum. The manifest would then need a size for each block.

Many formats, such as `.docx` and `.zip`, are compressed. A small change there can rewrite most of the bytes, so neither method helps much. I would say this out loud.

**2. The sync log and its order:** The commit locks the namespace row, adds one to `latest_seq`, and writes the log row in the same transaction. Sequence numbers therefore become visible in order. A reader that sees 9,817,301 will never find 9,817,300 appearing later. A global counter or a counter taken outside the transaction would break this rule, and devices would skip changes.

Lost pushes do no harm. The next push, reconnect or slow safety poll carries a higher sequence, and the device catches up from its own cursor. Duplicate pushes do no harm either.

**3. Conflicts:** Alice and Ben both start from `rev-abc`. Ben commits first, so the current revision becomes `rev-def`. Alice's commit still names `rev-abc`, so the server returns 409. Her client downloads Ben's version and commits her own bytes as a new file named `report (Alice's conflicted copy 2026-04-21).docx`. That file has its own row, revision and log entry, so all devices end with both files.

The client keeps three views for each path: the local file, the last synced revision and the server revision. It can tell "I changed it" from "they changed it" only with the middle view. These cases follow:

| Local | Server | Result |
|---|---|---|
| Changed | Same | Upload |
| Same | Changed | Download |
| Changed | Changed, same content hash | Mark as synced |
| Changed | Changed, different content | Keep a conflicted copy |
| Changed | Deleted | Commit the local file again |
| Deleted | Changed | Restore the server file |

CRDTs and operational transforms merge operations whose meaning is known. This service sees only bytes, so an automatic merge could corrupt a photo or an archive.

**4. Sharing:** A share on a 50 GB folder writes one Share row for the namespace and path. The revisions already point to the blocks, so no bytes move and no reference counts change. The recipient's devices subscribe to that namespace, and `list_delta` returns only the paths that the grant covers.

A path filter has a cost. A recipient's device wakes for changes outside its folder, and this also reveals that something changed. When a shared folder becomes busy, a background job can move it into its own namespace. Every new commit and every new block token checks permission, so revoking access takes effect as soon as short-lived tokens expire. Files that a person already downloaded cannot be taken back.

**5. Garbage collection:** A block must live while any retained revision uses it. A wrong count can destroy customer data, so the design treats the count as a hint.

1. A commit queues increments. Workers apply them in batches, because a common block such as an office template would otherwise become a hot row.
2. A revision that expires is deleted durably first. Its decrements are queued after that.
3. A sweeper considers blocks whose count is zero and whose last claim is older than a grace period, such as 7 days.
4. A periodic job recounts all references from the manifests, which are the source of truth. The sweeper deletes a block only if the latest recount also found no reference.

One race needs care. The missing-block check may tell a client that a block exists just before the sweeper deletes it. The check therefore renews `last_claimed_at`, and the sweeper deletes with a condition on that same field. Just before its transaction, the commit renews the claim on every block in the same way and returns 412 if one is gone. The grace period must be longer than the longest upload session and the longest queue delay.

**6. Durability:** I would use erasure coding with 9 data and 6 parity fragments, and place 5 fragments in each of three zones. The overhead is 15 / 9 = 1.67x, against 3x for three copies. The layout survives the loss of a full zone and one more fragment.

Assume that a disk fails 2% of the time per year and that repair takes 24 hours. One fragment is then lost in a repair window with probability 0.02 / 365, or about 5.5 x 10^-5. Data loss needs 7 lost fragments out of 15. The chance is about 6,435 x (5.5 x 10^-5)^7, or about 10^-26 per window. Independent disk failures therefore pass 11 nines easily.

That number does not prove durability. Real losses come from linked failures, software bugs and wrong deletes. Checksums on every read, background scrubbing, slow rollouts, delayed deletion and tested restores protect against those. New small blocks can use three copies first and move to erasure coding in the background.

**7. Security of deduplication:** Global deduplication creates two risks. An attacker who has a file can ask whether anyone stores it. An attacker who has only a hash can commit it and then download the content. The hash must never act as a password.

The safe default is to report a block as present only when it already belongs to a namespace that the caller can read. Otherwise the client uploads the bytes, and the server removes the duplicate after the upload. The commit call applies the same test. It returns 412 for any hash that the caller has not uploaded and cannot already read, even if the block exists elsewhere. This keeps the storage savings and gives up some bandwidth savings. A proof-of-possession challenge is the other choice. It stops the attack that uses only a hash, but a person who has the file can still learn that it is stored. Sensitive accounts can keep deduplication inside one namespace.

**8. Bottlenecks:**

| Layer | First limit | Fix |
|---|---|---|
| Metadata shards | A few very active users or folders | Use many logical shards, move hot namespaces, throttle abusive clients |
| Change log | One ordered writer per namespace | Batch entries in one transaction, cap members and write rate for huge folders |
| Gateways | Idle connections and reconnect storms | Hold about 1M connections each, spread by region, reconnect with random delay |
| Block service | Upload throughput | Keep it stateless, add servers, spread by hash prefix |
| Blob store | Cost and slow large reads | Erasure-code cold blocks, keep extra copies of hot ones |
| CDN | Many misses at once on a viral link | Merge identical misses and add a shield cache in front of the origin |

**Trade-offs:**

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Shard key | Namespace | File | A commit stays on one shard, and one cursor describes the whole folder. |
| Delivery | WebSocket with a sequence number | Polling | Idle devices cost one connection and no queries. Polling remains the fallback. |
| Block size | 4 MB | 256 KB or 16 MB | It limits both the manifest size and the wasted upload. |
| Conflicts | Parent check and conflicted copy | Silent last write wins, or a merge | No edit is lost, but a person must merge. |
| Cross-region metadata | One home region and async copies | Global consensus per commit | Commits stay fast. A region loss can lose the last few seconds of server state. |
| Reference counts | Async hint and full recount | Update in the commit | Commits stay on one shard, and hot blocks do not slow them. Space is freed later. |
| Deduplication scope | Global storage, private existence answers | Global answers | It costs some extra upload and protects privacy. |
| Encryption | Service-held keys | End-to-end | End-to-end encryption hides content from the server. It also ends most deduplication between users, and server previews stop working. |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| Block store is slow or down | File lists still update, but content arrives late | Queue uploads on the client, show "pending", retry with backoff |
| Gateway is down | Changes arrive some seconds later | Reconnect elsewhere, and poll with random delay and a server-set interval |
| Metadata shard loses its leader | Commits to those namespaces pause | Fail over to a synchronous replica in another zone |
| Home region is lost | Reads may be slightly old | Promote the copy and raise the cursor epoch. Clients compare and commit local changes again. Block bytes need their own background copy in a second region, which about doubles raw disk. Without that copy, blocks held only in the lost region cannot be read. |
| Client crashes during an upload | Nothing changes for peers | Resume from the missing-block check. Unused blocks are collected later. |
| Corrupt fragment | Nothing | Detect it by checksum, rebuild from other fragments, repair in the background |
| Mass delete by ransomware or a bug | Many files change at once | Detect the unusual rate, pause sync, and restore the folder to an earlier sequence |

The polling fallback needs a limit. If every client polled every 5 seconds, the fallback itself would send 20M requests per second. The server therefore stretches the interval during a wide outage.

A 99.99% target allows about 53 minutes of downtime per year for metadata. A 99.9% target allows about 8.8 hours for bulk transfer.

I would watch these signals:

- **User outcome:** Measure the time from save to visible at p50, p95 and p99, split by file size and region. Test devices should sync probe files all the time.
- **Sync health:** Track cursor lag, push delivery rate, reset rate and conflict rate per 1,000 commits.
- **Planes:** Track commit latency, shard load, block upload errors, CDN hit rate and block reuse rate.
- **Durability:** Track the age of the repair queue, the scrub error rate, and the gap between counts and the recount. Page someone if any read finds a missing block.
- **Safety stop:** Halt the sweeper automatically if it plans to delete much more than usual.

**Follow-ups:**

The numbers match the list in `question.md`. Items 5 to 9 point to the sections above that answer them in full.

**1. What is the latency budget?** I use a 2 MB file, which is a single block, a 20 Mbps uplink, a 100 Mbps downlink and round trips of about 80 ms. All of these are assumed.

| Step | Time |
|---|---|
| Wait for the file to settle | 500 ms |
| Hash the block | 10 ms |
| One missing-block check | 80 ms |
| Block upload (parallel when a file has several): 16 Mb / 20 Mbps, plus one round trip | about 900 ms |
| One commit | 100 ms |
| One push | 100 ms |
| One change list, with the short manifest included | 80 ms |
| Block download (also parallel for several): 16 Mb / 100 Mbps, plus one round trip | about 260 ms |
| Write and rename the file | 20 ms |
| **Total** | **about 2.05 s** |

This leaves almost 3 seconds for slow networks and retries. The upload is the largest part, so I would tune that first. Any further round trip is waste.

**2. Why content-addressed blocks?** An unchanged block keeps its name, so small edits send little. The same content is stored once. Uploads are safe to retry, and caches never need invalidation. Range reads can fetch only the blocks for the first page of a 500 MB PDF. The price is more metadata, more small requests and a harder delete.

**3. Why push and not poll?** Polling every 5 seconds from 100M clients is 20M requests per second, and the peak commit rate is only 500K per second. Polling also adds 2.5 seconds of delay on average, which is half the target.

**4. Why shard by namespace?** A commit changes the file, the revision and the folder's sequence together. These rows share a shard only when the namespace is the key. Sharding by file would turn each commit into a distributed transaction, and no single sequence would describe the folder. A move between two namespaces does cross shards. I would run it as a copy commit, then a delete commit, and no bytes move.

**5. How do you resolve a conflict?** Deep dive 3 has the full case table. The server compares the parent revision with the current one and returns 409 on a mismatch. The client then commits its bytes as a conflicted copy.

**6. How do you delete unused blocks?** Deep dive 5 covers this. The count is a hint, the manifests are the truth, and the sweeper waits for a grace period.

**7. Which layer fails first?** Deep dive 8 lists the limit and the fix for each layer. I expect the metadata shards to need attention first, because idle clients and commits both load them.

**8. What survives a failure?** The failure table covers block storage, the gateway and a region. Local files stay usable on every device in all three cases.

**9. What does deduplication reveal?** Deep dive 7 covers both attacks. The service answers "present" only for blocks that the caller can already read.

**Variant 2: How would you design the S3-style version?** The block layer stays, and the sync layer goes away.

- **API:** Support PUT, GET with byte ranges, HEAD, DELETE and LIST by prefix on (bucket, key). Large objects use multipart upload: start, upload parts in parallel, then complete with the list of parts.
- **Index:** Map (bucket, key, version) to size, checksum and fragment locations. Partition it by key range so that LIST works in order. Split hot ranges, and warn that keys in time order put all writes on the last range.
- **Write path:** Write the fragments to enough zones, then commit the index row. The commit makes the object visible, so readers see the old object or the new one and never a mix.
- **Consistency:** Send reads and writes of one key through the same index partition leader. A read after a successful write then returns the new object.
- **Data nodes:** Append small objects into large files to avoid many small disk writes. Compact those files when deleted objects leave gaps.
- **Placement:** Spread fragments over zones, racks and disks. A placement service tracks health and starts repairs, with the least protected data first.
- **Differences from sync:** There is no device cursor, no conflicted copy and no global deduplication by default. Versioning, lifecycle rules and access policies take their place.

**Variant 3: Which storage basics should you know?** Be ready to compare replication and erasure coding on cost, repair traffic and small reads. With 9 + 6 coding, one lost fragment needs 9 reads, but a lost copy needs one. Explain how checksums find silent corruption, why a write must reach stable storage before the reply, and how a log-structured tree trades read work for write speed.

**What a strong answer shows at each level:**

The report has no level tag. This guide is my own judgment, using Apple's ICT levels.

- **ICT3:** The candidate separates metadata from bytes, splits files into blocks, and walks through upload and download correctly. The candidate names the conflicted copy when asked.
- **ICT4:** The candidate leads without prompts. The numbers support the design, the commit is one transaction on one shard, and the cursor protocol survives lost pushes. The latency budget and the parent revision check are exact.
- **ICT5:** The candidate finds the hard failures first. Examples are the delete race, sequence gaps, false conflicts after a lost reply, hash-only access, and the overload from fallback polling. The candidate also explains why the durability formula is not enough, and gives a rollout order with measurements.

**Mistakes to avoid:**

- Do not send file content through the push channel.
- Do not choose a shard key that spreads one commit over several shards.
- Do not leave out block garbage collection.
- Do not say "we resolve conflicts" without the exact check and result.
- Do not promise live co-editing.

**A 60-minute plan:** Use 7 minutes for requirements, 5 for scale, 8 for the API and data model, and 12 for the write and read paths. Use 20 for deep dives, 5 for failures and 3 for your own questions. In a phone screen, cover sharing and versions in one minute each.
