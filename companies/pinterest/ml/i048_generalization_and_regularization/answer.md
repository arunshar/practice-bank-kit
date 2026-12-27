# i048 answer bank: overfitting, bias, variance and regularization

**How to use this file:** Say each one-breath answer aloud in 30 to 60 seconds, then stop. Keep the math and the follow-up for when the interviewer asks. The numeric cases come from the Examples section of `question.md`.

**Notation:** $w$ is the weight vector, $\lambda$ is the penalty strength, $\eta$ is the learning rate, and $p$ is the probability that dropout removes a unit.

## 1. Overfitting: definition, detection and prevention

**One-breath answer:** Overfitting means that the model has learned patterns specific to the training sample, including noise, so it does worse on new data. I detect it by comparing training and validation loss over time. The usual sign is that training loss keeps falling while validation loss flattens and then rises. In case A, 0.99 on training and 0.71 on validation is a clear sign, although I would rule out a data bug first. To prevent it, I start with more or better data and augmentation. Then I add weight decay, dropout or early stopping, or I use a smaller model. I choose among these on validation data, and I use the test set only once at the end.

**Math:** The generalization gap is the true risk minus the training risk.

$$
\text{gap} = \mathbb{E}_{(x,y)\sim P}\big[\ell(f(x),y)\big] - \frac{1}{n}\sum_{i=1}^{n}\ell(f(x_i),y_i)
$$

We cannot compute the first term, so held-out data estimates it. That estimate has noise. For accuracy $a$ on $m$ independent examples, the standard error is $\sqrt{a(1-a)/m}$. With $a=0.70$ and $m=1000$ it is about 0.0145, so a gap of 0.01 proves nothing and a gap of 0.29 is real.

**Intuition:** A student who memorizes last year's answers scores well on last year's exam and poorly on a new one.

**Next follow-up:** "Validation loss rises but validation accuracy still improves. Is that overfitting?"

**Answer:** It is overfitting of the probabilities. The model grows too confident, so a few wrong predictions cost a lot of log loss, while the predicted class is still right more often. If the product uses the probabilities, as an ads auction does, I stop on log loss or recalibrate. If only the order matters, I stop on the ranking metric.

## 2. Why regularization is used

**One-breath answer:** Regularization adds a preference for simpler solutions, so the model does not fit noise. It accepts a little more bias in return for a larger cut in variance. The goal is lower error on new data, and training error usually goes up. A penalty on the weights is one form. Early stopping, dropout, data augmentation and label smoothing are others. For example, a rare user feature seen three times can get a huge weight in a click model. An L2 penalty keeps that weight near zero until enough data supports it.

**Math:** The penalized objective is

$$
\min_w \; \frac{1}{n}\sum_{i=1}^{n}\ell(f_w(x_i),y_i) + \lambda\,\Omega(w)
$$

A penalty is also a prior in a maximum a posteriori estimate. A Gaussian prior on $w$ gives L2, and a Laplace prior gives L1.

A tiny example shows why extra bias can help. We estimate a mean $\mu=1$ from a sample mean with variance 1, and we shrink the estimate by a factor $c$.

$$
\text{MSE}(c) = (c-1)^2\mu^2 + c^2\cdot 1
$$

With no shrinkage ($c=1$) the error is 1. With $c=0.5$ the squared bias is 0.25 and the variance is 0.25, so the error is 0.5. The biased estimate is twice as good.

**Intuition:** Among the models that fit about equally well, the penalty picks the one that needs less evidence to believe.

**Next follow-up:** "How do you choose $\lambda$?"

**Answer:** I search on a log scale, for example from $10^{-6}$ to $1$, and pick the value with the best validation score. I use cross-validation when data is small, and a time-based split when the data has a time order. I scale the features first, because one $\lambda$ treats every weight alike. When several values tie within noise, I take the stronger penalty.

## 3. Bias and variance

