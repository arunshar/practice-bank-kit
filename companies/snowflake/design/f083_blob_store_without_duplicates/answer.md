# f083: S3-style blob storage with deduplication, design answer

**Summary:** Split the service into names and content. A name record maps `(bucket, key)` to a content record, and a content record is identified by a SHA-256 hash of the file. A second upload of the same file adds one small reference row and no new bytes. Deleting shared content is the hard part. An upload therefore takes its reference before the name becomes visible, and cleanup removes content only while it holds a lock and sees no references.

All sizes and rates are assumptions from `question.md`. Limits for one machine, disk or core are planning guesses that a benchmark must confirm.

## **Clarify:**

1. Does "duplicate" mean identical whole files, or files that share some parts? I assume identical whole files.
2. May two customers share one stored copy? I assume that sharing stays inside one account.
3. What share of the bytes is duplicate today? I assume 30%, and I would measure it before building.
4. How large are the files, and how many are tiny? The answer decides whether small files are worth the metadata.
5. Do we need to save upload bandwidth too, or only disk? I assume only disk.
6. Can the server read the content? Client-side encryption with random keys would remove almost all duplicates.
7. After a delete, how soon must the bytes be gone? I assume a few days is acceptable.
8. Which S3 features are in scope? I propose the operations below, and I leave out user versions, lifecycle rules and cross-region copies.

**Non-functional requirements, in order:**

| Requirement | Target |
|---|---|
| Safety | Deduplication and cleanup never remove bytes that a name still uses |
| Durability | 11 nines per year, and no loss when one zone is lost |
| Cost | Raw disk per logical byte is as low as safety allows |
| Consistency | A read or list sees every earlier successful write |
| Availability | 99.95% |
| Throughput | 500 `PUT`/s and 5,000 `GET`/s at peak |

Safety comes before cost. A leaked copy costs a little money, but a wrong delete loses customer data for every name that shares it.

## **Scale:**

**Storage:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Logical data | 2 B x 5 MB | 10 PB |
| Unique data | 10 PB x (1 - 0.30) | 7 PB |
| Raw disk with 9 + 6 erasure coding | 7 PB x 15 / 9 | 11.7 PB |
| Raw disk without deduplication | 10 PB x 15 / 9 | 16.7 PB |
| Raw disk saved | 16.7 PB - 11.7 PB | 5 PB |
| Disks of 20 TB at 75% full | 11.7 PB / 0.75 / 20 TB | about 780, against about 1,110 without deduplication |

With three full copies and no deduplication, the raw size would be 30 PB. Erasure coding saves more than deduplication here, so the design needs both.

**Metadata:**

| Table | Arithmetic | One copy |
|---|---|---|
| Object rows | 2 B x 400 bytes | 800 GB |
| Content rows | 1.4 B x 200 bytes | 280 GB |
| Reference rows | 2 B x 150 bytes | 300 GB |
| Total on SSD with three replicas | (800 + 280 + 300) GB x 3 | 4.1 TB |

Deduplication adds the last two tables, which take 580 GB x 3 = 1.74 TB of SSD. It removes 5 PB of hard disk, so the trade is good at a 30% duplicate share.

**Traffic:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Upload bandwidth at peak | 500/s x 5 MB | 2.5 GB/s, or 20 Gbit/s |
| Download bandwidth at peak | 5,000/s x 5 MB | 25 GB/s, or 200 Gbit/s |
| New logical data per day | 100/s x 86,400 s x 5 MB | 43 TB |
| Data that front ends send at peak | 200 Gbit/s to clients + 20 Gbit/s x 3 staged copies | 260 Gbit/s |
| Front ends | 260 Gbit/s / 10 Gbit/s each | 26, so run 39 and survive one lost zone |
| Hashing | 2.5 GB/s / 1 GB/s per core | about 3 cores in total |
| Disk reads | 5,000/s / 780 disks | about 6.4 reads/s for each disk, before parity repair |

**What the numbers say:** Hashing is cheap, and the metadata request rate is modest. The cost is in disks, and the risk is in the delete path.

**Small files:** A content row and a reference row take about 350 bytes, or 1,050 bytes with three replicas. If SSD costs five times as much as hard disk per byte, that equals about 5,250 bytes of hard disk. Deduplication saves 0.30 x 1.67 = 0.5 bytes of hard disk for each logical byte. The break-even size is therefore about 10 KB, and I round the threshold up to 16 KB.

