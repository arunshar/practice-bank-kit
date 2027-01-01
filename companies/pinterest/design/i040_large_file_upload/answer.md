# i040: Design a large-file upload service with offline notification, design answer

**Main idea:** A small synchronous API owns the state of each upload, and it never touches file bytes. The client sends chunks straight to object storage. The finalize call saves the new state and a work event in one transaction, so background work cannot be lost. The final result and the user's inbox entry are also saved in one transaction, so the notice cannot be lost either.

The report confirms only the topic. Every number here is an assumption from `question.md`, or it is computed from one.

**Time plan for 45 minutes:** Spend 5 minutes on questions, 4 on scale, 7 on the API and data model, 10 on the diagram, 14 on deep dives and 5 on failures. Practice drawing boxes in CoderPad first, because the drawing is reported to go into the debrief.

**Clarify:**

Ask these questions, and offer a default for each so that the discussion keeps moving.

1. Does "synchronous API" mean that the call answers right away while processing continues later? I assume yes. It could also mean sync between devices, so I ask this first.
2. Does the offline notice report the result of an upload? I assume yes, for both success and failure.
3. How large are the files, and how many arrive each day? I assume 50 GB at most, 200 MB on average, and 5 million per day.
4. Does "batched" mean many chunks of one file or many files? I assume chunks.
5. May a file be read before its scan ends? I assume no.
6. Which channels reach the user? I assume an inbox and push, with email and webhooks as options.

I would write four rules on the board:

- **One upload for each intent:** A repeated create request returns the same upload.
- **No early visibility:** A file can be read only when its state is `SUCCEEDED`.
- **One final result:** An upload reaches exactly one final state, and that state never changes.
- **No silent ending:** Every success or failure has an inbox entry.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| New uploads on average | 5,000,000 / 86,400 | about 58 per second |
| New uploads at peak | 58 x 5 | about 290 per second |
| New bytes per day | 5,000,000 x 200 MB | 1 PB |
| Average bandwidth | 1 PB / 86,400 s | 11.6 GB/s |
| Peak bandwidth | 11.6 GB/s x 5 | 58 GB/s, or about 463 Gbps |
| Active uploads at peak | 58 GB/s / 2 MB/s | about 29,000 |
| Chunks in an average file | 200 MB / 16.78 MB | 12 |
| Chunks in the largest file | 50 GB / 16.78 MB | 2,981 |
| Chunk writes at peak | 290 x 12 | about 3,500 per second |
| Time to send the largest file | 50 GB / 2 MB/s | 25,000 s, or about 7 hours |
| Scan workers busy at peak | 58 GB/s / 100 MB/s for each worker | about 580 |
| Time to scan the largest file | 50 GB / 100 MB/s | 500 s, or about 8 minutes |
| Database transactions at peak | 290 x 10 | about 2,900 per second |
| New metadata per day | 5,000,000 x (1 KB + 12 x 200 B) | 17 GB |

The ten transactions for an average file are two for the create call, one signing batch, three chunk reports, one finalize, two worker updates and one delivery update. The create call needs two, because it saves the session first and the store's upload ID second. The relay marks outbox events in batches, so I leave that small load out.

Four conclusions follow:

- **Bytes must skip the API servers:** The database traffic is modest, but 463 Gbps through our own servers would be expensive and would add no value.
- **Resume is required:** A 7-hour transfer on a home or phone network will almost surely be interrupted.
- **The chunk count is safe:** Many object stores allow at most 10,000 parts, and the largest file needs 2,981. A lost chunk costs about 8 seconds of resending at 2 MB/s.
- **Processing is the bottleneck:** Workers must read every byte, so the fleet has to scale with queued bytes. A fixed fleet of 300 workers handles 30 GB/s. One peak hour would leave a backlog of about 100 TB, and clearing it at average load would take about 90 minutes.

**API:**

Every call uses HTTPS and a login token. The server takes the user ID from the token and never from the body.

