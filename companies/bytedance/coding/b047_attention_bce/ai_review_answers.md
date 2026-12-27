# b047 AI review answers

Do not read this file before you finish the review in `ai_review.md`. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `softmax`, line 51, together with lines 53 and 54. A hidden score becomes -1e9, which is a finite number.

- **What is wrong:** The statement says that a hidden score is minus infinity, so its weight is exactly 0. The constant -1e9 breaks this rule in two cases. In a fully hidden row every score is -1e9, so the softmax gives equal weights to keys that the query may not see. When an allowed score is below -1e9, the hidden key has the larger score and takes the weight.
- **Minimal input:** `self_attention([[1], [1]], [[0], [2]], [[10], [20]], [[False, False], [True, True]])`
- **Wrong output:** `[[15.0], [18.807971]]`. The first query may attend to nothing, but it gets the mean of all the values.
- **Right output:** `[[0.0], [18.807971]]`. This is the "fully hidden query" example in `question.md`.
- **Second input:** `self_attention([[1e6]], [[-1e6], [1e6]], [[1.0], [1e9]], [[True, False]])` returns `[[1000000000.0]]`, which is the value of the hidden key. The right output is `[[1.0]]`.
- **Caught by:** `AttentionTest.test_fully_hidden_row_is_zero_and_other_rows_are_normal`, `AttentionTest.test_hidden_key_has_no_effect_even_with_a_huge_score`, `AttentionTest.test_padding_mask_is_per_sample`, `AttentionTest.test_random_against_brute_force` and `MultiHeadTest.test_random_against_brute_force`.
- **Fix:**

```diff
-        scores = np.where(allowed, scores, -1e9)
+        scores = np.where(allowed, scores, -np.inf)
     # Shift by the row maximum so that the largest exponent is 0.
-    exp = np.exp(scores - scores.max(axis=-1, keepdims=True))
-    return exp / exp.sum(axis=-1, keepdims=True)
+    top = scores.max(axis=-1, keepdims=True)
+    exp = np.exp(scores - np.where(np.isfinite(top), top, 0.0))
+    total = exp.sum(axis=-1, keepdims=True)
+    return exp / np.where(total > 0, total, 1.0)
```

The first changed line is not enough by itself. A fully hidden row would then compute minus infinity minus minus infinity, which is NaN. The other lines handle that row.

- **Why an LLM makes this mistake:** Many public attention examples fill hidden scores with -1e9, because that value avoids NaN. The model copies the habit. The result is correct for ordinary rows with small scores, so nothing looks wrong until a row has no allowed key.

**Bug 2:** `decoder_block`, line 266. The causal rule disappears when the caller passes a mask.

- **What is wrong:** The line uses the causal mask only when `mask is None`. A caller who passes a padding mask replaces the causal mask, so each token can attend to later tokens. The docstring promises that no output depends on a later token, and it says that the extra mask hides further keys. Both rules must hold at the same time.
- **Minimal input:** Use one sequence of two tokens and a padding mask that hides nothing. Then change only the second token.

```python
p = init_decoder(2, 1, 2, seed=0)
mask = padding_mask([2], 2)
decoder_block([[[1.0, 0.0], [0.0, 1.0]]], p, mask)[0, 0]
decoder_block([[[1.0, 0.0], [5.0, 1.0]]], p, mask)[0, 0]
```

- **Wrong output:** The first token gives `[1.332180, 0.178335]` and then `[1.907573, 0.487241]`. It changes because it can see the second token.
- **Right output:** Both calls give `[1.907564, 0.487237]`. The candidate also gives this result when no mask is passed.
- **Caught by:** `DecoderTest.test_padding_mask_is_combined_with_the_causal_mask`. `DecoderTest.test_future_tokens_never_change_earlier_outputs` still passes, because it never passes a mask.
- **Fix:**

```diff
-    allowed = causal_mask(x.shape[1]) if mask is None else _as_mask(mask)
+    allowed = causal_mask(x.shape[1])
+    if mask is not None:
+        allowed = allowed & _as_mask(mask)
```

- **Why an LLM makes this mistake:** The pattern "use the default when the argument is None" is very common in Python, and it is right for most optional arguments. Here the argument is an additional restriction, so the two masks must be combined. The code runs without an error and the output has the right shape.

**Bug 3:** `causal_mask`, line 136. The cache returns one shared array that any caller can change.

- **What is wrong:** `lru_cache` stores the array and returns the same object on every call with the same length. NumPy arrays are mutable. If one caller edits the mask in place, every later call gets the edited mask. `decoder_block` calls the same function, so it then lets a token attend to a later one. This affects every sequence of that length until the process ends.
- **Minimal input:**

```python
first = causal_mask(3)
first[0, 2] = True
causal_mask(3)[0].tolist()
```

- **Wrong output:** `[True, False, True]`. The expression `causal_mask(3) is first` is also True.
- **Right output:** `[True, False, False]`, because each call must return a correct causal mask.
- **Caught by:** silent: no existing test catches it. The tests read the mask, and none of them writes to it.
- **Fix:**

```diff
-@lru_cache(maxsize=None)
 def causal_mask(seq_len: int) -> BoolArray:
```

Remove the unused `lru_cache` import as well. Another good fix keeps the cache and makes the array read-only with `setflags(write=False)`. A caller who writes to the mask then gets an error, and the test below must expect that error.

- **Test that catches it:** Add this method to `MultiHeadTest`.

```python
    def test_causal_mask_returns_an_independent_array(self):
        first = causal_mask(3)
        first[0, 2] = True
        self.assertEqual(causal_mask(3).tolist(), [[True, False, False], [True, True, False], [True] * 3])
```

Before the fix, `MultiHeadTest.test_mask_builders` fails as well once this test is in the file. The new test runs first and changes the cached mask, and `test_mask_builders` then reads the changed mask for the same length. Both tests pass after the fix.

- **Why an LLM makes this mistake:** A decoder needs the same mask in every layer, so a cache looks like a free gain in speed. The decorator is safe for functions that return numbers, strings or tuples. The model does not check whether the returned object can be changed.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** The reviewer names the right line and says what is wrong.
- **1 point:** The reviewer proves it with a concrete input, the actual output and the expected output.
- **1 point:** The fix is small and correct, and the other tests stay green. For Bug 3, the reviewer also describes or writes the missing test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a test for it. |
| 5 to 7 | This is a passing review. Usually the two bugs with failing tests were explained well, and the shared array was missed. |
| 3 to 4 | The reviewer followed the red tests but did not read the code closely. |
| 0 to 2 | Repeat the card after you review the masked softmax and the decoder block in `solution.md`. |

Subtract 1 point for each correct piece of code that the reviewer reports as a bug and changes without proof. The stable loss formula and the gradient are correct, so a rewrite of either one without a failing input loses a point.