## **API:**

```text
PUT    /{bucket}/{key}     body, checksum, request_id, if_match?, if_none_match?
                           -> 200 etag | 400 bad checksum | 412 precondition failed
GET    /{bucket}/{key}     range?          -> 200 or 206 bytes, etag | 404
HEAD   /{bucket}/{key}                     -> size, etag, modified_at | 404
DELETE /{bucket}/{key}     request_id      -> 204, also when the name is absent
COPY   source -> target    request_id      -> 200 etag, and no bytes move
LIST   /{bucket}?prefix=&after=&limit=     -> names in order, next cursor

POST   /{bucket}/{key}/uploads             -> upload_id
PUT    /uploads/{id}/parts/{n}   body      -> part etag
POST   /uploads/{id}/complete    part list, request_id -> 200 etag
DELETE /uploads/{id}                       -> 204
```

- The client library creates `request_id` and reuses it when it retries. The server creates one if the client sends none, but then a retry is a new request.
- Permission is always checked on a bucket and key. No public call accepts a hash in place of a name.
- The `PUT` reply looks the same for a new file and for a duplicate. The caller never learns that a copy existed.
- `COPY` gives a client a normal way to avoid an upload when it already knows a source that it may read.

## **Data model:**

```text
objects        key (bucket, key)                       partitioned by key range
    account, content_id?, blob_id, ref_id, size, etag, user_meta, modified_at

outcomes       key (bucket, key, request_id)           same shard as objects
    COMMITTED(content_id, reply) | DELETED | ABORTED, expires_at

outbox         rows on the object shard: release(content_id, ref_id)
                                      or drop(blob_id) for content that is not shared

contents       key (account, sha256, size) = content_id   partitioned by hash
    blob_id, created_at

refs           key (content_id, ref_id)                same shard as contents
    ref_id = (bucket, key, request_id)
    state = PENDING | LIVE, token, acquired_at

blobs          key blob_id                             partitioned by blob_id
    pieces [(extent, offset, length, crc)], chunk hashes, wrapped data key

delete_queue   key blob_id, not_before
```

- **Two partition schemes:** Names are split by key range, so `LIST` reads neighboring rows. Content is split by hash, so load spreads evenly. One upload therefore touches two shards, and the write path must handle a crash between them.
- **Reference rows:** Each reference is a row with its own identity. Adding or removing the same row twice has the same effect as doing it once, so retries are safe.
- **`blob_id` in the object row:** A blob keeps its id for as long as any reference exists. The object row can hold it, so a `GET` never needs the content index.
- **`blob_id` is never reused:** A delete names a `blob_id` and never a hash. A late delete cannot hit a newer copy of the same file.
- **Metadata store:** Each shard has three replicas in three zones and commits through a majority. Shard leaders serve the reads, which gives the consistency target.

## **Architecture:**

```text
 clients
    |
 load balancer
    |
 +-----------------------------+      1 stage bytes      +----------------------+
 | front ends (stateless)      |------------------------>| extent store         |
 | auth, quota, hash, stream   |<------------------------| append-only extents  |
 +-----------------------------+      read bytes         | 3 zones, 9+6 coding  |
    |  3 commit name      |  2 acquire reference         +----------------------+
    v                     v                                   ^            ^
 +----------------+   +---------------------+                 |            |
 | object index   |   | content index       |          compact, repair   delete by
 | key ranges     |   | hash partitions     |                 |          blob_id
 | outcome,outbox |   | contents, refs      |          +-------------+     |
 +----------------+   +---------------------+          | storage     |     |
    |        ^            ^        |                   | workers     |     |
    | outbox | check      | release| no references     +-------------+     |
    v        |            |        v                                       |
 +--------------------------------------+      delete_queue (2 days)       |
 | release worker, resolver, sweeper,   |--------------------------------->|
 | reconciler                           |
 +--------------------------------------+
```

**Write path:**

