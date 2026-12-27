# a170 answer bank: Classical ML breadth

Give the one-breath answer first, then stop. Offer the math or the intuition when the interviewer asks. All worked numbers below are practice values that I computed for this entry.

**Order of attack:** Say the definition, then one line of intuition, then one limitation. That takes about 20 to 30 seconds per question.

## 1. Linear regression assumptions

**One breath:** Linear regression models the mean of $y$ as a linear function of the parameters. The classical assumptions are linearity, independent errors, constant error variance and Gaussian errors, and the features must not be perfectly collinear.

**Math:**

$$
y = X\beta + \varepsilon,\qquad \varepsilon \sim \mathcal{N}(0,\sigma^2 I)
$$

$$
\hat\beta = (X^\top X)^{-1}X^\top y,\qquad \mathrm{Var}(\hat\beta\mid X) = \sigma^2 (X^\top X)^{-1}
$$

**What each assumption provides:**

| Assumption | What fails without it | Check | Common fix |
|---|---|---|---|
| Linear mean, with $E[\varepsilon\mid X]=0$ | Coefficients are biased | Curve in the residual plot | Transform, add splines or interactions |
| Independent errors | Standard errors are wrong | Residuals against time or space | Clustered errors, or a time series or spatial model |
| Constant variance | Standard errors are wrong and OLS is less efficient | Funnel in the residual plot | Robust errors or weighted least squares |
| Gaussian errors | Small-sample tests and intervals are not exact | Q-Q plot | Large sample, bootstrap or robust loss |
| No perfect collinearity | $\hat\beta$ is not unique | Variance inflation factor | Drop features or use ridge |

**Intuition:** The first assumption makes the line the right shape. The others tell you how far to trust the line.

**Next follow-up:** Do you need Gaussian errors to use least squares?

**Answer:** No. The Gauss-Markov theorem says that OLS is the best linear unbiased estimator when the errors have zero mean, equal variance and no correlation. The Gaussian assumption gives the likelihood view and exact small-sample inference. The features themselves never need to be Gaussian.

**Diagnostic story (hypothetical):** The residuals of a price model curve upward at both ends, so the straight line misses a quadratic pattern. I would add a squared term or a log transform, and then confirm that the residual plot is flat and that held-out error fell.

## 2. Why squared loss

**One breath:** If the errors are independent Gaussian with constant variance, maximizing the likelihood is the same as minimizing the sum of squared residuals.

**Math:** Write one density, take the log, sum over examples, and drop the constants.

$$
p(y_i\mid x_i) = \frac{1}{\sqrt{2\pi\sigma^2}}\exp\left(-\frac{(y_i-w^\top x_i)^2}{2\sigma^2}\right)
$$

$$
\log L(w) = -\frac{n}{2}\log(2\pi\sigma^2) - \frac{1}{2\sigma^2}\sum_{i=1}^n (y_i-w^\top x_i)^2
$$

$$
\arg\max_w \log L(w) = \arg\min_w \sum_{i=1}^n (y_i-w^\top x_i)^2
$$

**Intuition:** A Gaussian says that large misses are very rare, so the loss charges a lot for them. Squared loss also targets the conditional mean, is smooth and convex, and has a closed-form solution.

**Next follow-up:** When would you use a different loss?

**Answer:** I would use absolute loss when the data has heavy tails, because it matches Laplace noise and targets the conditional median. Huber loss is quadratic near zero and linear in the tails, so it is a good compromise. A Gaussian prior on $w$ adds an L2 penalty (ridge), and a Laplace prior adds an L1 penalty (lasso).

## 3. Logistic regression

**One breath:** Logistic regression is a linear classifier that models the log-odds of the positive class as a linear function, and the sigmoid turns that score into a probability.

**Math:**

$$
\log\frac{p}{1-p} = w^\top x + b,\qquad p = \sigma(w^\top x+b) = \frac{1}{1+e^{-(w^\top x+b)}}
$$

**Intuition:** Raising feature $x_j$ by one unit multiplies the odds by $e^{w_j}$ when the other features stay fixed. The decision boundary is a hyperplane.

**Next follow-up:** What happens when the classes are perfectly separable?

**Answer:** The likelihood keeps rising as the weights grow, so no finite maximum exists. An L2 penalty gives a finite and unique solution.

## 4. Log loss, and why the log

**One breath:** Binary labels follow a Bernoulli distribution, and the negative log of that likelihood is log loss. The log turns a product into a sum without moving the maximum, and it gives a convex loss that rewards honest probabilities.

**Math:**

$$
L(w) = \prod_{i=1}^n p_i^{y_i}(1-p_i)^{1-y_i}
$$

$$
-\log L(w) = -\sum_{i=1}^n \left[y_i\log p_i + (1-y_i)\log(1-p_i)\right]
$$

