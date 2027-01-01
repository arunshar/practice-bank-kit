# a152: Core dump collection system, design answer

**Short version:** The agent registers a small crash record first, and the control plane decides whether the full dump is worth keeping. An admitted dump goes straight from the host to object storage in resumable parts. A relational database holds the searchable metadata and the state of each dump. Limits per crash signature and per service protect the platform when a bad release crashes the whole fleet.

The source gives only a short summary, so every number below is an assumption to confirm with the interviewer.

**Clarify:**

| Question | Assumed answer | Effect on the design |
|---|---|---|
| How many hosts and crashes are there? | 200,000 hosts and 0.5 crashes per host per day | Metadata traffic is small, and bytes dominate. |
| How large is a dump? | 2 GB raw and 400 MB compressed on average, with a 256 GB raw limit | Uploads need parts and resume support. |
| Must every dump be kept? | No, but every crash must be counted | Admission control can drop repeated dumps. |
| Who may read a dump? | The owning team and approved responders | Each download needs a check and an audit record. |
| How long is data kept? | Dumps for 14 days and metadata for 400 days | The two stores have separate lifetimes. |
| How fresh must the data be? | Metadata in one minute, an average dump in five minutes | Processing can be asynchronous. |

The most useful question is whether every dump must be kept. The answer changes the storage bill by a factor of ten, as the next section shows.

**Scale:**

```text
Crashes per day        200,000 hosts x 0.5               = 100,000
Average crash rate     100,000 / 86,400 s                = 1.2 per second

If every full dump is kept
  Bytes per day        100,000 x 0.4 GB                  = 40 TB
  Average ingest       40 TB / 86,400 s                  = 463 MB/s
  Stored for 14 days   40 TB x 14                        = 560 TB

If admission keeps 10 percent (an assumption to measure)
  Full dumps per day   10,000
  Bytes per day        10,000 x 0.4 GB                   = 4 TB
  Average ingest       4 TB / 86,400 s                   = 46 MB/s
  Peak ingest at 10x                                     = 463 MB/s
  Stored for 14 days   4 TB x 14                         = 56 TB

Metadata
  Bytes per day        100,000 x 4 KB                    = 400 MB
  Rows in 400 days     100,000 x 400                     = 40 million
  Stored for 400 days  400 MB x 400                      = 160 GB before indexes
```

**Crash storm:** The storm sets the limits, because the average is small. Suppose one bad release crashes 50,000 hosts in ten minutes.

```text
Register calls         50,000 / 600 s                    = 83 per second
Bytes if all upload    50,000 x 0.4 GB                   = 20 TB
Bandwidth if all upload  20 TB / 600 s                   = 33 GB/s (267 Gbit/s)
Bytes with a cap of 20 dumps for one signature  20 x 0.4 = 8 GB
```

The metadata path absorbs the storm easily. The byte path needs the cap.

**Upload time:** The agent limits itself to 200 Mbit/s, which is 25 MB/s. An average 400 MB dump takes 16 seconds. A 256 GB dump compresses to about 51 GB at the same ratio, so it takes about 34 minutes.

**API:**

```text
POST /v1/crashes
  { crash_id, service, build_id, signal, crashed_at,
    raw_signature, top_frames, est_compressed_bytes, agent_version }
  -> { decision: UPLOAD | METADATA_ONLY, reason, upload_id?, part_size? }

POST /v1/crashes/{crash_id}/part-urls    { upload_id, part_numbers }
  -> { urls: [ { part_number, url, expires_at } ] }

GET  /v1/crashes/{crash_id}/parts        -> parts already stored
POST /v1/crashes/{crash_id}/complete     { upload_id, parts, sha256, bytes }
  -> { state: VERIFYING }

GET  /v1/crashes?service=&build=&signature=&host=&signal=&from=&to=&cursor=
GET  /v1/crashes/{crash_id}
GET  /v1/signatures?service=&from=&to=&sort=count

POST   /v1/crashes/{crash_id}/download   { reason } -> { url, expires_at, sha256 }
PUT    /v1/crashes/{crash_id}/pin        { until, reason }
DELETE /v1/crashes/{crash_id}/pin
```

