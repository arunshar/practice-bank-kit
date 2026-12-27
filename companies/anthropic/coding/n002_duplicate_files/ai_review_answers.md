# n002 AI review answers

The candidate has three planted bugs. Two of them make an existing test fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_walk_files`, line 32, follows symbolic links to files.

- **What is wrong:** `os.stat` describes the target of a link. A link to a regular file therefore passes the `S_ISREG` check and enters the search. The argument `followlinks=False` only stops `os.walk` from entering linked folders. It does not remove linked files from `names`. The statement says that links below the root are skipped, so that a file is never reported as a copy of itself.
- **Minimal input:** The folder `root` holds the file `a` with the contents `data` and the link `link -> a`.
- **Wrong output:** `find_duplicate_files("root")` returns `[["root/a", "root/link"]]`. A user who deletes one path of each group could delete the only real copy.
- **Right output:** The result is `[]`.
- **Second symptom:** A broken link is reported to `on_error` as a `FileNotFoundError`. It should be skipped without a report, because it is a link and not an unreadable file.
- **Caught by:** `LinksAndErrors.test_links_are_skipped`. The threaded search uses the same walk, so it has the same bug.
- **Fix:**

```diff
-                info = os.stat(path)
+                info = os.lstat(path)
```

- **Why an LLM makes this mistake:** The option `followlinks=False` looks like a complete answer to the rule about links. `os.stat` is also much more common in example code than `os.lstat`.

**Bug 2:** `DuplicateIndex.record_write`, lines 171 to 177, keeps a stale record when the path is no longer usable.

- **What is wrong:** The old record is removed only after the new hash succeeds. Both early returns leave the old digest in the index. The statement says that a path that is no longer a readable regular file is dropped from the index.
- **Minimal input:** Write `a` and `b` with the same contents and call `record_write` for both. Delete `b` from the disk, call `record_write(b)`, and then call `groups()`.
- **Wrong output:** `record_write(b)` returns `[]`, which is correct, but `groups()` still returns `[[a, b]]`. A later `record_write(a)` returns `[b]`, although `b` does not exist.
- **Right output:** `groups()` returns `[]`, and the later `record_write(a)` returns `[]`.
- **Caught by:** `RealTime.test_path_that_became_unusable_is_dropped`.
- **Fix:** Remove the old record before the first return.

```diff
+        self.record_delete(path)
         try:
             if not stat.S_ISREG(os.lstat(path).st_mode):
                 return []
             digest = _hash_file(path)
         except OSError:
             return []
-        self.record_delete(path)
         duplicates = sorted(self._paths_by_hash[digest])
```

- **Why an LLM makes this mistake:** A common habit is to compute the new value first and to change the state only on success. That habit is good for many updates, but here a failure is itself news about the path. The return value is right in the failing call, so the error stays hidden until someone calls `groups()`.

**Bug 3:** `find_duplicates_in_listing`, line 216, removes every closing bracket at the end of the contents.

- **What is wrong:** `rstrip(")")` removes all trailing `)` characters. The contents end just before the last character, so only one bracket belongs to the format. Contents that differ only in their number of trailing brackets are treated as equal.
- **Minimal input:** `["d a(x) b(x))"]`. The file `a` holds `x`, and the file `b` holds `x)`.
- **Wrong output:** `[["d/a", "d/b"]]`.
- **Right output:** `[]`.
- **Caught by:** silent: no existing test catches it. `Listing.test_empty_contents_and_inner_brackets` does use `c((x))` and `e((x))`, but both files lose the same brackets, so they still match each other. The third file `f(x)` does not match them, because the opening bracket stays.
- **Fix:**

```diff
-            content = tail.rstrip(")")
+            content = tail[:-1]
```

- **Missing test:** Add this method to the class `Listing`.

```python
    def test_trailing_brackets_belong_to_the_contents(self):
        self.assertEqual(find_duplicates_in_listing(["d a(x) b(x))"]), [])
        self.assertEqual(
            find_duplicates_in_listing(["d a(x)) b(x) c(x))"]),
            [["d/a", "d/c"]],
        )
```

- **Why an LLM makes this mistake:** `rstrip` reads like "remove the closing bracket", and it gives the right answer on every simple example. Its argument is a set of characters to remove repeatedly, which is easy to forget.

**Scoring:** Give one point for each part below. The maximum is 12 points for 3 bugs.

- **Find (3 points):** Give one point for each bug that the candidate names with the correct cause.
- **Prove (3 points):** Give one point for each bug that has a concrete failing input, the wrong output and the right output.
- **Fix (3 points):** Give one point for each correct and small fix that breaks no other test.
- **Tests (3 points):** Give two points for a test that catches Bug 3. Give one point for a clear reason why the supplied bracket test misses it.

A score of 10 or more is a strong result. A score of 7 to 9 is a pass, and it usually means that the silent bug was missed or not proved. A score below 7 means that the candidate relied on the failing tests and did not check the code against the statement. Subtract one point for each correct piece of code that is reported as a bug without a failing input.