**One-breath answer:** Imagine training the same model on many different samples of the data. Bias is how far the average prediction is from the truth, so it measures wrong assumptions. Variance is how much the predictions change from one sample to another, so it measures sensitivity to the data. A straight line on curved data has high bias, and a very deep decision tree has high variance. More model capacity usually lowers bias and raises variance. Stronger regularization usually does the opposite. More data mainly lowers variance. The best model has the lowest total error, so I do not try to drive either term to zero alone.

**Math:** Let $y=f(x)+\varepsilon$ with $\mathbb{E}[\varepsilon]=0$ and $\operatorname{Var}(\varepsilon)=\sigma^2$. Let $\hat f$ be trained on a random dataset that is independent of the test noise, and let $\bar f(x)=\mathbb{E}[\hat f(x)]$. Write

$$
y-\hat f = \varepsilon + (f-\bar f) + (\bar f-\hat f)
$$

Square it and take the expectation. The cross terms vanish because $\varepsilon$ is independent with mean zero, and because $\mathbb{E}[\bar f-\hat f]=0$.

$$
\mathbb{E}\big[(y-\hat f(x))^2\big] = \underbrace{\sigma^2}_{\text{noise}} + \underbrace{(f(x)-\bar f(x))^2}_{\text{bias}^2} + \underbrace{\mathbb{E}\big[(\hat f(x)-\bar f(x))^2\big]}_{\text{variance}}
$$

**What moves each term:**

| Change | Bias | Variance |
|---|---|---|
| Larger model or deeper tree | Down | Up |
| Stronger L1, L2 or dropout | Up | Down |
| More training data of the same kind | About the same | Down |
| Better features | Down | It depends on how many are added |
| Bagging | About the same | Down |
| Boosting for more rounds | Down | It can go up |

**Intuition:** Think of darts. Bias is the distance from the bullseye to the center of the cluster, and variance is the spread of the cluster.

**Next follow-up:** "Does the U-shaped curve hold for very large networks?"

**Answer:** It does not always hold. Test error can peak near the point where the model just fits the training data, and then fall again as the model grows. This is called double descent. The decomposition still holds, but variance need not rise steadily with parameter count. Beyond that peak, many solutions fit the data, and training tends to pick a smooth, low-norm one. So I trust the validation curve over the parameter count.

**Second follow-up:** "Why does bagging lower variance, and what limits it?"

**Answer:** If $M$ models each have variance $\sigma_f^2$ and pairwise correlation $\rho$, the average has variance

$$
\rho\,\sigma_f^2 + \frac{1-\rho}{M}\,\sigma_f^2
$$

With $\rho=0.3$ and $M=10$, the variance is $0.37\,\sigma_f^2$. More models never remove the $\rho$ part, so random forests also sample features to lower the correlation.

## 4. L1 and L2 regularization

**One-breath answer:** L1 adds the sum of absolute weights, and L2 adds the sum of squared weights. L1 sets some weights to exactly zero, while L2 shrinks all of them and rarely makes any exactly zero. The geometry explains this. The L1 constraint region is a diamond with corners on the axes, and the loss contours often touch it first at a corner, where some weights are zero. The L2 region is a round ball with no corners. I use L1 when I want feature selection or a small sparse model, such as thousands of crossed features of which few matter. I use L2 as the default, because it handles correlated features well and makes the problem numerically stable. Elastic net combines the two.

**Math:** The gradients of the penalties show the same thing.

$$
\frac{\partial}{\partial w_j}\,\lambda|w_j| = \lambda\,\operatorname{sign}(w_j)\ \ (w_j\neq 0), \qquad \frac{\partial}{\partial w_j}\,\frac{\lambda}{2}w_j^2 = \lambda w_j
$$

The L1 push stays at $\lambda$ however small the weight is, so it can hold a weight at zero. The L2 push fades as the weight shrinks. For L1, $w_j=0$ is optimal when the slope of the data loss at that point satisfies $|\partial L/\partial w_j|\le\lambda$.

With the loss $\frac12\lVert w-z\rVert^2$, both answers have a closed form.

$$
w_j^{L1} = \operatorname{sign}(z_j)\max(|z_j|-\lambda,\,0), \qquad w_j^{L2} = \frac{z_j}{1+\lambda}
$$

