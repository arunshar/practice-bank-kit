# b101: File upload and download service for companies, design answer

**Short version:** The metadata service decides who may do what, and it never touches file bytes. Clients send parts straight to object storage with signed URLs. Every version is an immutable object, and one database transaction makes it visible. Downloads go through the CDN with short-lived signed URLs that name one exact version.

The sources confirm only the topic. Every number here is an assumption from `question.md`, or it is computed from one.

## **Clarify:**

Ask these questions first, and offer a default for each one so that the discussion keeps moving.

1. Does "100,000 sessions" mean open sessions or sessions that are sending bytes? I assume they are all sending, which is the worst case.
2. What are the average file size and the download ratio? I assume 20 MB and 10 to 1.
3. What should happen when two people overwrite the same file? I assume that the second one gets a conflict.
4. Must a scan finish before other people can read a file? I assume yes for company data.
5. How fast must a removed permission take effect? I assume 5 minutes at most for new requests.
6. Must a company's data stay in one region? I assume that each company has a home region.
7. In an AI-enabled round, do you want a design only, or a running part as well?

These three rules must always hold, and I would write them on the board:

- **Visibility:** A reader sees a version only if its row is `COMMITTED`.
- **Immutability:** The bytes of a version never change after the commit.
- **Isolation:** Every lookup uses a company ID that the server trusts. It comes from the login token, or from the stored share-link row when an outside person opens a link. It never comes from the request body.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Peak upload bandwidth | 100,000 sessions x 1 MB/s | 100 GB/s, or 800 Gbps |
| Time for an average upload | 20 MB / 1 MB/s | 20 s |
| New sessions at peak | 100,000 sessions / 20 s | 5,000 per second |
| New sessions on average | 5,000 / 5 | 1,000 per second |
| Files per day | 1,000 x 86,400 | 86.4 million |
| New bytes per day | 86.4 million x 20 MB | 1.73 PB |
| Physical bytes per day | 1.73 PB x 1.4 for erasure coding | about 2.4 PB |
| Part uploads at peak | 100 GB/s / 16.8 MB (16 MiB) | about 6,000 per second |
| Metadata growth per day | 86.4 million x 1.5 KB | about 130 GB |
| Metadata growth per year | 130 GB x 365 | about 47 TB |
| Metadata write transactions at peak | 5,000 x 3 (create, start completion, commit) | 15,000 per second |
| Peak download bandwidth | 100 GB/s x 10 | 1 TB/s, or 8 Tbps |
| Object store read bandwidth | 8 Tbps x 30%, if the CDN serves 70% of bytes | 2.4 Tbps |
| Download authorizations at peak | 5,000 x 10 | 50,000 per second |

The part rate assumes full 16 MiB parts, so it is only a rough guide. Small files send fewer bytes in each request, and that raises the count. Files over 10 GB use larger parts, and that lowers it. I plan for about 10,000 object writes per second.

Three conclusions follow from this table:

- **Bytes must bypass the service:** An API fleet that relays 800 Gbps in and 8 Tbps out would be large and would add nothing.
- **Metadata needs sharding:** One SQL primary should not carry 15,000 write transactions per second and 47 TB of growth per year.
- **Resume is required:** A 100 GB file takes 100,000 seconds at 1 MB/s, which is about 28 hours. Even at 1 Gbps it takes 800 seconds.

**Part size:** Many object stores limit an upload to 10,000 parts, so I check the count.

| File size | Method | Largest part count |
|---|---|---|
| Up to 16 MiB | One signed PUT | 1 |
| Over 16 MiB and up to 10 GB | 16 MiB parts | 597 |
| Over 10 GB and up to 100 GB | 64 MiB parts | 1,491 |

A lost 64 MiB part costs about 67 seconds at 1 MB/s. That is acceptable for a very large file, and the smaller part size protects ordinary files on weak networks.

## **API:**

All calls use HTTPS. Every call except `shares:open` needs a login token, which carries the user ID and the company (tenant) ID. The share call accepts a share token instead, and a policy can also demand a login.

