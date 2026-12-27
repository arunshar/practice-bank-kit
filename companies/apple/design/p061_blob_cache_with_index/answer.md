# p061: Answer

**Short version:** Treat the database row as the only truth about which version of a key is current. Write each blob once under a new ID, and then publish that ID with a conditional update of the row. A reader follows the row to the blob, and a missing blob is an ordinary cache miss. A generation number that is never reused stops slow writers and slow reloads from undoing newer changes.

All sizes and rates below are practice assumptions from question.md. The per-machine limits are planning guesses that a load test must confirm.

**Clarify:**

I would ask these questions first, because each answer changes the design.

| Question | Assumed answer | What a different answer changes |
|---|---|---|
| Can a lost blob be rebuilt? | Yes, from a durable source. | If not, this is a blob store, and it needs durable replicas on disk. |
| Must a read see the latest completed write? | Yes, per key. | If 100 ms of staleness is fine, API servers can cache metadata. |
| How large are blobs? | 64 KB on average and 4 MB at most. | Tiny values should sit inside the row. Huge values need chunks. |
| How many reads and misses? | 200,000 reads per second and a 90% hit rate. | This sets the number of database shards. |
| Who reloads after a miss? | The caller reloads and then calls Put. | A read-through service would need loader plugins for each source. |
| What happens if the index is down? | The read fails with a clear error. | A stale mode needs a separate opt-in. |

I would also ask why the index is in a database. Good reasons include conditional updates, queries by owner or expiry, and an index that survives a restart of the cache.

**Scale:**

- **Blob memory:** 200M entries x 64 KB = 12.8 TB. Two copies need 25.6 TB. A node with 256 GB of RAM and 180 GB usable for blobs gives 25.6 TB / 180 GB = 142.2, so 143 nodes are the minimum. I would run 160, which is about 89% full.
- **Blob traffic:** An upper bound counts every read as a hit. That is 200,000 x 64 KB = 12.8 GB/s, or 102.4 Gbit/s. Each of 160 nodes serves 0.64 Gbit/s. Memory sets the node count, and network does not.
- **Blob writes:** 20,000 x 64 KB x 2 copies = 2.56 GB/s.
- **Entry lifetime:** 200M entries / 20,000 writes per second = 10,000 seconds. The average entry lives about 2.8 hours if the cache size is steady, which fits the 24-hour TTL limit.
- **Index size:** 200M rows x 500 bytes with index overhead = 100 GB. Three replicas need 300 GB. The index is small, so request rate decides its shard count.
- **Index load:** There are 200,000 point reads per second. Each miss runs one lease transaction and one publish transaction, which gives 40,000. Deletes add 1,000, and cleanup batches add about 1,000. The total is 42,000 transactions per second.
- **Index shards:** I plan for 10,000 reads or 2,000 write transactions per second on one shard leader. The need is 200,000 / 10,000 + 42,000 / 2,000 = 41 shards. I would run 48.
- **API servers:** At 24 servers, each handles about 8,300 reads per second and 4.3 Gbit/s in each direction.

Two facts come out of this arithmetic. The database limits throughput, and memory limits capacity.

**API:**

```text
Get(ns, key, want_fill=false, max_staleness_ms=0,
    allow_expired=false, min_generation=none)
  -> HIT(blob, generation, expires_at)
   | MISS(reason, fill_token?, retry_after_ms?)
   | UNAVAILABLE

Put(ns, key, blob, ttl, request_id, condition=none)
  condition = if_generation(g) | if_absent | fill_token(t)
  -> OK(generation) | CONFLICT(current_generation) | UNAVAILABLE

Delete(ns, key, request_id, if_generation=none)
  -> OK(generation?) | CONFLICT(current_generation) | UNAVAILABLE
```

