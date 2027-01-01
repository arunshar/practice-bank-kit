# a149: Distributed log upload through a legacy API, design answer

**Short version:** Agents on each host send compressed chunks to a gateway, and the gateway writes them to Kafka. A small worker pool merges the chunks into files of about 4 MB and uploads each file through the legacy API. Each file gets a fixed name, and a database records the attempt before the call. The worker moves forward only after the API confirms the file. Kafka absorbs the difference between our traffic and what the old API can take.

**If the interviewer asks only about the worker, say this first:** "The worker polls Kafka on one thread and calls the API from a separate bounded pool. It pauses the partition while a call is running. Before the call, it saves the batch's offset range and file name. It then takes a rate-limit token and sends the file with a strict timeout. A success moves the cursor forward. A clear failure is retried with backoff, and a permanent rejection goes to quarantine. After a timeout, the worker first checks whether the file arrived, because the API cannot remove duplicates for us."

All numbers below come from the Assumptions list in `question.md`. They are practice values.

**Clarify:**

I would ask about the legacy API before I draw anything.

1. **Shape of the call:** Is it synchronous, or does it return a job ID to poll? I assume synchronous HTTPS with one file per call.
2. **Limits:** What are the request rate, body size and connection limits, and who else shares them? I assume 60 calls per second in all and 5 MB per call.
3. **Duplicates:** What happens when the same file is sent twice? I assume two copies are stored, because there is no idempotency key.
4. **Lookup:** Can I ask whether a named file exists? I assume yes. This answer changes the guarantee more than any other.
5. **Errors:** Which errors mean "never retry", and which mean "try later"?
6. **Loss and delay:** May we lose lines, and how fresh must the data be? I assume no loss after acceptance and a two-minute target.
7. **Merging:** May one file hold logs from several hosts? I assume yes.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Lines per second, average | 5,000 hosts x 200 | 1 million |
| Raw bytes, average | 1 million x 250 B | 250 MB/s |
| Compressed bytes, average | 250 / 5 | 50 MB/s |
| Compressed bytes, peak | 50 x 3 | 150 MB/s |
| Compressed bytes per day | 50 MB/s x 86,400 s | 4.32 TB |
| Kafka storage, 3 days, 3 copies | 4.32 x 3 x 3 | about 39 TB |

**Why batching decides the design:** The table compares ways to call an API that gives us 50 calls per second.

| Design | Calls per second | Fits in 50? |
|---|---|---|
| One call per line | 1,000,000 | No, it is 20,000 times too many |
| One call per host chunk, sent every 5 seconds | 5,000 / 5 = 1,000 | No, it is 20 times too many |
| One call per merged 4 MB file, average | 50 / 4 = 12.5 | Yes, at 25% of the budget |
| One call per merged 4 MB file, peak | 150 / 4 = 37.5 | Yes, at 75% of the budget |

**Partitions:** I choose 48 partitions with at most one running upload in each. At 0.5 seconds per call, they could make 48 / 0.5 = 96 calls per second. The rate limit of 50 is therefore the real ceiling. By Little's law, a peak of 37.5 calls per second keeps only about 19 calls open.

**Time to fill a file:** One partition receives 50 / 48 = 1.04 MB/s on average, so 4 MB takes about 4 seconds. A 30-second limit closes small files when traffic is low.

**Recovery after a one-hour outage:** The average backlog is 50 MB/s x 3,600 s = 180 GB. We can upload 50 x 4 = 200 MB/s, and new traffic uses 50 MB/s of that. The backlog clears in 180 GB / 150 MB/s = 20 minutes. If the whole period runs at peak, the backlog is 540 GB. Only 50 MB/s is spare, so recovery takes 3 hours.

**API:**

The gateway accepts chunks from agents.

```text
POST /v1/streams/{host_id}/{stream_id}/chunks
Headers: X-Seq: 1842   X-Checksum: sha256   Content-Encoding: gzip
Body:    one gzip member, at most 900 KB compressed
202 Accepted   Kafka has stored the chunk on enough replicas
429            the agent slows down and keeps the chunk on its disk
413            the agent splits the chunk
```