1. The front end checks permission and quota. It then streams the body to a new private blob on three zones and hashes it on the way. A client checksum that does not match ends the request.
2. It calls `acquire` on the content shard. The call adds a `PENDING` reference and returns the blob to use. This is the new blob for a new file, or the existing blob for a duplicate.
3. It commits the name on the object shard in one transaction. The transaction writes the object row, the outcome row, and an outbox row that releases the content of any replaced object.
4. It replies. If `acquire` returned a different `blob_id` from its own staged blob, the file was a duplicate, and it puts the staged blob in the delete queue. It must compare the ids. A repeated `acquire` finds the row that the first call created, and that row points to the staged blob itself.

Files up to 8 MB can wait in memory until the hash is known. A likely duplicate is then acquired first and never reaches a disk.

**Read path:** Read the object row from its shard leader, look up the pieces by `blob_id`, stream them, and check each chunk against its hash. The blob locations can be cached, because a stale entry causes a miss and a new lookup.

**Copy path:** `COPY` has no staged bytes. It adds a `PENDING` reference only if the content row still exists, and then it commits the new name in the usual way. If the content row is gone, the source has changed, so the front end reads the source name again. A source with no `content_id` is copied as a normal upload.

**Delete path:** Remove the object row, write the outbox row and save the outcome under the `request_id` in one transaction, and then reply. The saved outcome stops a late retry from deleting a newer object with the same name. Everything after that happens in the background.

## **Deep dives:**

### 1. The race between upload and cleanup

A bad order loses data. Suppose cleanup sees no references, an upload then finds the content and reuses it, and cleanup then deletes the bytes. The upload returned success for a file that is gone.

Two rules prevent this:

- **Order:** A reference exists before the name that needs it, and it is released only after that name is gone.
- **Lock:** `acquire` and the sweeper lock the same content row, so one of them always sees the work of the other.

```python
# Content shard. Each function is one transaction on one shard.
def acquire(content_id, ref_id, staged_blob):
    if db.now() - staged_blob.created_at > STAGE_LIMIT:   # 24 hours
        raise Retry("staged bytes may be collected")
    with content_db.transaction() as tx:                  # any exit ends the locks
        tx.insert_if_absent(contents, content_id, blob_id=staged_blob.id)
        row = tx.get(contents, content_id, lock="SHARED")
        if row is None:                                   # swept just now
            raise Retry("run the transaction again")
        tx.insert_if_absent(refs, (content_id, ref_id),
                            state="PENDING", token=new_id(), acquired_at=db.now())
        return row.blob_id            # a duplicate if it differs from staged_blob.id

def sweep(content_id):
    with content_db.transaction() as tx:
        row = tx.get(contents, content_id, lock="EXCLUSIVE")
        if row is None or tx.exists(refs, prefix=content_id):
            return                                        # PENDING rows count too
        tx.delete(contents, content_id)
        tx.insert(delete_queue, row.blob_id, not_before=db.now() + TWO_DAYS)
    # The transaction released the lock, also after an error.
```

There are only two possible orders:

- **Upload first:** The sweeper waits for the exclusive lock, sees the new reference and stops.
- **Sweeper first:** The content row is gone. The upload inserts a new row that points to its own staged bytes. The old blob has a different id, so its later deletion does no harm.

The server always has the staged bytes, or still holds them in memory, so the second case never needs help from the client. No lock is held while file bytes move.

### 2. A crash between the two shards

`acquire` and the name commit are on different shards. Two-phase commit would work, but it holds locks across shards. I use the outcome row as the single decision point.

```python
# Object shard, one transaction. The lock is on the key itself,
# so it also works when the name has no row yet.
def commit_name(name, request_id, content_id, blob_id, precondition):
    with object_db.transaction() as tx:
        old = tx.get(objects, name, lock="EXCLUSIVE")
        done = tx.get(outcomes, (name, request_id))
        if done is not None:
            if done.state == "ABORTED":
                raise Retry("use a new request_id")
            if done.state == "DELETED" or done.content_id != content_id:
                raise Conflict("same request_id for a different request")
            return done.reply                             # a safe retry
        check(precondition, old)
        reply = make_reply(content_id)
        tx.put(outcomes, (name, request_id), COMMITTED(content_id, reply))
        tx.put(objects, name, content_id=content_id, blob_id=blob_id,
               ref_id=(name, request_id))
        if old is not None:
            tx.insert(outbox, release(old.content_id, old.ref_id))
        return reply

# Background job for references that stay PENDING for more than one hour.
def resolve(ref):
    name, request_id = ref.ref_id
    with object_db.transaction() as tx:
        obj = tx.get(objects, name, lock="EXCLUSIVE")
        tx.insert_if_absent(outcomes, (name, request_id), ABORTED)
        keep = (obj is not None and obj.ref_id == ref.ref_id
                and obj.content_id == ref.content_id)
    if keep:
        content_db.update(refs, ref.key, state="LIVE", only_if_token=ref.token)
    else:
        content_db.delete(refs, ref.key)
        sweep_candidates.add(ref.content_id)
```

