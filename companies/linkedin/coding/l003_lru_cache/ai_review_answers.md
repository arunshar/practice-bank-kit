# l003 AI review card: answer key

There are 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `TTLCache._is_expired`, line 191. An entry stays alive at its exact deadline.

- **What is wrong:** Assumption 6 says that an entry written at time $t$ with a TTL of $d$ is live before $t + d$ and expired at exactly $t + d$. The live interval is half-open. The code uses `now > expires_at`, which makes the interval closed. The helper serves `get`, `key in cache` and the cleanup step, so all of them are wrong in the same way.
- **Minimal input:** Use a fake clock and `TTLCache(2, default_ttl=10)`. Call `put(1, 100)` at time 0 and `get(1)` at time 10.
- **Wrong output:** 100.
- **Right output:** -1.
- **Second effect:** A dead entry can push out a live one. With a capacity of 2, call `put(1, 1)` and then `put(2, 2, ttl=5)` at time 0. Then call `put(3, 3)` at time 5. The code evicts key 1, which never expires, and keeps key 2.
- **Caught by:** `TTLTest.test_example_expiry_at_the_exact_deadline` is the most direct test. Eight other tests in `TTLTest` and `ThreadSafeTest.test_wraps_the_expiring_cache` also fail.
- **Fix:**

```diff
-        return now > expires_at
+        return now >= expires_at
```

- **Why an LLM makes this mistake:** The sentence "it expires after 10 seconds" reads like `now > deadline`. Both comparisons are common in real code, and the model picks one without stating the rule for the boundary.

**Bug 2:** `ThreadSafeCache.__len__`, line 299, and `ThreadSafeCache.__contains__`, line 303. These methods call the wrapped cache without the lock.

- **What is wrong:** Every public call must hold the lock. The two methods look like harmless reads. However, `len` on a `TTLCache` removes expired entries, so it changes the heap, the list and the map. It can run in the middle of a `put` from another thread and damage the links. Both methods share one cause, so they count as one bug.
- **Minimal input:** This script stops a `put` inside the wrapped cache and then calls `len` from another thread.

```python
import threading
from solution import ThreadSafeCache, TTLCache

inside, release = threading.Event(), threading.Event()

def clock():
    if threading.current_thread().name == "writer":
        inside.set()
        release.wait()
    return 0

cache = ThreadSafeCache(TTLCache(2, clock=clock))
writer = threading.Thread(target=cache.put, args=(1, 1), name="writer")
reader = threading.Thread(target=lambda: len(cache))
writer.start()
inside.wait()
reader.start()
reader.join(timeout=0.5)
print("len waited for put:", reader.is_alive())
release.set()
writer.join()
reader.join()
```

- **Wrong output:** `len waited for put: False`.
- **Right output:** `len waited for put: True`.
- **How to run it:** Save the script outside the repo beside a copy of `ai_candidate.py` that is named `solution.py`.
- **Caught by:** `ThreadSafeTest.test_no_two_calls_overlap`, in its `len` and `contains` subtests.
- **Fix:**

```diff
     def __len__(self) -> int:
         """Return the number of keys in the wrapped cache."""
-        return len(self._cache)
+        with self._lock:
+            return len(self._cache)

     def __contains__(self, key: Hashable) -> bool:
         """Return whether the wrapped cache holds key."""
-        return key in self._cache
+        with self._lock:
+            return key in self._cache
```

- **Why an LLM makes this mistake:** The model locks the methods that the prompt names, which are `get` and `put`. It treats size and membership as simple dictionary reads. That is true for the base cache, but the wrapper must also hold the expiring one.

**Bug 3:** `TTLCache._trim_heap`, line 245. The heap is rebuilt too often, so one `put` can cost $O(C)$ time for a capacity of $C$.

- **What is wrong:** The rebuild runs when the heap holds more than $C$ records, and it leaves up to $C$ records behind. When the cache is full of entries that have a TTL, the next `put` pushes one record and starts another rebuild. A run of $n$ writes then costs $O(nC)$ time. The results stay correct, and the memory stays small. The defect is the time per call, because the Constraints section asks for $O(1)$ on average. The heap itself needs $O(\log C)$ per `put`, and you should say that aloud as a known trade-off.
- **Minimal input:** Use `TTLCache(1000, default_ttl=100)` with a clock that always returns 0. Write keys 0 to 999, and then write the same keys again. Count the calls to `heapq.heapify`.
- **Wrong output:** The second pass makes 1000 rebuilds and scans 1,000,000 entries.
- **Right output:** The second pass makes 0 rebuilds. After that, a rebuild happens at most once in every $C + 1$ writes.
- **Caught by:** silent: no existing test catches it. `BasicTest.test_large_run_is_fast` measures only `LRUCache`, and the expiry tests use a capacity of 5 or less.
- **Fix:**

```diff
-        if len(self._expiry_heap) > self._capacity:
+        if len(self._expiry_heap) > 2 * self._capacity:
```

- **Why the fix works:** A rebuild leaves at most $C$ records, so more than $C$ pushes must happen before the next one. The rebuild cost of $O(C)$ is then spread over those writes, which gives $O(1)$ amortized time for rebuilds.
- **Why an LLM makes this mistake:** The limit "at most one record per key" sounds natural, and the docstring about outdated records looks convincing. The model does not work out how many writes separate two rebuilds. Small examples never show the cost.
- **Test that catches it:** Add this method to `TTLTest`. The buggy code needs several seconds, and the fixed code needs a few hundredths of a second at most.

```python
    def test_rewrites_of_a_full_cache_are_fast(self):
        size = 6000
        cache = TTLCache(size, default_ttl=100, clock=self.clock)
        for key in range(size):
            cache.put(key, key)
        start = time.perf_counter()
        for key in range(size):
            cache.put(key, -key)
        self.assertLess(time.perf_counter() - start, 1)
        self.assertEqual(len(cache), size)
```

**Scoring:** Give yourself up to 3 points for each bug, for a total of 9.

- Take 1 point when you name the correct function and the broken rule.
- Take 1 point when you show a failing input with the wrong output and the right output. For bug 3, a timing or a count of rebuilds is valid proof.
- Take 1 point when your fix is correct and small, and you name the missing or existing test.
- A total of 8 or 9 is a strong result. It means that you found the silent bug by checking the complexity.
- A total of 5 to 7 is a fair result. You probably relied on the failing tests, so practice reading for complexity and shared state.
- A total below 5 means that you should repeat the card after you study `solution.md`.
- Subtract 1 point for each correct piece of code that you report as a bug or break with a fix.
