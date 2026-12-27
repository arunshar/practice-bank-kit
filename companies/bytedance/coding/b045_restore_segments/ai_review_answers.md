# b045 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Kind | Caught by an existing test |
|---|---|---|---|---|
| 1 | `_is_valid_text` | 22 | missed edge case in the input check | yes |
| 2 | `_furthest_ends` | 74 | a variant that ignores one rule | yes |
| 3 | `count_splits` | 147 | hidden quadratic step | no |

**Bug 1:** `_is_valid_text`, line 22, accepts characters that are not ASCII digits.

- **What is wrong:** `str.isdigit` is true for the digits of other scripts and for characters such as the superscript two. Assumption 4 allows only the ten ASCII digits, and any other character must give an empty list. All four public functions use this helper, so all four are wrong.
- **Minimal input:** `restore_ip_addresses("\u0661" * 4)` uses the Arabic digit one. It returns one address made of four Arabic digits, and the right output is `[]`. The input `"111\u00b2"` ends with a superscript two. There the function raises `ValueError` inside `int`, and the right output is again `[]`.
- **Caught by:** `BaseTests.test_non_ascii_digits_and_other_characters`.
- **Fix:**

```diff
-    return digits.isdigit()
+    return digits.isascii() and digits.isdigit()
```

- **Why an LLM makes this mistake:** `isdigit` is the usual way to test for digits in Python, and its name says what the model wants. The difference appears only with characters that example inputs almost never contain. The docstring says "decimal digits", so the check and its description seem to agree.

**Bug 2:** `_furthest_ends`, line 74, treats a limit of 0 as no limit.

- **What is wrong:** The test `if max_value` is false for `None` and also for `0`. With `max_value=0` the code sets `limit` to `None`, so every segment without a leading zero passes. Only `None` may remove the limit, and assumption 2 says that both ends of the range are valid. The list, the iterator and the count all use this helper.
- **Minimal input:** `split_into_segments("1", 1, 0)` returns `["1"]`, and the right output is `[]`. `count_splits("1", 1, 0)` returns `1`, and the right output is `0`.
- **Caught by:** `GeneralTests.test_other_limits`, through the input `"001"` with `k = 3`, and `GeneralTests.test_random_against_brute_force`. The input `"000"` with a limit of 0 still passes, because zeros are valid with or without the limit.
- **Fix:**

```diff
-    limit = str(max_value) if max_value and max_value < 10 ** n else None
+    limit = str(max_value) if max_value is not None and max_value < 10 ** n else None
```

- **Why an LLM makes this mistake:** `if value` is a common short test for an optional argument, and it is correct when 0 cannot occur. The model writes the check for `None` correctly in `_validate`, where 0 is accepted as a legal limit. It then uses the short form in the next function and does not compare the two.

**Bug 3:** `count_splits`, line 147, adds up a whole slice for every start position.

- **What is wrong:** The slice `ways[i + 1:furthest[i] + 1]` has at most three entries when the limit is 255. Without a limit it can reach the end of the string, so one row costs $O(n^2)$ and the function costs $O(n^2 k)$. A very large `max_value` has the same effect. The module docstring promises $O(nk)$ table steps, and `question.md` allows $n$ and $k$ of about 1,500. The returned counts are always correct, so only the running time is wrong.
- **Minimal input:** A small input cannot show this bug, because the output is right. Use `count_splits("9" * 1000, 500, None)`. The right output is `math.comb(999, 499)`, and both versions return it. In one run on a laptop, they took these times with `k = n / 2`:

| `n` | Candidate | Fixed |
|---|---|---|
| 250 | 0.05 s | 0.002 s |
| 500 | 0.49 s | 0.009 s |
| 1,000 | 4.75 s | 0.04 s |
| 1,500 | 19.7 s | 0.15 s |

  When `n` and `k` both double, an $O(nk)$ function should take about four times as long. The candidate takes about nine to ten times as long. Part of that growth above the expected factor of eight comes from adding larger integers.
- **Caught by:** silent: no existing test catches it. `test_large_k_does_not_hit_the_recursion_limit` uses `k = 1500`, but it keeps the limit of 255. `test_very_long_segment_without_a_limit` removes the limit, but it uses only `k = 2`.
- **Fix:** Keep a running suffix sum, so that each range of ends costs one subtraction.

```diff
     for _ in range(k):
-        ways = [sum(ways[i + 1:furthest[i] + 1]) for i in range(n)] + [0]
+        suffix = [0] * (n + 2)
+        for i in range(n, -1, -1):
+            suffix[i] = suffix[i + 1] + ways[i]
+        ways = [suffix[i + 1] - suffix[furthest[i] + 1] for i in range(n)] + [0]
```

- **Why an LLM makes this mistake:** The line is a direct translation of the recurrence, and it is fast for the main IPv4 case. The cost of `sum` over a slice is easy to miss, because no inner loop is visible. The model counts the table entries, writes $O(nk)$, and does not check the cost of one entry in the variant without a limit.
- **Missing test:** Add `import time` and `from math import comb` at the top of `test_solution.py`, and add this method to `GeneralTests`. It fails on the original candidate, and it passes on the fixed version and on the reference solution. The limit of one second leaves a wide margin on both sides on the laptop above. Raise `n` if a much faster machine makes the original candidate pass.

```python
    def test_count_without_a_limit_is_fast(self):
        began = time.perf_counter()
        self.assertEqual(count_splits("9" * 1000, 500, None), comb(999, 499))
        self.assertLess(time.perf_counter() - began, 1.0)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `restore_ip_addresses` stops with `break` at the first invalid segment. A longer segment from the same start breaks the same rule, so no address is lost.
- The loop in `restore_ip_addresses` slices past the end of the string. Python returns a shorter slice, and the length test on the next line stops the loop.
- `_furthest_ends` compares numbers as strings. Both strings have the same length and no leading zero, so the order is the same as the order of the numbers.
- `_furthest_ends` drops a limit of `10 ** n` or more. A segment has at most `n` digits, so it can never exceed such a limit.
- `iter_splits` raises `ValueError` at the call. It is a normal function that returns the generator `_walk`, so the check does not wait for the first item.
- `_walk` stores a table of about `n * k` positions. The reference solution does the same, and the table keeps the search out of dead ends.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with an input, the wrong result and the right result. For Bug 3, measured times at two sizes or a clear worst-case argument count as proof. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by checking the promised cost against the variant without a limit.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each helper against the assumptions before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
