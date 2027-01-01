# o050: Image storage and sharing with content deduplication, answer

**Short version:** Keep one row per user image and one row per unique content hash. Clients send bytes straight to object storage under a fresh key, and the server verifies the SHA-256. One database transaction then either adopts those bytes as the blob or points the image at the existing blob. A delete removes the user's reference and records a cleanup check in the same transaction. The check deletes the blob only when no reference remains. A cleanup task names one exact object key, so it can never remove bytes from a newer upload.

All volumes are my assumptions from `question.md`. The source gives none.

## **Clarify:**

I would ask these questions first and state a default for each one.

1. Does "identical" mean the same bytes? I assume yes. Similar images are a different problem.
2. Is deduplication global or per user? The prompt says global, so I store content once across users.
3. May the service reveal that some content already exists? I assume no, because that would leak what other people store.
4. How large are the files? I assume 3 MB on average and 100 MB at most.
5. Who can view an image? I assume the owner, plus anyone who holds a share link that is still valid.
6. How quickly must deleted bytes disappear? I assume access ends when the delete commits, and the bytes go within 60 seconds at p99.
7. Is there an undo? I assume no.

I would then name the two rules that the design must never break:

- **Safety:** A visible image always points to a blob whose bytes exist and match its hash.
- **Cleanup:** Bytes that no image refers to are removed eventually, and usually within a minute.

Safety comes first. An extra copy costs a little money for a short time, but a missing blob loses user data.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Upload rate | 20M / 86,400 s | about 231 per second, 1,160 at peak |
| Upload bandwidth | 231 x 3 MB | about 0.7 GB/s, 3.5 GB/s (28 Gbps) at peak |
| View rate | 400M / 86,400 s | about 4,630 per second, 23,000 at peak |
| View bandwidth | 4,630 x 3 MB | about 14 GB/s, 69 GB/s (556 Gbps) at peak |
| Origin reads at a 95% CDN hit rate | 69 GB/s x 5% | about 3.5 GB/s at peak |
| Delete rate | 2M / 86,400 s | about 23 per second, 116 at peak |
| New bytes before deduplication | 20M x 3 MB | 60 TB per day, 21.9 PB per year |
| New bytes after 30% savings | 60 TB x 0.7 | 42 TB per day, 15.3 PB per year |
| Metadata at about 1 KB per image with indexes | 20M x 1 KB | 20 GB per day, 7.3 TB per year |

The yearly storage figures ignore deletes and replication. The numbers lead to four decisions:

- **Bytes skip the API servers:** A 28 Gbps upload peak should go directly to object storage.
- **Views need a CDN:** The CDN removes most of the 556 Gbps peak. Shared blobs also share cache entries.
- **The write rate is modest:** About 1,160 commits per second fits a transactional database. I can therefore choose correctness over a clever lock-free scheme.
- **Hashing is cheap:** At an assumed 300 MB/s per core, a 3.5 GB/s peak needs about 12 busy cores. I would run about 40 for headroom.

An accidental SHA-256 collision is not a practical risk. With 100 billion blobs, the chance is about (10^11)^2 / 2^257, or roughly 4 x 10^-56.

## **API:**

| Call | Purpose |
|---|---|
| `POST /v1/uploads` | Creates an upload session and returns signed upload addresses |
| `GET /v1/uploads/{uploadId}` | Returns the state, the parts received and new addresses for missing parts |
| `POST /v1/uploads/{uploadId}/complete` | Finishes the object, verifies it and commits the image |
| `DELETE /v1/uploads/{uploadId}` | Cancels an unfinished upload |
| `GET /v1/images/{imageId}` | Checks access and returns metadata plus a short-lived signed address |
| `DELETE /v1/images/{imageId}` | Removes the caller's image |
| `POST /v1/images/{imageId}/links` | Creates a share link |
| `DELETE /v1/links/{linkId}` | Revokes a share link |
| `GET /v1/shared/{token}` | Opens an image through a share link |

