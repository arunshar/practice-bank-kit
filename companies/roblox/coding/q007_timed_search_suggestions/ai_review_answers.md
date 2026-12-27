# q007 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. `practicebank test q007 --target candidate` passes 30 of 36 tests before any fix.

**Bug 1:** The shortcut in `_update_ranked` (line 81) compares only the counts.

- **What is wrong:** The function skips the update when the list is full and the new count is no better than the last stored count. An equal count can still win, because the text may have an earlier first search or come first in the alphabet. The code drops such a text without checking the other two ranking rules. Both `autocomplete` and `SearchSuggester` use this function, so both give wrong answers.
- **Minimal input:** `autocomplete(["b", "a", "a", "b"], [1, 2, 3, 4], [""], [4], 1)`
- **Wrong output:** `[["a"]]`
- **Right output:** `[["b"]]`. Both texts have two searches, and `b` was first searched at time 1.
- **Caught by:** `TimedTests.test_dropped_text_returns_on_an_equal_count`, `TimedTests.test_random_against_brute_force`, `LiveTests.test_late_record_moves_the_first_time` and `LiveTests.test_random_against_brute_force`.
- **Fix:** Compare the whole key.

```diff
-    if len(ranked) >= limit and new[0] >= ranked[-1][0]:
+    if len(ranked) >= limit and new > ranked[-1]:
```

- **Why an LLM makes this mistake:** An early exit is a common speed-up for a top-k list. The model thinks of the count as the score and forgets that ties continue into the other fields. Most examples have no tie at the last place, so the code looks right.

**Bug 2:** `autocomplete_batch` (line 156) takes the first time from the log order.

- **What is wrong:** `setdefault` keeps the time of the first entry in the list. The log may be in any time order, so the first search time must be the smallest time of that text.
- **Minimal input:** `autocomplete_batch(["a", "b", "a", "b"], [5, 2, 1, 3], [""])`
- **Wrong output:** `[["b", "a"]]`
- **Right output:** `[["a", "b"]]`. Both texts have two searches, and `a` was first searched at time 1.
- **Caught by:** `BatchTests.test_source_examples` (the `alpha` and `alpine` example) and `BatchTests.test_random_against_brute_force`.
- **Fix:** Keep the minimum.

```diff
-        first_time.setdefault(query, timestamp)
+        first_time[query] = min(first_time.get(query, timestamp), timestamp)
```

- **Why an LLM makes this mistake:** Logs are usually sorted by time, and "first" is easy to read as "first in the list". The main function sorts the log before it uses the same idea, so the model carries the idea over to a function that never sorts.

**Bug 3:** `autocomplete` (line 112) returns the same list object for every request when `result_count` is 0.

- **What is wrong:** `[[]] * n` makes one empty list and repeats a reference to it `n` times. The assumptions in `question.md` say that each returned list is a new list, so a change to one must not change another.
- **Minimal input:** Call `answer = autocomplete(["a"], [1], ["a", "a"], [1, 1], 0)`, and then call `answer[0].append("changed")`.
- **Wrong output:** `answer` is `[["changed"], ["changed"]]`.
- **Right output:** `answer` is `[["changed"], []]`.
- **Caught by:** silent: no existing test catches it. `TimedTests.test_zero_results` compares values only, and `TimedTests.test_inputs_unchanged_and_results_independent` uses a positive `result_count`.
- **Fix:** Build a new list for each request.

```diff
-        return [[]] * len(prefixes)
+        return [[] for _ in prefixes]
```

- **Why an LLM makes this mistake:** The expression is short and prints the right value. It is safe for numbers and strings, so the pattern is common in training code, and an equality check cannot show the sharing.

This test method belongs in `TimedTests` and catches the bug:

```python
def test_zero_results_are_independent(self):
    answer = autocomplete(["a"], [1], ["a", "a"], [1, 1], 0)
    answer[0].append("changed")
    self.assertEqual(answer[1], [])
```

**Scoring:** Give one point for each bug that you found, one for a failing input with the right expected output, and one for a correct fix. The highest score is 9 for 3 bugs.

- **8 to 9 points:** This is a strong review. You found the silent bug and proved it with a test.
- **5 to 7 points:** This is a fair review. You probably fixed what the tests showed and stopped when they passed.
- **0 to 4 points:** Practice this card again. Start by checking each ranking rule against each function.

Take away one point for each correct part of the code that you reported as a bug and did not check with an input.
