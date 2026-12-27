# l074 answer bank: spoken ML fundamentals

**How to use this file:** Say the one-breath answer first and then stop. Give the math when the interviewer asks for more. Each concept ends with the most likely next question and its answer.

**How to pace the round:** A phone screen answer takes a few sentences. In the 60 minute onsite, offer the derivation in one line, for example "I can derive that if it helps", and wait for a yes.

**What Staff answers add:** They state the assumption behind a formula, say when it fails, and name the measurement that would settle the choice.

## Part A: Deep learning parts

### 1. ReLU, SiLU and SwiGLU

**One-breath answer:** ReLU keeps positive inputs and zeroes the rest, so it is cheap, but a unit can stop learning. SiLU multiplies the input by its own sigmoid, which gives a smooth curve with a small gradient for negative inputs. SwiGLU is a gated feed-forward layer in which a SiLU branch multiplies a linear branch, and many recent language models use it.

**Math:**

$$
\mathrm{ReLU}(x) = \max(0, x), \qquad \mathrm{ReLU}'(x) = \mathbf{1}[x > 0]
$$

$$
\mathrm{SiLU}(x) = x\,\sigma(x), \qquad \mathrm{SiLU}'(x) = \sigma(x) + x\,\sigma(x)\,(1 - \sigma(x))
$$

$$
\mathrm{SwiGLU}(x) = W_2\big(\mathrm{SiLU}(W_1 x) \odot (V x)\big)
$$

ReLU has no derivative at 0, and libraries use 0 there. SiLU has a minimum value of about $-0.278$ near $x = -1.278$, so it is not monotonic. Its slope peaks at about 1.10 near $x = 2.4$.

| Function | Gradient for negative input | Typical use |
|---|---|---|
| ReLU | exactly 0 | convolutional networks and plain MLPs |
| SiLU | small and mostly nonzero | efficient vision networks and diffusion U-Nets |
| SwiGLU | flows through both branches | Transformer feed-forward layers |

**Intuition:** ReLU is a switch and SiLU is a soft switch. In SwiGLU, one projection computes a value and the other decides how much of that value passes.

**Next follow-up:** Why do SwiGLU layers often use a hidden size of $8d/3$?

**Answer:** A standard feed-forward layer has two matrices with hidden size $4d$, so it holds $8d^2$ weights. SwiGLU has three matrices, so it holds $3dh$ weights. Setting $3dh = 8d^2$ gives $h = 8d/3$, which keeps the parameter count equal.

**Second follow-up:** What is a dead ReLU, and how do you fix it?

**Answer:** A dead unit has a negative input for every training example, so its gradient is always zero. A large learning rate or a large negative bias often causes it. You can lower the learning rate, use He initialization, add normalization, or change to Leaky ReLU or SiLU.

### 2. Choosing a loss function

**One-breath answer:** I choose the loss from the kind of target and the decision that uses the prediction. Most common losses are negative log-likelihoods, so choosing a loss also chooses a noise model. Then I check outliers, class imbalance, and whether I need probabilities or only an ordering.

**Math:** Maximum likelihood gives the general form.

$$
\mathcal{L}(\theta) = -\frac{1}{N}\sum_{i=1}^{N} \log p_\theta(y_i \mid x_i)
$$

- Gaussian noise with fixed variance gives squared error, and its best constant prediction is the mean.
- Laplace noise gives absolute error, and its best constant prediction is the median.
- A Bernoulli target gives binary cross-entropy, $-[y\log p + (1-y)\log(1-p)]$.
- A categorical target gives softmax cross-entropy, $-\log p_y$.
- A Poisson target gives $\lambda - y\log\lambda$ up to a constant.

| Situation | Loss | Reason |
|---|---|---|
| Regression with outliers | Huber | It is quadratic near zero and linear in the tails. |
| Click or apply prediction | binary cross-entropy | It is a proper score, so it rewards honest probabilities. |
| Ranking a list | pairwise or listwise | Only the order inside one request matters. |
| Retrieval with many items | sampled softmax or InfoNCE | A full softmax over all items costs too much. |
| Rare positives with many easy negatives | focal or weighted loss | It gives hard examples more weight, but it shifts the probabilities. |
| A quantile, such as a delivery time bound | pinball | Its minimizer is that quantile. |

**Intuition:** The loss states which mistakes hurt. Squared error says that one error of 10 is as bad as one hundred errors of 1.

**Next follow-up:** Why do classifiers use cross-entropy and not squared error?

**Answer:** For $p = \sigma(z)$, the gradient of cross-entropy with respect to $z$ is $p - y$. The gradient of $\frac{1}{2}(p-y)^2$ is $(p-y)\,p\,(1-p)$. The extra factor is almost zero when the model is confident and wrong, so learning stalls when it should be fastest. Cross-entropy is also convex in $z$, and squared error through a sigmoid is not.