- **Agent identity:** The agent uses a short-lived machine credential. The server takes the host from that credential and checks with the deployment system that the service runs there. It does not trust the ownership claims in the request body.
- **Idempotency:** The host creates `crash_id` once and writes it to local disk. A repeated register call returns the stored decision. A repeated complete call returns the current state.
- **Paging:** Search uses a cursor over `(crashed_at, crash_id)`, so a page stays stable while new crashes arrive.

**Data model:**

```sql
crash (
  crash_id          uuid,
  crashed_at        timestamptz,      -- monthly partition key
  received_at       timestamptz,
  host_id           text,
  service_id        text,
  build_id          text,
  signal            int,
  raw_signature     text,             -- from module offsets, computed on the host
  issue_id          text,             -- from function names, computed on the server
  top_frames        jsonb,
  state             text,
  state_version     bigint,
  object_key        text,
  bytes             bigint,
  sha256            text,
  truncated         boolean,
  dump_expires_at   timestamptz,
  pinned_until      timestamptz,
  primary key (crash_id, crashed_at)
)
index (service_id, crashed_at desc, crash_id)
index (service_id, issue_id, crashed_at desc)
index (service_id, build_id, crashed_at desc)
index (host_id, crashed_at desc)
partial index (dump_expires_at) where state = 'AVAILABLE'

crash_key       (crash_id primary key, host_id, crashed_at)
signature_quota (service_id, build_id, raw_signature, day, admitted, max_admitted)
service_quota   (service_id, day, reserved_bytes, max_bytes)
upload_lease    (crash_id, upload_id, reserved_bytes, expires_at)
access_audit    (audit_id, crash_id, user_id, action, reason, decision, at)
outbox          (event_id, crash_id, type, created_at, sent_at)
```

A partitioned table needs its partition key inside every unique key. The small `crash_key` table therefore enforces one record per `crash_id`, and it also lets the API find the right partition. A host clock can be wrong, so the server replaces a `crashed_at` that is in the future or older than the spool allows with `received_at`. Without this rule, a bad clock could point to a partition that does not exist.

The object key is `dumps/{service_id}/{crash_id}/core.zst`. The key can be computed from the record, so a repair job can always match objects to rows.

**Dump states:**

```text
REGISTERED --cap reached--> METADATA_ONLY
     |
     +--admitted--> UPLOADING --complete--> VERIFYING --ok--> AVAILABLE
                        |                      |                  |
                   lease expires            bad file        retention ends
                        v                      v                  v
                     ABANDONED              REJECTED     DELETING --> DELETED
```

Each change is a conditional update on the current state. DELETED refers to the dump only, and the crash row stays searchable until its own period ends.

**Architecture:**

```text
 HOST                                      CONTROL PLANE
+----------------------------+      +-------------------------------+
| process crashes            |      | Ingest API                    |
|   | kernel pipes the core  |  1   |  - machine identity           |
|   v                        |----->|  - admission and quotas       |
| crash handler              |  2   |  - upload URLs                |
|   | compress, checksum     |<-----|                               |
|   v                        |      +---------------+---------------+
| bounded disk spool         |                      |
|   v                        |                      v
| upload agent               |          +-----------------------+
+-----------+----------------+          | Relational database   |
            | 3  parts, direct          | metadata, state,      |
            v                           | quotas, outbox        |
   +------------------+                 +-----+-----------+-----+
   | Object storage   |                       |           ^
   | encrypted dumps  |                  4    v           | 6
   +---+----------+---+                 +-----------+     |
       |          ^                     | Queue     |     |
       | 5 read   | delete              +-----+-----+     |
       v          |                           v           |
   +------------------+   symbol store  +-----------------+-----+
   | sandboxed read   |<--------------->| Verify and symbolize  |
   +------------------+                 | workers               |
                  |                     +-----------------------+
           +------+-----------+
           | Retention worker |
           +------------------+

 Engineer --> Query API --> authorization --> audit --> short-lived URL
                 |                                          |
                 v                                          v
          database replica                           object storage
```

