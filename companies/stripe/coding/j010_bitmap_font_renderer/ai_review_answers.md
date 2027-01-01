# j010 AI review answers

The candidate has three planted bugs, and the tests catch each of them. The candidate passes 33 of the 53 tests as shipped.

**Bug 1:** `decode_rle`, line 112, `if length == 0: continue`.

- **What is wrong:** The `continue` skips the line that changes the pixel. A run of length 0 draws nothing, but question.md says that it still counts as a run. Every later run in the row gets the wrong pixel.
- **Minimal input:** `decode_rle(["05"])`
- **Wrong output:** `["00000"]`
- **Right output:** `["11111"]`
- **Caught by:** `CompressedFontTest.test_zero_run_still_takes_its_turn` and eight other tests. Any grid that has an on pixel in its first column needs a leading run of 0, so the compressed `H` also fails.
- **Fix:** Delete the two lines. Repeating a string 0 times already gives an empty string.

```diff
             length = char_to_length(c)
-            if length == 0:
-                continue  # an empty run draws nothing
             runs.append(pixel * length)
             pixel = "1" if pixel == "0" else "0"
```

- **Why an LLM makes this mistake:** Skipping empty work is a common pattern, and the comment beside it is true. The line that flips the pixel sits below the `continue`, so the side effect is easy to miss.

**Bug 2:** `_break_chars`, line 173, `if current and used + gap + width >= max_width:`.

- **What is wrong:** A line that is exactly `max_width` columns wide fits, as Assumption 8 in question.md says. The `>=` starts a new line one column too early.
- **Minimal input:** `render_phrase("aa", {"face": "Simple Font", "chars": {"a": ["1"]}}, 2)`
- **Wrong output:** `["#", "#"]`
- **Right output:** `["##"]`
- **Caught by:** `PhraseTest.test_exact_fit_and_one_less`, `PhraseTest.test_example`, `WordWrapTest.test_long_word_is_split` and seven other tests. `render_phrase_by_words` uses the same helper for a word that is wider than a line.
- **Fix:** Use a strict comparison.

```diff
-        if current and used + gap + width >= max_width:
+        if current and used + gap + width > max_width:
```

- **Why an LLM makes this mistake:** The code tests the opposite condition, which is "does not fit". The opposite of `<=` is `>`, and a quick rewrite often lands on `>=`.

**Bug 3:** `render_phrase_by_words`, line 208, `words = text.split()`.

- **What is wrong:** `split()` with no argument splits on every kind of whitespace, such as line breaks, tabs and the no-break space. Assumption 10 says that only the space character separates words, and Assumption 5 says that a line break needs its own grid. The candidate drops these characters. A missing grid then raises no error, and a grid that the font does have for a tab is never drawn.
- **Minimal input:** `render_phrase_by_words("a\n", {"face": "Simple Font", "chars": {"a": ["1"]}}, 3)`
- **Wrong output:** `["#"]`
- **Right output:** `ValueError`, because the font has no grid for `"\n"`. `render_phrase` raises the error for the same input.
- **Caught by:** `WordWrapTest.test_only_the_space_separates_words`, and by no other test. The random test for this function uses only letters and spaces.
- **Fix:** Split on the space character and drop the empty pieces that come from extra spaces.

```diff
-    words = text.split()
+    words = [word for word in text.split(" ") if word]
```

- **Why an LLM makes this mistake:** `text.split()` is the usual way to get words, and it also removes extra spaces, which this variant wants. The wider meaning of whitespace is easy to forget.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a fix that is correct and does not break another test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You compared the code with the rules and found all three causes. |
| 5 to 7 | This is a solid result. Practice going from a failing test to the one line that causes it. |
| 0 to 4 | Repeat the card on another day. Start from the list of assumptions and check each one against the code. |

Take 1 point off for each reported bug that is not real, but do not go below 0. A comment about style is fine when you label it as style.
