# f084: Bulk data load from S3 to a database, design answer

**Short version:** Freeze the list of files, split it into chunks, and let stateless workers stream each chunk into a hidden staging table on every shard. Each database transaction writes the rows and a ledger entry together, so a retry can never add the rows twice. When every ledger entry is present and the counts match, one small catalog transaction makes the whole load visible.

**Time plan for 40 minutes of design:** Spend 5 minutes on questions, 4 on scale, 4 on the API and tables, 9 on the diagram, 14 on exactly-once loading and throughput, and 4 on failures.

The source gives only a title and keywords. Every number below is an assumption from `question.md`, and each throughput figure needs a benchmark before anyone relies on it.

## **Clarify:**

Ask these questions first, because each answer changes the design.

| Question | Assumed answer | What changes otherwise |
|---|---|---|
| Is this one large load or a constant flow of files? | One large job, repeated on request | A constant flow needs file events and small commits |
| What are the format, file count and file sizes? | 10,000 gzip CSV files of 100 MB | Parquet splits easily, and one huge gzip file does not |
| What is the target database? | PostgreSQL with 16 shards | A warehouse can commit files directly, with no row inserts |
| Does the target serve live traffic? | Yes | An idle target can run at full speed |
| Are these new rows or updates? | New rows | Updates need a merge step and a version column |
| May readers see a partial load? | No | If they may, the staging step can go |
| What should happen to bad rows? | Reject them up to a limit set by the caller | A strict load stops at the first bad row |
| What is the deadline? | 6 hours | It sets the number of shards and workers |

**Functional requirements:** Start a load, load each row once, report progress and rejects, and support cancel and retry.

**Non-functional requirements:**

- The load finishes within 6 hours, and it can resume after any single failure.
- Every source row is either in the table once or in the reject file once.
- The p99 latency of live queries rises by no more than 20% during a load.
- Data stays encrypted, and workers can read only the bucket paths they were given.

**Out of scope:** Joins across files, schema design for the target, and streaming from sources other than S3.

## **Scale:**

**Input:**

```text
compressed input   10,000 files x 100 MB          = 1 TB
raw text           1 TB x 4 (assumed gzip ratio)  = 4 TB
rows               4 TB / 500 bytes               = 8 billion rows
one file           400 MB raw                     = 800,000 rows
```

**Required rate:** A 6 hour deadline is 21,600 seconds, so the floor is 4 TB / 21,600 s = 185 MB/s of raw text. I want the copy step to finish in under 3 hours. That leaves time for indexes, checks and one retry, and it needs 4 TB / 10,800 s = 370 MB/s.

**Database side:** Assume one shard takes 40 MB/s of `COPY` traffic, split over 4 streams of 10 MB/s, while it still serves reads.

```text
one database node    4 TB / 40 MB/s         = 100,000 s = 27.8 hours, too slow
shards needed        370 / 40               = 9.3, so at least 10
with 16 shards       16 x 40 MB/s           = 640 MB/s
copy time            4 TB / 640 MB/s        = 6,250 s = 1.7 hours
rows per shard       8 billion / 16         = 500 million
```

**Worker side:** Assume one core unzips, parses and checks 50 MB/s of raw text.

```text
cores needed         640 / 50               = 12.8, so 13 cores
provisioned          4 workers x 8 cores    = 32 cores, up to 1,600 MB/s
after losing two     2 workers x 8 x 50     = 800 MB/s of parsing, still above 640
S3 read rate         640 / 4                = 160 MB/s compressed = 1.3 Gbit/s
chunks in flight     4 workers x 16         = 64
memory in flight     64 chunks x 400 MB     = 25.6 GB, or 6.4 GB per worker
```

**Copy concurrency:** A chunk waits on the database far longer than it uses a core, so a worker holds more chunks than it has cores. Each chunk copies to 4 shards at once.

```text
one chunk            8 s parse + 16 parts x 2.5 s / 4 streams   = 18 s
two workers left     32 chunks x 400 MB / 18 s                  = 711 MB/s, above 640
one stream per chunk 32 chunks x 400 MB / (8 s + 40 s)          = 267 MB/s, far too slow
```

With all four workers, the limit of 4 streams per shard holds the total at 640 MB/s.

**Full timeline:**