The key lock matters most for a new name. Without it, a slow commit and the resolver could both see no outcome row. The commit could then replace `ABORTED` with `COMMITTED` after the resolver had removed the reference, and the content could be deleted under a live name.

The object row, the outcome row and the outbox row are on one shard, because shards split only between names. The code above shows shared content. A replaced small file writes `drop(blob_id)` to the outbox instead.

| Crash point | State left behind | Cleanup |
|---|---|---|
| While staging bytes | A blob that no row uses | A collector removes staged blobs older than 48 hours |
| After `acquire` | A `PENDING` reference and no name | The resolver writes `ABORTED` and removes it |
| After the name commit, before the reply | A complete object | The client retries and gets the stored reply |
| After a delete, before the release | An outbox row | The release worker retries until it succeeds |

The `ABORTED` row matters. A slow front end may wake up after the resolver has decided. Its commit finds that row and fails, so it cannot create a name without a reference. The row stays for 7 days, and front ends drop any request that is older than one hour.

The token matters too. A late retry can add a reference again after a delete released it. Without the token, a slow resolver could mark that new row `LIVE` from an old decision, and the content would never be cleaned. That error only wastes space, but it adds up.

### 3. Why reference rows and not a counter

A counter changes twice when a message is delivered twice. A count that is too low deletes live data. A row with an identity can be added or removed any number of times. The rows also answer the question "who still uses this content?", which support staff and audits need.

The price is 300 GB for one copy at this scale. Rows also remove a lock problem. Many uploads of the same file can hold the shared lock together, while a counter would make each of them wait for an exclusive lock.

### 4. The hash

I use SHA-256 and put the account and the size in the identity. With 2 trillion different files, which is about 1,000 times our size, the chance of any accidental match is about (2 x 10^12)^2 / 2^257, or 2 x 10^-53. Disk errors and software bugs are far more likely, so I do not compare bytes on each upload.

MD5 is a bad choice, because people can build two different files with the same MD5. An attacker could then make one name return another file.

**Large files in parallel parts:** A plain SHA-256 must read the file in order, but parts arrive in any order. I hash fixed chunks of 8 MB and then hash the size and the ordered list of chunk hashes. All parts except the last must be a multiple of 8 MB. The identity is then the same for a single `PUT` and for any part size. A 1 TB file has 125,000 chunks, so its list takes 125,000 x 32 bytes = 4 MB. The chunk hashes also let a range read check only the chunks that it uses. Chunk hashes and the final hash get different prefix bytes, so one can never be confused with the other.

### 5. Whole files or chunks

| Choice | Finds | Index size for 7 PB | Cost to the design |
|---|---|---|---|
| Whole file | Exact copies | 1.4 B rows | One reference for each object |
| Fixed 4 MB chunks | Copies with edits in place | at least 1.75 B rows, because the last chunk of a file is often short | A chunk list for each object |
| Content-defined chunks, 64 KB average | Files with inserted or moved data | about 110 B rows, or 11 TB at 100 bytes | Many small reads for each file, and a much heavier cleanup |

I choose whole files, because the stated goal is to avoid duplicate files. I would move to chunks only after a measurement shows large savings, for example on daily backups. Compressed or encrypted files rarely gain from chunks.

### 6. Scope, security and privacy

- **Hash as a password:** A user who knows only a hash must not be able to get the file. The API therefore never accepts a hash as proof of access.
- **Existence test:** If a duplicate upload is skipped or visibly faster, a caller can learn that somebody already has the file. Sending all bytes and hiding the result in the reply removes the direct signal. Keeping the scope inside one account limits what a timing difference could reveal.
- **Encryption:** Each blob has a random data key, and the account key wraps it. All names that share the blob belong to one account, so this fits. Deleting the account key makes all of its data unreadable.
- **Across accounts:** A shared copy needs a service-owned key or a key derived from the content. Both weaken isolation between customers. Customer-managed keys and "delete my data" promises also become harder to keep. I would allow it only for a group of accounts that agree to it, with a `dedup_domain` in place of the account in the identity.

