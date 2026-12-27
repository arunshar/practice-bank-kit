# o004 AI review answers

This is the answer key. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. All outputs below come from running the code.

## Bug 1

**Bug 1:** `find_bad_annotators`, lines 111 to 115, scores the annotators only once.

**What is wrong:** The statement removes one annotator, scores the others again without those labels, and repeats. The candidate takes everybody who is below the cut in the first pass. A bad annotator also spoils the references of the good ones, so a good annotator can be removed on a score that is out of date. The opposite error is possible too, because a removal can push somebody else below the cut.

**Minimal input:**

```python
rows = [(0, 0, 0, 0), (0, 0, 0, 1), (0, 0, 1, 1)]
find_bad_annotators([dict(zip("abcd", row)) for row in rows])
```

- The code returns `["d", "a"]`.
- The right result is `["d"]`. The first scores are `a = 0.5`, `b = 0.5`, `c = 2/3` and `d = 1/3`. After d is removed, a and b both score 1.0 and c still scores 2/3.

**Caught by:** `Finding.test_exact_tie_from_different_fractions` and `Finding.test_random_against_reference_loop`. The test named `test_example_3_scores_again_after_each_removal` does not catch it. That example has three annotators, so `min_keep=2` allows only one removal and hides the missing second pass.

**Fix:**

```diff
-    scores = annotator_scores(matrix, min_support)
-    below = [name for name, score in scores.items() if score is not None and score < min_score]
-    below.sort(key=lambda name: scores[name])
-    removable = max(0, len(scores) - min_keep)
-    return below[:removable]
+    bad: list[Annotator] = []
+    remaining = matrix
+    while True:
+        scores = annotator_scores(remaining, min_support)
+        known = [name for name, score in scores.items() if score is not None]
+        if len(scores) <= min_keep or not known:
+            return bad
+        worst = min(known, key=lambda name: scores[name])
+        if scores[worst] >= min_score:
+            return bad
+        bad.append(worst)
+        remaining = filter_bad_annotators(remaining, [worst])
```

**Why an LLM makes this mistake:** Computing scores, filtering by a cut and sorting is a very common pattern. It handles the cut, the ties and `min_keep`, and it passes all three examples in the statement. The docstring describes the single pass with confidence, so the code and its comment agree with each other but not with the statement.

## Bug 2

**Bug 2:** `auroc`, line 159, gives tied scores different ranks.

**What is wrong:** A positive and a negative with equal scores must count one half. The rank-sum formula does this only when every member of a tied block gets the mean rank of the block. The candidate numbers the sorted positions 1, 2, 3 and so on, so a tie is decided by the order of the input rows.

**Minimal input:** `auroc([0, 1], [0.5, 0.5])`

- The code returns 1.0. With the labels in the order `[1, 0]` it returns 0.0.
- The right result is 0.5 in both cases.

**Caught by:** `Metrics.test_example_2` (0.5 where 0.625 is right), `Metrics.test_edges` and `Metrics.test_auroc_against_all_pairs`.

**Fix:**

```diff
-    rank_sum = sum(rank for rank, i in enumerate(order, start=1) if labels[i] == 1)
+    rank_sum = 0.0
+    start = 0
+    while start < len(order):
+        end = start
+        while end < len(order) and scores[order[end]] == scores[order[start]]:
+            end += 1
+        mean_rank = (start + 1 + end) / 2
+        rank_sum += mean_rank * sum(labels[i] for i in order[start:end])
+        start = end
```

**Why an LLM makes this mistake:** The short rank-sum formula is well known and is usually shown for scores without ties. It is correct for continuous scores, so a quick check on random floats passes.

## Bug 3

**Bug 3:** `compare_pipelines`, line 267, does not pass `min_support` to `annotator_scores` for the weighted classifier.

**What is wrong:** The caller sets `min_support` to say how much evidence a score needs. `find_bad_annotators` receives the value, but the soft targets use the default of 1. An annotator with one lucky match then gets a score of 1.0 and a very large weight. The right score is None, which means weight 0.

**Minimal input:**

```python
rows = [[1.0], [-1.0], [3.0], [-3.0]]
matrix = [{"a": 1, "b": 1, "d": 1}, {"a": 0, "b": 0}, {"d": 0}, {"d": 1}]
report = compare_pipelines(rows, matrix, [[1.0], [-1.0]], [1, 0], min_support=2)
report["weighted"]
```

- The code returns `f1 = 0.0` and `auroc = 0.0`. Annotator d has only one example that counts, but d gets the score 1.0. The last two targets become 0.01 and 0.99, and they turn the classifier around.
- The right result is `f1 = 1.0` and `auroc = 1.0`. The score of d is None, so the last two targets are 0.5.

**Caught by:** This bug is silent: no existing test catches it. No test passes `min_support` to `compare_pipelines`.

**Fix:**

```diff
-    soft_targets = weighted_targets(matrix, annotator_scores(matrix))
+    soft_targets = weighted_targets(matrix, annotator_scores(matrix, min_support))
```

**Missing test:** Add this method to the `Pipeline` class in `test_solution.py`. It fails on the candidate and passes on the reference solution.

```python
    def test_weighted_pipeline_respects_min_support(self):
        rows = [[1.0], [-1.0], [3.0], [-3.0]]
        matrix = [{"a": 1, "b": 1, "d": 1}, {"a": 0, "b": 0}, {"d": 0}, {"d": 1}]
        report = compare_pipelines(rows, matrix, [[1.0], [-1.0]], [1, 0], min_support=2)
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["weighted"]["auroc"], 1.0)
        self.assertEqual(report["weighted"]["f1"], 1.0)
```

**Why an LLM makes this mistake:** The weighted classifier is a follow-up that was added to a finished pipeline. The parameter has a default, so leaving it out raises no error, and `min_support` is visibly used a few lines above.

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the wrong line and the broken rule.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a small fix that keeps the other tests green. For Bug 3, this point also needs the missing test.

Take away 1 point for each false alarm that the candidate defends after a check. A score of 8 or 9 is strong, 6 or 7 is a pass, and 5 or less means that you should repeat the card. Somebody who stops when the test suite is green finds at most two bugs and gets at most 6 points.