| Call | What it does | Answer |
|---|---|---|
| `POST /v1/uploads` | It opens an upload. The body has name, size, type and optional notice settings. It needs an `Idempotency-Key` header. | 201 with `upload_id`, `chunk_size`, `chunk_count` and `expires_at` |
| `POST /v1/uploads/{id}/chunks:sign` | It takes up to 50 items, each with index, size and SHA-256. | 200 with one signed PUT URL for each item, valid for 15 minutes |
| `PUT <signed URL>` | It sends one chunk to object storage. The store checks length and checksum. | 200 with an ETag |
| `POST /v1/uploads/{id}/chunks:complete` | It reports up to 50 stored chunks with index, size, checksum and ETag. | 200 with a result for each item |
| `POST /v1/uploads/{id}/finalize` | It ends the sending phase. The body has the whole-file SHA-256. | 202 with the state and a status address, or 409 with the missing chunks |
| `GET /v1/uploads/{id}` | It reports state, stored chunks, missing chunk ranges, error code, and file details after success. | 200 |
| `DELETE /v1/uploads/{id}` | It cancels an upload that is still open. | 202 |
| `GET /v1/inbox?cursor=` | It lists the notices of the user. | 200 |

- **Batch size:** Fifty chunks at 2 MB/s take about 420 seconds, so all 50 URLs are still valid when they are used. One bad item in a batch does not reject the others.
- **Whole-file checksum:** The client sends it at finalize. It can then compute the hash while it reads the file for sending, and a 50 GB file does not have to be read twice.
- **Checksum type:** The service fixes it at SHA-256, so the create call has no field for it. If partners need other types, I would add a `checksum_algorithm` field.
- **Small files:** A file of up to 16 MiB is simply one chunk. The same calls work, so there is no second code path.
- **Errors:** A key that is reused with a different body gets 409. A file that is too large gets 413, a wrong type gets 415, and a limit gets 429 with `Retry-After`. Another user's upload gets 404.

**Data model:**

I use a relational store with strong consistency, because several steps must change two rows together.

```text
upload_sessions  (user_id, upload_id) PK
                 idempotency_key, request_hash, state,
                 name, declared_type, expected_size,
                 chunk_size, chunk_count, expected_sha256,
                 storage_upload_id, object_key,
                 attempt, lease_until, error_code,
                 created_at, last_activity_at, expires_at
                 UNIQUE (user_id, idempotency_key)

upload_chunks    (user_id, upload_id, chunk_index) PK
                 size, sha256, etag, status      -- SIGNED or STORED

inbox            (user_id, notice_id) PK
                 upload_id, outcome, error_code, created_at, read_at
                 UNIQUE (user_id, upload_id, outcome)

deliveries       (user_id, notice_id, channel, target_id) PK
                 status, attempts, next_try_at, provider_ref

outbox           (event_id) PK
                 user_id, type, payload, created_at, published_at
```

- **Partition key:** One database can carry this load at first. When it grows, I split by `user_id`. The unique key on `(user_id, idempotency_key)` works only when both requests reach the same shard, and a split by `upload_id` would break that. The upload ID carries its shard number, so a lookup by ID also finds the right shard.
- **Clean up of rows:** Chunk rows are deleted 7 days after the upload ends. Session rows are kept for one year, which is 5 GB per day, or about 1.8 TB.

```text
UPLOADING --finalize--> FINALIZING --worker claims--> PROCESSING --> SUCCEEDED
    |                                                     |
    | user cancels, or time runs out                      +--------> FAILED
    v
CANCELLED or EXPIRED
```

**Architecture:**

