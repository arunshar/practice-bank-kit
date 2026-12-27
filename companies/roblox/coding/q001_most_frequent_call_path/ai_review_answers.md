# q001 AI review answers

The line numbers refer to the original `ai_candidate.py`. The candidate has 3 planted bugs. Existing tests catch two of them, and one is silent.

**Bug 1:** `most_called`, line 217, uses the wrong tie rule.

- **What is wrong:** The function updates the best name during the scan, so a tie goes to the function that reached the top count first. The statement gives a tie to the function whose first enter is earliest in the log.
- **Minimal input:** `most_called(["> A", "> B", "> B", "> A"])` returns `"B"`. The right output is `"A"`, because both functions have 2 enters and `A` was entered first.
- **Caught by:** `TieRules.test_most_called_tie_uses_first_enter` and `AgainstBruteForce.test_random_single_thread`. Bug 2 also breaks the second test, so that test passes only after both fixes.
- **Fix:** Choose the winner after the scan. A dictionary keeps insertion order, and `max` returns the first maximum.

```diff
     counts: Dict[str, int] = {}
-    best = ""
     for line in logs:
         arrow, name = _match(_LOG_LINE, line)
         if arrow == ">":
             counts[name] = counts.get(name, 0) + 1
-            if counts[name] > counts.get(best, 0):
-                best = name
-    return best
+    return max(counts, key=counts.__getitem__, default="")
```

- **Why an LLM makes this mistake:** The online update is correct for Part 1 and for `most_frequent_function_by_thread`. The model repeats the pattern that it has just written, and it misses that this variant states a different tie rule.

**Bug 2:** `_CallTree.smallest_top_node`, line 81, walks past the answer.

- **What is wrong:** The loop follows `best_child` until there is no further child. It should stop at the first node that has the top count, because a path comes before every longer path that starts with it. The candidate returns the longer path when a path and its extension both have the top count.
- **Minimal input:** `smallest_most_frequent_path("2\nSTART a\nSTART b")` returns `"a->b"`. The right output is `"a"`. The function `smallest_most_frequent_path_all_threads` has the same fault, and `"2\nSTART 1 a\nSTART 1 b"` shows it.
- **Caught by:** `TieRules.test_lexicographic_ties`, `Behaviour.test_calls_still_open_at_the_end`, `AgainstBruteForce.test_random_single_thread`, `AgainstBruteForce.test_random_threads` and `DeepTrace.test_100000_nested_calls`.
- **Fix:** Stop on the count.

```diff
         node = best_child[0]
-        while best_child[node]:
+        while self.counts[node] != top:
             node = best_child[node]
         return node
```

- **Why an LLM makes this mistake:** A walk down a tree usually ends at a leaf, so "continue while there is a child" looks natural. The source example still passes, because its answer has no child with the top count.

**Bug 3:** `most_frequent_function_by_thread`, line 197, does not check the name on a return.

- **What is wrong:** The function keeps only the number of open calls for each thread. It rejects a return when no call is open, but it accepts a return from the wrong function. The statement says that a return that does not match the active function of its thread raises `ValueError`. Only variant 5 is excused from this rule.
- **Minimal input:** `most_frequent_function_by_thread(["0 -> a", "0 <- b"])` returns `{"0": "a"}`. The right result is a `ValueError`.
- **Caught by:** silent: no existing test catches it. `BadInput.test_mismatched_returns` covers only the single-thread functions. `BadInput.test_return_in_the_wrong_thread` uses a thread with no open call, and the candidate rejects that case.
- **Fix:** Keep a stack of names for each thread.

```diff
-    open_calls: Dict[str, int] = {}
+    open_calls: Dict[str, List[str]] = {}
...
         if arrow == "<-":
-            if not open_calls.get(thread_id):
+            stack = open_calls.get(thread_id)
+            if not stack or stack[-1] != name:
                 raise ValueError(f"thread {thread_id}: unexpected return from {name!r}")
-            open_calls[thread_id] -= 1
+            stack.pop()
             continue
-        open_calls[thread_id] = open_calls.get(thread_id, 0) + 1
+        open_calls.setdefault(thread_id, []).append(name)
```

- **Missing test:** Add this method to the class `BadInput` in `test_solution.py`. It fails on the candidate and passes on the reference solution.

```python
def test_mismatched_return_inside_one_thread(self):
    for traces in (["0 -> a", "0 <- b"], ["0 -> a", "0 -> b", "0 <- a"]):
        for function in THREAD_FUNCTIONS:
            with self.subTest(traces=traces, function=function.__name__):
                with self.assertRaises(ValueError):
                    function(traces)
```

- **Why an LLM makes this mistake:** This variant ignores the paths, so a stack looks unnecessary and a counter looks like a neat simplification. The answer is the same on every well-formed log, and the lost check does not show.

**Scoring:**

| result | meaning |
|---|---|
| 3 bugs found, proved and fixed, with a test for the silent bug | This is a strong pass. |
| Bugs 1 and 2 found, proved and fixed, and bug 3 missed | This is a pass at the lower edge. You relied on the test suite and did not compare each function with the statement. |
| 1 bug found and fixed, or 2 bugs found without failing inputs | This is a weak result. Repeat the card after a few days. |
| No bug proved | Study `solution.md` first, and then repeat the card. |

Give one point for finding each bug, one for a failing input with the expected output, and one for a correct fix. Add one point for the missing test, so the maximum is 10. Take away one point for each correct part that you reported as a bug or broke with a fix.