An adapter hides the legacy protocol from the worker. The worker sees four outcomes and never sees an old error format.

```text
upload(name, bytes, deadline) -> CONFIRMED(legacy_id)
                               | RETRY(after)       certainly not stored
                               | REJECTED(reason)   will never succeed
                               | UNKNOWN            may or may not be stored
find(name) -> list of legacy_id
```

**Data model:**

**Kafka topic `log-chunks`:** The key is `host_id`, so one host stays in one partition and keeps its order. The value holds the compressed chunk, and headers hold the stream, sequence number, checksum and line times. Retention is three days, with three replicas and `min.insync.replicas=2`.

**PostgreSQL tables for the workers:**

```sql
partition_cursor(
  partition_id  int primary key,
  next_offset   bigint,       -- first offset that is not yet settled
  owner_epoch   bigint,       -- goes up by one at every takeover
  stream_marks  jsonb         -- last settled sequence number per stream
)

upload_batch(
  partition_id  int,
  start_offset  bigint,
  end_offset    bigint,       -- inclusive
  file_name     text unique,  -- for example p07-000001234-000001313.log.gz
  checksum      text,
  state         text,         -- PREPARED, SENT, CONFIRMED, SPLIT, QUARANTINED
  attempt       int,
  sent_at       timestamptz,
  legacy_id     text,
  primary key (partition_id, start_offset, end_offset)
)
```

The database cursor is the source of truth. After a restart, the worker seeks Kafka to `next_offset`. The normal Kafka offset commit is kept only so that standard lag tools work.

**Load on this database:** A batch needs about three writes. The peak is therefore 37.5 x 3, or about 113 writes per second, which one primary with a standby can handle.

**Architecture:**

```text
 host (x 5,000)
 +---------------------------+
 | app -> log file -> agent  |  the agent keeps a disk spool and a checkpoint
 +-------------+-------------+
               | HTTPS, gzip chunk every 5 s
               v
        +--------------+     acks=all     +------------------+
        | ingest       | ---------------> | Kafka log-chunks |
        | gateway      |                  | 48 partitions    |
        +--------------+                  +--------+---------+
                                                   | poll, pause, resume
                                                   v
 +------------+   save intent,    +-------------------------------+
 | PostgreSQL | <---------------- | upload workers (8 pods)       |
 | cursor and |   move cursor     | poll thread -> batcher ->     |
 | batches    |                   | bounded upload pool           |
 +-----+------+                   +----+---------------------+----+
       |                               | token               | bad chunk
       |                               v                     v
       |                      +----------------+     +----------------+
       |                      | rate limiter,  |     | quarantine     |
       |                      | circuit breaker|     | (object store) |
       |                      +-------+--------+     +----------------+
       |                              v
       |                      +----------------+     +----------------+
       |                      | legacy adapter | --> | legacy API     |
       |                      +----------------+     +-------+--------+
       |                                                     |
       +------------------> reconciler <---------------------+
                     compares batches with stored files
```

**Path of one log line:**

1. The app writes the line to a local file. The agent reads it and builds a chunk every 5 seconds, or sooner if the chunk reaches 900 KB.
2. The agent sends the chunk and keeps its copy until the gateway replies 202.
3. The gateway checks the host's identity and quota, then writes the chunk to Kafka.
4. A worker joins chunks into one file. A gzip file may hold several members, so the worker joins the bytes without unpacking them.
5. The worker saves the batch, uploads it, and moves the cursor after confirmation.

**Agent disk:** One host makes 10 KB/s of compressed logs on average. A 2 GB spool lasts 2 GB / 10 KB/s, or about 55 hours. At peak it lasts about 18 hours.

**Deep dives:**

**1. How the worker calls the legacy API:** This is the question that the interviewer repeated, so I would answer it at once and in steps.

