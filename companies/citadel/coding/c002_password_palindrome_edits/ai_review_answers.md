# c002 AI review answers

Do not read this file before you finish the card. The candidate has 3 planted bugs. It passes 23 of the 31 tests as shipped. `min_block_changes` and the input checks are correct.

**Bug 1:** `min_periodic_changes`, line 67, `for r in range(k // 2)`.

- **What is wrong:** The loop stops before the middle offset when `k` is odd. The middle letter is free inside one block, but the repeating rule still needs the middle letters of all blocks to be equal. The loop never counts that group. When `k` is 1, the loop does not run at all.
- **Minimal input:** `min_periodic_changes("ab", 1)` returns 0, and the right answer is 1. At `k = 3`, `min_periodic_changes("aaaaba", 3)` returns 0, and the right answer is 1, because the two middle letters are `a` and `b`.
- **Caught by:** `PeriodicRule.test_middle_offset` and `PeriodicRule.test_period_one_makes_all_letters_equal` catch it directly. `RuleSeparation.test_one_input_gives_three_answers`, `Adversarial.test_all_letters_tied`, `LargeInput.test_largest_size_for_small_and_large_k` and both `Randomized` tests also fail.
- **Fix:** Visit the middle offset, and take its letters only once.

```diff
-    for r in range(k // 2):
+    for r in range((k + 1) // 2):
         mirror = k - 1 - r
-        changes += _group_cost(password[r::k] + password[mirror::k])
+        pool = password[r::k]
+        if mirror != r:
+            pool += password[mirror::k]
+        changes += _group_cost(pool)
```

- **Incomplete fix to watch for:** Changing only the range takes the middle letters twice, so the middle group costs double. `min_periodic_changes("ab", 1)` then returns 2.
- **Why an LLM makes this mistake:** `k // 2` is the usual bound for a palindrome check, and it is correct in `min_block_changes` just above. The model carries the pattern over to a rule where the middle letter is no longer free.

**Bug 2:** `min_window_changes`, lines 82 to 86. There is no case for `k == len(password)`.

- **What is wrong:** The step from position `i` to position `i + 2` needs two neighboring windows. When `k` equals the password length, there is only one window. The password only has to be a palindrome, but the code still forces each parity class to one letter and charges too much.
- **Minimal input:** `min_window_changes("abba", 4)` returns 2, and the right answer is 0. For an odd length, `min_window_changes("abcba", 5)` returns 1, and the right answer is 0.
- **Caught by:** `WindowRule.test_one_window_is_a_plain_palindrome` and both `Randomized` tests.
- **Fix:** Send the single-window case to the block rule.

```diff
     if k == 1:
         return 0
+    if k == len(password):
+        return min_block_changes(password, k)
     if k % 2 == 0:
```

- **Why an LLM makes this mistake:** The parity result is a neat fact, and the model states it as if it always holds. It handles the visible special case `k == 1` and does not go back to check that a second window exists.

**Bug 3:** `repair_periodic_password`, line 100, `Counter(ch for i, ch in enumerate(password) if i % k in offsets)`.

- **What is wrong:** The answer is correct, but the code scans the whole password again for each offset. The time is $O(n \cdot k)$, which is quadratic when `k` is close to `n`. The docstring claims $O(n)$. With `n = k = 200000`, the loop does about $2 \cdot 10^{10}$ steps.
- **Minimal input:** `repair_periodic_password("abcdefghij" * 2000, 4000)` returns the right password, but it took about 3 to 8 seconds in our runs. The right behavior is the same password in a few milliseconds, and the fixed code took less than 0.03 seconds.
- **Caught by:** silent: no existing test catches it. `LargeInput` times the three counting functions and never calls the repair function. The other tests call the repair function only on short passwords.
- **Fix:** Read only the letters at the offsets in the group. The set already holds the middle offset once.

```diff
-        counts = Counter(ch for i, ch in enumerate(password) if i % k in offsets)
+        counts: Counter[str] = Counter()
+        for offset in offsets:
+            counts.update(password[offset::k])
```

- **Why an LLM makes this mistake:** The filter reads like the definition of the group, so it looks clean and gives correct results. The scan is hidden inside a generator expression, and the short examples never show its cost.

Add this method to the `LargeInput` class in `test_solution.py` to catch the bug. That file already imports `time` and `repair_periodic_password`.

```python
    def test_repair_is_linear_for_large_k(self):
        k = 4000
        s = "abcdefghij" * 2000
        begin = time.perf_counter()
        fixed = repair_periodic_password(s, k)
        elapsed = time.perf_counter() - begin
        self.assertTrue(periodic_ok(fixed, k))
        self.assertEqual(distance(s, fixed), min_periodic_changes(s, k))
        # Linear code needs a few milliseconds, so this limit is loose.
        self.assertLess(elapsed, 1.0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

| Points | What earns them |
|---|---|
| 1 | You name the function and explain what is wrong. |
| 1 | You prove it with an input, the wrong output and the right output. For Bug 3, a timing or a clear step count is the proof. |
| 1 | You fix it, and the fix breaks nothing else. |

- **8 or 9 points:** This is a strong result. You found the silent bug, and you named the missing timing test.
- **5 to 7 points:** This is a pass in most rounds. You probably relied on the failing tests and did not check the running time of each function.
- **4 points or fewer:** Practice again. For each function, test `k = 1`, an odd `k` and `k = n`, and then work out the cost of each loop.

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
