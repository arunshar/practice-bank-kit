# f006 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 27 of the 29 tests. Bug 1 and Bug 2 cause one failing test each, and Bug 3 is silent.

## The bugs

**Bug 1:** `DeepNestingKeyValueStore.commit`, line 144, lets the child's undo entry overwrite the parent's entry.

- **What is wrong:** An undo log maps a key to the value it had when the transaction began. When both logs hold the same key, the parent's entry is older, so it must win. `update` keeps the child's entry. A later rollback of the parent then restores a value that the parent itself wrote.
- **Minimal input:** Build `kv = DeepNestingKeyValueStore()`, then run `kv.set("a", 0)`, `kv.begin()`, `kv.set("a", 1)`, `kv.begin()`, `kv.set("a", 2)`, `kv.commit()`, `kv.rollback()`, `kv.get("a")`.
- **Wrong output:** `1`
- **Right output:** `0`
- **Caught by:** `ContractTests.test_random_scripts_match_full_copies`. The hand-written nesting tests miss it, because none of them changes a key in the parent, commits a child that changes the same key, and then rolls the parent back.
- **Fix:**

```diff
         if self._undo_logs:
-            self._undo_logs[-1].update(log)
+            parent = self._undo_logs[-1]
+            for key, old in log.items():
+                parent.setdefault(key, old)
```

- **Why an LLM makes this mistake:** `KeyValueStore.commit` in the same file merges with `update`, and there it is right, because a log of new values needs the newest entry. The model repeats the familiar line for a log of old values, where the rule is the opposite.

**Bug 2:** `DiskKeyValueStore._commit`, line 428, treats the empty value `b""` as a delete.

- **What is wrong:** The test `if value` is false for `None` and also for `b""`. The question says that `b""` is a real value and that only `None` deletes a key. The store removes the key and reports no error, so the caller loses data without notice. `set`, `update` and `commit_batch` all go through this line.
- **Minimal input:** Build `kv = DiskKeyValueStore(directory)` on an empty directory, then run `kv.set("a", b"")`, `kv.get("a")`.
- **Wrong output:** `None`
- **Right output:** `b""`
- **Caught by:** `DiskTests.test_basic_operations_survive_reopening`
- **Fix:**

```diff
-                staged_name = f"{commit_id}.{index}" if value else None
+                staged_name = f"{commit_id}.{index}" if value is not None else None
```

- **Why an LLM makes this mistake:** `if value` is the common short test for an optional value in Python. It is safe for most objects, and it fails only for falsy values such as `b""`, `0` and `""`.

**Bug 3:** `ThreadSafeKeyValueStore.get`, line 194, replaces the recorded version each time a transaction reads the same key again.

- **What is wrong:** Conflict detection must remember the version from the first shared read. When another thread writes the key between two reads, the second read records the new version. The commit then compares the new version with itself and finds no conflict. The transaction commits even though it may have used the old value.
- **Minimal input:** Build `kv = ThreadSafeKeyValueStore(detect_conflicts=True)` and run `kv.set("a", 1)`. Thread 0 runs `kv.begin()` and `kv.get("a")`. Thread 1 runs `kv.set("a", 2)`. Thread 0 then runs `kv.get("a")`, `kv.set("b", 3)` and `kv.commit()`.
- **Wrong output:** The commit succeeds, and `kv.get("b")` returns `3`.
- **Right output:** The commit raises `ConflictError`, and `kv.get("b")` returns `None`.
- **Caught by:** silent: no existing test catches it. No conflict test reads the same shared key twice in one transaction with a write by another thread in between.
- **Fix:**

```diff
-                self._local.read_versions[key] = self._versions.get(key, 0)
+                self._local.read_versions.setdefault(key, self._versions.get(key, 0))
```

- **Why an LLM makes this mistake:** Plain assignment is the usual way to record something in a dict, and it is right when each key is read once. The model checks the standard read, change and commit pattern, and it does not think about a repeated read.

This test catches Bug 3. Add it to `ThreadTests` in `test_solution.py`.

```python
def test_repeated_read_does_not_hide_a_conflict(self):
    kv = ThreadSafeKeyValueStore(detect_conflicts=True)
    kv.set("a", 1)
    self.on(0, kv.begin)
    self.assertEqual(self.on(0, kv.get, "a"), 1)
    self.on(1, kv.set, "a", 2)
    self.assertEqual(self.on(0, kv.get, "a"), 2)
    self.on(0, kv.set, "b", 3)
    with self.assertRaises(ConflictError):
        self.on(0, kv.commit)
    self.assertIsNone(kv.get("b"))
```

## Code that looks suspicious but is correct

- `KeyValueStore.commit` merges with `update`. This is right, because its overlays hold new values and the child's value is the newer one.
- `ThreadSafeKeyValueStore.rollback` keeps the recorded reads after an inner rollback. The outer code may already have used what the inner transaction read.
- Two reads of one key in a transaction can return different values. The assumptions in `question.md` allow this.
- `DeepNestingKeyValueStore.commit` always copies the child's log. The reference copies the smaller log, which is faster for a large child and a small parent. The question sets no limit on the cost of `commit`, so this is an improvement and not a bug.
- `_KeyLockTable.shared` looks the state up again after each wait. This is needed, because an idle entry is removed from the table.
- `DiskKeyValueStore` never resets `_failed`. Some keys may be new and others old at that point, so only a reopened store can be trusted.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