For case D, $z=(3,0.5)$ and $\lambda=1$. L1 returns $(2,0)$ and L2 returns $(1.5,0.25)$. L1 subtracts a fixed amount and removes the small weight. L2 scales both weights and keeps them.

For numerical stability, ridge regression solves

$$
w = (X^\top X+\lambda I)^{-1}X^\top y
$$

Adding $\lambda$ lifts every eigenvalue of $X^\top X$. If the eigenvalues run from $10^{-6}$ to $100$, the condition number is $10^8$. With $\lambda=1$ it drops to about 101.

**Intuition:** L1 charges the same price for each unit of weight, so a weight that earns less than the price is dropped. L2 charges little for small weights, so it keeps them.

**Next follow-up:** "Two features are almost copies of each other. What does each penalty do?"

**Answer:** L2 splits the weight about evenly between them. L1 tends to keep one and drop the other, and the choice can flip between data samples. So I do not read an L1 selection as proof that the dropped feature is useless. Elastic net tends to keep the pair together.

**Second follow-up:** "Will plain stochastic gradient descent with L1 give exact zeros?"

**Answer:** It usually will not, because the steps jump back and forth across zero. A proximal step applies the soft-threshold formula above after each gradient step and gives exact zeros. FTRL-Proximal does this for large sparse click models.

**Third follow-up:** "Is L2 the same as weight decay?"

**Answer:** They match for plain gradient descent, where the update is $w\leftarrow(1-\eta\lambda)w-\eta\nabla L$. They differ for Adam, which divides the L2 gradient by its running scale, so weights with large gradients get less shrinkage. AdamW applies the decay separately from the adaptive step and fixes this.

## 5. Dropout

**One-breath answer:** During training, dropout sets each unit to zero at random with probability $p$, and it draws a new mask on every forward pass. A unit cannot count on one particular partner being present, so the network learns more redundant features. It works a little like averaging many smaller networks that share weights. With inverted dropout, the units that survive are divided by $1-p$, so the expected activation does not change. I turn it off for validation, testing and serving, and then I use the full network with no extra scaling. In PyTorch, `model.eval()` does that. Forgetting it gives noisy and usually worse predictions.

**Math:** For activation $a$ and a mask $r\sim\text{Bernoulli}(1-p)$,

$$
\tilde a = \frac{r\,a}{1-p}, \qquad \mathbb{E}[\tilde a]=a, \qquad \operatorname{Var}(\tilde a)=\frac{p}{1-p}\,a^2
$$

For case E, $a=10$ and $p=0.2$. In training the unit is 0 with probability 0.2 and 12.5 with probability 0.8, so its mean is 10 and its variance is 25. At inference it is always 10.

For linear regression with dropout on the inputs, the expected loss is ridge regression with a penalty scaled by feature size.

$$
\mathbb{E}\,\big\lVert y-\tilde X w\big\rVert^2 = \lVert y-Xw\rVert^2 + \frac{p}{1-p}\sum_j \lVert X_{:,j}\rVert^2\,w_j^2
$$

**Intuition:** A team in which anyone may be absent on any day learns to share knowledge.

**Next follow-up:** "When would you not use dropout, or leave it on at inference?"

**Answer:** I avoid it when the model underfits, because it adds noise and slows learning. I am careful when it sits before batch normalization. Dropout changes the activation variance between training and inference, so the stored running statistics no longer match. I leave it on only for Monte Carlo dropout, which runs several random passes and uses their spread as a rough uncertainty estimate.

## 6. High training accuracy and low test accuracy

**One-breath answer:** Overfitting is the first suspect, but I check the pipeline before I change the model. First, I confirm that evaluation uses the same preprocessing, label mapping and `eval` mode as training. Second, I look for leakage, such as a training feature that contains the label or is missing at test time. Third, I ask whether the test data comes from the same distribution. In case C, random-split validation is 0.94 and next week's data gives 0.74, so I suspect drift or a leaky split. If those checks pass and validation is also low, as in case A, it is overfitting. Then I add data or regularization, or shrink the model, and I change one thing at a time.

