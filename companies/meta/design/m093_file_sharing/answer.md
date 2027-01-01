# m093: File sharing service, design answer

**Core idea:** Split the system into a control plane and a data plane. The control plane holds names, versions and permissions in a transactional database. The data plane moves bytes directly between the client and object storage with short-lived signed URLs. Every stored object is immutable, so the hard consistency problems stay in the metadata.

**Plan for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 6 on the API and data model, and 8 on the architecture and main flows. Then spend 17 minutes on two or three deep dives and 5 on failures and trade-offs.

## **Clarify:**

I would ask these questions and state a default for each one.

| Question | Default if the interviewer has no preference |
|---|---|
| Is device sync in scope? | Version 1 covers web and API access, and sync is an extension. |
| How large can one file be? | The limit is 50 GiB. |
| Can a child item have less access than its parent folder? | Yes. The closest explicit entry wins, and a folder can stop inheritance. |
| How fast must a revocation apply? | The API applies it at commit. Issued URLs expire within 60 seconds. |
| Who owns a file that an editor adds to a shared folder? | The folder's namespace owns it. |
| Do several people edit one document live? | No. The service stores opaque files. |

The requirement I would protect first is correctness of access. A slow listing annoys a user, but a leaked file does lasting harm.

## **Scale:**

All inputs here are my assumptions. They match the reported ranges of tens of millions of users, billions of records and petabytes.

**Items and bytes:**

- 50M users x 100 items = 5B nodes.
- 5B x 1 MB = 5 PB of current content. This treats folders as files, so it is slightly high.
- Old versions add about 40%, so logical content is 5 PB x 1.4 = 7 PB.
- Erasure coding with 10 data and 4 parity fragments costs 1.4x, so one region stores 9.8 PB. A second region brings the total to 19.6 PB.
- This code survives the loss of any 4 fragments. With 14 fragments in three zones, at least one zone holds 5 or more, so a full zone outage can make some objects unreadable in that region. Reads of those objects go to the second region. An object that has not been copied there yet waits for the zone to return.

**Metadata:**

- Nodes take 5B x 500 B = 2.5 TB.
- Versions take 5B x 1.5 x 300 B = 2.25 TB.
- Blob records take 7.5B x 100 B = 0.75 TB.
- Permissions take 500M x 100 B = 0.05 TB.
- The sum is about 5.6 TB. Indexes double it to about 11 TB, and 64 shards then hold about 175 GB each before replication.

**Requests:**

| Operation | Per active user per day | Average | Peak at 5x |
|---|---|---|---|
| Upload | 1 | 10M / 86,400 = 116/s | 580/s |
| Download | 10 | 1,160/s | 5,800/s |
| List or read metadata | 50 | 5,800/s | 29,000/s |

At peak, about 35,000 permission checks per second reach 64 shards. Each shard handles about 550 per second, which is a modest load.

**Bandwidth:**

- Uploads average 116 MB/s, which is 0.9 Gbps. The peak is about 4.6 Gbps.
- Downloads average 1.16 GB/s, which is 9.3 Gbps. The peak is about 46 Gbps.
- New content arrives at 10 TB per day, or about 3.7 PB per year before cleanup.

**What the numbers say:** The average bandwidth would fit on a small fleet of proxy servers. Long transfers are the stronger reason to keep bytes away from the application tier. A 10 GB file at 50 Mbps takes 1,600 seconds, or about 27 minutes. A proxy would hold that connection for the whole time, and each deploy or crash would break it.

## **API:**

```text
POST   /folders                          {parent_id, name}
GET    /nodes/{id}
GET    /nodes/{id}/children?cursor=&limit=
POST   /nodes/{id}/move                  {new_parent_id, new_name}
DELETE /nodes/{id}                       soft delete
POST   /nodes/{id}/undelete

POST   /upload-sessions                  {parent_id, name} or {node_id, base_version_id},
                                         size -> {session_id, part_size}
POST   /upload-sessions/{id}/part-urls   [{part_no, sha256}] -> signed URLs
GET    /upload-sessions/{id}             -> stored parts, used for resume
POST   /upload-sessions/{id}/complete    {} -> {version_id}, or after a 409
                                         {base_version_id} or {name}

GET    /files/{id}/content?version=      302 to a short-lived signed URL
GET    /files/{id}/versions?cursor=
POST   /files/{id}/restore               {version_id}

GET    /nodes/{id}/permissions
PUT    /nodes/{id}/permissions/{principal}   {role}
DELETE /nodes/{id}/permissions/{principal}
PUT    /nodes/{id}/inheritance           {mode: INHERIT | STOP}
POST   /nodes/{id}/share-links           {audience, invitees, expires_at, password}
DELETE /share-links/{id}
```

