# i047: Online assessment ML concepts: metrics, ensembles, losses and a hand forward pass

**Kind:** ml-fundamentals | **Topic:** evaluation and experiment design | **Roles:** ML intern, PhD MLE intern | **Level:** intern | **Round:** CodeSignal online assessment (70 to 75 min in total) | **Reported month:** Jun and Oct 2026 | **Mentions:** 3 (for the whole assessment) | **Difficulty:** medium

**Source:** a reported Pinterest interview (Jun and Oct 2026).

## Problem

The ML intern assessment opens with a short block of machine learning questions. Most are multiple choice, and one sitting also had a blank to fill in. You work alone on CodeSignal, so nobody can answer a clarifying question. The reported topics are these eight:

1. **Confusion matrix reading:** Read TP and FP from a confusion matrix, then compute precision and recall.
2. **Matrix selection:** You get several confusion matrices. Compute recall and the false positive rate (FPR) for each one, and choose every matrix that meets a stated threshold.
3. **Ensemble trade-offs:** Judge the strengths and weaknesses of ensemble methods, including how easy they are to interpret and how much they cost to train.
4. **Bagging:** Explain why bagging reduces overfitting.
5. **Overfitting diagnosis:** A model has high training accuracy and low test accuracy. Name the problem.
6. **Classification losses:** Recognize the losses that suit classification, such as cross-entropy.
7. **Sparse regularization:** Say which penalty sets some coefficients to exactly zero.
8. **Forward pass by hand:** You get the weights and an input for a small neural network whose output layer is a sigmoid. Compute the output and round it to three decimals.

## Examples

The reports do not show the real matrices, weights or answer options. The data below was written for this bank.

**Example 1, one confusion matrix:**

| | Predicted positive | Predicted negative |
|---|---|---|
| Actual positive | 80 | 20 |
| Actual negative | 30 | 170 |

Expected output: TP 80, FP 30, precision 0.727, recall 0.800, FPR 0.150.

**Example 2, matrix selection:** Choose every model with recall at least 0.80 and FPR at most 0.15.

| Model | TP | FN | FP | TN |
|---|---|---|---|---|
| A | 80 | 20 | 30 | 170 |
| B | 90 | 10 | 50 | 150 |
| C | 70 | 30 | 10 | 190 |
| D | 85 | 15 | 16 | 184 |

Expected output: A and D.

**Example 3, forward pass:** The network has two inputs, two sigmoid hidden units and one sigmoid output. Each row of $W_1$ holds the weights into one hidden unit.

$$
x = \begin{bmatrix} 1 \\ 2 \end{bmatrix}, \quad
W_1 = \begin{bmatrix} 0.5 & -0.25 \\ -1.0 & 0.75 \end{bmatrix}, \quad
b_1 = \begin{bmatrix} 0.1 \\ 0.2 \end{bmatrix}, \quad
w_2 = \begin{bmatrix} 1.2 \\ -0.8 \end{bmatrix}, \quad
b_2 = 0.3
$$

Expected output: 0.598.

**Example 4, a second forward pass:** The network has three inputs, two sigmoid hidden units and one sigmoid output.

$$
x = \begin{bmatrix} 1 \\ 0 \\ -1 \end{bmatrix}, \quad
W_1 = \begin{bmatrix} 0.2 & 0.4 & -0.5 \\ -0.3 & 0.1 & 0.2 \end{bmatrix}, \quad
b_1 = \begin{bmatrix} -0.4 \\ 0.2 \end{bmatrix}, \quad
w_2 = \begin{bmatrix} -0.3 \\ 0.6 \end{bmatrix}, \quad
b_2 = 0.1
$$

Expected output: 0.546.

**Example 5, tree split:** A node holds 6 positives and 4 negatives. A split sends 5 positives and 1 negative to the left, and 1 positive and 3 negatives to the right.

Expected output: Gini decrease 0.163, information gain 0.256 bits.

## Constraints

- The whole assessment lasts 70 to 75 minutes. The concept block shares that time with one easy coding problem and two or three ML coding tasks.
- The question set rotates between sittings.
- Time is tight, so get every coding task working before you polish one.
- The rule on NumPy differs between sittings and between problems. Read it before you start the ML coding tasks.
- The webcam stays on. Physical books and a second monitor are forbidden.
- A paper notebook is allowed for arithmetic, and the forward pass needs one because it has many intermediate sigmoid values.
- The preparation notes also suggest a basic calculator and say that it is allowed.
- The forward pass answer has three decimals.
- A perfect score is not required. One candidate moved on without solving every problem fully.

## Variants

- **PhD MLE intern sitting:** It lasted 75 minutes. It had six multiple choice questions and one fill-in-the-blank, and the fundamentals were on the easier side. One easy coding problem and two ML tasks followed (KNN, and a decision tree with bagging).
- **ML intern sitting:** It lasted 70 minutes and had 10 problems. Seven were multiple choice. Three were coding problems: an array local maximum, linear regression by gradient descent, and Gaussian Naive Bayes.

## Follow-ups

The assessment has no interviewer, so no spoken follow-up was reported. The preparation notes recommend the first three drills. The other items are likely next questions that this bank added.

1. Compute recall and FPR by hand from three or four confusion matrices.
2. Run a two-layer sigmoid forward pass to three decimals.
3. Review Gini impurity and information gain, so that the supplied decision tree code looks familiar.
4. Which term of the error does bagging reduce, and what limits the reduction?
5. How does boosting differ from bagging in bias, variance and training cost?
6. Why does L1 give exact zeros when L2 does not?
7. Why is cross-entropy a better fit than squared error for a sigmoid output?
8. How many decimals must you keep in the hidden layer to trust the third decimal of the output?

## Assumptions

1. **Matrix layout:** Rows are the actual classes and columns are the predicted classes, with the positive class first. Read the labels in the real question, because other layouts are common.
2. **Threshold type:** The reports do not give the threshold. This entry uses recall at least 0.80 and FPR at most 0.15, and both limits are inclusive.
3. **Several correct options:** The selection question accepts every matrix that passes, so more than one can be correct.
4. **Hidden activation:** The reports state a sigmoid output layer and many intermediate sigmoid values. This entry therefore uses sigmoid hidden units too.
5. **Network size and biases:** The reports give neither. This entry uses two hidden units and includes biases. Set the bias to zero when a question gives none.
6. **Rounding:** Only the final answer is rounded to three decimals. Intermediate values keep at least four.
7. **Ensemble scope:** Ensemble methods here mean bagging, random forests, boosting and stacking.
8. **Loss list:** The reports name only cross-entropy. This entry adds hinge, exponential and focal loss as the most likely options.
9. **Calculator:** Read the rules on the screen before you use one, because only the preparation notes mention it.
10. **Time budget:** The reports give no split. This entry plans about 12 to 15 minutes for the concept block, with up to 4 of them for the forward pass.
