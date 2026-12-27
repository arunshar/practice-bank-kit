# b003 AI review card: answer key

Read this file only after your 30 minutes are over. The line numbers refer to the original `ai_candidate.py`. The unfixed candidate passes 38 of the 48 existing tests.

**Bug 1:** An entry survives the clean-up at its exact expiry time (`TTLCache._remove_expired`, line 196).

- **What is wrong:** An entry with expiry time $e$ is live while $\text{now} < e$, so it is dead at exactly $e$. `get` follows this rule. The clean-up loop uses `<`, so it leaves an entry whose expiry time equals the current time. As a result, `len` and `items()` still report a dead entry. A `put` into a full cache can also evict a live key while the dead one stays.
- **Minimal input:** Use `TTLCache(1, 5, clock)`. Call `put(1, 1)` at time 0, and then call `items()` at time 5.
- **Wrong output:** `[(1, 1)]`
- **Right output:** `[]`
- **Input that loses a live key:** Use `TTLCache(2, 100, clock)`. At time 0, call `put(1, 1)` and `put(2, 2, ttl=5)`. At time 5, call `put(3, 3)` and then `items()`. The candidate returns `[(2, 2), (3, 3)]`, and the right answer is `[(1, 1), (3, 3)]`.
- **Caught by:** `ExpiryTest.test_expired_entry_leaves_before_a_live_one` is the clearest test. Six other tests in `ExpiryTest` also fail because of this bug:
  - `test_clock_that_steps_back_does_not_revive_or_reorder`
  - `test_many_updates_of_few_keys`
  - `test_quiet_key_still_expires_after_many_updates_elsewhere`
  - `test_random_mixed_lifetimes`
  - `test_same_key_written_twice_at_one_instant`
  - `test_shorter_then_longer_lifetime_on_one_key`
- **Fix:**

```diff
-        while self._heap and self._heap[0][0] < now:
+        while self._heap and self._heap[0][0] <= now:
```

- **Why an LLM makes this mistake:** The expiry rule appears in two places, and the model writes each comparison from local habit. "Expired" reads naturally as "earlier than now", so `<` looks right. `get` uses the opposite operand order, which hides the mismatch.

**Bug 2:** The lowest use count rises while other keys still have the old count (`LFUCache._record_use`, lines 321 and 322).

- **What is wrong:** The lowest count may rise only when the bucket for that count has become empty. The candidate raises it whenever the used key had the lowest count. Other keys can still sit in that bucket, so the next eviction looks in a higher bucket and removes a key that was used more often.
- **Minimal input:** Use `LFUCache(2)`. Call `put(1, 1)`, `put(2, 2)`, `get(1)` and `put(3, 3)`. Then call `get(1)` and `get(2)`.
- **Wrong output:** `get(1)` returns `-1`, and `get(2)` returns `2`.
- **Right output:** `get(1)` returns `1`, and `get(2)` returns `-1`. Key 2 has count 1 and key 1 has count 2, so key 2 must leave.
- **Caught by:** Three tests in `LFUCacheTest` fail because of this bug:
  - `test_lowest_count_leaves_and_recency_breaks_the_tie`
  - `test_update_counts_as_a_use`
  - `test_random_against_brute_force`
- **Fix:**

```diff
         if not bucket:
             del self._buckets[count]
-        if count == self._min_count:
-            self._min_count = count + 1
+            if count == self._min_count:
+                self._min_count = count + 1
```

- **Why an LLM makes this mistake:** The usual code joins two conditions, which are "the bucket is empty" and "this was the lowest count". The model splits them into two neat `if` statements and loses the link between them. Nothing crashes, because the higher bucket always holds the key that was just used.

**Bug 3:** The ring shrinks too early, so a push and a pop at the boundary copy every item (`IndexedDeque._release_slots`, line 398).

- **What is wrong:** The buffer doubles when it is full, and the candidate halves it as soon as it is half full. After that halving, the buffer is exactly full again, so the next push must double it. A pop and a push that alternate at this size each copy all the items. The cost is $O(n)$ for each call, and the statement promises $O(1)$ amortized time. The returned values are all correct.
- **Minimal input:** Push 9 items with `rpush`, so the ring grows from 8 to 16 slots. Then repeat `rpop()` and `rpush(x)` 100 times.
- **Wrong output:** The 200 calls copy 1,600 items, which is 8 for each call. With 16,385 items and 1,000 repeats, the candidate copies 32,768,000 items.
- **Right output:** The calls copy 0 items in both cases.
- **Caught by:** This bug is silent: no existing test catches it. `test_many_pushes_stay_cheap` does all its pushes before its pops, so each resize is paid for by many calls. `test_random_against_deque` checks only values, and its lists are short.
- **Fix:**

```diff
         half = len(self._buffer) // 2
-        if half >= self._MIN_SLOTS and self._size <= half:
+        if half >= self._MIN_SLOTS and self._size <= len(self._buffer) // 4:
             self._resize(half)
```

- **Why an LLM makes this mistake:** Halving at one half looks like the mirror image of doubling when full. The docstring repeats the standard $O(1)$ amortized claim, and the model does not check it against a mixed sequence of calls.

This test method catches the silent bug. Add it to `IndexedDequeTest`, which already has the imports that it needs.

```python
    def test_push_and_pop_at_a_full_ring_copy_nothing(self):
        # The ring doubles on the last push. One pop must not halve it again.
        items = IndexedDeque()
        for step in range(2 ** 14 + 1):
            items.rpush(step)
        tracemalloc.start()
        try:
            for step in range(20):
                items.rpop()
                items.rpush(step)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 20_000)  # One copy of the ring needs over 100,000 bytes.
```

The test measures memory because a resize must allocate a new ring, and this check does not depend on the speed of the machine. The peak was about 661,000 bytes with the bug and 0 bytes after the fix.

**Scoring:** Give up to 3 points for each bug, for a total of 9. Award 1 point for naming the broken rule and the place, 1 point for a failing input with the wrong and right results, and 1 point for a correct small fix.

- **8 or 9 points:** This is a strong result. You found the silent bug, and you checked the complexity claim as well as the answers.
- **5 to 7 points:** This is a passing result. You probably fixed the two bugs that the tests show, and you missed all or part of the silent one.
- **0 to 4 points:** Practice more. Start from the first failing test, reduce it to the shortest input, and compare each comparison and counter with the rule in the statement.

Add 1 bonus point if you said which test was missing, namely alternating pushes and pops at a resize boundary. Take away 1 point for each correct piece of code that you reported as a bug and could not support with a failing input.