```text
copy                                                        104 min
3 indexes, 500 M rows per shard at 1 M rows/s, one by one    25 min
check scan, 375 GB per shard at 500 MB/s                     13 min
total                                                       142 min = 2.4 hours
```

The 375 GB figure is 4 TB x 1.5 for row overhead and indexes, divided by 16 shards. Two full runs take 4.8 hours, so even a complete restart meets the deadline.

**Conclusion:** The database is the bottleneck. S3 and the workers are not. More workers would only add pressure on the shards, so the design effort goes into the write path. The control data is tiny, with 10,000 file tasks and 160,000 ledger rows (10,000 files x 16 shards).

## **API:**

```text
POST /v1/loads
  Idempotency-Key: orders-2026-10-01
  {
    "manifest":   "s3://example-bucket/orders/manifest.json",
    "table":      "orders",
    "mode":       "APPEND",              // APPEND, REPLACE or UPSERT
    "format":     {"type": "csv", "compression": "gzip", "header": true},
    "columns":    ["order_id", "customer_id", "amount", "created_at"],
    "max_bad_rows": 1000,
    "dry_run":    false
  }
  -> 202 {"load_id": "ld_81", "state": "CREATED"}

GET  /v1/loads/ld_81
  -> {"state": "LOADING", "chunks_done": 6120, "chunks_total": 10000,
      "rows_loaded": 4895100000, "rows_rejected": 14, "eta_seconds": 4700}

GET  /v1/loads/ld_81/rejects   -> signed links to the reject files
POST /v1/loads/ld_81/cancel    -> 202
POST /v1/loads/ld_81/retry     -> 202, runs only the chunks that are missing
```

- The API is asynchronous because a load runs for hours. The `eta_seconds` value covers the remaining copy (about 2,425 seconds) plus indexes and checks (about 2,280 seconds).
- The idempotency key makes a repeated request return the first `load_id`. The same key with a different body returns 409.
- `dry_run` parses the first rows of a few files. It finds a wrong delimiter or column in seconds, before the job moves 4 TB.

## **Data model:**

The control database is one small PostgreSQL instance with a standby. It also holds the catalog that the query gateway reads.

```sql
-- control database
CREATE TABLE loads (
  load_id text PRIMARY KEY, idempotency_key text UNIQUE, request_hash text,
  table_name text, mode text, state text, shard_map_version int,
  parser_version text, max_bad_rows bigint, created_at timestamptz);

CREATE TABLE load_files (
  load_id text, file_no int, s3_key text, s3_version_id text, etag text,
  size_bytes bigint, PRIMARY KEY (load_id, file_no));

CREATE TABLE chunks (
  load_id text, file_no int, chunk_no int, state text,
  lease_owner text, lease_until timestamptz, attempts int,
  rows_read bigint, rows_rejected bigint,
  PRIMARY KEY (load_id, file_no, chunk_no));

CREATE TABLE table_versions (           -- the catalog
  table_name text, version bigint, visible_loads text[],
  PRIMARY KEY (table_name, version));

-- on every shard
CREATE TABLE load_state (load_id text PRIMARY KEY, state text);   -- OPEN, SEALED, CANCELLED

CREATE TABLE load_ledger (
  load_id text, file_no int, chunk_no int, row_count bigint, row_hash_sum numeric,
  PRIMARY KEY (load_id, file_no, chunk_no));

-- one hidden staging table per load, for example orders_ld_81
-- it has the target columns plus _file_no and _row_no
```

**Chunk:** A chunk is the unit of work and retry. A normal file is one chunk. A very large file becomes many chunks.

**Pinned inputs:** The job stores the S3 version id (or the ETag), the shard map version and the parser version. The rows that a chunk sends to a shard are then a fixed function of these values. A retry on another worker produces the same rows, and the ledger depends on that.

**Shard key:** `hash(order_id)` spreads the rows evenly. The shard map must not change while a load is open, so shard splits wait or the load is cancelled.

## **Architecture:**