### 7. Storage layout and durability

- **Extents:** Blobs are appended to extents of about 1 GB, so small files do not cause many small disk writes. A large blob is stored as several pieces.
- **Coding:** A new extent has one full copy in each of three zones. A worker later seals it and codes it as 9 data and 6 parity fragments, with 5 fragments in each zone. It reads the coded fragments back and checks them before it drops the full copies.
- **Loss of a zone:** Losing a zone removes 5 of 15 fragments. Ten remain and nine are needed, so one more failure is still safe.
- **Holes:** Deleted blobs leave holes. A worker copies the live blobs out of an extent that is less than 70% live. It updates only the `blobs` row, so names and content rows do not change.
- **Larger impact of a loss:** One lost blob may now break many names. I check chunk hashes on reads, scan all data in the background, and repair the extents with the fewest healthy fragments first. I would also keep one more parity fragment for content with thousands of references.

### 8. Hot spots and sharding

- **Popular content:** Shared locks let uploads of one file run together. The sweeper is the only code that takes the exclusive lock, and it looks only at content whose last reference was released.
- **Popular object:** Front ends cache hot blobs by `blob_id`. The bytes behind an id never change, so this cache needs no invalidation.
- **Key ranges:** Names that start with a date send all new writes to the last range. The control plane splits busy ranges, and a quota for each account protects the others.
- **Shard count:** Start with 32 object shards of about 25 GB and 64 content shards of about 9 GB. Both can split without a pause for users.

### 9. Proving that nothing is wrong

The main invariant is: every object row has a reference row, a content row and a readable blob. A weekly job joins snapshots of the tables.

- **Missing reference:** This is an emergency. Stop all deletes, add the reference and page a person.
- **Extra reference:** This is only waste. Remove it with the resolver rule if it is older than 7 days.
- **Undo period:** Bytes stay for two days after the sweeper removes a content row. An operator can therefore reverse a cleanup bug. If 43 TB of logical data expires each day, two days hold about 43 x 0.7 x 2 = 60 TB of unique data, which is under 1% of the store.

## **Trade-offs:**

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Unit | Whole file | Chunks | It meets the goal with a far smaller index. It misses similar files. |
| Scope | One account | All customers | It keeps keys, deletion and privacy simple. It saves less. |
| Time of deduplication | During upload | Background job only | Space is saved at once. The upload pays one more metadata call. |
| Upload of a duplicate | Client sends all bytes | Hash first, skip the bytes | It proves that the client has the file. It wastes bandwidth. |
| References | One row for each use | Counter | Retries are safe and owners are visible. It uses more metadata. |
| Cross-shard write | Pending reference and outcome row | Two-phase commit | No lock spans two shards. Cleanup jobs are required. |
| Protection | 9 + 6 coding | Three copies | It uses 1.67x instead of 3x. Repair must read nine fragments. |
| Name partitions | Key ranges | Hash of the key | `LIST` is cheap. Hot ranges need splits. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Content index is down | Duplicates cannot be found | Commit the staged blob as private content with no `content_id`, and deduplicate it later. If an `acquire` was sent and its result is unknown, copy the bytes to a new blob and commit the copy, because a content row may already point to the first blob and cleanup could delete it. Reads continue. |
| Object shard loses its leader | Its names pause for a few seconds | A replica in another zone takes over. Clients retry with the same `request_id`. |
| Zone is lost | Less spare capacity | Read any nine fragments, and write new extents with an agreed lower protection until the zone returns |
| Bad fragment | None for the caller | The hash check finds it, other fragments replace it, and repair starts |
| Release worker stops | Garbage grows | Alert on the age of the oldest outbox row. No data is at risk. |
| Bug in the sweeper | Live content may be removed | Halt when deletes pass a daily limit, and restore from the two-day hold |
| Clock error on one shard | A staged blob could look new or old | Use the shard leader's clock, alert on clock drift, and keep a full day between the 24-hour and 48-hour limits |

**Page on:** Any missing reference, any read that finds no blob, error rate and p99 latency by operation, and extents with fewer than 11 healthy fragments.