**Write path:**

1. The crash handler saves a compressed dump to local disk, and the agent registers the crash.
2. The ingest API stores the metadata, applies the limits and returns a decision.
3. For an admitted dump, the agent sends parts directly to object storage. The API servers never carry the dump bytes.
4. The complete call finishes the object. A single transaction then sets VERIFYING and writes an outbox event, and a relay moves the event to the queue.
5. A worker streams the object, checks its hash and extracts the stack in a sandbox.
6. The worker records the issue group and sets AVAILABLE.

**Read path:** The engineer searches the metadata and picks a crash. The API checks permission, writes the audit record and returns a URL that works for five minutes.

**Deep dives:**

**1. Capturing the dump safely on the host:**

- Linux can pipe a core to a user-space handler through the `core_pattern` setting. This setting covers the whole host, so one handler serves all containers and maps each process to its service.
- The handler runs outside the crashed container. It has its own CPU, memory and disk limits.
- The process cannot fully exit until the handler has read the core. A 2 GB dump may take seconds, and a 256 GB dump may take minutes. Services that must restart quickly can choose a small dump with only stacks and registers.
- The handler compresses while it reads, so it never needs space for the raw file.
- The spool has a fixed limit, such as 60 GB. When it is full, the handler keeps the stack and metadata and skips the memory. A crash collector must never fill the disk of a healthy host.
- The spool also drops any file older than three days. Without this rule, a dump whose upload was abandoned would hold disk space forever.
- The agent runs separately from the crashed service and resumes its spool after a reboot.

**2. Admission control:**

The agent computes `raw_signature` from the signal and the top stack frames. Each frame is a module build ID plus an offset, so the host needs no debug symbols. This step happens before the upload, which lets the server reject repeats cheaply.

```sql
BEGIN;
INSERT INTO crash_key ... ON CONFLICT (crash_id) DO NOTHING;
-- If the row already existed, check host_id and return the stored decision.
INSERT INTO crash (..., state) VALUES (..., 'REGISTERED');

SAVEPOINT quota;
UPDATE signature_quota SET admitted = admitted + 1
 WHERE service_id = :s AND build_id = :b AND raw_signature = :sig
   AND day = :d AND admitted < max_admitted;
UPDATE service_quota SET reserved_bytes = reserved_bytes + :est
 WHERE service_id = :s AND day = :d
   AND reserved_bytes + :est <= max_bytes;
-- If either update changed zero rows: ROLLBACK TO SAVEPOINT quota,
-- then set the state to METADATA_ONLY.
-- Otherwise insert upload_lease and set the state to UPLOADING.
COMMIT;
```

- The quota rows are created with an upsert before this transaction needs them.
- The conditional updates keep two requests from taking the last slot.
- All requests lock the signature row first and the service row second, so this path cannot deadlock on the two rows.
- During a storm, a cached "cap reached" flag lets most requests skip the hot quota row. The flag expires after a few seconds because an abandoned upload may return a slot.
- An expired lease returns its slot and bytes once. The state change from UPLOADING to ABANDONED guards that refund.
- The complete step replaces the estimated bytes with the real size.

The cap of 20 applies to one service, build and signature per day. A new build therefore gets new samples. An on-call engineer can raise the cap for one signature.

A bug that corrupts the stack can create thousands of different signatures. The service byte quota limits that case.

**3. Resumable upload:**

- Parts are 64 MiB. A 51 GB file needs about 760 parts, which is well below the 10,000-part limit of S3.
- The agent requests URLs in batches of 100, and each URL works for 15 minutes. It asks for new URLs when they expire.
- After a restart, the agent lists the stored parts and sends only the missing ones.
- Each part carries a checksum. The worker also checks the SHA-256 of the whole file while it reads the object.
- The upload lease lasts two hours, and each part-URL request renews it, up to 24 hours.
- The agent deletes its local copy only after the state is AVAILABLE, REJECTED or METADATA_ONLY.
- An object storage rule removes unfinished uploads after two days.

