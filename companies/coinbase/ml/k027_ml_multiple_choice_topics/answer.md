# k027 answer bank: ML multiple-choice basics

**How to use this file:** Answer Q1 to Q6 in `question.md` on paper first, then check the key below. After that, say each one-breath answer aloud and write its formula from memory.

**Time plan:** Spend about one minute on each question. Remove the options that use "always" or "never" without a reason, then compute or compare the rest.

## Practice key

| Question | Answer | Reason |
|---|---|---|
| Q1 | B | A higher threshold flags a subset of the same items, so TP cannot grow. The FPR cannot rise either. Precision and accuracy can move both ways, and precision has no value once nothing is flagged. |
| Q2 | A | Precision is $80/200 = 0.40$, and recall is $80/100 = 0.80$. Option C puts accuracy in the place of precision. |
| Q3 | A and C | Option B describes bagging. Option D is false, because weak members can pull a strong one down. |
| Q4 | A | LDA gives at most $\min(C-1, d) = \min(9, 50) = 9$ directions. |
| Q5 | B | PCA ignores labels, so it would keep the useless feature. LDA looks for separation between class means. |
| Q6 | C | The large gap means high variance. Averaging trees lowers variance. The other three options usually make it worse. |

## Part A: Precision and recall

### 1. Precision, recall and the confusion matrix

**One breath:** Precision is the share of flagged items that are truly positive. Recall is the share of actual positives that the model flagged. F1 is their harmonic mean, so it is high only when both are high.

**Math:**

$$
P = \frac{TP}{TP+FP}, \qquad R = \text{TPR} = \frac{TP}{TP+FN}, \qquad F_1 = \frac{2PR}{P+R} = \frac{2\,TP}{2\,TP+FP+FN}
$$

$$
\text{FPR} = \frac{FP}{FP+TN}, \qquad \text{Accuracy} = \frac{TP+TN}{TP+FP+FN+TN}
$$

**Worked example:** Example 1 has TP 80, FN 20, FP 120 and TN 9,780. Precision is $80/200 = 0.400$ and recall is $80/100 = 0.800$. F1 is $160/300 = 0.533$, and FPR is $120/9900 = 0.012$. Accuracy is $9860/10000 = 0.986$. A model that never flags anything scores $0.990$, so accuracy ranks the useless model higher.

**Intuition:** Precision looks down the predicted positive column. Recall looks along the actual positive row.

**Common trap:** Some tables put predictions in the rows. A transposed table swaps FP with FN, so it swaps precision with recall. Label the four cells before you compute.

**Next follow-up:** Which of the two matters more?

**Answer:** The cost of each error decides. If a flag blocks a customer's payment without review, false positives are costly, so I set a precision floor. If a flag only adds one more check, misses cost more, so I favor recall. $F_\beta$ states this choice in one number, and $\beta > 1$ favors recall:

$$
F_\beta = \frac{(1+\beta^2)\,P R}{\beta^2 P + R}
$$

For Example 1, $F_2 = 5(0.4)(0.8)/(4(0.4)+0.8) = 0.667$.

### 2. Moving the threshold

**One breath:** When I raise the threshold, the model flags fewer items. Recall and FPR can only fall or stay the same. Precision often rises, but it can fall, because the items that drop out may be true positives.

**Math:** For thresholds $t_1 < t_2$, the flagged sets are nested, so:

$$
TP(t_2) \le TP(t_1), \qquad FP(t_2) \le FP(t_1) \;\Longrightarrow\; R(t_2) \le R(t_1), \quad \text{FPR}(t_2) \le \text{FPR}(t_1)
$$

The denominator of recall is the number of actual positives, which the threshold does not change. The denominator of precision is the number of flagged items, which does change.

**Worked example:** In Example 2, threshold 0.50 flags four items with three true positives, so precision is 0.750. Threshold 0.75 flags two items with one true positive, so precision falls to 0.500. Threshold 0.85 flags one true positive, and precision is 1.000. Threshold 0.95 flags nothing, so precision is $0/0$ and undefined, while recall is 0.

**Intuition:** Recall moves in one direction. Precision moves up and down in small steps, which is why a precision-recall curve looks jagged.

**Next follow-up:** How do you choose the threshold?

**Answer:** I choose it on validation data and never on the test set. With calibrated probabilities and error costs $C_{FP}$ and $C_{FN}$, I flag an item when:

$$
\hat p > \frac{C_{FP}}{C_{FP}+C_{FN}}
$$

If a miss costs 9 times as much as a false alarm, the threshold is 0.1.

### 3. ROC AUC, PR-AUC and class imbalance

**One breath:** ROC AUC is the probability that a random positive scores above a random negative. It can look excellent when positives are rare, because FPR divides by a huge number of negatives. The precision-recall curve shows how many of my flags are wrong, so I prefer it for rare positives.

**Math:** With positive rate $\pi$:

$$
\text{AUC} = P(s^+ > s^-) + \tfrac12 P(s^+ = s^-), \qquad P = \frac{\pi\,\text{TPR}}{\pi\,\text{TPR} + (1-\pi)\,\text{FPR}}
$$

**Worked example:** In Example 2, seven of the nine positive and negative pairs are in the right order, so AUC is $7/9 = 0.778$. For the fraud model, keep TPR 0.80 and FPR $0.0121$, and lower the positive rate from 1% to 0.1%. Precision falls from 0.400 to about 0.062, while the ROC point does not move.

**Intuition:** ROC compares each class with itself. Precision mixes the two classes, so it feels the class balance.

**Next follow-up:** What is the random baseline of each area?

**Answer:** ROC AUC is 0.5 for random scores. PR-AUC is about $\pi$, so a PR-AUC of 0.30 is strong when $\pi = 0.01$ and poor when $\pi = 0.5$.

## Part B: Ensemble methods

### 4. The four ensemble types

**One breath:** An ensemble combines several models, and it usually predicts more steadily than one of them. Bagging trains models independently and averages them. Boosting trains them in sequence, and each one corrects the earlier ones. Stacking trains a second model on the predictions of the base models. The price is more compute and a model that is harder to read.

| Method | Training | Main effect | Main cost |
|---|---|---|---|
| Bagging | in parallel, on bootstrap samples | lowers variance | many full models |
| Random forest | bagging plus random features at each split | lowers variance further | less readable than one tree |
| Boosting | in sequence, on the remaining error | mainly lowers bias | sequential, and it can overfit |
| Stacking | base models, then a meta-model | combines different strengths | needs out-of-fold predictions |

**Math:** For an equal-weight average $\bar f$ of $B$ models under squared error:

$$
(\bar f - y)^2 = \frac{1}{B}\sum_{b=1}^{B}(f_b - y)^2 - \frac{1}{B}\sum_{b=1}^{B}(f_b - \bar f)^2
$$

The average is therefore never worse than the average member. It can still be worse than the best member.

For a majority vote of $B$ independent classifiers with accuracy $p$ and odd $B$:

$$
P(\text{correct}) = \sum_{k=(B+1)/2}^{B}\binom{B}{k}p^k(1-p)^{B-k}
$$

**Worked example:** With $p = 0.7$ and $B = 3$, the vote is right with probability $0.343 + 3(0.49)(0.3) = 0.784$. With $B = 5$ it is 0.837.

**Intuition:** Models that make different mistakes cancel part of each other's error. Copies of one model add cost and no accuracy.

**Next follow-up:** What happens to the vote when $p$ is below 0.5?

**Answer:** The vote becomes worse than one model, because the majority is then more often wrong. Real models are also correlated, so the gain is smaller than the independent formula says.

### 5. Bagging and random forests

**One breath:** A deep tree has low bias and high variance. Bagging trains many deep trees on bootstrap samples and averages them, which keeps the bias about the same and lowers the variance. A random forest also samples features at each split, so the trees are less alike and the average gains more.

**Math:** For $B$ models with variance $\sigma^2$ and pairwise correlation $\rho$:

$$
\mathrm{Var}\Big[\frac1B\sum_{b=1}^{B} f_b(x)\Big] = \rho\,\sigma^2 + \frac{1-\rho}{B}\,\sigma^2
$$

One bootstrap sample holds about 63.2% of the distinct rows:

$$
1-\Big(1-\frac1n\Big)^n \to 1-e^{-1} \approx 0.632
$$

**Worked example:** In Example 3, $\rho = 0.4$, $B = 20$ and $\sigma^2 = 1$, so the variance is $0.4 + 0.6/20 = 0.43$. More models can never bring it below 0.4.

**Intuition:** One noisy row changes only some of the trees strongly, and the other trees outvote them.

