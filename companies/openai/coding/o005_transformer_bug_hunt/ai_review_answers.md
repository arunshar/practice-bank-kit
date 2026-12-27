# o005 AI review answers

This file reveals the planted bugs. Finish the review before you read it. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `causal_mask`, line 327. The mask ignores the cached tokens.

- **What is wrong:** `np.tril` starts its diagonal in the upper left corner, so query row `i` may see column `j` when `j <= i`. With `P` cached tokens, new token `i` has position `P + i`, so the rule must be `j <= P + i`. The code hides cached tokens, and it even hides the new token from itself. The shape is correct and the mask is right when `P = 0`, so training and the uncached forward pass work.
- **Minimal input:** `causal_mask(2, 3)`, shown here as 0 and 1.
  - The wrong output is `[[1, 0, 0, 0, 0], [1, 1, 0, 0, 0]]`.
  - The right output is `[[1, 1, 1, 1, 0], [1, 1, 1, 1, 1]]`.
- **Caught by:** `TestCache.test_example_4_mask_with_a_past`, `TestCache.test_chunks_match_the_full_pass` and `TestCache.test_generate`.
- **Fix:**

```diff
-    return np.tril(np.ones((new_tokens, past_length + new_tokens), dtype=bool))
+    return np.tril(np.ones((new_tokens, past_length + new_tokens), dtype=bool), k=past_length)
```

- **Why an LLM makes this mistake:** A lower triangle is the standard causal mask in training code. The model widens the matrix so that the shapes fit the cache, and it does not move the diagonal. No error appears, because every row still has one visible key.

**Bug 2:** `GPTClassifier.forward`, line 595. The mean divides by the padded length.

- **What is wrong:** The numerator correctly leaves out the padding, but the denominator is `total`, the width of the batch. It must be the number of real tokens in each row. The same sequence gets a different pooled vector when it sits in a wider batch, although the docstring says that padding does not change the result. The `"last"` pooling is correct, and so is the mean when `lengths` is `None`.
- **Minimal input:** Take one row with `lengths=[2]` and four columns, where the two real hidden vectors are `[2, 4]` and `[4, 8]`.
  - The wrong pooled vector is `[1.5, 3.0]`, which is the sum divided by 4.
  - The right pooled vector is `[3.0, 6.0]`, which is the sum divided by 2.
  - Through the public API, `forward([[4, 3, 0, 0]], [2])` must equal `forward([[4, 3]])` for a model with nonzero weights, and it does not.
- **Caught by:** `TestClassifier.test_padding_does_not_matter` and `TestClassifier.test_pooling_by_hand`.
- **Fix:**

```diff
-            share = (position < real[:, None]) / total
+            share = (position < real[:, None]) / real[:, None]
```

- **Why an LLM makes this mistake:** Setting the padding to zero looks like the whole job, and a mean over the token axis is the familiar next step. The masked sum and the masked count are two separate places, and it is easy to update only the first one.

**Bug 3:** `CausalSelfAttention._drop`, line 379. Dropout does not rescale the weights that stay.

- **What is wrong:** With drop rate `p`, only a share `1 - p` of the weights survives on average, so the attention output in training is `1 - p` times the output in evaluation mode on average. The surviving weights must be divided by `1 - p`. This is what PyTorch dropout does. Without it, the later layers train on smaller attention outputs than they receive after `eval()`. The default rate is 0, so the bug has no effect until someone turns dropout on.
- **Minimal input:** Use one token, one head, `n_embd=4`, `dropout=0.5` and training mode. Set the `value` and `proj` weights to the identity matrix, and pass the vector `[1, 2, 3, 4]` to the attention layer. The only attention weight is 1.
  - The wrong output is `[1, 2, 3, 4]` when the weight is kept, and zeros when it is dropped. The average is `[0.5, 1, 1.5, 2]`.
  - The right output is `[2, 4, 6, 8]` when the weight is kept, and zeros when it is dropped. The average is `[1, 2, 3, 4]`, which equals the output in evaluation mode.
- **Caught by:** silent: no existing test catches it. `test_dropout_is_off_in_eval_mode` only checks that two training passes differ and that evaluation mode is exact. `test_same_seed_gives_same_run` only compares two runs of the same code.
- **Fix:**

```diff
-        return weights * Tensor(keep)
+        return weights * Tensor(keep / (1.0 - self.dropout))
```

- **Why an LLM makes this mistake:** In PyTorch the scale is hidden inside `nn.Dropout`, so most model code never shows it. When the model writes dropout by hand, it keeps the visible part, which is the random mask, and it forgets the hidden part.
- **Missing test:** Add this method to `TestCache`, next to the other dropout test. It fails on the candidate and passes after the fix.

```python
    def test_dropout_rescales_the_weights_that_stay(self):
        # One token and one head: its only attention weight is 1, so it is dropped or doubled.
        model = GPT(Config(4, 2, n_layer=1, n_head=1, n_embd=4, dropout=0.5))
        attention = model.blocks[0].attn
        x = Tensor([[[1.0, 2.0, 3.0, 4.0]]])
        attention.eval()
        full = attention.forward(x).data
        attention.train()
        seen = [attention.forward(x).data for _ in range(40)]
        kept = [out for out in seen if np.abs(out).max() > 0]
        self.assertTrue(0 < len(kept) < 40)
        for out in kept:
            np.testing.assert_allclose(out, 2 * full, rtol=0, atol=1e-12)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points: 1 for finding the line, 1 for a failing input with the wrong and the right output, and 1 for a correct small fix. Add 1 point for a test that catches the silent bug. The maximum is 10.

| Points | Reading |
|---|---|
| 9 to 10 | This is a strong result. You found the silent bug by reading the code, and you proved it. |
| 6 to 8 | This is a passing result. You found both bugs that the tests show, and you explained them well. |
| 3 to 5 | This is a weak result. You followed the failing tests but did not prove or explain every cause. |
| 0 to 2 | Repeat the card after you read the mask, padding and dropout parts of `solution.md`. |

Take away 1 point for each correct line that you reported as a bug without a failing input.
