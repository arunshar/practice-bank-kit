# h004 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `FileStorage.update_capacity_evicting`, lines 166 to 170, breaks ties in the wrong order.

- **What is wrong:** The sort key is `(stored_size, name)` with `reverse=True`. The flag reverses the whole key, so files of equal size are deleted in descending name order. Variant 2 deletes the largest file first and then goes by name, ascending.
- **Minimal input:**

```python
s = FileStorage()
s.add_user("ana", 10)
s.add_file_by("ana", "a", 5)
s.add_file_by("ana", "b", 5)
s.update_capacity_evicting("ana", 5)
```

- **Wrong output:** `["b"]`
- **Right output:** `["a"]`
- **Caught by:** `TestFileEdges.test_eviction_order`, `TestFileEdges.test_eviction_makes_room_for_a_decompression_and_frees_names` and `TestFileRandom.test_against_reference`.
- **Fix:**

```diff
-            key=lambda name: (self._files[name].stored_size, name),
-            reverse=True,
+            key=lambda name: (-self._files[name].stored_size, name),
```

- **Why an LLM makes this mistake:** "Largest first" maps directly to `reverse=True`, which is a very common pattern. The second half of the key looks correct when it is read alone. The same file ranks files correctly in `get_n_largest`, so the reader may assume that both orders are right.

**Bug 2:** `CloudStorage.backup_user`, line 319, saves a reference to the live dictionary.

- **What is wrong:** `user.backup = user.files` makes both names point to one dictionary. Every later upload or deletion also changes the backup. `restore_user` first drops the current files, and this empties the backup before it is read. After any backup, a restore therefore removes the user's files and brings nothing back.
- **Minimal input:**

```python
s = CloudStorage()
s.add_user("ana", 10)
s.add_file_by("ana", "a", 5)
s.backup_user("ana")
s.restore_user("ana")
s.get_file_size("a")
```

- **Wrong output:** `restore_user` returns `0`, and `get_file_size` returns `None`.
- **Right output:** `restore_user` returns `1`, and `get_file_size` returns `5`.
- **Caught by:** `TestCloudExamples.test_example_6_backup` and `TestCloudRandom.test_against_reference`. Five tests in `TestCloudEdges` also fail: `test_administrator_rules`, `test_backup_is_replaced_and_not_affected_by_later_changes`, `test_restore_after_merge`, `test_restore_replaces_a_same_name_file_gained_in_a_merge` and `test_restore_skips_administrator_name_and_can_retry`.
- **Fix:**

```diff
-        user.backup = user.files
+        user.backup = dict(user.files)
```

A shallow copy is enough, because the keys are strings and the values are integers. Copying inside `restore_user` alone is not a full fix, because uploads and deletions after the backup would still change it.

- **Why an LLM makes this mistake:** The line reads like the sentence "the backup is the user's files". `backup_user` also returns the right count, so a check of that method alone passes. The damage appears later, in another method.

**Bug 3:** `FileStorage.compress_file`, line 185, rounds through a float.

- **What is wrong:** `math.ceil(record.original_size / 2)` uses true division, which returns a float. A float holds 53 significant bits, so the half of a large odd size can lose its last digit before `ceil` sees it. The statement sets no upper limit on sizes, and it says that odd sizes round up. The smallest size that fails is `2**53 + 1`. A size such as `10**400` raises `OverflowError`.
- **Minimal input:**

```python
s = FileStorage()
s.add_file("big", 2**53 + 1)
s.compress_file("big")
```

- **Wrong output:** `4503599627370496`
- **Right output:** `4503599627370497`
- **Caught by:** silent: no existing test catches it. The largest size that the tests compress is `10**12`, and a float holds its half exactly.
- **Fix:** The import of `math` is unused after this change, so remove it too.

```diff
-        new_size = math.ceil(record.original_size / 2)
+        new_size = (record.original_size + 1) // 2
```

- **Missing test:** Add this method to `TestFileEdges`, where `self.s` is a new `FileStorage`.

```python
    def test_compression_is_exact_for_very_large_sizes(self):
        for size in (2**53 + 1, 10**18 + 1, 10**400 + 1):
            with self.subTest(bits=size.bit_length()):
                name = "f%d" % size.bit_length()
                self.s.add_file(name, size)
                self.assertEqual(self.s.compress_file(name), size // 2 + 1)
                self.assertEqual(self.s.decompress_file(name), size)
```

- **Why an LLM makes this mistake:** `math.ceil(x / 2)` is the most literal translation of "half, rounded up". It is right for every small example, so nothing prompts a second look. Python integers have no size limit, and this makes it easy to forget that `/` leaves the integers.

**Scoring:** Count one point for each bug that you found, proved with a failing input, and fixed.

- **3 of 3:** This is a strong result. You found the silent bug by reading, because the tests could not show it.
- **2 of 3:** This is a pass if both proofs were clear and you named large sizes as an untested area. Otherwise, practice asking which inputs the tests never try.
- **1 of 3:** Read the candidate again next to the assumptions list, and check each rule against one line of code.
- **0 of 3:** Solve the question yourself first, and then repeat the card.

Take off half a point for a fix without a failing input. Take off half a point for each reported problem that is not a real one. For example, `restore_user` has no capacity check, and that is correct because no method of `CloudStorage` lowers a capacity.
