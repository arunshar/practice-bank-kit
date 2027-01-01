# s124: Sort a CSV file that is larger than memory by one column, design answer

**Core idea:** This is an external merge sort. Read as many rows as fit in the memory budget, **sort them in memory**, and write them to disk as one sorted run. Repeat until the input ends, and then merge all runs with a min-heap. For many machines, first cut the key space into ranges, so each machine sorts its own range and no global merge is needed.

**Say the in-memory sort early:** The candidate in the report explained chunking and the k-way merge, and needed a hint to sort each chunk first. The merge is correct only because every run is already sorted. State both phases in your first minute.

**Plan for 45 minutes:** This round also had a behavioral part, so confirm the time first. With 45 minutes, spend 5 on scope, 5 on scale, 5 on the API and data, 10 on the one-machine design, 15 on CSV details, failures and scale-out, and 5 on questions.

**Clarify:**

| Question to ask | Choice in this answer | Why it matters |
|---|---|---|
| How large are the file and the rows? | 1 TB and about 200 bytes per row | It sets the number of runs and merge passes. |
| Is this one machine or a cluster? | One machine first, then a cluster | One machine is simpler, and it is enough for 1 TB. |
| What is the type of the column? | The caller states it | As text, `10` comes before `9`. |
| Where do nulls go? | Last, unless the caller changes it | Every worker must agree on the order. |
| Must equal keys keep their input order? | Yes | A retry then produces the same file. |
| Can quoted fields contain newlines? | Yes | A worker cannot simply split the file at a newline. |
| What happens to a bad row? | The job fails, or uses a reject file with a limit | Silent data loss is the worst result. |
| Must the output be one file? | Yes | It affects the last step of the cluster version. |
| Is this a one-time job? | Yes | Repeated queries would favor a table or an index. |

**Scale:**

All sizes are decimal, and the hardware numbers are assumptions.

*One machine, 1 TB*

- **Rows:** 1 TB / 200 bytes = 5 billion rows.
- **Memory per row:** A row needs 200 bytes of text, a 24-byte record header with the key, and a 16-byte sort entry. The total is 240 bytes.
- **Rows per run:** 32 GB / 240 bytes = about 133 million rows, which is 26.7 GB of CSV text.
- **Number of runs:** 1,000 GB / 26.7 GB = 37.5, so there are 38 runs.
- **Size of runs:** Each stored row takes 224 bytes, so the runs take 1.12 TB without compression.
- **Merge memory:** Each run gets two 64 MB buffers, so one is read while the other is used. That is 38 x 128 MB = 4.9 GB, so one merge pass is enough.
- **Limit of one pass:** 32 GB / 128 MB = 250 runs, or about 6.7 TB of input. A larger file needs a second pass or a cluster.
- **Disk traffic:** The job reads 1 TB, writes 1.12 TB, reads 1.12 TB and writes 1 TB. That is 4.24 TB.
- **Time:** At 2 GB/s in total, the disk needs 2,120 seconds, or about 35 minutes. At 200 MB/s it needs almost 6 hours. The disk and the number of passes therefore decide the time.
- **Disk space:** Input, runs and output need about 3.1 TB if all three stay on the local disk.

A plain object per row can cost several times the raw bytes. If each row took 720 bytes, the job would make three times as many runs. Budgeting by raw bytes alone would run out of memory.

*Cluster, 100 TB on 100 workers*

- **Partitions:** 5,000 key ranges of about 20 GB each. One range fits in the memory of one worker, with room for uneven sizes.
- **Work per machine:** Each worker reads 1 TB of input and sorts 50 ranges.
- **Shuffle:** 10,000 map tasks of 10 GB, each with 5,000 output segments, give 50 million segments of about 2 MB. A map task of 128 MB would give segments of about 26 KB, and that would cause far too many small reads.
- **Network:** Each worker receives 1 TB for the boundary scan, 1 TB for the map phase and about 1.1 TB of shuffle data. At 1.25 GB/s that is about 2,500 seconds, or 41 minutes. I would plan for about two hours with sorting, slow tasks and retries.

**API:**

```text
POST /v1/sort-jobs
Idempotency-Key: <client value>
{
  "input":  {"path": "...", "version": "..."},
  "output": {"path": "..."},
  "csv":    {"delimiter": ",", "quote": "\"", "encoding": "utf-8", "header": true},
  "sort":   {"column": "amount", "type": "int64", "direction": "asc", "nulls": "last"},
  "bad_rows": {"mode": "fail" | "reject_file", "max_count": 1000},
  "limits": {"memory_gb": 32, "max_row_mb": 64}
}
-> 202 {"job_id": "..."}

GET  /v1/sort-jobs/{job_id}          state, phase, rows, bytes, rejected rows, error
POST /v1/sort-jobs/{job_id}/cancel   stops the work and deletes temporary data
```

