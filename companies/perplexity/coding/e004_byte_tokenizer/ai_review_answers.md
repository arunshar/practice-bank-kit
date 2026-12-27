# e004 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the committed `ai_candidate.py`.

**Bug 1:** `ByteTokenizer.tokenize`, line 79. The code accepts an outdated queue entry.

- **What is wrong:** An entry `(new_id, left)` describes the pair that stood at `left` when the entry was pushed. The code only checks that the slot is still alive and has a right neighbor. An earlier merge may have replaced that neighbor, so the code then gives the current pair an id that belongs to a different pair.
- **Minimal input:** `ByteTokenizer([(98, 99), (97, 98)]).tokenize("abc")`
- **Wrong output:** `[257]`. This id stands for `ab`, so the byte `c` is lost.
- **Right output:** `[97, 256]`
- **Caught by:** `TokenizeTest.test_examples`, `test_equal_pairs_are_joined_from_the_left`, `test_stale_entry_with_a_live_twin` and `test_random_against_reference`. `DecodeTest.test_round_trip`, `SafeCutsTest.test_pieces_match_the_whole` and `EstimateTest.test_exact_when_the_text_fits` fail for the same reason.
- **Fix:**

```diff
-            if ids[left] == REMOVED or right == n:
+            if right == n or self._table.get((ids[left], ids[right])) != new_id:
                 continue
```

- **Why an LLM makes this mistake:** Many heap solutions delete lazily with an "is this item still alive" flag. That pattern is common in training code, and it looks complete here. This problem also needs a check that the neighbor is unchanged.

**Bug 2:** `estimate_token_count_corrected`, line 196. The function can spend twice the budget.

- **What is wrong:** The function tokenizes each block once as a whole and once as two halves, so each character is sent twice. The number of blocks is computed as if each character were sent once.
- **Minimal input:** `estimate_token_count_corrected("x" * 50, spy, 4)`, where `spy` records its arguments and returns `list(text)`.
- **Wrong output:** The calls have lengths 2, 1, 1, 2, 1 and 1. They send 8 characters, but the budget is 4.
- **Right output:** The calls have lengths 2, 1 and 1. They send 4 characters. The returned estimate is 50 in both cases, so only the recorded calls show the bug.
- **Caught by:** `EstimateTest.test_budget_and_slice_limits`
- **Fix:**

```diff
     size = min(piece_size, budget // 2)
-    picks = budget // size
+    picks = budget // (2 * size)
```

- **Why an LLM makes this mistake:** The variant reuses the sampling loop of `estimate_token_count`, and the line `picks = budget // size` is correct there. The model adds the extra calls but does not check the budget rule again. The estimate also looks good, because it uses more data than it is allowed to use.

**Bug 3:** `estimate_with_error`, line 238. The rate is the mean of the slice rates, but the statement defines it as total tokens divided by total characters.

- **What is wrong:** The last slice may be shorter than the others. A plain mean of the ratios gives that short slice the same weight as a full slice. The estimate is then wrong whenever the short slice is drawn and its rate differs from the others. The standard error is wrong too, because it uses the same rate.
- **Minimal input:** `estimate_with_error("xxxxy", count_x, 4, 2, random.Random(0))`, where `count_x(piece)` returns one token for each `x`. This seed draws one slice `"xx"` and the short slice `"y"`.
- **Wrong output:** `(2.5, 1.369...)`, from the rate (2/2 + 0/1) / 2 = 1/2.
- **Right output:** `(3.333..., 1.154...)`, from the rate (2 + 0) / (2 + 1) = 2/3.
- **Caught by:** silent: no existing test catches it. The tests with a short last slice use a constant rate, and the tests that check the standard error use slices of equal length. Both formulas agree in those cases. The accuracy test allows a 10% error, which hides the difference.
- **Fix:**

```diff
-    rate = sum(count / size for size, count in samples) / picks
+    rate = sum(count for _, count in samples) / sum(size for size, _ in samples)
```

- **Why an LLM makes this mistake:** "Average the rate over the samples" sounds like the formula in the statement. The two formulas are equal when all slices have the same length, so the usual quick checks pass.

This method belongs in `EstimateTest`. It fails on the candidate and passes after the fix.

```python
    def test_rate_weights_slices_by_length(self):
        # The slices are "xx", "xx" and "y". Only the two x slices have tokens.
        def count_x(piece):
            return [1] * piece.count("x")

        seen = set()
        for seed in range(40):
            value, _ = estimate_with_error("xxxxy", count_x, 4, 2, random.Random(seed))
            seen.add(round(value, 9))
        self.assertEqual(seen, {5.0, round(10 / 3, 9)})
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the right line and saying what is wrong.
- Give 1 point for a small failing input with the wrong output and the right output.
- Give 1 point for a correct small fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It found the silent bug and proved it. |
| 5 to 7 | This is a solid review. It usually means that the failing tests led to bugs 1 and 2, and that bug 3 was missed or not proved. |
| 0 to 4 | Practice again. Compare each function with its rule in the statement before you run the tests. |

Take off 1 point for each reported "bug" that is not one. For example, `decode` pushes `right` before `left` on purpose, because a stack returns the last item first.