```python
# Poll thread. It never makes a legacy call.
while running:
    # Also drives rebalances and proves that the worker is making progress.
    for rec in consumer.poll(timeout_ms=200):
        buffers[rec.partition].add(rec)
    for p in owned_partitions:
        if buffers[p].ready(max_bytes=4 * MB, max_age_s=30) and not busy[p]:
            batch = buffers[p].take_batch()
            consumer.pause(p)
            busy[p] = pool.submit(upload_batch, p, batch, epoch[p])
        if busy[p] and busy[p].done():
            busy[p].result()        # an unexpected error is raised here and stops this worker
            busy[p] = None
            consumer.resume(p)

# Pool thread. It handles one batch for one partition at a time.
def upload_batch(p, batch, my_epoch):
    db.save_prepared(batch, my_epoch)              # fixed range and name
    failures = 0
    while True:
        breaker.wait_until_closed()
        limiter.take_token()
        db.mark_sent(batch, my_epoch)              # fails if the epoch is old
        result = legacy.upload(batch.name, batch.bytes, deadline_s=40)

        if result.kind == "UNKNOWN":
            sleep_until(batch.sent_at + 90)
            ids = find_with_retry(batch.name)      # takes a token per call, raises if it cannot tell
            result = CONFIRMED(ids[0]) if ids else RETRY(after=0)

        if result.kind == "CONFIRMED":
            db.confirm_and_advance(batch, result.legacy_id, my_epoch)
            return
        if result.kind == "REJECTED":
            isolate_bad_chunk(batch, my_epoch)     # deep dive 4
            return
        failures += 1
        sleep(max(result.after, random_between(0, min(60, 2 ** failures))))
```

- **The poll thread stays free:** Kafka removes a consumer that does not poll within `max.poll.interval.ms`, which is five minutes by default. A slow legacy call on the poll thread could trigger a rebalance and a second upload. The separate pool prevents that.
- **Pause gives backpressure:** A paused partition fetches no more records, so worker memory stays bounded. The backlog stays in Kafka, where we planned for it.
- **Connections are reused:** Each pod holds a small pool of keep-alive connections. The connect timeout is 2 seconds, and the whole call has 40 seconds.
- **One database step finishes the batch:** `confirm_and_advance` marks the batch, moves the cursor and updates the stream marks in one transaction. It checks `owner_epoch` in the same transaction.

**2. Which errors to retry:** The adapter maps each legacy reply to one outcome.

| Legacy result | Outcome | Action |
|---|---|---|
| Success with an ID | CONFIRMED | Move the cursor. |
| Connection refused, or failure before any body bytes | RETRY | Back off with full jitter. |
| 429, or 503 that is documented as "not processed" | RETRY | Obey `Retry-After` and lower the call rate. |
| Timeout, reset during the call, or other 5xx | UNKNOWN | Wait, look up the name, then decide. |
| 400 or 413 | REJECTED | Split the batch to find the bad chunk. |
| 401 or 403 | Exception, because our setup is at fault | Refresh the credential, stop all uploads and page someone. Never quarantine good data. |

**3. The unknown outcome:** Suppose that the call times out. The file may be stored, missing or still in progress.

- **Fixed identity:** The batch was saved before the call, so a retry sends the same bytes under the same name. This holds even if another worker takes over.
- **Wait before the lookup:** A lookup that runs too early can miss a request that is still running. The send starts within 5 seconds of `sent_at`, and connecting takes at most 2 seconds. The API ends every request within 60 seconds of its first byte. Waiting 90 seconds therefore leaves about 23 seconds of margin.
- **Cost of the wait:** One partition gathers about 90 x 1.04 = 94 MB. It can upload 4 MB every 0.5 seconds, so it catches up in about 14 seconds. Other partitions keep going.
- **Crash after the upload:** The new owner finds a `SENT` row, raises the epoch, waits and looks up the name. It confirms the file if the lookup finds it.
- **Paused old worker:** An old worker fails its next epoch check in the database. It also cancels the send if more than 5 seconds have passed since `sent_at`.