- **Get:** It returns the version that was current at the moment of the index lookup. `MISS` and `UNAVAILABLE` are different answers, because an outage must not look like an empty cache.
- **Put:** With no condition, the last commit wins. `if_generation` rejects the write if anyone changed the key since the caller read it. `if_absent` succeeds when the key has no live value.
- **Fill token:** A miss with `want_fill` gives one caller a short lease to reload the value. The token carries the generation and a lease ID. Loaders must use it, because `if_absent` cannot tell that a delete happened during the load.
- **Delete:** It succeeds even if the key does not exist. Once it returns, no later read can return the old value, unless that read opted in to staleness.
- **Retries:** The row stores the last `request_id`. A retry of the write that is still current returns the original success. A conditional retry after a newer write returns `CONFLICT`. An unconditional retry can overwrite a newer value, so I would tell callers to use a condition when they retry.

**Data model:**

```sql
CREATE TABLE index_entry (
  partition_id     int,        -- hash(ns, key) mod 1024
  ns               text,
  key              text,
  generation       bigint,     -- drawn from the partition's sequence, never reused
  state            text,       -- EMPTY | READY | DELETED
  blob_id          uuid,       -- new for every write attempt
  size_bytes       int,
  checksum         bytea,
  expires_at       timestamptz,
  last_request_id  uuid,
  lease_id         uuid,       -- set while one caller reloads the value
  lease_expires_at timestamptz,
  updated_at       timestamptz,
  PRIMARY KEY (partition_id, ns, key)
);
CREATE INDEX entry_expiry ON index_entry (partition_id, expires_at);

CREATE TABLE blob_gc (          -- same shard as the entry
  partition_id int, blob_id uuid, delete_after timestamptz,
  PRIMARY KEY (partition_id, blob_id)
);
CREATE INDEX gc_due ON blob_gc (partition_id, delete_after);
```

- **State:** `READY` means that a version was published. It does not promise that the blob is still in memory.
- **Blob:** A cache node stores the bytes under `blob_id`, with a header that holds `ns`, `key`, write time, size and checksum. Bytes under one `blob_id` never change.
- **Location:** The row does not name any node. The servers compute the owners from `blob_id` and a versioned cluster map. A node change therefore rewrites no rows.
- **Partitions:** The 1,024 logical partitions map to 48 physical shards. A busy partition can move without rehashing every key, and its sequence moves with it.

**Architecture:**

```text
                 +--------------------+      +--------------------+
  callers -----> | API servers (24)   | ---> | Index database     |
                 | auth, quotas,      |      | 48 shards, each    |
                 | routing, merging   |      | 1 leader+2 replicas|
                 +---------+----------+      +---------+----------+
                           |                           |
          cluster map      | blob get/put              | expired rows,
        +------------+     v                           v blob_gc rows
        | config     |  +--------------------+   +-----------------+
        | store      |->| Blob cache nodes   |<--| Cleanup workers |
        +------------+  | 160, 2 copies in   |   +-----------------+
                        | different zones    |
                        +--------------------+

  durable source <----- callers reload here after a miss
```

**Write path:**

1. The API server checks access, size and quota, and then creates a new `blob_id`.
2. It sends the blob to both owners. The blob's physical TTL is the entry TTL plus 10 minutes.
3. It continues when both owners confirm. If one owner is slow for 20 ms, it continues with one copy and counts the write as degraded. If no owner confirms, the write fails and the old version stays current.
4. It opens one database transaction, locks the row and checks the condition. It then draws a new generation, points the row at the new blob and clears any lease. The same transaction adds the old blob to `blob_gc` with a 60-second delay.
5. The commit is the moment when the new version becomes visible.

A conflict in step 4 is a definite failure, so the server can delete its new blob at once. A commit timeout is different, because the commit may have succeeded. The server must leave the blob alone in that case and let cleanup decide.

**Read path:**