```text
 CONTROL PATH: small JSON, synchronous
+--------+ 1 create, 2 sign  +---------+   +------------+   +-------------+
| Client |------------------>| Gateway |-->| Upload API |-->| Metadata DB |
| app or | 4 report chunks   | login,  |   | validate,  |   | sessions,   |
| SDK    | 5 finalize, status| limits  |   | sign URLs  |   | chunks,     |
+--------+                   +---------+   +------------+   | inbox,outbox|
  |   ^                                                     +-------------+
  |   |                                       6 relay reads outbox |  ^
  |   |                                                            v  |
  |   |                                                +-----------+  |
  |   |                                                | Work queue|  |
  |   |                                                +-----------+  |
  |   |  DATA PATH: file bytes                               |        |
  |   |                                                      v        |
  | 3 PUT chunks   +----------------+   7 join, read  +------------+  |
  +--------------->| Object storage |<--------------->| Processing |--+
      |            | private bucket |                 | workers    | 8 final state
      |            +----------------+                 | hash, scan,|   + inbox row
      |                                               | format     |   + event
      |                                               +------------+
      |  NOTICE PATH: asynchronous
      |            +----------------+    +--------------+
      +------------| Push, email or |<---| Notification |<-- 9 notice queue
                   | webhook        |    | workers      |    (fed by the relay)
                   +----------------+    +--------------+

 SWEEPER (timer): expires old uploads, requeues stuck ones, deletes orphans
```

**Upload flow:**

1. The client creates the upload. The API checks access, size, type and quota. It saves the session, opens a multipart upload in the store, and returns the ID.
2. The client hashes chunks and asks for signed URLs in batches.
3. It sends about four chunks at once. It retries a failed chunk with backoff and jitter.
4. It reports the stored chunks in batches. After a break, it reads the status and sends only what is missing.
5. It calls finalize. The API checks that every chunk is recorded and that the sizes add up. One transaction then moves the state to `FINALIZING` and adds an outbox event. The client gets 202 and may disconnect.
6. A relay copies the event from the outbox to the work queue.
7. A worker claims the upload, joins the chunks, and reads the file once to hash it, scan it and check its format.
8. One transaction saves the final state, the inbox entry and a notice event.
9. Notification workers send the push, email or webhook. The user opens the app later and sees the inbox entry in any case.

**Deep dives:**

**1. From the synchronous call to the background work:** The API could save the state and then write to the queue. A crash between the two would leave an upload stuck forever. The outbox avoids this, because the state and the event are saved in one transaction. The relay may publish an event twice after a crash, so every worker must be safe to run twice. A repeated finalize call finds that the state has already moved, and it returns the current state. The finalize call stays fast because it reads only our database. The slow checks against the object store belong to the worker.

**2. Idempotent and recoverable chunks:**

- **Create:** The unique key on user and idempotency key stops a second session. If the first request died before the multipart upload was opened, the retry finds an empty `storage_upload_id` and opens it. Two retries can race here. A conditional update lets one win, and the loser aborts its own multipart upload.
- **Sign:** The first signing request fixes the checksum for that index. A later request with the same checksum gets a new URL. A different checksum means that the local file has changed, so it gets 409 before any bytes are replaced.
- **Send:** The signed URL covers one index, one length and one checksum. A second PUT writes the same bytes to the same part, so it is harmless.
- **Report:** The row is an upsert on the upload and the index. A repeated report changes nothing.
- **Lost report:** The bytes may be stored even though the report never arrived. The client can report again, and the worst case is one resent chunk.

**3. Where each check happens:**

| Stage | Check | On failure |
|---|---|---|
| Create | Login, quota, name length, declared size and allowed type | The call is refused, and no bytes are sent. |
| Sign | The index is in range, and the size is exactly the expected one | The item is refused. |
| Chunk arrival | The object store compares length and checksum | The PUT fails, and the client sends that chunk again. |
| Finalize | Every index is recorded, and the sizes add up to the declared size | The call returns 409 with the missing chunks. |
| Worker, before the join | The store's own part list matches our rows by index, size and ETag | A missing part ends the upload as `FAILED`. |
| Worker, after the join | Whole-file SHA-256, real type from the content, malware and policy scan | The upload ends as `FAILED` with a clear reason. |

The client's report is only a claim, so the worker compares it with the store's list. The declared type is also only a claim, so the worker reads the file's real signature. Scanning must run on the joined file, because harmful content can cross a chunk border.

**4. Workers that crash:** A worker claims an upload with a conditional update that sets a 2-minute lease and raises `attempt` by one. It renews the lease while it works, because a 50 GB file takes at least 500 seconds. The final update names the attempt number, so an old worker that wakes up late cannot overwrite a newer result.

