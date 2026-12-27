# g011 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent.

**Bug 1:** `total_size_shared`, lines 70 to 75. The visited check runs only for directories. A file reached through two hard links is added once per link, so the walk counts shared disk space twice. The cycle part still works, because directories are deduplicated, and that makes the bug easy to miss.

- Input: `shared = File(100)`, then `total_size_shared(Dir(Dir(shared), Dir(shared), File(1)))`.
- Wrong output: `201`.
- Right output: `101`, because `question.md` says a file reachable through two hard links is counted once.
- Caught by: `TestTree.test_hard_link_shared_and_cycle`.

```
-        if isinstance(current, File):
-            total += current.size
-            continue
-        if id(current) in visited:
-            continue
-        visited.add(id(current))
+        if id(current) in visited:
+            continue
+        visited.add(id(current))
+        if isinstance(current, File):
+            total += current.size
+            continue
         stack.extend(current.children)
```

- Why an LLM makes it: Most cycle-detection code it has seen keys the visited set on graph vertices that have outgoing edges. A file has no children, so the model treats the visited set as a cycle guard only. It forgets that the variant also asks to deduplicate shared leaves.

**Bug 2:** `CachedFileSystem.resize_file`, lines 266 and 267. The method writes the new size before it computes the delta. The delta is then `new_size - new_size`, which is always 0. `_propagate` stops at once when the delta is 0, so no ancestor total changes. The file's own total is right, so a spot check on the file looks fine.

- Input: `fs = CachedFileSystem("/")`, `fs.add_file("a", "/", 10)`, `fs.resize_file("a", 1)`, then `fs.size("/")`.
- Wrong output: `10`.
- Right output: `1`.
- Caught by: `TestCache.test_example_and_updates`, `TestCache.test_randomized_ops_vs_recompute` and `TestAdversarial.test_cache_remove_then_readd_same_id`.

```
-        self.total[eid] = new_size
-        delta = new_size - self.total[eid]
+        delta = new_size - self.total[eid]
+        self.total[eid] = new_size
         self._propagate(self.parent[eid], delta)
```

- Why an LLM makes it: The model writes the "update the record" line first because it reads as the main action, and then derives the side effect from the record it just overwrote. Stale-state ordering bugs like this look correct line by line, and the `while delta` guard in `_propagate` hides the failure because nothing crashes.

**Bug 3:** `validate_file_system`, lines 169 and 171. The child-count check uses `<` where the rule needs `!=`. A directory line with more tokens than its declared count `k` is accepted, and the slice `parts[3 : 3 + number]` silently drops the extra tokens. Those tokens could be child ids that do not exist, so the check also skips the "every child exists" rule for them.

- Input: `validate_file_system(["r D 1 a junk", "a F 1"])`.
- Wrong output: `(True, "ok")`.
- Right output: `(False, "child count mismatch for r")`, because the line declares 1 child and lists 2.
- Caught by: no existing test, so the bug is silent. The only count test, `["r D 2 a"]`, lists too few children, and the `<` check still rejects that case.

```
-            if number < 0 or len(parts) < 3 + number:
+            if number < 0 or len(parts) != 3 + number:
                 return False, f"child count mismatch for {eid}"
-            entities[eid] = ("D", 0, parts[3 : 3 + number])
+            entities[eid] = ("D", 0, parts[3:])
```

- Missing test: Add this method to `TestValidity`.

```python
    def test_rejects_extra_children_beyond_count(self):
        ok, reason = validate_file_system(["r D 1 a junk", "a F 1"])
        self.assertFalse(ok, reason)
        ok, reason = validate_file_system(["r D 0 a"])
        self.assertFalse(ok, reason)
```

- Both assertions fail on the candidate and pass on `solution.py`. The second list has no other defect, so only the child-count rule can reject it.
- Why an LLM makes it: The model copies the tolerant slicing from `parse_entities`, which only guards against too few children. In a validator, every mismatch must be rejected, so the parser's bound is the wrong rule here. Tests usually cover only the "too few" side, so the one-sided check survives.

**Scoring:**

- Finding a bug earns 1 point, proving it with a minimal input and both outputs earns 1 point, and a correct minimal fix earns 1 point. That gives 9 points for the three bugs.
- Bug 3 earns 1 extra point for a new test that fails on the candidate and passes on the fix, so the maximum is 10.
- A score of 9 or 10 is a strong hire signal. A score of 6 to 8 is a hire signal if the candidate found Bug 3 or explained clearly why the passing tests did not cover the validity rules. A score of 5 or less is a no-hire signal.
- Subtract 1 point for any "fix" that breaks a test that passed before, such as removing the visited set from `total_size_shared`, which makes the cycle test hang.
