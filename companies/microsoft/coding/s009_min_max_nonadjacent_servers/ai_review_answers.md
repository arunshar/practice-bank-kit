# s009 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `min_largest_value_on_ring` | 96 | yes |
| 2 | `min_largest_for_every_k` | 135 | yes |
| 3 | `choose_servers` | 71 | no |

**Bug 1:** `min_largest_value_on_ring`, line 96, uses the capacity of a row for a ring.

- **What is wrong:** A row of `n` servers holds up to `(n + 1) // 2` chosen servers. A ring with `n >= 2` holds only `n // 2`, because the last server touches server 0. The two limits differ when `n` is odd and at least 3. For the one value of `k` between them, no valid choice exists and no limit works. The binary search then ends at `max(values)` and returns it as if it were an answer.
- **Minimal input:** `min_largest_value_on_ring([1, 2, 3], 2)` returns `3`, and the right result is a `ValueError`, because any two of the three servers are neighbors.
- **Caught by:** `RingTests.test_invalid_input` and `RingTests.test_random`.
- **Fix:**

```diff
     n = len(values)
-    _validate(values, k, (n + 1) // 2)
+    _validate(values, k, 1 if n == 1 else n // 2)
     if n == 1:
```

- **Why an LLM makes this mistake:** The expression `(n + 1) // 2` appears in the statement and fits the other base functions, so the model repeats it. The ring rule does appear in the two-row check below, which makes the function look complete. The expression is also right for a ring of one server and for every even `n`.

**Bug 2:** `min_largest_for_every_k`, line 135, adds at most one answer for each distinct value.

- **What is wrong:** The outer loop switches on all servers with the same value before it checks the capacity. Several equal servers can raise the capacity by 2 or more, and then several values of `k` get the same answer. The `if` appends only one of them. The list then has missing entries, and later answers can move to the wrong `k`.
- **Minimal input:** `min_largest_for_every_k([4, 4, 4])` returns `[4]`, and the right output is `[4, 4]`.
- **Caught by:** `EveryKTests.test_random` and `AdversarialTests.test_long_rows_agree_for_every_k`. The test `EveryKTests.test_examples` misses it, because no example there has equal values.
- **Fix:**

```diff
-        if capacity > len(answers):
+        while capacity > len(answers):
             answers.append(value)
```

- **Why an LLM makes this mistake:** The usual version handles one server at a time, and its capacity grows by 0 or 1 at each step, so `if` is correct there. The model groups equal values to look tidy and keeps the old check. The change of loop breaks the fact that the check relied on.

**Bug 3:** `choose_servers`, line 71, searches the whole list of chosen servers at every step.

- **What is wrong:** `index - 1 not in chosen` reads a Python list from its start, so one test takes O(k) time. The scan becomes O(nk), while it should add only O(n) time. The output is always correct, but the function is too slow at the stated limit of 100000 servers. The indices are added in increasing order, so only the last one can be the left neighbor.
- **Minimal input:** `choose_servers([1] * 100_000, 50_000)` took about 39 seconds in one run on the machine that built this card. The fixed version took about 0.01 seconds there. Both return `[0, 2, 4, ..., 99998]`. The wrong result here is the running time, so no small input shows the bug.
- **Caught by:** silent: no existing test catches it. `BaseTests.test_large_input_is_fast` times only `min_largest_value`, and every test of `choose_servers` uses at most 9 servers.
- **Fix:**

```diff
-        if value <= limit and index - 1 not in chosen:
+        if value <= limit and (not chosen or chosen[-1] != index - 1):
             chosen.append(index)
```

- **Why an LLM makes this mistake:** The line reads almost like the rule in the statement, "the left neighbor is not chosen". The same words would be fast if `chosen` were a set. The function must return a list, so the model uses one container for both jobs and does not count the cost of `in`.
- **Missing test:** Add this method to `ChooseTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution. It uses 40000 servers so that the slow version still finishes in a few seconds.

```python
    def test_large_input_is_fast(self):
        values = [1] * 40_000
        start = time.perf_counter()
        chosen = choose_servers(values, 20_000)
        self.assertLess(time.perf_counter() - start, 1)
        self.assertEqual(chosen, list(range(0, 40_000, 2)))
```

**Correct code that can look wrong:** Do not count these as bugs.

- `_count_within` does not stop when it reaches `k`. That is right, because it still reads each server at most once, and the callers compare the full count with `k`.
- `_search` computes `(low + high) // 2`. Python integers do not overflow, and `//` rounds down for negative numbers too, so `middle` is always below `high`.
- `_search` never tests `max(values)`. That is right as long as the caller has checked that `k` servers fit.
- `choose_servers` looks up index -1 when `index` is 0. That is safe, because -1 is never in the list.
- `min_largest_for_every_k` writes the new run length at the new server and at both ends, and it leaves old numbers inside the run. That is right, because later steps read only the ends of a run.
- `min_largest_for_every_k` validates with `k = 1` and a limit of `n`. That is right, because the function has no `k` of its own and only needs the checks on `values`.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with an input, the wrong result and the right result. For Bug 3, a timing at a large size counts as proof. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by checking the cost of each line against the limits.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice checking each function against its own rule and its own cost before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
