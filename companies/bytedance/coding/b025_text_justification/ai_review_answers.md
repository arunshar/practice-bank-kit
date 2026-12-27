# b025 AI review answers

Do not read this file before your timed attempt at [ai_review.md](ai_review.md).

The candidate has 3 planted bugs. Four existing test methods fail at the start, so the summary line reports 54/58.

| Bug | Function | Kind | Existing tests |
|---|---|---|---|
| 1 | `_align`, reached from `layout_page` | rounding rule for an odd number of spaces | caught |
| 2 | `balanced_lines` | wrong tie-break | caught |
| 3 | `justify_stream` | missed input check in a variant | silent |

`justify` and `justify_breaking` are correct.

**Bug 1:** `_align`, line 107 (`return text.center(width)`), is reached from `layout_page`.

- **What is wrong:** The contract says that an odd spare space goes on the right when a line is centered. Python's `str.center` picks the side from the parity of the width. When the number of spare spaces is odd and the width is also odd, it puts the extra space on the left.
- **Minimal input:** `layout_page([["ab"]], ["center"], 3)`.
- **Wrong output:** `["*****", "* ab*", "*****"]`.
- **Right output:** `["*****", "*ab *", "*****"]`.
- **Caught by:** `TestLayoutPage.test_center_puts_the_odd_space_on_the_right` and `TestLayoutPage.test_random_against_slow_version`. The test `test_all_alignments` passes, because it uses an even width.
- **Fix:**

```diff
-    return text.center(width)
+    left = (width - len(text)) // 2
+    return (" " * left + text).ljust(width)
```

- **Why an LLM makes this mistake:** The names `ljust`, `rjust` and `center` look like a matching set, so the third call seems as safe as the first two. The side of the odd space depends on the width, and a quick check with an even width gives the expected answer.

**Bug 2:** `balanced_lines`, line 173 (`if cost < best[i]:`).

- **What is wrong:** The inner loop tries first lines from short to long. The strict `<` keeps the first of several equal costs, which is the shortest first line. The contract asks for more words on the first line, then on the second line, and so on. The total cost is still the smallest possible, but the chosen layout is the wrong one.
- **Minimal input:** `balanced_lines(["a", "b", "c", "ddd"], 3)`. The line sizes (1, 2, 1) and (2, 1, 1) both cost 4.
- **Wrong output:** `["a  ", "b c", "ddd"]`.
- **Right output:** `["a b", "c  ", "ddd"]`.
- **Caught by:** `TestBalanced.test_tie_keeps_the_longer_first_line` and `TestBalanced.test_random_against_every_grouping`.
- **Fix:**

```diff
-            if cost < best[i]:
+            if cost <= best[i]:
```

- **Why an LLM makes this mistake:** `if cost < best` is the usual way to write a minimum. The tie rule is the last line of the assumptions, far from the description of the variant, and the docstring of the candidate does not mention it.

**Bug 3:** `justify_stream`, line 142 (`if len(word) > width:`).

- **What is wrong:** The stream cannot check all the words at the start, so it has its own check inside the loop. That check covers only the length. The rules that reject an empty word and a word with whitespace are missing. The other four functions apply them through `_validate_word`.
- **Minimal input:** `list(justify_stream([""], 3))`.
- **Wrong output:** `["   "]`, which is a line with no visible word.
- **Right output:** `ValueError`.
- **Second input:** `list(justify_stream(["a", "", "b"], 5))` returns `["a  b "]`, which has two spaces between words on the last line. The right result is `ValueError`.
- **Other inputs with the same cause:** `list(justify_stream(["a b"], 5))` returns `["a b  "]`, and `list(justify_stream([3], 5))` raises `TypeError` from `len`. The right result is `ValueError` for both.
- **Caught by:** silent: no existing test catches it. The stream test for a bad word uses only a word that is too long.
- **Fix:**

```diff
         for word in words:
+            _validate_word(word)
             if len(word) > width:
```

- **Why an LLM makes this mistake:** It cannot reuse `_validate_words` on a stream, so it writes the check again by hand. It copies the rule that protects the layout from a crash or a long line, and it drops the rules whose absence gives output that looks normal.
- **Test that catches it:** Add this method to `TestStream`.

```python
    def test_every_kind_of_bad_word_is_rejected(self):
        for words in ([""], ["a", "", "b"], ["a b"], ["a\n"], [3]):
            with self.subTest(words=words), self.assertRaises(ValueError):
                list(justify_stream(iter(words), 5))
```

**Not a planted bug:** `justify(iter(["a", "b"]), 5)` returns `[]` here, because the validation loop uses up the iterator. The reference solution raises `TypeError`. The contract asks for a list of words, so this input is outside it. Give no points and take none away if a reviewer mentions it.

**Other tests worth adding:** Run one shared list of bad words through all five functions, so that a new variant cannot skip a rule.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **1 point:** You found the bug and named the function and the line.
- **1 point:** You proved it with a concrete input, the wrong output and the right output.
- **1 point:** Your fix is correct and small, and it breaks no other test. For bug 3, you also wrote a test that fails before the fix.

Read the total this way:

- **8 to 9 points:** This is a strong review. You found the silent bug and proved it.
- **5 to 7 points:** This is a passing review. You probably fixed both bugs that the tests catch, and you stopped when the tests turned green.
- **0 to 4 points:** Repeat the card after a few days. Check the code against each assumption in question.md, one at a time.

Subtract 1 point for each correct line that you reported as a bug without a failing input. Bugs 1 and 2 are easier because the test output points to them, so finding bug 3 shows the most about your review skill.
