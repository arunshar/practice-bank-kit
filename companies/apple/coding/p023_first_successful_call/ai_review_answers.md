# p023 AI review answer key

Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `predict_first_success`, line 119, picks the wrong call when two successes tie.

- **What is wrong:** The comparison is `delay <= best_delay`, so a later call with the same delay replaces the earlier one. The statement says that the earlier call in the input wins a tie on the ideal clock.
- **Minimal input:** `predict_first_success([(30, 8), (30, 6)], 100)`
- **Wrong output:** `6`
- **Right output:** `8`
- **Caught by:** `PredictTests.test_examples` (the tie example) and `PredictTests.test_random_against_brute_force`.
- **Fix:** Both lines must change. The strict comparison alone would reject a delay equal to the timeout.

  ```diff
  -    best_delay = timeout_ms
  +    best_delay = timeout_ms + 1
       best_result: int | None = None
       for delay, result in calls:
  -        if result != FAILED and delay <= best_delay:
  +        if result != FAILED and delay < best_delay:
  ```

- **Why an LLM makes this mistake:** The rule `delay <= timeout` is prominent in the statement, so the model starts the best delay at the timeout and uses `<=`. That one comparison now decides both the deadline and the ties. It is right for the first and wrong for the second.

**Bug 2:** `first_success_async`, the `on_done` callback, line 157, never counts a call that cancels itself.

- **What is wrong:** The callback returns before it lowers `unfinished` when a task is cancelled. The statement says that a call that cancels itself is a failed call. The count therefore never reaches zero, and the function waits for the whole timeout and then reports the wrong error.
- **Minimal input:** One call that cancels itself.

  ```python
  async def cancels_itself():
      raise asyncio.CancelledError

  asyncio.run(first_success_async([cancels_itself], 1))
  ```

- **Wrong output:** The function raises `CallsTimedOut` after 1 second.
- **Right output:** The function raises `AllCallsFailed` at once, and `errors` holds one `CancelledError`.
- **Caught by:** `AsyncTests.test_factory_that_raises_and_self_cancelled_call_are_failures`.
- **Fix:** Count every finished task first. Keep the `cancelled()` check before `exception()`, because `exception()` raises on a cancelled task.

  ```diff
  -        if task.cancelled() or decision.done():
  -            return  # The race is over, so this result is ignored.
           unfinished -= 1
  -        if task.exception() is None:
  +        if decision.done():
  +            return  # The race is over, so this result is ignored.
  +        if not task.cancelled() and task.exception() is None:
  ```

- **Why an LLM makes this mistake:** The usual callback pattern starts with `if task.cancelled(): return`, because `exception()` raises on a cancelled task. The model assumes that only its own cleanup cancels tasks, so a cancelled task must mean that the race is over.

**Bug 3:** `first_success_blocking`, line 257, tells the losing calls to stop only after a success.

- **What is wrong:** The only `stop.set()` sits on the success path. When the timeout ends the race, the function raises `CallsTimedOut` and the event stays clear. Every unfinished thread then keeps running, even a well-behaved one that watches the event. The docstring says that the event is set when the function returns or raises. The assumptions section says that the blocking version sets a shared event for the losing calls, and it makes no exception for a timeout.
- **Minimal input:** One call that waits on the event for longer than the timeout.

  ```python
  seen = []

  def slow(stop):
      seen.append(stop)
      stop.wait(1)

  try:
      first_success_blocking([slow], 0.05)
  except CallsTimedOut:
      print(seen[0].is_set())
  ```

- **Wrong output:** `False`
- **Right output:** `True`
- **Caught by:** silent: no existing test catches it. `BlockingTests.test_first_success_wins_and_losers_are_told_to_stop` checks the event only after a success. The timeout tests check the exception and the elapsed time, and none of them looks at the event.
- **Fix:** Move the signal into a `finally` block that also covers the thread launch. The lines between `try` and `finally` only gain one level of indentation.

  ```diff
  +    try:
           for index, call in enumerate(calls):
               ...
           while len(errors) < len(calls):
               ...
               if error is None:
  -                stop.set()  # Tell the losing calls to stop.
                   return value  # type: ignore[return-value]
               errors[index] = error
           raise AllCallsFailed([errors[i] for i in range(len(calls))])
  +    finally:
  +        stop.set()
  ```

- **Why an LLM makes this mistake:** The problem says "after the first success, the unfinished calls are cancelled or ignored", so the model writes the signal next to the success. The caller gets the right exception on a timeout, and the daemon threads hide the leak because the process can still exit.

This test method catches Bug 3. Add it to `BlockingTests`.

```python
def test_blocking_calls_are_told_to_stop_after_a_timeout(self):
    log = queue.Queue()
    with self.assertRaises(CallsTimedOut):
        first_success_blocking([self.wait_then(5, "slow", log=log)], 0.05)
    try:
        self.assertEqual(log.get(timeout=2), "stopped")
    except queue.Empty:
        self.fail("the losing call was never told to stop")
```

**Missing tests:** The suite needs a check of the stop event for every way that the blocking race can end. The awaitable version already has such tests for a success, a timeout and a cancelled caller.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small failing input with both the wrong and the right behavior.
- Give 1 point for a correct and minimal fix.

Take away 1 point for each correct piece of code that the candidate reports as a bug and changes.

- **8 to 9 points:** This is a strong result. The candidate found the silent bug and did not rely on the test run alone.
- **5 to 7 points:** This is a passing result. The candidate usually fixed both bugs that the tests show and missed the silent one, or found it without a proof.
- **0 to 4 points:** This result needs more practice. Trace every way that each race can end, and check each one against the assumptions section.