```text
POST /v1/uploads
Idempotency-Key: 7c1e...
{ "sizeBytes": 100000000, "contentType": "image/png",
  "claimedSha256": "9f86..." }

201 Created
{ "uploadId": "up_42", "partSize": 8000000, "partCount": 13,
  "parts": [ { "number": 1, "url": "..." } ],
  "urlExpiresAt": "+15 min", "sessionExpiresAt": "+24 h" }

POST /v1/uploads/up_42/complete
{ "parts": [ { "number": 1, "etag": "..." } ] }

200 OK   { "imageId": "img_7", "state": "COMMITTED" }
202 Accepted   { "state": "VERIFYING" }      (large file, client polls)
422 Unprocessable   { "error": "HASH_MISMATCH" }
```

- **Retries:** A repeated create call returns the same session. A repeated complete call returns the same `imageId`.
- **Delete:** The call returns 204, and a repeat by the owner also returns 204. Other callers get 404, so the API does not confirm that an image exists.
- **Silent deduplication:** No response says that the content was a duplicate.

## **Data model:**

```text
uploads
  upload_id PK, owner_id, idempotency_key, claimed_sha256, size_bytes
  object_key          -- "o/{upload_id}", never reused
  store_upload_id     -- multipart ID from the object store
  state               -- PENDING | VERIFYING | COMMITTED | FAILED | EXPIRED
  verified_sha256, image_id, expires_at
  UNIQUE (owner_id, idempotency_key)

blobs
  sha256 PK           -- one row per unique content
  object_key          -- the physical object that holds the bytes now
  size_bytes, detected_type
  state               -- LIVE | DELETING | BLOCKED

images
  image_id PK         -- random, user-facing
  owner_id, sha256, file_name, created_at, deleted_at
  INDEX (owner_id, created_at)
  INDEX (sha256) WHERE deleted_at IS NULL     -- the reference index

share_links
  link_id PK, token_hash UNIQUE, image_id, expires_at, revoked_at

outbox
  event_id PK, type (CHECK_BLOB | DELETE_OBJECT), sha256, object_key,
  created_at, done_at
```

- **Unique hash:** The primary key on `sha256` enforces deduplication. Two transactions cannot both create a blob row for one hash.
- **Separate physical key:** The hash is the logical identity, and `object_key` names one physical copy. Deep dive 3 shows why this split matters.
- **References as rows:** The live `images` rows are the truth, so no counter can drift from them.
- **Database:** I would use a distributed SQL database, because an image row and a blob row must change in one transaction. A single PostgreSQL primary is enough for a first version.

## **Architecture:**

```text
                    (1) create session, (3) complete
   Client ------------------------------------------> API service
     |                                                 |      |
     | (2) signed PUT of parts                         |      | transaction
     v                                                 |      v
   Object store  <--- complete, read ---  Verifier <---'   Metadata DB
     ^      ^                             (SHA-256,         uploads, blobs,
     |      |                              type check)      images, outbox
     |      |                                                 |
     |      '---- delete one exact key ---- Cleanup <---------'
     |                                      workers   outbox relay
     |                                         |
   CDN  <------------- purge ------------------'
     ^
     |  signed address (5 min)         Reconciler (daily safety net)
   Viewer  <--- API checks access      compares objects with blob rows
```

**View path:** The API loads the image row or the share link and checks access. It joins to the blob and signs a CDN address for `object_key`. The CDN caches by object key, so all owners of the same content share one cache entry. The signature carries the caller's file name, because the names can differ. The CDN edge checks the signature and sets the `Content-Disposition` header from that signed name on every request, including cache hits. If the object store set the header instead, the cache could send one owner's file name to another owner.

**Storage abstraction:** The rest of the code sees a small `BlobStore` interface with `start_upload`, `sign_part`, `list_parts`, `complete`, `open`, `delete` and `sign_read`. Tests use an in-memory version that can fail at any step.

## **Deep dives:**

### 1. Where and when the hash is computed

| Place | Benefit | Problem | My use |
|---|---|---|---|
| Client, before upload | It finds transfer damage early. | A client can lie or have a bug. | It is an optional claim. |
| API server, in the stream | It needs one pass. | All upload bytes cross the API servers. | I do not use it. |
| Verifier, after upload | The server reads the real bytes. | It costs one extra read. | It is the source of truth. |

The server must verify the hash before it commits. Suppose it trusted the client. An attacker could register harmful bytes under the hash of a popular image, and every later user of that hash would see the wrong picture.

