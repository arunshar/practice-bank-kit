# w014 AI review answers

Do not read this file before you finish the card in `ai_review.md`.

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The unchanged candidate passes 45 of 53 tests.

**Bug 1:** `_move_while_held`, line 58. The capacity check also runs when source equals target.

- **What is wrong:** A move from a depot to itself does not change any count, so the capacity does not matter. The code still adds `amount` to a count that already includes those vehicles, and it rejects the move. The error reaches both `move_vehicles` and `move_vehicles_per_depot`.
- **Minimal input:** `move_vehicles([4, 1], 4, 0, 0, 4, threading.Lock())`
- **Wrong output:** `False`
- **Right output:** `True`, and the counts stay `[4, 1]`.
- **Caught by:** `test_same_depot`, `test_random_single_thread` and `test_random_threads_match_some_order`, each in both `MoveVehiclesTest` and `MovePerDepotTest`.
- **Fix:** Check the capacity only when the two depots differ.

```diff
-    if counts[target] + amount > capacity:
+    if source != target and counts[target] + amount > capacity:
```

- **Why an LLM makes this mistake:** The check is right for every normal move, and the prompt states the same-depot rule in words only in the assumptions. The C++ practice program has the right condition, but it is easy to drop when the function is rewritten. The code also handles `source == target` when it picks the locks, so the case looks finished.

**Bug 2:** `move_vehicles_per_depot`, line 126. The locks are taken in the order source, then target.

- **What is wrong:** This order depends on the direction of the move. Two opposite moves take the same two locks in opposite orders, so each thread can hold one lock and wait forever for the other. A ring of three moves can block in the same way.
- **Minimal input:** The counts are `[5, 5]` and the capacity is 9. Thread A calls the function with source 0, target 1 and amount 2. Thread B calls it with source 1, target 0 and amount 3.
- **Failing steps:** Thread A takes lock 0. Thread B takes lock 1. Thread A waits for lock 1, and thread B waits for lock 0.
- **Wrong output:** Neither call returns, and the counts stay `[5, 5]`.
- **Right output:** Both calls return `True`, and the counts become `[6, 4]`.
- **Proof without timing:** Use lock objects that record their index when they are taken. A move from 1 to 0 records `[1, 0]`, and it should record `[0, 1]`.
- **Caught by:** `MovePerDepotTest.test_opposite_moves_do_not_block_forever` and `MovePerDepotTest.test_ring_of_moves_does_not_block_forever`. `MovePerDepotTest.test_random_threads_match_some_order` also failed in every run with only this bug and Bug 3 present, but it depends on thread timing.
- **Fix:** Take the lock with the lower index first in every call.

```diff
-        needed = [locks[source], locks[target]]
+        first, second = min(source, target), max(source, target)
+        needed = [locks[first], locks[second]]
```

- **Why an LLM makes this mistake:** "Source, then target" follows the order of the parameters, and it looks like a fixed order. It is fixed for the roles but not for the lock objects. Every test with one thread passes.

**Bug 3 (silent):** `_Holding.__enter__`, lines 32 and 33. The first lock stays held when taking the second lock raises an exception.

- **What is wrong:** Python calls `__exit__` only after `__enter__` returns. If the second `acquire()` raises, nothing releases the first lock, and every later call that needs that depot waits forever. A `KeyboardInterrupt` during the wait for the second lock has the same effect.
- **Minimal input:** `move_vehicles_per_depot([5, 5], 9, 0, 1, 1, [good, broken])`, where `good` is a `threading.Lock()` and `broken.acquire()` raises `OSError`.
- **Wrong output:** The `OSError` reaches the caller, and `good.locked()` is `True`.
- **Right output:** The `OSError` reaches the caller, and `good.locked()` is `False`.
- **Caught by:** silent: no existing test catches it. `RunWhileLockedTest.test_failed_acquire_is_not_released` uses only one lock, and with one lock there is nothing to give back.
- **Fix:** Remember which locks were taken, and release them before the exception continues. Two nested `with` blocks that hold one lock each are also correct, and `solution.py` uses that form.

```diff
-        for lock in self._locks:
-            lock.acquire()
+        taken = []
+        try:
+            for lock in self._locks:
+                lock.acquire()
+                taken.append(lock)
+        except BaseException:
+            for lock in reversed(taken):
+                lock.release()
+            raise
```

- **Why an LLM makes this mistake:** A guard for one lock is correct in this form, and a loop looks like a harmless extension to several locks. The model trusts the `with` statement to clean up, but that promise starts only after `__enter__` succeeds.

**Missing test:** Add this method to `MovePerDepotTest`. It fails on the candidate and passes on `solution.py`.

```python
    def test_first_lock_is_freed_when_second_acquire_fails(self):
        class BrokenLock:
            def acquire(self):
                raise OSError("cannot lock")

            def release(self):
                raise AssertionError("released a lock that was never taken")

        for source, target in ((0, 1), (1, 0)):
            with self.subTest(source=source, target=target):
                good = TrackedLock()
                counts = [5, 5]
                with self.assertRaises(OSError):
                    move_vehicles_per_depot(
                        counts, 9, source, target, 1, [good, BrokenLock()]
                    )
                self.assertIsNone(good.owner)
                self.assertEqual(counts, [5, 5])
```

On the unchanged candidate, only the move from 0 to 1 fails, because the move from 1 to 0 reaches the broken lock first. After Bug 2 is fixed, both directions fail until Bug 3 is fixed too.

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a small failing input with the right expected output. For Bug 2, a correct order of steps by two threads also counts.
- Give 1 point for a correct fix that keeps the other tests green.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug by following every exit path, and you proved it. |
| 5 to 7 | This is a passing result. You fixed the bugs that the tests show, and you should practice asking what happens when each call raises. |
| 0 to 4 | Try the card again after you reread the Assumptions section and variant 3 of the question. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. The best missing-test answer names an exception between the first lock and the second lock.