**Next follow-up:** Does adding more trees to a random forest cause overfitting?

**Answer:** No. More trees move the average toward its limit, and the test error levels off. Trees that are too deep for noisy data can still overfit as a group. The rows left out of each bootstrap sample give an out-of-bag estimate of the test error.

### 6. Boosting

**One breath:** Boosting adds weak models one at a time, and each new model fits the error that remains. It mainly lowers bias. It can overfit with too many rounds, so I use a small learning rate, shallow trees and early stopping.

**Math:** Gradient boosting with learning rate $\eta$ fits tree $h_m$ to the negative gradient of the loss:

$$
F_m(x) = F_{m-1}(x) + \eta\,h_m(x), \qquad h_m(x_i) \approx -\left.\frac{\partial L(y_i, F)}{\partial F}\right|_{F=F_{m-1}(x_i)}
$$

For squared loss $\tfrac12(y-F)^2$, that negative gradient is the residual $y_i - F_{m-1}(x_i)$. AdaBoost instead raises the weights of the rows that the current model gets wrong.

**Intuition:** Bagging asks many independent experts and takes a vote. Boosting asks each new expert to fix what the group still gets wrong.

**Next follow-up:** Which method suffers more from wrong labels?

**Answer:** Boosting does, because mislabeled rows keep a large error and get more attention in every round. AdaBoost is the most sensitive, because its exponential loss gives those rows very large weights.

## Part C: PCA compared with LDA

### 7. PCA

**One breath:** Principal component analysis is unsupervised. It finds orthogonal directions that keep the most variance of the centered data. It is the best linear compression under squared reconstruction error, and it never sees the labels.

**Math:** For centered data $X \in \mathbb{R}^{n\times d}$ with covariance $S = \frac1n X^\top X$:

$$
w_1 = \arg\max_{\|w\|=1} w^\top S w, \qquad S w_j = \lambda_j w_j, \qquad \text{explained ratio}_j = \frac{\lambda_j}{\sum_i \lambda_i}
$$

The singular value decomposition $X = U\Sigma V^\top$ gives the same directions as the columns of $V$, with $\lambda_j = \sigma_j^2/n$. PCA gives at most $\min(n-1, d)$ components with nonzero variance.

**Worked example:** The covariance in Example 5 is $\mathrm{diag}(8, 4.5)$. The first component is the horizontal axis, and it explains $8/12.5 = 0.64$ of the variance.

**Intuition:** PCA is a shadow of the data taken from its widest side.

**Next follow-up:** Must you scale the features first?

**Answer:** I always center the data. I also standardize when the features use different units, because a feature measured in large numbers would otherwise control the first component. PCA on standardized data uses the correlation matrix.

### 8. LDA

**One breath:** Linear discriminant analysis is supervised. It finds directions that push the class means apart while each class stays compact. It is also a classifier that assumes Gaussian classes with one shared covariance. It gives at most $C-1$ directions for $C$ classes.

**Math:** With class means $\mu_c$, class sizes $n_c$ and overall mean $\mu$:

$$
S_W = \sum_c\sum_{i\in c}(x_i-\mu_c)(x_i-\mu_c)^\top, \qquad S_B = \sum_c n_c(\mu_c-\mu)(\mu_c-\mu)^\top
$$

$$
J(w) = \frac{w^\top S_B w}{w^\top S_W w}, \qquad S_B w = \lambda S_W w
$$

For two classes the solution is $w \propto S_W^{-1}(\mu_1-\mu_2)$. As a classifier with prior $\pi_c$ and shared covariance $\Sigma$, LDA picks the class with the largest score:

$$
\delta_c(x) = x^\top\Sigma^{-1}\mu_c - \tfrac12\mu_c^\top\Sigma^{-1}\mu_c + \log\pi_c
$$

**Worked example:** In Example 5, $S_W = \mathrm{diag}(64, 4)$ and $\mu_A - \mu_B = (0, 4)$. So $w \propto (0, 1)$, which is the vertical axis. All class A points have positive height and all class B points have negative height.

**Intuition:** LDA chooses the camera angle from which the groups look most separate.

**Next follow-up:** Why are there at most $C-1$ directions?

**Answer:** $S_B$ is built from $C$ vectors $\mu_c-\mu$, and their weighted sum is zero. At most $C-1$ of them are independent, so $S_B$ has rank at most $C-1$. The limit is $\min(C-1, d)$ when there are few features.

