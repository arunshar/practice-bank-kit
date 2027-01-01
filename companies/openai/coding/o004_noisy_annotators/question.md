# o004: Find and remove noisy annotators to improve a classifier

**Kind:** coding | **Topic:** evaluation and experiment design | **Roles:** MLE, RS, RE | **Level:** untagged | **Round:** technical screen, 60 minutes, and one of two research ML coding rounds. Variant 3 is an onsite coding round, 60 minutes | **Reported month:** Nov 2026, and Mar 2026 for Variant 3 | **Mentions:** 15 linked discussions, 4 of them counted from Aug to Oct 2026 | **Difficulty:** medium | **Frequency label:** low for Variant 3 | **Source:** a reported OpenAI interview (Nov 2026). Variant 3 comes from a second reported OpenAI interview (Mar 2026), from the same source

Only a short summary was available for the base problem. The source gives the task, the variants and two follow-ups. It shows no starter code, no data format, no baseline numbers and no examples. The signatures, the exact scoring rule and all examples below are mine. In the real round, expect to propose the scoring rule yourself.

## Problem

Several people labeled the training data of a classifier, and some of them are unreliable. You get an annotation matrix, in which each example has labels from several annotators. In one reported screen, every example had a binary label from three annotators.

Do these steps:

1. Work out which annotators are bad.
2. Remove their labels.
3. Train the classifier again.
4. Compare it with the baseline that used all labels. The final metrics are expected to beat the baseline.

The matrix is a list with one dictionary `{annotator: label}` per example. Each label is the integer 0 or 1. An annotator who skipped an example has no key there.

**Part 1, the annotators:**

```python
group_annotations(records) -> {example: {annotator: label}}   # records are (example, annotator, label)
majority_vote(votes) -> 0, 1 or None
annotator_scores(matrix, min_support=1) -> {annotator: score or None}
find_bad_annotators(matrix, min_score=0.6, min_support=1, min_keep=2) -> [annotator, ...]
filter_bad_annotators(matrix, bad) -> new matrix of the same length
```

- `majority_vote` returns the label with strictly more votes, and None for a tie or for no votes.
- To score an annotator, compare each of their labels with the majority vote of the other annotators on that example. Skip the example when that vote is None.
- Compute the share of matching labels for reference 0 and for reference 1 separately. The score is the mean of the shares that exist. It is None when fewer than `min_support` examples count.
- `find_bad_annotators` removes the annotator with the lowest score if that score is strictly below `min_score`. It then scores the others again and repeats. It stops when nobody is below the cut or when `min_keep` annotators are left.

**Part 2, the metrics:**

```python
confusion_counts(labels, scores, threshold=0.5) -> (tp, fp, fn, tn)
f1_score(labels, scores, threshold=0.5) -> number
auroc(labels, scores) -> number or None
```

`auroc` is the share of positive and negative pairs in which the positive has the higher score. A pair with equal scores counts one half.

**Part 3, the pipeline:**

```python
train_classifier(rows, targets, lr=0.5, steps=200, l2=0.0) -> (weights, bias)
predict_scores(model, rows) -> [probability, ...]
resample_balanced(rows, targets, seed=0) -> (rows, targets)
compare_pipelines(rows, matrix, test_rows, test_labels, min_score=0.6, min_support=1,
                  resample=False, seed=0, **train_options) -> report
```

- The classifier gives row x the probability `1 / (1 + exp(-(w . x + b)))`. Training starts at zero and takes `steps` full-data gradient steps on the mean cross-entropy plus `l2 / 2` times the sum of the squared weights.
- `resample_balanced` repeats random examples of the smaller class until both classes have the same size. The originals come first, in their own order.
- `report["bad"]` lists the removed annotators. `report["baseline"]`, `report["filtered"]` and `report["weighted"]` each hold `f1`, `auroc`, `labels_kept` and `rows_used`. The third one belongs to the data-budget follow-up.

## Examples

All of these examples are mine.

**Example 1:** Three annotators label four examples.

