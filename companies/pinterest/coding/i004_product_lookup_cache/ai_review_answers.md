# i004 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `InMemoryCache.get`, line 81. The code keeps an entry alive at its exact deadline.

- **What is wrong:** The check is `self._clock() > entry.expires_at`. The assumptions say that an entry is dead when its age equals the TTL, so the comparison must include the deadline.
- **Minimal input:** Use a clock that you control.

```python
now = [0.0]
cache = InMemoryCache(lambda: now[0])
cache.set("k", Product("p1", "old"), ttl_seconds=10)
now[0] = 10.0
print(cache.get("k"))
```

- **Wrong output:** `Product(product_id='p1', name='old')`
- **Right output:** `None`
- **Caught by:** `InMemoryCacheTests.test_expires_at_the_exact_deadline` and `InMemoryCacheTests.test_a_new_set_renews_and_a_read_does_not`. The TTL test on the services does not catch it, because that test uses its own fake cache.
- **Fix:**

```diff
-            if self._clock() > entry.expires_at:
+            if self._clock() >= entry.expires_at:
```

- **Why an LLM makes this mistake:** The phrase "expired when the time is past the deadline" maps naturally to `>`. Both forms appear in public code, and they differ at one instant only. The model picks the common reading and does not check the boundary sentence in the prompt.

**Bug 2:** `ConcurrentProductService._run_load`, line 234. A finished load removes whatever load is registered under its key, even when that load belongs to another caller.

- **What is wrong:** An update cancels load A and removes it from `_loads`. A later lookup then registers load B under the same key. When A finishes, `self._loads.pop(key, None)` removes B. The next lookup finds no load and starts a third one, so the promise of one repository call is broken. A second effect is worse. An update that runs now cannot find B, so it cannot cancel it. B may then store an old row after the update has returned.
- **Minimal input:** The product is `p1`, and each repository read pauses until it is released.

| Step | Event | `_loads` in the candidate | `_loads` when correct |
|---|---|---|---|
| 1 | Lookup A misses and reads the old row, then pauses | A | A |
| 2 | `update_product(new)` finishes | empty | empty |
| 3 | Lookup B misses and starts a load, then pauses | B | B |
| 4 | Lookup A finishes | empty | B |
| 5 | Lookup C misses while B is still running | C | B |

- **Wrong output:** Lookup C starts its own load, and the repository is read 3 times.
- **Right output:** Lookup C waits for B, and the repository is read 2 times.
- **Caught by:** `ConcurrentProductServiceTests.test_an_older_load_does_not_unregister_a_newer_one` catches it on every run. `ConcurrentProductServiceTests.test_no_lookup_goes_back_in_time_under_load` shows the old data. That second test depends on thread timing, so do not rely on it alone.
- **Fix:**

```diff
             with self._loads_lock:
-                self._loads.pop(key, None)
+                if self._loads.get(key) is load:
+                    del self._loads[key]
             load.done.set()
```

- **Why an LLM makes this mistake:** The usual single-flight recipe ends with exactly this `pop`, and it is correct there because nothing else removes an entry. Variant 1 adds cancellation, which lets two loads for one key overlap. The model joins two correct patterns and does not check the assumption that they share.

**Bug 3:** `ProductService.delete_product`, lines 132 and 133. A delete that raises leaves the cached copy in place. `ConcurrentProductService` inherits the same method.

- **What is wrong:** The invalidation runs only when the repository call succeeds. The assumptions say that the cached copy is removed when `save` or `delete` raises, because the write may have reached the database. `update_product` follows this rule, and `delete_product` does not.
- **Minimal input:** `p1` is in the cache. The repository deletes the row and then raises `TimeoutError`, because the reply was lost. The caller handles the error and calls `get_product("p1")`.
- **Wrong output:** `Product(product_id='p1', name='old')`. The deleted product is served until its TTL ends.
- **Right output:** `None`
- **Caught by:** silent: no existing test catches it. The suite has `test_save_that_commits_and_then_fails` for updates, and it has no matching test for deletes.
- **Fix:**

```diff
-        self._repository.delete(product_id)
-        self.invalidate_product(product_id)
+        try:
+            self._repository.delete(product_id)
+        finally:
+            self.invalidate_product(product_id)
```

- **Why an LLM makes this mistake:** The model handles the failure case in the first write method and then writes the second one from the normal path. The two methods look alike, so a reader assumes that they follow the same rule. The tests pass, so nothing prompts a second look.
- **Missing test:** Add this class to `test_solution.py`. It uses the fakes that are already there.

```python
class LostReplyTests(unittest.TestCase):
    def test_delete_that_commits_and_then_fails(self):
        class LostReplyRepository(FakeRepository):
            def delete(self, product_id):
                super().delete(product_id)
                raise TimeoutError("the reply was lost")

        for service_class in (ProductService, ConcurrentProductService):
            with self.subTest(service=service_class.__name__):
                service = service_class(LostReplyRepository(OLD), FakeCache())
                self.assertEqual(service.get_product("p1"), OLD)
                with self.assertRaises(TimeoutError):
                    service.delete_product("p1")
                self.assertIsNone(service.get_product("p1"))
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- **Find (1 point):** You named the line and the rule that it breaks.
- **Prove (1 point):** You gave a failing input with the wrong output and the right output. For Bug 2, a correct order of events counts.
- **Fix (1 point):** Your change is small, and all existing tests pass after it.

| Score | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and wrote a test for it. |
| 5 to 7 | This is a fair review. You probably relied on the failing tests, so practice comparing similar methods against the written rules. |
| 0 to 4 | Read the assumptions in `question.md` again, then repeat the card in a few days. |

Take away 1 point for each correct piece of code that you reported as a bug and changed. The double cancel in `_evict` and the second cache read in `_run_load` are both needed, and `solution.md` explains why.