**The honest guarantee:** This is at-least-once delivery with very few duplicates. A worker could freeze between its last check and the network send, then wake after a new owner has uploaded. The legacy API cannot check our epoch, so we cannot close that last gap from outside. The reconciler finds two files with one name, and readers keep only the ID in `upload_batch`. If the API offered an idempotency key, I would use the file name as the key.

**If the API has no lookup:** I would tell the interviewer that each timeout then forces a choice. A retry may create a duplicate, and no retry may lose data. For logs I would retry, and readers would drop repeated file names.

**4. Bad data must not block a partition:** One corrupt chunk would otherwise stop every host behind it.

- The gateway checks size and checksum early, so most bad chunks never reach Kafka.
- On a 400 or 413, the worker marks the batch `SPLIT` and saves two child batches with their own ranges and names. It repeats this until it finds the bad chunk.
- The bad chunk goes to an object store with its reason, and its batch becomes `QUARANTINED`. The cursor can then pass it. An operator can replay it later.
- A batch has at most a few hundred chunks, so one bad chunk needs about 8 levels of splitting.
- **Safety stop:** If more than 1% of batches are rejected, the workers stop. A broad rise suggests that the API contract changed, and splitting would only waste calls.

**5. Protecting the legacy API:**

- **Shared rate limit:** Workers take tokens from one shared bucket in Redis that refills at 50 per second. Lookups take tokens too, because they count against the same API limit. If Redis fails, each of the 8 pods falls back to 6 calls per second, which totals 48.
- **Adaptive speed:** Workers cut the rate by half after a 429 or a latency jump, then raise it slowly.
- **Circuit breaker:** After repeated failures, calls stop. One probe goes out every 30 seconds until the API recovers.
- **More pods do not help here:** Autoscaling on Kafka lag would add pods that wait for the same 50 tokens. I would keep the pool fixed and alert on lag.

**6. Duplicates before Kafka:** An agent resends a chunk when it misses the 202, so Kafka can hold the chunk twice. The agent sends one chunk at a time per stream, with a rising sequence number. The worker skips a chunk whose number is not above the stream's mark, and it also skips a repeat inside the same batch. The saved marks change only when a batch settles, so a rebuilt batch skips the same chunks. If a host loses its disk, its counter restarts at 1 and every new chunk would look old. A new agent install therefore creates a new `stream_id`.

**Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| Kafka between agents and the API | Agents call the API directly | Direct calls need 1,000 per second and pass every legacy outage to 5,000 hosts. |
| Chunks inside Kafka | Files in object storage with pointers in Kafka | Chunks average 50 KB, so Kafka handles them well. I would use pointers if messages grew beyond about 1 MB. |
| 4 MB files | Smaller files | Small files are fresher but use up the call budget. |
| One running upload per partition | Several uploads per partition | One upload keeps the cursor and order simple. The rate limit is already the ceiling. |
| A database for attempts | Kafka offsets only | Offsets alone cannot say whether an upload was attempted. The cost is one more system that must stay up. |
| Our own worker | A Kafka Connect sink | Connect gives offsets and task management. We would still write the lookup and splitting logic. |
| Kafka | SQS | SQS is easier to run. Kafka gives fixed offset ranges, which make a batch easy to rebuild. |

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Legacy API is down for hours | The breaker opens and Kafka holds data for up to three days. | Page before the oldest record is one day old. Extend retention if needed. |
| Legacy API is slow | Fewer calls finish. At 2 seconds per call, 48 partitions make 24 calls per second, which covers the average but not the peak. | Allow more running uploads per partition, if the API permits it. |
| Worker crashes | Another worker takes the partition, reads the saved batch and resolves it. | This is automatic. |
| PostgreSQL is down | Workers stop before the next call, because they cannot save intent. | Fail over to the standby. Kafka absorbs the gap. |
| Kafka is down | The gateway returns errors and agents keep chunks on disk. | The spool covers about 18 hours at peak. |
| Host dies | Lines that the agent had not sent are lost, usually about 5 seconds of data. | Ship audit logs by a synchronous path if this loss is not acceptable. |
| One host floods the system | Its partition falls behind and delays its neighbors. | The gateway enforces a quota for each host. |