| example | a | b | c |
|---|---|---|---|
| 0 | 1 | 1 | 0 |
| 1 | 0 | 0 | 0 |
| 2 | 1 | 1 | 1 |
| 3 | 0 | 0 | 1 |

The scores are `a = 1.0`, `b = 1.0` and `c = 0.5`. With the cut 0.6, the bad list is `["c"]`. The majority votes after the removal are `[1, 0, 1, 0]`.

**Example 2:** `labels = [1, 0, 1, 0]` and `scores = [0.9, 0.9, 0.4, 0.1]`.

- At threshold 0.5 the counts are `tp = 1, fp = 1, fn = 1, tn = 1`, and F1 is 0.5.
- At threshold 0.4 the counts are `tp = 2, fp = 1, fn = 0, tn = 1`, and F1 is 0.8.
- The AUROC is 0.625.

**Example 3:** Seven examples have the labels below, in the order a, b, c.

`110, 110, 001, 001, 100, 000, 010`

The first scores are `a = 0.5`, `b = 0.5` and `c = 1/6`, so all three are below 0.6. The answer is still only `["c"]`.

## Constraints

- The source gives no limits on the number of examples, annotators or features.
- The round lasts 60 minutes, and the source says that a simple annotator model is what gets graded.
- Labels other than the integers 0 and 1 raise `ValueError`.
- Use the standard library only. One reported version accepts plain dictionaries in place of pandas.

## Variants

These three come from the source. The function signatures are mine.

1. **Plain dictionaries:** A technical-screen version allows Python dictionaries in place of pandas and mixes the coding with open discussion. The base problem here already uses dictionaries.
2. **Data selection:** A recent research-track round used the same noisy labels, but the task was to decide which examples to keep. Ask whether the goal is to score annotators or to select examples. Write these functions:
   - `select_examples(confidences, min_confidence, max_drop_fraction=1.0) -> kept indices`. A candidate to drop has a confidence of None or one strictly below `min_confidence`. At most `max_drop_fraction` of the examples may go, and the least confident go first.
   - `label_confidences(rows, labels, folds=5, **train_options) -> [probability, ...]`. Each value is the probability that a model gives to the example's own label, when that model did not train on the example's fold. Example i is in fold `i % folds`.
   - My example: `select_examples([0.9, 0.2, None, 0.5, 0.2], 0.5, 0.4)` returns `[0, 3, 4]`.
3. **Code reading, a separate onsite round (RE and MLE):** You get a PyTorch file of more than 400 lines that holds this classifier, and the file is messy on purpose. You complete 3 parts and 1 bonus in 60 minutes. The source does not say what the parts ask.
   - **Focus:** You must understand the existing code and extend it. The round is not a bug hunt, and you do not write the classifier from scratch.
   - **Grading:** The interviewer watches how fast you find your way in the file and where you stop to ask questions.
   - **Complexity questions:** Many questions ask for time and space complexity. They cover the existing code as well as the code that you add.
   - **Reported example:** What are the time and space complexity of the matrix product `A @ B`? Be ready for the same question about attention, about a convolution and about a batched matrix product. Candidates who know only the cubic rule for a matrix product get stuck here.
   - **Self-check (mine):** Write three functions that count the multiplications, so you can test your formulas. The contracts are below.

```python
matmul_cost(a_shape, b_shape) -> (output shape, multiplications)
attention_cost(batch, tokens, width, heads) -> (multiplications, number of attention scores)
conv2d_cost(batch, in_channels, out_channels, height, width, kernel,
            stride=1, padding=0, groups=1) -> (output shape, multiplications)
```

   - `matmul_cost` uses the schoolbook method. The last two sizes of a shape are the matrix. The sizes before them are batch sizes, which are lined up from the right. A batch size of 1 or a missing one stretches to match the other.
   - `attention_cost` counts one self-attention layer with query, key, value and output projections of size `width x width` and no bias. Each head has `width / heads` channels. Count only the matrix products.
   - `conv2d_cost` uses a square kernel. The output shape is `(batch, out_channels, output height, output width)`.
   - My examples: `matmul_cost((8, 2, 3), (3, 4))` returns `((8, 2, 4), 192)`. `attention_cost(1, 10, 8, 2)` returns `(4160, 200)`. `conv2d_cost(1, 3, 16, 32, 32, 3, padding=1)` returns `((1, 16, 32, 32), 442368)`.

