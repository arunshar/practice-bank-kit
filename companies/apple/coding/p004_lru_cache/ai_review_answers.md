# p004 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `ExactLowWriteCache._flush`, line 133, applies the buffered hits in the wrong order.

- **What is wrong:** `dict.fromkeys(self._pending)` keeps the first position of each repeated node. Recency depends on the last use, so a key that was hit early and again late is placed too far toward the old end. The next `put` can then drop the wrong key, and the class no longer matches `LRUCache`.
- **Minimal input:** Use `ExactLowWriteCache(2, 10)` with the calls put(1, 1), put(2, 2), get(1), get(2), get(1), put(3, 3), and then get 1, 2 and 3.
- **Wrong output:** The last three reads give -1, 2, 3.
- **Right output:** The last three reads give 1, -1, 3, because key 1 was used after key 2.
- **Caught by:** `test_exact_version_with_every_hit_unapplied_until_a_put` and `test_exact_version_matches_lru` catch it.
- **Fix:**

```diff
-        for node in dict.fromkeys(self._pending):
+        for node in reversed(dict.fromkeys(reversed(self._pending))):
```

- **Why an LLM makes it:** `dict.fromkeys` is the common Python idiom for removing duplicates while keeping order. The model uses it without asking which copy of a duplicate must survive.

**Bug 2:** `PartitionedCache.__init__`, lines 268 and 269, gives every part the rounded-up capacity.

- **What is wrong:** The rule gives part `i` a size of `capacity // parts`, plus one more only when `i < capacity % parts`. The candidate rounds up for all parts, so the whole cache can hold more than `capacity` pairs whenever `parts` does not divide `capacity`.
- **Minimal input:** Use `PartitionedCache(3, 2)` with put(0, 0), put(1, 1), put(2, 2), put(3, 3), and then read `len` and get(1).
- **Wrong output:** The length is 4, and get(1) gives 1.
- **Right output:** The length is 3, and get(1) gives -1. Part 1 holds one pair, so put(3, 3) drops key 1.
- **Caught by:** `test_single_thread_behavior` and `test_mixed_load` catch it. `test_part_can_evict_while_another_has_room` misses it, because 2 parts divide a capacity of 4 exactly.
- **Fix:**

```diff
-        part_capacity = (capacity + parts - 1) // parts
-        self._parts = [ThreadSafeLRUCache(part_capacity) for _ in range(parts)]
+        share, extra = divmod(capacity, parts)
+        self._parts = [ThreadSafeLRUCache(share + (i < extra)) for i in range(parts)]
```

- **Why an LLM makes it:** Rounding up is a common way to size shards, because it ensures that no shard is empty. The model copies that pattern and ignores the exact rule for the remainder.

**Bug 3:** `IntervalLowWriteCache.put`, line 173, advances the clock before the input is checked.

- **What is wrong:** The method adds one to `self._tick` and then relies on `super().put` to reject bad input. A rejected `put` raises `ValueError`, but the extra tick stays. The statement says that bad input changes nothing. A later hit can then look older than it is, refresh its key too early and change which key is dropped.
- **Minimal input:** Use `IntervalLowWriteCache(2, 3)` with put(1, 1), put(2, 2), a rejected put(-1, 0), get(1), put(3, 3), and then get 1 and 2.
- **Wrong output:** `recency_moves` is 1 after get(1), and the last two reads give 1, -1.
- **Right output:** `recency_moves` is 0 after get(1), and the last two reads give -1, 2. The hit comes two ticks after the refresh of key 1, and the gap is 3.
- **Caught by:** This bug is silent: no existing test catches it. `test_bad_keys_and_values_change_nothing` checks only the length and one stored value, so it never sees the clock.
- **Fix:**

```diff
+        _require_int("key", key, 0)
+        _require_int("value", value, 0)
         self._tick += 1
         super().put(key, value)
```

- **Why an LLM makes it:** The parent class already validates its input, so repeating the checks looks redundant. The model does not notice that the child class changes its own state before the parent runs. The `get` method in the same class has the correct order, and that makes the `put` method easy to skip.

This test belongs in `TestFewerWrites`, and it catches Bug 3:

```python
    def test_rejected_put_does_not_advance_the_tick(self):
        cache = IntervalLowWriteCache(2, 3)
        cache.put(1, 1)  # tick 1
        cache.put(2, 2)  # tick 2
        for bad_key, bad_value in ((-1, 0), (1, -1)):
            with self.assertRaises(ValueError):
                cache.put(bad_key, bad_value)
        self.assertEqual(cache.get(1), 1)  # tick 3, two ticks after the refresh
        self.assertEqual(cache.recency_moves, 0)
        cache.put(3, 3)
        self.assertEqual([cache.get(k) for k in (1, 2, 3)], [-1, 2, 3])
```

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug, which the tests do not show. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Compare each class with its rule before you run the tests. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. Someone who only follows the failing tests can score at most 6.
