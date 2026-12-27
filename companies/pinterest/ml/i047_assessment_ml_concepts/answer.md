# i047 answer bank: online assessment ML concepts

**How to use this file:** Work the examples in `question.md` on paper first. Then say each one-breath answer aloud and write its formula from memory. In the real assessment you only pick or type an answer, so speed and exact definitions matter most.

**Time plan:** Spend about one minute on each concept question and up to four minutes on the forward pass. Do the forward pass last within the block. Pick your best option when you are stuck, and return only if time remains.

## Part A: Metrics

### 1. Reading a confusion matrix

**One breath:** TP and FN are the actual positives, split by what the model said. FP and TN are the actual negatives, split the same way. Precision divides TP by everything predicted positive, and recall divides TP by everything actually positive.

**Math:**

$$
\text{Precision} = \frac{TP}{TP+FP}, \qquad \text{Recall} = \text{TPR} = \frac{TP}{TP+FN}
$$

$$
\text{FPR} = \frac{FP}{FP+TN}, \qquad \text{Accuracy} = \frac{TP+TN}{TP+FP+FN+TN}, \qquad F_1 = \frac{2\,TP}{2\,TP+FP+FN}
$$

**Worked example:** Example 1 has TP 80, FN 20, FP 30 and TN 170. Precision is $80/110 = 0.727$. Recall is $80/100 = 0.800$. FPR is $30/200 = 0.150$. Accuracy is $250/300 = 0.833$, and F1 is $160/210 = 0.762$.

**Intuition:** The second word names the prediction, and the first word says whether it was right. A false positive is a positive prediction that was wrong. Precision looks along the predicted positive column, and recall looks along the actual positive row.

**Common trap:** Some tables put predictions in the rows, and some put the negative class first. Label the four cells before you compute. A transposed table swaps FP with FN, so it swaps precision with recall.

**Follow-up:** When does accuracy mislead?

**Answer:** It misleads when classes are imbalanced. If 1% of the examples are positive, a model that always says negative has accuracy 0.99 and recall 0. Its precision is 0/0, which is undefined, because it never predicts a positive. Recall and PR-AUC show the failure.

**Follow-up:** What happens to precision and recall when you raise the decision threshold?

**Answer:** Recall can only fall or stay the same, because fewer items are flagged. Precision usually rises, but this is not guaranteed.

### 2. Recall and FPR across several matrices

**One breath:** Recall uses only the actual positives, and FPR uses only the actual negatives. I compute both for each matrix, compare them with the limits, and keep every matrix that passes both.

**Math:** The rule in Example 2 is:

$$
\frac{TP}{TP+FN} \ge 0.80 \quad \text{and} \quad \frac{FP}{FP+TN} \le 0.15
$$

**Worked example:**

| Model | Recall | FPR | Result |
|---|---|---|---|
| A | 80/100 = 0.80 | 30/200 = 0.15 | passes, exactly on both limits |
| B | 90/100 = 0.90 | 50/200 = 0.25 | fails on FPR |
| C | 70/100 = 0.70 | 10/200 = 0.05 | fails on recall |
| D | 85/100 = 0.85 | 16/200 = 0.08 | passes |

A and D pass. With strict limits only D would pass, so check whether the question says "at least" or "more than".

**Shortcut:** Check the easier limit first and drop the models that fail. You can also compare counts without dividing. With 200 negatives, FPR at most 0.15 means FP at most 30.

**Intuition:** Each matrix is one point on a ROC plot, with FPR on the horizontal axis and recall on the vertical axis. The rule keeps the points inside a box in the upper left corner.

**Common trap:** FPR is not $1 - \text{precision}$. That quantity is the false discovery rate, $FP/(TP+FP)$. For model A the false discovery rate is $30/110 = 0.273$, while the FPR is 0.150.

**Follow-up:** Does FPR change when the positive class becomes rarer?

**Answer:** Recall and FPR stay the same if the score distribution within each class stays the same. Precision falls, because the same FPR now applies to many more negatives. With class prior $\pi$:

$$
\text{Precision} = \frac{\pi\,\text{TPR}}{\pi\,\text{TPR} + (1-\pi)\,\text{FPR}}
$$

## Part B: Ensembles and overfitting

### 3. Pros and cons of ensemble methods

**One breath:** An ensemble combines several models, and it usually predicts better and more steadily than one of them alone. The price is more training and inference cost, more memory, and a model that is harder to interpret. Bagging trains its models independently, boosting trains them in sequence, and stacking trains a second model on their predictions.

| Method | Training | Main effect | Main cost |
|---|---|---|---|
| Bagging | in parallel, on bootstrap samples | lowers variance | many full models |
| Random forest | bagging plus random features at each split | lowers variance further | less readable than one tree |
| Boosting | in sequence, each model corrects the last ones | mainly lowers bias | sequential, needs tuning |
| Stacking | base models, then a meta-model | combines different strengths | needs out-of-fold predictions |

**Math:** For regression with an averaged ensemble $\bar f$ and equal weights, the ambiguity decomposition holds at every input:

$$
(\bar f - y)^2 = \frac{1}{B}\sum_{b=1}^{B} (f_b - y)^2 \;-\; \frac{1}{B}\sum_{b=1}^{B} (f_b - \bar f)^2
$$

The ensemble error equals the average member error minus the disagreement between members. Under squared error, the average can therefore never be worse than the average member.

**Intuition:** Models that make different mistakes cancel part of each other's error. Copies of the same model make the same mistakes, so they add cost and no accuracy.

**Common trap:** An option that says ensembles are easier to interpret than one tree is false. An option that says an ensemble always beats its best member is also false.

**Follow-up:** Can you still explain an ensemble's predictions?

**Answer:** You can do it only indirectly. Permutation importance ranks the features, SHAP splits one prediction between features, and partial dependence shows an average effect. None of them gives the single readable path that one small tree gives.

**Follow-up:** Can boosting be parallelized?

**Answer:** The rounds are sequential, because each tree needs the errors of the earlier ones. The work inside one round, such as the split search across features, can run in parallel.

### 4. Why bagging reduces overfitting

**One breath:** A deep tree has low bias and high variance, so it changes a lot when the training data changes. Bagging trains many such trees on bootstrap samples and averages them or takes a vote. Averaging keeps the bias about the same and lowers the variance, and variance is the part of the error that we call overfitting.

**Math:** Assume $B$ models with variance $\sigma^2$ and pairwise correlation $\rho$. The variance of their average is:

$$
\mathrm{Var}\!\left[\frac{1}{B}\sum_{b=1}^{B} f_b(x)\right] = \rho\,\sigma^2 + \frac{1-\rho}{B}\,\sigma^2
$$

With $\rho = 0.3$ and $B = 50$, the variance is $0.3\sigma^2 + 0.014\sigma^2 = 0.314\,\sigma^2$. A thousand trees would still leave about $0.3\,\sigma^2$.

**Intuition:** One noisy point changes only some of the trees strongly, and the other trees outvote them.

**Follow-up:** What limits the reduction?

**Answer:** The correlation $\rho$ sets the floor $\rho\sigma^2$. A random forest lowers $\rho$ by offering each split only a random subset of the features.

**Follow-up:** How much of the data does one bootstrap sample contain?

**Answer:** It contains about 63.2% of the distinct examples when $n$ is large:

$$
1 - \left(1 - \frac{1}{n}\right)^n \;\to\; 1 - e^{-1} \approx 0.632
$$

The other 36.8% are out of bag, and they give a validation estimate without a separate split.

**Follow-up:** Does bagging help linear regression?

**Answer:** It helps very little in most cases. Linear regression is a stable model with low variance, and an average of linear models is still linear. Bagging helps unstable models such as deep trees the most.

**Follow-up:** Does adding more trees to a random forest cause overfitting?

