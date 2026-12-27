# w001 AI review answers

The candidate has 3 planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`. Each wrong output below comes from running that file.

**Bug 1:** `_lloyd`, lines 123 and 130. The function returns stale labels.

- **What is wrong:** Each round computes the labels first and then moves the centroids. When `n_iter` or `eps` ends the run, the returned labels belong to the centroids from before the last update. The contract says that the labels are the nearest-centroid labels for the returned centroids, for every `n_iter`.
- **Minimal input:** `kmeans_from([[0], [2], [10], [12]], [[0], [2]], 1)`
- **Wrong output:** centroids `[[0], [8]]` and labels `[0, 1, 1, 1]`. The point 2 is at distance 2 from the first centroid and distance 6 from the second.
- **Right output:** centroids `[[0], [8]]` and labels `[0, 0, 1, 1]`
- **Caught by:** `test_variant_example_first_round_and_final`, `test_labels_match_returned_centroids_at_every_round_limit` and `test_random_runs_match_plain_python`.
- **Fix:**

```diff
         if converged or movement < eps:
             break
-    return centers, labels
+    return centers, distances(X, centers).argmin(axis=1)
```

- **Why an LLM makes this mistake:** The textbook loop is "assign, update, check, repeat", and most published code returns whatever the two variables hold at the end. The mismatch disappears at full convergence, so a quick demo looks right.

**Bug 2:** `_compute_centroids`, line 110. The tie-break for empty clusters is reversed.

- **What is wrong:** `np.argsort(nearest)[::-1]` does sort from far to near, but the reversal also reverses the order of equal values. The higher row then tends to win a tie, and the question says that the lower row wins. The default sort is also not stable, so the order of ties on long inputs is not defined.
- **Minimal input:** `update_centroids([[0], [4]], [0, 0], 2)`. The mean is 2, and both rows are at distance 2 from it.
- **Wrong output:** `[[2], [4]]`
- **Right output:** `[[2], [0]]`
- **Caught by:** `test_update_empty_cluster_tie_takes_lower_row`, `test_update_empty_clusters_many_ties_keep_row_order` and `test_random_runs_match_plain_python`.
- **Fix:**

```diff
-        farthest = np.argsort(nearest)[::-1][:num_empty]
+        farthest = np.argsort(-nearest, kind="stable")[:num_empty]
```

- **Why an LLM makes this mistake:** `argsort()[::-1]` is the common NumPy idiom for a descending sort. It is correct when all values differ, and the tie rule sits in a different part of the prompt.

**Bug 3:** `_lloyd`, line 126. The convergence test uses a hidden tolerance that depends on the scale and position of the data.

- **What is wrong:** `np.allclose(new, old)` accepts a difference of up to `1e-8 + 1e-5 * |old|` in each entry. Coordinates near 1,000,000, such as map coordinates in meters, get a tolerance of about 10 meters. Data with a scale near 1e-9 falls below the fixed `1e-8`. In both cases the run stops while labels still change. The question allows an early stop only when a round changes no label, or when the caller passes a positive `eps` and the movement is below it.
- **Minimal input:** `kmeans_from([[1000000], [1000002], [1000010], [1000012]], [[1000000], [1000002]], 10)`
- **Wrong output:** centroids `[[1000000], [1000008]]` and labels `[0, 1, 1, 1]`. The run stops after one round, although a centroid moved by 6. The wrong label for the second point comes from Bug 1. With Bug 1 fixed, the labels are `[0, 0, 1, 1]` and the centroids are still wrong.
- **Right output:** centroids `[[1000001], [1000011]]` and labels `[0, 0, 1, 1]`
- **Caught by:** silent: no existing test catches it. The test with a large shared offset runs zero rounds, so it never reaches the convergence test.
- **Fix:**

```diff
-        converged = np.allclose(new_centers, centers)
+        converged = np.array_equal(new_centers, centers)
```

Exact equality is safe here. The centroids depend only on the labels, so a round with unchanged labels computes exactly the same centroids again. Comparing the labels of two rounds is an equally good fix, and it can save one round.

- **Why an LLM makes this mistake:** "Never compare floats with `==`" is common advice, and `np.allclose` is the usual answer to it. The default tolerances are not visible in the call, so nothing in the code shows that they are wrong for this data.
- **Missing test:** Add this method to `VariantTests`. It fails on the original candidate and still fails when only Bugs 1 and 2 are fixed. It passes on `solution.py`.

```python
    def test_convergence_does_not_depend_on_offset_or_scale(self):
        # Powers of two keep every value and every mean exact in float64.
        for run in self.RUNS:
            for scale, offset in ((1.0, 2.0 ** 20), (2.0 ** -30, 0.0)):
                with self.subTest(run=run.__name__, scale=scale, offset=offset):
                    X = [[v * scale + offset] for v in (0.0, 2.0, 10.0, 12.0)]
                    C, labels = run(X, X[:2], 10)
                    self.assertEqual(C.tolist(), [[1.0 * scale + offset], [11.0 * scale + offset]])
                    self.assertEqual(labels.tolist(), [0, 0, 1, 1])
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a failing input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It finds all 3 bugs, including the silent one. |
| 6 to 7 | This is a solid review. The usual gap is the silent bug or one missing proof. |
| 3 to 5 | The review leaned on the failing tests. Practice reading the code against the Assumptions section first. |
| 0 to 2 | Redo the card after you write `exercise.py` from a blank file. |

Take away 1 point for each correct line that you report as a bug without a failing input. Good answers also name the missing test for Bug 3, which is a full run on data with a large offset or a very small scale.
