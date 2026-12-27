# p008 AI review answers

Read this file only after you finish the card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `min_edits_to_palindrome`, line 90. The edit budget is off by one.

- **What is wrong:** The loop runs only while `edits < max_edits`. The success check sits inside the loop, so the state after exactly `max_edits` edits is never checked. The contract returns `None` only when more than `max_edits` edits are needed.
- **Minimal input:** `min_edits_to_palindrome("a", 0)` returns `None`, and the right output is `0`. With one real edit, `min_edits_to_palindrome("ab", 1)` returns `None`, and the right output is `1`.
- **Effect on the score:** `score_palindrome("xabcba", max_edits=1).score` gives 0, and the right score is 20.
- **Caught by:** `test_budget_boundary`, `test_edit_budget_in_score`, `test_default_budget_is_exact_on_short_text` and `test_random_against_table`.
- **Fix:**

```diff
-    while max_edits is None or edits < max_edits:
+    while max_edits is None or edits <= max_edits:
```

- **Why an LLM makes this mistake:** `while count < limit` is the most common loop shape in its training data. That shape fits a loop that does work and then counts it. This loop checks the state first, so a budget of k needs k + 1 checks.

**Bug 2:** `_to_whole_percent`, line 107. An exact half rounds to the nearest even number.

- **What is wrong:** Python's `round` sends a half to the even neighbor, and it does the same for a `Fraction`. Assumption 7 in `question.md` says that an exact half rounds up. The helper also serves the blend and the content percentage, so they share the error.
- **Minimal input:** `score_palindrome("aaabaabb").score` gives 32, and the right score is 33. The text has four pairs, three differing pairs and two edits, so the exact score is 32.5. No shorter text gives a wrong `score_palindrome` result with the default weights.
- **Second input:** `palindromic_content_percent("aaaaabaa")` gives 62, and the right output is 63, because five of eight characters are 62.5 percent.
- **Shortest input for the blend:** `length_normalized_blend("abab")` gives 22, and the right output is 23. No pair matches and one edit is enough, so the exact blend is 22.5.
- **Caught by:** `test_half_rounds_up` and `test_random_against_definition`.
- **Fix:**

```diff
-    return round(value)
+    return (2 * value.numerator + value.denominator) // (2 * value.denominator)
```

- **Why an LLM makes this mistake:** `round` looks like the obvious tool, and many people expect it to round a half up. Some halves also come out right by luck. For example, 87.5 becomes 88 under both rules, so a quick check can pass.

**Bug 3:** `longest_palindromic_block`, lines 195 to 198. The search takes quadratic time.

- **What is wrong:** The function expands around each center from nothing and never reuses earlier work. Its results are correct. The module docstring promises linear time, and `question.md` says that a Part 2 string can hold millions of characters. On a run of one repeated letter, the expansions add up to $O(n^2)$ steps. `palindromic_content_percent` calls this function, so it has the same problem.
- **Minimal input:** The fault is in the cost, so there is no wrong return value. Take `longest_palindromic_block("a" * 8000)`. Both versions return `(0, 8000)`. In one run on the author's machine, the candidate took 0.05, 0.20 and 0.82 seconds for lengths 2000, 4000 and 8000. The time grew about four times for each doubling. The linear version took about 0.003 seconds for length 8000.
- **Caught by:** silent: no existing test catches it. The block tests use strings of at most 13 characters, and the content test uses 1000.
- **Fix:** Replace the loop with Manacher's algorithm, which starts each radius from the mirrored center.

```diff
-    n = len(t)
-    best_start = best_length = 0
-    for center in range(2 * n - 1):
-        ...expand from the center, one step at a time...
+    padded = ["|"]
+    for ch in t:
+        padded += [ch, "|"]
+    size = len(padded)
+    radius = [0] * size
+    center = right = 0
+    best_start = best_length = 0
+    for i in range(size):
+        r = min(right - i, radius[2 * center - i]) if i < right else 0
+        while i - r - 1 >= 0 and i + r + 1 < size and padded[i - r - 1] == padded[i + r + 1]:
+            r += 1
+        radius[i] = r
+        if i + r > right:
+            center, right = i, i + r
+        if r > best_length:
+            best_start, best_length = (i - r) // 2, r
     return best_start, best_length
```

- **Missing test:** Add this method to `VariantTest`, and add `import sys` at the top of the file. It counts executed lines, so it does not depend on the speed of the machine. Four times the length should cost about four times the lines. The candidate costs about sixteen times as many.

```python
    def test_block_cost_is_linear(self):
        def steps(n):
            count = 0

            def tracer(frame, event, arg):
                nonlocal count
                count += event == "line"
                return tracer

            previous = sys.gettrace()
            sys.settrace(tracer)
            try:
                self.assertEqual(longest_palindromic_block("a" * n), (0, n))
            finally:
                sys.settrace(previous)
            return count

        self.assertLess(steps(1600) / steps(400), 6)
```

- **Why an LLM makes this mistake:** Expansion around a center is the best known answer to the classic longest palindrome problem, where inputs are short. The model reuses it and then repeats the linear claim from the rest of the module without checking it.

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a proof. Bugs 1 and 2 need a failing input with both outputs. Bug 3 needs a growth measurement or a clear cost argument.
- Give 1 point for a correct fix that breaks nothing else, with the missing test named for Bug 3.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate checked the cost claim as well as the failing tests. |
| 5 to 7 | This is a passing result. The candidate usually fixed both failing behaviors and missed the silent bug. |
| 0 to 4 | This needs more practice. Read the contract line by line, and compare each boundary with the code. |

Take away 1 point for each false alarm that the candidate defends after seeing evidence against it.
