# k004 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

**Bug 1:** `CloudStorage.decompress_file`, line 151. Decompression removes every `.compressed` in the name.

- **What is wrong:** `str.replace` removes all occurrences of the text, wherever they are. Assumption 10 says that decompression removes one ending only. The file gets a wrong name, so nobody can find it under the right one. The returned capacity is still correct, which hides the error.
- **Minimal input:**

```python
s = CloudStorage()
s.add_user("ana", 100)
s.add_file_by("ana", "a.compressed.b.compressed", 5)
s.decompress_file("ana", "a.compressed.b.compressed")   # 90 in both versions
s.get_file_size("a.compressed.b")
```

- **Wrong output:** `None`, because the file is now called `a.b`
- **Right output:** `10`
- **Caught by:** `test_only_the_last_ending_is_removed`. The randomized tests pass this bug, because their names never contain the ending twice.
- **Fix:**

```diff
-        original_name = file_name.replace(SUFFIX, "")
+        original_name = file_name[:-len(SUFFIX)]
```

- **Why an LLM makes this mistake:** `replace(ending, "")` is a common way to strip an ending in example code. The `endswith` check just above it makes the line look safe, although that check says nothing about the rest of the name.

**Bug 2:** `LeveledCloudStorage.find_file`, line 193. Files of equal size come out in descending order of name.

- **What is wrong:** `reverse=True` reverses the whole tuple `(size, name)`. The larger sizes come first, as they should, but tied names are reversed too. The statement asks for ascending names on a tie.
- **Minimal input:**

```python
s = LeveledCloudStorage()
s.add_file("a", 1)
s.add_file("b", 1)
s.find_file("", "")
```

- **Wrong output:** `["b(1)", "a(1)"]`
- **Right output:** `["a(1)", "b(1)"]`
- **Caught by:** `test_example_5_wider_version`, `test_search_rules` and `test_wider_version`.
- **Fix:**

```diff
-        matches.sort(reverse=True)
+        matches.sort(key=lambda match: (-match[0], match[1]))
```

- **Why an LLM makes this mistake:** "Largest first" leads directly to `reverse=True`. The second sort key has the opposite direction, and the short form cannot express that. The docstring only says "ordered by size and then by name", so it does not reveal the difference.

**Bug 3:** `CloudStorage.update_capacity`, lines 118 and 119. Each deletion scans all remaining files again.

- **What is wrong:** `min` looks at every file of the user, and the loop calls it once per deleted file. With $K$ files and $E$ deletions this costs $O(K(E+1))$, which is $O(K^2)$ when most files go. The results are correct. The statement asks for attention to performance, and the expected cost is $O(K + E \log K)$.
- **Minimal input:** One user has 2000 files, which is the stated limit, and the capacity drops to 0.

```python
s = CloudStorage()
s.add_user("ana", 2000)
for i in range(2000):
    s.add_file_by("ana", f"f{i}", 1)
s.update_capacity("ana", 0)
```

- **Wrong output:** The call returns the correct `2000`, but it hashes file names 2,005,000 times. A similar run with 2000 files of different sizes took about 160 ms on one laptop.
- **Right output:** The call returns `2000` with 6,000 hashes of file names. The similar run took about 1 ms with the heap.
- **Caught by:** silent: no existing test catches it. `test_largest_reported_scale` uses 2000 files, but it checks only the results and has no limit on the work.
- **Fix:** Add `import heapq` at the top, and build one heap before the loop.

```diff
+        if user.used <= new_capacity:
+            return 0
+        heap = [(-self._files[name].size, name) for name in user.files]
+        heapq.heapify(heap)
         deleted = 0
         while user.used > new_capacity:
-            largest = min(user.files, key=lambda name: (-self._files[name].size, name))
-            self._remove(largest)
+            self._remove(heapq.heappop(heap)[1])
             deleted += 1
```

The early return keeps a call that deletes nothing at $O(1)$. Sorting the names once is also a good fix, at $O(K \log K)$.

- **Why an LLM makes this mistake:** The statement says "deletes them one at a time, from the largest to the smallest", and the loop copies that sentence. The code is short and gives correct results, and the scan hides inside a call to `min`.
- **Missing test:** Add this class and this method to the test file. The method belongs in `TestCapacity`. It counts name lookups, so it does not depend on the speed of the machine. It fails on the candidate and passes after the fix.

```python
class CountingName(str):
    """A file name that counts how often it is hashed, once per dictionary or set lookup."""

    lookups = 0

    def __hash__(self):
        CountingName.lookups += 1
        return super().__hash__()

def test_mass_deletion_does_not_rescan_the_files(self):
    s = CloudStorage()
    s.add_user("ana", 2000)
    for i in range(2000):
        s.add_file_by("ana", CountingName(f"f{i}"), 1)
    CountingName.lookups = 0
    self.assertEqual(s.update_capacity("ana", 0), 2000)
    self.assertLess(CountingName.lookups, 20 * 2000)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output. For Bug 3, an input size with a count or a time for both versions is enough.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions and the constraints first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