The chain rule cancels the sigmoid slope $p_i(1-p_i)$, which leaves a simple gradient and a positive semidefinite Hessian.

$$
\nabla_w = \sum_i (p_i-y_i)x_i,\qquad H = \sum_i p_i(1-p_i)x_i x_i^\top \succeq 0
$$

**Four reasons for the log:**

1. The log is increasing, so the best weights do not change.
2. A product of many probabilities underflows. For example, $0.9^{10000}$ rounds to zero in double precision, while its log is about $-1053.6$.
3. The loss grows without limit as a confident prediction becomes wrong.
4. Log loss is a proper scoring rule, so its expected value is best at the true probability.

**Intuition:** Log loss measures surprise. A model that said 1% for an event that happened pays far more than a model that said 40%.

**Next follow-up:** Why not maximize the sum of raw probabilities of the correct class?

**Answer:** Suppose the true positive rate is $q$. The expected score is $qp+(1-q)(1-p)$, which is linear in $p$. Its best value is $p=1$ whenever $q>0.5$, so it pushes the model to overconfidence. The product of raw probabilities has the same maximizer as log loss, but it is not usable numerically.

**Second follow-up:** Why not squared error on the sigmoid output?

**Answer:** Its gradient has an extra factor $p(1-p)$, which is close to zero for a confident mistake. Learning then stalls, and the objective is no longer convex in $w$.

## 5. Class imbalance

**One breath:** I first pick a metric that fits the cost, such as precision-recall AUC or recall at a fixed precision. Then I tune the threshold, and I add class weights or resampling only if the ranking itself is weak.

**Math:** Weighted log loss multiplies the positive term by $\alpha_1$ and the negative term by $\alpha_0$. Focal loss also reduces the weight of easy examples.

$$
\mathrm{FL}(p_t) = -\alpha_t(1-p_t)^\gamma\log p_t
$$

Here $p_t$ is the predicted probability of the true class, and $\gamma=0$ returns weighted log loss.

| Method | Strength | Weakness |
|---|---|---|
| Class weights | Simple, and it keeps all data | Probabilities shift and need recalibration |
| Undersampling | Training is faster | It discards negatives, and probabilities shift |
| Oversampling | It keeps all data | It repeats rare examples and can overfit |
| Focal loss | It focuses on hard examples | It adds a parameter and can chase label noise, and its scores are not true probabilities, so check calibration |

**Intuition:** Weights change how much an error costs. A threshold changes what you do with the score.

**Next follow-up:** How do you correct probabilities after you keep only a fraction $r$ of the negatives?

**Answer:** Undersampling multiplies the odds by $1/r$. I multiply the predicted odds by $r$, which means adding $\log r$ to the logit. Then I check a calibration plot on data with the natural class balance. Resampling must happen only inside the training folds.

## 6. Random Forest

**One breath:** A Random Forest trains many deep decision trees, each on a bootstrap sample, and each split considers only a random subset of the features. It averages the trees for regression and votes for classification.

**Feature choice at a split:** Draw $m$ of the $p$ features without replacement, with a fresh draw at every split. Search the thresholds of those $m$ features, and take the split with the largest drop in impurity. The classical defaults are $m\approx\sqrt p$ for classification and $m\approx p/3$ for regression.

**Math:** Let each tree have variance $\sigma^2$ and let each pair of trees have correlation $\rho$.

$$
\mathrm{Var}\left(\frac1B\sum_{b=1}^B T_b(x)\right) = \rho\sigma^2 + \frac{1-\rho}{B}\sigma^2
$$

| Correlation $\rho$ | Variance with 1 tree | With 10 trees | With 100 trees |
|---|---|---|---|
| 1.0 | $1.000\sigma^2$ | $1.000\sigma^2$ | $1.000\sigma^2$ |
| 0.8 | $1.000\sigma^2$ | $0.820\sigma^2$ | $0.802\sigma^2$ |
| 0.2 | $1.000\sigma^2$ | $0.280\sigma^2$ | $0.208\sigma^2$ |

**Intuition:** More trees remove only the second term. If one strong feature leads every tree, the trees make the same mistakes. Feature sampling lowers $\rho$, so averaging helps more.

**Next follow-up:** Bagging already gives each tree different data, so why sample features too?

**Answer:** Bootstrap samples overlap heavily, so bagged trees often choose the same top splits and stay correlated. Bagging alone still lowers variance when $\rho<1$, and feature sampling lowers it further. A very small $m$ raises the bias of each tree, so $m$ is a tuning parameter.

**Second follow-up:** What is the out-of-bag error?

**Answer:** A bootstrap sample misses each row with probability $(1-1/n)^n\approx e^{-1}\approx 0.368$. Predicting each row with only the trees that missed it gives a nearly free validation estimate. It is misleading for grouped or time-ordered data.