**Answer:** No, more trees move the average closer to its limit, and the test error levels off. Trees that are too deep for noisy data can still overfit. Boosting is different, because too many rounds can overfit.

### 5. Diagnosing overfitting

**One breath:** High training accuracy with low test accuracy means that the model overfits. It learned details of the training set that do not generalize. I would add data or regularization, or use a simpler model. I would also check for a data split problem.

**Math:** The gap is the signal:

$$
\text{gap} = \text{Acc}_{\text{train}} - \text{Acc}_{\text{test}}
$$

For squared error, the expected test error splits into three parts, and overfitting is the case where variance dominates:

$$
\mathbb{E}\big[(y-\hat f(x))^2\big] = \text{Bias}[\hat f(x)]^2 + \mathrm{Var}[\hat f(x)] + \sigma_{\text{noise}}^2
$$

| Train accuracy | Test accuracy | Diagnosis | First step |
|---|---|---|---|
| 0.99 | 0.71 | overfitting, high variance | more data, regularization, simpler model, early stopping |
| 0.68 | 0.67 | likely underfitting, high bias | richer model, better features, less regularization |
| 0.92 | 0.91 | good fit | keep it, and check the metric |
| 0.85 | 0.95 | suspicious | check the split, leakage, or dropout during the train measurement |

**Intuition:** A student who memorizes the practice answers scores well on the practice test and poorly on a new one.

**Common trap:** A larger model, more epochs or a smaller penalty are the wrong fixes here. They usually widen the gap.

**Follow-up:** What else can cause the same pattern?

**Answer:** A distribution shift between training and test data can cause it, and so can leakage that exists only in the training features. I would score a held-out part of the training distribution. If that score is also low, the model overfits. If it is high, the test set differs.

**Follow-up:** How do learning curves tell the two cases apart?

**Answer:** With overfitting, the validation error stays far above the training error, and more data narrows the gap. With underfitting, both errors are high and close together, so more data helps little.

## Part C: Losses and regularization

### 6. Classification losses

**One breath:** Cross-entropy is the standard loss for classification. It takes a binary form with a sigmoid and a categorical form with a softmax. Hinge loss belongs to SVMs, exponential loss belongs to AdaBoost, and focal loss is cross-entropy adjusted for class imbalance. MSE and MAE are regression losses.

**Math:** With label $y \in \{0,1\}$ and predicted probability $p$, binary cross-entropy is:

$$
L = -\big[y\log p + (1-y)\log(1-p)\big]
$$

With $K$ classes and one-hot labels, categorical cross-entropy keeps only the true class $c$:

$$
L = -\sum_{k=1}^{K} y_k \log p_k = -\log p_c
$$

The margin losses use $y \in \{-1,+1\}$ and a raw score $s$:

$$
L_{\text{hinge}} = \max(0,\,1-ys), \qquad L_{\text{exp}} = e^{-ys}, \qquad L_{\text{logistic}} = \log(1+e^{-ys})
$$

Focal loss uses $p_t$, the probability given to the true class:

$$
L_{\text{focal}} = -(1-p_t)^{\gamma}\log p_t
$$

**Worked example:** The true class gets probability 0.9, so the loss is $-\ln 0.9 = 0.105$. At probability 0.5 the loss is 0.693. At probability 0.01 it is 4.605.

**Intuition:** Cross-entropy measures how surprised the model is by the true label. A confident wrong answer costs far more than an unsure one.

**Follow-up:** Why not use MSE with a sigmoid output?

**Answer:** The gradient vanishes when the model is confidently wrong. With $p=\sigma(z)$, the two gradients are:

$$
\frac{\partial L_{\text{CE}}}{\partial z} = p - y, \qquad \frac{\partial}{\partial z}\,\tfrac12(p-y)^2 = (p-y)\,p\,(1-p)
$$

The factor $p(1-p)$ goes to zero near 0 and 1. Cross-entropy cancels it, and it is also convex in $z$. MSE on a probability is still a valid scoring rule, called the Brier score, but it trains more slowly from confident mistakes.