- Every write takes an idempotency key, so a client can retry after a timeout.
- Listings use a cursor on the name. An offset would slow down on large folders.
- An item that the caller cannot see returns 404, so the API does not reveal that it exists.
- `/files/{id}/content` is a stable address. When a signed URL expires, the client asks this address again and resumes with a byte range.

## **Data model:**

```text
Namespace  (namespace_id PK, owner_id, home_region, acl_epoch, change_seq,
            bytes_used, bytes_reserved)
Node       (namespace_id, node_id PK, parent_id, type, name, normalized_name,
            head_version_id, current_version_id, inheritance_mode,
            created_by, created_at, updated_at, deleted_at)
            UNIQUE (namespace_id, parent_id, normalized_name) WHERE deleted_at IS NULL
FileVersion(namespace_id, version_id PK, node_id, version_no, blob_id, size,
            created_by, created_at, state: PENDING_SCAN | CLEAN | BLOCKED)
Blob       (namespace_id, blob_id PK, object_key, size, content_hash,
            state: ACTIVE | DELETING)     INDEX (namespace_id, content_hash)
Permission (namespace_id, node_id, principal_type, principal_id, role, granted_by)
ShareLink  (namespace_id, link_id PK, node_id, secret_hash, audience,
            password_hash, expires_at, revoked_at)
LinkInvitee(namespace_id, link_id, user_id)
UploadSession(namespace_id, session_id PK, target, base_version_id, uploader_id,
            size, part_size, object_key, store_upload_id, expires_at,
            state: OPEN | COMPLETING | COMMITTED | ABORTED, version_id)
Outbox     (namespace_id, seq, event_type, payload)
SharedWithMe(principal_id, namespace_id, node_id)     separate store, by principal
```

**Shard key:** I shard by `namespace_id`. A folder tree, its permissions, versions and upload sessions then sit on one shard. A move, a version commit and a permission change are each a local transaction. I map namespaces to 4,096 logical shards and place those on 64 machines, so I can rebalance without rehashing.

**Two version pointers:** `head_version_id` is the newest committed version, and the conflict check uses it. `current_version_id` is the newest version that passed the malware scan, and other readers get it. A slow scan then never hides the last good copy.

**Database choice:** I choose a relational store, such as sharded PostgreSQL or MySQL. The design needs multi-row transactions, a unique name inside a folder, and range scans by parent.

## **Architecture:**

```text
                       +-------------------+
  Client ---control--->| API gateway, auth |
    |                  +---------+---------+
    |             +--------------+---------------+
    |             v              v               v
    |       +----------+   +-----------+   +-----------+
    |       | Metadata |   | Authorize |   |  Upload   |
    |       | service  |-->| library   |<--|  service  |
    |       +----+-----+   +-----+-----+   +-----+-----+
    |            |               |               |
    |            v               v               |
    |     +---------------------------+          |
    |     | Metadata DB, 64 shards    |<---------+
    |     | leader + 2 sync replicas  |
    |     +------+--------------------+
    |            | outbox
    |            v
    |     +-------------+     scan, thumbnails, search index,
    |     | Event queue |---> shared-with-me, notifications,
    |     +-------------+     garbage collection
    |
    +--bytes, signed URL--> CDN edge ---> Object store
    +--parts, signed URL----------------> (3 zones, erasure coded,
                                           copied to a second region)
```

**Upload flow:**

1. The client opens a session. The service checks for the editor or owner role, reserves quota, and picks the object key.
2. The client asks for part URLs in batches and sends the SHA-256 of each part. The signature covers that checksum, so the store rejects any other bytes.
3. The client sends parts in parallel, directly to object storage.
4. The client calls `complete`. The service checks the role again, because access may have changed during a long upload.
5. The service assembles the object, then commits the version in one database transaction.
6. An outbox event starts the malware scan. A clean result moves `current_version_id` forward.

**Download flow:**

