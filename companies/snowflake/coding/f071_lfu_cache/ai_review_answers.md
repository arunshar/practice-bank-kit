# f071 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 55 of the 59 tests. The four failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `LFUCache._unlink`, lines 73 to 76, never deletes a bucket that has become empty.

- **What is wrong:** Each use moves a key to the next bucket and leaves the old bucket behind. One hot key that is read a million times leaves about a million empty `OrderedDict` objects. Memory then grows with the number of calls, but the question requires it to stay proportional to the number of stored keys. The return values stay correct, so only a memory check shows the problem. `resize` also becomes slower, because it sorts every count that was ever used.
- **Minimal input:** Build `c = LFUCache(2)`, run `c.put(1, 10)`, call `c.get(1)` 1,000 times, and then read `len(c._buckets)`.
- **Wrong output:** `1001`
- **Right output:** `1`
- **Caught by:** `TestLFUCache.test_memory_does_not_grow_with_the_number_of_uses`
- **Fix:**

```diff
         bucket = self._buckets[count]
         del bucket[key]
+        if not bucket:
+            del self._buckets[count]
```

- **Why an LLM makes this mistake:** `defaultdict` creates buckets without any visible code, so nothing in the text reminds the author to remove them. The eviction logic is correct without the cleanup, and most published examples test only return values.

**Bug 2:** `AdjustableLFUCache.resize`, lines 100 to 106, can leave `_min_count` pointing at an empty bucket while the cache is full.

- **What is wrong:** The loop stops as soon as the keys fit, and `_min_count` keeps the count of the last bucket that was visited. If the evictions emptied exactly that bucket, the cursor is stale. The cursor is also stale when `delete` emptied the lowest bucket and `resize` then makes the cache full without evicting anything. The next `put` of a new key looks for a victim in an empty bucket.
- **Minimal input:** Build `c = AdjustableLFUCache(2)`, then run `c.put(1, 10)`, `c.put(2, 20)`, `c.get(2)`, `c.resize(1)`, `c.put(3, 30)`.
- **Wrong output:** The last `put` raises `StopIteration`.
- **Right output:** The last `put` evicts key 2. After that, `c.get(2)` returns `-1` and `c.get(3)` returns `30`.
- **Caught by:** `TestAdjustableLFUCache.test_example_4`, `TestAdjustableLFUCache.test_delete_then_shrink_to_exactly_full` and `TestAdjustableLFUCache.test_random_with_delete_and_resize`
- **Fix:** Always walk to the first bucket that still holds a key, and leave the cursor there.

```diff
         for count in sorted(self._buckets):
-            if len(self._values) <= capacity:
-                break
             self._min_count = count
             bucket = self._buckets[count]
             while bucket and len(self._values) > capacity:
                 self._evict()
+            if bucket:
+                break
```

- **Why an LLM makes this mistake:** In the base class, every eviction is followed by an insertion that sets `_min_count` to 1, so a stale cursor is harmless. The model carries that argument over to `resize`, where no insertion follows. The early exit also looks like a sensible optimization.

**Bug 3:** `AdjustableLFUCache.delete`, lines 90 to 92, treats a stored value of `None` as a missing key.

- **What is wrong:** `pop(key, None)` returns `None` both for an absent key and for a key whose value is `None`. The question accepts any value, including `None`. For such a key, `delete` removes the value but returns `False`, and it leaves the key in `_counts` and in its bucket. A later eviction can choose this leftover key and fail.
- **Minimal input:** Build `c = AdjustableLFUCache(1)`, run `c.put(1, None)`, then call `c.delete(1)`.
- **Wrong output:** `False`. If you continue with `c.put(2, 20)` and `c.put(3, 30)`, the last call raises `KeyError: 1`.
- **Right output:** `True`. The two later calls succeed, and key 3 is the only key left.
- **Caught by:** silent: no existing test catches it. The tests store `None` only in a cache on which they never call `delete`.
- **Fix:**

```diff
-        value = self._values.pop(key, None)
-        if value is None:
+        if key not in self._values:
             return False
+        del self._values[key]
         self._unlink(key, self._counts.pop(key))
```

- **Why an LLM makes this mistake:** `pop(key, None)` followed by a `None` check is a common short form that saves one lookup. It is safe when the values are nodes or numbers, and this code stores the caller's raw values. `get` in the same file uses `key not in self._values`, so comparing the two methods exposes the bug.

This test catches Bug 3. Add it to `TestAdjustableLFUCache` in `test_solution.py`.

```python
def test_delete_key_whose_value_is_none(self):
    cache = AdjustableLFUCache(1)
    cache.put(1, None)
    self.assertTrue(cache.delete(1))
    self.assertFalse(cache.delete(1))
    cache.put(2, 20)
    cache.put(3, 30)
    self.assertEqual([cache.get(k) for k in (1, 2, 3)], [-1, -1, 30])
```

## Code that looks suspicious but is correct

- `_evict` reads the first key with `next(iter(bucket))`. This is constant time for an `OrderedDict`, because it keeps a linked list. A plain `dict` could be slow here.
- `delete` does not update `_min_count`. This is safe on its own, because the cache then has a free slot, and the insertion that fills it sets `_min_count` to 1.
- `_touch` raises `_min_count` by exactly one. The moved key itself now holds the lowest count, so no search is needed.
- `ThreadSafeLFUCache.get` takes the lock although it looks like a read. It changes the use count, so it needs the lock.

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