| Call | Purpose | Notes |
|---|---|---|
| `POST /v1/uploads` | It starts a session. | The body has `file_id` or `folder_id`, name, size, MIME type and `base_version_id`. It needs an `Idempotency-Key` header. It returns `upload_id` and `part_size`. For a file up to 16 MiB, the body also has the SHA-256, and the answer includes the one signed URL. |
| `POST /v1/uploads/{id}/parts:sign` | It signs up to 100 parts. | Each item has a part number, a length and a SHA-256. Each URL lasts 15 minutes, so the client signs only the parts that it can start in that time. At 1 MB/s that is about 53 parts of 16 MiB or 13 parts of 64 MiB. |
| `GET /v1/uploads/{id}` | It supports resume. | It returns the state and the parts that are already stored. |
| `POST /v1/uploads/{id}:complete` | It finishes the upload. | It needs an `Idempotency-Key` header, and a repeat returns the first result. The body is the ordered list of part numbers, ETags and checksums. It returns 202 with a status address, or 200 if the commit is quick. |
| `DELETE /v1/uploads/{id}` | It cancels a session. | It releases the reserved quota. |
| `GET /v1/files/{id}` | It reads the metadata. | An optional version ID selects an older version. |
| `POST /v1/files/{id}:download` | It returns a signed CDN URL. | The answer also has the version ID, size, ETag and URL expiry. |
| `GET /v1/files/{id}/versions` | It lists versions. | It uses a cursor for paging. |
| `POST /v1/files/{id}:restore` | It makes an old version current. | It checks `base_version_id` in the same way as an upload. |
| `POST /v1/files/{id}/shares` | It creates a share link. | The body has the expiry and an optional version. The raw token is shown only once. |
| `DELETE /v1/shares/{id}` | It revokes a share link. | |
| `POST /v1/shares:open` | It turns a share token into a signed URL. | The token travels in the body, so it stays out of access logs. |

The main errors are 409 for a version conflict, 413 for a file that is too large, 422 for a part or checksum mismatch, and 429 with `Retry-After` for a rate or quota limit. A file that the caller may not see returns 404, so the answer does not reveal that it exists.

## **Data model:**

I use a distributed SQL store, sharded by `tenant_id`. The commit changes several rows together, so I want real transactions. All the rows of one file share a shard, which keeps that transaction local.

```text
files          (tenant_id, file_id) PK
               folder_id, name, owner_id, current_version_id,
               access_policy,                 -- private, company or link
               created_at, deleted_at

file_versions  (tenant_id, version_id) PK
               file_id, version_no, state, size, mime_type, checksum,
               object_key, storage_version_id, created_by, created_at,
               committed_at, retain_until, legal_hold
               UNIQUE (tenant_id, file_id, version_no)

uploads        (tenant_id, upload_id) PK
               file_id, version_id, base_version_id, storage_upload_id,
               state, declared_size, part_size, idempotency_key,
               request_hash, expires_at
               UNIQUE (tenant_id, idempotency_key)

upload_parts   (tenant_id, upload_id, part_no) PK
               size, sha256, etag            -- written once, at :complete

access_grants  (tenant_id, file_id, principal_id) PK
               role                           -- reader, writer, owner

share_links    (token_hash) PK                -- global lookup table
               share_id, tenant_id, file_id, version_id, expires_at,
               revoked_at, created_by

quota          (tenant_id, slot) PK
               used_bytes, reserved_bytes

outbox         (tenant_id, event_id) PK
               type, payload, created_at, published_at
```

- **Parts in progress:** The object store already knows which parts it holds. I ask it during a resume, and I write `upload_parts` once at completion. This avoids about 6,000 extra database writes per second.
- **Object keys:** A key is a random string plus the version ID. It contains no file name and cannot be guessed.
- **Share tokens:** A token has at least 128 random bits. The table stores only its SHA-256 hash, so a stolen table does not give working links.
- **Hot tenants:** A very large company can be split by `(tenant_id, file_id)`, because the commit touches one file. The quota row is split into slots to spread its writes. For a tenant that spans shards, a worker updates the quota from the commit event, so the commit itself stays on one shard.

## **Architecture:**

