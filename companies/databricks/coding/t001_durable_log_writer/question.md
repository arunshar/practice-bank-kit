# t001: Durable multi-threaded log writer

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** onsite coding and onsite system design, reported as the systems programming round (60 min) | **Reported month:** Oct 2026 (last asked 29 Oct) | **Difficulty:** hard | **Mentions:** 15

**Source:** a reported Databricks interview (Oct 2026). The source gives the class interface, the four requirements, one ordering example and four short follow-ups. The Python names other than `DataWriter` and `push` are mine.

## Problem

One server runs an application with thousands of threads. Every thread wants to append small events to the same log file. Design the library that they share, and implement its core.

The source gives this Java interface:

```java
class DataWriter {
    public DataWriter(String filePathOnDisk) { ... }
    public void push(byte[] data) { ... }   // returns only after the data is safe on disk
}
```

The library must meet four requirements.

1. **Durability:** `push` blocks its caller. It may return only after the bytes were forced to the disk with `fsync`. A record whose `push` returned must still be there after a crash or a power loss.
2. **Ordering:** Records that one thread sends must appear in the file in the order in which it sent them. Records of different threads may mix in any way.
3. **Speed:** The total number of writes per second should be as high as possible, and one caller should not wait long. One `fsync` takes about 1 to 10 ms.
4. **Crash recovery:** You choose the file format. You also explain how to repair the file when the server crashed in the middle of a write.

Write these Python names, so that the tests can find them:

- `DataWriter(path, *, sync=None, write=None)` with `push(data)` and `close()`. It also works in a `with` statement. The tests replace the two slow calls. `sync(fd)` forces the file to disk. `write(fd, data)` does one raw write and returns the number of bytes that it accepted, which can be fewer than it was given.
- `encode_record(payload)` returns the bytes that your format stores for one payload.
- `scan_records(data)` returns `(payloads, valid_length)` for the intact records at the start of `data`.
- `recover_file(path)` returns the intact payloads and removes everything after them from the file.
- `WriterFailedError` and `WriterClosedError` are the errors that `push` can raise. `MAX_PAYLOAD_BYTES` is 1024.

The writer has three more keyword options. They belong to the first follow-up, and they are described there.

## Examples

**Example 1 (from the source):** Thread A sends d1 and then d2. Thread B sends d3 and then d4.

| File content | Allowed? | Reason |
|---|---|---|
| d1, d2, d3, d4 | yes | both threads are in order |
| d1, d3, d4, d2 | yes | both threads are in order |
| d3, d1, d2, d4 | yes | both threads are in order |
| d2, d1, d3, d4 | no | the records of thread A are reversed |

**Example 2 (written for this bank):** The file holds the whole records `one` and `two`, and then all but the last byte of the record `three`. Recovery returns `one` and `two`, and it cuts the file right after `two`. A record that is pushed later lands directly after `two`.

**Example 3 (written for this bank):** One `sync` call is still running when a second thread calls `push`. The end of that running call must not release the second thread, because its bytes may not be covered.

## Constraints

- There is one server and one file, and thousands of threads call `push` at the same time.
- A payload is opaque and holds at most 1 KB, which the tests read as 1024 bytes.
- One `fsync` costs about 1 to 10 ms. The source uses 5 ms in its estimates.

## Variants

The source reports no variants.

## Follow-ups

Settle on your own design before you read this list or assumptions 8 and 9, because they hint at one answer. Follow-ups 2 to 5 are questions on the page. The others are written for this bank. They cover the rest of the follow-up topics that the source card names, and the gaps in the page's answer. `solution.md` lists those topics.

1. How do you limit the size of one group of records, and when is it worth waiting for more records? The options are `max_batch_records=1000`, `max_batch_bytes=4 * 1024 * 1024` and `linger_seconds=0.0`.
2. Can you skip `fsync` to go faster?
3. What do you change when the disk is slow, for example 20 ms for each `fsync`?
4. Would asynchronous I/O help?
5. The log grows without end. How do you handle that? Implement `RotatingDataWriter(directory, max_segment_bytes, ...)` with the same methods and options, and `recover_directory(directory)`. The source mentions a limit such as 1 GB.
6. What happens to the callers when `write` or `fsync` fails? May you try again?
7. What is the worst wait of one caller?
8. What does `close` do with the calls that are still waiting?
9. Your repair cuts the file at the first bad record. When does that delete good data?

## Assumptions

1. **Amount of code:** The source says that part of the design is implemented, and pseudocode may be accepted. This entry implements all of it.
2. **File format:** It is your choice. The tests never look inside a record. They only expect that `scan_records` stops at a torn record, at any single changed byte, and at a tail of zeros or of random bytes.
3. **Payload rules:** An empty payload is legal and makes one record. A payload of exactly 1024 bytes is legal, and 1025 bytes raise `ValueError`. Anything that is not `bytes`, `bytearray` or `memoryview` raises `TypeError`.
4. **Order between threads:** The file follows the order in which the calls reached the writer. This is stronger than the source asks.
5. **Opening an existing file:** The constructor repairs a torn tail first, and then it continues the file. It uses the real `fsync` for this step. The `sync` argument is called for pushed records only.
6. **Failure:** After a failed `write` or `sync`, the writer stops for good and does not call `sync` again. Every waiting and every later `push` raises `WriterFailedError`, with the original error as its cause. The record may or may not be found after recovery.
7. **Close:** `close` refuses new calls, finishes the accepted ones and then returns. A second `close` does nothing. A `push` after `close` raises `WriterClosedError`, but a failed writer keeps raising `WriterFailedError`.
8. **Group limits:** One group holds at most `max_batch_records` records and at most `max_batch_bytes` stored bytes. An exact fit is allowed. A record that is larger than the byte limit travels alone. A limit below 1 raises `ValueError`.
9. **Linger:** The writer waits up to `linger_seconds` for more records after it sees the first one. It stops waiting when a limit is reached or when `close` is called. A negative or infinite value or NaN raises `ValueError`.
10. **Rotation:** The files are named `segment-00000001.log`, `segment-00000002.log` and so on. No file grows past `max_segment_bytes`, and an exact fit is allowed. The limit must have room for one record with a 1024-byte payload, or the constructor raises `ValueError`. A missing folder is created, but its parent must exist.
11. **Recovery of a folder:** Only the newest file may have a torn tail. Damage in an older file or a missing number in the middle raises `CorruptLogError`. The oldest files may have been deleted, and files with other names are ignored.
12. **One writer:** Only one `DataWriter` uses a file at a time. The code does not enforce this.
13. **Platform:** The code targets Linux and macOS.