**Second follow-up:** Does a weighted loss change the predicted probabilities?

**Answer:** Yes. If positives get weight $w$, the ideal model learns odds that are $w$ times the true odds. I divide the predicted odds by $w$, or I recalibrate on data with the natural class rate.

### 3. Adam internals

**One-breath answer:** Adam keeps a running mean of gradients and a running mean of squared gradients for each parameter. The first moment smooths the direction, and the second moment scales the step for each coordinate. Both start at zero, so Adam divides by a correction factor to remove the early bias.

**Math:** With gradient $g_t$, all operations are per coordinate.

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1)\,g_t, \qquad v_t = \beta_2 v_{t-1} + (1-\beta_2)\,g_t^2
$$

$$
\hat m_t = \frac{m_t}{1-\beta_1^t}, \qquad \hat v_t = \frac{v_t}{1-\beta_2^t}
$$

$$
\theta_t = \theta_{t-1} - \alpha\,\frac{\hat m_t}{\sqrt{\hat v_t} + \epsilon}
$$

The usual defaults are $\alpha = 10^{-3}$, $\beta_1 = 0.9$, $\beta_2 = 0.999$ and $\epsilon = 10^{-8}$.

**Why the correction has this form:** Unroll the recursion from $m_0 = 0$ and assume that the mean gradient stays constant.

$$
\mathbb{E}[m_t] = (1-\beta_1)\sum_{i=1}^{t}\beta_1^{t-i}\,\mathbb{E}[g] = (1-\beta_1^t)\,\mathbb{E}[g]
$$

Dividing by $1-\beta_1^t$ removes the bias. The same steps work for $v_t$.

**Worked check at step 1:** The corrected values are $\hat m_1 = g$ and $\hat v_1 = g^2$, so the step size is about $\alpha$ for any gradient size. Without correction, the ratio is $0.1g / \sqrt{0.001g^2}$, so the first step is about $3.16\alpha$. The uncorrected early steps are therefore too large.

**Intuition:** The ratio $\hat m / \sqrt{\hat v}$ acts like a signal-to-noise ratio. A coordinate with a steady gradient moves by about $\alpha$. A coordinate whose gradient keeps changing sign moves very little.

**Next follow-up:** How does AdamW differ from Adam with L2 regularization?

**Answer:** With L2, the term $\lambda\theta$ enters the gradient, so Adam divides it by $\sqrt{\hat v}$. Weights with large gradients then get less decay. AdamW applies the decay directly to the weight, so every weight shrinks at the same relative rate.

$$
\theta_t = \theta_{t-1} - \alpha\left(\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon} + \lambda\,\theta_{t-1}\right)
$$

**Second follow-up:** What does Adam cost, and when would you use SGD?

**Answer:** Adam stores two extra values per parameter, and in 32-bit precision that is 8 bytes per parameter. SGD with momentum stores one. SGD with momentum is still a strong choice for convolutional image models, where it often generalizes as well or better. Adam is the usual choice for Transformers and sparse features. I would tune both before I claim that one wins.

**Third follow-up:** Can Adam fail to converge?

**Answer:** Yes. There are convex examples where rare large gradients are forgotten too fast, so the effective step grows at the wrong time. AMSGrad fixes this by using the running maximum of $v_t$. In practice, warmup, decay and a larger $\epsilon$ are the more common fixes.

### 4. Output calibration

**One-breath answer:** A model is calibrated when events that it scores at 0.8 happen about 80% of the time. I check it with a reliability diagram, expected calibration error and log loss. I fix it after training with temperature scaling, Platt scaling or isotonic regression on held-out data.

**Math:** Perfect calibration means the following.

$$
P(Y = 1 \mid \hat p(X) = p) = p \quad \text{for all } p
$$

Expected calibration error compares accuracy and confidence in $M$ bins.

$$
\mathrm{ECE} = \sum_{m=1}^{M} \frac{|B_m|}{n}\,\big|\mathrm{acc}(B_m) - \mathrm{conf}(B_m)\big|
$$

Temperature scaling fits one number $T > 0$ on validation log loss.

$$
p_k = \frac{\exp(z_k/T)}{\sum_j \exp(z_j/T)}
$$

| Method | Parameters | When I use it |
|---|---|---|
| Temperature scaling | 1 | a multi-class network, because it never changes the top class |
| Platt scaling | 2 | a binary score with little validation data |
| Isotonic regression | a step function | plenty of validation data and a curve of unknown shape |