```text
                      control path (small JSON)
 +--------+   +-------------+   +------------------+   +------------------+
 | Client |-->| API gateway |-->| Metadata service |-->| Distributed SQL  |
 | / SDK  |   | login, rate |   | access, sessions,|   | sharded by tenant|
 +--------+   | limits      |   | URL signing      |   +--------+---------+
   |    ^     +-------------+   +------------------+            | outbox
   |    |                                                       v
   |    |                                               +---------------+
   |    |                                               | Event queue   |
   |    |                                               +-------+-------+
   |    |                                                       v
   |    |    +-------+  cache miss  +----------------+   +---------------+
   |    +----|  CDN  |<-------------| Object storage |<--| Workers:      |
   |  signed +-------+              | one immutable  |   | finalize,     |
   |  GET                           | key per version|   | scan, cleanup,|
   +------------------------------->+----------------+   | reconcile     |
      signed PUT for each part                           +---------------+
                      data path (file bytes)
```

**Upload flow:**

1. The client calls `POST /v1/uploads`. The service checks write access and file size, reserves quota, and creates the version row in `UPLOADING`. For a file over 16 MiB, it also opens a multipart upload in the object store.
2. For a larger file, the client hashes each part, asks for signed URLs in batches, and sends 4 to 8 parts at once. It retries a failed part under the same part number with backoff and jitter.
3. After an interruption, the client reads the session and sends only the missing parts.
4. The client calls `:complete`. The service reads the stored part list from the object store and does not trust the client's list alone. It checks that the two lists match, that the parts are numbered without gaps, that every size is right, and that the sizes add up to the declared size. It then moves the session to `FINALIZING` and writes an outbox event in the same transaction.
5. For a multipart upload, a worker first asks the object store to join the parts. For every file, the worker then compares the size and checksum and runs the malware scan.
6. One transaction sets the version to `COMMITTED`, assigns the next `version_no`, moves `current_version_id`, turns the reserved quota into used quota, and writes a `version_committed` event. The new version becomes visible at this moment.

```text
UPLOADING --complete--> FINALIZING --checks pass--> COMMITTED --retention--> DELETED
    |                        |
    | cancel or 7 days       | bad checksum, malware, or conflict
    v                        v
 ABORTED                  REJECTED or CONFLICT
```

**Download flow:**

1. The client sends a file ID or a share token.
2. The service checks the user's grant, or it checks the token hash, expiry and revocation. It then reads the current version and confirms that it is `COMMITTED`.
3. The service returns a CDN URL that is signed for one version, for the GET method, and for 5 minutes.
4. The client sends `Range` requests with `If-Range` and the ETag. It asks for a new URL for the same version when the old one expires.

## **Deep dives:**

### 1. The commit across two systems

The object store and the database cannot share a transaction. I therefore order the steps so that a crash leaves an invisible object, and never a visible version without bytes.

The dangerous moment comes after the parts are joined and before the database commit. The queue delivers the event again, and the worker repeats the join. The store may answer that the multipart upload no longer exists. The worker then reads the object's headers at the version's key. If the size and checksum match, the join had already worked, and the worker goes on to the commit. The commit updates the row only while its state is still `FINALIZING`, so a second delivery changes nothing. Every other queue consumer follows the same rule and must be safe to run twice.

A reconciler also scans for sessions that have stayed in `FINALIZING` for more than 15 minutes, and it queues them again.

### 2. A signed URL that outlives the upload

A signed PUT can still be valid after the commit. For a small file, the client could send different bytes to the same key and change a committed version without a new scan. I close this gap in two ways:

- Every single PUT is signed with an `If-None-Match: *` condition, so the store refuses to replace an existing object.
- The database records the store's own version ID, and downloads read exactly that one.

Multipart uploads have less exposure, because the upload ID stops working after the join. The signature also covers the length and checksum headers, so a URL accepts only the part that the client declared.

A signed PUT can also arrive after a session was cancelled, and it would leave an object that no row uses. The cleanup worker therefore deletes the key again after the last signed URL has expired.

A small-file retry can now get a 412 error after a lost response. The client treats it as success only after the service confirms that the stored checksum matches.

### 3. Checking 100 GB without reading it twice

A full second read at 500 MB/s would take 200 seconds and add load. Instead, the store checks each part's SHA-256 when the part arrives. The service then hashes the ordered list of part hashes into one root hash. A wrong, missing or reordered part changes that root.

The root depends on the part size, so I store the part size with it. It is not the same as the SHA-256 of the whole file, and the API must say so. If the store can combine per-part CRC values into a whole-object CRC, I also compare that value. A company that needs a true whole-file SHA-256 can ask for a background job. The malware scan reads the whole file in any case, so that job can share the read.

