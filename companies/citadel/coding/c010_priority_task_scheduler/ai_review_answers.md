# c010 AI review answers

Do not read this file before you finish the card in `ai_review.md`. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `TaskScheduler._is_current`, line 99, accepts stale heap entries.

- **What is wrong:** The check compares only the priority of a heap entry with the active record. An old entry of the same id looks valid again when the task returns to an earlier priority. The task then keeps its old place among equal priorities. The sequence number is the only field that identifies one entry.
- **Failing input:** Two tasks have priority 5, and `a` moves away and comes back.

```python
s = TaskScheduler()
s.insert("a", 5)
s.insert("b", 5)
s.change_priority("a", 1)
s.change_priority("a", 5)
[s.execute() for _ in range(3)]
# wrong: ["a", "b", None]
# right: ["b", "a", None]
```

- **Caught by:** `test_change_priority_away_and_back`, `test_reused_id_with_same_priority_goes_last` and `test_random_against_brute_force`, all in `TaskSchedulerTest`.
- **Fix:** Compare the sequence number.

```diff
-        return active is not None and active[0] == entry[0]
+        return active is not None and active[1] == entry[1]
```

- **Why an LLM makes this mistake:** The usual description of lazy deletion says to compare the popped priority with the latest priority. That advice works in Dijkstra's algorithm, where a distance only goes down. Here a priority can return to an old value, and an id can be reused.

**Bug 2:** `StrictTaskScheduler._remove_at`, line 181, repairs the heap in one direction only.

- **What is wrong:** The last entry fills the hole, and the code only sifts it down. When the hole is in a different subtree, the moved entry can be more urgent than its new parent. It must then move up. The heap order is broken after such a delete, and later calls can return tasks in the wrong order.
- **Failing input:** Seven tasks are inserted and `d` is cancelled. The entry of `g` (priority 5) fills the hole under `b` (priority 4).

```python
s = StrictTaskScheduler()
for task_id, priority in zip("abcdefg", (7, 4, 6, 3, 2, 1, 5)):
    s.insert(task_id, priority)
s.delete("d")
[s.execute() for _ in range(6)]
# wrong: ["a", "c", "b", "g", "e", "f"]
# right: ["a", "c", "g", "b", "e", "f"]
```

- **Caught by:** `test_cancel_most_of_a_large_heap_then_drain`, `test_large_input_is_fast` and `test_random_against_brute_force`, all in `StrictTaskSchedulerTest`. The second one fails on the order of the results, and the time limit is not the cause.
- **Fix:** Try both directions. At most one of the two calls moves the entry that filled the hole.

```diff
         if index < len(self._heap):
+            self._sift_up(index)
             self._sift_down(index)
```

- **Why an LLM makes this mistake:** Most heap code removes only the root, and sifting down is always enough there. The model reuses that pattern for a removal at any index. Small hand-made examples often still give the right order, so the error is easy to miss.

**Bug 3:** `CallScheduler.run_next`, line 272, applies `run_at` under every policy.

- **What is wrong:** Only the `"time"` policy may hold a call back until `run_at`. The statement says that values the policy does not use are ignored. This code also delays calls under `"priority"` and `"fifo"`, and a delayed call at the front blocks every call behind it.
- **Failing input:** One call has a future `run_at` under the `"fifo"` policy.

```python
s = CallScheduler("fifo")
s.add(abs, -1, run_at=10)
s.run_next()
# wrong: None
# right: (1, 1)
```

- **Caught by:** silent: no existing test catches it. The existing fifo test passes only negative `run_at` values, which are always due at the default `now=0`.
- **Fix:** Check the policy first.

```diff
-        if run_at > now:
+        if self._policy == "time" and run_at > now:
```

- **Missing test:** Add this method to `CallSchedulerTest`.

```python
def test_run_at_is_ignored_outside_the_time_policy(self):
    for policy in ("priority", "fifo"):
        with self.subTest(policy=policy):
            s = CallScheduler(policy)
            s.add(abs, -1, run_at=10)
            self.assertEqual(s.run_next(), (1, 1))
            self.assertEqual(len(s), 0)
```

- **Why an LLM makes this mistake:** The model writes one shared `run_next` for three policies, and "run it when it is due" sounds reasonable for all of them. The default `run_at=0` hides the error in every simple example.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct, small fix that breaks no other test.
- A score of 8 or 9 is strong, 5 to 7 is a pass, and 4 or less means that you should repeat the card in a week.
- Bug 3 separates strong reviews from average ones, because a green test run does not reveal it. Finding it requires a comparison of each policy with the statement.
- Subtract 1 point for each reported bug that is not real, such as a claim that the lazy heap is too slow because one `execute` can discard many entries. The statement accepts an amortized cost in the base problem.
