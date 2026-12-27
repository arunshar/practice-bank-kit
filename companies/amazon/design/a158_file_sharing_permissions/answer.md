# a158: File-sharing permission control system, answer

**Short answer:** Store one grant row for each pair of user and file, and give the owner a row too. Key the table by user and then by file. A check is then one point read, and the home page is one range read on the same partition. Both reads are strongly consistent, so a revoke takes effect as soon as it returns. Every path that serves file content must call the check, and any error means deny.

**Plan for the round:** Leadership Principles questions often take 20 to 30 minutes, so expect about 30 minutes for the design. Spend 4 minutes on scope, 3 on arithmetic, 5 on the API and data model, 6 on the diagram and the rest on deep dives.

## **Clarify:**

Ask these questions, then state the default if the interviewer leaves the choice to you.

| Question | Default |
|---|---|
| Do we share only with individual users, or also with groups? | Users only at first, with groups as an extension |
| Do folders pass their permissions down? | No folders in the first version |
| Which permission levels exist? | Viewer, editor and owner |
| Who may share a file onward? | Only the owner |
| Must a revoke work at once? | Yes, as soon as the call returns |
| How is the home page ordered? | By the time access was gained, newest first |
| Are we storing the file bytes? | No, a separate file service does that and calls us |

**Priorities:** A wrong "allow" exposes private data, so correctness of the check comes first. Check availability comes second, because every file open depends on it. The home page may load more slowly.

## **Scale:**

All inputs are assumptions. Say so, and offer to change them.

**Rows:**

```text
Files            100,000,000 users x 100           = 10 billion
Owner grants     one per file                      = 10 billion
Share grants     10 billion x 20% x 4              =  8 billion
All grants                                         = 18 billion (1.8 per file)
```

**Storage:** I assume 200 bytes per grant and 500 bytes per file record. The grant table has two indexes, so each grant is stored three times.

```text
Grants           18 billion x 200 bytes            =  3.6 TB
With 2 indexes   3.6 TB x 3                        = 10.8 TB
File records     10 billion x 500 bytes            =  5.0 TB
Total                                              = 15.8 TB, before replication
```

**Requests:** There are 20 million active users per day, and peak is five times the average.

```text
Checks           2 billion / 86,400                = 23,148/s    peak 115,741/s
Home pages       200 million / 86,400              =  2,315/s    peak  11,574/s
Share changes    40 million / 86,400               =    463/s    peak   2,315/s
New files        20 million / 86,400               =    231/s    peak   1,157/s
```

**Database reads at peak:** A strongly consistent DynamoDB read of up to 4 KB costs one read unit.

```text
Checks           115,741 x 2 rows (grant and file)     = 231,482 units/s at most
Home, grants     50 rows x 200 bytes = 10 KB = 3 units
                 11,574 x 3                            =  34,722 units/s
Home, names      11,574 x 50 file records              = 578,700 lookups/s
                 with an assumed 95% cache hit rate    =  28,935 reads/s
```

**Servers:** I assume 2,000 checks per second per instance until a load test gives a real figure. Peak needs 58 instances. I run 29 in each of three zones, so 58 remain after one zone fails. This count covers checks only. Home pages and share calls run in a separate pool, so a slow home page cannot delay a check.

**What the numbers say:** The system is read-heavy, with about 37 checks and home page loads for each write. The data does not fit on one machine, but it splits cleanly by user. File names on the home page cause the most lookups, so they are the first thing to cache.

## **API:**

```text
PUT /files/{file_id}/grants
  Headers:  Idempotency-Key
  Body:     {"user_ids": ["u2", "u3"], "role": "viewer"}      (at most 50 users)
  200       every grant was written
  400       unknown role, too many users, or an attempt to change the owner's row
  403       the caller can see the file but may not share it
  404       the file does not exist, or the caller has no access to it
  409       a user is at the grant limit, or another change kept conflicting

DELETE /files/{file_id}/grants/{user_id}
  204       access is gone (also returned if there was no grant)
  400       the target is the owner, who must transfer ownership first
  403, 404  the same rules as for sharing

GET /files/{file_id}/grants?cursor=...
  200       who has access (owner only)

GET /home?cursor=...&limit=50
  200       {"files": [{"file_id", "name", "role", "granted_at"}], "next_cursor": "..."}

POST /internal/check
  Body:     {"user_id": "u2", "file_id": "f9", "action": "read"}
  200       {"allowed": true, "role": "viewer"}
  503       no decision was possible, so the caller must deny
```