For a one-time job, a command-line tool with the same options is enough. The service form pays off when many teams submit jobs.

The job checks three things before it reads the data. The column must exist exactly once in the header, the output path must be writable, and enough temporary disk must be free.

**Data model:**

*Run record on disk*

| Field | Bytes | Purpose |
|---|---|---|
| `source_offset` | 8 | Position of the row in the input file. It breaks ties. |
| `row_length` | 4 | Length of the raw row. |
| `key_length` | 2 | Length of the encoded key, up to 65,535 bytes. |
| `key` | about 10 for numbers | Encoded so that comparing bytes gives the right order. |
| `row` | about 200 | Original bytes of the row, quotes included. |

*Sort entry in memory:* It holds the first 8 bytes of the key and an 8-byte pointer to the record. Most comparisons touch only this small entry, so they stay in the CPU cache. The full key is read only when the prefixes are equal. A text key longer than 65,535 bytes stores only its first part, and a tie on that part is settled by reading the field from the raw row.

*Job tables, in a small relational database or in a manifest file for the one-machine tool*

```text
job(job_id, input_path, input_version, options, state, phase, error)
run(job_id, run_id, first_offset, last_offset, rows, bytes, checksum, state)
partition(job_id, part_id, low_bound, high_bound, rows, bytes, checksum, state, attempt)
```

The `partition` table exists only in the cluster version.

**Architecture:**

*One machine*

```text
 input.csv
    |  one sequential read, large blocks
    v
 [CSV row reader] --bad row--> fail, or reject file
    |  raw row + source offset
    v
 [key encoder] -> [memory buffer, 32 GB budget]
                        | buffer full
                        v
                 [sort in memory, 16 cores]
                        |
         +--------------+---------------+
         v              v               v
      run 1          run 2    ...    run 38      (local disk, checksums)
         |              |               |
         +--------------+---------------+
                        v
           [min-heap, one record per run]
                        |  header first, then rows
                        v
              output.tmp -> verify -> atomic rename -> output.csv
```

*Cluster*

```text
 input in object storage
    |
    v
 1. SCAN      count quotes per block, so row starts are known
 2. SAMPLE    pick 4,999 cut keys from random rows
 3. MAP       parse, encode key, sort, write one segment per key range
 4. SHUFFLE   range p of every map output goes to reducer p
 5. REDUCE    sort range p, write shard p
 6. COMMIT    header + shard 0 + shard 1 + ... + shard 4,999

 coordinator: owns the job tables, hands out tasks, retries, commits once
```

**How the example runs:** Suppose memory holds three rows. The first run is rows 3, 1, 2 with keys 9, 10, null. The second run is rows 5, 4 with keys -3, 10. The merge compares the fronts 9 and -3 and writes row 5. It then writes row 3. Rows 1 and 4 tie at 10, and row 1 comes from the earlier part of the input, so it goes first. The null row goes last.

**Deep dives:**

### 1. The core in code

This small Python version was run on 300 random files with quotes, newlines, nulls, ties and several merge passes. Its output matched a plain stable in-memory sort each time. A production version would use a compiled language and the record layout above.