**Library note:** The regression default differs by library. In recent versions of scikit-learn, the Random Forest regressor considers all features by default, so set `max_features` on purpose.

## 7. Feature importance and feature selection

**One breath:** Impurity importance sums the impurity drop from each feature's splits. It is fast, but correlated features share the credit and features with many distinct values look too important.

**Math:** Permutation importance of feature $j$ is the rise in held-out loss after shuffling that column.

$$
I_j = \mathcal{L}\left(f, X^{\pi(j)}, y\right) - \mathcal{L}(f, X, y)
$$

**Intuition:** Two copies of one useful feature split the credit, so each looks half as useful. Under permutation, both can look useless because the model reads the other copy.

**Next follow-up:** How would you select features safely?

**Answer:** I would cluster correlated features and permute each cluster together, or drop a group and retrain. I would do the selection inside each cross-validation fold, so the held-out data does not leak into the choice. Importance describes the model and does not prove a causal effect.

## 8. Bagging versus boosting

**One breath:** Bagging trains strong, deep learners independently and averages them, which mainly lowers variance. Boosting trains weak learners in sequence, each on the errors so far, which mainly lowers bias.

**Math:** Gradient boosting fits each new tree $h_m$ to the negative gradient of the loss and takes a small step $\nu$.

$$
r_{im} = -\left.\frac{\partial \ell(y_i,F(x_i))}{\partial F(x_i)}\right|_{F=F_{m-1}},\qquad F_m = F_{m-1} + \nu h_m
$$

| Point | Bagging or Random Forest | Boosting |
|---|---|---|
| Base trees | Deep | Shallow |
| Training | Parallel across trees | Sequential across trees |
| Main effect | Lower variance | Lower bias |
| More trees | Error levels off | It can overfit, so stop early |
| Label noise | Fairly tolerant | More sensitive |

**Intuition:** Bagging asks many independent experts and averages them. Boosting asks each new expert to fix what the group still gets wrong.

**Next follow-up:** Does boosting lower only bias?

**Answer:** No. That is a useful short summary, and boosting can lower variance as well through shrinkage and row or column sampling. For squared loss, the negative gradient is the ordinary residual.

## 9. SGD with momentum

**One breath:** SGD steps against a minibatch gradient. Momentum adds a running sum of past gradients, which speeds up consistent directions and damps oscillation.

**Math:**

$$
u_t = \mu u_{t-1} + g_t,\qquad \theta_t = \theta_{t-1} - \eta u_t
$$

**Intuition:** With a constant gradient, the step grows toward $\eta g/(1-\mu)$. A value of $\mu=0.9$ therefore gives up to 10 times the plain step.

**Next follow-up:** Where is SGD weak?

**Answer:** It uses one learning rate for all parameters. It is therefore slow when curvature or gradient scale differs a lot between parameters, and it needs careful tuning and a good schedule.

## 10. Adam

**One breath:** Adam combines momentum with a separate step size for each parameter. It divides a running mean of the gradient by the root of a running mean of the squared gradient.

**Math:** These are the four lines to write from memory.

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1)g_t
$$

$$
v_t = \beta_2 v_{t-1} + (1-\beta_2)g_t^2
$$

$$
\hat m_t = \frac{m_t}{1-\beta_1^t},\qquad \hat v_t = \frac{v_t}{1-\beta_2^t}
$$

$$
\theta_t = \theta_{t-1} - \eta\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}
$$

**Intuition:** The ratio acts like a signal-to-noise measure. A parameter with small or rare gradients still gets a useful step, and the step size is roughly bounded by $\eta$.

**Next follow-up:** Why is the bias correction needed?

**Answer:** Both averages start at zero. At step 1, $m_1=0.1g_1$ and $v_1=0.001g_1^2$ with the default constants. The uncorrected ratio is $0.1/\sqrt{0.001}\approx 3.16$ in size, so the first step would be about three times too large. The corrected ratio is $g_1/|g_1|$, which has size 1.

**Second follow-up:** What are Adam's weaknesses?

**Answer:** It stores two extra values per parameter, and SGD with momentum stores one. It sometimes generalizes worse than tuned SGD on image models. Simple convex examples exist where Adam does not converge, and AMSGrad was proposed to fix them.

## 11. AdamW and decoupled weight decay

**One breath:** AdamW shrinks the weights directly in the update, so the decay is not rescaled by Adam's denominator.

**Math:**

$$
\theta_t = \theta_{t-1} - \eta\left(\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon} + \lambda\theta_{t-1}\right)
$$

Adam with an L2 penalty uses $g_t+\lambda\theta_{t-1}$ as the gradient, so the penalty passes through both $m_t$ and $v_t$.