- **Identity:** Public calls take the user from the verified session token. The service never trusts a user ID in a public request body as the caller's identity.
- **Check access:** Only trusted services may call the internal check for any user. Otherwise an outsider could use it to learn who can read which file.
- **404 for strangers:** A user without access gets the same answer for a private file and a missing file. This hides the fact that the file exists.
- **Retries:** A delayed retry of a share could restore access after a revoke. The key is saved in the same transaction as the grants and kept for 24 hours. A retry inside that window returns the first result and writes nothing. Clients must not retry after it.
- **Cursor:** The cursor is signed and tied to one user, so a client cannot use it to read another user's list.

## **Data model:**

I choose DynamoDB because every main query starts from a known key, and the data splits evenly by user.

```text
files
  PK  file_id
      owner_id, name, status (active | trashed), created_at, trashed_at, version

grants
  PK  user_id
  SK  file_id
      role (viewer | editor | owner | none)
      granted_at, updated_by, version, expires_at
      home_sort       = granted_at, present only while the grant is active
      live_file_id    = file_id,    present only while the grant is active

idempotency
  PK  caller_id#key
      request_hash, result, expires_at (24 hours)

Indexes on grants
  Local secondary index  home      (user_id, home_sort)       strong reads allowed
  Global secondary index by_file   (live_file_id, user_id)    eventually consistent
```

| Question | Access path |
|---|---|
| Can Ben read file f9? | Point read on `grants` with (Ben, f9), plus the `files` row |
| What can Ben open? | Range read on `home` for Ben, newest first, 50 rows |
| Who can open f9? | Range read on `by_file` for f9, which can lag a recent change for a moment |

- **Owner row:** The owner has a normal grant row. The home page then needs one query, and the check has no special case.
- **Revoke keeps the row for a while:** A revoke sets the role to `none` and removes the two index attributes. The row leaves both indexes, because an item without an index key is not indexed. The row records who revoked the access, and `expires_at` deletes it after 30 days. A new share to the same user must clear `expires_at`. Otherwise the cleanup would later delete a live grant.
- **Role change:** A role change keeps the original `granted_at`, so the file does not jump on the home page.

**Transactions:**

```text
Create file:  put files row
              put owner's grant row

Share:        check that the caller's grant row has role = owner
              check that the files row is active
              write up to 50 grant rows, and clear expires_at on each
              put the idempotency row, only if the key is new

Revoke:       check that the caller's grant row has role = owner
              check that the target is not the owner, so no file loses its owner
              set the target's role to none and remove its index attributes

Transfer:     change both users' grant rows and files.owner_id together
```

The share transaction checks the caller's right at commit time. Without this, a user who just lost ownership could still complete a share. The largest share has 53 items, which is under the DynamoDB limit of 100 items per transaction.

## **Architecture:**

```text
   Browser / app
        |
        v
  +-------------+    share, revoke, home     +----------------------+
  | API gateway |--------------------------->|  Permission service  |
  +-------------+                            |  (stateless, 3 AZs)  |
        |                                    +----------------------+
        | open file                             ^        |        |
        v                                       |        |        | file names
  +--------------+     check(user, file)        |        |        v
  | File service |------------------------------+        |   +---------+
  +--------------+                                       |   |  Redis  |
        |                                                |   +---------+
        | short-lived URL after "allowed"                v        | miss
        v                                       +-----------------v----+
  +--------------+                              | DynamoDB             |
  | Object store |                              |   files, grants      |
  +--------------+                              +----------------------+
                                                         | change stream
                                                         v
                                                +----------------------+
                                                | Workers              |
                                                |  audit log           |
                                                |  trash cleanup       |
                                                |  share notifications |
                                                +----------------------+
```

**Check path:** The file service asks for a decision. The permission service reads the grant row and the file row in parallel with strong consistency. Each server may reuse a file row for one second, as deep dive 4 explains, but it never reuses a grant row. It allows the action only if the file is active and the role covers the action. A trashed file is closed to everyone, and the owner restores it through a separate call.

**Home path:** The service reads 50 grant rows from the `home` index with strong consistency. It gets the file names from Redis and fills the misses from `files`. It drops trashed files and reads further to fill the page. A name in Redis lives for at most 60 seconds, so a rename or a trashed file may show late on the home page. The check still denies a trashed file.

