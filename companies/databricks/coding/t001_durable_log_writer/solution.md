# Solution for t001: Durable multi-threaded log writer

**Clarifying questions:**

- Must `push` survive a power loss, or only a crash of the process? The answer here is power loss, so every record needs `fsync`.
- May one thread have more than one record in flight? No, because `push` blocks.
- Does the order between threads matter? No. Only the order inside one thread matters.
- How large is a payload, and may it be empty? It has at most 1 KB, and I allow an empty one.
- What should a caller see when the disk fails? I propose an error that means "not known to be durable".
- Does only one process write the file? I assume yes.

**Brute force:** Take a lock, write the record, call `fsync`, and release the lock. This is correct. It pays one sync of $S$ seconds for every record, so the total rate is at most $1/S$. With $S = 5$ ms that is 200 records per second, no matter how many threads call. With $N$ threads, a caller waits about $N \cdot S$.

**Optimal approach:** One `fsync` makes every byte that was written before it durable. The cost does not depend much on whether those bytes are one record or a thousand. So the callers can share a sync, and this is called group commit. The page names PostgreSQL, MySQL, Kafka and LevelDB as users of the idea.

1. `push` checks the payload and builds the record outside the lock. It then appends a request to a queue and sleeps on the request's own event.
2. One background thread owns the file. It takes everything that is queued, up to the limits. It writes the batch, calls `fsync` once, and then wakes the callers of that batch.
3. New requests pile up while a sync runs, and they form the next batch. The batch size therefore grows with the load, and no timer is needed.

The record format is a 4-byte length, a 4-byte CRC-32 and the payload. The CRC covers the length and the payload. The sample on the page covers only the payload, and that has a real gap. A crash can leave zeros at the end of a file, because the file size may reach the disk before the data does. With the page's format, eight zero bytes read as a valid empty record, because the CRC-32 of no data is 0. With the length included, the CRC of a zero length is `0x2144DF1C`, so a tail of zeros is rejected.

Recovery reads records from the start and stops at the first record that is short, too long or fails its CRC. It cuts the file there. The constructor runs the same repair before it appends, because records behind a torn tail would never be found again.

Per-thread order needs no extra work. A thread cannot queue its second record before its first `push` returned, and by then the first record is already in the file. The sequence number and the sort in the page's sample are therefore not needed.

**Why it is optimal:** Assume that syncs run one after another and that each takes $S$ seconds.

- A `push` can only return after a sync that started after its bytes were written. One blocked thread has one record in flight, so one sync can release at most $N$ callers. No blocking design can exceed $N/S$ records per second in this model.
- The page's own estimates follow the same model. At 200 syncs per second, batches of 1, 3, 50, 100 and 250 records give 200, 600, 10,000, 20,000 and 50,000 records per second.
- One thread that sends $k$ records needs at least $k$ syncs, because each record is written after the previous `push` returned.
- Without a linger, a loop of busy callers often splits into two alternating groups, because the callers that were just released miss the next batch. The rate is then near $N/(2S)$, which is within a factor of two of the bound. A short linger lets both groups meet.

I measured this with a simulated 5 ms sync, 1000-byte payloads and 2-second runs on one Mac with Python 3.14.

| Threads | Design | Records per second | Median wait | 99th percentile wait |
|---|---|---|---|---|
| 100 | lock around each write and sync | 164 | 581 ms | 686 ms |
| 100 | group commit, no linger | 7,850 | 12.6 ms | 16.2 ms |
| 100 | group commit, 1 ms linger | 12,153 | 8.0 ms | 13.7 ms |
| 1000 | group commit, no linger | 23,626 | 39.8 ms | 66.9 ms |
| 1000 | group commit, 1 ms linger | 15,841 | 43.1 ms | 273.7 ms |

The bound for 100 threads is 20,000 per second. At 1000 threads Python itself is the limit, because only one thread runs Python code at a time. The linger does not help there. The 1000-thread rows also vary between runs. A second run of the four group commit rows gave 7,615, 12,455, 34,091 and 14,350 records per second. These are numbers from a model of the disk, so do not quote them as disk results.

**Complexity:** `push` does $O(L)$ work for a payload of $L$ bytes, plus $O(1)$ work under the lock. A batch of $b$ records costs $O(b)$ steps and one copy of its bytes. Memory is $O(N \cdot L)$, because each blocked thread holds one record. Recovery reads the file once in $O(\text{file size})$ time.

**Variants:** The source reports none. Rotation is the one follow-up with its own code, and it is `RotatingDataWriter` in `solution.py`.

**Follow-ups:** The source card names five topics, which are batching, `fsync`, group commit, ordering and crash recovery.

