# s022 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `TicketStore.set_tags` | 148 | yes |
| 2 | `TicketStore._snapshot` and `TicketStore._restore` | 242 to 246, 258 to 263 | yes |
| 3 | `DurableTicketStore._commit` | 345 | no |

**Bug 1:** `set_tags`, line 148, compares the old and new tags as sets.

- **What is wrong:** `set_tags` replaces all tags, and `tags` is a list with an order. The shortcut skips the change when both lists hold the same tags, so a call that only reorders them is ignored without an error.
- **Minimal input:** Run `s.add("a", tags=["x", "y"])`, then `s.set_tags(1, ["y", "x"])`. `s.get(1)["tags"]` returns `["x", "y"]`, and the right output is `["y", "x"]`.
- **Caught by:** `test_random_sessions_match_the_model` and `test_random_sessions_with_crashes`. The first one also fails because of Bug 2. No test with fixed inputs covers this case, so a small one is worth adding.
- **Fix:**

```diff
-        if set(new_tags) == set(ticket["tags"]):
+        if new_tags == ticket["tags"]:
             return
```

- **Why an LLM makes this mistake:** Tags feel like a set, and the tag index really does use sets. A shortcut that avoids a disk write also looks like a careful optimization. `add_tag` still works with it, so the common path hides the fault.

**Bug 2:** `_snapshot`, lines 242 to 246, does not save the next id, and `_restore`, lines 258 to 263, rebuilds it from the tickets.

- **What is wrong:** An id is never used twice, even after its ticket is removed. After a load, `_next_id` is only the largest id on file plus 1. If the newest ticket was removed before the save, the loaded store gives its id to a new ticket. `checkpoint` uses the same snapshot, so the durable store has the same fault after a reopen.
- **Minimal input:** Add two tickets, run `remove(2)`, save, and load. The next `add` on the loaded store returns 2, and the right output is 3.
- **Caught by:** `test_example_2_round_trip_keeps_the_next_id`, `test_checkpoint_shrinks_the_log_and_keeps_the_state` and `test_random_sessions_match_the_model`.
- **Fix:**

```diff
             "last_change": last_change,
+            "next_id": self._next_id,
             "tickets": [self._tickets[i] for i in sorted(self._tickets)],
```

```diff
+        next_id = record.get("next_id")
+        if not _is_int(next_id) or next_id < 1:
+            raise CorruptDataError("the snapshot has a bad next id")
         for raw in tickets:
             ticket = _parse_ticket(raw)
-            if ticket["id"] in self._tickets:
-                raise CorruptDataError("a ticket id is repeated")
+            if ticket["id"] in self._tickets or ticket["id"] >= next_id:
+                raise CorruptDataError("a ticket id is repeated or too large")
             self._apply({"put": ticket})
+        self._next_id = next_id
         return last_change
```

- **Why an LLM makes this mistake:** "Save the real state and rebuild the derived state" is good advice, and the model applies it one step too far. The largest id plus 1 is a common pattern, and it is right until the newest row is deleted.

**Bug 3:** `_commit`, line 345, ignores the return value of `log.write(line)`.

- **What is wrong:** The log is opened with `buffering=0`, so `write` is one raw system call. A raw write may accept only part of the bytes, and it reports the count without raising an error. This happens when the disk fills up in the middle of a record. The code then flushes half a record and returns as if the change were safe. The next change is glued onto the torn bytes, and the folder no longer opens.
- **Minimal input:** Add `"first"` to a new durable store, and let the disk take only 10 more bytes. The test below does this with a file size limit. `add("second")` returns 2, and the right behavior is an `OSError` with memory unchanged. After the limit is lifted, `add("third")` returns 3, and opening the folder again raises `CorruptDataError`. The right behavior is a `RuntimeError` for `add("third")`, and `ranked()` returns `[1]` after the reopen.
- **Caught by:** silent: no existing test catches it. The tests make `os.fsync` fail, but they never make a write come up short.
- **Fix:**

```diff
         try:
-            log.write(line)
+            view = memoryview(line)
+            while view:
+                view = view[log.write(view):]
             os.fsync(log.fileno())
```

The second `write` then gets the real error from the system, and `_roll_back` cuts off the torn bytes.

- **Why an LLM makes this mistake:** Almost all Python code writes to buffered files, and there `write` takes everything or raises. The habit carries over to a raw file, where the rule is different. The code around it looks complete, because it has a flush, a rollback and an error path.
- **Test that catches it:** Add this method to the `Durable` class in `test_solution.py`. It needs a POSIX system, such as macOS or Linux.

```python
    @unittest.skipUnless(os.name == "posix", "needs a file size limit")
    def test_a_short_write_is_never_confirmed(self):
        import resource
        store = self.open()
        store.add("first")
        old = resource.getrlimit(resource.RLIMIT_FSIZE)
        limit = self.log.stat().st_size + 10  # Room for a part of the next record.
        resource.setrlimit(resource.RLIMIT_FSIZE, (limit, old[1]))
        try:
            with self.assertRaises(OSError):
                store.add("second")
        finally:
            resource.setrlimit(resource.RLIMIT_FSIZE, old)
        self.assertEqual(store.ranked(), [1])
        with self.assertRaises(RuntimeError):
            store.add("third")
        self.assertEqual(self.open().ranked(), [1])
```

**Lines that look wrong but are right:**

- `_replay` drops the bytes after the last newline without an error. That is the rule for a half-written change, and the file is cut there as well.
- `_replay` sets `kept = 0` when the log ends before the change number of the snapshot. The snapshot already holds those changes, and a new record after them would leave a gap.
- `remove` logs the stored id and not the argument. `True` equals 1 in Python, and `True` must not reach the file.
- `_roll_back` ignores an `OSError`. The caller still gets the first error, and the store refuses further changes.

**A point for discussion:** When `checkpoint` fails before the new snapshot takes its name, the store still accepts changes. The variant says that the object refuses changes after a failed disk write. The reference solution behaves in the same way, and no data is lost, because the log is still complete. Give credit to a candidate who raises this, but do not count it as one of the three bugs.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by asking what each system call can return.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each method against its rule before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