### 4. Overwrites and versions

The client sends the `base_version_id` that it started from. The commit locks the file row and compares this ID with `current_version_id`. If they match, the pointer moves. If they differ, the version goes to `CONFLICT`, and the user can save it as a copy or commit it over the newer one. A silent last write would hide a colleague's work.

Old versions get a `retain_until` time. A cleanup worker first marks a row as `DELETED`, waits longer than the longest signed URL, and then deletes the object. It skips versions under legal hold. This order never leaves a live row that points to missing bytes.

### 5. CDN caching with private files

The cache key is the version's path, and it leaves out the signature. Many users can then share one cached copy. The CDN must check the signature at the edge before it looks in the cache, because otherwise a cached private file would be open to anyone.

An overwrite creates a new version and a new path. The old cached bytes are still correct for the old version, so an overwrite needs no purge. A purge is needed when content must disappear quickly, such as after a malware finding or a legal request. Any cache of `current_version_id` in the metadata service must be cleared on commit, and I check the row's version number so that a late event cannot restore an old value.

The CDN caches large files in fixed blocks, such as 8 MiB. A range request then fetches only the blocks it needs.

### 6. Removing access

A signed URL cannot be recalled one at a time, so its lifetime sets the delay. New requests stop within 5 minutes. A single response that has already started can continue, so the client library fetches ranges of 64 MiB and needs a fresh URL about every 5 minutes. A client that asks for the whole file in one request could finish it. For very sensitive files, the design can send downloads through a proxy that checks access for each range, and that costs more bandwidth.

### 7. Fair use between companies

The gateway limits session creation and signing for each tenant with token buckets. Each tenant also has caps on active sessions, stored bytes and daily download bytes. Finalize workers take jobs from per-tenant queues in turn, so one migration cannot block all other commits. Signed URLs hide the byte traffic from the gateway, so bandwidth is measured later from storage and CDN logs. The main lever during an upload is to sign fewer parts at a time.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Byte path | Direct to storage with signed URLs | Relay through the API | It removes 800 Gbps from the service. The cost is weaker control over a transfer that has started. |
| Metadata store | Distributed SQL | Key-value store | The commit needs a transaction over several rows. A key-value store would scale more simply but would move that logic into the application. |
| Object location | Final key from the start | Temporary key and then a copy | The database controls visibility, so a copy of up to 100 GB is wasted work. A separate quarantine bucket is safer if other systems read the bucket directly. |
| Part tracking | Object store during the upload | A database row for each part | It saves many writes. Resume then depends on the store's list call. |
| Completion | Asynchronous with 202 | Synchronous | Joining and scanning a large file can take minutes. Clients must poll or receive an event. |
| Scan timing | Before the commit | After the commit | It is safer for a company, and it delays visibility. The old version stays current during the wait. |
| Duplicate removal | Only inside one company, and off at first | Across all companies | Sharing across companies can reveal that another company already has a file. It also makes deletion and separate encryption keys harder. |
| URL lifetime | 5 minutes for downloads | Several hours | Access ends sooner. The metadata service signs more often. |

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| A part upload fails | The part is missing or its checksum is refused. | The client retries the same part number. |
| The client disappears | Stored parts use space and quota. | The session expires after 7 days. A worker cancels the upload and releases quota. A storage lifecycle rule is the backup. |
| A worker crashes while finalizing | The version stays invisible. | The queue delivers again, and the reconciler finds stuck sessions. |
| The queue is down | Commits are delayed. | Events wait in the outbox. Uploads and downloads continue. |
| A database shard loses its primary | Writes for some companies pause. | A synchronous replica in another zone takes over. |
| The CDN fails | Downloads become slow or fail. | The service signs URLs for a second CDN, or for storage with strict rate limits. |
| Storage slows down | Part retries rise. | Clients lower their parallelism, and the service signs fewer parts. |
| A region is lost | The home region stops serving. | The replica region takes over. The newest metadata, up to 1 minute, can be lost. |

Object replication and metadata replication finish at different times. After a failover, a version row may point to bytes that have not arrived. The service marks that version as temporarily unavailable, offers the previous version, and repairs the row when the bytes appear.

**Service targets:**

- Creating a session and signing a download each take under 200 ms at the 99th percentile.
- 99% of files under 16 MiB become visible within 5 seconds of the complete call, including the scan.
- No committed version is ever missing its object. A daily job samples committed rows and checks the object's size and checksum.

