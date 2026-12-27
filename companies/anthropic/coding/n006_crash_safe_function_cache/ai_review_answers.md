# n006 AI review answers

The candidate has 3 planted bugs, and it fails 5 of the 39 existing tests. Bugs 1 and 2 are caught by those tests, and Bug 3 is silent. The line numbers refer to the original `ai_candidate.py`. In the examples, `same(x)` returns `x`.

**Bug 1:** `DurableLRU._recover`, lines 224 to 239. The loop stops at a cut or unreadable last record.

- **What is wrong:** The code drops the bad record from memory but leaves its bytes in the file. The next append joins those bytes, so a good new record becomes part of a damaged line. That record is lost at the next restart. If another record follows it, the damage sits in the middle of the file and the cache cannot open at all. Assumption 11 says that the file must be shortened.
- **Minimal input:** Use `DurableLRU(3, path)` and call `same(1)`. Append the bytes `{"op":"se` to the file, which stands for a crash during a write. Reopen the cache, call `same(2)`, and reopen it again.
- **Wrong output:** The recovered values are `[1]`. After one more call `same(3)`, the next restart raises `ValueError: corrupt record on line 2`.
- **Right output:** The recovered values are `[1, 2]`, and then `[1, 2, 3]`.
- **Caught by:** `test_cut_at_every_byte_then_keep_going`, `test_bad_last_line_is_dropped` and `test_random_crashes_match_a_cache_that_never_crashes`.
- **Why an LLM makes this mistake:** "Ignore the torn last record" is the common advice, and the code looks complete once the read succeeds. The damage appears only after a crash, a restart, a write and a second restart.

```diff
+        good_end = 0
         with open(self.file_path, "rb") as log:
             ...
                     break
+                good_end += len(line)
                 self._record_count += 1
+        if good_end < os.path.getsize(self.file_path):
+            with open(self.file_path, "r+b") as log:
+                log.truncate(good_end)
+                if self.sync:
+                    os.fsync(log.fileno())
         self._evict()
```

**Bug 2:** `DurableLRU._replay`, lines 247 to 249. The `set` branch does not move the key to the newest end.

- **What is wrong:** Assignment to a key that an `OrderedDict` already holds keeps its old place. A key can have two `set` records, because it can be evicted and then computed again. Replay trims only at the end, so the key is still present when its second `set` record arrives. `AccessLogLRU` suffers more, because it replays every hit as a `set`.
- **Minimal input:** Use `DurableLRU(2, path)` and call `same` with 1, 2, 3 and 1. Then reopen the cache.
- **Wrong output:** The recovered values are `[2, 3]`. The cache lost the newest entry and brought back an evicted one.
- **Right output:** The recovered values are `[3, 1]`, which is what memory held before the restart.
- **Caught by:** `test_one_record_per_access`, `test_last_written_value_wins` and `test_random_crashes_match_a_cache_that_never_crashes`. The first two tests use `AccessLogLRU`. Only the random test reaches the `DurableLRU` case above.
- **Why an LLM makes this mistake:** The two record names suggest that `set` means insert and `touch` means move. The model forgets that a `set` can arrive for a key that replay still holds. The method `call` does have the `move_to_end` after its assignment, so the gap is easy to miss.

```diff
             self._entries[key] = record["value"]
+            self._entries.move_to_end(key)
         elif record["op"] == "touch":
```

**Bug 3:** `_encode`, lines 32 to 66. The function tests types with `isinstance`, so it accepts subclasses of the supported types.

- **What is wrong:** Assumption 3 says that a subclass counts as another type and must raise `TypeError`. The candidate encodes a named tuple as a plain tuple, an `OrderedDict` as a plain dictionary, and an `IntEnum` member as a plain integer. Two different arguments then share one key, and the second call returns a wrong result. A durable cache also returns a different type on a hit than on the miss.
- **Minimal input:** Let `P = namedtuple("P", "x y")` and let `kind(v)` return `type(v).__name__`. On one `LRU(4)`, call `kind((1, 2))` and then `kind(P(1, 2))`.
- **Wrong output:** The second call returns `"tuple"`, which is the remembered result of the first call. The function itself would return `"P"`.
- **Right output:** The second call raises `TypeError` before `kind` runs.
- **Second example:** On a `DurableLRU`, let `point()` return `P(1, 2)`. The first call returns `P(x=1, y=2)` and the second call returns `(1, 2)`. The right behavior is a `TypeError` on the first call, with nothing stored.
- **Caught by:** silent: no existing test catches it. The existing tests try `object()` and a complex number, but they never try a subclass.
- **Why an LLM makes this mistake:** Style guides prefer `isinstance` to a comparison of types, and that is good advice for most code. A key or a storage codec is an exception, because a lost type gives a false match.

```diff
+_SUPPORTED = (type(None), bool, int, float, str, bytes, list, tuple, dict, set, frozenset)
+
+
 def _encode(value: Any, canonical: bool, depth: int = 0) -> Any:
     ...
+    if type(value) not in _SUPPORTED:
+        raise TypeError(f"unsupported type: {type(value).__name__}")
     if value is None or isinstance(value, (bool, float)):
```

This test method catches Bug 3. Add it to `DurableTests` in `test_solution.py`.

```python
def test_subclasses_are_unsupported(self):
    from collections import OrderedDict, namedtuple
    Point = namedtuple("Point", "x y")
    for bad in (Point(1, 2), OrderedDict(a=1), [Point(1, 2)]):
        with self.assertRaises(TypeError):
            LRU(2).call(self.same, bad)
    self.assertEqual(self.rec.runs, [])
    cache = self.make()
    with self.assertRaises(TypeError):
        cache.call(self.rec.make("point", lambda: Point(1, 2)))
    self.assertEqual(cache.items(), [])
```

**Missing tests:** The suite needs the subclass test above. It would also gain from a direct `DurableLRU` test of the calls 1, 2, 3, 1 with capacity 2, because only the random test covers that case now. Two tests, `test_same_key_in_every_process` and `test_process_that_really_dies`, start a child process that imports the real `solution.py`. They therefore say nothing about the candidate, and a strong reviewer notices this.

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the broken rule.
- Give 1 point for a failing input with both the expected and the actual output.
- Give 1 point for a correct and small fix.

| Total | Reading |
|---|---|
| 8 to 9 | This is a strong pass. The candidate found the silent bug by reading the statement. |
| 6 to 7 | This is a pass. The candidate proved and fixed both bugs that the tests catch. |
| 3 to 5 | This is borderline. The candidate followed the red tests but gave weak proofs or fixes. |
| 0 to 2 | This is a miss. Review the replay rules in `solution.md` and try again. |

Take away 1 point for each reported bug that is not real. A fix for Bug 1 that only skips the bad line again earns no fix point.
