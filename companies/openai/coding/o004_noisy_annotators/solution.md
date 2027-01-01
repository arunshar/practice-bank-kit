# o004: Solution

**Clarifying questions:**

1. Do we have a small set of trusted labels? With one, I can score annotators against it, and I can trust the final comparison.
2. Should I score annotators or select training examples? A reported round asked for the second.
3. Does every annotator label every example, or are labels missing?
4. How many annotators are there, and may several of them be bad? Majority-based scoring needs mostly reliable annotators.
5. How unbalanced are the classes? This decides the score and the metric.
6. How much data may I drop, and is the limit on labels or on examples?
7. Which metric must beat the baseline, and at which threshold?

**Brute force:** For each annotator and each example, collect the labels of the other annotators, take their majority, and compare. With $N$ examples and $A$ annotators this costs $O(N A^2)$ time. The test file uses this version as its reference. AUROC by brute force compares every positive with every negative, which costs $O(n^2)$ on $n$ test rows.

**Optimal approach:** The pipeline has four steps, and each one is simple.

1. **Score each annotator against the others:** The majority must exclude the annotator's own vote. With three annotators, a person who votes with the majority would otherwise help to create the reference that judges them. The key insight is that one count per example is enough. Count the ones and zeros once, then subtract the annotator's own vote to get the lead of the others. The work per label is constant.
2. **Average the match rate over the two classes:** Suppose 95% of the examples are negative and an annotator always answers 0. Raw agreement is about 95%, although the labels carry no information. The class average gives this annotator 0.5, which is the same as a coin flip. A cut slightly above 0.5 then has a clear meaning.
3. **Remove the worst annotator and score again:** A bad annotator also spoils the references for the good ones. In Example 3 all three first scores are below the cut, so a single pass would remove everybody. The loop removes only c, and then it stops because two people cannot judge each other.
4. **Vote, retrain and compare:** Take the majority of the remaining labels, leave out ties, train the same classifier with the same settings, and evaluate both versions on the same trusted test set. Report F1, AUROC, the labels kept and the rows used.

For AUROC, sort by score and walk through blocks of equal scores. Each positive wins against every negative in earlier blocks and gets half a win for every negative in its own block. The code counts half wins as integers.

**Why it is optimal:** Let $L$ be the number of labels, and assume that every example starts with at least one label, so $N \le L$. Take a matrix in which every example has three equal labels, so every score is 1. Flipping any single label lowers the score of its annotator, so a correct method must read all $L$ labels of this matrix. The scoring pass takes $O(L)$ time, so it matches this bound. The statistical rule is a heuristic and carries no such guarantee. It is a good choice here because it is short, easy to explain and easy to check.

**Complexity:**

| Step | Time | Extra space |
|---|---|---|
| `annotator_scores` | $O(L)$ | $O(A)$ |
| `find_bad_annotators`, with $B$ removals | $O((B + 1) L)$ | $O(L)$ |
| `pairwise_agreement` | $O(N A^2)$ | $O(A^2)$ |
| `train_classifier`, $T$ steps and $d$ features | $O(T N d)$ | $O(d)$ |
| `auroc` | $O(n \log n)$ | $O(n)$ |
| `label_confidences`, $K$ folds | $O(K T N d)$ | $O(N + d)$ |
| `select_examples` | $O(N \log N)$ | $O(N)$ |

**Measured result:** I ran a synthetic check with 200 training rows, 20 features, 500 test rows and 20 seeds, with 60 training steps. Annotators a and b were right 90% of the time. The table shows the mean F1, the mean AUROC and the mean number of rows used.

| Third annotator | Baseline | Filtered | Weighted |
|---|---|---|---|
| Coin flip | 0.880 / 0.955 / 200 | 0.917 / 0.979 / 164 | 0.900 / 0.969 / 200 |
| Almost always answers 1 | 0.872 / 0.964 / 200 | 0.917 / 0.979 / 164 | 0.900 / 0.969 / 200 |
| Wrong 90% of the time | 0.841 / 0.926 / 200 | 0.917 / 0.979 / 164 | 0.879 / 0.960 / 200 |

These numbers describe this synthetic setup only. The errors there do not depend on the features, and real annotators often fail on the same hard examples.

**Variants:**

1. **Plain dictionaries:** `group_annotations` turns (example, annotator, label) records into nested dictionaries. It is the counterpart of a pandas pivot, and it raises an error on a duplicate where a pivot might average silently.
2. **Data selection:** First get one confidence per example, then drop the least confident ones within a budget.
   - With several labels per example, use $\max(p, 1 - p)$, where $p$ comes from `weighted_targets`.
   - With one label per example, use `label_confidences`. It trains on the other folds and asks how likely the given label is. A model that trained on the example could memorize the wrong label, so the held-out fold matters.
   - The risk is that a hard but correct example near the boundary also has a low confidence. Keep the drop budget small, look at a sample of the dropped examples, and check the drop rate per class.
3. **Code reading:** Read the file from the entry point: data loading, vote aggregation, model, training loop, evaluation. Write the tensor shape next to each line before you answer a complexity question. These are the costs and defects to look for:
   - A mini-batch epoch of a linear model costs $O(N d)$ time, and the parameters and one batch of size $m$ take $O(d + m d)$ space. A hidden layer of width $h$ changes the time to $O(N d h)$.
   - A nested loop over annotator pairs costs $O(N A^2)$. A product of the annotation matrix with its transpose has the same operation count, but it runs in one vectorized call.
   - Appending a loss tensor to a list keeps its graph alive, so memory grows with the number of steps. Use `loss.item()`.
   - Look for a missing `model.eval()` or `torch.no_grad()` in evaluation, a sigmoid applied before `BCEWithLogitsLoss`, a missing `zero_grad()`, and a scaler that was fitted on the test rows.
   - For the refactoring, first write a test that pins the current metrics under a fixed seed. Then split the file into load, filter, train and evaluate functions, and check that the numbers do not change.