**What I watch:** I track upload success by file size and client version, part retries, the age of the oldest `FINALIZING` session, outbox delay, and checksum failures. I also track CDN hit rate by bytes, signing errors, access denials, expired sessions and quota use for each company. I page someone when a committed object is missing, when finalizing is stuck, or when the error budget burns quickly. A single failed upload is only logged.

**Security:** All traffic uses TLS, and objects are encrypted at rest with a key for each company. A URL allows one object, one method and a short time. The service detects the MIME type from the content, and it serves risky types as attachments from a separate domain. Share-link lookups are rate limited. An append-only audit log records each grant, share, signed URL, restore and deletion, and it never stores a raw token or a full signed URL.

## **Follow-ups:**

1. **Crash after the join:** Readers still see the old version, because the pointer has not moved. The worker runs again, finds the joined object, checks it and commits it. Deep dive 1 has the details.
2. **An old signed upload URL:** It cannot change the content. The store refuses to replace an existing object, and downloads read one recorded storage version.
3. **Two overwrites at once:** The first commit wins. The second gets a conflict because its base version is no longer current, and its bytes are kept until the user decides.
4. **Access removed during a download:** New ranges fail within 5 minutes, when the URL expires. A response that is already running may finish. A checking proxy is the stricter option.
5. **Checking 100 GB:** The store checks each part on arrival, and the service checks a root hash over the ordered part hashes.
6. **Storing identical files once:** I would do it only inside one company. The client must still upload the bytes or prove that it holds them, because a hash alone must never grant access. Each shared object then needs a reference count.
7. **A company opens 50,000 sessions:** Tenant caps hold it to an agreed share, and its extra calls get a 429 with `Retry-After`. A planned migration gets its own quota and a slower schedule.
8. **A region is lost:** Up to 1 minute of metadata can be lost, and service returns within 30 minutes. A stricter target needs synchronous writes across regions, which slows every commit.
9. **Thirty minutes with an AI tool:** I would confirm that AI tools are allowed, and then build only the part with the hardest rule, which is the upload and commit path.

**AI-enabled build plan:** The local version uses a small web API, SQLite for metadata and a folder that acts as the object store.

| Minutes | Step |
|---|---|
| 0 to 5 | I state the three rules, the state machine and the table definitions in the prompt. |
| 5 to 15 | The AI writes create, put part, status, complete and download. I read each state change myself. |
| 15 to 25 | I run the tests below and fix what fails. |
| 25 to 30 | I explain what the local version leaves out, such as real signing, the CDN and sharding. |

I would ask for these tests before I trust the code:

- Parts that arrive out of order still produce the exact original bytes.
- A missing part, a wrong size or a wrong checksum blocks the commit.
- A download during an overwrite returns the old version.
- Two complete calls with the same key create one version.
- A crash injected between the join and the commit recovers on the next run.
- A user from another company gets 404.
- A range request returns 206 with the correct bytes.

AI-written code often makes three mistakes here. It may read a whole file into memory, set the version to committed before the checks, or check access by file ID without the company ID. I would look for these first and say so aloud.

## **What a strong answer shows at each level:**

The report does not state a level. The level names below follow a rough map from the reports.

- **New grad (1-1 to 1-2):** The candidate separates metadata from bytes, uses multipart upload with signed URLs, and explains resume. The candidate has a clear table design and says that a file becomes visible only when it is complete.
- **Mid level (2-1 to 2-2):** The candidate also does the arithmetic, checks the part-count limit, makes completion idempotent, and handles the crash between the join and the commit. The candidate explains version conflicts, quotas and cleanup.
- **Senior (3-1 to 3-2):** The candidate leads the discussion with the three rules. The candidate finds the problems that nobody asked about, such as an old signed URL, edge checks before the cache, delayed access removal and unequal replication. Each choice comes with its cost and a measurable target.
- **Above senior (4-1 and up):** The candidate also covers data residency, encryption keys for each company, cost per stored PB, a staged rollout and migration from an old system. The candidate says what to leave out of the first release.

**Common mistakes:** Weak answers send file bytes through the API server, or mark a file as ready before its checksum is verified. Others assume that storage and the database commit together, or forget to delete unfinished parts.