```text
 caller
   |  POST /loads
   v
+-----------+      +--------------------------+
| Load API  |----->| Control database         |<------------------+
+-----------+      | loads, chunks, catalog   |                   |
                   +--------------------------+                   |
                      ^ claim, lease   ^ state, publish           |
                      |                |                          |
+---------+   GET  +--+-----------+  +-+-------------+     +------+--------+
|   S3    |------->| Workers (4)  |  | Coordinator   |     | Query gateway |
| files,  |        | unzip, parse |  | list, seal,   |     | reads one     |
| rejects |<-------| check, split |  | verify,       |     | table version |
+---------+ reject +--+-----------+  | publish       |     | per query     |
             files    |              +-+-------------+     +------+--------+
                      | COPY, 4 streams| seal, index, count       | reads
                      v per shard      v                          v
            +------------+   +------------+         +------------+
            |  Shard 1   |   |  Shard 2   |   ...   |  Shard 16  |
            | staging +  |   | staging +  |         | staging +  |
            | ledger     |   | ledger     |         | ledger     |
            +------------+   +------------+         +------------+
               replica          replica                replica
```

**Life of a load:**

1. **Create:** The API stores the request and returns a `load_id`.
2. **Freeze:** The coordinator reads the manifest, checks each file with a `HEAD` request, and stores the key, size and version. It then creates the chunks.
3. **Prepare:** It creates an empty staging table without secondary indexes on every shard, and it opens `load_state`.
4. **Load:** Workers claim chunks, parse them, split the rows by shard and copy them in.
5. **Seal:** The coordinator changes `load_state` to `SEALED` on every shard. Late workers can no longer write.
6. **Verify:** It builds the indexes, compares the counts and hash sums, and checks the reject limit.
7. **Publish:** One transaction in the control database adds the load to the visible set and sets the job state to `PUBLISHED`.

A manifest is safer than a prefix listing. S3 listings are strongly consistent, but a listing cannot tell whether the producer has finished its uploads. If there is no manifest, ask the producer for a final marker file.

The chunk table also acts as the queue. Workers claim rows with `FOR UPDATE SKIP LOCKED`. There are only 10,000 tasks, and each one takes seconds, so a separate message broker would add a system without solving a problem.

## **Deep dives:**

### 1. One effect per row, even after a crash

The dangerous moment comes after the database commit and before the worker reports success. The coordinator cannot tell this case from a crash before the commit, so it must retry. The retry has to be harmless.

The fix is to write the rows and the proof of the write in the same shard transaction.

```python
def load_chunk(load, chunk):
    # Same pinned input, so every attempt builds the same parts.
    body = s3.get(chunk.key, version_id=chunk.version_id)
    parts, rejects = parse_and_split(body, load.shard_map, load.parser_version)
    s3.put(f"rejects/{load.id}/{chunk.file_no}/{chunk.no}.json", rejects)

    def copy_one(item):
        shard, part = item
        with stream_slots[shard]:           # at most 4 streams per shard, all workers
            copy_part(shard, load, chunk, part)

    # Includes empty parts. It waits for all parts and raises the first error.
    run_parallel(copy_one, shuffled(parts.items()), limit=4)

    control.mark_done(chunk, rows_read=chunk_rows(parts, rejects),
                      rows_rejected=len(rejects))

def copy_part(shard, load, chunk, part):
    with shard.transaction() as tx:         # any error rolls back everything
        state = tx.one("SELECT state FROM load_state "
                       "WHERE load_id = %s FOR SHARE", load.id)
        if state != "OPEN":
            raise LoadClosed(load.id)

        claimed = tx.execute(
            "INSERT INTO load_ledger VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT DO NOTHING",
            load.id, chunk.file_no, chunk.no, part.row_count, part.hash_sum)
        if claimed == 0:
            return                          # an earlier attempt committed this part

        tx.copy_from(load.staging_table, part.rows)
```

- **Crash before the commit:** PostgreSQL rolls back the ledger row and the data together. The retry starts clean.
- **Crash after the commit:** The retry finds the ledger row and skips the part.
- **Two workers on the same chunk:** This happens when a lease expires but the first worker is only slow. The second insert waits on the unique key until the first transaction ends. It then skips the part or takes it over.
- **Late worker after a cancel or a seal:** The `FOR SHARE` lock and the state check stop it. The seal needs an exclusive lock on the same row, so it waits for open copies to finish.

The lease only prevents wasted work. The ledger gives correctness. A stuck transaction could block its replacement, so each session also has a statement timeout and an idle transaction timeout.