1. The client requests `/files/{id}/content`.
2. The service checks the user's role or the link, then picks the version.
3. It returns a redirect to a signed URL. The URL covers one object and one method, and it lives for 60 seconds.
4. The CDN edge checks the signature on every request, including cache hits. The cache key is the object key alone.

**Sharing flow:** The service checks that the caller is an owner. It then writes the permission row, raises `acl_epoch`, and adds an outbox event in one transaction. The event updates the other person's "shared with me" list. That list can lag by a few seconds, and it never decides access.

## **Deep dives:**

### 1. Multipart upload, resume and commit

**Part size:** Parts are 8 MiB. A 50 GiB file then has 6,400 parts, which stays below the 10,000-part limit that common object stores set. Files under 8 MiB use a single PUT.

**Resume:** The object store knows which parts arrived. After a disconnect the client reads the session, receives the stored part list, and sends only the missing parts. A session lives for 7 days, and then a cleaner aborts it and releases its quota.

**Commit:** The object store and the database cannot share a transaction, so the order of the steps matters.

1. The service moves the session from OPEN to COMPLETING with a conditional update.
2. It asks the store to assemble the object at the key chosen earlier, then confirms the size and part checksums.
3. One database transaction inserts the blob and the version, checks `head_version_id` against `base_version_id`, and updates the pointer. It also adds the outbox event and marks the session COMMITTED with its `version_id`.

A crash between steps 2 and 3 leaves a complete object and no version. A sweeper finds old COMPLETING sessions and repeats the steps. The object key is fixed, so the repeat finds the same object. A client retry after step 3 reads the stored `version_id` and creates nothing new. The metadata therefore never points to missing bytes.

**Concurrent uploads:** Suppose two editors start from version 7. The first commit creates version 8. The second fails the base check and gets a 409. Its bytes stay attached to the session, so the user can commit on top of version 8 or save a copy without another upload. To allow this, the service returns the session to OPEN after the failed check. The client then calls `complete` again with version 8 as the new base version, or with a new name for a copy. The service skips the assembly because the object already exists.

### 2. Permissions with inheritance and override

**Rule:** For each principal, meaning the user or one of the user's groups, I walk from the item up to the root. The first entry for that principal wins. The final role is the strongest role across those principals. A folder whose mode is STOP is the last place where the walk collects grants. The walk still continues to the root, because a deleted ancestor must hide the item. The namespace owner always keeps full control.

| Situation | Result |
|---|---|
| Ana is an editor on `/work`, and `/work/pay` has no entry for her. | Ana is an editor on `/work/pay`. |
| Ana is an editor on `/work` and a viewer on `/work/pay`. | Ana is a viewer on `/work/pay`, because the closer entry wins. |
| Ana is a viewer on `/work/pay`, and her group is an editor on `/work`. | Ana is an editor, because the group grants the stronger role. |
| `/work/pay` is set to STOP and grants only Bo. | Ana and her group have no access. |

The third row can surprise an owner. The sharing screen should show the effective role and its source. An owner who wants a firm limit uses STOP.

**Order of precedence:** For one principal, an explicit entry on the item comes first, and then the nearest inherited entry. A share link counts as its own principal with viewer access, so it can add access but never lowers a role. With no match, the answer is no access. If the product later adds deny rules, an explicit deny goes before all of these.

**Storage:** I store only explicit entries. Copying entries to descendants would make one change on a folder with 10 million items write 10 million rows. The walk is one recursive query on one shard, and I limit depth to 64.

**Cache:** `acl_epoch` is a counter on the namespace. Each permission change, move, link change, inheritance change, deletion and recovery raises it in the same transaction. A cached role has the key `(user, group_version, node_id, acl_epoch)`. Each check reads the epoch from the shard leader and then uses the cache. A revocation is one counter update, and every old cache entry stops matching at once. No invalidation message can be lost.

**Cost of the cache rule:** One change makes all cached roles in that namespace stale. A large team namespace that shares items constantly would lose most cache hits. I would then keep one epoch per top-level folder. At 550 checks per second per shard, version 1 can launch without this cache. If deep trees later make the walk slow, a background job can build an index of effective permissions. Any item whose index entry is older than the epoch must then use the direct walk, so a revoked role is never served.

### 3. How fast a revocation applies

