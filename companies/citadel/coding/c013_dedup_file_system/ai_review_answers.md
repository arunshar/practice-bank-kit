# c013 AI review answers

Do not read this file before you finish the card. The candidate has 3 planted bugs. It passes 19 of the 22 tests as shipped. The input checks, `readfile`, `original_path` and `deletefile` are correct.

**Bug 1:** `FileSystem._find_original`, lines 65 and 66, `return original if self._storage[original] == data else None`.

- **What is wrong:** The search stops at the first entry with a matching hash, even when its contents are different. Several contents of one size can share a hash, so an equal copy may sit later in the list. The code misses it and stores the same content again. `HashSavingFileSystem` inherits this method, so it has the same bug.
- **Minimal input:** Use `fs = FileSystem(lambda data: 0)`, and write `"aa"` to `/1`, `"bb"` to `/2` and `"bb"` to `/3`. Then `stored_copies()` returns 3, and the right answer is 2. Also, `original_path("/3")` returns `"/3"`, and the right answer is `"/2"`.
- **Caught by:** `SharedBehavior.test_collision_keeps_contents_apart` and `WriteOnce.test_random_against_brute_force` (with modulus 1 and 2).
- **Fix:** Continue the search after a failed comparison.

```diff
-            if known_digest == digest:
-                return original if self._storage[original] == data else None
+            if known_digest == digest and self._storage[original] == data:
+                return original
         return None
```

- **Why an LLM makes this mistake:** The model remembers that a hash match must be confirmed, and it adds the comparison. It then thinks of a hash as nearly unique and treats the first match as the only candidate. Reads still return the right data, so a quick check looks fine.

**Bug 2:** `HashSavingFileSystem.writefile`, line 94, `if not first_digest:`.

- **What is wrong:** `None` means that the first copy has no hash yet, but 0 is a valid hash value. The test `not first_digest` is true for both. When the first copy hashes to 0, every later write of that size hashes the copy again. This breaks the rule that a stored copy is hashed at most once in its lifetime. The stored data stays correct, and only the cost is wrong.
- **Minimal input:** Use a hash function that counts its calls and always returns 0. Write `"aaa"`, `"bbb"` and `"ccc"` to three paths of a `HashSavingFileSystem`. The code makes 4 hash calls, and the right number is 3. The default `hash` shows the same problem with empty files, because `hash("")` is 0 in CPython. Three empty files cost 4 calls, and the right number is 3.
- **Caught by:** silent: no existing test catches it. The tests that count hash calls use a mock hash that does not return 0 for their data. The tests with a constant hash of 0 do not count calls.
- **Fix:** Test for the marker value itself.

```diff
-        if not first_digest:
+        if first_digest is None:
```

- **Why an LLM makes this mistake:** `if not x` is a common Python short form for "x is missing". It is correct for most optional objects, so the model uses it without asking whether 0 is a real value.

Add this method to the `HashCalls` class in `test_solution.py` to catch the bug.

```python
    def test_zero_is_a_valid_hash_value(self):
        for cls in (HashSavingFileSystem, DeletableFileSystem):
            with self.subTest(cls=cls.__name__):
                hashed = []

                def zero_hash(data):
                    hashed.append(data)
                    return 0

                fs = cls(zero_hash)
                for path, data in (("/1", "aaa"), ("/2", "bbb"), ("/3", "ccc")):
                    fs.writefile(path, data)
                self.assertEqual(sorted(hashed), ["aaa", "bbb", "ccc"])
                self.assertEqual(fs.stored_copies(), 3)
```

**Bug 3:** `DeletableFileSystem.writefile`, lines 133 and 134, `self._release(current)` before `self._acquire(data)`.

- **What is wrong:** An overwrite gives up the old copy before it has the new one. If `hash_fn` raises in between, the path still points to the old copy, but that copy has lost a reference. The copy may even be gone from the pool. The rule says that every file keeps its contents when the hash fails, so the counts must not change either.
- **Minimal input:** Use a hash function that returns `ord(data[0])` for 2 calls and then raises `RuntimeError`. Write `"aaa"` to `/a` and `"ccc"` to `/c`, and then try to overwrite `/a` with `"bbb"`. The error passes through, which is right. Then `stored_copies()` returns 1, and the right answer is 2. A later `deletefile("/a")` raises `KeyError`, and the right behavior is a normal delete. If the hash gives both contents the same value, the delete raises `ValueError` instead.
- **Caught by:** `Deletion.test_failing_hash_changes_no_file`. That test has only one file, so the early release empties the pool and the overwrite makes no hash call. The test therefore reports that `RuntimeError` was not raised. The input above shows the real damage more clearly.
- **Fix:** Take the new copy first, and release the old one last.

```diff
-        if current is not None:
-            if current.data == data:
-                return
-            self._release(current)
+        if current is not None and current.data == data:
+            return
         copy = self._acquire(data)
         self._files[path] = copy
+        if current is not None:
+            self._release(current)
```

- **Why an LLM makes this mistake:** "Remove the old value, then add the new one" is the natural way to describe an overwrite, and it works whenever nothing fails. The model writes the success path and does not ask what state remains if the supplied function raises.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

| Points | What earns them |
|---|---|
| 1 | You name the method and explain what is wrong. |
| 1 | You prove it with an input, the wrong output and the right output. For Bug 2, a count of hash calls is the proof. |
| 1 | You fix it, and the fix breaks nothing else. |

- **8 or 9 points:** This is a strong result. You found the silent bug, and you named the missing test for a hash value of 0.
- **5 to 7 points:** This is a solid result. You probably relied on the failing tests and did not check each rule about hash calls.
- **4 points or fewer:** Practice again. For each class, test a hash that always returns 0, a hash that raises, and three files of the same size.

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