For a small file, some object stores can check a full SHA-256 during a single PUT. The signed request then includes the expected digest, and the store rejects other bytes. A multipart upload is different. A store such as S3 reports a SHA-256 built from the part digests, and that value is not the SHA-256 of the whole file. The verifier therefore streams the finished object once.

The digest is saved twice. It goes to `uploads.verified_sha256` after verification, so a retry skips the read. It goes to `blobs` and `images` in the final transaction.

### 2. The commit transaction

By this point the bytes are durable and verified, but no user can see them. This transaction makes them visible. The SQL uses PostgreSQL style at the READ COMMITTED level.

```sql
BEGIN;
-- 1. Lock the session. If COMMITTED, return its image_id and stop.
--    If FAILED or EXPIRED, reject.
SELECT * FROM uploads WHERE upload_id = :u FOR UPDATE;

-- 2. Common case: the blob is live. The shared lock blocks cleanup only.
SELECT object_key FROM blobs
 WHERE sha256 = :h AND state = 'LIVE' FOR SHARE;

-- 3. If step 2 found no row: create the blob, or revive a dying one.
INSERT INTO blobs (sha256, object_key, size_bytes, detected_type, state)
VALUES (:h, :my_key, :size, :type, 'LIVE')
ON CONFLICT (sha256) DO UPDATE
   SET object_key = EXCLUDED.object_key, state = 'LIVE'
 WHERE blobs.state = 'DELETING';

-- 4. Read the row again. If BLOCKED, reject the upload.
--    If its object_key is not mine, my bytes are a spare copy.
INSERT INTO outbox (type, object_key) VALUES ('DELETE_OBJECT', :my_key);  -- spare only

-- 5. Add the reference and close the session.
INSERT INTO images (image_id, owner_id, sha256, file_name) VALUES (...);
UPDATE uploads SET state = 'COMMITTED', image_id = :i WHERE upload_id = :u;
COMMIT;
```

If the row is `BLOCKED`, the transaction does not add an image. It marks the session `FAILED` and records the cleanup of the uploaded object.

### 3. Deletion of a shared blob

A user's delete changes only that user's reference:

```sql
BEGIN;
UPDATE images SET deleted_at = now()
 WHERE image_id = :i AND owner_id = :me AND deleted_at IS NULL
 RETURNING sha256;
INSERT INTO outbox (type, sha256) VALUES ('CHECK_BLOB', :h);  -- if a row changed
COMMIT;
```

The image is gone for its owner and for its share links as soon as this commits. A cleanup worker then handles `CHECK_BLOB`:

```sql
BEGIN;
SELECT object_key FROM blobs
 WHERE sha256 = :h AND state = 'LIVE' FOR UPDATE;     -- waits for open commits
SELECT 1 FROM images
 WHERE sha256 = :h AND deleted_at IS NULL LIMIT 1;    -- a new statement
-- If a reference exists, stop. Otherwise:
UPDATE blobs SET state = 'DELETING' WHERE sha256 = :h;
INSERT INTO outbox (type, sha256, object_key)
VALUES ('DELETE_OBJECT', :h, :old_key);
COMMIT;
```

The `DELETE_OBJECT` worker deletes that exact key and purges it from the CDN. It then removes the blob row only if the row is still `DELETING` and still holds the same key.

Three details make this safe:

- **The lock comes before the check:** An open upload commit holds the shared lock, so cleanup waits for it. The reference check is a separate statement, so it sees the reference that the upload just added.
- **The check runs after the delete commits:** Suppose two last references are deleted together. If each delete looked for other references inside its own transaction, each could still see the other one, and neither would clean up. Here both deletes commit first, and each leaves a check. The later check sees zero references.
- **Every upload has its own object key:** An upload that finds a `DELETING` row installs its own new key. The old task still names the old key, so a slow worker cannot delete the new bytes. If the key were only the hash, a delayed delete could destroy a fresh upload.

### 4. The four sequences

**Normal upload:**