```python
import csv, heapq, io, os, tempfile

def rows(f):
    """Yield raw rows. A row ends at a newline after an even number of quotes."""
    parts, quotes = [], 0
    for line in f:                              # binary file, so lines end at b"\n"
        parts.append(line)
        quotes += line.count(b'"')
        if quotes % 2 == 0:
            row = b"".join(parts)
            yield row if row.endswith(b"\n") else row + b"\n"
            parts, quotes = [], 0
    if parts:
        raise ValueError("a quoted field never ends")

def fields(row):
    return next(csv.reader(io.StringIO(row.decode("utf-8"), newline="")))

def make_key(col, convert):
    def key(row):
        text = fields(row)[col]
        return (1,) if text == "" else (0, convert(text))    # nulls go last
    return key

def merge(paths, out, key):
    files = [open(p, "rb") for p in paths]
    try:
        readers = [rows(f) for f in files]
        heap = []
        for i, reader in enumerate(readers):
            row = next(reader, None)
            if row is not None:
                heap.append((key(row), i, row))
        heapq.heapify(heap)
        while heap:
            _, i, row = heap[0]                 # run number i breaks ties
            out.write(row)
            row = next(readers[i], None)
            if row is None:
                heapq.heappop(heap)
            else:
                heapq.heapreplace(heap, (key(row), i, row))
    finally:
        for f in files:
            f.close()

def sort_csv(src, dst, column, convert=str, budget=1 << 20, fan_in=16):
    folder = os.path.dirname(os.path.abspath(dst))
    with tempfile.TemporaryDirectory(dir=folder) as tmp, open(src, "rb") as f:
        reader = rows(f)
        header = next(reader, None)
        if header is None:
            raise ValueError("the file has no header")
        key = make_key(fields(header).index(column), convert)
        runs, batch, size, made = [], [], 0, 0

        def new_path():
            nonlocal made
            made += 1
            return os.path.join(tmp, f"{made}.run")

        def spill():
            batch.sort(key=key)                 # stable, so ties keep input order
            path = new_path()
            with open(path, "wb") as out:
                out.writelines(batch)
            runs.append(path)
            batch.clear()

        for row in reader:
            batch.append(row)
            size += len(row)                    # a real system counts overhead too
            if size >= budget:
                spill()
                size = 0
        if batch:
            spill()
        while len(runs) > fan_in:               # merge neighbors only
            merged = []
            for i in range(0, len(runs), fan_in):
                path = new_path()
                with open(path, "wb") as out:
                    merge(runs[i:i + fan_in], out, key)
                merged.append(path)
            runs = merged
        final = new_path()
        with open(final, "wb") as out:
            out.write(header)
            merge(runs, out, key)
            out.flush()
            os.fsync(out.fileno())
        os.replace(final, dst)                  # readers see all or nothing
```

- **CPU cost:** With n rows, m rows per run and r runs, the runs cost O(n log m) comparisons and the merge costs O(n log r). The total is O(n log n).
- **Memory:** The merge holds one row per run plus buffers.
- **Simplification:** The model counts only raw bytes against its budget, and it treats every empty field as null. It does not remove a byte order mark, and Python's `csv` module rejects a field above 131,072 characters unless the limit is raised. The real system counts the full 240 bytes, checks for quotes and handles both cases.

### 2. CSV parsing

- **Use a real parser:** Splitting on commas breaks on `"no amount, yet"`. Splitting on newlines breaks on the row with two lines.
- **Find the end of a row:** Track whether the reader is inside quotes. A newline ends the row only outside quotes. A doubled quote flips the state twice, so it needs no special case.
- **Keep the raw bytes:** Parse only far enough to find the key, and write the original row at the end. This avoids changes such as `007` becoming `7`.
- **Guard against a missing quote:** One lost quote can make the rest of the file look like a single field. The 64 MB row limit stops this early, and the error reports the byte offset.
- **Small details:** Remove a byte order mark before reading the header. Accept both `\n` and `\r\n`. Add a newline to the last row if it has none, because that row may move to the middle of the output.
- **Encoding:** In UTF-8, the bytes for a quote, a comma and a newline never appear inside another character, so a byte scan is safe. UTF-16 input must be converted first.

### 3. One order for every type

The key encoder turns each value into bytes that compare in the right order. The sort, the heap and the range partitioner then share one comparison, and they cannot disagree.

| Type | Encoding |
|---|---|
| Null | One flag byte comes first, so nulls go last or first as asked. |
| Integer | Fixed-width big-endian bytes with the sign bit flipped. |
| Decimal | Scaled to a stated number of digits, and then stored as a wide integer. |
| Float | Positive values flip the sign bit, and negative values flip all bits. Treat -0 as 0, and give NaN a fixed place. |
| Timestamp | UTC microseconds as an integer. The caller must give a time zone for values without one. |
| Text | UTF-8 bytes with an escaped end marker. A language-aware order uses a collation library key with a pinned version. |

The end marker sorts below every other text byte, so `ab` comes before `abc` whatever bytes follow the key. For descending order, invert the value bytes, marker included, and leave the null flag alone. Then `ab` correctly comes after `abc`. Append `source_offset` to every key in ascending form, so ties keep the input order in both directions.

### 4. Making and merging runs