A worker can also die after the join and before it saves anything. The next worker asks to join again, and the store may say that the multipart upload is gone. The worker then looks for the object at `object_key`. If the size matches, it continues with the hash and the scan.

I separate two kinds of failure. A bad checksum or malware is final, so there is no retry. A timeout is temporary, so the job is retried with backoff up to five times. After that the job goes to a dead-letter queue and an engineer is alerted. The upload stays in `PROCESSING` while an operator can still replay it. If it is not fixed within 24 hours, it ends as `FAILED` with an internal error code, and the message says that the file was not at fault.

**5. A notice that is reliable:** No system can promise exactly one push. A provider can accept a message and then lose its answer, and the sender cannot tell this from a failure. I therefore make one part exact and the rest repeatable.

- **Inbox:** The entry is saved in the same transaction as the final state, and a unique key allows only one entry for each upload and outcome. An upload reaches only one final state, so it gets only one final entry. This is the reliable record.
- **Push:** It is a hint that points to the inbox. Every retry uses the same collapse key, so a phone that supports it shows one message. The payload says only that an upload finished, because a file name on a lock screen can be private.
- **Email:** The worker passes the notice ID as the provider's idempotency key when the provider supports one. Without that support, a rare duplicate is possible.
- **Webhook:** Each call has a stable event ID and a signature, so the partner can drop repeats and check the sender. The partner registers the address in advance, and internal addresses are blocked.

The worker retries temporary errors after about 1 minute, 5 minutes, 30 minutes and 2 hours, and it stops after 24 hours. A dead device token is deleted and not retried. A failed push never changes the upload state. When the app comes back online, it reads the inbox, so a lost push only delays the news.

**6. Cost and cleanup:** Assume that 5% of the bytes belong to abandoned uploads. That is 50 TB per day. With a 3-day expiry, about 150 TB sit unused, and at an assumed price of $0.02 per GB each month this costs about $3,000 per month. A 7-day expiry would cost about $7,000. The sweeper aborts expired uploads, and a storage lifecycle rule acts as a backup. It also deletes the joined object of a failed upload, so rejected content does not stay in the bucket. An expired upload adds an inbox entry but sends no push, because the user most likely left it on purpose.

The other large costs are the final bytes and the scan workers. Scan workers can run on cheaper machines that may be stopped at any time, because the lease already handles a lost worker.

**7. Security and fair use:** A signed URL allows one chunk, one method and 15 minutes. The bucket is private, and data is encrypted in transit and at rest. The name from the user is never used as an object key. The gateway limits how many uploads a user can open per minute and how many can be active at once. It cannot see the bytes, so the API controls bandwidth by signing fewer chunks at a time. An audit log records creates, cancels and final results, and it never stores a signed URL.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Path of the bytes | Direct to object storage | Through our API servers | It removes 463 Gbps from our fleet. We lose direct control over a running transfer. |
| Chunk tracking | Rows in our database, reported in batches | Ask the object store on each status call | Status is fast, and a changed chunk is caught early. The cost is extra writes and a comparison before the join. |
| Metadata store | Relational database | Key-value store | The outbox needs a transaction over several rows. A key-value store would be easier to split. |
| Whole-file check | The worker reads the file again | Combine the chunk hashes into one root hash | The scan reads every byte in any case, so a true SHA-256 is almost free. The root hash is better when no scan is needed. |
| Inbox write | Same transaction as the final state | A separate notification service writes it | The notice cannot be lost. The upload service then owns a small inbox table, and a large company may prefer the outbox alone. |
| Final result | Inbox and push | Keep a connection open | The user may be gone for hours. A connected client can still poll the status with backoff. |
| Unscanned files | One private bucket, with access controlled by state | A separate quarantine bucket | It avoids copying up to 50 GB. A separate bucket is safer if other teams read the bucket directly. |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| The network drops during sending | Progress pauses | The client reads the status and continues with the missing chunks. |
| The API crashes after the finalize commit | The call seems to fail | The retry returns the current state, and the relay still sends the event. |
| The queue is down | Processing starts late | Events wait in the outbox. |
| A worker dies | Nothing | The lease ends, and another worker takes over. |
| The scanner is down | The state stays `PROCESSING` | Files wait and are never released without a scan. |
| The push provider is down | Push arrives late | Retries continue, and the inbox entry already exists. |
| The database primary fails | New calls fail for a short time | A synchronous replica takes over. Signed PUTs that have started still finish. |