**Intuition:** AUC asks whether the order is right. Calibration asks whether the numbers are right. Any strictly increasing map keeps the AUC, so a model can rank perfectly and still give wrong probabilities.

**When it matters:** Ads bidding multiplies a predicted rate by a value, so a wrong rate gives a wrong bid. A feed score that adds several predicted actions has the same need. Pure ranking by one score needs only the order.

**Next follow-up:** You trained on all positives and only a fraction $w$ of the negatives. How do you correct the output?

**Answer:** Sampling keeps a fraction $w$ of the negatives, so the odds that the model learns are $1/w$ times the true odds. I multiply the predicted odds by $w$.

$$
q = \frac{p}{p + (1-p)/w}
$$

For $p = 0.2$ and $w = 0.1$, this gives $q = 0.2/8.2 \approx 0.024$.

**Second follow-up:** What is wrong with ECE?

**Answer:** It depends on the number of bins, and it can hide errors that cancel inside a bin. A model that always predicts the base rate has an ECE near zero but is useless. I report log loss or the Brier score next to it, and I check calibration inside important segments.

**Third follow-up:** Does calibration survive a change in the data?

**Answer:** It often does not. I monitor the ratio of the mean prediction to the observed rate over time and by segment. I refit the calibration layer on recent data more often than I retrain the model.

## Part B: Training basics

### 5. Gradient descent and the learning rate

**One-breath answer:** Gradient descent moves the parameters a small step against the gradient, which is the direction of steepest local decrease. The learning rate sets the step length. If it is too large, the loss oscillates or diverges, and if it is too small, training is slow.

**Math:**

$$
\theta_{t+1} = \theta_t - \eta\,\nabla L(\theta_t)
$$

If the gradient is Lipschitz with constant $\beta$, the descent lemma holds.

$$
L(\theta_{t+1}) \le L(\theta_t) - \eta\left(1 - \frac{\beta\eta}{2}\right)\|\nabla L(\theta_t)\|^2
$$

The loss therefore falls whenever $0 < \eta < 2/\beta$ and the gradient is not zero.

**Worked check on a quadratic:** For $L(\theta) = \frac{1}{2}\lambda\theta^2$, each step multiplies $\theta$ by $1 - \eta\lambda$. With $\lambda = 10$, a rate of 0.05 gives a factor of 0.5 and converges. A rate of 0.25 gives a factor of $-1.5$ and diverges.

**Intuition:** The steepest direction limits the step, and the flattest direction then moves slowly. The ratio of largest to smallest curvature is the condition number $\kappa$. With the best fixed step, the error shrinks by $(\kappa-1)/(\kappa+1)$ per step.

**Next follow-up:** How do you choose and schedule the learning rate?

**Answer:** I run a short sweep on a log scale and take a value somewhat below the point where the loss becomes unstable. I then use a short warmup and a cosine or linear decay. Warmup helps because early curvature is high and Adam's second moment is still noisy. Decay helps because a constant rate leaves the parameters moving around the minimum.

**Second follow-up:** Why does momentum help?

**Answer:** Momentum averages past gradients. The components that flip sign across a narrow valley cancel, and the components along the valley add up. On a quadratic it improves the dependence from $\kappa$ to $\sqrt{\kappa}$.

**Third follow-up:** Does stochastic gradient descent still converge?

**Answer:** The mini-batch gradient is unbiased, so the steps are right on average. With a constant rate, the iterates reach a region around a minimum whose size grows with $\eta$. The classic conditions for exact convergence are $\sum_t \eta_t = \infty$ and $\sum_t \eta_t^2 < \infty$.

### 6. Backpropagation

**One-breath answer:** Backpropagation computes the gradient of one scalar loss with respect to every parameter by applying the chain rule from the output to the input. It reuses each intermediate result, so the whole gradient costs only a small constant times one forward pass. The optimizer then uses that gradient, so backpropagation itself does not update any weights.

**Math:** For layers $z_l = W_l a_{l-1} + b_l$ and $a_l = \phi(z_l)$, define $\delta_l = \partial L / \partial z_l$.

$$
\delta_l = \big(W_{l+1}^\top \delta_{l+1}\big) \odot \phi'(z_l)
$$

$$
\frac{\partial L}{\partial W_l} = \delta_l\,a_{l-1}^\top, \qquad \frac{\partial L}{\partial b_l} = \delta_l
$$

For softmax with cross-entropy, the first error is $\delta_{\text{out}} = p - y$.

**Worked example:** Let $x = 2$, $w_1 = 0.5$, $w_2 = 3$, $y = 1$, and $L = \frac{1}{2}(w_2\,\mathrm{ReLU}(w_1 x) - y)^2$.