1. **Group limits and linger:** The record and byte limits bound the memory and the write time of one batch. With payloads of at most 1 KB, 1000 records are about 1 MB, so the page's 4 MB limit never takes effect. I start with no linger. A linger adds its full length to the wait of a lone caller, so I would turn it on only after a measurement shows small batches. The page's sample has a "1 ms timeout", but it only waits for the first request and does not collect a larger group.
2. **Skipping `fsync`:** No. `write` only copies the bytes into the page cache of the operating system. That survives a crash of the process, but a power loss erases it. If the product can lose the last few milliseconds, then offer a second method with that weaker promise. `fdatasync` is a safe saving on Linux, because it still flushes the file size when the data needs it.
3. **A slow disk:** The rate is the smaller of $N/S$ and $B/S$, where $B$ is the record limit. The page says to raise $B$, and that helps only when batches are already full. With 20 ms and $B = 1000$, the limit is 50,000 records per second. If batches are not full, then the number of blocked callers is the limit. The next options are a faster device, preallocated files so that `fsync` updates less metadata, or several files on separate devices.
4. **Asynchronous I/O:** It frees a thread from waiting, and it does not make the record durable any sooner. The sync is still needed, and one writer thread that blocks is cheap. It becomes useful when one thread drives many files. With io_uring, the write and the sync can be linked in one submission.
5. **Rotation:** The writer thread starts a new file when the next batch would not fit. Every earlier batch is already synced, so the old file is complete. The writer creates the new file, syncs the folder and then writes. The folder sync matters because the file name is stored in the folder. Only the newest file can be torn, so damage in an older file is reported as corruption. Old files can be deleted once their readers are done.
6. **Failed `write` or `fsync`:** I stop the writer for good and give every waiter an error. A second `fsync` is not safe. On Linux, a failed `fsync` can mark the lost pages as clean, and then the next call reports success without the data. After a partial `write`, the file also ends in half a record, so nothing may be appended before a repair. The error means "unknown", because the record may still have reached the disk. A caller that retries needs an event id, so that readers can drop duplicates.
7. **Worst wait:** The page says 1 ms plus one sync, and that is too low. A request that arrives just after a sync started waits for the rest of that sync and then for its own. That is close to $2S$ plus the write time. With $q$ requests ahead of it and a limit of $B$, it waits for up to $\lfloor q/B \rfloor + 2$ syncs, plus any linger. The median of 12.6 ms in the table fits this.
8. **Close:** `close` sets a flag under the lock, and `push` checks the flag under the same lock. So each request is either refused or in the queue. The writer thread empties the queue and exits. The page's sample stops its loop as soon as the flag changes, so queued callers can wait forever. It also interrupts the writer thread, and an interrupt closes a Java `FileChannel` in the middle of its work.
9. **When the cut deletes good data:** A torn tail and a bad sector look the same to a scan. If one old sector goes bad, the cut would drop every good record behind it. Rotation limits this, because an older file is never cut. For the newest file I would copy the removed tail to a side file and raise an alert when it is larger than one batch.

**Pitfalls:**

- The page rejects three designs. One sync per record under a lock is too slow. Returning right after queueing breaks the blocking rule. Writing without `fsync` is not durable.
- Do not wake a caller whose bytes were written after the sync started. The batch must be fixed before the write.
- Do not hold the queue lock during `write` or `fsync`. New callers could not queue up, and batching would disappear.
- Handle a short `write`. One call may accept only part of the buffer.
- Bound the length field before you read the payload. A garbage length could ask for 4 GB.
- Wake waiters on every exit path. If the writer thread dies silently, all callers hang.
- On macOS, plain `fsync` may leave the data in the cache of the drive. The code uses `F_FULLFSYNC`. On the Mac used here, 100 calls averaged 3.8 ms with it and 0.04 ms with plain `fsync`.
- Two writers on one file would cut each other's records during repair. A real library should take a file lock, and this code does not.
- The tests kill a real process and check every acknowledged record. That proves crash safety for the process only. A real power loss test needs a virtual machine or a device that drops unsynced writes.

**How to say it in the interview:**

1. "I will first fix the contract. `push` returns after `fsync`, order holds inside each thread, and an error means that the result is unknown."
2. "The simple version locks, writes and syncs. It is correct, but at 5 ms it stops at 200 records per second."
3. "One sync covers everything written before it. So one thread will own the file, take all queued records, sync once and wake that group."
4. "Order comes for free, because a blocked thread has only one record in flight. I will code `push`, the writer loop and `close` now."
5. "Each record has a length and a CRC over both the length and the data. On restart I scan, stop at the first bad record, cut the file and only then append."
6. "I will finish with the failure cases. A failed `fsync` stops the writer, `close` drains the queue, and rotation syncs the folder after it creates a file."

**Java mapping:** The queue and condition become a `LinkedBlockingQueue` or a `ReentrantLock` with a `Condition`. The event becomes a `CountDownLatch(1)`. `os.write` becomes `FileChannel.write` in a loop, and the sync becomes `force(false)` or `force(true)`.
