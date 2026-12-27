# m014 AI review answers

The candidate has three planted bugs. Existing tests catch the first two, and the third is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `find_strict_local_minimum`, lines 84 and 85, does not reset `descending` when two adjacent values are equal.

- **What is wrong:** The flag should say whether the last step went down. The code has a branch for a rise and a branch for a fall, but a flat step matches neither one. The flag keeps its old value, so the code reports a flat bottom as a strict minimum. The statement says that an element equal to a neighbor is not a local minimum.
- **Minimal input:** `find_strict_local_minimum([5, 5])` returns `1` and should return `None`. In the same way, `find_strict_local_minimum([2, 1, 1, 2])` returns `2` and should return `None`.
- **Caught by:** `StrictMinimumWithTiesTests.test_examples_and_edges` and `StrictMinimumWithTiesTests.test_every_short_list`.
- **Fix:** Set the flag on every step that is not a rise.

```diff
-        elif nums[i] < nums[i - 1]:
-            descending = True
+        else:
+            descending = nums[i] < nums[i - 1]
```

- **Why an LLM makes this mistake:** A rise branch and a fall branch look complete, because the rest of the problem promises that adjacent values differ. The model carries that promise into the one function where it does not hold.

**Bug 2:** `find_peak_grid`, lines 104 and 109, picks different rows when a column holds its maximum more than once.

- **What is wrong:** Inside the loop, `max` compares `(value, row)` tuples, so a tie goes to the last row. The final line uses `max` with a key, so a tie goes to the first row. The loop compared only the last row with its right neighbor. The returned cell may therefore have a larger neighbor that the code never checked. Equal values in one column are legal when the cells are not neighbors.
- **Minimal input:** `find_peak_grid([[1, 2], [0, 1], [1, 0]])` returns `(0, 0)`, but the cell to its right holds 2. The accepted results are `(0, 1)` and `(2, 0)`.
- **Caught by:** `GridTests.test_column_maximum_in_several_rows` and `GridTests.test_random`.
- **Fix:** Use the same tie rule in both places.

```diff
-        value, row = max((grid[r][mid], r) for r in range(rows))
-        if value > grid[row][mid + 1]:
+        row = max(range(rows), key=lambda r: grid[r][mid])
+        if grid[row][mid] > grid[row][mid + 1]:
```

- **Why an LLM makes this mistake:** Both lines are common Python idioms for the position of a maximum, and each one is correct alone. The model writes them a few lines apart and does not notice that they break ties in opposite ways.

**Bug 3:** `solve_local_minimum`, lines 118 and 119, requires a line break directly after `n`.

- **What is wrong:** The code cuts the text at the first line break and treats everything before it as `n`. The statement says that the function splits on any whitespace. Valid text fails when `n` shares a line with a value, or when a blank line comes first.
- **Minimal input:** `solve_local_minimum("1 5")` raises `ValueError` and should return `"0"`. The calls `solve_local_minimum("3 4 -2 7")` and `solve_local_minimum("\n3\n4 -2 7")` also raise `ValueError`, and both should return `"1"`.
- **Caught by:** silent: no existing test catches it. `TextFormatTests.test_signs_and_spacing` varies the spaces and splits the values over two lines, but `n` is always alone on the first line.
- **Fix:** Split the whole text once, and reject text that has no tokens.

```diff
-    header, _, body = text.partition("\n")
-    tokens = [header.strip(), *body.split()]
-    if not all(_INTEGER.fullmatch(token) for token in tokens):
+    tokens = text.split()
+    if not tokens or not all(_INTEGER.fullmatch(token) for token in tokens):
```

- **Why an LLM makes this mistake:** The variant text says that the program reads `n` on one line and the values on the next. The model codes that layout literally and misses the looser rule in the list of assumptions.

This test method catches the silent bug. Add it to `TextFormatTests`.

```python
    def test_any_whitespace_separates_tokens(self):
        for text in ("3 4 -2 7", "\n3\n4 -2 7", "3 4\n-2 7"):
            with self.subTest(text=text):
                self.assertEqual(solve_local_minimum(text), "1")
```

**Scoring:** Give up to three points for each of the 3 bugs, for a total of nine.

- Give one point for naming the faulty line and the rule that it breaks.
- Give one point for a concrete failing input with the wrong output and the right output.
- Give one point for a small fix that keeps every other test green. For Bug 3, the fix must come with a new test.

A score of eight or nine is a strong result, and it requires the silent bug. A score of five to seven is a pass if both caught bugs are fixed. A score below five means that you should repeat the card after you review the assumptions in `question.md`. Subtract one point for each reported problem that is not real, because false alarms cost time in a real review.