1. Read the row from the shard leader. The leader must prove that it is still the leader, or the read could be stale.
2. Return a miss if the row is absent, `EMPTY`, `DELETED` or expired. The database clock decides expiry, so API server clocks do not matter.
3. Fetch the blob from one owner. If it is slow, ask the second owner too.
4. Check the `blob_id`, size and checksum, and then return the blob.
5. If both owners miss, read the row once more. If the generation changed, follow the new blob. If not, report a miss with the reason `BLOB_LOST`.
6. If the caller set `want_fill`, run the lease transaction and return a token. Other callers get `retry_after_ms` until the lease ends.

**Deep dives:**

**1. Why no distributed transaction is needed:** The order of steps does the work. The blob goes first and the row goes second, so a row never points at a blob that was not written. Failure leaves one of two harmless results. An unpublished blob wastes memory for a while. A published row whose blob is gone causes a miss, and the read path must handle that anyway. The opposite order would publish a pointer to nothing.

**2. Generations and the reload race:** This is the most important race in the design.

```text
Loader                          Writer
Get -> MISS, token(gen 7)
reads old value from source
                                updates source
                                Delete -> row is now gen 8
Put(old value, token gen 7)
  -> CONFLICT, 8 is not 7       old value never appears
```

The writer must update the source before it deletes the cache entry. If it deletes first, a loader can take a token after the delete and still read the old source value.

An absent key needs the same protection. The lease transaction therefore inserts an `EMPTY` row with a real generation. A delete during the load changes or removes that row, and the late Put finds no match.

Generations come from a sequence for each partition, and the draw happens while the row lock is held. A counter that restarted at 1 for a recreated key could match an old token, which is the ABA problem. The sequence prevents this even after the old row is purged. It must also survive failover and partition moves. After either one, I would start it safely above the highest value that was ever issued.

**3. Expiry and garbage collection:** Three separate cleaners each have one job.

| Garbage | How it appears | How it goes away |
|---|---|---|
| Replaced or deleted blob | A newer version was committed. | A worker reads `blob_gc` and deletes the blob after 60 seconds, so reads in progress can finish. |
| Orphan blob | The server crashed before the commit. | The physical TTL or normal eviction removes it. A slow sweep also removes blobs that are over 1 hour old and that no row names. |
| Dead rows | The entry expired, was deleted or never finished loading. | Workers delete them in small batches through the expiry index. Expired rows stay for 10 more minutes, `DELETED` rows stay for 1 hour, and `EMPTY` rows go after their lease ends. |

The 10-minute wait matches the extra physical TTL on the blob. A caller that sets `allow_expired` needs both the old row and the old blob. For `DELETED` and `EMPTY` rows, the write sets `expires_at` to the time when cleanup may remove the row, so one index serves all three cases.

The sweep is safe because every Put has a 30-second deadline, which is far below 1 hour. Orphans stay small. If 0.1% of writes fail, the waste is 20 x 64 KB x 2 copies x 10,000 seconds = 25.6 GB, which is 0.1% of memory.

The 1-hour delete marker is kept for safe retries and for debugging. The rule that generations are never reused already blocks stale conditional writers. If generations could restart, the marker would have to outlive every possible slow writer.

**4. Eviction:** Each node uses a segmented LRU and limits memory by namespace. A node does not tell the database when it evicts a blob, because a wave of evictions would then become a wave of database writes. The next read finds the gap. Reads also do not extend the TTL, since that would turn every read into a write.

**5. Placement and node changes:** I would use rendezvous hashing, which scores each node for a `blob_id` and picks the best nodes in two different zones. Adding one node moves only about 1/N of the stored blob copies. For 10 minutes after a change, a reader that misses on the new owners also tries the old owners and copies the blob across. After that, a miss is acceptable.

**6. Is a second copy worth it?** Replication here buys hit rate, and it does not buy durability. With one copy, about 72 nodes would hold the data and I would run 80. Losing one of them loses 1.25% of blobs. That adds at most 200,000 x 1.25% = 2,500 reloads per second to the usual 20,000. A cheap source can absorb this. I would make the copy count a namespace setting, with two as the default and one for data that is cheap to rebuild.