**Intuition:** With L2 inside Adam, weights with large gradients get less decay because their denominator is large. AdamW decays every chosen weight at the same relative rate, $\eta\lambda$ per step.

**Next follow-up:** Are L2 regularization and weight decay ever the same?

**Answer:** They match for plain SGD, up to a rescaling by the learning rate. They differ for adaptive methods. In practice, bias terms and normalization parameters are usually excluded from decay.

## 12. Optimizer comparisons in three sentences

**Adam versus AdamW:** Both use the same adaptive step. AdamW applies the weight decay outside the adaptive ratio, so the decay strength is easier to tune separately. I would pick AdamW here because I nearly always want weight decay in a deep model.

**Adam versus SGD with momentum:** Adam makes fast early progress and handles sparse or badly scaled gradients, such as those in embeddings. SGD with momentum uses less memory and often generalizes as well or better on large convolutional networks when it is well tuned. I would pick SGD here for a ConvNet with a known schedule, because the recipe is proven, and Adam for a sparse or poorly scaled problem.

**AdamW versus Lion:** Lion keeps one momentum buffer and steps by the sign of an interpolated gradient, so it needs less optimizer memory than AdamW. It has reported gains in large-scale training, but it needs a smaller learning rate and has a shorter track record. I would pick AdamW here because it is the safer baseline, and I would test Lion when memory or batch size justifies the tuning.

**Lion update:**

$$
c_t = \beta_1 m_{t-1}+(1-\beta_1)g_t,\qquad \theta_t = \theta_{t-1}-\eta\left(\mathrm{sign}(c_t)+\lambda\theta_{t-1}\right)
$$

$$
m_t = \beta_2 m_{t-1}+(1-\beta_2)g_t
$$

**Quick rule from the report:** Use SGD with momentum for convex or well-conditioned problems and for large ConvNets. Use Adam for sparse gradients, as in NLP, embeddings and reinforcement learning. Use AdamW for Transformers. Lion has reported gains at large scale with less memory, but it is less tested.

**Intuition:** These are starting points. The fair comparison tunes the learning rate and schedule of each optimizer with the same budget.

**Next follow-up:** Why do Transformers usually train with AdamW and warmup?

**Answer:** Gradient scales differ greatly across embeddings, attention and normalization layers, so a per-parameter step helps. Early estimates of $v_t$ come from few batches and are noisy, so warmup keeps the first steps small.

## 13. Narrow versus wide two-layer network

**One breath:** The narrow network is more likely to get stuck. A wide network is still non-convex, but its extra units usually give gradient descent a way to keep lowering the training loss.

**Math:** Let $\Phi\in\mathbb{R}^{n\times m}$ hold the hidden activations for $n$ examples and $m$ units, and let the prediction be $\Phi a$ with squared loss.

$$
\mathcal{L} = \tfrac12\lVert \Phi a-y\rVert^2,\qquad \nabla_a\mathcal{L} = \Phi^\top(\Phi a-y)
$$

If $m\ge n$ and $\Phi$ has rank $n$, then $\Phi^\top r=0$ forces $r=0$. Every critical point with a full-rank $\Phi$ therefore has zero training loss. A narrow network with $m<n$ cannot have rank $n$, so it can stop with $r\ne 0$.

**Intuition:** A narrow network has few ways to improve once its units settle in bad places. A wide network starts with many random features, so some unit is likely to offer a downhill direction. It can also represent every solution of the narrow network by setting the extra output weights to zero.

**Assumptions to say aloud:**

- Both networks share the data, activation, optimizer and a suitable initialization.
- "Wide" means wide relative to the number of examples.
- The claim is about training loss. It does not say that the wide network has lower test error.
- The argument above does not prove that $\Phi$ keeps full rank during training. Dead ReLU units can break that condition.

**Next follow-up:** Does the wide network have no bad local minima at all?

**Answer:** I would not claim that. The surface stays non-convex, and theory gives guarantees only under conditions on width, initialization and activation. Studies of ReLU networks do find spurious minima at small widths, and they become rarer when extra units are added. Empirical work on larger networks also finds that separate solutions can often be joined by a low-loss path.

**What the report expects:** The report says that the narrow network has sharp, isolated minima. It says that extra width smooths the loss surface, that most minima of a wide network lie on one connected low-loss region, and that SGD finds flat basins there. Give that picture as the intuition. Call it an observed tendency and not a theorem, because flatness also changes when the weights are rescaled.

**Second follow-up:** What if the activation is linear?

**Answer:** The puzzle then changes. A two-layer linear network with squared loss has no bad local minima under standard data conditions, whatever its width, and its other critical points are saddles. Width matters for the nonlinear case.

**Third follow-up:** Will the wide network overfit?

