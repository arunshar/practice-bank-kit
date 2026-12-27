# j010 AI review answers

The candidate has three planted bugs. The tests catch two of them, and one is silent. The candidate passes 45 of the 49 tests as shipped.

**Bug 1:** `decode`, line 186, `char_for = {tuple(glyph): ch for ch, glyph in font.items()}`.

- **What is wrong:** Two characters may share one drawing. The dict comprehension keeps only the last character for each shape, so the decoder guesses. Assumption 12 in question.md asks for a `ValueError` when the bitmap uses a shared drawing. `decode_message` has the same fault, because it calls `decode`.
- **Minimal input:** `decode({"O": ["##"], "0": ["##"]}, ["##"])`
- **Wrong output:** `"0"`
- **Right output:** `ValueError`, because both `"O"` and `"0"` match.
- **Caught by:** `DecodeTest.test_twin_shapes_fail_only_when_met`
- **Fix:** Keep every character for a shape, and fail only when the bitmap uses a shape with several characters. A check of the whole font at the start would be wrong, because the font itself is legal.

```diff
-    char_for = {tuple(glyph): ch for ch, glyph in font.items()}
+    chars_for: dict[tuple[str, ...], list[str]] = {}
+    for ch, glyph in font.items():
+        chars_for.setdefault(tuple(glyph), []).append(ch)
...
-        if shape not in char_for:
-            raise ValueError(f"unknown glyph at column {left}")
+        matches = chars_for.get(shape, [])
+        if len(matches) != 1:
+            raise ValueError(f"{len(matches)} glyphs match at column {left}")
...
-        text.append(char_for[shape])
+        text.append(matches[0])
```

- **Why an LLM makes this mistake:** Inverting a mapping with a one-line comprehension is a very common pattern. It is correct only when the values are unique, and Python gives no warning when they are not.

**Bug 2:** `decode_mixed`, line 223, `after = min(stop + gap, total)`.

- **What is wrong:** A gap stands only between two characters. The `min` lets a glyph end before the right edge and treats the blank columns after it as a complete or partial gap at the end of the line. Assumption 11 says that a bitmap that ends inside a gap is an error. The same fault can also make a clear bitmap look ambiguous.
- **Minimal input:** `decode_mixed({"a": ["#"]}, ["#."])`
- **Wrong output:** `"a"`
- **Right output:** `ValueError`, because `"a"` is drawn as `["#"]` and no text has the drawing `["#."]`.
- **Second input:** `decode_mixed({"a": ["#"], "b": ["#."]}, ["#."])` raises `ValueError` for several matches, but the right output is `"b"`.
- **Caught by:** `AdversarialTest.test_mixed_decoder_rejects_a_trailing_gap`, `DecodeTest.test_malformed_bitmaps` (the "trailing gap" case) and `DecodeMixedTest.test_random_against_all_readings`
- **Fix:** Accept a glyph only if it ends exactly at the right edge, or if a full gap and at least one more column follow it.

```diff
+            if stop < total and stop + gap >= total:
+                continue
             after = min(stop + gap, total)
```

- **Why an LLM makes this mistake:** The last glyph has no gap after it, so `stop + gap` runs past the end of the table. Clamping the index with `min` stops the crash and passes every round trip. It also merges two different cases, which are "the text ends here" and "a gap starts here".

**Bug 3:** `render_word_wrapped`, line 146, `words = text.split()`.

- **What is wrong:** `split()` with no argument splits on every kind of whitespace, such as line breaks, tabs and the no-break space. Assumption 17 says that only the space character separates words, and Assumption 4 says that a line break has no special meaning. The candidate drops these characters. A missing glyph then raises no error, and a glyph that the font does have for a tab is never drawn.
- **Minimal input:** `render_word_wrapped({"a": ["#"]}, "a\n", 3)`
- **Wrong output:** `["#.."]`
- **Right output:** `ValueError`, because the font has no glyph for `"\n"`. `render_wrapped` raises the error for the same input.
- **Caught by:** silent: no existing test catches it. The tests for this function use only spaces between words.
- **Fix:** Split on the space character and drop the empty pieces that come from extra spaces.

```diff
-    words = text.split()
+    words = [word for word in text.split(" ") if word]
```

- **Why an LLM makes this mistake:** `text.split()` is the usual way to get words, and it also removes extra spaces, which this variant wants. The wider meaning of whitespace is easy to forget.

This test method catches it. Add it to `WordWrapTest`:

```python
    def test_only_the_space_separates_words(self):
        for text in ("a\na", "a\ta", "a\n", "\u00a0a"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_word_wrapped({"a": ["#"], " ": ["."]}, text, 9)
        font = {"a": ["#"], " ": ["."], "\t": ["##"]}
        self.assertEqual(render_word_wrapped(font, "a\ta", 9), ["#.##.#..."])
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a fix that is correct and does not break another test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug by comparing the code with the rules. |
| 5 to 7 | This is a solid result. You probably fixed what the tests showed, so practice reading for rules that have no test. |
| 0 to 4 | Repeat the card on another day. Start from the list of assumptions and check each one against the code. |

Take 1 point off for each reported bug that is not real, but do not go below 0. A comment about style is fine when you label it as style.
