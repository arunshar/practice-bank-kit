# m024 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

The examples for bugs 1 and 3 use this helper, which runs one function in a new thread and waits for it:

```python
def in_thread(work):
    t = threading.Thread(target=work)
    t.start()
    t.join()
```

**Bug 1:** `ConcurrentTallyService.query`, line 183. Expired events come back when they sit in a quiet shard.

- **What is wrong:** Each shard drops old buckets by its own newest bucket. The rule in `question.md` uses the newest bucket of the whole service. A shard whose thread stopped writing never moves forward, so it still counts buckets that the service should have forgotten.
- **Minimal input:**

```python
s = ConcurrentTallyService(1, 5, parallelism=2)
in_thread(lambda: s.bump(10))      # first shard
in_thread(lambda: s.bump(15))      # second shard, buckets 11 to 15 are retained
s.query(0, 100)
```

- **Wrong output:** `2`
- **Right output:** `1`. `BoundedTallyService(1, 5)` also returns `1` for the same events.
- **Caught by:** `test_events_of_other_threads_expire` is the direct test. `test_random_with_one_thread_per_event` also fails.
- **Fix:**

```diff
         try:
+            newest = [shard.newest for shard in self._shards if shard.newest is not None]
+            if not newest:
+                return 0
+            low = max(low, max(newest) - self._bucket_count + 1)
             return sum(shard.count(low, high) for shard in self._shards)
```

- **Why an LLM makes this mistake:** "Split the state and add up the parts" is a common pattern, and it is right for plain counters. The shard class already limits the range to its own retained buckets, so the expiry rule looks finished. With one thread the answers are always right.

**Bug 2:** `CounterService.bump`, line 219. An event that is exactly one full cycle old erases the newest minute.

- **What is wrong:** The array has `_size` slots, so minutes `newest - _size` and `newest` share one slot. The guard uses `<`, so it lets the older minute through. The slot then holds a different minute, and the code resets its count to 0. The late event is useless to every allowed query, and it destroys real data.
- **Minimal input:**

```python
now = [7200]                       # 2:00
s = CounterService(lambda: now[0], max_skew_minutes=0)
s.bump()
now[0] = 3600                      # 1:00, exactly 60 minutes earlier
s.bump()
now[0] = 7200
s.query()
```

- **Wrong output:** `0`
- **Right output:** `1`
- **Caught by:** `test_slot_reuse` is the direct test. `test_late_event_at_the_oldest_useful_minute` and `TestCounter.test_random` also fail.
- **Fix:**

```diff
-            if minute < self._newest - self._size:
+            if minute <= self._newest - self._size:
                 return
```

- **Why an LLM makes this mistake:** "Older than the array covers" sounds like a strict comparison. The array covers minutes `newest - _size + 1` to `newest`, so the first minute outside it is `newest - _size` itself. The bucket version in `_RunningTotals.add` uses `<=` for the same rule, and comparing the two shows the difference.

**Bug 3:** `ConcurrentTallyService`, line 141. All instances share one record of which shard a thread uses.

- **What is wrong:** `_thread_state` is a class attribute, so there is one `threading.local()` for every service in the process. A thread gets its shard number from the first service that it writes to, and it then uses that number in every other service. If the other service has fewer shards, the index is out of range. If the index is valid, the answers stay right, but the second service no longer spreads its writers in turn.
- **Minimal input:**

```python
first = ConcurrentTallyService(1, 10, parallelism=2)
second = ConcurrentTallyService(1, 10, parallelism=1)
in_thread(lambda: first.bump(1))   # this thread takes shard 0 of first

def use_both():
    first.bump(1)                  # this thread takes shard 1 of first
    second.bump(1)

in_thread(use_both)
second.query(0, 9)
```

- **Wrong output:** `second.bump(1)` raises `IndexError: list index out of range` in its thread, and the query returns `0`.
- **Right output:** No error is raised, and the query returns `1`.
- **Caught by:** silent: no existing test catches it. Every worker thread in the tests writes to one service only. The main thread writes to many services, but it always holds shard 0, which exists in all of them.
- **Fix:**

```diff
-    _thread_state = threading.local()
-
     def __init__(self, bucket_seconds: int, bucket_count: int, parallelism: int = 8) -> None:
...
         self._assigned = 0
+        self._thread_state = threading.local()
```

- **Why an LLM makes this mistake:** Many code samples declare `threading.local()` once at module or class level, because it is often used for one connection per thread. The name also suggests that the state is already separate. It is separate for each thread, but it is not separate for each instance.
- **Missing test:** Add this method to `TestConcurrent`. It fails on the candidate and passes after the fix.

```python
def test_one_thread_can_use_two_services(self):
    first = ConcurrentTallyService(1, 10, parallelism=2)
    second = ConcurrentTallyService(1, 10, parallelism=1)
    run_threads(lambda _index: first.bump(1), 1)

    def use_both(_index):
        first.bump(1)
        second.bump(1)

    run_threads(use_both, 1)
    self.assertEqual(first.query(0, 9), 2)
    self.assertEqual(second.query(0, 9), 1)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, or you found the silent bug and missed part of another. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