A crash can happen after the object is finished and before the database records it. The agent then repeats the complete call. The server finds the object at its known key, checks the size and continues. A repair job handles the case where the agent never returns.

**4. Grouping crashes:**

The worker loads debug symbols by build ID and turns offsets into function names. It drops common frames such as `abort` and the signal handler. It then hashes the top five remaining function names to form `issue_id`.

The two identifiers have different jobs. `raw_signature` is fast and controls uploads within one build. `issue_id` survives a rebuild and helps an engineer see that the bug existed last week.

Grouping is a guess. Two bugs can share a stack, and one bug can show several stacks. The stored frames and a version number on the grouping rule let us regroup old crashes later.

Metadata-only crashes also contain the raw frames, so workers can symbolize them without a core file. The register transaction writes an outbox event for each of these crashes, because no complete call will follow.

**5. Search:**

The first version uses PostgreSQL with monthly partitions. Forty million rows and a few writes per second fit comfortably, and one store keeps state and search consistent. Every query needs a time range, which defaults to seven days and limits the partitions it reads.

An OpenSearch index becomes useful when engineers want free text over stacks and logs. It would be fed from the outbox and could be rebuilt from the database.

**6. Access control and sensitive data:**

A core dump is a copy of process memory. It can hold customer records, passwords and private keys, so it deserves stricter rules than logs.

- The query API checks the current owner of the service for every request. Search results contain only services that the user may see.
- A download needs a stronger permission than a search. The highest-risk services also need a second approver.
- The API writes the audit record before it returns a URL. If the audit write fails, the download fails.
- A signed URL works for anyone who holds it. We keep it short, allow it only from the company network and never log it.
- Object storage blocks public access and encrypts each dump. Services with sensitive data get their own encryption key.
- The preferred path opens the dump on a managed debugging host, so the file does not reach a laptop.
- The service can mark secret memory with `MADV_DONTDUMP`. This lowers the risk but does not remove it, because secrets can be copied elsewhere.
- Workers treat each dump as hostile input. They run without network access beyond the needed stores, with fixed CPU, memory and time limits.

**7. Retention and the pin race:**

```sql
-- Retention worker
UPDATE crash SET state = 'DELETING', state_version = state_version + 1
 WHERE crash_id = :id AND crashed_at = :t AND state = 'AVAILABLE'
   AND dump_expires_at <= now()
   AND (pinned_until IS NULL OR pinned_until <= now());

-- Pin request
UPDATE crash SET pinned_until = :until, state_version = state_version + 1
 WHERE crash_id = :id AND crashed_at = :t AND state = 'AVAILABLE';
```

Both statements lock the same row, so one of them wins. If the pin comes first, the retention worker changes nothing. If deletion comes first, the pin request returns 409.

New downloads stop at DELETING. The worker removes the object one hour later, which gives running downloads time to finish. It then sets DELETED, and a failed deletion is safe to retry. A `REJECTED` file may still hold process memory, so it also needs an end date. The service sets its `dump_expires_at` to three days after the rejection, which leaves time to investigate. The daily repair job then deletes the object, and the row stays `REJECTED`.

Each team has a byte limit for pins, and every pin has an end date. Metadata partitions are dropped after 400 days, and the matching `crash_key` rows are deleted with them. A pin may not outlast the metadata.