**Decision table:** Hold out a slice of the training distribution, called train-dev, and compare it with the test set.

| Training | Train-dev | Test | Most likely cause | First action |
|---|---|---|---|---|
| High | Low | Low | Overfitting | More data, a stronger penalty or early stopping |
| High | High | Low | Distribution shift, a leaky split or a pipeline mismatch | Split by time and by user, and compare feature distributions |
| Low | Low | Low | Underfitting, as in case B | More capacity, better features or longer training |

**Math:** The gap splits into two parts that need different fixes.

$$
\underbrace{E_{\text{test}}-E_{\text{train}}}_{\text{total gap}} = \underbrace{(E_{\text{train-dev}}-E_{\text{train}})}_{\text{overfitting}} + \underbrace{(E_{\text{test}}-E_{\text{train-dev}})}_{\text{shift or mismatch}}
$$

In case C, using validation accuracy as train-dev, the total gap is 0.21. Only 0.01 comes from overfitting and 0.20 comes from the shift part. More dropout would treat the wrong problem.

**Intuition:** A low exam score can mean that the student memorized, that the exam covered another subject, or that the grader used the wrong key.

**Next follow-up:** "You get one quick experiment. Which one do you run?"

**Answer:** I plot a learning curve, which is training and validation error against the amount of training data. If validation error is still falling and the gap is closing, more data will help. If both errors have met at a high value, the model underfits and more data will not help.

**Next follow-up:** "Tell me about a time this happened to you."

**Answer:** Use one of the stories in the last section, and lead with what you checked.

## 7. Model parameters going to zero

**One-breath answer:** It depends on how many weights go to zero and whether they are exactly zero. If a few are exactly zero under an L1 penalty, that is the intended sparsity, and those features add too little to pay the penalty. If all weights shrink together, the regularization is probably too strong for the signal in the data. The model then underfits and predicts close to the base rate. If only one layer decays, its data gradient may be near zero, for example from dead ReLU units, so weight decay is the only force left. I check the training loss, turn the penalty off for a short run, and log the weight and gradient norms for each layer.

**Math:** At the optimum with an L2 penalty, the two forces balance.

$$
\nabla L(w) + \lambda w = 0 \quad\Rightarrow\quad w = -\frac{1}{\lambda}\nabla L(w)
$$

A large $\lambda$ or a small data gradient therefore gives small weights. With no data gradient at all, plain gradient descent shrinks the weight geometrically.

$$
w_t = (1-\eta\lambda)^t\,w_0
$$

With $\eta=0.1$ and $\lambda=0.01$, the weight falls to about 0.37 of its start after 1000 steps.

For case F, a logistic model with zero weights predicts one constant, set by its bias term. At a 10% click rate the best constant is 0.1. Its log loss is $-0.1\ln 0.1-0.9\ln 0.9\approx 0.325$. A loss stuck at that value means that the model uses no features at all.

**Intuition:** Weight decay pulls every weight toward zero and the data pulls back. A weight at zero means that the data did not pull hard enough.

**Next follow-up:** "Does a small weight mean that the feature is unimportant?"

**Answer:** It does not by itself. The weight depends on the feature's units, so a distance in meters gets a weight 1000 times smaller than the same distance in kilometers. Correlated features also share credit. I standardize the features first, and then I check importance by removing the feature or permuting it on validation data.

**Second follow-up:** "What if you initialize every weight to zero?"

**Answer:** Logistic regression trains fine, because its loss is convex and its gradient at zero is not zero. A multilayer network has a problem, because the hidden units in a layer are identical and get identical updates. With ReLU or tanh and all weights and biases at zero, the weight gradients are zero too, so only the output bias learns. Random initialization breaks the symmetry.

## 8. Follow-up: where the training data comes from

**One-breath answer:** I would build examples from logged impressions, with the features saved as they were at serving time. For a ranking model, a positive is a Pin that was shown and then saved or clicked with a long visit. A negative is a Pin that was shown, was likely seen, and got no action within the label window. A hide is a stronger negative. For a retrieval model, shown Pins are not enough, because the model must score the whole catalog. There I mix in-batch negatives, random catalog negatives and some hard negatives. I split by time, so the test set comes after the training set.

