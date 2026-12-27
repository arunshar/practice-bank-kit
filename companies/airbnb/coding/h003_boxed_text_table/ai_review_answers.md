# h003 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`. Each "wrong output" below comes from a run of that file.

**Bug 1:** `wrap_article`, line 99, breaks ties the wrong way.

- **What is wrong:** The inner loop tries the ends of the first line from the shortest to the longest. The strict `<` keeps the first of several equal costs, which is the shortest first line. The statement asks for the longest first line, then the longest second line, and so on.
- **Minimal input:** `wrap_article("aa bb cc", 5)`
- **Wrong output:** `["aa", "bb cc"]`
- **Right output:** `["aa bb", "cc"]`
- **Caught by:** `TestWrap.test_two_wide_words_force_a_choice_between_lone_words` is the most direct test. `TestWrap.test_lone_word_is_avoided`, `TestWrap.test_width_30_example`, `TestWrap.test_against_every_wrap` and several table and box tests also fail, because they all use `wrap_article`. Eleven tests fail when this is the only bug left.
- **Why an LLM makes this mistake:** The strict comparison is the usual way to write a minimum. The number of one-word lines and the number of lines are still optimal, so the result looks right unless someone checks the tie rule.

```diff
-            if candidate < cost[i]:
+            if candidate <= cost[i]:
```

**Bug 2:** `render_columns`, lines 232 and 233, does not balance the columns.

- **What is wrong:** The code gives every column the rounded-up height until the lines run out. The last columns can then be short by more than one line, or empty. The statement says that heights differ by at most one line and that the leftmost columns take the extra lines.
- **Minimal input:** `render_columns("a b c d", 3, 3)`. The article wraps to four lines of one letter.
- **Wrong output:** The column heights are 2, 2 and 0.

```text
+---+---+---+
| a | c |   |
| b | d |   |
+---+---+---+
```

- **Right output:** The column heights are 2, 1 and 1.

```text
+---+---+---+
| a | c | d |
| b |   |   |
+---+---+---+
```

- **Caught by:** `TestColumns.test_uneven_split` and `TestColumns.test_reading_order_and_heights`.
- **Why an LLM makes this mistake:** Slicing a list into chunks of the rounded-up size is a very common idiom. It gives the right box height, and it is also correct when the lines divide evenly.

```diff
-    height = -(-len(lines) // n_columns)
-    return _draw_box([[(lines[c * height:(c + 1) * height], width) for c in range(n_columns)]])
+    each, extra = divmod(len(lines), n_columns)
+    row: list[Cell] = []
+    start = 0
+    for c in range(n_columns):
+        end = start + each + (1 if c < extra else 0)
+        row.append((lines[start:end], width))
+        start = end
+    return _draw_box([row])
```

**Bug 3:** `_is_mark`, line 39, misses punctuation tokens of several characters.

- **What is wrong:** `token in punctuation` is a substring test on the string `.,;:!?`. It works for one mark, but `...`, `?!` and `.5` are not substrings, so the code treats them as words. The assumptions in `question.md` say that the test looks at the first character of a token. The helper feeds `wrap_words`, `wrap_article` and `wrap_overflow`, so all three can start a line with punctuation.
- **Minimal input:** `wrap_words("Hello world ...", 11)`
- **Wrong output:** `["Hello world", "..."]`
- **Right output:** `["Hello", "world ..."]`
- **Second input:** `wrap_overflow("Hello world ...", 11)` also returns `["Hello world", "..."]`, and the right output is `["Hello world ..."]`.
- **Caught by:** silent: no existing test catches it. The random tests use only single marks. The only `...` in the tests is the first token of an article, and a first token may be punctuation.
- **Why an LLM makes this mistake:** `x in some_string` reads like a set membership test, and every example in the statement uses a single mark. The rule about the first character appears only in the list of assumptions.

```diff
-    return token in punctuation
+    return token[0] in punctuation
```

This test method catches the bug. Add it to `TestWrap`:

```python
    def test_mark_of_several_characters_stays_with_its_word(self):
        self.assertEqual(wrap_words("Hello world ...", 11), ["Hello", "world ..."])
        self.assertEqual(wrap_article("aa bb ?!", 5), ["aa", "bb ?!"])
        self.assertEqual(wrap_overflow("Hello world ...", 11), ["Hello world ..."])
```

Bug 1 hides Bug 3 in `wrap_article("aa bb ?!", 5)`, because the wrong tie-break happens to return the right lines. After you fix only Bug 1, the same call returns `["aa bb", "?!"]`. Use `wrap_words` to prove Bug 3 on its own.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the broken rule and the line.
- Give 1 point for a failing input with the wrong and the right output.
- Give 1 point for a correct and small fix.
- A score of 8 or 9 is strong, because it requires real work on the silent bug.
- A score of 6 or 7 is a pass. It usually means that both bugs behind the failing tests were found, proved and fixed.
- A score of 5 or less means that you should repeat the card after you read the assumptions in `question.md` again.
- Take away 1 point for each correct piece of code that you report as a bug without a failing input.
