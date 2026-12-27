# s001 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `TTLCache.put`, lines 201 and 202.

- **What is wrong:** When the cache is full, the code removes the least recently used entry at once. It never checks whether some other entry has already expired. The statement says that an expired entry must never cause the removal of a live one, so the expired entries have to leave first.
- **Minimal input:** Use `TTLCache(2, 100, clock)`. At time 0, call `put(1, 1)` and `put(2, 2, ttl=5)`. At time 5, call `put(3, 3)` and then `items()`.
- **Wrong output:** `items()` returns `[(3, 3)]`. The live key 1 was removed, and the expired key 2 held its slot until `items()` cleaned up.
- **Right output:** `items()` returns `[(1, 1), (3, 3)]`.
- **Caught by:** `ExpiryTest.test_expired_entry_leaves_before_a_live_one` and `ExpiryTest.test_random_mixed_lifetimes`.
- **Fix:**

```diff
             if len(self._nodes) == self.capacity:
+                self._purge(now)
+            if len(self._nodes) == self.capacity:
                 self._drop(self._order.oldest())
```

- **Why an LLM makes this mistake:** The model copies the eviction step from the plain LRU cache and adds the expiry check to `get`, where most examples show it. The rule about live entries joins two features, and each feature looks complete when it is read alone.

**Bug 2:** `LFUCache.put`, lines 339 to 346.

- **What is wrong:** The code inserts the new key first and removes a victim afterward. The new key has count 1, so it is itself the victim whenever every older key has a count above 1. The statement says that the removal happens before the new key goes in.
- **Minimal input:** Use `LFUCache(1)`. Call `put(1, 1)`, `get(1)`, `put(2, 2)` and then `get(2)`.
- **Wrong output:** `get(2)` returns -1, and key 1 is still in the cache. A full cache of keys that were used twice can never accept a new key.
- **Right output:** `get(2)` returns 2, and key 1 is gone.
- **Caught by:** `LFUCacheTest.test_lowest_count_leaves_and_recency_breaks_the_tie`, `LFUCacheTest.test_lowest_count_can_be_far_above_one`, `LFUCacheTest.test_count_is_forgotten_after_eviction` and `LFUCacheTest.test_random_against_brute_force`.
- **Fix:**

```diff
+        if len(self._nodes) == self.capacity:
+            victim = self._buckets[self._min_count].oldest()
+            self._remove_from_bucket(victim)
+            del self._nodes[victim.key]
         node = _Node(key, value)
         self._nodes[key] = node
         self._add_to_bucket(node)
         self._min_count = 1
-        if len(self._nodes) > self.capacity:
-            victim = self._buckets[self._min_count].oldest()
-            self._remove_from_bucket(victim)
-            del self._nodes[victim.key]
```

- **Why an LLM makes this mistake:** "Insert, then trim if the size is over capacity" is a common and correct pattern for a plain LRU cache, because the new key is the most recent one there. The model carries the pattern over to LFU, where the new key has the lowest count.

**Bug 3:** `LockedLRUCache.items`, line 410.

- **What is wrong:** The method walks the linked list without holding the lock. Another thread can be in the middle of a `put`, when the old entry is already unlinked and the new one is not linked yet. The walk then returns a state that the cache never had between two calls. It can also stand on a node that gets unlinked, whose `next` is `None`, and then it raises `AttributeError`.
- **Minimal input:** Use `LockedLRUCache(2)` that holds keys 1 and 2. Thread A calls `put(3, 3)` and is paused just after it unlinks key 1. Thread B calls `items()` during the pause.
- **Wrong output:** Thread B gets `[(2, 2)]`, although the cache is full before and after the `put`.
- **Right output:** Thread B waits for the lock and gets `[(2, 2), (3, 3)]`.
- **Caught by:** silent: no existing test catches it. The existing tests call `items()` only after all threads have finished.
- **Fix:**

```diff
-        return self._cache.items()
+        with self._lock:
+            return self._cache.items()
```

- **Why an LLM makes this mistake:** The method only reads and it returns a copy, so it looks safe. The copy is built one node at a time, and that walk is the part that needs the lock. A single-threaded test cannot show the difference.
- **Test that catches it:** The key pauses the writer at a chosen moment, so the test does not depend on lucky timing. Add the method to `ThreadTest`, which already has the imports it needs.

```python
def test_items_never_shows_a_half_finished_put(self):
    cache = LockedLRUCache(2)
    seen = []
    readers = []

    class PausingKey(int):
        armed = False

        def __hash__(self):
            if PausingKey.armed:  # The writer is now removing this key.
                PausingKey.armed = False
                reader = threading.Thread(target=lambda: seen.append(cache.items()))
                readers.append(reader)
                reader.start()
                reader.join(timeout=0.2)  # A correct reader is still waiting.
            return int.__hash__(self)

    cache.put(PausingKey(1), 1)
    cache.put(2, 2)
    PausingKey.armed = True
    cache.put(3, 3)
    self.assertEqual(len(readers), 1)
    readers[0].join(timeout=5)
    self.assertEqual(seen, [[(2, 2), (3, 3)]])
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty lines and gives a concrete input with the wrong and the right result. For Bug 3, a clear order of steps for two threads counts as proof.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 1, dropping only the expired entry at the old end of the list is not enough, because an expired entry can sit anywhere in it. Give half a point for that.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. A likely false alarm is `StripedLRUCache.__len__`, which reads its parts one after another. Its docstring states that limit, and the statement does not ask for an exact count there.