**Math:** If I keep every positive and only a fraction $s$ of the negatives, the predicted probabilities come out too high. With $q$ as the model's output, the corrected value is

$$
p_{\text{true}} = \frac{q}{q + (1-q)/s}
$$

With $s=0.1$ and $q=0.5$, the corrected probability is about 0.091.

In-batch negatives show popular Pins too often, because a Pin appears in a batch in proportion to its popularity. The usual fix subtracts the log of the sampling probability $Q(y)$ from the score of Pin $y$ during training.

$$
s'(x,y) = s(x,y) - \log Q(y)
$$

**Intuition:** The negatives define the question that the model learns to answer. Easy negatives teach it to tell cooking from cars, and hard negatives teach it to tell two pasta recipes apart.

**Next follow-up:** "What bias does logged history carry?"

**Answer:** It has three main biases. Users can only act on what the old system showed, so I keep a small share of randomized traffic for exploration and evaluation. Higher positions get more clicks, so I model position in training and fix it to one value at serving. Some negatives are false, because the user never saw the Pin or would have liked it. I drop impressions that were not visible, and I limit how many very hard negatives I use.

## Rapid-fire section

1. **Is a gap between training and test error always overfitting?** It is not. Distribution shift, a leaky split and a preprocessing mismatch all create gaps, and a small gap is normal.
2. **What do you do when a model underfits?** I add capacity or better features, train longer, or reduce regularization.
3. **Does more data fix high bias?** It does not. More data lowers variance, and a model that is too simple stays too simple.
4. **Can you regularize too much?** Yes. Training and validation error both rise, and predictions move toward the average label.
5. **Why is early stopping a regularizer?** The weights start small and grow during training, so stopping early limits how far they move. For least squares it acts much like L2.
6. **Why keep a test set apart from validation?** Each tuning choice fits the validation set a little, so its score becomes too optimistic.
7. **When do you use k-fold cross-validation?** I use it when data is small and examples are independent. For time-ordered data I use forward-chaining splits.
8. **Why not penalize the bias term?** It only sets the overall level of the predictions. Shrinking it pulls that level away from the base rate and does little to reduce variance.
9. **Why scale features before L1 or L2?** The penalty compares raw weight sizes, so the feature's units would decide how much it is penalized.
10. **Which priors match L1 and L2?** A Laplace prior matches L1, and a Gaussian prior matches L2.
11. **Is the L1 penalty differentiable?** It is not at zero. Solvers use subgradients, proximal steps or coordinate descent.
12. **What is elastic net for?** It adds both penalties, so it gives sparsity while it keeps groups of correlated features together.
13. **Does a random forest overfit when you add trees?** Adding trees does not raise the variance of the average, so it levels off. Trees that are too deep on noisy data can still overfit.
14. **Does boosting overfit when you add rounds?** It can. I use a small learning rate, shallow trees, row sampling and early stopping.
15. **Bagging or boosting for a high-bias model?** Boosting fits it better, because each new model corrects the remaining error.
16. **Why can validation loss be lower than training loss?** Dropout is on during training and off during validation. Training loss is also often averaged over the epoch, while the model was still improving.
17. **What does label smoothing do?** It replaces hard 0 and 1 targets with softer ones, so the model is less overconfident.
18. **How does data augmentation regularize?** It adds label-preserving variations, so the model cannot rely on details that should not matter.
19. **What dropout rate do you start with?** I start near 0.1 for transformer layers and between 0.2 and 0.5 for large dense layers, and then I tune it on validation data.
20. **What is data leakage?** Information that will not exist at prediction time enters training or feature building. Fitting a scaler on the full dataset before the split is a common case.
21. **High variance in one line?** Small changes in the training data cause large changes in the predictions.
22. **Can a model with zero training error generalize?** Yes. Large networks often fit the training data fully and still do well on new data.