**Why not a 2-phase commit for each file?** Parts on different shards may commit at different times, because the staging table is hidden. A partial chunk is normal, and the retry fills in the missing parts.

### 2. Fast writes

- **Use `COPY`:** It sends many rows in one stream. Single inserts pay for a round trip and a statement on every row.
- **Build indexes later:** The staging table starts empty and has no secondary indexes. One bulk build costs less than billions of random index updates.
- **Size the transactions:** One part is 400 MB / 16 = 25 MB, which takes 2.5 seconds on a 10 MB/s stream. A failure wastes little work, and the commit cost is small beside the copy.
- **Split rows in the worker:** Each worker writes straight to the right shard, so no central router becomes a bottleneck.
- **Randomize the order:** Each worker visits the shards in a random order. Otherwise all of the workers would hit shard 1 first.
- **Keep the write-ahead log on:** An unlogged table is faster, but it is not replicated and it is emptied after a crash. I would use it only when the target has no replica yet and a full reload is acceptable.

### 3. Large files

| Format | Can it be split? | Method |
|---|---|---|
| Plain CSV | Yes, with care | Use byte ranges and align them to record ends. Quoted fields may contain newlines, so a plain search for a newline can be wrong. |
| Gzip CSV | No | One reader unzips the stream and cuts a chunk every 800,000 rows |
| Parquet | Yes | Read the footer, then make one chunk per row group or group of row groups |

A 50 GB gzip file holds about 200 GB of raw text. One core needs 200 GB / 50 MB/s = 4,000 seconds, or 67 minutes, so it still fits the deadline. Parsing and copying can run in parallel behind the single unzip step. After a crash, the reader must unzip from the start, but it skips every chunk that the ledger already holds.

The best fix is at the source. Ask the producer for files of 100 to 250 MB compressed.

### 4. Protect live queries

The number of streams per shard is a control that changes during the load. Each shard has its own limit, so one slow shard does not reduce the others.
All workers share this limit. A slot is a numbered advisory lock that a copy session takes on the shard itself, so a crashed worker gives its slot back when its connection closes.

```text
every 10 seconds, for each shard:
  if live p99 is above 1.2 x baseline, or replica lag is above 30 s:
      streams = max(1, streams / 2)
  else if healthy for 1 minute:
      streams = min(4, streams + 1)
```

When a shard slows down, its copy queue fills. Workers then stop reading from S3, because the memory for parsed rows has a fixed limit. S3 holds the backlog at no extra cost.

Index builds and check scans also use disk and memory. They run on a few shards at a time when the shards are busy. If live traffic is very sensitive, the load can run at night, or it can build new nodes that join the cluster afterwards.

### 5. All-or-nothing visibility over 16 shards

A commit on one shard says nothing about the other 15. The catalog solves this with one row.

- The table is a list of load partitions, and `table_versions` says which partitions are visible.
- The gateway picks one version when a query starts. It sends the same list of visible loads to every shard.
- Publishing inserts version N + 1 in one transaction, after a check that the job is verified.
- A query on version N never sees the new rows. A query on version N + 1 sees all of them.
- Old staging tables are dropped only after the last query on an older version ends.

**Undo:** Publish a version without the bad load. This takes one small transaction instead of a delete of 8 billion rows.

**Cost:** Every load adds a partition, and too many partitions slow the queries. A background job merges small ones and publishes the merged set as a new version. PostgreSQL also cannot enforce one unique key over separate load tables. The verify step must therefore look for keys that already exist in visible data.

**Simpler choice:** If readers can accept a few seconds of mixed state, attach the partition on each shard in turn and skip the catalog. Offer this first if the interviewer does not ask for atomic visibility.

### 6. Bad rows and proof of completeness

Three kinds of errors need different handling:

| Error | Example | Action |
|---|---|---|
| Row error | Text in a number column | Write it to the reject file with the file, line and reason |
| File error | Corrupt gzip, wrong header | Fail the chunk at once, because a retry cannot help |
| Temporary error | Timeout, S3 `503`, lost connection | Retry with exponential backoff and jitter |

The job stops early when rejects pass the limit. The reject file has a fixed name per chunk, so a retry overwrites it with the same content.

The coordinator publishes only when all of these checks pass:

1. Every chunk has a ledger row on all 16 shards. Empty parts also have one.
2. For the whole load, `rows_read = sum(ledger.row_count) + rows_rejected`.
3. The row count of each staging table equals the sum in its ledger.
4. The sum of row hashes in each staging table equals the sum that the workers computed. Both sides hash the typed values in one fixed text form. A sum works in any order. XOR is a poor choice, because two copies of the same row cancel out.
5. If the manifest carries row counts, they match too.

The coordinator reads the ledgers on the shards for check 1. It does not trust the `chunks` table alone, because that table only records what workers claimed.

### 7. Upsert mode

The staging step stays the same. A merge replaces the publish step. In this mode the target must be one table on each shard with a unique index on `order_id`, so it does not use the load partitions from deep dive 5.

```sql
INSERT INTO orders (order_id, customer_id, amount, created_at, source_version)
SELECT DISTINCT ON (order_id)
       order_id, customer_id, amount, created_at, source_version
FROM   orders_ld_81
WHERE  order_id >= :lo AND order_id < :hi
ORDER  BY order_id, source_version DESC, _file_no DESC, _row_no DESC
ON CONFLICT (order_id) DO UPDATE
SET    customer_id = EXCLUDED.customer_id, amount = EXCLUDED.amount,
       created_at = EXCLUDED.created_at, source_version = EXCLUDED.source_version
WHERE  orders.source_version < EXCLUDED.source_version;
```

- `DISTINCT ON` keeps one row per key. PostgreSQL raises an error if one statement updates the same row twice.
- The version check stops an old file from replacing newer data, and it makes a repeated batch harmless.
- The merge runs in key ranges, so each lock is short. Readers can see a half-finished merge, and I would say so openly. Atomic upserts need a full rebuild and swap, or a database that supports them.

### 8. If the target is a warehouse

This variant is close to the interviewer's own product. A columnar warehouse stores immutable files and a metadata layer, so the design gets simpler.

1. Workers turn each CSV chunk into compressed columnar files with minimum and maximum values per column. They write these files to object storage.
2. A crash leaves files that no metadata points to. They are invisible, and a cleaner deletes them later.
3. One metadata transaction adds all of the new files to the table. That gives atomic visibility without a gateway.
4. The table keeps a list of source files that it has loaded, so a second run of the same command skips them.

Snowflake's `COPY INTO` command follows this pattern from the user's point of view. Its public guidance suggests files of about 100 to 250 MB compressed, because each file is loaded by one thread. The load history that prevents repeated files is kept for a limited time (64 days for `COPY INTO`, as I recall). These details come from general knowledge, so check the current documentation before you quote them.

## **Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Movement | Workers stream from S3 to the shards | The database pulls from S3 itself | One managed database with an S3 import feature and a small load |
| Engine | A small custom worker service | Spark | The load needs joins or heavy transforms, or a cluster already exists |
| Queue | Table with `SKIP LOCKED` | SQS or Kafka | There are millions of tasks, or many teams consume the events |
| Duplicates | Ledger in the same transaction | Unique key on business columns | Every row has a trusted unique id and the index cost is fine |
| Visibility | Staging and catalog version | Write into the live table | Readers accept partial data and want it sooner |
| Indexes | Build after the copy | Keep them during the copy | The load is small beside the existing table |
| Chunk size | About 400 MB raw | Smaller chunks | Workers fail often, or the nodes have little memory |
| Bad rows | Limit set by the caller | Stop at the first error | Finance or audit data, where any loss is unacceptable |

**What I would build first:** For less than about 500 GB of raw text and one database node, I would use one worker machine, one staging table and the same ledger. At 40 MB/s, 500 GB takes about 3.5 hours. The ledger idea stays the same as the system grows.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Worker dies | Its leases expire | Another worker retries, and the ledger skips finished parts |
| Coordinator dies | No new state changes | A standby takes a lock in the control database and resumes from the stored state |
| Control database is down | No new claims and no publish | Workers finish their current chunk, then wait. The gateway keeps using its last known version. |
| Shard primary fails | Copies to that shard fail | The synchronous replica takes over with all committed ledger rows, and the other shards continue |
| Source file changes | The version or ETag does not match | The chunk fails with a clear error, and the job does not mix two versions |
| S3 returns `503` | Reads slow down | Back off with jitter and lower the number of parallel reads |
| Skewed shard key | One shard finishes much later | Alert on the ratio of the largest part to the average part. Change the key before the next load. |
| Disk fills on a shard | Copies fail, and live writes may fail too | Check for 2 times the expected space before the start, and pause at 80% full |
| Chunk fails every time | The job cannot finish | Stop after 5 attempts, keep the job resumable, and show the exact error |
| Load is wrong but published | Users see bad data | Publish a version without it |

