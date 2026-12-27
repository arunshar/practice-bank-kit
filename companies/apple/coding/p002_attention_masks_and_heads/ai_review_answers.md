# p002 AI review answers

Do not read this file before you try `ai_review.md`. The line numbers refer to the original `ai_candidate.py`.

The candidate has 3 bugs. The existing tests catch two of them, and one is silent. The original candidate passes 31 of the 35 tests.

**Bug 1:** `merge_heads`, line 106, joins the heads in the wrong order.

- **What is wrong:** The comprehension loops over the feature index first and the head index second. This interleaves the heads. Each token must hold all features of head 0, then all features of head 1, and so on. The output shape is still legal, so no shape check fails. The output projection then reads features from the wrong columns.
- **When it hides:** The order is right by accident when there is one head or when the head width is 1. All three layer examples in `question.md` fall in those cases, so they still pass.
- **Minimal input:** `merge_heads([[[[0, 1]], [[2, 3]]]])`
- **Wrong output:** `[[[0, 2, 1, 3]]]`
- **Right output:** `[[[0, 1, 2, 3]]]`
- **Caught by:** `test_merge_example`, `test_round_trip_with_distinct_sizes` and `test_random_against_brute_force`.
- **Fix:**

```diff
-        [[heads[h][t][c] for c in range(head_width) for h in range(num_heads)]
+        [[heads[h][t][c] for h in range(num_heads) for c in range(head_width)]
```

- **Why an LLM makes this mistake:** Tensor code hides this order inside `transpose` and `reshape`. When a model rewrites those calls as nested loops, it has to choose the loop order itself. Both orders look natural and give the same shape.

**Bug 2:** `MASKED_SCORE`, line 17, is a large negative number, and `_attend` uses it on line 160.

- **What is wrong:** A blocked score must be `-inf`. With `-1e9`, a query whose keys are all blocked has equal finite scores. The softmax then gives every blocked key the same positive weight, so the query reads tokens that it must not see. The all-blocked branch in `softmax` never runs, because no score is `-inf`.
- **Minimal input:** `scaled_dot_product_attention([[[[0.0]]]], [[[[0.0], [0.0]]]], [[[[2.0], [4.0]]]], [[[False, False]]])`
- **Wrong output:** `([[[[3.0]]]], [[[[0.5, 0.5]]]])`
- **Right output:** `([[[[0.0]]]], [[[[0.0, 0.0]]]])`
- **Second symptom:** A visible score below `-1e9` loses to a blocked key. With query `[[[[1e5]]]]`, key `[[[[-1e5], [0.0]]]]`, value `[[[[2.0], [4.0]]]]` and mask `[[[True, False]]]`, the weights are `[[[[0.0, 1.0]]]]`. They should be `[[[[1.0, 0.0]]]]`.
- **Caught by:** `test_fully_blocked_query_gives_zeros` and `test_random_against_brute_force`. No existing test covers the second symptom.
- **Fix:**

```diff
-MASKED_SCORE = -1e9
+MASKED_SCORE = -math.inf
```

- **Why an LLM makes this mistake:** Filling blocked scores with `-1e9` is a very common pattern in published attention code. It avoids NaN in a plain softmax. The model copies the pattern and does not check it against the rule for a fully masked query.

**Bug 3:** `MultiHeadAttention.forward`, line 219, treats an empty context as a missing context.

- **What is wrong:** `context or x` tests whether `context` is truthy. An empty list is falsy, so `context=[]` silently turns cross-attention into self-attention. The statement says that an empty tensor raises `ValueError`. Only `None` means that there is no context.
- **Minimal input:** `MultiHeadAttention([[1.0]], [[1.0]], [[1.0]], [[1.0]], 1).forward([[[1.0]]], [])`
- **Wrong output:** `([[[1.0]]], [[[[1.0]]]])`
- **Right output:** The call raises `ValueError`.
- **Caught by:** silent: no existing test catches it. `test_invalid` passes an empty `x`, but it never passes an empty `context`.
- **Fix:**

```diff
-        context = context or x
+        context = x if context is None else context
```

- **Test that catches it:** Add this method to `MultiHeadTests`.

```python
def test_empty_context_is_refused(self):
    layer = MultiHeadAttention(EYE2, EYE2, EYE2, EYE2, 1)
    with self.assertRaises(ValueError):
        layer.forward([EYE2], [])
```

- **Why an LLM makes this mistake:** `value or default` is a short and popular Python idiom, and it works for every non-empty context. The model writes the default step before the validation step, so the bad input is gone before the check runs.

**Scoring:** Give up to 3 points per bug, for a total of 9. Give 1 point for the right location and cause, 1 point for a failing input with the expected output, and 1 point for a correct fix.

- **8 to 9 points:** This is a strong result. It needs all 3 bugs, including the silent one.
- **6 to 7 points:** This is a solid result. It usually means that you found both bugs that the tests catch and proved them well.
- **3 to 5 points:** This is a partial result. Practice tracing one small input with two heads and a head width of 2.
- **0 to 2 points:** Read `solution.md` again and repeat the card on another day.

Take away 1 point for each correct line that you report as a bug without a failing input. For the missing tests, a good answer names the empty context and a visible score far below zero.
