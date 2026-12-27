# s014 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `count_suffix_max_with_policy` | 42 to 54 | yes |
| 2 | `RangeMaxCounter.update` | 119 | yes |
| 3 | `GrowingSuffixMax.query` | 88 | no |

**Bug 1:** `count_suffix_max_with_policy`, lines 42 to 54, checks the policy name only after it meets an invalid position.

- **What is wrong:** Assumption 8 in `question.md` says that an unknown `on_invalid` value raises `ValueError`. The check sits in the last `else` branch of the loop, on line 54. The loop never reaches that branch when every position is valid or when `query` is empty. A misspelled policy then goes unnoticed until the first bad position arrives.
- **Minimal input:** `count_suffix_max_with_policy([1], [0], "ignore")` returns `[1]`. The right result is a `ValueError`.
- **Caught by:** `InvalidPolicy.test_unknown_policy`.
- **Fix:** Check the argument before any other work. The last `else` branch can then go.

```diff
+    if on_invalid not in ("raise", "skip", "sentinel"):
+        raise ValueError(f"unknown on_invalid policy: {on_invalid!r}")
     counts = _suffix_counts(nums)
```

- **Why an LLM makes this mistake:** A chain of branches that ends in an error looks complete, and the error message is right there in the code. The model checks that each policy has a branch. It does not ask whether the branches run at all for ordinary input.

**Bug 2:** `RangeMaxCounter.update`, line 119, stops the walk to the root when only the maximum is unchanged.

- **What is wrong:** Each tree node stores a maximum and a count. An update can leave the maximum alone and still change the count. The loop then breaks before it stores the new pair, so that node and its ancestors keep an old count.
- **Minimal input:** Build `r = RangeMaxCounter([1, 2])` and call `r.update(0, 2)`. The list is now `[2, 2]`, but `r.query(0, 2)` returns 1. The right output is 2. The bug also works in the other direction. For `[2, 2]` and `update(0, 1)`, the query returns 2, and the right output is 1.
- **Caught by:** `Ranges.test_small` and `Ranges.test_random_against_brute`.
- **Fix:** Compare the whole pair. Removing the early exit is also correct.

```diff
-            if merged[0] == self._tree[node][0]:
+            if merged == self._tree[node]:
```

- **Why an LLM makes this mistake:** Stopping early when the maximum is unchanged is a correct speedup for a plain maximum tree. The model carries it over to a tree that stores two facts and does not update the condition.

**Bug 3:** `GrowingSuffixMax.query`, line 88, adds the float `0.5` to an integer.

- **What is wrong:** The search needs a bound just above the negated maximum. Adding `0.5` turns the bound into a 64-bit float, which cannot hold every large integer. The bound can round back to the negated maximum, and the count is then 0. It can also round past a neighboring value, and the count is then too large. Values above the float range raise `OverflowError`. The question sets no limit on the size of a value, and the tests for the base function already use values near $10^{30}$. Every value whose absolute value is below $2^{52}$ is safe.
- **Minimal input:** `GrowingSuffixMax([2**53]).query(0)` returns 0, and the right output is 1. `GrowingSuffixMax([2**60 + 100, 2**60 + 50]).query(0)` returns 2, and the right output is 1.
- **Caught by:** silent: no existing test catches it. `BaseProblem.test_values_beyond_64_bits` calls only `count_suffix_max`, and the tests in `Growing` use small values.
- **Fix:** Values are integers, so the next integer is an exact bound.

```diff
-        end = bisect_left(self._negated, self._negated[first] + 0.5)
+        end = bisect_left(self._negated, self._negated[first] + 1)
```

A call to `bisect_right(self._negated, self._negated[first])` is also exact.

- **Why an LLM makes this mistake:** Adding a half is a common way to land between two integers, and it works for all the small examples. Python integers have no size limit, so nothing in the line warns that the sum becomes a float.
- **Missing test:** Add this method to `Growing` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_values_beyond_float_precision(self):
        self.assertEqual(GrowingSuffixMax([2**53]).query(0), 1)
        big = 10**30
        g = GrowingSuffixMax([-big, big, big - 1, big])
        self.assertEqual([g.query(i) for i in range(4)], [2, 2, 1, 1])
        close = GrowingSuffixMax([2**60 + 100, 2**60 + 50])
        self.assertEqual(close.query(0), 1)
        self.assertEqual(GrowingSuffixMax([10**400]).query(0), 1)
```

**Lines that look wrong but are right:**

- In `_suffix_counts`, `best` starts as `None`, so negative values work.
- In `append`, the loop removes an entry only when its negated value is strictly larger than the new one. Equal values stay, and ties are counted.
- In `_merge`, `max(a, b)` compares pairs. The maxima differ on that line, so the larger maximum always decides.
- The tree size need not be a power of two, because the order of merging does not affect a maximum or its count.

**Scoring:** Give up to 3 points per bug, for a total of 9.

| Points | For each bug |
|---|---|
| 1 | The candidate names the right line and says what is wrong. |
| 1 | The candidate gives a failing input with the wrong output and the right output. |
| 1 | The fix is small and correct, and the candidate names the test that covers it or writes the missing one. |

- **8 to 9 points:** This is a strong result. The candidate found all three bugs, including the silent one.
- **5 to 7 points:** This is a passing result. The candidate usually fixed both bugs that the tests show and missed the silent one or its test.
- **0 to 4 points:** Practice this card again. Read the code against the assumptions before you run the tests.

Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