1. The forward pass gives $z = 1$, $a = 1$, $\hat y = 3$ and $L = 2$.
2. The output error is $\partial L/\partial \hat y = 2$.
3. The second weight gets $\partial L/\partial w_2 = 2 \cdot a = 2$.
4. The hidden error is $2 \cdot w_2 \cdot 1 = 6$.
5. The first weight gets $\partial L/\partial w_1 = 6 \cdot x = 12$.

**Intuition:** Each layer receives one message, which says how the loss changes when its output changes. The layer turns that message into its own weight gradient and passes a new message back.

**Next follow-up:** Why do we use reverse mode and not forward mode?

**Answer:** Forward mode needs one pass per input direction, so a model with a million parameters needs a million passes. Reverse mode needs one pass per output, and the loss is a single number. The price is memory, because the forward activations must be stored until the backward pass uses them.

**Second follow-up:** How do you cut that memory?

**Answer:** Gradient checkpointing stores only some activations and recomputes the others. With checkpoints every $\sqrt{D}$ layers in a network of depth $D$, activation memory falls from $O(D)$ to $O(\sqrt{D})$ for about one extra forward pass.

**Third follow-up:** Why do gradients vanish or explode?

**Answer:** The backward pass multiplies many Jacobians. If their typical norm is below 1, the product shrinks exponentially with depth, and above 1 it grows. Residual connections add an identity path, normalization and careful initialization keep the scale near 1, and clipping limits explosions.

### 7. Underfitting against overfitting

**One-breath answer:** An underfit model has high error on both training and validation data. An overfit model has low training error and a much higher validation error. I read the two curves, compare the training error with an achievable target, and then change capacity, data or regularization.

**Math:** For squared error with $y = f(x) + \varepsilon$ and noise variance $\sigma^2$, the expected test error splits into three parts.

$$
\mathbb{E}\big[(y - \hat f(x))^2\big] = \big(f(x) - \mathbb{E}\hat f(x)\big)^2 + \mathrm{Var}\big(\hat f(x)\big) + \sigma^2
$$

The parts are squared bias, variance and noise. Underfitting is mostly bias, and overfitting is mostly variance.

| Curves | Diagnosis | First actions |
|---|---|---|
| Both losses are high and close together | underfitting | train longer, raise capacity, add features, reduce regularization |
| Training falls while validation rises | overfitting | get more data, augment, regularize, stop early |
| Both are low and close together | good fit | check the test set and the data slices |
| Validation is much better than training | suspicious setup | check dropout, augmentation, leakage and split difficulty |
| Training is low and validation is high from the start | mismatch or a bug | check distribution shift and preprocessing |

**Intuition:** An underfit student did not learn the material. An overfit student memorized the answers to the practice exam.

**Next follow-up:** Validation loss rises while validation accuracy still improves. What is happening?

**Answer:** The model is becoming overconfident. A few wrong examples get very confident scores and raise the log loss, while the top class still improves on others. I would stop by the metric that the product uses, and I would apply temperature scaling if the probabilities matter.

**Second follow-up:** Do very large networks break the bias and variance picture?

**Answer:** The decomposition still holds, but the simple U-shaped curve may not. Test error can peak near the point where the model just fits the training data and then fall again as the model grows. This is called double descent, so parameter count alone is a poor measure of capacity.

**Third follow-up:** How do L1 and L2 regularization differ?

**Answer:** L2 shrinks all weights and matches a Gaussian prior. L1 pushes some weights to exactly zero and matches a Laplace prior, so it also selects features.

### 8. Batch size and its link to the learning rate

**One-breath answer:** The batch size sets how noisy each gradient is and how well the hardware is used. A larger batch gives a cleaner gradient, so it can use a larger learning rate, but the benefit stops growing past some size. I choose the largest batch that still reduces the time to reach the target quality.

**Math:** For independent examples with per-example gradient covariance $\Sigma$, the mini-batch gradient has this covariance.

$$
\mathrm{Cov}(g_B) = \frac{\Sigma}{B}
$$

The noise therefore has a standard deviation that falls as $1/\sqrt{B}$. For SGD, the noise level in training depends mainly on the ratio $\eta/B$.

**How they interact:** For SGD, the linear rule multiplies the learning rate by $k$ when the batch grows by $k$. One large step then covers about the same distance as $k$ small steps, as long as the gradient changes little across them. For Adam, a square root rule is a common starting point, because the update is already normalized. Both are heuristics, so I add warmup and tune around the suggested value.

**Worked example:** A batch grows from 256 to 1,024, so $k = 4$. SGD at 0.1 moves to 0.4 with warmup. Adam at 0.001 moves to about 0.002.

**Intuition:** Averaging 4 times more examples only halves the noise. Past the point where noise is small, extra examples repeat what the batch already says.