- **Parallel run creation:** One thread reads, several threads parse, and the cores sort pieces of the buffer. Merge those pieces in memory and write one large run. Letting each of 16 cores write its own small run would give about 600 runs.
- **Pipelining:** Splitting the budget into two buffers lets one fill while the other is sorted and written. The runs are then half as large, so the job makes about 75 of them. That still fits in one merge pass.
- **Large buffers:** Reading 38 files one row at a time would cause many small reads. A 64 MB buffer per run turns them into long sequential reads.
- **Too many runs:** The limits are the buffer memory and the open-file limit. With 1,000 runs and a fan-in of 250, merge groups of 250 into 4 runs, and then merge those 4. Each extra pass reads and writes all the data again, so larger runs are the first remedy.
- **Compression:** A fast codec such as LZ4 on the runs trades CPU for disk traffic. Test it on a sample, because the ratio depends on the data.
- **Merge speed:** One merge thread can become the bottleneck on a fast disk. Cut the runs at a few key values and merge the ranges in parallel. This is the cluster idea inside one machine.

### 5. Splitting a CSV among workers

A worker that starts at byte 10,000,000,000 cannot tell whether it is inside a quoted field. The next newline may be data.

1. Each worker counts the quotes in every 1 MB block of its split and reports whether each count is odd or even.
2. The coordinator combines these bits from the start of the file. Block k starts inside quotes when the blocks before it hold an odd number of quotes in total.
3. Each worker now knows the state at the start of its split. It handles exactly the rows that begin inside its split. If the byte before the split is a newline outside quotes, a row begins at the first byte of the split, and the worker starts there. Otherwise it skips past the first newline outside quotes. The first worker starts at the top of the file and reads the header. It finishes the last row even when that row crosses into the next split.

For 100 TB there are 100 million blocks, and one bit each takes 12.5 MB. The price is one more full read of the input. If the producer promises that fields never contain newlines, skip this phase. The method also assumes standard quoting, so a backslash dialect needs a different state machine. A single gzip file cannot be split at all, so one worker must unpack it first.

### 6. Range partitioning and skew

- **Sampling:** Take about 5 million random rows, which is 1,000 per partition. With independent samples, the size of one partition varies by about 1 / sqrt(1,000) = 3%. A 4-sigma partition is about 13% too large, or 22.6 GB, and it still fits under the 26.7 GB limit.
- **Good samples:** Read many small blocks across the whole file. The first rows alone mislead, because files are often already ordered by time. Rows in one block may be similar, so use more blocks and fewer rows from each.
- **Weights:** Weight samples by row size when row sizes vary, since the goal is equal bytes.
- **Hot value:** If one value fills 30% of the column, key ranges alone would send 30 TB to one reducer. Cut on the pair (key, source offset) instead. The pair is unique, so the hot value spreads over about 1,500 partitions, and the order stays exact.
- **Safety net:** A reducer whose range is still too large falls back to the one-machine external sort. A bad sample makes the job slower, and the result stays correct.

Hash partitioning would balance most keys, but each output shard would then cover the whole key range. A final merge of everything would still be needed.

### 7. One output file

The shards are already in order, so the output is the header followed by the shards. Only the header step writes the column names, because each shard holding a header would corrupt the result.

- **Object storage:** Upload the shards as parts of one object and commit the part list at the end. Azure block blobs work this way. They have limits on the number and size of blocks, so choose the block size from the output size and check the current limits.
- **File system with random writes:** The map phase reports the exact bytes per partition. A running sum gives each reducer its start offset, so all reducers can write into one file.
- **Better contract at 100 TB:** Ask whether the reader accepts ordered shards plus a manifest. Most batch tools prefer that.

### 8. Recovery and proof of correctness

- **During run creation:** A run enters the manifest only after its data is flushed and its checksum is stored. The entry holds its input range, so a restart continues after the last recorded range.
- **During the merge:** The runs stay until the output is committed. A restart repeats only the merge.
- **At commit:** Flush the temporary file and rename it on the same file system. A reader sees the old state or the complete new file.
- **In the cluster:** Each task attempt writes to its own path. The coordinator accepts the first attempt that finishes and ignores later ones. If a worker dies, its lost map outputs are computed again.
- **Proof:** Compare the row count of the input with the output plus the rejected rows. Compare a sum of 128-bit row hashes, which does not depend on order. Check during the final write that each key is at least as large as the one before. In the cluster, also compare the last key of each shard with the first key of the next.

**Trade-offs:**

| Choice | Benefit | Cost | When the other option wins |
|---|---|---|---|
| Own external sort over a database | It needs one job and no extra system. | You must write and test it. | A database wins when people will query the data many times. |
| One machine first | It has few parts and is easy to run. | Time grows with the file, and one disk is the limit. | A cluster wins above several TB or with a tight deadline. |
| Move whole rows through the sort | The merge reads and writes in sequence. | It moves every byte twice more. | Sorting keys with pointers wins when rows are very wide. |
| Range partitions over one global merge | The last step runs in parallel. | It needs sampling and care with skew. | A single merge is fine for a few dozen runs. |
| Caller states the type | The order is predictable. | The caller has one more setting. | Type guessing suits an interactive tool with a preview. |
| Fail on a bad row | No data is lost silently. | One bad row can stop a long job. | A reject file suits messy data when a limit is set. |

