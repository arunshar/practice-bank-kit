# t001 AI review answers

The candidate has three planted bugs. The tests catch two of them, and one is silent. The untouched candidate passes 48 of the 51 tests. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `encode_record` (line 49) and `_read_records` (line 62) compute the CRC over the payload only.

- **What is wrong:** The length field is not protected. The CRC-32 of no data is 0, so eight zero bytes read as a valid empty record. A crash can leave zeros at the end of a file, because the file size may reach the disk before the data does. Recovery then invents records that nobody pushed.
- **Input:** `scan_records(encode_record(b"good") + bytes(8))`
- **Wrong output:** `([b"good", b""], 20)`
- **Right output:** `([b"good"], 12)`
- **Caught by:** `RecordFormatTest.test_zero_filled_tail_holds_no_records` and `LifecycleTest.test_open_cuts_a_torn_tail_before_it_appends`.
- **Fix:** Include the length in the checksum on both sides.

```diff
+def _checksum(payload: bytes) -> int:
+    return zlib.crc32(payload, zlib.crc32(struct.pack(">I", len(payload))))
+
+
 def encode_record(payload: bytes) -> bytes:
     """Return the bytes that the log file stores for one payload."""
-    return _HEADER.pack(len(payload), zlib.crc32(payload)) + payload
+    return _HEADER.pack(len(payload), _checksum(payload)) + payload
```

```diff
-        if len(payload) < length or zlib.crc32(payload) != checksum:
+        if len(payload) < length or _checksum(payload) != checksum:
```

- **Why an LLM makes this mistake:** "Length, CRC of the data, data" is a very common record layout in sample code. It passes every round trip test and every test that cuts the file short. The model has to combine two facts to see the gap, which are the zero-filled tail and the CRC of an empty payload.

**Bug 2:** `_fail` (line 264) releases only the callers of the failed batch.

- **What is wrong:** Other callers may have queued their records while the failed write or sync was running. The writer thread exits after `_fail`, so nobody ever wakes them. They block forever, although assumption 6 says that every waiting `push` raises `WriterFailedError`.
- **Input:** Thread A calls `push(b"a")`, and its `sync` call blocks. Thread B calls `push(b"b")`, which joins the queue. The `sync` call then raises `OSError`.
- **Wrong output:** A raises `WriterFailedError`, and B never returns.
- **Right output:** A and B both raise `WriterFailedError`, with the `OSError` as the cause.
- **Caught by:** `FailureTest.test_failed_sync_stops_the_writer_for_good`, with the message "a caller was left waiting". It takes about five seconds to fail, because the test waits for the blocked caller.
- **Fix:** Empty the queue under the same lock that sets the error. Every later `push` then sees the error, so no request can slip in between.

```diff
         with self._changed:
             self._error = error
-        for request in batch:
+            waiting = batch + list(self._queue)
+            self._queue.clear()
+            self._queued_bytes = 0
+        for request in waiting:
             request.finish(error)
```

- **Why an LLM makes this mistake:** The error handler has `batch` in scope, so the local code looks complete. The success path also releases exactly one batch, and the model copies that shape. The queued callers appear only when you think about what other threads do during the slow call.

**Bug 3:** `push` (line 194) checks `len(data)` before it converts the input to bytes.

- **What is wrong:** The `len` of a `memoryview` counts items along its first dimension, and an item can be wider than one byte. A view of 600 two-byte items has a length of 600 and holds 1200 bytes. The check accepts it, and the writer stores a record of 1200 bytes. The scanner rejects any length above 1024, so it stops there. Recovery deletes that record and every record behind it, although each of those `push` calls returned. This breaks the durability promise.
- **Input:** Push `b"before"`, then `memoryview(array.array("H", [7] * 600))`, then `b"after"`. Close the writer and call `recover_file`.
- **Wrong output:** All three calls return, and recovery gives `[b"before"]`.
- **Right output:** The second call raises `ValueError`, and recovery gives `[b"before", b"after"]`.
- **Caught by:** silent: no existing test catches it. The size tests use only `bytes`, `bytearray` and a view of single bytes, where the two lengths agree.
- **Fix:** Convert first, and then check the size of the bytes that will be stored.

```diff
-        if len(data) > MAX_PAYLOAD_BYTES:
+        payload = bytes(data)
+        if len(payload) > MAX_PAYLOAD_BYTES:
             raise ValueError(f"payload exceeds {MAX_PAYLOAD_BYTES} bytes")
-        request = _Request(encode_record(bytes(data)))
+        request = _Request(encode_record(payload))
```

- **Missing test:** Add `import array` at the top of `test_solution.py`, and add this method to `LifecycleTest`.

```python
    def test_payload_limit_counts_bytes_and_not_items(self):
        wide = memoryview(array.array("H", [7] * 600))  # 600 items, 1200 bytes
        with DataWriter(self.path, sync=no_sync) as writer:
            writer.push(b"before")
            with self.assertRaises(ValueError):
                writer.push(wide)
            writer.push(b"after")
        self.assertEqual(recover_file(self.path), [b"before", b"after"])
```

- **Why an LLM makes this mistake:** Checking the argument before copying it looks like good practice, because it avoids a wasted copy. The three accepted types look interchangeable, and `len` means bytes for two of them.

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a good result. You probably fixed both bugs that the tests show, so practice looking past the test run. |
| 3 to 5 | You found part of the problems. Repeat the card, and trace the failure path and the input checks by hand. |
| 0 to 2 | Read `solution.md` again before you repeat the card. |

Take off 1 point for each reported "bug" that is really correct behavior, with a minimum total of 0. One example is a claim that `push` needs a sequence number to keep the order inside one thread.