- The API refuses the next request as soon as the revocation commits.
- A URL that was issued just before the change works for at most 60 seconds.
- A response that is already streaming may finish, because the edge checks the URL when a request starts. For sensitive namespaces the edge serves ranges of at most 64 MiB, so each range needs a valid URL.
- A stricter tier can have the edge check the epoch on every request. That adds latency and makes the edge depend on the control plane.
- The service cannot recall bytes that someone already downloaded. I would say this openly.

### 4. Share links

The link holds a shard hint, the link id and a random 128-bit secret. The hint lets the service find the row without a global table. The database stores only a hash of the secret, so a database leak does not expose working links.

I treat a link as one more principal in the permission walk. A link on a folder then covers its descendants and still stops at a STOP folder. An invited-only link also needs a login and a row in `LinkInvitee`. The service checks expiry and revocation on every request, so expiry does not depend on a background job. Link lookups and password attempts have rate limits.

### 5. Moves, names and deletion

**Moves:** A move changes one `parent_id`. Two concurrent moves could still put A under B and B under A, which creates a cycle. Each move first locks the namespace row and then walks the ancestors of the target. The move raises `acl_epoch` on that row anyway, so the lock adds no new contention point.

**Moves between namespaces:** The two trees may be on different shards. Version 1 runs this as a background copy of metadata and objects, followed by a soft delete of the source. The user sees progress, and a retry is safe.

**Deletion:** Deleting a folder marks only that folder. The permission walk sees the deleted ancestor and hides everything below it. Recovery clears one mark, and it asks for a new name if another item has taken the old one. A background job removes descendants after 30 days, unless a legal hold applies.

### 6. Versions, deduplication and garbage collection

**Restore:** Restoring version 3 creates a new version that points to the same blob. History stays complete, `version_no` only grows, and no bytes are copied.

**Content hash:** The store verifies each part's SHA-256. The service hashes the ordered list of part hashes to get the content hash. Part size is fixed, so equal files give equal hashes, and the service never reads the bytes.

**Deduplication scope:** I deduplicate whole files inside one namespace. Global deduplication saves more space, but it can reveal that another customer already has a file. Skipping an upload on a matching hash is also risky, because someone who knows only the hash could claim the file. The service skips an upload only when the caller can already read a version with that content.

**Garbage collection race:** The collector could delete a blob while a new version starts to use it. Both paths lock the blob row. The collector moves the blob to DELETING only when no version refers to it. A commit accepts only an ACTIVE blob. The collector then deletes the object and finally the row.

### 7. Device sync as an extension

Each metadata change takes the next `change_seq` in its transaction. A client calls `GET /namespaces/{id}/changes?cursor=` and applies the changes in order. A long-poll channel only tells the client that something changed, so a lost message does no harm.

A client that edits offline sends its base version. If the check fails, the client keeps both files and names one as a conflicted copy. Small edits to large files would justify block-level storage, where a version becomes an ordered list of blocks. I would add that after measuring how many bytes repeat between versions.

## **Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| Clients use signed URLs. | Deploys and API load do not affect transfers. | A URL works until it expires. |
| One object holds each version. | Downloads need one URL and support byte ranges. | A small edit to a large file stores a full copy. |
| Permissions are resolved at read time. | A folder change is one write. | Each check walks the ancestors or uses a cache. |
| Data is sharded by namespace. | Tree operations are local transactions. | A very large team can overload one shard. |
| Deduplication stays inside a namespace. | It leaks nothing across customers. | It saves less storage. |
| Files are scanned before others can read them. | Malware spreads less. | New versions appear later. |
| Metadata has one home region. | Permission writes have a single order. | Distant users see slower writes. |

**First bottlenecks:** A large team namespace will strain its shard first. I would move it to its own machine, then split the epoch and sequence counters by top-level folder. The scan queue is the second risk, because it delays every new version.

## **Failure modes and monitoring:**

| Failure | Behavior | Response |
|---|---|---|
| A shard leader dies. | Writes to that shard pause during failover. | A synchronous replica takes over with no lost commits. |
| Object storage is slow in one region. | Transfers slow down, and browsing still works. | Clients retry parts with backoff and jitter. Reads can use the second region. |
| The permission check cannot reach its shard. | The request is refused. | The system fails closed and never serves an old role. |
| The scanner stops. | New versions wait, and old versions stay available. | The team adds workers. The uploader can still open the new file. |
| The event queue is down. | Events wait in the outbox. | Consumers catch up later. They are idempotent because delivery can repeat. |
| A public link becomes popular. | The CDN serves most requests. | 100,000 downloads of 100 MB in one hour need about 22 Gbps, so the origin must not serve them alone. |