**Watch:** Logical bytes, unique bytes and raw bytes for each account, and the ratio between them. Also watch the oldest `PENDING` reference, the outbox age, the size of the delete queue, holes in extents, and the repair backlog.

**Tests:** Stop the process after each step of the write path and check the invariant. Run random orders of upload, retry, delete, resolve and sweep in a model with only two names and two files. Then remove the reference check from `sweep` and confirm that the test fails.

## **Follow-ups:**

1. **Whole files or chunks?** I choose whole files first. Deep dive 5 compares the choices. The measured savings decide whether chunks are worth 80 times more index rows.
2. **What about hash collisions?** An accidental SHA-256 match is less likely than any other failure in the system. If policy requires proof, compare the bytes in the background before the private copy is dropped.
3. **What if two clients upload the same new file together?** Both stage their bytes. One insert of the content row wins, and the other caller gets the winner's blob. The loser's bytes go to the delete queue.
4. **How is delete against upload kept safe?** Deep dive 1 has the code. The upload takes a shared lock and adds a reference. The sweeper takes an exclusive lock and checks again before it removes anything.
5. **Why not a counter?** Repeated messages corrupt a counter, and a hot counter needs an exclusive lock. Deep dive 3 has the details.
6. **What does a crash leave?** It leaves staged bytes, a pending reference or an outbox row. Each one has its own cleanup job, and none can break an existing name.
7. **Can the client skip the upload?** Yes, with `COPY` from a name that it may read. A general "do you have this hash?" call reveals which files exist. It would also need a challenge that proves the client holds the whole file.
8. **Should we deduplicate across customers?** Not by default. Deep dive 6 gives the reasons. For billing, charge each customer for logical bytes. Charging for physical bytes would change one person's bill when another person deletes a file.
9. **What if one file is uploaded millions of times?** Reference inserts share the lock, and small writes are grouped into one log flush. One million references take about 150 MB for one copy, which fits in one shard. Far larger counts can be split into buckets, and the sweeper then checks every bucket.
10. **How do you hash a 1 TB file?** Hash chunks of 8 MB in parallel, and then hash the list. Deep dive 4 explains why the result does not depend on the part size.
11. **What if the deduplication index is down?** Accept the upload as a private blob. Deduplication saves money, so its failure must not block writes. A name that uses shared content still puts its release in the outbox, which waits.
12. **Is it worth building?** Hash a sample first. The size of every object is already in the metadata, so choose about 1/1,000 of the distinct sizes in bytes and hash every file of those sizes. Identical files have the same size, so all copies of a chosen file stay together, and the job reads only a small part of the data. Take the choice separately within each size range, so large files are represented. A random sample of files would miss most pairs and report savings that are too low. Weight the result by bytes, and compare it with the cost of the index and the team.
13. **How do you clean up existing data?** Scan the store and hash each blob. Then run each object through the normal write path as an internal overwrite with `if_match`, and keep the old modified time. A user write that arrives first wins. Limit the disk rate, and start with large files, because they save the most for each metadata row.

## **What a strong answer shows at each level:**

The source shows no level for this question, so this list is a coaching guide.

- **Mid-level:** The candidate separates names from content, uses a strong hash, and adds references. They store bytes outside the metadata database and explain upload, read and delete correctly. They notice that delete cannot remove shared bytes at once.
- **Senior:** The candidate raises the delete race without a prompt and writes the lock code. They handle a crash between the two indexes, make retries safe, and show the savings with arithmetic. They explain why a hash must not grant access.
- **Staff:** The candidate asks for a duplicate measurement before building and compares deduplication with erasure coding. They decide the scope from security, encryption and billing needs. They keep writes working when the index fails, and they plan the invariant check, the undo period and the cleanup of old data.

**Plan for 60 minutes:** Spend 7 minutes on questions, 5 on numbers, 8 on the API and tables, and 10 on the write, read and delete paths. Spend 15 on the race and the crash cases with pseudocode. Use 7 for scope and chunks, 5 for failures, and 3 for your own questions.

**Mistakes to avoid:**

- Do not spend the round on general S3 features. The question is about duplicates and cost.
- Do not say "keep a reference count" and move on. The interviewer will ask about the race.
- Do not delete bytes by hash.
- Do not hold a lock while file bytes are written.
