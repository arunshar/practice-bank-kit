# l016 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`. The original fails 8 of the 36 existing tests.

**Bug 1:** `_replay`, line 54. The whole-unit variant lets two calls use the same time unit.

- **What is wrong:** The order check on line 50 compares raw timestamps only. In `target_times_whole_units`, an end at `t` is moved to the instant `t + 1`. A start at `t` after that end is then earlier than the clock, so `elapsed` becomes -1 and unit `t` is counted twice. `question.md` says that this log raises `ValueError`.
- **Failing input:** `target_times_whole_units(["f:start:0", "f:end:4", "f:start:4", "f:end:6"], "f")` returns `(8, 8)`, although the log covers only the 7 units from 0 to 6. The right result is a `ValueError`.
- **Caught by:** `EdgeTests.test_touching_calls`, `AdversarialTests.test_whole_units_reject_a_shared_unit_inside_a_caller` and `BoundaryAdversarialTests.test_many_calls_at_one_instant`.
- **Fix:** Keep the check on the raw timestamps as well. Without it, a call that starts at 5 and ends at 4 would pass as a call of length 0.

```diff
         moment = stamp + end_shift if event == "end" else stamp
+        if moment < clock:
+            raise ValueError(f"time unit is already used: {line!r}")
         yield moment - clock, stack, name, event
```

- **Why an LLM makes this mistake:** The model writes the validation for the main problem first and then adds `end_shift` as a small extra parameter. The old check still looks complete, so the model does not ask whether the shift creates a new kind of bad log.

**Bug 2:** `_sum_target`, line 77. The test `target in stack` hides a scan of the whole stack.

- **What is wrong:** The stack is a list, so `in` compares the target with the open calls one by one. A log with $n$ lines and depth $d$ takes $O(n \cdot d)$ time, which is quadratic for a deep log. The limits allow 200,000 lines and a depth of 100,000. The slow step affects `target_times`, `target_times_whole_units` and `target_times_so_far`.
- **Failing input:** Take 1,000 nested calls of `g` and ask about `f`. The log is `[f"g:start:{i}" for i in range(1000)] + [f"g:end:{1000 + i}" for i in range(1000)]`. The result `(0, 0)` is right, but the call makes 1,000,000 id comparisons for 2,000 lines. The fixed code makes 2,000. With 20,000 nested calls, the original took about 3 to 6 seconds on the machine that built this card, and the fixed code took less than 0.1 seconds. Each doubling of the depth makes the original about 4 times slower.
- **Caught by:** silent: no existing test catches it. `EdgeTests.test_deep_nesting` does use 100,000 nested calls, but the target is the outermost call. The scan therefore stops at the first item.
- **Fix:** Count the open calls of the target.

```diff
     inclusive = exclusive = 0
-    for elapsed, stack, _, _ in replay:
-        if target in stack:
+    open_calls = 0
+    for elapsed, stack, name, event in replay:
+        if open_calls:
             inclusive += elapsed
             if stack[-1] == target:
                 exclusive += elapsed
+        if name == target:
+            open_calls += 1 if event == "start" else -1
     return inclusive, exclusive
```

- **Why an LLM makes this mistake:** The phrase "at least one call of the target is open" translates directly into `target in stack`. The line is short and gives the right answer, and `in` does not look like a loop. The module docstring says that the log is replayed once, which makes the code sound linear.
- **Missing test:** Add this class and this method to `test_solution.py`. The test counts comparisons, so it does not depend on the speed of the machine.

```python
class CountingId(str):
    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other):
        CountingId.comparisons += 1
        return str.__eq__(self, other)

class ReviewTests(unittest.TestCase):
    def test_deep_stack_without_the_target_is_linear(self):
        depth = 1000
        log = [f"g:start:{i}" for i in range(depth)]
        log += [f"g:end:{depth + i}" for i in range(depth)]
        CountingId.comparisons = 0
        self.assertEqual(target_times(log, CountingId("f")), (0, 0))
        self.assertLess(CountingId.comparisons, 10 * len(log))
```

**Bug 3:** `all_function_times`, line 146. The inclusive time of a recursive function is counted more than once.

- **What is wrong:** Each end adds the full length of its own call. When a function calls itself, directly or through another function, the inner call lies inside the outer one and its time is added again. The main problem counts any moment once, and this variant must follow the same rule. The code gives the result of `target_times_every_call`.
- **Failing input:** `all_function_times(["f:start:0", "f:start:1", "f:end:2", "f:end:3"])` returns `{"f": (4, 3)}`. The right answer is `{"f": (3, 3)}`.
- **Caught by:** `ExampleTests.test_all_functions`, `EdgeTests.test_target_through_another_function`, `EdgeTests.test_deep_nesting`, `RandomTests.test_against_brute_force` and `AdversarialTests.test_ties_between_siblings_and_recursive_calls`.
- **Fix:** Only the outermost open call of each function adds its length.

```diff
-    started: list[int] = []
+    open_calls: dict[str, int] = {}
+    opened_at: dict[str, int] = {}
     for elapsed, stack, name, event in _replay(logs):
         clock += elapsed
         if stack:
             exclusive[stack[-1]] += elapsed
         if event == "start":
             inclusive.setdefault(name, 0)
             exclusive.setdefault(name, 0)
-            started.append(clock)
+            if open_calls.get(name, 0) == 0:
+                opened_at[name] = clock
+            open_calls[name] = open_calls.get(name, 0) + 1
         else:
-            inclusive[name] += clock - started.pop()
+            open_calls[name] -= 1
+            if open_calls[name] == 0:
+                inclusive[name] += clock - opened_at[name]
```

- **Why an LLM makes this mistake:** A stack of start times is the standard way to measure calls, and it is correct when no function calls itself. The model had just used the same pattern in `target_times_every_call`, where it is right, and copied it into a function with a different rule.

**Code that is correct:** These parts look unusual, but they are not bugs.

- `_replay` yields its own live stack before it applies the line. Each caller reads the stack at once and never stores it, so the later change does no harm.
- `clock` starts at 0 even when the first line is later. That gap is idle time, and no function is open to receive it.
- `target_times_every_call` adds the full length of each call, including inner calls. That is the rule of this variant.
- `_sum_target` reads `stack[-1]` without its own check for an empty stack. The outer condition already proves that the target is on the stack.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a concrete failing input with the wrong and right results. For Bug 2, accept an input with a count of steps or a measured time.
- Give 1 point for a small fix that keeps all other tests green.
- Take away 1 point for each correct part that you reported as a bug.

| Score | Meaning |
| --- | --- |
| 8 to 9 | You found all three bugs, including the silent one. This is a strong result. |
| 5 to 7 | You found the bugs that the tests show. Practice checking the cost of each line against the limits. |
| 0 to 4 | Repeat the card after a few days. Compare each function with the rules in `question.md` one at a time. |
