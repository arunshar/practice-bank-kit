# m026 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `attention`, line 91, hides blocked keys with the finite score -1e9.

- **What is wrong:** The statement says that a blocked key gets weight exactly 0. The number -1e9 is only a very low score, and an allowed score can be lower. The blocked key then wins the softmax and takes the weight. `multi_head_attention` calls `attention`, so it has the same fault. `attention_bounded` uses `-np.inf` and gives the right answer, so the two functions disagree.
- **Minimal input:** `attention([[1e5]], [[-1e5], [0.0]], [[1.0], [9.0]], np.array([[True, False]]))`. The allowed score is -1e10.
- **Wrong output:** The output is `[[9.0]]` and the weights are `[[0.0, 1.0]]`.
- **Right output:** The output is `[[1.0]]` and the weights are `[[1.0, 0.0]]`.
- **Caught by:** silent: no existing test catches it. The masked tests keep the allowed scores far above -1e9.
- **Fix:** Use minus infinity. A row with no allowed key keeps its finite scores, because the code sets that row to zero after the softmax. Changing only the constant to `-np.inf` also returns the right values. It computes NaN inside such a row before the row is set to zero, so NumPy prints a `RuntimeWarning`. Accept that fix, and ask for the warning to be removed.

```diff
-        scores = np.where(mask, scores, -1e9)
+        scores = np.where(mask | ~has_key, scores, -np.inf)
```

- **Why an LLM makes this mistake:** Many public Transformer examples fill blocked scores with -1e9. The constant also avoids NaN inside a fully blocked row, so it looks like the safe choice.
- **Missing test:** Add this method to `AttentionEdges`. The last line is a control that also passes on the original candidate.

```python
    def test_blocked_key_stays_blocked_when_allowed_scores_are_very_negative(self):
        q, k, v = [[1e5]], [[-1e5], [0.0]], [[1.0], [9.0]]
        mask = np.array([[True, False]])
        out, weights = attention(q, k, v, mask)
        close(weights, [[1.0, 0.0]])
        close(out, [[1.0]])
        close(attention_bounded(q, k, v, 1, 1, mask), [[1.0]])
```

**Bug 2:** `multi_head_attention`, line 148, adds the head axis of a batch mask in the wrong place.

- **What is wrong:** The scores have shape `(B, H, L, Lk)`. A mask of shape `(B, L, Lk)` must become `(B, 1, L, Lk)`. The code makes `(1, B, L, Lk)`, so NumPy lines up the batch axis of the mask with the heads. When `B` equals `H`, each head uses the mask of a different batch item and no error appears. When `B` is above 1 and differs from `H`, the call raises `ValueError` on a valid mask. The result is right when `B` is 1.
- **Minimal input:** The query and key weights are zero, so each query takes a plain mean of its allowed values.

```python
x = np.array([[[1.0, 1.0], [3.0, 3.0]], [[1.0, 1.0], [3.0, 3.0]]])
zero, eye = np.zeros((2, 2)), np.eye(2)
mask = np.array([[[True, False]] * 2, [[True, True]] * 2])
multi_head_attention(x, zero, zero, eye, eye, 2, mask)
```

- **Wrong output:** `[[[1, 2], [1, 2]], [[1, 2], [1, 2]]]`
- **Right output:** `[[[1, 1], [1, 1]], [[2, 2], [2, 2]]]`
- **Caught by:** `MultiHead.test_batch_mask_is_not_read_as_a_head_mask` and `MultiHead.test_random_against_per_head_loop`.
- **Fix:**

```diff
-            mask = mask[None, :, :, :]                        # add the head axis
+            mask = mask[:, None, :, :]                        # (B, 1, L, Lk)
```

- **Why an LLM makes this mistake:** A leading `None` is the usual way to add an axis, and it is right for a mask of shape `(L, Lk)`. The model carries the idiom over to a mask that already has a batch axis. Broadcasting then hides the error when the sizes happen to match.

**Bug 3:** `softmax_free_attention`, line 228, builds the full `Lq` by `Lk` array.

- **What is wrong:** Python evaluates `a @ b @ c` from left to right. The first product is therefore `phi_q @ phi_k^T`, which has shape `(..., Lq, Lk)`. The statement forbids any array of that size. The values are right up to rounding, but time and memory grow with `Lq * Lk`, so the method loses its only advantage. The causal branch is linear and correct.
- **Minimal input:** Even `Lq = Lk = 2` with `d = 1` creates the forbidden 2 by 2 array. To measure it, call `softmax_free_attention(q, q, q)` with `q = np.random.default_rng(0).normal(size=(1500, 8))` under `tracemalloc`.
- **Wrong output:** The peak is about 18.3 MB, because the pairwise array alone needs 1500 * 1500 * 8 bytes.
- **Right output:** The peak is about 0.5 MB after the fix, and the returned values agree up to rounding.
- **Caught by:** `SoftmaxFree.test_memory_stays_far_below_a_pairwise_array`, in the subtest `causal=False`.
- **Fix:** Group the key and value product first. It has shape `(..., d, dv)`.

```diff
-            numerator = phi_q @ np.swapaxes(phi_k, -1, -2) @ v        # (..., Lq, dv)
+            numerator = phi_q @ (np.swapaxes(phi_k, -1, -2) @ v)      # (..., Lq, dv)
```

- **Why an LLM makes this mistake:** The line copies the formula as it is written on paper, where the grouping does not change the value. Every check of the values passes, so only a cost check shows the problem. The denominator on the next line is grouped correctly, which makes the block look careful.

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- One point is for naming the wrong line and the rule that it breaks.
- One point is for a small failing input with the wrong and the right output. For Bug 3, a measured or counted array size is the proof.
- One point is for a correct fix that keeps the other tests green.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled both bugs that the tests catch, and you may have seen the third. |
| 3 to 5 | This is a borderline result. You relied on the failing tests or left a proof or a fix incomplete. |
| 0 to 2 | Repeat the card after you review `solution.md`. |

Take away one point for each reported bug that is not real, and for each fix that breaks a passing test. Add one point, up to the total of 9, if you wrote the missing test for the silent bug.