**Second follow-up:** What happens when there are more features than samples?

**Answer:** $S_W$ becomes singular and has no inverse. I use shrinkage, $\hat\Sigma = (1-\alpha)\Sigma + \alpha\,\frac{\mathrm{tr}(\Sigma)}{d} I$, or I run PCA first.

**Third follow-up:** What changes if each class has its own covariance?

**Answer:** The quadratic terms no longer cancel, so the boundary becomes quadratic. That model is QDA. It has less bias and more variance, because it estimates one covariance for each class.

### 9. Choosing between PCA and LDA

**One breath:** PCA keeps variance and ignores labels. LDA keeps class separation and needs labels. I use PCA for compression, noise removal and plots without labels. I use LDA when the goal is classification and the classes differ mainly in their means.

| Point | PCA | LDA |
|---|---|---|
| Uses labels | No | Yes |
| Objective | Most total variance | Most between-class scatter for each unit of within-class scatter |
| Most components | $\min(n-1, d)$ | $\min(C-1, d)$ |
| Directions | Orthogonal | Orthogonal under $S_W$, and usually not in the ordinary sense |
| Main assumption | High variance means useful signal | Classes share one covariance and are roughly Gaussian |
| Feature scaling | Changes the result | Does not change the predictions without shrinkage |
| Main risk | It drops a low-variance feature that separates the classes | It overfits with few samples in many dimensions |

**Math:** The total scatter links the two methods:

$$
S_T = S_W + S_B
$$

PCA maximizes $w^\top S_T w$ for unit $w$, so it cannot tell the two parts apart. In Example 5, $S_T = \mathrm{diag}(64, 36)$, $S_W = \mathrm{diag}(64, 4)$ and $S_B = \mathrm{diag}(0, 32)$. PCA picks the 64, which is all within-class spread. LDA picks the axis with ratio $32/4 = 8$ over the axis with ratio 0.

**Intuition:** PCA asks where the data spreads. LDA asks where the groups split.

**Next follow-up:** Can PCA beat LDA for classification?

**Answer:** Yes. PCA can win with few samples in each class, because the LDA scatter estimates are then noisy. LDA also fails when the classes share a mean and differ only in spread, because $S_B$ is then zero. I compare both with cross-validation.

**Second follow-up:** How do these methods cause leakage?

**Answer:** Leakage happens when the projection is fitted on all rows before the split. LDA is the worse case, because it also sees the test labels. I fit the projection inside each training fold and only apply it to the held-out fold.

## Part D: Bias and variance

### 10. The decomposition

**One breath:** Imagine training the same model on many samples of the data. Bias is how far the average prediction is from the truth. Variance is how much the predictions change between samples. A model that is too simple has high bias, and a model that is too flexible has high variance.

**Math:** Let $y = f(x)+\varepsilon$, where $\varepsilon$ has mean zero and variance $\sigma^2$, and let $\bar f(x) = \mathbb{E}[\hat f(x)]$:

$$
\mathbb{E}\big[(y-\hat f(x))^2\big] = \underbrace{(f(x)-\bar f(x))^2}_{\text{bias}^2} + \underbrace{\mathbb{E}\big[(\hat f(x)-\bar f(x))^2\big]}_{\text{variance}} + \underbrace{\sigma^2}_{\text{noise}}
$$

The cross terms vanish, because the test noise has mean zero and is independent of the training data, and because $\mathbb{E}[\hat f - \bar f] = 0$.

**Worked example:** In Example 6, model S predicts 8 on average, so its squared bias is 4. Its variance is $2/3$, and its total error is $4 + 0.667 + 1 = 5.667$. Model D has no bias, but its variance is $32/3$, so its total error is 11.667. The biased model wins here.

| Change | Bias | Variance |
|---|---|---|
| Larger model or deeper tree | Down | Up |
| Stronger L1 or L2 penalty | Up | Down |
| More training data of the same kind | About the same | Down |
| Larger $k$ in k-nearest neighbors | Up | Down |
| Bagging | About the same | Down |
| More boosting rounds | Down | It can go up |

**Intuition:** Think of darts. Bias is the distance from the bullseye to the center of the cluster, and variance is the spread of the cluster.

**Next follow-up:** Does the U-shaped test curve always hold?