**Region loss:** Metadata copies to the second region with a target lag under 1 minute, and objects under 15 minutes. The recovery time target is 15 minutes. Two gaps need care after a failover.

1. Metadata may point to an object that has not arrived. The service returns a clear temporary error and offers the previous version.
2. A recent revocation may be missing, which would restore someone's access. I write revocations to a small log in both regions before I confirm them, and I replay that log before the new region serves traffic. If the second region is unreachable, the revocation still applies locally, and an alert reports the gap.

**Service level indicators:**

- Metadata API availability has a 99.95% target, which allows about 22 minutes of errors per month.
- Listing latency has a p99 target of 200 ms.
- Upload success is the share of sessions that commit, without sessions that the user canceled.
- Revocation delay is measured by a probe that revokes a test user and keeps requesting the file.
- Scan delay, outbox age, replication lag and sessions stuck in COMPLETING each have an alert.

**Integrity checks:** A daily job samples versions and confirms that each object exists with the right size and checksum. A second job looks for objects with no blob row. The team restores a backup every month, because an untested backup may not work.

**Safe rollout:** A deploy goes to one machine, then one zone, then one region. Servers stop taking new requests on SIGTERM and finish current ones. The deploy rolls back when upload success drops. Schema changes add columns first and remove old ones in a later release.

**Security:** Data is encrypted in transit and at rest, with an envelope key per namespace. User files are served from a separate domain, so an uploaded HTML page cannot read the session cookie. Audit logs record downloads, permission changes and administrator access.

## **Follow-ups:**

The report lists no follow-ups. These answers cover the practice questions in question.md.

1. **Access is removed during a 10 GB download:** The current response may finish. Any new range after the URL expires needs a new check, and that check fails. The sensitive tier limits each range to 64 MiB.
2. **Access is revoked on a folder with 10 million descendants:** The change deletes one row and raises one counter. It applies at commit, and the number of descendants does not matter.
3. **Two editors upload at the same time:** The first commit wins. The second editor gets a 409 and chooses between a new version on top and a separate copy. No bytes are sent again.
4. **The server crashes before the version is recorded:** The sweeper finds the COMPLETING session, sees the finished object, and runs the database transaction. Users see either the old version or the new one.
5. **A public link becomes popular:** The CDN absorbs the bytes. The link row then becomes the hot spot, so the API caches it for 5 seconds. For popular links, a revocation can take 5 seconds longer.
6. **A desktop sync client is needed:** Add the ordered change feed, base-version checks and conflicted copies. Add block-level storage once the data supports it.
7. **Uploads fail for 5% of users after a deploy:** I would first compare the failure start with the deploy time and roll back if they match. Next I would split the errors by region, client version, shard and upload step.
   - A failure at `part-urls` suggests signing or clock problems.
   - A failure at the PUT suggests a checksum or header mismatch, or the network path.
   - A failure at `complete` suggests the database. About 5% of users is close to 3 of 64 shards, so I would check the shards early.
   - On one bad host I would read the service logs, then check open file descriptors, socket states, disk space and clock offset.

## **What a strong answer shows at each level:**

- **IC3:** The candidate separates metadata from bytes, uses an object store, and draws a working upload and download path with simple roles.
- **IC4, the reported level:** The candidate also sends bytes through signed URLs, resumes by part, and commits a version atomically. The candidate gives a clear override rule and explains how a revocation takes effect. A Production Engineer should also cover alerts, safe deploys and a debugging path without being asked.
- **IC5:** The candidate finds the crash between the object store and the database, the cycle in concurrent moves, and the garbage collection race. The candidate uses the arithmetic to choose or to drop a component.
- **IC6:** The candidate narrows the scope early and spends the time on the riskiest parts. The candidate covers the revocation that a region failover can undo, the largest namespaces, and a staged path to sync. The candidate names what version 1 leaves out.

**Common mistakes:** Some candidates send file bytes through the API servers. Others copy permissions to every descendant without stating the cost. Another common gap is to call a revocation instant while signed URLs still work.
