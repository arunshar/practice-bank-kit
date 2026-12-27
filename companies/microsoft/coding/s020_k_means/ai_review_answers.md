# s020 AI review answers

Read this file only after your attempt. The candidate has three planted bugs. The existing tests catch Bug 1 and Bug 2, and they miss Bug 3. The candidate fails 4 of the 51 tests as shipped.

**Bug 1:** `update_centroids`, line 117, measures each point against the wrong centroid when it fills an empty cluster.

- **What is wrong:** The statement says to compute the new means first and then to rank the points by squared distance to their own new mean. The candidate uses `current[lab]`, which holds the centroids from before the update. The wrong point can then be picked. A cluster can also stay empty, because a point that sits on its old centroid counts as distance 0.
- **Minimal input:** `update_centroids([[0], [1], [4]], [0, 0, 0], [[9], [99]])`. The new mean of cluster 0 is 5/3, and row 2 is farthest from it. Row 0 is farthest from the old centroid 9.
- **Wrong output:** `[[1.667], [0]]`
- **Right output:** `[[1.667], [4]]`
- **Caught by:** `test_two_empty_clusters_take_two_rows`, `test_empty_tie_takes_lowest_row` and `test_same_answer_as_arrays`. The last one compares the NumPy version with the plain-Python version, which has the correct rule.
- **Fix:**

```diff
-        dist = ((points - current[lab]) ** 2).sum(axis=1)
+        dist = ((points - updated[lab]) ** 2).sum(axis=1)
```

- **Why an LLM makes this mistake:** The labels came from the old centroids, so "distance to its centroid" reads naturally as the old one. Many library versions also reuse the distances from the assignment step. The docstring repeats the vague phrase, so the code and its comment agree with each other and both miss the rule. The third example in the statement still passes.

**Bug 2:** `_initial_centroids`, line 133, returns the caller's own `init` array, and `mini_batch_kmeans` then changes it in place.

- **What is wrong:** `np.asarray` does not copy an array that is already float64. The returned start is therefore the same object as `init`. The line `centroids[active] += ...` in `mini_batch_kmeans` writes into it. A second run with the same `init` starts from a different place. `kmeans` is not affected, because `update_centroids` builds a new array each time.
- **Minimal input:**

```python
start = np.array([[4.0]])
mini_batch_kmeans([[0.0]], 1, init=start, batch_size=1, n_steps=1)
print(start.tolist())
```

- **Wrong output:** `[[0.0]]`
- **Right output:** `[[4.0]]`
- **Caught by:** `test_same_seed_same_answer_and_input_unchanged`. The other mini-batch tests pass `init` as a list, and a list is always copied, so they pass.
- **Fix:**

```diff
-        return start
+        return start.copy()
```

- **Why an LLM makes this mistake:** The validation helper looks as if it returns a fresh array, and it does so for lists and integer arrays. The write happens in another function far below, so neither function looks wrong when it is read alone.

**Bug 3:** `kmeans_restarts`, line 275, accepts `tol` but never passes it to `kmeans`.

- **What is wrong:** Every run uses the default `tol` of 1e-4, whatever the caller asked for. A bad `tol` is also accepted, because only `kmeans` checks it.
- **Minimal input:** `kmeans_restarts([[0], [1]], 1, 1, tol=-1.0)`
- **Wrong output:** It returns centroids `[[0.5]]` and labels `[0, 0]`.
- **Right output:** It raises ValueError, because `tol` must not be negative.
- **Second input:** `kmeans_restarts([[0], [1], [2], [3], [10]], 2, 1, tol=1e9, seed=0)` must stop after one iteration. The right centroids are `[[5], [0.5]]`, and the candidate runs on to `[[10], [1.5]]`. These values depend on the NumPy random generator. The candidate's result has a lower inertia, so a test that looks only at quality cannot see the bug.
- **Caught by:** silent: no existing test catches it.
- **Fix:**

```diff
-        centroids, labels = kmeans(X, k, max_iter=max_iter, init=start)
+        centroids, labels = kmeans(X, k, max_iter=max_iter, tol=tol, init=start)
```

- **Why an LLM makes this mistake:** A wrapper copies a long list of keyword arguments, and one of them is easy to drop. The default value hides the loss, so nothing crashes and the results look good.

This test method catches Bug 3. Add it to `TestFollowUps`.

```python
def test_restarts_pass_tol_to_every_run(self):
    for bad in (-1.0, math.nan):
        with self.assertRaises(ValueError):
            kmeans_restarts([[0], [1]], 1, 1, tol=bad)
    # A huge tol must stop each run after one iteration, exactly as max_iter=1 does.
    X = [[0], [1], [2], [3], [10]]
    for seed in range(20):
        c, lab = kmeans_restarts(X, 2, 1, tol=1e9, seed=seed)
        want_c, want_lab = kmeans_restarts(X, 2, 1, max_iter=1, seed=seed)
        self.close(c, want_c)
        self.assertEqual(lab.tolist(), want_lab.tolist())
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty line and gives a concrete input with the wrong and the right result.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 2, a copy inside `mini_batch_kmeans` is also correct.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it. For Bug 2, the test must pass `init` as a float64 array.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. A likely false alarm is the stopping test in `kmeans`, which checks `shift <= tol` after the new assignment. The statement asks for exactly that order, and it says that a move equal to `tol` stops the loop.
