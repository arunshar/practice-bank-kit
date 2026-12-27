# b012 AI review answers

Do not open this file until you have finished the review. The candidate file holds three planted bugs. The test file catches two of them, and one is silent. The other functions agree with the reference solution.

**Bug 1:** The function is `longest_unique_length_ascii`, at line 63 of `ai_candidate.py`.

- **What is wrong:** The check is `code > ASCII_SIZE`. The table has 128 slots, so the legal codes are 0 to 127. Code 128 passes the check and then reads one slot past the end of the table.
- **Minimal input:** `longest_unique_length_ascii("\x80")`
- **Wrong output:** The call raises `IndexError: list index out of range`.
- **Right output:** The call raises `ValueError`, as assumption 4 in `question.md` requires.
- **Caught by:** `Variants.test_ascii_border` catches it. Other characters outside ASCII, such as `é`, do not expose the bug, because their codes are above 128.
- **Fix:**

```diff
-        if code > ASCII_SIZE:
+        if code >= ASCII_SIZE:
```

- **Why an LLM makes this mistake:** The name `ASCII_SIZE` reads like a largest legal value, but it is a count. The check `code > 127` is common and correct. Replacing 127 with a named constant of 128, without changing the operator, moves the limit by one.

**Bug 2:** The function is `longest_at_most_k_copies`, at line 97 of `ai_candidate.py`.

- **What is wrong:** The code uses `if` where it needs `while`, so `left` moves by at most one step for each new character. The first character of the window is often a different character, and removing it leaves `ch` over the limit. The code then measures a window that is not legal, and later characters make that window longer.
- **Minimal input:** `longest_at_most_k_copies("abba", 1)`
- **Wrong output:** 3. At index 2 the code removes `a` and keeps the window `bb`. At index 3 the count of `a` is only 1, so the window grows to `bba`.
- **Right output:** 2, from the piece `ab`.
- **Caught by:** `Variants.test_k_copies_random` catches it. The fixed examples in `test_k_copies_small` and `test_k_copies_limit_is_reached_exactly` still pass, so a reviewer who tries only those examples sees nothing wrong.
- **Fix:**

```diff
-        if counts[ch] > k:
+        while counts[ch] > k:
```

- **Why an LLM makes this mistake:** A known shortcut for sliding windows uses `if` and never lets the window shrink. That shortcut is safe only when the condition tests the whole window. This condition tests only the newest character. The model joins the short form of one template with the condition of another.

**Bug 3:** The function is `answer_for_line`, at line 33 of `ai_candidate.py`.

- **What is wrong:** The two `removesuffix` calls are independent. The second call removes a final `\r` even when no `\n` followed it. Assumption 5 in `question.md` names only `\n` and `\r\n` as line endings, and it says that a line break anywhere else raises `ValueError`.
- **Minimal input:** `answer_for_line("\r")`. The input `answer_for_line("ab\r")` shows the same bug.
- **Wrong output:** The call returns 0 for `"\r"` and 2 for `"ab\r"`.
- **Right output:** Both calls raise `ValueError`.
- **Caught by:** silent: no existing test catches it. The test `ProgramForm.test_more_than_one_line_is_rejected` has a `\r` in the middle of a line, but it has no line that ends with a lone `\r`.
- **Fix:**

```diff
-    text = line.removesuffix("\n").removesuffix("\r")
+    if line.endswith("\r\n"):
+        text = line[:-2]
+    else:
+        text = line.removesuffix("\n")
```

- **Missing test:** Add this method to the class `ProgramForm`.

```python
    def test_lone_carriage_return_is_rejected(self):
        for line in ("\r", "ab\r"):
            with self.assertRaises(ValueError, msg=repr(line)):
                answer_for_line(line)
```

- **Why an LLM makes this mistake:** The chained call is short, and it gives the right result for all three common forms of a line. The model checks the forms that should be accepted and does not check the forms that should be rejected.

**Scoring:** The card has 3 bugs and 10 points.

- Give 1 point for each bug that you found by its function and line. This part is worth 3 points.
- Give 1 point for each bug that you proved with a failing input, the wrong output and the right output. This part is worth 3 points.
- Give 1 point for each correct fix that keeps the other tests green. This part is worth 3 points.
- Give 1 point for a test that catches the silent bug.
- Subtract 1 point for each correct line that you reported as a bug without a failing input.

| Points | Reading |
|---|---|
| 9 to 10 | You found all three bugs, and you compared the code with the contract as well as with the tests. |
| 6 to 8 | You probably fixed what the tests showed and missed the silent bug. Practice reading the assumptions against each function. |
| 0 to 5 | Practice tracing `abba` by hand, and test every limit at the exact border value. |