**Share path:** The service runs the transaction above and returns after the commit. Audit records and emails come from the change stream, so a mail failure cannot undo a share.

## **Deep dives:**

**1. One table that serves both reads**

The check and the home page both begin with a user. The key (user, file) puts all of one user's grants together, so both reads touch one partition key. A table keyed by file would make the home page search every partition. A single list of users inside each file record would have the same problem, and it would also make popular files into huge records.

**2. Keeping the check and the home page in agreement**

Two separately updated copies can disagree. Ben could lose access and still see the file name on his home page. A local secondary index supports strongly consistent reads, so the home page reflects a revoke at once.

This choice has a cost. DynamoDB limits one partition key to 10 GB across the table and its local indexes. At 400 bytes per grant for both copies, that is 25 million grants per user. My limit of 1 million grants uses about 400 MB, so there is room. The `by_file` index is eventually consistent, which is acceptable because no access decision uses it.

To enforce the limit, I keep an approximate count per user from the change stream. The limit is a safety margin, so a small overshoot does no harm.

**3. Revocation and stale content**

I do not cache grants in the first version. The numbers show that direct reads are affordable, and a grant cache would weaken the revoke promise.

If a cache is needed later, there is a specific danger. Suppose Ana removes Ben and then adds a secret to the file. A stale check could let Ben read content written after his removal. The fix is to save a permission version with each content version, and to require the check to use data at least that new. Google's published Zanzibar design uses this idea.

Some leaks remain, and I would state them:

- A download URL that was already issued works until it expires. I set it to 60 seconds. Very sensitive files can stream through the file service instead.
- A copy that Ben already downloaded is out of our control.

**4. Hot keys**

One DynamoDB partition supports up to 3,000 read units and 1,000 write units per second.

- **Popular file:** Grant reads spread across users, so they are safe. The single file row is the hot spot. Each server keeps file rows in memory for one second. With 87 servers, one file causes about 87 reads per second. A deletion then takes up to about one second to reach every server.
- **Busy account:** An automated account may exceed one partition. I rate limit it, and I would cache its grants only if its owner accepts a short revoke delay.

**5. Deleting a shared file**

A file may have thousands of grants, so I do not delete them in the request. The delete call changes the file status, and checks begin to deny. A worker removes the grant rows after 30 days in the trash. A restore before then needs one write, because the grants are still there. The worker finds rows through `by_file` and repeats the pass later, because that index can lag.

**6. Every content path needs the check**

The home page is a list for convenience, and it does not protect anything. Downloads, previews, thumbnails, exports and search results must each call the check. The object store is private and accepts only signed URLs from the file service.

## **Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Store | DynamoDB with two indexes | One PostgreSQL database with a unique index on (user, file) and an index on file | The data fits on one primary. It is simpler and gives ad hoc queries |
| Home index | Local index with strong reads | Global index with eventual reads | Users exceed the 10 GB limit, and a short delay is acceptable |
| Grant cache | None | Cache with a short lifetime or versions | Read cost or latency becomes a proven problem |
| Check location | Central service | Permissions inside a signed token | The list is tiny and revocation may wait until the token expires |
| Model | Roles on user and file pairs | A general relationship graph | Many products need nested groups and folders |
| File names | Read from cache by file ID | Copy the name into each grant | Renames are rare and the name lookup dominates cost |

**Failing closed:** Denying on errors turns an outage of this service into an outage of all file opens. I accept that because private data is at stake. The cost is the reason that the check path has only one required dependency, the database.

## **Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Database errors or timeouts | One quick retry inside the time budget, then 503, and the file service denies |
| Redis is down | The home page reads names from the database at a limited rate, or shows rows without names. Checks are not affected |
| One zone is lost | The other two zones carry peak load |
| Two share calls conflict | The transaction fails and retries with random delay |
| Change stream worker stops | Access stays correct. Audit and emails fall behind, and I alert well before the 24-hour stream limit |
| Bad deployment allows too much | Release to a small share of traffic, compare decisions with the old version, and roll back on any unexplained allow |

**Metrics:**

- check latency at p50 and p99, error rate, and the rate of allow and deny decisions
- home page latency, page fill rate and name cache hit rate
- throttled requests by table, transaction conflict rate and change stream age
- time from a revoke to the first denied check, measured by a synthetic test user every minute