A simple object lifecycle rule based on age would ignore pins. The database therefore drives deletion, and a daily report lists objects that should already be gone.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Direct upload to object storage | API servers stay small | The client flow has more steps | Hosts cannot reach object storage |
| Limited samples per signature | Storage falls by about ten times under the assumption | A rare variant may be lost | An audit rule requires every dump |
| Spool on disk before upload | The network can fail without losing the dump | It uses host disk | Hosts have no local disk |
| PostgreSQL for search | One consistent store | Weak free-text search | Text search or volume grows a lot |
| Full core | It shows heap and all memory | It is large and sensitive | Stack-only dumps answer most questions |
| Asynchronous symbolization | Uploads do not wait for workers | Function names appear later | No change expected |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Ingest API is down | The agent keeps the dump in its spool and retries with backoff and jitter. |
| Database fails over | Register and complete calls fail for a short time, then succeed on retry with the same ID. |
| Object storage is unavailable | Metadata still arrives. Uploads wait within the spool limit. |
| Agent stops during an upload | It resumes from the stored parts. The lease returns the quota if it never comes back. |
| Queue delivers an event twice | The state check and the result key make the second run harmless. |
| A dump breaks the worker | The job goes to a dead-letter queue after three tries, and the row is marked REJECTED with a reason. |
| Symbols are missing | The dump becomes AVAILABLE with raw offsets. The worker retries when the symbols arrive. |
| The crash handler itself crashes | A guard prevents it from dumping itself, and a counter reports it. |
| A host never reboots | Its spooled dump is lost. The design accepts this limit. |

**Main measurements:**

- **Collection success:** This is the share of admitted dumps that become AVAILABLE within five minutes. A starting target is 99 percent for dumps below 1 GB compressed.
- **Coverage:** Compare crash counts from the process supervisor with registered crashes. This check finds hosts where the agent is silently broken.
- **Freshness:** Track the 99th percentile delay from crash to searchable metadata.
- **Admission:** Track accepted and rejected dumps by service and reason.
- **Host safety:** Track spool use, handler time and the extra restart delay.
- **Backlog:** Alert on the age of the oldest message, because queue length alone hides slow work.
- **Retention:** Alert when any unpinned object is more than one day past its deletion time.
- **Security:** Alert on unusual download volume and denied requests by user.

A daily repair job compares database rows with objects in both directions. It fixes finished uploads that lack a state change and removes objects that have no row.

**Follow-ups:**

The source reported no follow-ups. These answers match the practice list in `question.md`.

1. **Bad release:** All 50,000 crashes are counted. Only 20 dumps are admitted for the signature, so ingest is about 8 GB. The count by build also gives the deployment system a rollback signal.
2. **Dropped network:** The agent lists the stored parts and sends the rest. At 64 MiB per part, each interrupted transfer repeats little work.
3. **Sensitive memory:** Use owner checks, short URLs, audits, encryption and managed debugging hosts. Let the most sensitive services send stack-only dumps.
4. **Grouping:** Use the offset signature before upload and the function-name hash after symbolization. Keep the frames so that the rule can change.
5. **Pin race:** The first conditional update wins, and the loser gets a clear result.
6. **Several regions:** Store dumps in the region of the crash, which avoids transfer cost and respects data location rules. Copy only the allowed metadata to a global index. Issue the download from the home region.
7. **Ten times the fleet:** This gives 1 million crashes per day, or 12 per second, and 400 million rows over 400 days. Object storage needs no design change. I would shard metadata by service or move search to OpenSearch after load tests show a need.

**What a strong answer shows at each level:**

- **SDE I:** The candidate separates large files from metadata, uploads with signed URLs and gives a working search table.
- **SDE II:** The candidate adds resumable parts, idempotent calls, a state machine, retention and access checks. The arithmetic supports the choices.
- **Senior SDE:** The candidate raises the crash storm without a prompt and limits uploads before the bytes move. They protect the host, treat memory as sensitive data and resolve the pin race.
- **Principal:** The candidate asks what engineers need to fix crashes and shows when a small dump is enough. They plan adoption across teams, cost ownership, data rules by region and a rollback signal for deployments.

**Time plan for a 55-minute round:** Leadership Principles can take 20 to 30 minutes, which leaves about 25 to 35 minutes. Spend 4 minutes on questions, 3 on scale, 8 on the API and main path, 10 on admission and upload, and 5 on access and retention. Use any remaining time for failures.