**Answer:** It can, because it has more capacity. In practice, test error may fall again well past the point where the model fits the training data, which is called double descent. I would still check a validation set and use weight decay or early stopping.

## 14. Bias-variance trade-off

**One breath:** Bias is the error from a model that is too simple or wrong on average, and variance is the error from sensitivity to the training sample. More flexibility usually lowers bias and raises variance, so I choose the complexity with the lowest held-out error.

**Math:** For $y=f(x)+\varepsilon$ with noise variance $\sigma^2$, taking expectations over training sets and noise gives:

$$
E\left[(y-\hat f(x))^2\right] = \left(E[\hat f(x)]-f(x)\right)^2 + \mathrm{Var}(\hat f(x)) + \sigma^2
$$

**Intuition:** Imagine retraining on many fresh samples. Bias is how far the average prediction lies from the truth. Variance is how much the predictions scatter around their own average.

**Next follow-up:** How do you diagnose each one, and what do you do?

**Answer:** High training error with a similar validation error suggests bias, so I add features or capacity or reduce regularization. Low training error with much higher validation error suggests variance, so I add data, regularize, simplify or average models. I compare both with a noise floor, such as human error, before I decide.

## 15. Linear regression versus a neural network (senior variant)

**One breath:** Linear regression usually has higher bias, and it shows as high error on both train and test. A flexible neural network usually has higher variance, and it shows as a gap between low training error and higher test error.

**Math:** The useful quantities are the training error and the gap.

$$
\text{gap} = \mathrm{Err}_{\text{test}} - \mathrm{Err}_{\text{train}}
$$

| Model | Train error | Test error | Reading |
|---|---|---|---|
| Linear model on curved data | High | High and close to train | Bias dominates |
| Large network on little data | Near zero | Much higher | Variance dominates |
| Large network, more data or regularization | Low | Low | Both are under control |

**Intuition:** A straight line changes little when you swap the sample, but it cannot bend. A network can bend to fit almost anything, including the noise.

**Next follow-up:** When does that ranking fail?

**Answer:** If the true relation is linear, linear regression has no approximation bias and is the better choice. Linear regression can also have high variance when it has many features or strong collinearity. A very wide or well-regularized network can have low variance despite its parameter count. Train and test errors are also only symptoms, because bias and variance are defined over many training sets.

## 16. A/B test design and analysis

**One breath:** I state one hypothesis and one primary metric, choose the randomization unit, compute the sample size, run for full weeks, check the split, and then report the effect with a confidence interval.

**Design steps:**

1. Write the hypothesis, the primary metric and the guardrail metrics, such as latency and returns.
2. Choose the unit. User-level assignment keeps the experience consistent, and clusters help when users affect each other.
3. Set the significance level, the power and the smallest effect worth shipping.
4. Compute the sample size and run whole weeks to cover weekday patterns.
5. Fix the analysis plan and the stopping rule before launch. An A/A test can check the pipeline.

**Analysis steps:** Check for sample ratio mismatch first. Analyze users by assigned group, compute the effect and interval, review the guardrails, and treat unplanned segments as exploratory.

**Math:** For two conversion rates, with pooled rate $\hat p$ and $n$ users per arm:

$$
z = \frac{\hat p_B-\hat p_A}{\sqrt{\hat p(1-\hat p)\cdot 2/n}}
$$

**Worked example:** Arm A converts 1,500 of 15,000 users and arm B converts 1,620 of 15,000. The rates are 10.0% and 10.8%, so the lift is 0.8 percentage points. The test gives $z\approx 2.27$ and $p\approx 0.023$. The 95% interval is about 0.11 to 1.49 points, so the effect is likely positive but its size is uncertain.

**Intuition:** Randomization makes the two groups alike on average, so a difference beyond chance comes from the treatment.

**Next follow-up:** What does a p-value of 0.023 mean?

**Answer:** If there were no true effect, a difference at least this large would appear about 2.3% of the time. It is not the probability that the null hypothesis is true, and it does not measure business value.

**Second follow-up:** What if you randomize by user but the metric is per session?

**Answer:** Sessions from one user are correlated, so treating them as independent makes the standard error too small. I would use the delta method, cluster-robust errors or a bootstrap over users.

## 17. Power analysis

**One breath:** Power is the probability of detecting a true effect of a given size. The needed sample grows with the variance and with the inverse square of the effect.

**Math:** For a two-sided test with equal arms and detectable difference $\delta$:

$$
n_{\text{per arm}} = \frac{2\sigma^2\left(z_{1-\alpha/2}+z_{1-\beta}\right)^2}{\delta^2} \approx \frac{16\sigma^2}{\delta^2}\quad(\alpha=0.05,\ 1-\beta=0.8)
$$