**Follow-up:** Which output goes with multi-label data?

**Answer:** Use one sigmoid per label with binary cross-entropy, because several labels can be true at once. Softmax forces the probabilities to sum to one, so it fits only one correct class per example.

### 7. The penalty that gives exact zeros

**One breath:** L1, also called lasso, sets some coefficients to exactly zero, so it also selects features. L2, also called ridge, shrinks all coefficients toward zero and rarely makes one exactly zero. Elastic net mixes the two.

**Math:** The penalties are:

$$
\text{L1: } \lambda\sum_j |w_j|, \qquad \text{L2: } \frac{\lambda}{2}\sum_j w_j^2
$$

Take one coefficient whose unpenalized solution is $a$, with loss $\tfrac12(w-a)^2$. The minimizers are:

$$
w_{\text{L1}} = \mathrm{sign}(a)\,\max(|a|-\lambda,\,0), \qquad w_{\text{L2}} = \frac{a}{1+\lambda}
$$

**Worked example:** Use $\lambda = 0.5$. For $a = 0.8$, L1 gives 0.300 and L2 gives 0.533. For $a = 0.3$, L1 gives exactly 0 and L2 gives 0.200.

**Intuition:** The L1 pull keeps the same strength $\lambda$ all the way to zero, so a weak coefficient reaches zero and stays there. The L2 pull is $\lambda w$, which fades as $w$ gets small. In pictures, the L1 constraint region has corners on the axes, and the solution often lands on a corner.

**Follow-up:** What happens with two strongly correlated features?

**Answer:** L1 tends to keep one and drop the other, and the choice can change between samples. L2 spreads the weight across both. Elastic net gives sparsity while it keeps correlated groups together more often.

**Follow-up:** What must you do before you apply either penalty?

**Answer:** Put the features on a common scale, because the penalty compares raw coefficient sizes. Leave the intercept out of the penalty.

**Follow-up:** Which priors match these penalties?

**Answer:** L1 matches a Laplace prior and L2 matches a Gaussian prior, when you read the penalized fit as a MAP estimate.

## Part D: Forward pass by hand

### 8. A two-layer sigmoid network

**One breath:** For each layer, I multiply the inputs by the weights, add the bias, and apply the sigmoid. I write each value on paper with at least four decimals, and I round only the last one to three.

**Math:**

$$
z_1 = W_1 x + b_1, \qquad h = \sigma(z_1), \qquad z_2 = w_2^\top h + b_2, \qquad \hat y = \sigma(z_2)
$$

$$
\sigma(z) = \frac{1}{1+e^{-z}}, \qquad \sigma(-z) = 1-\sigma(z)
$$

**Worked example (Example 3):**

| Step | Work | Value |
|---|---|---|
| $z_{1,1}$ | $0.5(1) - 0.25(2) + 0.1$ | 0.1000 |
| $z_{1,2}$ | $-1.0(1) + 0.75(2) + 0.2$ | 0.7000 |
| $h_1$ | $\sigma(0.1)$ | 0.5250 |
| $h_2$ | $\sigma(0.7)$ | 0.6682 |
| $z_2$ | $1.2(0.5250) - 0.8(0.6682) + 0.3$ | 0.3954 |
| $\hat y$ | $\sigma(0.3954)$ | 0.5976, which rounds to **0.598** |

**Worked example (Example 4):**

| Step | Work | Value |
|---|---|---|
| $z_{1,1}$ | $0.2(1) + 0.4(0) - 0.5(-1) - 0.4$ | 0.3000 |
| $z_{1,2}$ | $-0.3(1) + 0.1(0) + 0.2(-1) + 0.2$ | -0.3000 |
| $h_1$ | $\sigma(0.3)$ | 0.5744 |
| $h_2$ | $1 - 0.5744$ | 0.4256 |
| $z_2$ | $-0.3(0.5744) + 0.6(0.4256) + 0.1$ | 0.1830 |
| $\hat y$ | $\sigma(0.1830)$ | 0.5456, which rounds to **0.546** |

