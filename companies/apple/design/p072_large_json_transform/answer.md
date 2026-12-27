# p072 answer: Transform a 300 GB JSON array on one small machine

**Short version:** One thread reads the file as bytes and finds the commas that separate top-level elements. It cuts the file into shards of about 64 MiB, and every shard holds whole elements only. Six worker processes parse and transform the shards in parallel, and each shard becomes one output file. A small SQLite database records which shards are committed, so a restart repeats only unfinished work. A thin service accepts the job by file path, returns a job id and reports progress.

**Time plan:** One report gave this design about 20 minutes. Spend 3 on questions, 2 on arithmetic, 8 on the shard pipeline, 4 on the job and its API, and 3 on monitoring.

**Clarify:**

Ask these questions first, because each answer changes the design.

1. **Is the transform per element?** I assume yes. A sort, group-by or join needs temporary disk space, and I cover that under follow-ups.
2. **How large is one element?** I assume 1 KB on average and a configured limit of 256 MiB. One giant element would break any design that parses whole elements.
3. **What must the output look like?** I propose compressed files with one JSON record per line. The next job can then split them easily.
4. **What disk do we have, and how much is free?** The disk may set the run time.
5. **What should one bad element do?** I propose to set it aside, count it and fail the job above a limit.
6. **Is this a one-time task or a service?** The prompt asks for a job and an interface, so I build a small service with one runner.

**Scale:**

All rates below are planning numbers. I would measure them on a 5 GB sample before promising a time.

| Quantity | Arithmetic | Result |
|---|---|---|
| File against RAM | 300 x 10^9 / 2^30 = 279 GiB, then 279 / 16 | 17.5 times RAM |
| Elements | 300 GB / 1 KB | about 300 million |
| Shards | 300 x 10^9 / (64 x 2^20) | about 4,470 |
| Read time at 2 GB/s | 300 / 2 | 150 s |
| Boundary scan, one core at 1 GB/s | 300 / 1 | 300 s |
| Parse and transform at 100 MB/s per core | 300,000 / 100 | 3,000 core-seconds |
| Compression at 300 MB/s per core | 300,000 / 300 | 1,000 core-seconds |
| Six workers | (3,000 + 1,000) / 6 | 667 s, about 11 minutes |
| Output at an assumed 5:1 compression | 300 / 5 | 60 GB |

The stages overlap, so the slowest stage sets the run time. The workers are the slowest stage here, and the job takes about 11 minutes. The one-core scan needs only 300 s, so it does not hold the workers back.

The disk becomes the limit on slower hardware. A 125 MB/s cloud volume needs 300,000 / 125 = 2,400 s, which is 40 minutes for the read alone. More cores do not help in that case.

**Core plan:** One core scans, six cores transform, and one core is left for the service, the committer and the operating system.

**Memory plan:**

| Use | Size |
|---|---|
| Input for 12 shards in flight (6 running, 6 waiting), 12 x 64 MiB | 768 MiB |
| Output buffers, 6 x 16 MiB | 96 MiB |
| One element at the limit, decoded at an assumed 8 times its size | 2 GiB |
| Language runtimes, service and SQLite | about 1 GiB |
| **Total** | **about 4 GiB** |

I set a hard memory limit of 10 GiB on the runner. The rest stays free for the operating system and the page cache. Memory use depends on the number of shards in flight. It does not depend on the file size.

**API:**

The client sends a path or object URI. It never uploads 300 GB in the request body.

```
POST /v1/jobs
Idempotency-Key: 7f3c...
{
  "input":     {"uri": "file:///data/in/events.json", "format": "json_array"},
  "transform": {"name": "flatten_user", "version": "3", "params": {}},
  "output":    {"uri": "file:///data/out/events/", "format": "ndjson",
                "compression": "zstd"},
  "options":   {"max_element_bytes": 268435456, "max_error_rate": 0.0001}
}
-> 202 Accepted  {"job_id": "j_812", "state": "QUEUED"}

GET  /v1/jobs/{id}             state, bytes and elements committed, errors, ETA
GET  /v1/jobs?state=RUNNING    list with a page cursor
GET  /v1/jobs/{id}/errors      page of rejected elements (offset, index, reason)
POST /v1/jobs/{id}/cancel      stop after the running shards, keep the checkpoint
POST /v1/jobs/{id}/resume      continue a FAILED or CANCELLED job
```