**Next follow-up:** Do small batches generalize better?

**Answer:** Small-batch noise can act as a mild regularizer, and some studies link it to flatter minima. Much of the reported gap shrinks when the large-batch run gets a tuned learning rate, warmup and enough steps. I would compare runs at equal tuning effort before I blame the batch size.

**Second follow-up:** The batch does not fit in memory. What do you do?

**Answer:** Gradient accumulation sums gradients over several micro-batches before one update. It matches a large batch when the loss is averaged correctly and no layer depends on batch statistics. Batch normalization still sees only the micro-batch, so I would use layer or group normalization. In-batch contrastive losses also differ, because they see fewer negatives.

## Part C: Probability

### 9. Common distributions

**One-breath answer:** I choose a distribution from the process that makes the data. Sums of many small independent effects tend to be normal, and counts of rare independent events in a fixed window tend to be Poisson. The waiting time between those events is exponential.

**Math:**

$$
f(x) = \frac{1}{\sqrt{2\pi\sigma^2}}\exp\left(-\frac{(x-\mu)^2}{2\sigma^2}\right), \qquad P(N = k) = \frac{\lambda^k e^{-\lambda}}{k!}
$$

| Distribution | Mean | Variance | Models |
|---|---|---|---|
| Bernoulli($p$) | $p$ | $p(1-p)$ | one click or no click |
| Binomial($n,p$) | $np$ | $np(1-p)$ | clicks in $n$ independent views |
| Geometric($p$), counting trials | $1/p$ | $(1-p)/p^2$ | trials up to the first success |
| Poisson($\lambda$) | $\lambda$ | $\lambda$ | events in a fixed window |
| Exponential($\lambda$) | $1/\lambda$ | $1/\lambda^2$ | time to the next event |
| Gamma($k$, rate $\lambda$) | $k/\lambda$ | $k/\lambda^2$ | time to the $k$-th event |
| Normal($\mu,\sigma^2$) | $\mu$ | $\sigma^2$ | averages and measurement noise |
| Uniform($a,b$) | $(a+b)/2$ | $(b-a)^2/12$ | no preference inside a range |
| Beta($a,b$) | $a/(a+b)$ | $\frac{ab}{(a+b)^2(a+b+1)}$ | belief about an unknown rate |

**Facts to know about the normal:** About 68%, 95% and 99.7% of the mass lies within 1, 2 and 3 standard deviations. Sums of independent normals are normal, and the means and variances add. For jointly normal variables, zero correlation implies independence.

**Facts to know about the Poisson:** It is the limit of Binomial($n, \lambda/n$) as $n$ grows. Sums of independent Poissons are Poisson with the rates added. If each event is kept with probability $p$, the kept count is Poisson with mean $p\lambda$.

**Worked example:** A page gets 3 messages per hour on average. The chance of an empty hour is $e^{-3} \approx 0.050$. The chance of two empty hours in a row is $e^{-6} \approx 0.0025$.

**Intuition:** The Poisson describes many independent chances that are each very unlikely. The normal describes many small effects that add up.

**Next follow-up:** Your count data has a variance far above its mean. What do you do?

**Answer:** The Poisson forces the variance to equal the mean, so it does not fit. The usual cause is that the rate differs between users. If the rate follows a gamma distribution, the count is negative binomial, with variance $\mu + \mu^2/r$. If there are too many zeros, I consider a zero-inflated model.

**Second follow-up:** Derive the maximum likelihood estimate of the Poisson rate.

**Answer:** The log-likelihood is $\sum_i (x_i\log\lambda - \lambda)$ plus a constant. Its derivative is $\sum_i x_i/\lambda - n$, and setting it to zero gives $\hat\lambda = \bar x$.

### 10. Probability theory

**One-breath answer:** Most questions reduce to a few tools, which are conditioning, linearity of expectation, Bayes' rule and the limit theorems. I first define the random variables, then look for symmetry or a first step to condition on. I finish by checking a small case.

**Math:**

$$
P(A \mid B) = \frac{P(B \mid A)\,P(A)}{P(B)}, \qquad \mathbb{E}[X] = \mathbb{E}\big[\mathbb{E}[X \mid Y]\big]
$$

$$
\mathrm{Var}(X) = \mathbb{E}[\mathrm{Var}(X \mid Y)] + \mathrm{Var}(\mathbb{E}[X \mid Y])
$$

The law of large numbers says that the sample mean converges to $\mu$ when the mean exists. The central limit theorem describes the error around it for independent, identically distributed samples with finite variance.

$$
\sqrt{n}\,(\bar X_n - \mu) \xrightarrow{d} \mathcal{N}(0, \sigma^2)
$$

**Worked drills:**

