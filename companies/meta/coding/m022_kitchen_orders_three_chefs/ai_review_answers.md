# m022 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The unfixed candidate passes 41 of the 43 tests. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `is_valid_schedule`, line 94, accepts a negative chef number.

- **What is wrong:** The dish and the step get a full range check, but the chef only gets an upper limit. In Python, `chefs[-1]` is the last chef, so the duration check that follows still passes. The label `-1` also gets its own shift list. The overlap test therefore misses a chef who is booked twice under two labels.
- **Minimal input:** `is_valid_schedule([["x"]], [{"x": 2}], [(0, 0, -1, 0, 2)])`
- **Wrong output:** `True`
- **Right output:** `False`, because the statement says that a negative chef number makes a schedule invalid.
- **Second input:** `is_valid_schedule([["x"], ["x"]], [{"x": 2}], [(0, 0, 0, 0, 2), (1, 0, -1, 0, 2)])` also returns `True`. The only chef works on two dishes at the same time.
- **Caught by:** `TestChecker.test_broken_schedules`, in the "negative chef" case.
- **Fix:** Check both ends of the range.

```diff
-        if chef >= len(chefs) or start < 0:
+        if not 0 <= chef < len(chefs) or start < 0:
```

- **Why an LLM makes this mistake:** The model guards against the `IndexError` that it can foresee. A negative index raises no error in Python, so nothing in the code looks unsafe.

**Bug 2:** `improved_schedule`, lines 229 to 232, does not keep the baseline as a candidate.

- **What is wrong:** The contract says that the result never finishes later than the baseline. The code starts from the better of two greedy schedules, and both can lose to the baseline. The local search may repair this, but it gives no guarantee, and `rounds=0` skips it.
- **Minimal input:** `improved_schedule([["b"], ["b"], ["a", "b"]], [{"a": 3, "b": 1}, {"a": 2, "b": 1}], rounds=0)`
- **Wrong output:** `[(2, 0, 1, 0, 2), (2, 1, 0, 2, 3), (0, 0, 1, 2, 3), (1, 0, 0, 3, 4)]`, which finishes at 4.
- **Right output:** Any valid schedule that finishes at 3 or earlier, because the baseline finishes at 3. The fixed code returns `[(0, 0, 0, 0, 1), (2, 0, 1, 0, 2), (1, 0, 0, 1, 2), (2, 1, 0, 2, 3)]`.
- **Caught by:** `TestRandom.test_improved_never_loses_to_the_baseline`.
- **Fix:** Put the baseline in the comparison.

```diff
     best = min(
-        (_greedy_schedule(dishes, chefs, work, rule) for rule in (True, False)),
+        baseline_schedule(dishes, chefs),
+        _greedy_schedule(dishes, chefs, work, critical_first=True),
+        _greedy_schedule(dishes, chefs, work, critical_first=False),
         key=finish_time,
     )
```

- **Why an LLM makes this mistake:** A greedy rule that counts the queue looks strictly smarter than the baseline, so the model assumes that it always wins. The docstring in the candidate says only "a good schedule", and it leaves out the promise from the statement.

**Bug 3:** `_prune_dominated`, lines 255 to 258, compares only the chef free times and ignores the dish ready times.

- **What is wrong:** A state holds the time when each chef is free and the time when each dish is ready. One state may replace another only when it is no later in every one of these times. The code compares only the first part. It can therefore drop a state whose dish is ready earlier, and that state may lead to the only best schedule. `optimal_schedule` then returns a valid schedule that is too long.
- **Minimal input:** `optimal_schedule([["a", "b"], ["a", "a", "a"]], [{"a": 1, "b": 2}, {"a": 2, "b": 4}])`
- **Wrong output:** A valid schedule that finishes at 5.
- **Right output:** A schedule that finishes at 4, such as `[(1, 0, 0, 0, 1), (0, 0, 1, 0, 2), (1, 1, 0, 1, 2), (0, 1, 0, 2, 4), (1, 2, 1, 2, 4)]`. The brute force in the test file confirms that 4 is the best finish.
- **Caught by:** silent: no existing test catches it. Orders with five steps can show the bug, but they are rare, and the 250 random orders in the tests do not include one. The fixed hard orders do not need the dropped state either.
- **Fix:** Compare the whole state.

```diff
     kept: dict[tuple[int, ...], int] = {}
-    frontier: list[tuple[int, ...]] = []
     for state in sorted(states):
-        free = state[:chef_count]
-        if any(all(a <= b for a, b in zip(other, free)) for other in frontier):
+        if any(all(a <= b for a, b in zip(other, state)) for other in kept):
             continue
-        frontier.append(free)
         kept[state] = states[state]
```

The parameter `chef_count` is then unused. You may remove it from the function and from its one call.

- **Why an LLM makes this mistake:** The chef free times look like the whole state of a scheduling problem, and they are the whole state when every dish has one step. The shorter comparison also prunes more and runs faster. The docstring sounds right, and the results are almost always right too.

**Missing test for Bug 3:** Add this method to `TestRandom`. It fails on the candidate, and it passes once Bug 3 is fixed.

```python
    def test_pruning_compares_the_dish_ready_times(self):
        dishes = [["a", "b"], ["a", "a", "a"]]
        chefs = [{"a": 1, "b": 2}, {"a": 2, "b": 4}]
        exact = optimal_schedule(dishes, chefs)
        check_rules(self, dishes, chefs, exact)
        self.assertEqual(finish_time(exact), 4)
```

A few hundred random orders are not enough to find this bug. In one check with the random generator from the test file, three chefs and at most five steps, only 1 of 15,000 orders showed a difference. Two ways work better in the interview. You can argue about the rule directly, by asking whether every completion of the dropped state also works from the kept one. You can also search many thousands of tiny orders with two chefs and two stations, and compare the search with and without the short comparison. In one check with two dishes, six steps and times from 1 to 4, 29 of 20,000 such orders showed a difference.

**Scoring:** There are 3 bugs, and each is worth 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the wrong and the right output. For Bug 3, a clear argument that names two states and shows why neither may replace the other also earns this point.
- Give 1 point for a correct fix.
- A score of 8 or 9 is strong, because it requires real work on the silent bug. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card.
- Take away 1 point for each correct piece of code that you report as a bug and change without a failing input.