**Sigmoid values to know:**

| $z$ | 0 | 0.1 | 0.2 | 0.3 | 0.5 | 0.7 | 1 | 1.5 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| $\sigma(z)$ | 0.5000 | 0.5250 | 0.5498 | 0.5744 | 0.6225 | 0.6682 | 0.7311 | 0.8176 | 0.8808 | 0.9526 | 0.9820 |

**Intuition:** Each unit takes a weighted vote and turns it into a number between 0 and 1. The output unit then votes on those numbers.

**Sanity checks:** Every sigmoid value lies between 0 and 1. A negative $z$ gives a value below 0.5. Near zero, $\sigma(z) \approx 0.5 + z/4$, so $\sigma(0.1) \approx 0.525$.

**Common traps:** People forget the bias, apply the sigmoid twice, read $W_1$ by columns, or skip the hidden activation. Match the shapes first. A matrix with one row per hidden unit multiplies $x$ from the left.

**Follow-up:** How much precision do the hidden values need?

**Answer:** Four decimals are safe for a network this small with weights near 1. In Example 3, hidden values with two decimals give 0.596, which is wrong in the third decimal. The slope of the sigmoid is at most $1/4$, so an error in the hidden values passes to the output as:

$$
|\Delta \hat y| \le \tfrac14 \sum_j |w_{2,j}|\,|\Delta h_j|
$$

Rounding to four decimals gives $|\Delta h_j| \le 0.00005$, so the output error in Example 3 is at most $0.25 \times 2.0 \times 0.00005 = 0.000025$. Large weights need more decimals, and so does a value that sits close to a rounding boundary.

**Follow-up:** What changes if the hidden layer uses ReLU?

**Answer:** The hidden values become $\max(0, z)$. In Example 3 they are 0.1 and 0.7. Then $z_2 = 0.12 - 0.56 + 0.3 = -0.14$ and $\hat y = 0.465$.

**Follow-up:** Why does the hidden layer need a nonlinearity?

**Answer:** Without one, $w_2^\top(W_1x+b_1)+b_2$ is still a linear function of $x$. The network would then equal logistic regression.

## Part E: Tree split review

### 9. Gini impurity and information gain

**One breath:** Both numbers measure how mixed the classes are in a node. Gini impurity is the chance of mislabeling a random item when you label it by the class proportions. Information gain is the drop in entropy after a split. The tree picks the split with the largest weighted decrease.

**Math:**

$$
G = 1 - \sum_k p_k^2, \qquad H = -\sum_k p_k \log_2 p_k
$$

$$
\text{Gain} = I(\text{parent}) - \frac{n_L}{n}\,I(\text{left}) - \frac{n_R}{n}\,I(\text{right})
$$

Here $I$ is either $G$ or $H$.

**Worked example (Example 5):**

| Node | Counts | Gini | Entropy (bits) |
|---|---|---|---|
| Parent | 6 and 4 | 0.480 | 0.971 |
| Left | 5 and 1 | 0.278 | 0.650 |
| Right | 1 and 3 | 0.375 | 0.811 |

The Gini decrease is $0.480 - 0.6(0.278) - 0.4(0.375) = 0.163$. The information gain is $0.971 - 0.6(0.650) - 0.4(0.811) = 0.256$ bits.

**Intuition:** A pure node has impurity 0. For two classes, an even mix gives the largest values, which are 0.5 for Gini and 1 bit for entropy.

**Follow-up:** Does the choice between Gini and entropy matter?

**Answer:** They usually choose similar splits. Gini avoids the logarithm, so it is slightly faster to compute.

**Follow-up:** What is the weakness of information gain?

**Answer:** It favors features with many distinct values, such as an ID column, because they create many small pure groups. The gain ratio divides by the entropy of the split itself to reduce this effect.

