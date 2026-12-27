# k027: Six multiple-choice questions on ML basics

**Kind:** ml-fundamentals | **Topic:** classical ML and the bias-variance trade-off | **Roles:** MLE | **Level:** untagged | **Round:** ML assessment | **Reported month:** May 2026 | **Mentions:** 2 | **Difficulty:** untagged

**Source:** a reported Coinbase interview (May 2026).

## Problem

The ML assessment has a block of six multiple-choice questions on machine learning basics. The source gives only the themes. It does not show the questions or their answer choices. Be ready to pick the right option quickly on these four themes:

1. **Precision and recall:** Compute both from a confusion matrix, and say how they change with the decision threshold and the class balance.
2. **Ensemble methods:** Compare bagging, random forests, boosting and stacking by how they train, which error they reduce and what they cost.
3. **PCA compared with LDA:** Say what each method optimizes, which one uses labels, and how many components each one can give.
4. **Bias and variance:** Name the problem from training and validation scores, and pick the change that fixes it.

**Practice set:** The six questions below were written for this bank. They are not the reported questions. The answer key is in `answer.md`.

**Q1:** A classifier flags an item when its score is at or above a threshold. You raise the threshold. Which statement must be true?

- A. Precision rises.
- B. Recall does not rise.
- C. The false positive rate rises.
- D. Accuracy rises.

**Q2:** A fraud model has TP 80, FN 20, FP 120 and TN 9,780. What are precision and recall?

- A. Precision 0.40 and recall 0.80
- B. Precision 0.80 and recall 0.40
- C. Precision 0.986 and recall 0.80
- D. Precision 0.40 and recall 0.012

**Q3:** Which statements about ensembles are true? Select all that apply.

- A. Bagging trains its models independently on bootstrap samples.
- B. Boosting trains its models independently and averages them.
- C. A random forest samples features at each split to make its trees less correlated.
- D. An ensemble always beats its best member.

**Q4:** The data has 50 features and 10 classes. How many discriminant directions can LDA give at most?

- A. 9
- B. 10
- C. 49
- D. 50

**Q5:** The feature with the largest variance carries no information about the class. You keep one dimension for a classifier. Which statement is most accurate?

- A. PCA is the safer choice, because it keeps the most variance.
- B. LDA is the safer choice, because it uses the labels to find a direction that separates the class means.
- C. Both methods give the same direction.
- D. Neither method can be used before a classifier.

**Q6:** A single deep decision tree has a training error of 0.02 and a validation error of 0.19. Which change is most likely to help?

- A. Let the tree grow deeper.
- B. Remove the minimum leaf size.
- C. Average many such trees that were trained on bootstrap samples.
- D. Train on half of the data.

## Examples

The source shows no worked example. The data below was written for this bank.

**Example 1, a rare positive class:** One fraud model is scored on 10,000 transactions.

| | Predicted positive | Predicted negative |
|---|---|---|
| Actual positive | 80 | 20 |
| Actual negative | 120 | 9,780 |

Expected output: precision 0.400, recall 0.800, F1 0.533, FPR 0.012, accuracy 0.986. A model that never flags anything has accuracy 0.990.

**Example 2, moving the threshold:** Six items have scores 0.90, 0.80, 0.70, 0.55, 0.40 and 0.30. Their labels are 1, 0, 1, 1, 0 and 0. An item is flagged when its score is at or above the threshold.

Expected output:

| Threshold | Precision | Recall |
|---|---|---|
| 0.50 | 0.750 | 1.000 |
| 0.75 | 0.500 | 0.333 |
| 0.85 | 1.000 | 0.333 |

**Example 3, ensemble variance:** Twenty models each have variance 1.0 and pairwise correlation 0.4. You average them.

Expected output: the variance of the average is 0.43.

**Example 4, majority vote:** Three independent classifiers each have accuracy 0.7 on a two-class task.

Expected output: the majority vote has accuracy 0.784.

**Example 5, PCA against LDA:** Class A has the points (-4, 2), (4, 2), (0, 1) and (0, 3). Class B has the points (-4, -2), (4, -2), (0, -1) and (0, -3). Reduce the data to one dimension.

Expected output: PCA picks the horizontal axis, which holds 64% of the variance and gives both classes the same mean. LDA picks the vertical axis, which separates the two classes completely.

**Example 6, bias and variance at one point:** The true value is 10 and the noise variance is 1. Three training samples give predictions 7, 8 and 9 for model S, and 6, 10 and 14 for model D. Treat the three predictions as the whole distribution.

Expected output:

| Model | Bias squared | Variance | Expected squared error |
|---|---|---|---|
| S | 4.000 | 0.667 | 5.667 |
| D | 0.000 | 10.667 | 11.667 |

## Constraints

- The block has six questions, and all of them are multiple choice.
- The source gives no time limit, passing score or penalty for a wrong answer.
- The source does not say whether a question can have several correct options.
- The source does not state the calculator or note rules for this block.

## Variants

No variant of this block was reported. The same two reports also list coding tasks: bagging from scratch (k010), k-means from scratch (k011) and a neural network forward pass (k026). One of them also lists a decision tree from scratch (k016).

## Follow-ups

No follow-up was reported, and a multiple-choice block has no interviewer. The guide's preparation advice names multiple-choice fundamentals and suggests a CodeSignal course on classification algorithms and metrics as a primer. This bank added the questions below, because the same themes can return in the ML domain round.

1. Why can precision fall when you raise the threshold?
2. Which metric do you report when positives are 1% of the data?
3. What limits the gain from adding more trees to a random forest?
4. When does boosting overfit?
5. Why does LDA give at most $C-1$ directions for $C$ classes?
6. When is PCA a better choice than LDA before a classifier?
7. Must you scale the features before PCA, and before LDA?
8. What do learning curves look like for high bias and for high variance?

## Assumptions

1. **Meaning of LDA:** LDA means linear discriminant analysis, because the source pairs it with PCA. Latent Dirichlet allocation is a topic model with the same initials. It gets one rapid-fire item in case an option uses it.
2. **Missing questions:** The six real questions are not shown. This entry covers every concept that the four themes name and adds six practice questions in the same format.
3. **Split of questions:** The source does not say how six questions divide over four themes. The practice set uses two on precision and recall, one on ensembles, two on PCA and LDA, and one on bias and variance.
4. **Number of correct options:** One option is correct unless the question says "select all that apply".
5. **Platform:** This entry assumes that the block runs on CodeSignal with the other assessment tasks. The source ties CodeSignal to the assessments in general and does not name it for this block.
6. **Time:** Plan about one minute for each question, because no limit was reported.
7. **Matrix layout:** Rows are the actual classes and columns are the predicted classes, with the positive class first.
8. **Ensemble scope:** Ensemble methods here mean bagging, random forests, boosting and stacking.
9. **Bias and variance:** The decomposition uses squared error. For classification, use the terms to describe underfitting and overfitting.
