# o007 AI review answers

This is the answer key. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. All outputs below come from running the code.

## Bug 1

**Bug 1:** `one_nn_network_forward`, line 96, takes the argmax of the probabilities.

**What is wrong:** Softmax is strictly increasing for exact numbers, but `np.exp` rounds in float64. Two different logits can become the same probability. `np.argmax` then sees a tie and returns the smaller index, which may not be the nearest point. The statement says that `nn_idx` must be right even when rounding makes two entries of `probs` equal.

**Minimal input:** `one_nn_network_forward(np.array([[1e-9], [0.0]]), np.array([[0.0]]))`

- The code returns `probs = [[0.5, 0.5]]` and `nn_idx = [0]`.
- The right `nn_idx` is `[1]`, because point 1 is exactly at the query. The logits are `-1e-18` and `0`.

**Caught by:** `Part2.test_index_survives_rounding_in_the_activation`.

**Fix:**

```diff
-    probs = softmax(query @ W + b, axis=1)
-    nn_idx = np.argmax(probs, axis=1)
+    logits = query @ W + b
+    probs = softmax(logits, axis=1)
+    nn_idx = np.argmax(logits, axis=1)
```

**Why an LLM makes this mistake:** The usual classifier pattern is softmax followed by argmax, and it appears in a great deal of training code. The mathematical argument in the docstring is true for real numbers, so the code looks proven.

## Bug 2

**Bug 2:** `class_scores`, line 126, checks only the upper end of the label range.

**What is wrong:** Labels must lie from 0 to `num_classes - 1`, and any other label must raise `ValueError`. NumPy accepts negative indices, so `one_hot[row, -1] = 1.0` selects the last class. The function then returns believable scores for wrong data.

**Minimal input:** `class_scores(np.array([[0.0], [1.0], [2.0]]), np.array([0, 1, -1]), np.array([[2.0]]), 2)`

- The code returns about `[[0.0132, 0.9868]]`. The point labelled `-1` was counted as class 1.
- The right result is a `ValueError`.

**Caught by:** `ClassScores.test_bad_labels`, in its case with the labels `[0, 1, -1]`.

**Fix:**

```diff
-    if labels.max() >= num_classes:
+    if labels.min() < 0 or labels.max() >= num_classes:
```

**Why an LLM makes this mistake:** A label that is too large raises an `IndexError`, so the upper check comes to mind first. A negative index raises nothing in NumPy. The general message about a label "outside the range" also makes the check look complete.

## Bug 3

**Bug 3:** `_as_points`, line 17, converts only the inputs that are not floating point, so float32 and float16 data keep their low precision.

**What is wrong:** The statement says that inputs are converted to float64 first. The expanded square subtracts large numbers that are almost equal, so it needs that precision. In float32, `4097 ** 2 = 16785409` rounds to `16785408`. The computed distance of point 0 below becomes 0 when the true value is 1. The two points then tie, and the wrong one wins. The helper feeds every function in the file, so the Part 1, Part 2, single-query and block functions all give the wrong answer here. With float16 the squares can even overflow, for example at the value 300.

**Minimal input:**

```python
train = np.array([[4097], [4096]], dtype=np.float32)
query = np.array([[4096]], dtype=np.float32)
one_nn_indices(train, query)
```

- The code returns `[0]`.
- The right output is `[1]`, because point 1 is exactly at the query.

**Caught by:** silent: no existing test catches it. The tests use `uint8`, default integers and float64, and they never pass float32.

**Fix:**

```diff
-    points = np.asarray(X)
-    if not np.issubdtype(points.dtype, np.floating):
-        points = points.astype(np.float64)
+    points = np.asarray(X, dtype=np.float64)
```

**Missing test:** Add this method to the `Part1` class in `test_solution.py`.

```python
    def test_float32_inputs_are_computed_in_float64(self):
        # 4097 ** 2 is not representable in float32, so low precision makes a false tie.
        train = np.array([[4097], [4096]], dtype=np.float32)
        query = np.array([[4096]], dtype=np.float32)
        self.assertEqual(one_nn_indices(train, query).tolist(), [1])
        self.assertEqual(one_nn_network_forward(train, query)[1].tolist(), [1])
        self.assertEqual(
            one_nn_predict_chunked(train, np.array([7, 8]), query, 1).tolist(), [8])
```

**Why an LLM makes this mistake:** Keeping the caller's float type is a common library habit that saves memory. The model remembers the well-known `uint8` overflow, guards against it, and treats every float type as safe.

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the rule that it breaks.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct small fix. For Bug 3, this point also needs a test that fails before the fix.

| Total | Reading |
|---|---|
| 8 to 9 | The review is strong. The candidate found the silent bug and proved it. |
| 5 to 7 | The review is solid. The candidate most likely fixed the failing tests and stopped there. |
| 0 to 4 | The candidate needs more practice. Compare each line of the Assumptions section with the code, and then try again. |

Take away 1 point for each correct line that the candidate reports as a bug and changes without a failing input. The missing $\|q\|^2$ term in `network_parameters` is a common false alarm. It is the same for every training point, so leaving it out is safe.
