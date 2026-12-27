# e006 AI review answers

Do not open this file before you finish the review. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_BatchStats.can_add`, line 88, computes the padded cost from the old longest length.

- **What is wrong:** With `count_padding=True` the cost of a batch is its size times its longest length. The new sequence may itself become the longest one. The code multiplies the new size by the longest length before the addition, so it ignores the new length. A batch can then exceed `max_batch_tokens`. The service uses the same method, so real model calls can exceed the limit too.
- **Minimal input:** `plan_batches([1, 4], 2, 4, True)`
- **Wrong output:** `[[0, 1]]`, which costs 2 times 4, or 8 padded tokens, against a limit of 4.
- **Right output:** `[[0], [1]]`
- **Caught by:** `test_example_padding` and `test_random_against_brute_force`. `test_random_service_matches_plan` does not catch it, because it compares the service with `plan_batches` and both share the mistake.
- **Fix:**

```diff
-            return new_size * self.longest <= self._policy.max_tokens
+            return new_size * max(self.longest, length) <= self._policy.max_tokens
```

- **Why an LLM makes this mistake:** The class already holds a field named `longest`, and the formula "size times longest" reads correctly. The model updates the size for the new item and forgets to update the maximum as well.

**Bug 2:** `EmbeddingService._next_batch`, line 249, measures the wait from the newest request in the batch.

- **What is wrong:** The rule says that the wait starts when the oldest request arrives, and that later arrivals do not extend it. The code reads `self._forming[-1]`, which is the newest request. Each arrival restarts the wait, so steady light traffic can delay the first caller until the batch is full.
- **Minimal input:** Use `max_batch_size=10` and `max_wait_seconds=0.2`. Submit `[1]` at 0 seconds and `[2]` at 0.15 seconds.
- **Wrong output:** The first future finishes at about 0.35 seconds.
- **Right output:** The first future finishes at about 0.2 seconds, and both sequences still share one model call.
- **Caught by:** `test_later_arrivals_do_not_extend_the_wait`
- **Fix:**

```diff
-                deadline = self._forming[-1].arrived + self._max_wait
+                deadline = self._forming[0].arrived + self._max_wait
```

- **Why an LLM makes this mistake:** Code that waits for a quiet period is common, and it restarts its timer on every event. That pattern looks almost the same as a batching timer. A test with one request cannot show the difference, because the oldest request is then also the newest.

**Bug 3:** `EmbeddingService.submit_many`, line 169, leaves the forming batch out of the backlog.

- **What is wrong:** `max_pending` limits every accepted request that the model has not received yet. An idle worker moves requests from `_queue` to `_forming` while it waits for company. Those requests are still pending, but the check counts only `_queue`. The service therefore accepts more requests than the limit allows.
- **Minimal input:** Use `max_batch_size=5`, `max_wait_seconds=30` and `max_pending=1`. Submit `[1]`, wait 0.05 seconds so that the worker picks it up, and submit `[2]`.
- **Wrong output:** The second request is accepted, so two requests are pending.
- **Right output:** The second `submit` raises `ServiceOverloadedError`.
- **Caught by:** silent: no existing test catches it. `test_max_pending` uses `max_batch_size=1` and keeps the only worker inside the model, so `_forming` is always empty when the limit is checked.
- **Fix:**

```diff
-                and len(self._queue) + len(normalized) > self._max_pending
+                and len(self._queue) + len(self._forming) + len(normalized) > self._max_pending
```

- **Why an LLM makes this mistake:** The backlog and the queue sound like the same thing, so the length of the queue looks like the full answer. The second place that holds pending requests is far away in the worker code.
- **Missing test:** Add this method to `ServiceTest`.

```python
def test_max_pending_counts_the_forming_batch(self):
    model = FakeModel()
    service = self.make(model, max_batch_size=5, max_wait_seconds=LONG, max_pending=1)
    service.submit([1])
    time.sleep(0.05)  # the worker is now holding the request
    with self.assertRaises(ServiceOverloadedError):
        service.submit([2])
    self.assertEqual(model.batches, [])
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a concrete failing input with the right output and the wrong output.
- Give 1 point for a correct small fix that keeps the other tests green.

A score of 8 or 9 is a strong result. A score of 5 to 7 is a pass if Bug 3 was at least named. A score below 5 means that you should repeat the card after a few days. Subtract 1 point for each reported problem that is not real, such as a claim that the model call holds a lock. A strong candidate also says that `test_random_service_matches_plan` cannot find a mistake in the shared limit code, and that the backlog test covers only one of the two places where a request can wait.