1. **Bayes:** A fake account detector catches 95% of fakes and wrongly flags 5% of real accounts, and 1% of accounts are fake. The chance that a flagged account is fake is $0.0095/(0.0095 + 0.0495) \approx 0.161$. The low base rate drives this result.
2. **Two heads in a row:** Let $E$ be the expected number of fair tosses and $E_H$ the expected number left after one head. Then $E = 1 + \frac{1}{2}E_H + \frac{1}{2}E$ and $E_H = 1 + \frac{1}{2}E$, so $E = 6$. A head followed by a tail takes only 4 tosses on average.
3. **Coupon collector:** Seeing all $n$ faces takes $n\sum_{i=1}^{n} 1/i$ rolls on average. A six-sided die needs 14.7 rolls.
4. **Maximum of uniforms:** For $n$ independent Uniform(0,1) draws, $P(\max \le x) = x^n$, so the mean of the maximum is $n/(n+1)$.
5. **Uniform sum above 1:** Let $N$ be the number of draws until the sum passes 1. Then $P(N > n) = 1/n!$, so $\mathbb{E}[N] = \sum_{n \ge 0} 1/n! = e$.
6. **Fixed points:** If $n$ badges are returned at random, each person gets their own with probability $1/n$. Linearity gives an expected count of 1 for every $n$, although the events are dependent.

**Intuition:** Linearity of expectation works without independence, so it removes most of the difficulty in counting problems. Conditioning on the first step turns a long process into a small equation.

**Next follow-up:** Does zero correlation imply independence?

**Answer:** It does not in general. Let $X$ be standard normal and $Y = X^2$. The covariance is $\mathbb{E}[X^3] = 0$, but $X$ determines $Y$ completely.

**Second follow-up:** When does the central limit theorem fail or mislead?

**Answer:** The standard version needs finite variance, so a Cauchy average never settles down. With heavy tails and finite variance it still holds, but it needs far more samples. Strong dependence between samples also breaks the usual standard error, for example when one user contributes many rows.

**Third follow-up:** How do you bound a tail with few assumptions?

**Answer:** Markov's inequality gives $P(X \ge a) \le \mathbb{E}[X]/a$ for a nonnegative variable. Chebyshev's gives $P(|X-\mu| \ge k\sigma) \le 1/k^2$. For independent values in $[0,1]$, Hoeffding's gives $P(|\bar X - \mu| \ge t) \le 2e^{-2nt^2}$, which is exponentially smaller.

### 11. Stochastic processes

**One-breath answer:** A stochastic process is a family of random variables indexed by time. The main ones for an interview are the Markov chain, the random walk, the martingale, the Poisson process and Brownian motion. I solve most questions with first-step equations, a stationary distribution or a martingale.

#### 11a. Markov chains

**Math:** The next state depends only on the current state. A stationary distribution satisfies $\pi = \pi P$ with $\sum_i \pi_i = 1$. A finite chain that is irreducible has exactly one, and it converges to it from any start if it is also aperiodic. The mean return time to state $i$ is $1/\pi_i$.

**Worked example:** An active member becomes inactive with probability 0.2 per week, and an inactive member returns with probability 0.1. Balance gives $0.2\,\pi_A = 0.1\,\pi_I$, so $\pi_A = 1/3$. In the long run, one third of members are active.

**Intuition:** At balance, the flow into each state equals the flow out.

**Next follow-up:** Where does ML use this?

**Answer:** Markov chain Monte Carlo builds a chain whose stationary distribution is the target posterior. PageRank is the stationary distribution of a random surfer, and the random jump makes the chain irreducible and aperiodic. A Markov decision process adds actions and rewards.

#### 11b. Random walks and martingales

**Math:** A martingale satisfies $\mathbb{E}[M_{t+1} \mid \mathcal{F}_t] = M_t$ with finite expected absolute value. The optional stopping theorem says that $\mathbb{E}[M_\tau] = \mathbb{E}[M_0]$ under conditions such as a bounded stopping time, or a bounded process with $\tau$ finite almost surely.

**Worked example:** A fair walk starts at $i$ and stops at 0 or $N$. The position is a martingale, so $i = N \cdot P(\text{reach } N)$, which gives $i/N$. For $i = 3$ and $N = 10$, the chance is 0.3. The process $S_t^2 - t$ is also a martingale, so the expected duration is $i(N-i) = 21$ steps.

For a biased walk with up probability $p$ and $r = (1-p)/p \ne 1$, the martingale $r^{S_t}$ gives the answer.

$$
P(\text{reach } N) = \frac{1 - r^i}{1 - r^N}
$$

**Intuition:** A martingale is a fair game, and no stopping rule that meets the conditions can change its expected value.