For two proportions, replace $2\sigma^2$ with $p_1(1-p_1)+p_2(1-p_2)$.

**Worked example:** Detecting a change from 10% to 11% needs about 14,750 users per arm. Detecting a change from 10% to 10.5% needs about 57,760 per arm.

**Intuition:** Noise shrinks with the square root of $n$. Halving the effect therefore needs about four times the users.

**Next follow-up:** You cannot get that many users. What can you do?

**Answer:** I would reduce variance before I extend the test. CUPED subtracts a pre-experiment covariate and multiplies the variance by $1-r^2$, where $r$ is its correlation with the metric. I can also use a more sensitive metric, target only exposed users, or accept a larger detectable effect.

**Second follow-up:** Would you compute power after a null result from the observed effect?

**Answer:** No. That number is just a restatement of the p-value. I would read the confidence interval and ask whether it excludes the effects that matter.

## 18. Unexpected experiment outcomes

**One breath:** When a result surprises me, I check the split and the logging before I explain the behavior.

| Surprise | Likely cause | First action |
|---|---|---|
| Group sizes do not match the plan | Assignment or logging bug | Stop the analysis and find the bug |
| A huge lift | Instrumentation error | Recheck the metric and run an A/A test |
| The effect fades | Novelty effect | Plot the effect by days since exposure |
| The effect grows | Users needed time to learn | Extend the run or study new users |
| Segments and total disagree | Simpson's paradox from uneven mixes | Compare within segments and check the allocation |
| Primary metric up, guardrail down | A real trade-off | Apply the agreed decision rule |
| No effect | Too little power, or truly no effect | Read the interval against the target effect |
| Control changes too | Interference between users or sellers | Randomize by cluster, region or time |

**Math:** A chi-squared test finds a sample ratio mismatch. With a planned 50/50 split and counts of 50,600 and 49,400:

$$
\chi^2 = \frac{600^2}{50000}+\frac{600^2}{50000} = 14.4,\qquad p\approx 0.00015
$$

That split looks close, but it is very unlikely by chance.

**Intuition:** A very surprising number is more often a measurement error than a discovery.

**Next follow-up:** What is wrong with checking the p-value daily and stopping when it is below 0.05?

**Answer:** Each look is another chance for a false positive, so the true error rate rises above 5%. I would fix the horizon or use a sequential test. The same problem appears with many metrics. Twenty independent tests at 5% give a 64% chance of at least one false positive, so I would apply Bonferroni or control the false discovery rate.

## 19. Supervised versus unsupervised learning

**One breath:** Supervised learning uses labeled pairs to predict a target. Unsupervised learning has no labels and looks for structure, such as clusters, low-dimensional factors or density.

**Math:**

$$
\text{supervised: }\min_f \frac1n\sum_i \ell(f(x_i),y_i),\qquad \text{unsupervised: }\max_\theta \frac1n\sum_i \log p_\theta(x_i)
$$

The second formula is one common case. K-means and PCA minimize a reconstruction error instead.

**Intuition:** One is studying with an answer key. The other is sorting a pile of unlabeled photos into groups that make sense.

**Next follow-up:** Where does self-supervised learning fit?

**Answer:** It builds the target from the data itself, such as a masked word or the next token. It needs no human labels, but the training objective looks supervised. Semi-supervised learning mixes a small labeled set with a large unlabeled one.

## 20. Anomaly detection

**One breath:** I learn what normal looks like, score each point by how far it departs from normal, and set the threshold from the review budget or the cost of errors. If I have enough reliable labels, I train a classifier as well.

| Method | Idea | Good for | Weakness |
|---|---|---|---|
| Robust z-score | Distance from the median in MAD units | One feature, simple baseline | It misses joint patterns |
| Mahalanobis distance | Distance scaled by covariance | Roughly elliptical data | Outliers distort the covariance |
| Local outlier factor | Compares local density with neighbors | Clusters of uneven density | Slow, and weak in high dimensions |
| Isolation Forest | Random splits isolate rare points fast | Large tabular data | It misses some local anomalies |
| One-class SVM | Boundary around normal data | Small clean data | Kernel tuning and scaling |
| Autoencoder | High reconstruction error is suspicious | Images, signals, sequences | It can reconstruct anomalies well |
| Forecast residual | Large gap from the prediction | Time series | It depends on the forecaster |

**Math:** Isolation Forest scores a point by its average path length $E[h(x)]$, where $c(n)$ is the expected length for a sample of size $n$.

$$
s(x) = 2^{-E[h(x)]/c(n)}
$$

A score near 1 means that the point is easy to isolate, so it is likely an anomaly.

**Intuition:** A few random cuts are enough to separate an odd point. A point in a crowd needs many cuts.

**Build plan:**