**7. Hot keys:** Suppose one key gets 50,000 reads per second. The blob traffic alone is 25.6 Gbit/s, and the row sits on one shard that is planned for 10,000 reads. More blob copies do not fix the row.

- **Blob side:** Blobs never change, so each API server can keep hot blobs in a small local cache. This is always safe, because the row still decides which blob is current.
- **Index side, strict:** An API server can merge many reads of the same key into one index lookup. A request may join only a lookup that has not been sent yet. Joining one already in flight could return a version from before the request began. With 24 servers and a 1 ms lookup, this caps the row at about 24,000 reads per second, which is still too many.
- **Index side, stronger:** Routing a hot key to 4 API servers lowers the cap to about 4,000 reads per second. Those 4 servers then need enough network for the traffic, which is 6.4 Gbit/s each.
- **Index side, relaxed:** A caller can allow 100 ms of staleness. Each server then refreshes the row 10 times per second, so 24 servers send 240 reads per second.

**8. Stampedes:** When a popular entry expires, thousands of callers miss together. The lease lets one caller reload it. The others wait with random delays, or they accept the old blob by setting `allow_expired`. The row and the blob both stay for 10 minutes after expiry, which makes that possible. I would also vary each TTL by up to 10% and refresh popular entries shortly before they expire. If the lease holder dies, the lease ends after 30 seconds and another caller gets a new lease ID. The first holder's late Put then fails.

**9. Database limits:** Most of the load is point reads by primary key, which shard well. I would use pooled connections, keep transactions to one shard, and run no network call to a cache node inside a transaction. Follower reads can serve callers that allow staleness. If one namespace dominates a partition, that partition moves to its own shard.

**Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| Read the index leader on every Get | Strong read-after-write for each key | An extra network step, and the database caps throughput | Callers accept bounded staleness |
| Write blob first, row second | No distributed transaction | Some orphan blobs | I would not change this |
| Compute the location from a map | Node changes rewrite no rows | Every server needs a fresh map | Placement needs manual control for each blob |
| Caller reloads | The service needs no knowledge of sources | Callers must use tokens correctly | Many callers share one source, so read-through helps |
| Blobs in RAM | Low latency | 160 nodes for 25.6 TB | Cost matters more than latency |
| Two copies | Few misses after a failure | Twice the memory | The source is cheap to read |

The RAM choice deserves a comment. With 3.2 TB of usable flash per node, 25.6 TB fits on 8 nodes. Each would then serve 12.8 Gbit/s, so network and failure size would push the count higher. For blobs of 64 KB, flash with a small RAM tier is probably the cheaper design, and I would raise this with the interviewer.

**Failure modes and monitoring:**

| Failure | What callers see | Response |
|---|---|---|
| Crash after the blob write, before the commit | The old version stays current. | The orphan is cleaned up later. |
| Commit result unknown | The caller gets an error and does not know the outcome. | The caller retries with the same `request_id`. The server keeps the blob. |
| One cache node dies | Reads use the second copy. | The map changes, and blobs are copied on read. |
| One zone dies | About a third of the nodes are lost, but each blob keeps one copy. | The remaining nodes hold about 19 TB, which covers one full copy of 12.8 TB. |
| All cache nodes restart | Every read misses, although the rows are intact. | A limit on reloads for each namespace protects the source while the cache warms. |
| An index shard loses its leader | Keys on that shard, about 1/48, return `UNAVAILABLE`. | A synchronous replica takes over. Callers limit direct reads of the source. |
| A blob is corrupt | The checksum fails, and the reader tries the other copy. | The bad copy is deleted and counted. |
| Cleanup stops | Memory and row counts grow. | Physical TTLs still remove blobs. An alert fires on backlog age. |

I would watch these signals:

- **User view:** Track hit rate, p50 and p99 latency, and error rate for each namespace.
- **Agreement:** Track the rate of `BLOB_LOST`, split into eviction, node loss and early expiry. This number is the health check for the split design.
- **Index:** Track reads, transactions, lock waits, conflicts, replica lag and connection use for each shard.
- **Blobs:** Track memory use, eviction rate, age at eviction, degraded writes and checksum failures.
- **Cleanup:** Track orphan bytes, the oldest `blob_gc` row and the number of expired rows.
- **Load:** Track the hottest keys, active leases, expired leases and rejected reloads.

I would page on user latency, errors and a sudden rise in `BLOB_LOST`. Cleanup backlog can be a ticket.

I would test the hard cases on purpose. The tests stop a server between the blob write and the commit, race a delete against a reload, evict a blob right after publication, and change the cluster map under load. A history checker would then confirm that no read returned a version older than the last completed write.

**Follow-ups:**

**1. Why not keep the metadata next to the blob?** For a plain key-value cache, that is simpler and faster, and I would say so. The split is worthwhile when the index must survive cache restarts, support conditional updates, or answer queries by owner, size or expiry. It also keeps large bytes out of the database. The price is one more network step and a second system that can fail.

**2. How do you protect the database?** Shard by key hash, use only point lookups, and merge requests for the same key. Then offer bounded staleness as a setting for each call. Metadata caches with asynchronous invalidation lose the strict guarantee, because an invalidation can arrive late. A caller that needs its own writes can pass `min_generation`, and a server with an older cached row must then read the leader.

**3. Can a slow reload bring back a deleted value?** It cannot if the loader uses its token. The delete changes the generation or removes the row, and the Put then fails. An unconditional Put gives no such protection.

**4. What does the next reader see after a crash between the two steps?** The reader sees the previous version, or a miss if there was none. The new blob has no row, so nobody can reach it.

**5. What if the cache holds the only copy?** The system is then a storage service. I would write blobs to disk on three nodes in three zones, wait for a majority, repair lost copies in the background, and never evict live data. The publish step stays the same. Orphan cleanup becomes riskier, because a wrong delete now loses data.

**6. How would you support blobs of several GB?** Split each blob into 4 MB chunks with their own IDs, and store a manifest that lists them. The row points to the manifest, so one commit still publishes everything. One missing chunk needs only that chunk to be reloaded, if the source supports range reads.

**7. How would you add a second region?** I would start with an independent cache in each region and send deletes to both through a durable queue. Each region then has strong reads locally and slightly late invalidation from the other region. One global strongly consistent index would add a cross-region trip, which removes much of the point of a cache.

**What a strong answer shows at each level:**

The report does not state a level, so these are coaching guides. They are not Apple's official bar.

- **Mid level:** The candidate asks about scale and consistency, defines three clear calls, and separates the row from the blob. The candidate handles a missing blob as a miss and shards both stores.
- **Senior:** The candidate explains why the blob is written first, uses conditional updates, and solves the delete and reload race without a hint. The numbers show that the database limits throughput.
- **Staff:** The candidate questions the split itself and says when it is worth the cost. The candidate shows that replicas buy hit rate only, notices that a hot key hurts the row before the blob, and plans tests for each race.

**Mistakes to avoid:**

- Do not write the row first and the blob second.
- Do not overwrite a blob in place, because a reader could pair an old checksum with new bytes.
- Do not call the cache durable because it has replicas.
- Do not report a database outage as a cache miss without a limit on reloads.
- Do not spend the whole round on hash rings. The candidate described the index metadata as the distinctive part of this question.

**A plan for the round:** The round lasts 45 minutes and also has behavioral questions, so expect about 30 minutes for design. Use 5 minutes to clarify, 3 for numbers, 4 for the API and row, 8 for the two flows, 7 for races and failures, and 3 for hot keys and monitoring.