**Correctness audit:** A daily job samples files and compares three things: the owner in `files`, the owner row in `grants`, and the entries in `by_file`. Any mismatch raises a ticket. A sampled "allow" without a matching grant pages the team.

**Audit log:** Every grant change goes to append-only storage with the actor, the time, and the old and new roles. I log all denied checks and a sample of allowed ones. Logging all 2 billion checks at 100 bytes each would create 200 GB per day, so I would do that only if compliance requires it.

## **Follow-ups:**

**1. Share with a group of 10,000 people**

Let a grant's principal be a user or a group, and add a membership table with an index in each direction. A check reads the user's groups, then reads the grant rows for the user and each group. It uses the strongest role that it finds. The home page merges the user's list with the lists of the user's groups.

The alternative copies each group grant to every member. One share would then write 10,000 rows, and each new member would need rows for all of the group's files. I choose the merge because a user is usually in few groups. With 10 groups, a check reads up to 11 grant rows.

Two details matter. A membership change must take effect as quickly as a revoke, so membership also needs strong reads. A file may arrive through two groups with different times, so the server removes repeats inside a page and the client removes repeats across pages.

**2. Folders and inherited access**

Store the parent of each file and folder, and place grants on any level. A check walks up the parents until it finds enough access. I would cap the depth at 20 and cache the parent chain. A move changes one parent link, so it takes effect without rewriting grants.

I would show a shared folder as one home page entry that opens on click. If the interviewer insists on every nested file, I would build a flattened index per user in the background. That index would lag after moves, and the check would remain the authority.

**3. A link that anyone can open**

Create a random token of at least 128 bits, and store only its hash with the file ID, role and expiry. Opening the link checks the token in place of a user grant. The owner can disable it. I would not add such files to a visitor's home page until the visitor saves them.

**4. How fast a revoke works**

New checks deny as soon as the call returns. A download URL that already exists lasts up to 60 seconds. A long editing session must check again at intervals or on a revoke event. Downloaded copies cannot be recalled.

**5. A popular file, or a user with a million files**

The one-second memory cache protects the popular file. The user with a million files still reads one page of 50 rows, because the cursor goes straight to the next position. Listing the people on a widely shared file is also paged.

**6. Sort by last modified**

An edit would have to update the sort key on every grant of that file. With 1.8 grants per file, 100 million edits per day would cause 180 million row updates, or about 2,083 per second on average. That is affordable, but a file shared with thousands makes one edit expensive. I would group edits into one update every few minutes and skip widely shared files. Those files need a separate small list that the home page merges at read time.

**7. Search that respects permissions**

Index file names and contents with the file ID. Query the index with the user's allowed principals as a filter, then run the real check on each result before showing it. The filter keeps the search fast, and the final check covers index lag. Result counts must also come from allowed files, because a count can leak information.

**8. Several regions**

Give each user's grants one home region, and send writes and checks for that user there. This keeps strong reads, and it adds latency for travelers. Sharing across regions writes a grant in the recipient's region, and the file row stays in the owner's region. A check still needs the file's status, so I would copy that status to every region. A deletion then takes effect after the copy delay, while a revoke stays immediate. A share then cannot use one local transaction, so it needs a recorded workflow with retries. I would add regions only for a legal or latency need.

**9. First version with a small team**

Build it on one PostgreSQL primary with a standby. Use a `grants` table with a primary key on (user, file) and an index on file. Ship share, revoke, home and check with the same API. Move to a partitioned store when size or load tests demand it. The API and the access patterns stay the same.

## **What a strong answer shows at each level:**

- **SDE I:** The candidate defines a grant table, writes the four APIs, and explains the index behind the check and the home page. The candidate checks access on the server for every file open.
- **SDE II:** The candidate also sizes the system and picks keys from the access patterns. The answer covers the revoke race, pagination, hot files, idempotent shares and failing closed.
- **Senior (L6):** The candidate also states an exact revocation promise and lists its limits. The answer compares merging at read time with copying at write time for groups, plans a safe rollout, and explains what to leave out of version one.

**Common mistakes:**

- The design treats the home page as the access control and never defines a separate check.
- The design stores a list of users in the file record and cannot serve the home page.
- The design caches permissions without saying how long a revoked user keeps access.
- The candidate starts with nested groups and a relationship graph before the simple case works.