1. Define an anomaly with the user, and state what action follows an alert.
2. Start with a robust z-score or Isolation Forest, and split the data by time.
3. Set the threshold from the number of alerts that reviewers can handle.
4. Measure precision at that budget and recall on known incidents, then send reviewer labels back to training.
5. Monitor drift in the inputs, the scores and the alert rate.

**Next follow-up:** Why is accuracy, or even ROC AUC, misleading here?

**Answer:** Anomalies are rare. Suppose 0.1% of events are anomalous, recall is 90% and the false positive rate is 1%. Precision is then $0.0009/(0.0009+0.00999)\approx 8.3\%$, so most alerts are false. A 1% false positive rate looks excellent on an ROC curve, so I report precision-recall numbers.

## 21. Choosing k

**One breath:** For clustering, I shortlist values of $k$ with the elbow and silhouette plots, check that the clusters are stable, and then pick the value that serves the downstream use.

**Math:** Let $a(i)$ be the mean distance from point $i$ to its own cluster, and let $b(i)$ be the mean distance to the nearest other cluster.

$$
W_k = \sum_{c=1}^k\sum_{x_i\in C_c}\lVert x_i-\mu_c\rVert^2,\qquad s(i) = \frac{b(i)-a(i)}{\max(a(i),b(i))}
$$

**Intuition:** The best possible $W_k$ never rises as $k$ grows, so its minimum is useless. The elbow is where extra clusters stop buying much. A silhouette near 1 means tight and separate clusters.

**Three meanings of k:**

- **K-means:** Use the elbow, silhouette, gap statistic or stability. A Gaussian mixture lets you use BIC.
- **Nearest neighbors:** Use cross-validation. A small $k$ gives low bias and high variance, and a large $k$ does the opposite. An odd $k$ avoids ties in a two-class vote.
- **Cross-validation folds:** Use 5 or 10 by default. More folds train on more data but cost more. Use grouped or time-based splits when rows are related.

**Next follow-up:** What if you do not want to choose $k$ at all?

**Answer:** DBSCAN and HDBSCAN find the number of clusters from density and label sparse points as noise. They still have parameters, such as the minimum cluster size.

## 22. Visualization

**One breath:** I plot the raw data first, then the scores with the threshold, then a two-dimensional projection colored by score.

**Plots for an anomaly detector:**

- A histogram of scores on a log scale, with the threshold marked.
- A time series with the expected band and the flagged points.
- A PCA or UMAP projection colored by score.
- A precision-recall curve, if labels exist.
- A panel for each alert that shows which features drove its score.

**Math:** PCA projects centered data onto the top eigenvectors of the covariance matrix, and the explained variance tells you how much the plot leaves out.

$$
S = \frac1{n-1}X^\top X = V\Lambda V^\top,\qquad Z = XV_{1:2},\qquad \text{explained} = \frac{\lambda_1+\lambda_2}{\sum_j\lambda_j}
$$

**Intuition:** PCA is a shadow of the data from its widest side. UMAP and t-SNE redraw the map so that close neighbors stay close.

**Next follow-up:** Can you read distances between clusters on a t-SNE plot?

**Answer:** Not reliably. t-SNE keeps local neighborhoods, so cluster sizes and gaps can mislead, and results change with perplexity and the random seed. I would confirm any pattern in the original space.

## 23. NLP origins and embedding models (L6 Ads variant)

**One breath:** NLP moved from hand-written rules to statistical models such as n-grams, then to static word vectors, and then to contextual vectors from Transformers. Modern embedding models map a whole passage to one vector for search and similarity.

**Early embedding models:** Latent semantic analysis factorizes a term-document matrix. Word2vec learns vectors by predicting nearby words. GloVe fits global co-occurrence counts, and fastText adds subword units. Each word gets one vector, so "bank" has the same vector in every sentence.

**Math:** Skip-gram with negative sampling maximizes the following for a center word $c$, a true neighbor $o$ and sampled words $k$.

$$
\log\sigma(u_o^\top v_c)+\sum_{k}\log\sigma(-u_k^\top v_c)
$$

Modern retrieval models usually train with a contrastive loss at temperature $\tau$.

$$
-\log\frac{e^{\mathrm{sim}(q,d^+)/\tau}}{\sum_{d}e^{\mathrm{sim}(q,d)/\tau}}
$$

**Intuition:** Words that keep similar company get similar vectors. Contrastive training pulls a query toward its right document and pushes it from the others.

**Next follow-up:** How do `text-embedding-3-small` and `text-embedding-3-large` differ?

**Answer:** The small model returns 1,536 dimensions by default and the large model returns 3,072. For one million `float32` vectors, that is about 6.1 GB against 12.3 GB before index overhead. The large model costs more and generally retrieves better, and both allow shorter output vectors. I would measure recall at $k$ on my own queries, and I would start with the small model unless the gain pays for the cost.