- **Submission:** The call returns 202 at once, because the work takes minutes. A command such as `jsonjob submit --input ... --transform flatten_user@3 --wait` wraps the same API.
- **Idempotency:** A repeated key with the same body returns the first job. The same key with a different body returns 409.
- **Checks at submission:** The service checks access, that the path is under an allowed root, that the first byte after any whitespace is `[`, and that enough disk is free. A bad request fails in seconds.
- **Preview:** An optional `dry_run` transforms the first 1,000 elements and returns samples. This catches a wrong transform before a long run.
- **Transform contract:** A transform is `apply(element, params) -> iterable of records`. It must be deterministic, and it must have no outside side effects. A retry then gives the same result.

**Data model:**

SQLite in write-ahead mode is enough. Only the API process and the runner write to it, the writes are small, and SQLite runs them one at a time. A job adds about 4,470 shard rows.

| Table | Main columns |
|---|---|
| `jobs` | `job_id`, `idempotency_key` (unique), `request_hash`, `state`, `transform_version`, `input_size`, `input_mtime`, `created_at`, `error` |
| `shards` | `job_id`, `shard_no` (primary key together), `start_byte`, `end_byte`, `first_index`, `elements_in`, `records_out`, `filtered`, `rejected`, `input_hash`, `output_hash`, `state`, `attempts` |

The job states are QUEUED, VALIDATING, RUNNING, FINALIZING, and then SUCCEEDED, FAILED or CANCELLED. Shard states are PLANNED and COMMITTED.

The output folder has this layout:

```
/data/out/events/
  part-00000.ndjson.zst ... part-04469.ndjson.zst
  rejected/part-00017.ndjson        offset, index, reason
  manifest.json                     written last: ordered files, counts, hashes
```

Readers must open `manifest.json` first. A folder with no manifest is unfinished.

**Architecture:**

```
 client / CLI
     | POST /v1/jobs (path, transform, version)
     v
 +-------------+        +----------------------------+
 | API process | -----> | SQLite: jobs, shards       |
 +-------------+        +----------------------------+
                          ^ claim job   ^ plan       ^ commit
                          |             |            |
 +------------------- runner process (10 GiB limit) ----------------+
 |                                                                   |
 | input --> scanner --(start, end, count)--> queue --> 6 workers     |
 | 300 GB    1 core      max 12 in flight               read range    |
 |                                                      parse 1 by 1  |
 |                                                      transform     |
 |                                                      compress      |
 +----------------------------------------------------------|--------+
                                                            v
                              part-N.tmp -> fsync -> rename -> fsync folder -> commit
                                                            |
                                             all committed: manifest
```

1. The runner claims the oldest queued job and records the file size and modified time.
2. The scanner reads 8 MiB blocks and tracks the JSON structure. It saves each shard range to SQLite and then puts it on the queue.
3. The queue is bounded. A full queue blocks the scanner, so slow workers cannot cause memory to grow.
4. A worker receives only two byte offsets and reads that range itself. The bytes were just scanned, so they usually come from the page cache.
5. The worker decodes one element, transforms it, writes the records to a compressed stream, and then drops the element.
6. The worker syncs the temporary file, renames it, syncs the output folder, and reports the counts and hashes to the runner. The runner then commits the shard row, so the workers never write to SQLite. Without the folder sync, a power cut could keep the commit and lose the renamed file.
7. The finalizer checks the counts and writes the manifest last.

Workers are processes if the code is in Python, because the interpreter lock would keep threads from parsing in parallel. Threads work in Rust, C++ or Java.

**Deep dives:**

**1. Finding safe split points:**

This is the central problem. A worker that jumps to byte 100 billion cannot tell whether it is inside a string, or how deeply it is nested. Searching for `},{` is wrong, because that text can appear in a string or in a nested array:

```json
[{"note":"a},{b"},{"items":[{"x":1},{"x":2}]}]
```

This array has two elements, but a search for `},{` finds three matches.

The scanner reads from the start and keeps three values. They are the nesting depth, whether it is inside a string, and whether the last byte was an escaping backslash. A comma at depth 1 and outside a string separates two elements. The scan works on raw bytes, because UTF-8 never uses the bytes for quotes, commas or brackets inside a longer character.