```text
Client        API            Object store     Verifier        DB
  |--create--->|--insert PENDING session------------------------>|
  |<--URLs-----|                 |               |               |
  |--PUT parts------------------>|               |               |
  |--complete->|--finish object->|               |               |
  |            |--verify-------------------------->|             |
  |            |                 |<--read stream-|               |
  |            |<--hash H, type PNG--------------|               |
  |            |--commit: blob H (key A) + image + session------>|
  |<--img_1----|                 |               |               |
```

**Concurrent duplicate upload:**

```text
Upload A (key A)                    Upload B (key B)
  verify -> H                         verify -> H
  insert blob H, key A                insert blob H, key B  ... waits on key H
  add img_1, COMMIT                   conflict: row is LIVE with key A
                                      add img_2 -> blob H
                                      outbox: delete object key B, COMMIT
Result: two images, one blob row, and key B is removed soon after.
```

**Failed upload:**

```text
Client sends parts 1 to 5, then loses the network
  returns within 24 h -> GET session -> store lists parts 1 to 5
                      -> new URLs for parts 6 to 13 -> complete
  never returns       -> expiry job: PENDING -> EXPIRED (conditional update)
                      -> outbox: abort multipart upload, delete the key
  hash mismatch       -> session FAILED, 422 to the client
                      -> outbox: delete the key
```

**Deletion of the last reference:**

```text
Owner       API            DB                    Cleanup        Store / CDN
  |--DELETE->|--mark image, outbox CHECK_BLOB--->|                |
  |<--204----|              |--event------------>|                |
  |          |              |<--lock, no refs,---|                |
  |          |              |   DELETING + event |                |
  |          |              |--DELETE_OBJECT---->|--delete key--->|
  |          |              |                    |--purge CDN---->|
  |          |              |<--remove blob row if key unchanged  |
```

### 5. The consistency boundary

The database and the object store cannot share a transaction. I therefore make the database the only authority, and I choose an order that fails safely:

- **On upload:** The bytes come first, and the metadata comes second. A crash leaves an unused object, which is harmless.
- **On delete:** The metadata comes first, and the bytes come second. A crash leaves an unused object again.

| Crash point | State left behind | Recovery |
|---|---|---|
| Some parts sent | Session `PENDING` | The client resumes, or the session expires. |
| Object finished, API died | Session `PENDING`, object exists | The retried complete call finds the object and continues. |
| Hash verified, commit not done | Session `VERIFYING` with a saved hash | A retry or a worker runs the commit. |
| Commit done, reply lost | Session `COMMITTED` | The retry returns the same `imageId`. |
| Spare copy not deleted | Outbox event is open | The relay delivers the event again. |
| Object deleted, blob row remains | Row is `DELETING` | The retried delete succeeds on a missing key, then removes the row. |

**Reconciler:** A daily job reads an object inventory. It removes an object only when its upload session is `COMMITTED`, `FAILED` or `EXPIRED` and no blob row holds its key. The commit requires an open session, so a closed session can never adopt that object later. The job also checks that each `LIVE` row has its object, and it pages a person if one is missing.

### 6. The race table

| Race | Who wins | Action for the loser |
|---|---|---|
| Two uploads, new hash | The first insert on the primary key wins. | The second upload uses the winner's blob and queues deletion of its own object. |
| Two uploads, `DELETING` row | The first upsert installs its key. | The second one sees a `LIVE` row and acts as above. |
| Upload commits before the cleanup check | The upload wins. | Cleanup finds a reference and stops. |
| Cleanup marks `DELETING` before the upload commits | Both succeed. | The upload revives the row with its own key. The old key is still deleted. |
| Late object delete after a revival | The live blob is safe. | The task deletes the old key, and its conditional row removal matches nothing. |
| Two last deletes together | Both succeed. | Both checks run. One marks the blob, and the other finds no `LIVE` row and stops. |
| Session expiry against complete | The first lock on the session row wins. | A late complete gets 409 and starts again. A late expiry does nothing. |
| Two complete calls for one session | The first one commits. | The second returns the stored `imageId`. |

### 7. Privacy

A fast "already stored" reply is a side channel. A person who holds a file could learn that another user has it. A person who holds only a hash could try to claim the content.