**Next follow-up:** Why does the doubling strategy not beat a fair game?

**Answer:** It wins 1 unit with certainty only if the player has unlimited money and time. The losses before the win are unbounded, so optional stopping does not apply. With any finite limit, rare large losses exactly offset the frequent small wins.

#### 11c. The Poisson process

**Math:** Counts in disjoint windows are independent, and $N(t) \sim \mathrm{Poisson}(\lambda t)$. The gaps are independent Exponential($\lambda$) variables, because $P(T > t) = P(N(t) = 0) = e^{-\lambda t}$.

**Worked example:** Messages arrive at 2 per minute and alerts arrive at 1 per minute, independently. The merged stream has rate 3. The next event is a message with probability $2/3$, and the mean wait for any event is $1/3$ of a minute.

**Intuition:** The process has no memory, so the time already waited says nothing about the time still to wait.

**Next follow-up:** Buses arrive as a Poisson process with a mean gap of 10 minutes. You arrive at a random time. How long do you wait?

**Answer:** You wait 10 minutes on average, because the exponential has no memory. The gap that you land in has a mean of 20 minutes, since long gaps cover more of the timeline. This is the inspection paradox.

#### 11d. Brownian motion and diffusion

**Math:** Brownian motion starts at 0, has continuous paths and independent increments, and $W_t - W_s \sim \mathcal{N}(0, t-s)$ for $s < t$. Its covariance is $\mathrm{Cov}(W_s, W_t) = \min(s,t)$. The reflection principle gives $P(\max_{s \le t} W_s \ge a) = 2P(W_t \ge a)$ for $a > 0$. For a smooth function, Ito's lemma adds a second-order term.

$$
df(W_t) = f'(W_t)\,dW_t + \frac{1}{2} f''(W_t)\,dt
$$

For $f(w) = w^2$, this gives $d(W_t^2) = 2W_t\,dW_t + dt$, so $W_t^2 - t$ is a martingale.

**Intuition:** Brownian motion is the limit of a random walk with tiny, fast steps. Its typical distance grows as $\sqrt{t}$, and the extra Ito term appears because $(dW)^2$ behaves like $dt$.

**Next follow-up:** How does this connect to diffusion models?

**Answer:** The forward process slowly shrinks the data and adds Gaussian noise. In continuous time, the variance-preserving form is $dx = -\frac{1}{2}\beta(t)\,x\,dt + \sqrt{\beta(t)}\,dW$. The reverse process needs the score $\nabla_x \log p_t(x)$, and the network learns that score by predicting the added noise.

## Part D: Transformers and inference in brief

The full version is in l076 (transformer_inference_oral).

### 12. Cost of self-attention

**One-breath answer:** For sequence length $n$ and hidden size $d$, one attention layer takes $O(n^2 d + n d^2)$ time. The first term is the pairwise scores, and the second is the projections. The score matrices take $O(n^2)$ memory per head if they are stored, so one layer with $h$ heads needs $O(hn^2 + nd)$ memory.

**Math:** The queries and keys are $n \times d_k$ with $d_k = d/h$. The product $QK^\top$ costs $n^2 d_k$ per head, so all $h$ heads cost $n^2 d$. The four projections with $d \times d$ weights cost $O(nd^2)$, and so does the feed-forward layer.

**Intuition:** Every token compares itself with every other token, so doubling the length makes the comparison work four times larger.

**Next follow-up:** Which term dominates?

**Answer:** The projections and the feed-forward layer dominate while $n$ is well below $d$. The attention scores dominate for long inputs, once $n$ is well above $d$.

### 13. Grouped-query attention and FlashAttention

**One-breath answer:** Grouped-query attention lets several query heads share one key and value head, so the cache is smaller and each decoding step reads less memory. FlashAttention computes exact attention in tiles that fit in fast memory, so it never writes the full score matrix. The first changes the model, and the second changes only the implementation.

**Math:** The key and value cache holds this many bytes for one sequence.

$$
\text{bytes} = 2 \cdot L \cdot n \cdot h_{kv} \cdot d_{head} \cdot \text{bytes per value}
$$

With $L = 32$ layers, $n = 8192$ tokens, 32 heads of size 128 and 16-bit values, the cache takes 4 GiB. With 8 key and value heads, it takes 1 GiB.

**Intuition:** Decoding is usually limited by how fast memory is read, so a smaller cache helps directly. FlashAttention does about the same amount of arithmetic, but it moves far less data to and from slow memory.

**Next follow-up:** Where does FlashAttention help most, and what else cuts inference cost?

**Answer:** It helps most in training and in the prompt phase, where the full $n \times n$ scores are computed. A decoding step has one query, so the gain is smaller there. Other methods are weight quantization, continuous batching, prefix caching and speculative decoding.