```python
def plan_shards(blocks, target):
    """Yield (start, end, elements) for runs of whole array elements."""
    depth = pos = start = count = 0
    in_str = esc = has_value = after_comma = closed = False
    for block in blocks:
        for b in block:
            if in_str:
                if esc:            esc = False
                elif b == 0x5C:    esc = True          # backslash
                elif b == 0x22:    in_str = False      # closing quote
            elif b in b" \t\r\n":
                pass
            elif closed:
                raise ValueError(f"data after the array at byte {pos}")
            elif depth == 0:
                if b != 0x5B:
                    raise ValueError("top-level value is not an array")
                depth, start = 1, pos + 1
            elif depth == 1 and b in b",]":
                if has_value:
                    count += 1
                elif b == 0x2C or after_comma:
                    raise ValueError(f"missing element at byte {pos}")
                closed = b == 0x5D
                if count and (closed or pos - start >= target):
                    yield start, pos, count
                    start, count = pos + 1, 0
                has_value, after_comma = False, b == 0x2C
            elif depth == 1 and b == 0x7D:
                raise ValueError(f"unmatched brace at byte {pos}")
            else:
                has_value = True
                if b == 0x22:      in_str = True
                elif b in b"[{":   depth += 1
                elif b in b"]}":   depth -= 1
            pos += 1
    if not closed:
        raise ValueError("file ends before the array closes")
```

This Python shows the logic, and it is far too slow for 300 GB. The real scanner would be compiled code that uses vector instructions (SIMD) to find quotes, backslashes and brackets. The production version also needs the element size limit. A worker wraps its shard in `[` and `]` and runs the same function with `target=0` to get one element at a time.

The scanner checks structure only. It does not notice `[1}` inside an element, or a word such as `nul`. The full parser in the worker catches those errors.

**2. Making the scan parallel:**

I would build this only if the disk is so fast that one scanning core is the bottleneck. Each core takes one block and computes two answers. One answer assumes that the block starts inside a string, and the other assumes that it does not. Each answer holds the ending string state and the change in depth.

The escape state needs no guess. The worker looks back from the block start and counts the backslashes just before it. An odd count means that the first byte is escaped.

A short pass in file order then picks the correct answer for each block and adds up the depths. Every block now knows its true starting state, so the cores can find the depth 1 commas in parallel. The blocks are still in memory, so the file is read only once.

**3. Restart after a crash:**

A shard boundary is a good checkpoint. The scanner state there is always the same: depth 1, outside a string, and expecting a value. The checkpoint therefore needs only a byte offset, an element index and a shard number.

- The scanner saves a shard range before it sends the shard to a worker.
- After a crash, every PLANNED shard goes back on the queue. The scanner continues from the end of the last planned shard.
- A crash between the rename and the commit causes one repeated shard. The file name depends only on the shard number, so the second run replaces the same file.
- At most 12 shards are repeated. That is 768 MiB of input, or about 0.27% of the file.
- The runner compares the file size and modified time on resume. It fails the job if they changed.

Each shard can run more than once, but readers see its output once, because they trust only the manifest.

**4. Bad data:**

- **One element fails to parse or transform:** The worker writes its offset, index and reason to the rejected file for that shard, and then continues. The job fails if the rate passes `max_error_rate`.
- **The structure is broken:** One missing quote flips the string state for all later bytes, so later boundaries cannot be trusted. The job fails and reports the byte offset of the last good element. I would not guess a new starting point by default, because a wrong guess loses data silently.
- **The file is cut short:** The scan ends before the closing bracket, and the job fails with a clear message.
- **An element passes the size limit:** The scanner can still find its end without holding it in memory. The element is rejected with its offset and length.
- **Several large elements arrive together:** A worker reserves the estimated decoded bytes from a shared budget before it parses. Large elements then run one at a time.
- **Large numbers:** Some parsers turn integers above 2^53 into floating point and lose digits. The parser must keep such integers exact.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Parsing | Boundary scan, then parallel parse | One streaming parser | One parser needs 3,000 s for the parse stage and leaves seven cores idle. It is still the best first version. |
| Memory | Bounded reads by offset | Map the file into memory | Mapping works, but the operating system then controls paging, and memory use is harder to limit and explain. |
| Work unit | 64 MiB | 1 GiB or 1 MiB | Larger shards repeat more work after a crash. Smaller shards add files and commits. |
| Output | Many files, one record per line | One JSON array | One array would give the same split problem to the next reader. |
| State | SQLite | Postgres or a queue service | One machine with two local processes does not need a network service. |
| Engine | Small custom runner | Spark on one node | Spark reads a multi-line JSON file as one unsplit unit, so it needs our split step first. |

An existing tool may be the right answer for a one-time task. I would first test a streaming command-line tool or an embedded database such as DuckDB on a sample, and check its memory use and speed. The custom runner makes sense when jobs repeat and need restart, error files and progress.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Worker crashes or runs out of memory | Retry the shard up to 3 times. After that, run it once more and log each element offset before parsing, so the last logged offset names the bad element. |
| Runner or machine restarts | The process manager restarts the runner, and the job resumes from the shard table. |
| Disk fills | Check free space before the job. Pause at 5% free, keep the checkpoint, and alert. |
| Wrong transform | The version is stored with the job. Fix it and run a new job into a new folder. |
| Input is replaced during the run | Compare size and modified time at the end, and do not publish the manifest. |