- **Success measures:** I track the share of started uploads that succeed, split by file size, client version and region. I count user cancels separately.
- **Sending:** I track the chunk retry rate, checksum failures and expired URLs.
- **Processing:** I track queued bytes, the age of the oldest job, time from finalize to the final state, and the dead-letter count.
- **Notices:** I track time from the final state to the first send, the success rate for each channel, and dead device tokens.
- **Cost:** I track the bytes held by unfinished uploads.
- **Alerts:** I page someone when the oldest outbox event is over 5 minutes old, when jobs miss the 5-minute target, or when a finished upload has no inbox entry. One failed upload does not page anyone.

A daily check compares finished uploads with stored objects and inbox entries, because this finds bugs that the live metrics miss.

**Follow-ups:**

1. **Meaning of "synchronous API":** I read it as a call that answers at once. For sync between devices, I would add a change log for each user with a growing sequence number. A device asks for the changes after its last number, and the push only tells it to ask. The upload path stays the same.
2. **Deletes:** The same pattern works. The delete call hides the file at once and returns 202. A worker removes the bytes, and a `file_deleted` event can create a notice.
3. **Crash after the finalize state is saved:** The event was saved in the same transaction, so the relay publishes it after the restart.
4. **Worker dies after the join:** The next worker finds the joined object by its key and continues. Deep dive 4 has the details.
5. **Duplicate or lost notices:** The inbox has exactly one entry. A push or email can repeat in rare cases, and a push can be lost. The app reads the inbox when it reconnects.
6. **Chunks through our servers:** It would allow checks during the transfer and hide the store from clients. It would also mean paying for 463 Gbps at peak. I would choose it only if a rule forbids direct access to storage.
7. **Checksum of 50 GB:** The store checks each chunk on arrival. The worker computes the whole-file hash during the scan, so one read of about 500 seconds serves both.
8. **One heavy user:** Limits apply to open uploads, signing calls and stored bytes. Workers also take jobs from each user in turn, so one large batch cannot fill the queue.
9. **Abandoned uploads:** They cost about $3,000 per month under the stated assumptions. A shorter expiry lowers this, but it hurts users with slow networks.
10. **Scanner down for two hours:** Uploads still work, and their state shows that processing is delayed. No file is released. After the outage, workers scale up by queued bytes, and small files go first in a separate queue.
11. **Many files in one request:** I add `POST /v1/upload-batches`, which returns one upload ID for each file. Each file succeeds or fails alone. The user gets one summary notice when the last file ends, so 200 files do not cause 200 pushes.

**What a strong answer shows at each level:**

The report names level IC14. The notes on other levels are my own guide and do not come from a source.

- **Below IC14:** The candidate keeps bytes away from the API servers, splits the file into chunks, and shows a status call and a queue. The happy path is complete.
- **IC14:** The candidate also makes every call safe to repeat, places each check at the right stage, and explains the outbox and repeatable workers without being asked. The diagram is clear and labeled.
- **IC15:** The candidate leads the talk with the unclear words in the prompt. The candidate finds the gap between the join and the database update, explains why exactly one push is impossible, and sizes the worker fleet with real arithmetic.
- **Above IC15:** The candidate also covers cost ownership, a shared notification platform, data location rules, and a rollout plan with clear measures. The candidate says what to leave out of the first release.

**Common mistakes:** Weak answers mark a file as ready before the scan ends. Others write to the database and the queue in two separate steps, trust the client's checksum, or promise exactly one push. Another common mistake is to spend 20 minutes on storage and never reach the notice, which is the unusual part of this question.