**Answer:** It does not. Very large models can show double descent, where the test error peaks near the point of a perfect training fit and then falls again. The decomposition still holds. Variance simply does not have to grow with the parameter count.

### 11. Diagnosis from scores

**One breath:** I compare the training error with the target and with the validation error. A high training error means high bias. A low training error with a large gap means high variance.

**Math:**

$$
\text{avoidable bias} \approx E_{\text{train}} - E_{\text{target}}, \qquad \text{variance signal} \approx E_{\text{val}} - E_{\text{train}}
$$

| Train error | Validation error | Target error | Diagnosis | First step |
|---|---|---|---|---|
| 0.02 | 0.19 | 0.01 | high variance | more data, regularization, bagging or a simpler model |
| 0.18 | 0.19 | 0.01 | high bias | richer model, better features or less regularization |
| 0.18 | 0.30 | 0.01 | both | reduce the bias first, then the gap |
| 0.18 | 0.19 | 0.17 | close to the limit | look for better data or labels |

**Intuition:** A student who memorizes the practice answers does well on the practice test and poorly on a new one. A student who did not study does poorly on both.

**Common trap:** "Collect more data" is the wrong option for high bias. Both errors are already close together, so more rows change little.

**Next follow-up:** What do learning curves show in each case?

**Answer:** With high variance, the validation error stays well above the training error, and the gap narrows as rows are added. With high bias, the two curves meet early at a high error.

**Second follow-up:** What else can cause a large gap?

**Answer:** A shift between the training and test data can cause it, and so can leakage in the training features. I would score a held-out part of the training distribution to tell these cases apart.

## Rapid fire

1. **TP is 45, FP is 15 and FN is 5. What are precision and recall?** Precision is 0.75 and recall is 0.90.
2. **Which metric is the same as sensitivity and TPR?** It is recall.
3. **What is specificity?** It is $TN/(TN+FP)$, which equals $1-\text{FPR}$.
4. **Is FPR equal to $1-\text{precision}$?** It is not. That quantity is the false discovery rate.
5. **What does a model that flags everything score?** Its recall is 1, its FPR is 1, and its precision equals the positive rate.
6. **Precision is 0.5 and recall is 1.0. What is F1?** It is 0.667.
7. **Which metric leaves out true negatives?** Precision, recall and F1 all leave them out.
8. **In single-label multi-class problems, what does micro F1 equal?** It equals accuracy when all classes are counted.
9. **Which ensemble trains in parallel?** Bagging does, and so does a random forest.
10. **What does a random forest add to bagging?** It adds a random subset of features at each split.
11. **Which base learner suits bagging?** A deep, unstable model suits it, because bagging removes variance.
12. **Which base learner suits boosting?** A shallow tree with high bias and low variance suits it.
13. **Why does stacking need out-of-fold predictions?** Without them, the meta-model learns from predictions on rows that the base models have already seen.
14. **Does bagging help linear regression much?** It does not in most cases, because linear regression is already stable.
15. **Is PCA supervised?** It is not. LDA is supervised.
16. **How many LDA directions exist for two classes?** There is one.
17. **Are PCA scores correlated on the training data?** They are not. The components are uncorrelated, but they need not be independent.
18. **What is another meaning of LDA?** Latent Dirichlet allocation is a topic model for text, and it is unsupervised.
19. **How does LDA differ from logistic regression?** Both have linear boundaries. LDA models how the features are distributed in each class, and logistic regression models the class probability directly.
20. **Does PCA select features?** It does not. Each component mixes all the original features.
21. **Can PCA fix overfitting?** It can help by lowering the input dimension, but regularization is the more direct tool.
22. **Does a larger L2 penalty raise bias or variance?** It raises bias and lowers variance.
23. **Is $k = 1$ in k-nearest neighbors high bias or high variance?** It is high variance.
24. **Can any model remove the noise term?** It cannot with the same features. Better features or cleaner labels can lower it.
25. **Train error is 0.25 and validation error is 0.26 on an easy task. What is wrong?** The model underfits.

## Exam checklist

1. Label TP, FP, FN and TN before you divide.
2. Look for "must", "always", "at most" and "select all" in the question.
3. For an ensemble option, ask whether the models train independently or in sequence.
4. For a PCA or LDA option, ask first whether labels are used.
5. For a bias or variance option, compare the training error with the target before you look at the gap.
6. Save the remaining time for the coding tasks, which this bank covers in k010, k011, k016 and k026.
