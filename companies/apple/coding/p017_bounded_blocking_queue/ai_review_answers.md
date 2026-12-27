# p017 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `BoundedBlockingQueue` signals only when the queue stops being empty or stops being full, in `put` (lines 48 to 51) and in `get` (lines 58 to 61).

- **What is wrong:** `put` calls `notify` only if the queue was empty, and `get` calls `notify` only if the queue was full. Two puts in a row can run before the first woken getter takes the mutex. The second put then sees a queue that is not empty and sends no signal. The second getter stays asleep next to an available value. The same thing happens to blocked putters after two gets in a row.
- **Minimal input:** Use capacity 2. Threads A and B call `get()` and block. Thread C then calls `put(1)` and `put(2)` with no pause.
- **Wrong output:** One getter returns 1. The other getter stays blocked while the value 2 sits in the queue.
- **Right output:** Both getters return, one with 1 and the other with 2.
- **Caught by:** `BoundedBlockingQueueTest.test_burst_serves_every_waiter` and `BoundedBlockingQueueTest.test_many_producers_and_consumers` caught it in every run. `BoundedBlockingQueueTest.test_every_blocked_getter_is_served` catches it only in some runs, because it depends on the thread schedule.
- **Fix:**

```diff
-            was_empty = not self._items
             self._items.append(value)
-            if was_empty:
-                self._not_empty.notify()
+            self._not_empty.notify()
```

```diff
-            was_full = len(self._items) == self._capacity
             value = self._items.popleft()
-            if was_full:
-                self._not_full.notify()
+            self._not_full.notify()
             return value
```

- **Why an LLM makes it:** It looks like a sensible optimization, because a getter can only be asleep if the queue was empty when it checked. The hidden assumption is that the woken thread runs before the next put. The driver uses one thread on each side, so it never shows the problem.

**Bug 2:** `ClosableBlockingQueue.close` does not wake blocked putters, lines 176 to 180.

- **What is wrong:** `close` sets the flag and wakes only the threads that wait on `_not_empty`. A put that is blocked on a full queue sleeps on `_not_full`, so it never sees the flag. Variant A says that `close()` releases every blocked call.
- **Minimal input:** Use capacity 1 and call `put(1)`. Thread A calls `put(2)` and blocks. Thread B then calls `close()`.
- **Wrong output:** Thread A stays blocked, and it stays blocked forever if nobody calls `get`.
- **Right output:** The blocked `put(2)` raises `QueueClosed`.
- **Caught by:** `ClosableBlockingQueueTest.test_close_releases_every_blocked_putter` catches it.
- **Fix:**

```diff
             self._closed = True
             self._not_empty.notify_all()
+            self._not_full.notify_all()
```

One `with` block is enough for both calls, because the two conditions share one mutex.

- **Why an LLM makes it:** Shutdown is usually described as a way to stop the consumers, so the model thinks only of blocked getters. The method also looks complete, because it already uses `notify_all`.

**Bug 3:** `ClosableBlockingQueue._wait` gives up at the deadline without looking at the queue again, lines 142 and 143.

- **What is wrong:** `_wait` checks the clock after `condition.wait` returns. If the deadline has passed by then, it raises `TimeoutError`, even when the thread was woken by a signal and a value is ready. Assumption 7 says that such a call must succeed. The error also wastes the signal. Another getter with no time limit can then stay asleep next to the value. `put` has the same problem when a slot becomes free.
- **Minimal input:** Use capacity 1. Thread A calls `get(timeout=0.2)` and blocks. Thread B calls `put(4)` before the limit, but thread A gets the mutex back only after the limit.
- **Wrong output:** The `get` call raises `TimeoutError`, and the value 4 stays in the queue.
- **Right output:** The `get` call returns 4.
- **Caught by:** silent: no existing test catches it.
- **Fix:**

```diff
-        remaining = max(0.0, deadline - time.monotonic())
-        condition.wait(min(remaining, threading.TIMEOUT_MAX))
-        if time.monotonic() >= deadline:
+        remaining = deadline - time.monotonic()
+        if remaining <= 0:
             raise TimeoutError("the time limit passed")
+        condition.wait(min(remaining, threading.TIMEOUT_MAX))
```

The clock check now comes before the wait. After every wait the caller's `while` loop looks at the queue first, and it asks for the time only if it still cannot proceed.

- **Why an LLM makes it:** "Wait, then check whether time ran out" is the natural reading order. The code also handles early wake-ups correctly, so it looks careful. The failure needs a signal and a deadline that almost coincide, and that is rare in a normal test.

This test method catches the silent bug. Its condition variable is slow to wake up, so the signal always arrives before the deadline and the thread always resumes after it. Add it to `ClosableBlockingQueueTest`.

```python
    def test_signal_at_the_deadline_is_not_wasted(self):
        """A value that is present when a late waiter wakes must be returned."""

        class SlowToWake(threading.Condition):
            def wait(self, timeout=None):
                signalled = super().wait(LIMIT)
                if timeout is not None:
                    time.sleep(timeout + 0.01)
                return signalled

        with mock.patch("threading.Condition", SlowToWake):
            queue = ClosableBlockingQueue(1)
        late = Call(queue.get, timeout=0.2)
        self.assertTrue(late.blocked())
        Call(queue.put, 4).finish()
        self.assertEqual(late.finish(), 4)

        Call(queue.put, 5).finish()
        late = Call(queue.put, 6, timeout=0.2)
        self.assertTrue(late.blocked())
        self.assertEqual(Call(queue.get).finish(), 5)
        late.finish()
        self.assertEqual(Call(queue.get).finish(), 6)
```

**Scoring:** Give up to three points for each of the 3 bugs, for a total of nine. One point is for finding it, one is for a failing schedule with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found all three bugs, including the silent one, and proved them.
- **5 to 7 points:** This is a passing result. You fixed the two bugs that the tests show, and you may have suspected the third.
- **0 to 4 points:** Practice again. For each `notify`, ask which threads could be asleep at that moment. For each wait, ask what the thread checks first when it wakes up.

Take away one point for each correct piece of code that you reported as a bug without a failing schedule. Naming the missing tests decides a close score.