- The server always asks for the full bytes when the content is not already in the caller's own library.
- A caller can skip the upload only when they own a live image with that hash. The server creates the new reference in a transaction that takes the same shared lock on a `LIVE` blob. If that fails, the client uploads as usual.
- Reads always go through an image ID or a share token. No public endpoint accepts a hash.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Hash authority | Server side verifies | Trust the client | One extra read prevents poisoned content. |
| Physical key | New key per upload | Key equals hash | A delayed delete cannot hit new bytes. The cost is one more lookup. |
| References | Indexed image rows | Counter on the blob row | Rows cannot drift, and deletes do not contend on one row. A counter gives a cheaper zero test. |
| Cleanup | Event after each delete, plus a daily check | Sweep only | Removal is prompt. The cost is an outbox and workers. |
| Duplicate uploads | Send the bytes, then drop them | Skip the transfer | We save storage and protect privacy. We give up some upload bandwidth. |
| Scope | Global | Per user | The prompt asks for global. Per-user scope would be simpler and would leak less. |
| Encryption | Keys held by the service | A key per user | A key per user makes equal files look different, so global deduplication stops working. |
| Verification | Wait for small files, 202 for large ones | Always asynchronous | Most users get an image ID in one call. |

A counter is also correct if it changes in the same transaction as the image row and the delete tests for zero. I prefer rows because a retry cannot count twice, and because support staff can see which images hold a blob.

## **Failure modes and monitoring:**

| Failure | User impact | Response |
|---|---|---|
| Object store rejects writes | Uploads fail | Clients back off and resume. Views continue from the CDN and replicas. |
| Metadata primary fails | Uploads and deletes pause | A replica takes over. A synchronous copy prevents lost commits. |
| Verifier is overloaded | New images appear late | Scale on queue age, and limit each user. |
| Cleanup workers stop | None at first | Events wait in the outbox. An alert fires on the oldest event. |
| CDN purge fails | An issued address may still work | Retry the purge. The signature also expires within 5 minutes. |
| Bytes are damaged in storage | One image fails to open | The store repairs from redundancy. If that fails, restore from the second region. |
| Bug deletes live blobs | Data loss | Stop cleanup with a kill switch, then recover from an isolated copy with short retention. |

**Metrics to watch:**

- **Safety:** The number of `LIVE` blobs with a missing object should be zero. I would page on one.
- **Cleanup:** I track the time from the last delete to object removal at p50 and p99, and the age of the oldest open event.
- **Uploads:** I track the success rate, resume rate, hash mismatch rate and p95 time from complete to commit.
- **Deduplication:** I track logical bytes divided by stored bytes, and the rate of spare copies.
- **Reads:** I track latency, the CDN hit rate and 404 responses from the origin.

**Limits on cleanup:** The worker has a rate cap. If the deletion rate rises far above normal, it stops and alerts. A sampled audit rechecks references before a small share of deletes.

## **Follow-ups:**

**1. How is the blob removed promptly after the last delete?**

The delete and its `CHECK_BLOB` event commit together, so the event cannot be lost. A relay delivers it within about a second, and the check takes one short transaction. The object delete and the CDN purge follow. Every step is safe to repeat, and failures retry with backoff.

I would be exact about the word "guarantee". No design can delete from an external store in the same instant as a database commit. I can guarantee that the intent is durable and that it is retried until it succeeds. I then promise a time target of 60 seconds at p99 and page when the oldest event passes 5 minutes. The daily reconciler only catches bugs.

Two storage settings can break the promise. In a versioned bucket, a plain delete may only hide the object, so the worker must delete the exact version. Copies in a second region need their own delete task. Backups expire on a stated schedule, such as 30 days, and the privacy policy should say so.

**2. How does the object store upload work in detail?**

