# b005 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `is_valid_stream` | 116 | yes |
| 2 | `first_error` | 103 | yes |
| 3 | `is_valid_with_pairs` | 65 | no |

**Bug 1:** `is_valid_stream`, lines 116 and 117, treats an empty chunk as the end of the input.

- **What is wrong:** The loop runs `break` when a chunk is empty, so it never reads the chunks after it. Assumption 9 says that a chunk can be empty. The iterator itself signals the end of the input, so the check is not needed.
- **Minimal input:** `is_valid_stream(["(", "", ")"])` returns `False`, and the right output is `True`. The bug can also accept bad input. `is_valid_stream(["", ")"])` returns `True`, and the right output is `False`.
- **Caught by:** `test_stream_cases` and `test_stream_random`.
- **Fix:**

```diff
     for chunk in chunks:
-        if not chunk:
-            break
         for ch in chunk:
```

- **Why an LLM makes this mistake:** An empty result from `file.read(size)` does mean the end of the file, and that loop is very common in training data. The model copies the idiom into a function that takes an iterable, where an empty string has no such meaning.

**Bug 2:** `first_error`, line 103, reports the innermost open bracket.

- **What is wrong:** `stack[-1]` is the top of the stack, which is the bracket that opened last. Assumption 8 asks for the leftmost open bracket, which is the bottom of the stack.
- **Minimal input:** `first_error("((")` returns `(1, "unclosed_opener")`, and the right output is `(0, "unclosed_opener")`. An input with only one open bracket, such as `"()("`, hides the bug because the top and the bottom are the same item.
- **Caught by:** `test_first_error_cases` and `test_first_error_random`. The test `test_first_error_in_a_deep_string` misses it, because its string has only one bracket left open.
- **Fix:**

```diff
     if stack:
-        index, _ = stack[-1]
+        index, _ = stack[0]
         return index, "unclosed_opener"
```

- **Why an LLM makes this mistake:** Stack code nearly always reads the top, so `stack[-1]` is the likely next token. Some real tools also report the innermost bracket. The model picks a familiar rule and does not check the one in the statement.

**Bug 3:** `is_valid_with_pairs`, lines 65 and 66, returns before it checks the table.

- **What is wrong:** The odd-length shortcut comes before the table check. For a text of odd length, a bad table gives `False` and no error. Assumption 6 says that a bad table raises `ValueError`, whatever the text is. The caller would read `False` as "the text is invalid" and would not learn that the table is wrong.
- **Minimal input:** `is_valid_with_pairs("|", {"|": "|"})` returns `False`, and the right result is a `ValueError`. With the text `""` or `"||"` the same table does raise the error.
- **Caught by:** silent: no existing test catches it. `test_bad_tables_raise` passes only the empty string as the text, and its length is even.
- **Fix:** Delete the shortcut. Moving it below the table check also works.

```diff
-    if len(text) % 2 == 1:
-        return False
-
     symbols = [*pairs.keys(), *pairs.values()]
```

- **Why an LLM makes this mistake:** The shortcut is a well-known trick for this problem, and it is correct in `is_valid`. The model repeats it at the top of a similar function. That function has a second duty, which is to validate its arguments, and the early return skips it.
- **Missing test:** Add this method to `TestVariants` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_bad_table_raises_for_every_text_length(self):
        for text in ("", "(", "()", "(()"):
            for table in ({"|": "|"}, {"(": ")", "<": ")"}, {"(": ""}, {"<<": ">"}):
                with self.subTest(text=text, table=table):
                    with self.assertRaises(ValueError):
                        is_valid_with_pairs(text, table)
```

**Correct code that can look wrong:** Do not count these as bugs.

- The odd-length shortcut in `is_valid` is correct, because a string of odd length is always invalid in the base problem.
- `is_valid_ignoring_text` has no such shortcut, and that is right. The skipped characters also count toward the length, so `"(a)"` is valid with an odd length.
- The walk to the left in `is_valid_constant_space` cannot run past index 0. The counter was positive, so an open partner exists.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the assumptions.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
