# a003 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 32 of the 37 existing tests. The five failures come from Bug 1 and Bug 2.

**Bug 1:** `TTLCache.put`, lines 243 and 244. A full cache evicts a live entry while an expired entry still holds a place.

- **What is wrong:** The contract says that expired entries give up their places first. The code goes straight to the least recently used node and never checks for expired entries. The live key is lost, and the expired key disappears later anyway.
- **Minimal input:** Use capacity 2 and a clock at 0. Call `put("live", 1)` and `put("dead", 2, ttl=5)`. Move the clock to 5 and call `put("new", 3)`.
- **Wrong output:** `keys_by_recency()` returns `["new"]`, and `get("live")` returns `-1`.
- **Right output:** `keys_by_recency()` returns `["new", "live"]`, and `get("live")` returns `1`.
- **Caught by:** `TTLTest.test_expired_entry_leaves_before_a_live_one` and `TTLTest.test_random_against_brute_force`.
- **Fix:** Purge first, and evict a live entry only if the cache is still full.

```diff
             if len(self._nodes) >= self._capacity:
+                self.purge_expired()
+            if len(self._nodes) >= self._capacity:
                 self._discard(self._order.last())
```

- **Why an LLM makes this mistake:** The eviction code is copied from the plain LRU class, where it is correct. The rule that joins capacity and expiry appears only in the assumptions, so a model can add TTL to the reads and leave the write path unchanged.

**Bug 2:** `IdleLRUCache.evict_if_idle`, line 195. An entry that has been idle for exactly `ttl` seconds stays in the cache.

- **What is wrong:** The contract removes every entry whose last use was at least `ttl` seconds ago, so a tie is removed. The comparison `> ttl` keeps the tie.
- **Minimal input:** Use capacity 1 and a clock at 0. Call `put("a", 1)`, move the clock to 10, and call `evict_if_idle(10)`.
- **Wrong output:** The call returns `[]`, and `"a"` is still stored.
- **Right output:** The call returns `["a"]`, and the cache is empty.
- **Caught by:** `IdleTest.test_exact_boundary_and_order`, `IdleTest.test_get_and_update_refresh_but_peek_does_not` and `IdleTest.test_random_against_brute_force`.
- **Fix:** Include the boundary.

```diff
-        while self._nodes and now - self._order.last().used_at > ttl:
+        while self._nodes and now - self._order.last().used_at >= ttl:
```

- **Why an LLM makes this mistake:** The phrase "idle for longer than the limit" is common in cache code, and it suggests a strict comparison. The TTL class in the same file uses the correct closed boundary, so the two classes disagree and the difference is easy to miss.

**Bug 3:** `TTLCache._schedule`, line 294. The heap compares the keys when two deadlines are equal, and the call crashes if those keys have no order.

- **What is wrong:** A heap record is `(expires_at, key, version)`. Python compares tuples from left to right, so equal deadlines lead to a comparison of the keys. The contract allows any hashable key, and hashable keys do not need to support `<`. The version is unique, so it must come before the key.
- **Minimal input:** Use capacity 2 and a clock at 0. Call `put("a", 1, ttl=5)` and then `put(1, 2, ttl=5)`.
- **Wrong output:** The second `put` raises `TypeError: '<' not supported between instances of 'int' and 'str'`. The entry is already in the dictionary at that point, so the failed call also changes the cache.
- **Right output:** The second `put` returns normally, and `keys_by_recency()` returns `[1, "a"]`.
- **Caught by:** silent: no existing test catches it. Every TTL test uses keys of one type that can be ordered, so a tie never fails.
- **Fix:** Put the unique version second, and update the two places that unpack a record.

```diff
-            heapq.heappush(self._deadlines, (expires_at, node.key, node.version))
+            heapq.heappush(self._deadlines, (expires_at, node.version, node.key))
```

```diff
-        _, key, version = record
+        _, version, key = record
```

```diff
-                self._discard(self._nodes[record[1]])
+                self._discard(self._nodes[record[2]])
```

The type hints on lines 217 and 297 should change to `tuple[float, int, Hashable]` as well.

- **Why an LLM makes this mistake:** The tuple `(priority, item)` is the most common heap pattern in example code, and those examples use strings or integers as items. The crash needs two equal deadlines and two keys without an order, so quick checks rarely show it.

**Missing test:** This method goes in `TTLTest`, which already creates `self.clock`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate.

```python
    def test_equal_deadlines_with_keys_that_have_no_order(self):
        cache = TTLCache(3, self.clock)
        cache.put("a", 1, ttl=5)
        cache.put(1, 2, ttl=5)
        cache.put(None, 3, ttl=5)
        self.assertEqual(cache.keys_by_recency(), [None, 1, "a"])
        self.clock.now = 5
        self.assertEqual(cache.purge_expired(), 3)
        self.assertEqual(len(cache), 0)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