**Buy or build:** In a real team I would first try an engine that already does this, such as Spark or DuckDB. I would still check its null order, its handling of quoted newlines and its tie rule. The plain Unix `sort` tool does an external sort, but it works on lines, so it breaks rows with quoted newlines.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Disk fills up | The job stops during a run or merge. | Check free space at the start, and track the forecast during the job. |
| Memory grows past the budget | The process is killed. | Count the full record size, spill early, and cap the row size. |
| A run file is damaged | The output would be wrong. | Verify checksums on read, and rebuild that run from its input range. |
| Too many open files | The merge fails to start. | Compute the fan-in from the limit before the merge. |
| Input changes during the job | Offsets point to the wrong rows. | Compare the file version at the start and before commit. |
| One reducer is slow | The whole job waits. | Start a second attempt, and split the range if it is too large. |
| The coordinator dies | No new tasks start. | Keep its state in the database, and let a new one take over. |
| Old temporary files remain | Disk is wasted, and private data stays around. | Delete them on success, and run a cleanup job for old folders. |

**Signals to watch:**

- Track rows and bytes per phase, with a forecast of the finish time.
- Track the number of runs, their average size and the number of merge passes.
- Track free disk space, disk throughput and peak memory.
- Track rejected rows, with an alert before the limit is reached.
- In the cluster, track the largest partition against the median, the shuffle volume and the retry count.

**Security:** Temporary runs hold the same data as the input. Encrypt them, give them the same access rules, and never write row content to the logs.

**Follow-ups:**

1. **Several machines:** Scan for row boundaries, sample keys, cut the key space into ranges, shuffle, and sort each range on one worker. The ordered shards then form the output. Deep dives 5 to 7 give the details.
2. **Load it into a database and page:** This works, and the candidate raised it. The database still has to sort, because building an index on the column is an external sort inside the engine. Loading also adds logging and storage. Export with one ordered scan. If you must page, continue from the last (key, id) pair, because a large `OFFSET` reads and discards all earlier rows. A secondary index in key order can also cause billions of random row reads, so cluster the table on the key.
3. **More runs than open files:** Merge in groups and repeat. The number of passes is the logarithm of the run count with the fan-in as the base, rounded up.
4. **One value fills 30%:** Cut ranges on (key, source offset). The hot value then spreads over many partitions without changing the order.
5. **Quoted newlines across splits:** Count quotes per block in parallel, combine the odd or even bits, and start each worker at the first row that begins inside its split.
6. **The job dies in the final merge:** The reader sees no new file, because the rename has not happened. The runs are safe and listed in the manifest, so only the merge repeats.
7. **Proof of correctness:** Compare row counts and the order-independent hash sum, and check the order during the final write. Test with small budgets that force many runs, and compare with a plain in-memory sort.
8. **Only the first 1,000 rows:** Keep a max-heap of 1,000 rows during one scan. This needs no runs and no temporary disk.
9. **Very wide rows:** Sort only (key, offset, length), and then copy the rows from the input in that order. With 1 MB rows, each random read is large enough to be efficient. With 200-byte rows, 5 billion random reads would be far slower than moving the rows.
10. **Many sort columns:** Convert the file once to a typed columnar table, and let a query engine sort it. Sorted copies are worth keeping only for the most common columns.

**What a strong answer shows at each level:**

The report is for a Principal position. The other levels are practice guidance.

- **SWE:** The candidate states both phases without a hint, explains why the heap gives the next row, and uses a real CSV parser. The candidate gives the time and memory costs.
- **Senior:** The candidate also counts runs, buffers and passes with numbers. The candidate handles types, nulls, ties, row overhead, the open-file limit and an atomic commit.
- **Principal:** The candidate picks the simplest design for the stated size and says when it stops working. The candidate leads the move to range partitions, raises skew and split boundaries alone, and defines how to prove the result. The candidate also asks whether a new system is needed at all.

**Common mistakes:**

- The answer says "split and merge" and never says that each chunk is sorted in memory.
- The answer sorts numbers as text.
- The answer splits the file at any newline.
- The answer concatenates sorted chunks without a merge or range partitions.
- The answer starts with a cluster for a file that one machine can sort in about an hour.
- The answer writes to the final path directly, so a crash leaves half a file.
