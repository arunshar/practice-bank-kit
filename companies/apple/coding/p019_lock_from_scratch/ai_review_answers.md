# p019 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `BasicLock.acquire`, line 67, checks the clock before the first attempt.

- **What is wrong:** The loop condition is `time.monotonic() < deadline`. With `timeout=0` the deadline has already arrived, so the loop body never runs and the lock is never tried. The statement says that 0 makes one attempt. `ReentrantLock` calls this method, so it has the same fault. The loop also skips the last attempt after the final sleep of any timed wait.
- **Minimal input:** `BasicLock().acquire(timeout=0)` on a new, free lock.
- **Wrong output:** `False`.
- **Right output:** `True`.
- **Caught by:** `test_zero_timeout_takes_a_free_lock`, `test_example_2_calls_from_two_threads`, `test_basic_lock_matches_the_model` and `test_reentrant_lock_matches_the_model` catch it.
- **Fix:**

```diff
-        while deadline is None or time.monotonic() < deadline:
+        while True:
             ...
             else:
-                _pause(attempt, max(0.0, deadline - time.monotonic()))
+                remaining = deadline - time.monotonic()
+                if remaining <= 0:
+                    return False
+                _pause(attempt, remaining)
             attempt += 1
-        return False
```

- **Why an LLM makes it:** `while time.monotonic() < deadline` is the usual shape of a timeout loop. It reads well and works for every positive timeout that a quick check would use. The zero case needs a separate thought.

**Bug 2:** `TwoThreadLock.acquire`, lines 212 and 213, sets the turn before it announces interest.

- **What is wrong:** Peterson's algorithm must write `_wants[slot]` first and `_turn` second. With the two writes swapped, a thread can pause between them while the other side sees no announcement and enters. The paused thread then finds that the turn is its own, and it enters too.
- **Minimal input:** Use one new `TwoThreadLock` and this order of steps.

| Step | Thread | Action |
|---|---|---|
| 1 | slot 0 | It sets `_turn = 1` and pauses. |
| 2 | slot 1 | It sets `_turn = 0` and `_wants[1] = True`. |
| 3 | slot 1 | It reads `_wants[0]` as `False` and enters. |
| 4 | slot 0 | It sets `_wants[0] = True`. |
| 5 | slot 0 | It reads `_turn` as 0, which is not the other side, and enters. |

- **Wrong output:** Both threads are inside. The test reports `inside [1, 0]` when slot 0 is the paused thread, and `inside [0, 1]` when slot 1 is.
- **Right output:** Pause slot 0 between its two writes in the correct order. Slot 1 then sees `_wants[0]` as `True` and waits. After slot 0 sets `_turn = 1`, slot 1 enters alone, and slot 0 waits until slot 1 releases.
- **Caught by:** `test_pause_at_every_point_of_acquire` catches it. The seeded interleavings and the free-thread stress test both miss it.
- **Fix:**

```diff
-        self._turn = other
         self._wants[slot] = True
+        self._turn = other
```

- **Why an LLM makes it:** The two lines look independent, and either order passes a normal run. The model remembers which writes the algorithm needs, but it does not check the proof that depends on their order.

**Bug 3:** `FairLock.acquire`, line 118, draws a ticket before it checks for misuse.

- **What is wrong:** When the holder calls `acquire` again, the method takes a ticket and then raises `RuntimeError`. Nobody will ever use that ticket. After the holder releases, `_serving` reaches the abandoned ticket and stays there, so every later caller waits forever.
- **Minimal input:** On one `FairLock`, call `acquire()`, call `acquire()` again and catch the `RuntimeError`, call `release()`, and then call `acquire()` from another thread.
- **Wrong output:** The last call never returns. `_serving` is 1, and the new thread holds ticket 2.
- **Right output:** The last call returns at once, because the lock is free.
- **Caught by:** This bug is silent: no existing test catches it. `test_second_acquire_by_the_holder` checks only that the error is raised, and it never uses the lock again.
- **Fix:**

```diff
         me = threading.get_ident()
-        ticket = next(self._tickets)
         if self._owner == me:
             raise RuntimeError("the calling thread already holds this lock")
+        ticket = next(self._tickets)
```

- **Why an LLM makes it:** The model groups the setup lines at the top of the method, and `next(...)` looks like a plain read. It is a change to shared state, so it must come after every check that can fail.

This test belongs in `MisuseTests`, and it catches Bug 3:

```python
    def test_failed_second_acquire_leaves_the_lock_usable(self):
        lock = FairLock()

        def twice_then_release():
            lock.acquire()
            with self.assertRaises(RuntimeError):
                lock.acquire()
            lock.release()

        run_in_thread(twice_then_release)
        # The failed call must not leave a gap in the line.
        run_in_thread(lambda: (lock.acquire(), lock.release()))
```

## Scoring

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a concrete failing input with the wrong output and the right output. For Bug 2, the input must be an order of steps.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug, which the tests do not show. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing interleaving. |
| 0 to 4 | Practice again. Compare each class with its rule before you run the tests. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. Someone who only follows the failing tests can score at most 6.