**Metrics to watch:**

- **Progress:** chunks done, raw MB/s per shard and estimated finish time against the deadline
- **Bottleneck:** share of worker time spent on reading, parsing and waiting for a copy slot
- **Database health:** live p99, replica lag, disk use and write-ahead log volume
- **Quality:** reject rate per file, count differences and retry rate

**Alerts:** Page someone when the estimated finish time passes the deadline, when live p99 stays above its limit for 5 minutes, or when a count check fails. A count failure always blocks the publish step.

**Security:** Workers use a short-lived role that can read only the listed prefix. Traffic to S3 uses a private endpoint. Files and tables are encrypted. Reject files can hold personal data, so they get the same access rules as the source and expire after 30 days. Logs hold line numbers and reasons, never row content.

**Tests:** Kill a worker at each step of `copy_part`, and check that the final counts do not change. Run two workers on the same chunk at once. Send files with quoted newlines, empty files, wrong headers and truncated gzip data. Benchmark one shard before promising a finish time.

## **Follow-ups:**

1. **Crash after commit:** The ledger row was committed with the data, so the retry skips that part. See deep dive 1.
2. **One 50 GB gzip file:** One reader unzips it, and the parse and copy steps run in parallel. It takes about 67 minutes. See deep dive 3.
3. **Live queries:** Each shard has its own stream limit, which drops when p99 or replica lag rises. See deep dive 4.
4. **All-or-nothing view:** Readers use one catalog version per query, and the publish step adds one version. See deep dive 5.
5. **Source file changes:** Reads ask for the pinned version id. Without bucket versioning, the worker sends `If-Match` with the stored ETag, and S3 refuses a changed object.
6. **Bad rows:** Row errors go to a reject file up to a limit, and file errors fail at once. See deep dive 6.
7. **Proof of arrival:** Compare the ledgers, row counts and hash sums before the publish step. See deep dive 6.
8. **Slow load:** Look at where the workers wait. If they wait for copy slots, the database is the limit, so check disk, log volume and leftover indexes. If the cores are busy, add workers. If they wait for S3, add parallel range reads. If one shard is late, look for skew.
9. **Spark, Kafka or a managed service:** Spark fits heavy transforms, but its tasks can also run twice, so the ledger is still needed. Kafka fits a constant flow of events, and here it would only copy 4 TB one more time. A managed service is the right first choice if it meets the deadline and the guarantee.
10. **Undo:** Publish a new version without the load, then drop its tables later. For upserts, keep the old values of changed rows, or restore from a snapshot.
11. **Many customers:** Give each customer a limit on open chunks and streams, and choose the next chunk in turn between customers. Separate worker pools cost more, but they isolate better.
12. **Continuous arrival:** S3 sends an event for each new file to SQS. These events can arrive twice or out of order, so a table keyed by path and version removes repeats. A periodic listing finds any missed file. Small loads are published every minute, and a background merge keeps the partition count low.
13. **Schema change:** Reject a file with a missing required column. Ignore a new column with a warning, or add it as nullable through a separate reviewed change.

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are our own view.

- **Mid level:** The candidate asks about size, format and target. They split the work by file, use batch copy and staging tables, and retry failed files. They notice that a retry can create duplicates and offer a working fix.
- **Senior:** The candidate uses arithmetic to show that the database is the bottleneck. They put the ledger in the same transaction as the rows, and they explain the crash after commit without a hint. They also cover backpressure, large gzip files, skew and count checks.
- **Staff:** The candidate questions the need for a custom system. They separate correctness (ledger) from efficiency (leases), and they design atomic visibility and undo. They compare a row store with a warehouse commit, and they plan for fairness, cost and a staged rollout.

**Common mistakes:** Weak answers draw S3, a queue and a database, and then stop. Some say "exactly once" but give no transaction that provides it. Others add workers when the database is the limit, or load through single inserts with every index in place. Many forget to ask whether readers may see a partial load.