### 14. Tokenizers

**One-breath answer:** A tokenizer maps text to integer ids from a fixed vocabulary, usually with subword units. Byte pair encoding starts from bytes or characters and repeatedly merges the most frequent adjacent pair. A larger vocabulary shortens the sequence but enlarges the embedding and output layers.

**Math:** The embedding table holds $V \cdot d$ weights. Attention work scales with $n^2$, so a tokenizer that shortens text by 20% cuts the pairwise term to $0.8^2 = 0.64$ of its cost.

**Intuition:** Common words get one token and rare words are built from pieces. A byte-level vocabulary can encode any text, but a character-level one can still meet an unknown character.

**Next follow-up:** What goes wrong with tokenizers?

**Answer:** Numbers can split in uneven ways, which hurts arithmetic. Languages that were rare in the tokenizer's training data use more tokens, so they cost more and fill the context faster. Changing the tokenizer changes the meaning of every id, so the embeddings must be retrained or remapped.

## Rapid-fire questions

1. **What is the derivative of the sigmoid?** It is $\sigma(x)(1-\sigma(x))$, and its maximum is 0.25 at $x = 0$.
2. **What is the gradient of softmax cross-entropy with respect to the logits?** It is $p - y$, the predicted probabilities minus the one-hot target.
3. **What does $\epsilon$ do in Adam?** It prevents division by zero and limits the step when $\hat v$ is tiny.
4. **What is Adam with $\beta_1 = 0$ and no bias correction?** It is RMSProp, up to where $\epsilon$ is placed.
5. **Which initialization suits ReLU?** He initialization does, with weight variance $2/\text{fan-in}$, because ReLU zeroes about half of the signal.
6. **Why can we not initialize all weights to zero?** All units in a layer would get the same gradient and stay identical.
7. **What does temperature $T > 1$ do?** It flattens the probabilities and lowers the confidence, and the top class stays the same.
8. **Does calibration change AUC?** A strictly increasing map does not change it. Isotonic regression can create ties, so it can change AUC slightly.
9. **What does dropout do at test time?** It is off. With inverted dropout, the scaling by $1/(1-p)$ already happened in training.
10. **What is the difference between batch and layer normalization?** Batch normalization uses statistics across examples, and layer normalization uses statistics across features of one example.
11. **What is the first test for a new training loop?** The model should overfit one small batch. If it cannot, there is probably a bug.
12. **What does gradient clipping by norm preserve?** It preserves the direction and limits the length.
13. **What is KL divergence, and is it symmetric?** It is $\sum_x p(x)\log\frac{p(x)}{q(x)}$. It is nonnegative and not symmetric.
14. **How do cross-entropy and KL relate?** Cross-entropy equals the entropy of $p$ plus $\mathrm{KL}(p\|q)$. Minimizing either over $q$ gives the same answer.
15. **What is perplexity?** It is the exponential of the average cross-entropy per token in nats.
16. **What is the variance of a mean of $n$ independent samples?** It is $\sigma^2/n$.
17. **What is the variance of a sum of two variables?** It is $\mathrm{Var}(X) + \mathrm{Var}(Y) + 2\,\mathrm{Cov}(X,Y)$.
18. **Which distributions have no memory?** The exponential is the only continuous one, and the geometric is the only discrete one on the positive integers.
19. **What is the conjugate prior for a Bernoulli rate?** It is the beta. After $s$ successes and $f$ failures, Beta($a,b$) becomes Beta($a+s, b+f$).
20. **What is the minimum of independent exponentials?** It is exponential, and its rate is the sum of the rates.
21. **You see zero events in $n$ trials. What is an upper bound on the rate?** The rule of three gives about $3/n$ at 95% confidence.
22. **Does a simple symmetric random walk return to the start?** It returns with probability 1 in one and two dimensions, but not in three or more. In one and two dimensions, the expected return time is infinite.
23. **What does Little's law say?** The mean number in a stable system equals the arrival rate times the mean time in the system, $L = \lambda W$.
24. **What is a p-value?** It is the probability, under the null hypothesis, of a result at least as extreme as the one observed. It is not the probability that the null is true.
25. **What does a confidence interval mean?** If the experiment were repeated, 95% of such intervals would contain the true value.

## Common mistakes

- Preparing only language model topics leaves gaps, because some onsites are mostly probability.
- Writing Adam without bias correction, or placing the square root on the wrong moment, is a visible error.
- Saying that backpropagation updates the weights confuses the gradient with the optimizer.
- Saying that FlashAttention approximates attention is wrong, because its result is exact.
- Giving a five minute first answer in a phone screen takes time away from the coding problem.