1. **Start:** The API checks the user's quota and the declared size. It writes the session with key `o/{upload_id}` and starts a multipart upload.
2. **Sign:** The API signs one address per part. Each address allows one key, one part number and one length, and it lasts 15 minutes.
3. **Send:** The client sends 8 MB parts, about four at a time. A 100 MB file has 13 parts. Each part carries a checksum, so the store rejects a damaged part.
4. **Inside the store:** A front end checks the signature and the checksum. It writes fragments or replicas to several failure domains. It replies only after enough of them are durable.
5. **Retry:** The client repeats a failed part with backoff and jitter. The same part number replaces the earlier copy.
6. **Resume:** The client reads the session, and the API asks the store which parts exist. The store is the authority on received parts.
7. **Finish:** The API sends the ordered part list. The object becomes readable all at once, and a half-finished object is never visible.
8. **Lost reply:** If the finish call times out, the API may see "no such upload" on the retry. It then checks whether the key exists with the expected size, and it continues if it does.
9. **Verify:** The verifier reads the object, computes SHA-256, checks the size and detects the type from the bytes. It parses the image header in a sandbox and refuses extreme pixel counts.
10. **Commit:** The transaction in deep dive 2 runs.
11. **Clean up:** Expired sessions are aborted. A bucket rule also removes unfinished multipart data after two days.

One more risk needs a guard. A signed PUT address could still be valid after verification, and the client could then replace the bytes. A finished multipart upload refuses more parts, so it is safe. A single PUT must be signed with a "create only if absent" condition.

**3. Can you draw the four sequences?** Deep dive 4 shows them.

**4. Where is the consistency boundary?** Deep dive 5 covers it. The database decides what exists. Bytes are written before metadata on upload and removed after metadata on delete.

**5. Can you write the race table?** Deep dive 6 has it. The short form is that the hash primary key settles uploads, the blob row lock settles upload against delete, and the unique object key makes late deletes harmless.

**6. Can the client skip sending bytes that we already have?**

It can when the same user already owns that content. Across users, I would keep sending the bytes. Suppose bandwidth cost became the main problem. A proof-of-possession challenge could ask for hashes of random ranges with a fresh nonce. It stops a person who has only the hash. It still reveals existence to a person who has the file, so I would ask the privacy team first.

**7. What if a million people upload one image?**

Uploads of a live blob take a shared lock, so they do not block each other's commits. Each reference is its own row. The cleanup check uses `LIMIT 1`, so it stays cheap. The reference index can become a hot range, and I would add a small shard prefix to it and check each prefix during cleanup. Every upload still sends its bytes and creates a spare copy. The CDN has one entry for the popular blob, which helps reads.

**8. What if the database has no transactions across shards?**

I would put the blob row and a `blob_refs(sha256, image_id)` row on the same shard, chosen by hash. Images would live on shards chosen by owner. The order then protects safety. An upload writes the reference first and the image second. A delete marks the image first and removes the reference second. A crash can leave an extra reference, which only delays cleanup. A repair job compares old references with image rows and removes the orphans.

**9. How would you handle near-duplicates?**

A perceptual hash can find similar images. It should support search or moderation, and it should never decide storage. Two similar images are different user data, and a false match would show a person the wrong picture.

**10. How do you remove illegal content that many users uploaded?**

A trusted reviewer sets the blob to `BLOCKED`. All images that refer to it stop opening at once, because every view reads the blob state. The system purges the CDN and handles the bytes under the legal process. The row stays, so a new upload of the same bytes is refused. A changed copy has a new hash, so moderation still needs a similarity method.

## **What a strong answer shows at each level:**

The source has no level tag. This guide is my own judgment.

- **Mid-level:** The candidate separates metadata from bytes, uses signed direct uploads and puts a unique key on the hash. The candidate says that a shared blob stays until its last reference goes.
- **Senior:** The candidate verifies the hash on the server and explains why. The write order fails safely. The candidate finds the upload-against-delete race without help, and cleanup is driven by durable events.
- **Staff:** The candidate states the two rules first and tests every step against them. The candidate explains the two-deletes race, the late delete of a reused key and the limit of the word "guarantee". Privacy, versioned buckets, backups and a kill switch for cleanup also come up.

**Mistakes to avoid:**

- Do not trust a digest from the client.
- Do not use the hash as the public image ID.
- Do not delete the blob inside the user's request without a durable record.
- Do not call a daily sweep "prompt".
- Do not spend the hour on feeds, thumbnails or a CDN comparison. The report says that the deep dive goes to the upload path and to deletion edge cases.

**A 60-minute plan:** Use 7 minutes for requirements, 5 for scale, 8 for the API and data model, and 10 for the main diagram. Use 12 for the upload path, 12 for deletion and races, and 6 for failures and questions.