## 24. Switch to a dynamic programming problem

**One breath:** I define the state in words, write the recurrence, set the base cases, choose the fill order, and trace a small case by hand.

**Math:** The general form is a choice over actions $u$ that lead from state $s$ to a smaller state $s'$.

$$
V(s) = \min_{u}\left[c(s,u)+V(s'(s,u))\right],\qquad \text{time} = \#\text{states}\times\#\text{choices}
$$

**Intuition:** Dynamic programming is careful recursion that never solves the same subproblem twice.

**Next follow-up:** How do you reduce the memory?

**Answer:** If row $i$ depends only on row $i-1$, I keep two rows, or one row with the right fill direction. I lose the ability to rebuild the full solution unless I store the choices.

## Rapid fire

1. **Does linear regression need normally distributed features?** No. The normality assumption covers the errors only.
2. **What does multicollinearity harm?** It inflates the variance of the coefficients. Predictions on similar data are often still fine.
3. **Is $x^2$ allowed in linear regression?** Yes. The model must be linear in the parameters, not in the raw inputs.
4. **What is the difference between L1 and L2 penalties?** L1 can set weights to exactly zero, and L2 shrinks all weights smoothly.
5. **Does logistic regression have a closed-form solution?** In general it does not, so we use Newton's method or gradient descent on a convex loss.
6. **What is the multiclass version of log loss?** It is softmax cross-entropy, the negative log probability of the true class.
7. **Do decision trees need feature scaling?** No. A split depends on the order of values and not on their scale.
8. **Can a Random Forest extrapolate?** No. A regression forest averages training targets, so its output stays inside their range.
9. **Do more trees overfit a Random Forest?** Adding trees does not usually raise test error. It levels off, while compute cost keeps growing.
10. **What are Gini impurity and entropy?** Both measure class mixing in a node, $1-\sum_k p_k^2$ and $-\sum_k p_k\log p_k$. They usually give similar trees.
11. **What does $\epsilon$ do in Adam?** It prevents division by zero and limits the step when the second moment is tiny.
12. **How much optimizer memory does Adam need?** It needs two extra values per parameter, and SGD with momentum needs one.
13. **What does a larger batch change?** It lowers gradient noise and often allows a larger learning rate, with smaller gains beyond some size.
14. **Are most critical points in deep networks local minima?** In high dimensions, saddle points are expected to be far more common than poor local minima.
15. **What are Type I and Type II errors?** A Type I error is a false positive with rate $\alpha$. A Type II error is a miss with rate $\beta$, and power is $1-\beta$.
16. **What does a 95% confidence interval mean?** Intervals built this way contain the true value in 95% of repeated experiments.
17. **When do you prefer precision over recall?** I prefer precision when a false alarm is expensive, and recall when a miss is expensive.
18. **What is data leakage?** It happens when training uses information that is not available at prediction time.
19. **Why use a validation set and a test set?** The validation set picks the model. The test set gives one final estimate that tuning has not influenced.
20. **What does k-means assume?** It works best with round clusters of similar size, scaled features and Euclidean distance.
21. **Why run k-means several times?** The result depends on the starting centers. K-means++ and restarts reduce the risk of a poor local minimum.
22. **How do you detect overfitting?** I look for a growing gap between training and validation error.
23. **What is calibration?** Among events predicted at 70%, about 70% should happen. Platt scaling and isotonic regression can repair it.
24. **How do generative and discriminative classifiers differ?** Naive Bayes models $p(x\mid y)p(y)$, and logistic regression models $p(y\mid x)$ directly.
25. **Does dropout act like bagging?** Roughly, yes. It trains many thinned networks that share weights and averages them approximately at test time.

## Practice ladder

1. Write the four Adam lines in under 30 seconds, then change the last line into AdamW.
2. Derive squared loss from Gaussian noise in under 2 minutes.
3. Derive log loss and its gradient in under 2 minutes.
4. Explain in one breath why feature sampling lowers the correlation between trees.
5. Give the three optimizer comparisons aloud, and end each with "I would pick X here because".
6. Answer the narrow versus wide puzzle in 30 seconds, including one assumption.
7. Tell one short story per classical model: a curved residual plot, an imbalanced classifier and a misleading importance chart. Use a real project, or say that the case is hypothetical.

## Mistakes that cost points

- Saying that linear regression needs normally distributed features, or that the raw target must look normal. The assumption is about the errors.
- Saying that the wide network is convex or always generalizes better.
- Saying that bagging does nothing without feature sampling. It fails to help only when the trees are perfectly correlated.
- Writing AdamW with the decay inside $g_t$.
- Reporting a p-value without an effect size and an interval.
- Giving a five-minute lecture when a 30-second answer was wanted.