## Part F: Likely next concept

### 10. Bagging against boosting

**One breath:** Bagging trains strong, deep trees in parallel and averages them to lower variance. Boosting trains weak, shallow trees in sequence, and each one corrects the remaining error, so it mainly lowers bias.

**Math:** Boosting builds an additive model with learning rate $\eta$, where tree $h_m$ is fitted to the negative gradient of the loss:

$$
F_m(x) = F_{m-1}(x) + \eta\,h_m(x), \qquad h_m(x_i) \approx -\left.\frac{\partial L(y_i, F)}{\partial F}\right|_{F=F_{m-1}(x_i)}
$$

**Intuition:** Bagging asks many independent experts and takes a vote. Boosting gives each new expert only the cases that the team still gets wrong.

**Follow-up:** Which one is more sensitive to label noise?

**Answer:** Boosting is more sensitive, because it keeps working on examples that stay wrong, and mislabeled examples stay wrong. AdaBoost suffers most, because exponential loss gives them very large weights. A small learning rate, subsampling and early stopping help.

## Rapid fire

1. **Which metric equals TPR?** Recall, which is also called sensitivity.
2. **What is specificity?** It is $TN/(TN+FP)$, which equals $1-\text{FPR}$.
3. **TP is 45, FP is 15 and FN is 5. What are precision and recall?** Precision is 0.75 and recall is 0.90.
4. **FP is 12 and TN is 228. What is the FPR?** It is $12/240 = 0.05$.
5. **Which error matters most when a missed positive is costly?** The false negative matters most, so you favor recall.
6. **What does a model that predicts everything positive score?** It has recall 1 and FPR 1, and its precision equals the positive rate.
7. **Which ensemble trains in parallel?** Bagging does, and so does a random forest.
8. **Which part of the error does bagging mainly reduce?** It mainly reduces variance.
9. **What does a random forest add to bagging?** It adds a random subset of features at each split.
10. **How does a bagged classifier combine predictions?** It takes a majority vote or averages the class probabilities.
11. **What is the main drawback of an ensemble compared with one tree?** It is harder to interpret and costs more to train and run.
12. **Train accuracy is 0.98 and test accuracy is 0.70. What is wrong?** The model overfits.
13. **Train and test accuracy are both 0.60 on an easy task. What is wrong?** The model underfits.
14. **Which four steps reduce overfitting?** More data, regularization, early stopping and a simpler model all help.
15. **Which penalty produces exact zeros?** L1 does.
16. **What happens to the weights as the L2 strength grows without limit?** They approach zero but do not reach it at any finite strength.
17. **Does a larger $\lambda$ raise bias or variance?** It raises bias and lowers variance.
18. **Which loss does an SVM use?** It uses hinge loss.
19. **What is the cross-entropy loss when the true class has probability 1?** It is 0.
20. **What does a random binary classifier with $p=0.5$ score on cross-entropy?** It scores $\ln 2 = 0.693$.
21. **What is $\sigma(0)$?** It is 0.5.
22. **What is $\sigma(-2)$ if $\sigma(2)=0.8808$?** It is 0.1192.
23. **What is the derivative of the sigmoid?** It is $\sigma(z)(1-\sigma(z))$, and its largest value is 0.25.
24. **What is the Gini impurity of a node with 5 positives and 5 negatives?** It is 0.5.
25. **What is the entropy of a pure node?** It is 0.
26. **What share of distinct rows appears in a large bootstrap sample?** About 63.2% appear.

## Exam checklist

1. Put paper and a pen on the desk before you start, and add a basic calculator if the rules on the screen allow it.
2. Label TP, FP, FN and TN on every matrix before you divide.
3. Underline "at least", "more than" and "select all" in the question.
4. Write each $z$ and each $\sigma(z)$ on its own line with four decimals.
5. Round once, at the end, to three decimals.
6. Leave the block after about 15 minutes, because the coding tasks still need most of the time. Check the NumPy rule of each coding task first.
