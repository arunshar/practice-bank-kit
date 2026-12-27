# l013 AI review answers

This is the answer key for `ai_candidate.py`. The file has three planted bugs. The tests catch two of them, and one is silent. With only the two caught bugs fixed, all 32 tests pass and the silent bug is still there.

**Bug 1:** `fit`, lines 227 to 230, updates the bias with weights that have already moved.

- **What is wrong:** One step of gradient descent must compute both gradients at the same point and then move both parameters. This loop changes `w` first and then computes the bias residual from the new `w`. The bias therefore follows a gradient from a different point. The docstring says that each step moves the parameters by the full-data gradient. Training can still converge, so the cost curve looks healthy.
- **Minimal input:** `fit([[1.0]], [1], learning_rate=1.0, steps=1)`
- **Wrong output:** The weight is `0.5` and the bias is about `0.377541`.
- **Right output:** The weight is `0.5` and the bias is `0.5`. Both gradients are -0.5 at zero parameters, because the feature is 1.
- **Caught by:** `Training.test_one_step_and_no_bias`. It expects a bias of 1/60 after one step, and the candidate returns about -0.003391. The other training tests pass, because they check only that the cost falls and where training ends.
- **Fix:**

```diff
-        w = w - learning_rate * compute_gradient(features, labels, w, b)
+        grad_w, grad_b = compute_gradient_with_bias(features, labels, w, b)
+        w = w - learning_rate * grad_w
         if use_bias:
-            residual = predict_probabilities(features, w, b) - labels
-            b -= learning_rate * float(np.mean(residual))
+            b -= learning_rate * grad_b
```

- **Why an LLM makes this mistake:** The model writes the weights-only loop first and then adds the bias as an extra block below it. Each line is correct alone. The error comes only from the order, because `w` is reassigned before the second block reads it.

**Bug 2:** `numerical_gradient`, line 199, takes differences of the clipped loss.

- **What is wrong:** `compute_cost` limits each probability to $[10^{-15}, 1 - 10^{-15}]$. For a saturated sample the limited loss is a constant, so a small change in a weight does not change it. The estimated slope is then 0, although the true slope is not. The check reports an error in an analytic gradient that is correct.
- **Minimal input:** `numerical_gradient([[1.0]], [0], [50.0])`
- **Wrong output:** `[0.]`
- **Right output:** About `[1.]`, which agrees with `compute_gradient([[1.0]], [0], [50.0])`.
- **Caught by:** `Gradient.test_check_works_for_a_saturated_sample`. The three-row check passes, because its logits are small.
- **Fix:**

```diff
-        return compute_cost(features, labels, candidate, bias)
+        z = _logits(features, candidate, bias)
+        return binary_cross_entropy_from_logits(z, labels)
```

- **Why an LLM makes this mistake:** A gradient check normally calls the same cost function that training reports, so `compute_cost` is the obvious choice. The clipping sits two calls away, and nothing at the call site shows that the loss has a flat region.

**Bug 3:** `sigmoid_derivative_from_activation`, line 109, accepts NaN.

- **What is wrong:** The function converts its input with `np.asarray`, and every other function uses `_finite_array`. The range check does not stop NaN, because `nan < 0.0` and `nan > 1.0` are both false. The statement says that NaN raises `ValueError`. Both infinities are still rejected, because they lie outside [0, 1].
- **Minimal input:** `sigmoid_derivative_from_activation([float("nan")])`
- **Wrong output:** `[nan]`
- **Right output:** The call raises `ValueError`.
- **Caught by:** silent: no existing test catches it. `Sigmoid.test_activation_contract_rejects_logits` tries only 2.0, -0.1 and 1.0000001.
- **Fix:**

```diff
-    h = np.asarray(h, dtype=np.float64)
+    h = _finite_array("h", h)
```

- **Why an LLM makes this mistake:** The function has a visible range check, so the input looks fully validated. The model reasons about numbers that are too small or too large, and it forgets that every ordered comparison with NaN is false. A check written as `not np.all((h >= 0.0) & (h <= 1.0))` would reject NaN.

This test method catches Bug 3. Add it to the `Sigmoid` test class.

```python
    def test_activation_contract_rejects_nan(self):
        for bad in ([math.nan], [0.5, math.nan]):
            with self.subTest(h=bad), self.assertRaises(ValueError):
                sigmoid_derivative_from_activation(bad)
```

**Scoring:**

Give up to three points for each bug, for a total of nine.

- One point is for finding the bug and naming the broken rule.
- One point is for a failing input with the correct expected output.
- One point is for a small fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. All three bugs were found, including the silent one. |
| 5 to 7 | This is a solid result. Most of the bugs were found, proved and fixed. |
| 3 to 4 | This is a partial result. Practice turning a failing test into a minimal input. |
| 0 to 2 | Redo the card after you review `solution.md`. |

Take away one point for each reported problem that is not a real bug, or for a rewrite of code that was already correct. A candidate who stops when the tests pass can earn at most six points, because Bug 3 is still in the code.
