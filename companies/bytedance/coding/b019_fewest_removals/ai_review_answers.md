# b019 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Kind | Caught by an existing test |
|---|---|---|---|---|
| 1 | `_schedule` | 84 | wrong tie-break | yes |
| 2 | `fewest_removals_with_capacity` | 134 | closed interval in place of half-open | yes |
| 3 | `intervals_to_remove` | 64 | hidden quadratic step | no |

**Bug 1:** `_schedule`, line 84, ignores the second goal when the first goal is tied.

- **What is wrong:** The code compares only `take[0]` with `skip[0]`. On a tie it always skips the interval, so the second part of the score never decides anything. Assumption 2 says that the second goal breaks ties. The helper serves both length functions, so both are wrong.
- **Minimal input:** `fewest_removals_longest_rest([[1, 2], [1, 5]])` returns `(1, 1)`, and the right output is `(1, 4)`. For the other function, `longest_total_length([[1, 3], [1, 2], [2, 3]])` returns `(2, 2)`, and the right output is `(2, 1)`. The input order matters in the second case. With `[1, 3]` in last place, the code returns the right answer by luck.
- **Caught by:** `test_length_breaks_a_tie_on_removals`, `test_removals_break_a_tie_on_length` and `LengthVariants.test_random_against_brute_force`.
- **Fix:**

```diff
         skip = best[i]
-        best.append(take if take[0] > skip[0] else skip)
+        best.append(max(skip, take))
```

- **Why an LLM makes this mistake:** Standard weighted interval scheduling has one score, and its usual step is "take it if it is larger". The model adds the second value to the tuple but keeps the comparison from the one-score version. The code then looks as if it handles ties, because it carries both values everywhere.

**Bug 2:** `fewest_removals_with_capacity`, line 134, keeps a room busy when its interval ends exactly at the new start.

- **What is wrong:** `bisect_left(open_ends, start)` counts only the ends that are strictly before `start`. An interval that ends at `start` stays in the list and still uses a room. Assumption 3 says that touching intervals do not overlap in any follow-up, so that room is free.
- **Minimal input:** `fewest_removals_with_capacity([[1, 2], [2, 3]], 1)` returns `1`, and the right output is `0`.
- **Caught by:** `test_capacity_examples`, `test_capacity_random` and `test_functions_agree_at_the_largest_size`.
- **Fix:** Remove the unused import of `bisect_left` as well.

```diff
-        finished = bisect_left(open_ends, start)
+        finished = bisect_right(open_ends, start)
         del open_ends[:finished]
```

- **Why an LLM makes this mistake:** `bisect_left` and `bisect_right` differ only when values are equal, and both read naturally as "find the finished ones". The model picks one without testing the equal case. The same file uses `bisect_right` for the same rule in `_schedule`, so comparing the two lines exposes the bug.

**Bug 3:** `intervals_to_remove`, line 64, searches a list once for every interval.

- **What is wrong:** `_greedy_keep` returns a list, so `i not in kept` scans that list from the front. With `n` intervals and up to `n` kept ones, the function takes $O(n^2)$ time. The module docstring promises $O(n \log n)$, and the limit is `n = 2 * 10^5`. The returned positions are always correct, so only the running time is wrong.
- **Failing input:** A small input cannot show this bug, because the output is right. Use `[(i, i + 1) for i in range(n)]`, where every interval stays. The right output is `[]`, and it should arrive in a few milliseconds. In one run on a laptop, the candidate and the fixed version took these times:

| `n` | Candidate | Fixed |
|---|---|---|
| 10,000 | 0.32 s | 0.002 s |
| 20,000 | 1.30 s | 0.004 s |
| 40,000 | 5.03 s | 0.009 s |

  The candidate's time grows about four times when `n` doubles, which is the sign of a quadratic step. By that rule, the largest reported size would take about two minutes. I estimated that figure and did not run it.
- **Caught by:** silent: no existing test catches it. The two tests at the largest size never call `intervals_to_remove`, and its own tests use at most seven intervals.
- **Fix:**

```diff
-    kept = _greedy_keep(intervals)
+    kept = set(_greedy_keep(intervals))
     return [i for i in range(len(intervals)) if i not in kept]
```

- **Why an LLM makes this mistake:** The line reads like plain English and gives the right answer on every small example. The cost depends on the return type of a helper that is defined elsewhere in the file. The model writes each function on its own and does not check that type again.
- **Missing test:** Add `import time` at the top of `test_solution.py`, and add this method to `FollowUps`. It fails on the original candidate and passes on the reference solution. The limit of one second leaves a wide margin on both sides.

```python
    def test_positions_at_a_large_size(self):
        n = 40_000
        chain = [(i, i + 1) for i in range(n)]
        began = time.perf_counter()
        self.assertEqual(intervals_to_remove(chain), [])
        self.assertLess(time.perf_counter() - began, 1.0)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `_greedy_keep` sorts only by end and has no rule for equal ends. Two intervals with the same end always overlap, so at most one of them can stay, and the choice does not change the count.
- `best[bisect_right(ends, start)]` in `_schedule` never reads a missing entry. Every interval has `start < end`, so the index is at most `i`.
- `open_ends.pop()` removes the interval that ends last, which may be the new one. That is the right choice, because it leaves the smallest ends for later intervals.
- `insort` and `del` on a list cost up to $O(c)$ per interval for capacity $c$. The docstring states this cost, and the reference solution does the same.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with an input, the wrong result and the right result. For Bug 3, measured times at two sizes count as proof. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by checking the cost of each line against the limit on `n`.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
