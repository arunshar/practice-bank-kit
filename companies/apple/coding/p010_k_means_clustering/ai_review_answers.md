# p010 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `update_centroids`, lines 101 to 103. Every empty cluster moves to the same point.

- **What is wrong:** The code finds one farthest point and writes it into the rows of all empty clusters. The rule gives the farthest point to the first empty cluster, the second farthest point to the next one, and so on. Two equal centroids tie on every point, so the lower index takes all of the points and the other cluster stays empty.
- **Minimal input:** `update_centroids([[0], [1], [11]], [1, 1, 1], [[50], [0], [99]])`
- **Wrong output:** `[[11], [4], [11]]`
- **Right output:** `[[11], [4], [0]]`
- **Caught by:** `test_two_empty_clusters_take_two_rows` and `test_empty_tie_takes_lowest_row`. The test `test_example_empty_cluster` also fails, because the clusters come out in a different order.
- **Fix:**

```diff
-        farthest = gap.argmax()
-        if gap[farthest] > noise:
-            new[empty] = points[farthest]
+        far = np.argsort(-gap, kind="stable")[:empty.size]
+        far = far[gap[far] > noise]
+        new[empty[:far.size]] = points[far]
```

- **Why an LLM makes this mistake:** Most examples of this rule handle one empty cluster, and `argmax` is right for one. NumPy then broadcasts the single row over all empty rows without an error.

**Bug 2:** `kmeans`, lines 128 to 135. The labels can be out of date after a stop on `tol`.

- **What is wrong:** The loop moves the centroids and then leaves on `shift <= tol` before it assigns the points again. The returned labels belong to the previous centroids. The statement says that the labels always belong to the returned centroids. A stop on `max_iter` or on unchanged labels is still correct, so the bug shows only on the `tol` path.
- **Minimal input:** `kmeans([[0], [1], [2], [3], [10]], 2, init=[[0], [1]], tol=1e9)`
- **Wrong output:** centroids `[[0], [4]]` with labels `[0, 1, 1, 1, 1]`
- **Right output:** centroids `[[0], [4]]` with labels `[0, 0, 0, 1, 1]`
- **Caught by:** `test_labels_match_returned_centroids_after_early_stop`, in its `tol` case. Its `max_iter` case passes.
- **Fix:**

```diff
         centroids = new_centroids
-        if shift <= tol:
-            break
         new_labels = assign_labels(points, centroids)
-        if np.array_equal(new_labels, labels):
-            break
+        unchanged = np.array_equal(new_labels, labels)
         labels = new_labels
+        if unchanged or shift <= tol:
+            break
```

- **Why an LLM makes this mistake:** An early exit looks like a free saving of one distance step. A check for convergence right after the update is also a common loop shape, and it is easy to forget that the labels must match the new centroids.

**Bug 3:** `kmeans_restarts`, line 179. The `tol` argument is accepted and then ignored.

- **What is wrong:** The function passes `max_iter` to `kmeans` but does not pass `tol`. Every run uses the default of `1e-4`. A caller who sets `tol=0` for data on a small scale gets runs that stop after one update. An invalid value such as `tol=-1` is also accepted without an error.
- **Minimal input:** `kmeans_restarts([[0], [1]], 1, 1, tol=-1.0)`
- **Wrong output:** It returns centroids `[[0.5]]` and labels `[0, 0]`.
- **Right output:** It raises ValueError.
- **Input with a wrong number:** Take `X = [[0], [1e-6], [2e-6], [3e-6], [1e-5]]` and call `kmeans_restarts(X, 2, 1, tol=0, seed=0)`. The right inertia is about `5e-12`. The candidate gives about `3.85e-11`, and it still gives about `3.18e-11` after you fix the other two bugs.
- **Caught by:** silent: no existing test catches it. The restart tests never pass `tol`, and their data is on a scale where the default works.
- **Fix:**

```diff
-        centroids, labels = kmeans(X, k, max_iter=max_iter, init=start)
+        centroids, labels = kmeans(X, k, max_iter=max_iter, tol=tol, init=start)
```

- **Why an LLM makes this mistake:** A wrapper repeats a long list of options, and the model drops one when it writes the inner call. The default value hides the loss, so the code runs and the output looks normal.
- **Missing test:** Add this method to `TestFollowUps`.

```python
def test_restarts_use_tol(self):
    X = np.array([[0], [1], [2], [3], [10]]) * 1e-6
    c, lab = kmeans_restarts(X, 2, 1, tol=0, seed=0)
    self.assertAlmostEqual(inertia(X, c, lab) * 1e12, 5.0, places=6)
    with self.assertRaises(ValueError):
        kmeans_restarts(X, 2, 1, tol=-1.0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point when the candidate names the function and explains what is wrong.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct fix that keeps the other tests green.
- Take away 1 point for each correct piece of code that the candidate reports as a bug and changes.
- A score of 8 or 9 is a strong result. It means that the candidate found the silent bug and did not rely on the test run alone.
- A score of 5 to 7 is a pass when both caught bugs are proved and fixed.
- A score below 5 means that you should read the Assumptions section again and repeat the card.