**What I would watch:**

- **Progress:** This is committed bytes divided by file size. It gives an honest ETA, because the total element count is unknown until the scan ends.
- **Throughput by stage:** I would chart MB/s for the scan, the transform and the writes. A full shard queue means that the workers are slow. An empty queue means that the scan or the disk is slow.
- **Resources:** I would chart memory for each process, CPU for each core, disk wait time and free disk space.
- **Data quality:** I would chart rejected elements by reason, output records per input element, and the largest element seen.
- **Job health:** I would chart queue wait time, run time, retries and the time since the last commit.

**Alerts:**

- Page someone when no shard has committed for 5 minutes, or when free disk falls under 5%.
- Notify the job owner when a job fails or when the rejected rate passes the limit.
- Open a ticket when memory stays above 80% of the runner limit.

**Proof of completeness:** The finalizer checks these rules before it writes the manifest.

1. The shard ranges are in order, and exactly one comma byte separates each range from the next.
2. The first range starts just after `[`, and the last range ends at `]`.
3. The sum of `elements_in` equals the number of elements that the scanner counted.
4. For a transform that returns at most one record, `elements_in = records_out + filtered + rejected`.

**Follow-ups:**

**How do you handle a sort, group-by or removal of duplicates?** A group-by with few keys keeps a partial total in each worker and merges the totals at the end. The partial totals must be saved with each shard, or a restart would lose them. A full sort uses an external merge sort. Workers write sorted runs of 1 GiB, which gives about 280 runs. One merge with an 8 MiB buffer per run needs about 2.2 GiB of RAM. The uncompressed runs need about 300 GB of extra disk. Duplicates can be removed by hashing keys into partitions that each fit in memory.

**What if the input is gzip?** A plain gzip stream cannot be read from the middle. One core must decompress it from the start, and at an assumed 300 MB/s of output this takes about 1,000 s. The scanner then passes bytes to workers through shared memory. A restart must decompress from the start again, unless the job saves decoder checkpoints or writes the shards to disk.

**What if the file is in object storage?** Workers read their shards with range requests, and the scanner still reads the whole file once. A shard is then fetched twice, unless the runner keeps the scanned bytes in a local cache. A 10 Gb/s link needs at least 240 s for one full read. The job stores the object version, so all reads see the same data.

**What if the output must be one JSON array?** Workers write each part as records joined by commas. The finalizer writes `[`, the non-empty parts in order with commas between them, and then `]`. It must skip empty parts, or the result has two commas in a row.

**What if one element is larger than memory?** The worker needs a parser that emits tokens, and the transform must work on tokens. This is a different contract, so I would offer it only if such data is real.

**What changes with ten machines or 100 files a day?** At 11 minutes each, 100 files need about 18 hours, so one machine is just enough and has little spare time. With more machines, the shard list becomes a shared work list. I would move the state to Postgres, put the data in object storage, and give each shard a lease with a fencing number. The best long-term fix is to ask the producer for files with one record per line, or for Parquet.

**How do you test it?** Compare the scanner with a normal JSON parser on random small arrays that contain quotes, backslashes and brackets inside strings. Cut the input into blocks at random places. Kill the runner at random moments and check that the final hashes match a run with no crash. Run a 20 GB file under the 10 GiB limit and confirm that memory stays flat.

**What a strong answer shows at each level:**

The report does not state a level. These rows are coaching guidance and not Apple's rubric.

| Level | Evidence |
|---|---|
| Junior | The candidate sees that the file does not fit in memory, uses a streaming parser, and writes output as it goes. |
| Mid-level | The candidate tracks strings, escapes and depth, runs workers in parallel with a bounded queue, and returns a job id from the API. |
| Senior | The candidate finds the bottleneck with arithmetic, sets a memory budget, designs the checkpoint and the atomic commit, and explains how to prove completeness. |
| Staff | The candidate also questions the file format, compares existing tools, limits what callers can run, and gives a clear path to many machines. |

**Common mistakes:**

- Splitting at newlines, or at `},{`.
- Claiming eight times the speed without checking the disk.
- Running the transform inside the HTTP request.
- Saying "exactly once" without explaining the rename, the commit and the manifest.
- Leaving no time for the service interface and the monitoring, which the prompt asks for by name.