**Metrics that I would alert on:**

- **Age of the oldest unconfirmed record:** This is the main signal, because it matches the two-minute promise.
- **Time until data expires:** This is retention minus the oldest record's age for each partition.
- **Legacy calls:** I would track rate, latency and each outcome. A rise in `UNKNOWN` is the first warning of duplicates.
- **Quarantine count and breaker state:** Any growth here needs a person.

**End-to-end check:** Every hour, the reconciler checks that settled offsets have no gaps and that each confirmed name exists once in the legacy store. It also compares the last sequence number from each agent with the stream marks. A small test stream writes known lines and measures the full delay.

**Tests before launch:** I would build a fake legacy API that can stall, store a file and then drop the reply, or return 429. I would kill a worker at each step and check for loss and duplicates. A contract test against the real API must confirm the size limit, the lookup and gzip files with several members.

**Follow-ups:**

The first question was reported. The others are practice questions that I added.

1. **How does the worker call the legacy API? (reported):** Give the short spoken answer at the top, then walk through one timeout. Ask, "Is your concern the threading, the retries or the duplicates?" That question helps when the interviewer repeats the same point.
2. **What if the API returns a job ID and finishes later?** Save the job ID in `upload_batch` and add a `SUBMITTED` state. A separate poller checks the jobs. The cursor waits for the final result and not for the first reply.
3. **What if the API allows only one call at a time?** One worker holds a lease and uploads alone. At 0.5 seconds per 4 MB file, it moves 8 MB/s. That is below our 50 MB/s, so the requirement fails unless we store far less data or replace the API.
4. **What if some logs are urgent?** Use a second topic with its own small token share and a shorter time limit. Errors then never wait behind debug lines.
5. **What if traffic grows by a factor of ten?** The average becomes 500 MB/s, or 125 calls per second. That exceeds the limit of 50. The choices are a higher limit, stronger compression, sampling of debug lines or a new store.
6. **How would you retire the legacy API?** Add a second consumer group that writes the same topic to object storage. Compare both stores, move readers, then turn off the legacy path. The agents do not change.
7. **How do you add partitions?** A new count moves hosts to other partitions, which breaks the stream marks. I would create a new topic, move the gateway to it, and finish the old topic before the new one is read.
8. **How do you protect secrets in logs?** The agent redacts known patterns before sending. Traffic and storage are encrypted, and only the adapter can read the legacy credential.

**What a strong answer shows at each level:**

The report did not state a level, so this table is my coaching view.

| Level | What the interviewer should see |
|---|---|
| L4 | The candidate places a buffer before the slow API, batches the logs, retries with backoff and commits only after success. |
| L5 | The candidate asks for the API's limits first and shows that one call per chunk cannot work. The candidate keeps slow calls off the poll thread and handles a timeout as an unknown outcome. |
| L6 | The candidate states where the guarantee ends and what the API would need to improve it. The answer covers recovery time, bad data, contract changes and a plan to retire the API. |

**Common mistakes:**

- The candidate says "Kafka gives exactly once". Kafka transactions cover reads and writes inside Kafka, and they do not cover an outside HTTP call.
- The candidate commits the offset before the upload, so a crash loses data.
- The candidate retries at once after a timeout and creates duplicates.
- The candidate asks to postpone the interviewer's repeated question. Answer it first, then return to the diagram.

**Time plan:** The technical part may leave only about 40 minutes. I would spend 5 minutes on the API's behavior, 4 on scale, 6 on the main path, 15 on the worker, 5 on failures and 5 on follow-ups. A system design question can arrive even when the recruiter promises coding, so prepare for both.