**Practice for Variant 3 (from the source):** Take small but real PyTorch code that you have not seen, such as a single-file GPT, a distributed training scaffold or a trainer framework. Draw its call graph in under 20 minutes. As a second drill, open an unfamiliar repository and explain its data flow after 10 minutes.

## Follow-ups

The first two come from the source. The others are mine, and they build on preparation topics that the source names.

1. Explain the evaluation metrics of a classifier, including F1 and AUROC. When does each one mislead?
2. The inputs have many dimensions, so you may drop only a small share of the data. What do you change? Write `weighted_targets(matrix, scores, clip=0.01) -> [probability or None, ...]`, which returns the probability that the true label is 1. Assume equal class odds beforehand and independent errors, and let an annotator with score p be right with probability p. For scores `a = 0.9` and `c = 0.5`, the votes `{a: 1, c: 0}` give 0.9.
3. Build the annotator agreement matrix and Cohen's kappa. Write `pairwise_agreement(matrix)` and `cohen_kappa(matrix, a, b)`. Why is kappa better than raw agreement? For a = `1, 1, 0, 0` and b = `1, 0, 0, 0`, kappa is 0.5.
4. What does the Dawid-Skene algorithm do, in one sentence and then in detail?
5. What do you do when the filtered classifier does not beat the baseline?

## Assumptions

- **Trusted test set:** The test labels are correct, and both classifiers use the same test rows. The source does not say this, so ask.
- **Goal:** The base task scores annotators. Selecting examples is variant 2.
- **Ties in a vote:** A tie gives None. The hard-label pipelines leave that example out of training.
- **Cut:** A score equal to `min_score` keeps the annotator. The default of 0.6 is my choice, because a coin flip and a constant answer both have an expected score of about 0.5.
- **Equal lowest scores:** The annotator who appears first in the matrix is removed first.
- **Two annotators:** They are never judged, because a disagreement does not show who is wrong. `min_keep` must be at least 2.
- **No evidence:** A score of None never removes an annotator.
- **Empty examples:** An example that loses every label stays in the matrix as an empty dictionary, so positions still match the feature rows.
- **Duplicates:** Two labels from one annotator for one example raise `ValueError`.
- **Bad values:** Parallel lists of different lengths raise `ValueError`, and so does a NaN score in a metric. `train_classifier` also rejects an empty training set, rows of different widths and a feature that is not finite. `predict_scores` rejects a row whose width does not match the weights. An annotator score, a confidence, a target of `train_classifier`, `min_score`, `min_confidence` and `max_drop_fraction` must lie between 0 and 1. The other limits are `min_support >= 1`, `2 <= folds <= number of rows`, `0 < clip < 0.5`, `lr > 0`, `steps >= 0` and `l2 >= 0`. A value that breaks one of these limits raises `ValueError`.
- **Threshold:** A score equal to the threshold counts as a positive prediction.
- **Undefined metrics:** F1 is 0.0 when its denominator is 0. AUROC is None when a class is missing. Kappa is None when the expected agreement is 1 or when nothing is shared.
- **Class of a soft target:** `resample_balanced` puts a target of at least 0.5 in class 1.
- **Drop budget:** The number of dropped examples is rounded down. On equal confidence the smaller index goes first, and None goes before every number.
- **Resampling:** It is off by default. When it is on, it applies to the training data of all three classifiers and never to the test set.
- **Tensor sizes in Variant 3:** Every size is an integer of at least 1, and `padding` is an integer of at least 0. A matrix shape has at least two sizes. Shapes that do not fit, a `heads` that does not divide `width`, a `groups` that does not divide both channel counts, and a kernel that is larger than the padded input all raise `ValueError`.