**Follow-ups:**

1. **F1 and AUROC:** Precision is $TP / (TP + FP)$, and recall is $TP / (TP + FN)$. F1 is their harmonic mean, which equals $2TP / (2TP + FP + FN)$.
   - F1 depends on one threshold and ignores true negatives. It suits a rare positive class when a decision threshold is fixed. It can fall only because the threshold no longer fits, so tune the threshold on validation data.
   - AUROC is the probability that a random positive scores above a random negative, with half credit for a tie. It needs no threshold, and rescaling the scores in an increasing way does not change it. It says nothing about calibration.
   - AUROC can look good when positives are rare, because the many negatives keep the false positive rate small. I would add average precision in that case.
   - With one class in the test set, AUROC is undefined. With no positive prediction, precision is undefined, and the F1 formula gives 0 when positives exist.
2. **Little data may be dropped:** Separate labels from examples first. Removing one of three annotators removes a third of the labels, but an example leaves the training set only when the remaining two disagree. In the synthetic check, about 82% of the rows stayed. If that loss is still too large, I have three options.
   - **Use soft targets:** Give each annotator the weight $\log(p / (1 - p))$ and turn the signed sum of the votes into a probability with the sigmoid. This is Bayes' rule under equal class odds and independent errors. A coin flipper gets weight 0. An annotator who is mostly wrong gets a negative weight, so their labels still help. Every labeled row stays, and cross-entropy accepts the soft target.
   - **Drop within a budget:** Use `select_examples` with a maximum drop fraction.
   - **Lower the model's need for data:** Add an L2 penalty, reduce the dimension, or start from pretrained features.
   - I would test these choices before I trust them. In my synthetic check the soft targets beat the baseline but not the filter. A row whose two remaining labels disagree has a target near 0.5, so it says almost nothing about the class. The count of rows overstates what the filter lost.
3. **Agreement matrix and kappa:** Kappa is $(p_o - p_e) / (1 - p_e)$. It subtracts the agreement that two people would reach by chance, given how often each one answers 1. An annotator who always answers 0 has a high raw agreement on rare positives and a kappa of 0. In the agreement matrix, a random annotator shows up as a row of low values. A block of annotators who agree only with each other suggests a shared misreading of the guidelines or copied work. Kappa itself also becomes unstable when one class is very rare.
4. **Dawid-Skene:** It treats the true labels as hidden and uses expectation maximization to estimate them together with a confusion matrix for each annotator.
   - Start the label probabilities $q_i(k)$ from the vote shares.
   - In the M step, set the class prior to the mean of $q_i(k)$. Set $\pi_a(k, l)$, the chance that annotator $a$ says $l$ when the truth is $k$, to the $q$-weighted share of such answers.
   - In the E step, set $q_i(k)$ proportional to the prior of $k$ times the product of $\pi_a(k, l_{ia})$ over the annotators of example $i$.
   - Repeat until the values stop changing. One round costs $O(LC)$ for $C$ classes with sparse labels, plus $O(A C^2)$ to normalize the matrices.
   - It handles an annotator who is biased toward one class, which a single accuracy cannot describe. It can settle on a poor local optimum, and it assumes that errors are independent given the true label. I would offer it as the next step and not write it first.
5. **No improvement over the baseline:** Work through the causes in order.
   - Check the test labels. If the same bad annotators labeled the test set, the comparison is biased toward the baseline.
   - Check that the seed, the rows and the settings match. Repeat over several seeds or bootstrap the test set, because one small difference may be noise.
   - Print the scores and the support of each annotator. A cut that is too low removes nobody, and one that is too high removes good people.
   - Check the class balance after filtering. Resample or adjust the threshold when it moved.
   - Tune the cut on a validation split and never on the test set. If the gain is still zero, say so. The majority vote may already have fixed most of the errors.

**Pitfalls:**

- The annotator's own vote must not count in the reference.
- Raw agreement rewards a constant answer when one class is rare.
- A majority vote cannot expose a bad majority. If two of three annotators are bad, use trusted labels.
- Python treats `True` as 1, and a label of -1 would index the last entry of a list. The code rejects both.
- Dropping empty rows from the matrix without dropping the same feature rows breaks the alignment.
- Tied scores need half credit in AUROC. A plain sort gives a result that depends on the order of the rows.
- Resampling before the train and test split puts copies of one example on both sides.
- `0.29 * 100` is slightly below 29 in floating point, so the drop budget adds a tiny constant before it rounds down.
- The mean of the shares 3/5 and 7/10 is exactly 0.65, but adding the two rounded shares and halving gives 0.6499999999999999. A strict cut at 0.65 would then remove a person who meets it. The code computes the mean with one integer division, so equal scores also stay equal.
- A complex annotator model can use up the hour. Finish the simple pipeline and check its numbers first.

**How to say it in the interview:**

1. "I will first ask whether we have trusted labels and whether you want me to score annotators or select examples."
2. "My baseline is a majority vote over everybody, with F1 and AUROC on a fixed test set."
3. "I score each annotator against the majority of the others and average over the two classes, so a constant answer scores one half."
4. "I remove the worst annotator, score again, and stop when everyone passes or when two people are left."
5. "Now I vote again, retrain with the same settings, and report both metrics together with the labels and rows I kept."
6. "If we cannot afford to lose rows, I would turn the votes into soft targets. With more time I would try Dawid-Skene."
