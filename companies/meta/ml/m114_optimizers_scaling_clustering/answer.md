# m114 answer bank: optimizers, scaling laws, k-means and mixtures

**How to use this file:** Say the one-breath answer first and then stop. Give the math only when the interviewer asks for it or when you have a board. The published scaling law constants below are quoted from memory of the papers, so say "about" when you use them.

## Plan for the 45 minutes

1. Open each topic with one sentence that states the objective.
2. Give the update rule and one reason that it works.
3. Name one failure and its fix before the interviewer asks.
4. Link the idea to language model training only when the link is direct.

## Whiteboard table: optimizers

Here $g_t$ is the minibatch gradient, $\eta$ is the learning rate, and all vector operations are per coordinate.

| Method | Update | Strength | Failure and fix |
|---|---|---|---|
| SGD | $\theta \leftarrow \theta - \eta g_t$ | It needs no extra memory and often generalizes well in vision. | It is slow on badly scaled losses. Normalize the inputs, add momentum or tune the schedule. |
| Momentum | $v \leftarrow \beta v + g_t$, $\theta \leftarrow \theta - \eta v$ | It is faster along directions where gradients agree. | It overshoots when $\eta$ or $\beta$ is high. Lower one of them. |
| AdaGrad | $s \leftarrow s + g_t^2$, step $\eta g_t/(\sqrt{s}+\epsilon)$ | It suits sparse features. | The sum only grows, so the step shrinks toward zero. Use a moving average. |
| RMSProp | $s \leftarrow \beta_2 s + (1-\beta_2) g_t^2$, same step | It handles gradient scales that change over time. | It has no bias correction in its basic form. Use Adam. |
| Adam | $\eta\,\hat m/(\sqrt{\hat v}+\epsilon)$ | It needs little tuning and suits transformers. | It stores two extra values per parameter, and L2 decay works poorly with it. Use AdamW for the decay. |
| AdamW | Adam step plus $-\eta\lambda\theta$ | Its weight decay is independent of the gradient scale. | It can be unstable early in training. Use warmup and gradient clipping. |

## Part 1: optimizers

### 1.1 Stochastic gradient descent

**One breath:** SGD moves the parameters against a gradient estimated on a small batch. The estimate is unbiased but noisy, so each step is cheap and the learning rate must fall if you want exact convergence.

**Math:** The batch gradient has the right mean, and its variance falls with batch size $B$ when examples are drawn independently.

$$
\theta_{t+1} = \theta_t - \eta_t\, g_t, \qquad \mathbb{E}[g_t] = \nabla L(\theta_t), \qquad \mathrm{Var}[g_t] \approx \frac{\sigma^2}{B}
$$

The classic conditions for convergence are $\sum_t \eta_t = \infty$ and $\sum_t \eta_t^2 < \infty$.

**Intuition:** The first condition lets the steps travel any distance. The second condition makes the total noise finite. A constant learning rate leaves the parameters moving around inside a region near the minimum.

**Next follow-up:** What happens when you make the batch larger?

**Answer:** The noise variance falls as $1/B$, so you can raise the learning rate. A common rule for SGD scales $\eta$ linearly with $B$, and a common rule for Adam scales it with $\sqrt{B}$. Both rules fail past a critical batch size, because the gradient is already accurate there and more examples add little.

### 1.2 Momentum and when it helps

**One breath:** Momentum keeps a decaying sum of past gradients and steps along that sum. It helps when the loss is much steeper in some directions than in others, because the steep directions cancel and the shallow direction adds up.

**Math:** The heavy-ball form is below.

$$
v_t = \beta v_{t-1} + g_t, \qquad \theta_{t+1} = \theta_t - \eta v_t
$$

If the gradient is constant, then $v$ approaches $g/(1-\beta)$. With $\beta = 0.9$ the effective step is 10 times larger. For a quadratic with condition number $\kappa$, the best error factors per step are as follows.

$$
\rho_{\text{GD}} = \frac{\kappa-1}{\kappa+1}, \qquad \rho_{\text{momentum}} = \frac{\sqrt{\kappa}-1}{\sqrt{\kappa}+1}
$$

**Worked example E1:** With $\kappa = 100$ the factors are 0.980 and 0.818. An error reduction of 1e-6 takes about 691 steps for gradient descent and about 69 steps for momentum, by the asymptotic rate.

**Intuition:** Think of a long narrow valley. Plain gradient descent bounces between the walls and creeps along the floor. The averaged gradient removes most of the bouncing and keeps the motion along the floor.

**Next follow-up:** When does momentum fail to help?

**Answer:** It helps little when the loss is well conditioned. It also helps little when gradient noise dominates, because then it behaves much like SGD with learning rate $\eta/(1-\beta)$. It can hurt when the learning rate is already near the stability limit, because it overshoots and oscillates. When you change $\beta$, retune $\eta$.

### 1.3 Nesterov momentum

**One breath:** Nesterov momentum measures the gradient at the point where the velocity is about to take you. This early look corrects an overshoot one step sooner.

**Math:** In this form the velocity already contains the learning rate.

$$
v_t = \beta v_{t-1} + \eta \nabla L(\theta_t - \beta v_{t-1}), \qquad \theta_{t+1} = \theta_t - v_t
$$

For smooth convex losses with exact gradients, the accelerated method has error $O(1/t^2)$, and gradient descent has $O(1/t)$.

**Intuition:** Heavy ball checks the slope where it stands. Nesterov checks the slope where it is going to land.

**Next follow-up:** Does the better rate carry over to deep networks?

**Answer:** There is no such guarantee, because the loss is not convex and the gradients are noisy. In practice the gain is usually small, and the learning rate schedule matters more.

### 1.4 Adaptive methods: AdaGrad and RMSProp

**One breath:** An adaptive method divides each coordinate's step by a running size of its own past gradients. A parameter with small or rare gradients therefore gets a larger effective learning rate.

**Math:** The two methods differ only in how they accumulate squared gradients.

$$
\text{AdaGrad: } s_t = s_{t-1} + g_t^2, \qquad \text{RMSProp: } s_t = \beta_2 s_{t-1} + (1-\beta_2) g_t^2
$$

$$
\theta_{t+1} = \theta_t - \frac{\eta}{\sqrt{s_t}+\epsilon}\, g_t
$$

**Intuition:** This is a diagonal preconditioner, which means that it rescales each axis separately. It fixes a bad scale along the axes, but it cannot fix a narrow valley that runs diagonally.

**Next follow-up:** Is $\sqrt{s_t}$ an estimate of curvature?

**Answer:** It is not one in general. It measures gradient size, and that can be large from noise as well as from curvature. The squared gradient relates to the diagonal of the empirical Fisher matrix, which matches the Hessian only under strong conditions. Full matrix ideas such as Shampoo capture relations between coordinates at a higher cost.

### 1.5 Adam and bias correction

**One breath:** Adam combines momentum on the gradient with RMSProp scaling. It then corrects both averages because they start at zero and are too small early on.

**Math:** The usual defaults are $\beta_1 = 0.9$, $\beta_2 = 0.999$ and $\epsilon = 10^{-8}$.

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1) g_t, \qquad v_t = \beta_2 v_{t-1} + (1-\beta_2) g_t^2
$$

$$
\hat m_t = \frac{m_t}{1-\beta_1^t}, \qquad \hat v_t = \frac{v_t}{1-\beta_2^t}, \qquad \theta_{t+1} = \theta_t - \eta\, \frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}
$$

The correction follows from unrolling the average. If the gradient distribution is stationary, then the expected value of $m_t$ is as follows.

$$
\mathbb{E}[m_t] = (1-\beta_1)\sum_{i=1}^{t} \beta_1^{t-i}\, \mathbb{E}[g_i] = (1-\beta_1^t)\,\mathbb{E}[g]
$$

**Worked example E2:** With gradients 100 and 0.01, the first corrected step is about $\eta$ for both parameters. Without correction, the first step is $0.1/\sqrt{0.001} \approx 3.16$ times $\eta$, which is too large. The second uncorrected step is about 4.25 times $\eta$.

**Intuition:** The ratio $\hat m/\sqrt{\hat v}$ behaves like a signal-to-noise ratio. It is near 1 in size when gradients agree and near 0 when their signs keep changing. The learning rate therefore roughly caps the movement per step.

**Next follow-up:** Can Adam fail to converge?

**Answer:** Yes. There are simple convex problems where rare large gradients are forgotten too fast, and Adam then moves the wrong way on average. AMSGrad fixes the proof by using the maximum of past $\hat v$ values. In practice, people more often use a learning rate decay, a larger $\beta_2$ or a larger $\epsilon$.

### 1.6 AdamW and decoupled weight decay

**One breath:** AdamW shrinks the weights directly and leaves the decay out of the gradient. With plain Adam, an L2 term gets divided by $\sqrt{\hat v}$, so weights with large gradients are decayed too little.

**Math:** The decay term sits outside the adaptive ratio.

$$
\theta_{t+1} = \theta_t - \eta\left(\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon} + \lambda \theta_t\right)
$$

**Intuition:** For plain SGD, L2 regularization and weight decay are the same after you rescale the coefficient. The adaptive division breaks that match, so AdamW applies the decay separately.

**Next follow-up:** Which parameters do you exclude from the decay?

**Answer:** Teams usually exclude biases and normalization gains. Those values are few, and pulling them toward zero does not control capacity in a useful way. Embeddings vary by team, so I would treat them as a setting to test.

### 1.7 SGD or Adam, and the training recipe

**One breath:** I start with AdamW for transformers and for sparse or badly scaled gradients. I consider SGD with momentum for convolutional vision models, where it often matches or beats Adam on test accuracy after tuning.

**Math:** A standard language model schedule has linear warmup for $T_w$ steps and then cosine decay to $\eta_{\min}$ at step $T$. Global norm clipping bounds the gradient by $c$.

$$
\eta_t = \eta_{\max}\frac{t}{T_w} \;\; (t \le T_w), \qquad
\eta_t = \eta_{\min} + \tfrac{1}{2}(\eta_{\max}-\eta_{\min})\left(1+\cos\frac{\pi (t-T_w)}{T-T_w}\right) \;\; (t > T_w)
$$

$$
g \leftarrow g \cdot \min\left(1, \frac{c}{\lVert g \rVert}\right)
$$

**Intuition:** Early in training the second moment estimate rests on few samples and the loss is sharp, so small steps are safer. Late in training the noise dominates, so smaller steps let the loss settle.

**Next follow-up:** What does Adam cost in memory for a model with 7 billion parameters?

**Answer:** Adam keeps $m$ and $v$ for every parameter. In 32-bit floats each one takes 28 GB, so the optimizer state is 56 GB on top of the weights and gradients. The usual answers are to shard the state across devices, to store it in fewer bits, or to use a method with less state such as Adafactor.

**Extra follow-up:** What newer optimizers do you know?

**Answer:** Lion uses the sign of a momentum term and stores one state. Shampoo and SOAP use matrix preconditioners. Muon makes the momentum update of a weight matrix close to orthogonal, so no single direction dominates. I would compare any of them with a well-tuned AdamW at equal wall time, because weak baselines cause many reported gains.

## Part 2: scaling laws

### 2.1 Two-minute spoken answer

**Empirical trend:** Test loss falls as a smooth power law when you grow parameters, data or compute, provided that the other factors are not the bottleneck. This is a fitted pattern over many orders of magnitude, and no theorem guarantees it.

**Compute budget:** Training compute is about six times parameters times tokens. A fixed budget therefore turns model size and data size into a direct trade.

**Data and parameter trade-off:** A model that is too large for the budget sees too few tokens. A model that is too small cannot use the tokens it sees. The Chinchilla result says to grow both at about the same rate, at roughly 20 tokens per parameter.

**Limits:** The optimum counts training cost only. A team that serves a model to many users will train a smaller model on many more tokens. The law also predicts loss, and it does not directly predict skill on a given task.

### 2.2 The power law trend

**One breath:** Loss against scale is close to a straight line on log-log axes once you subtract the loss that no model can remove. Each constant factor of scale buys a constant fractional cut in the reducible loss.

**Math:** Kaplan et al. (2020) fitted separate laws, each for the case where the other factors are not limiting.

$$
L(N) \propto N^{-0.076}, \qquad L(D) \propto D^{-0.095}, \qquad L(C) \propto C^{-0.050}
$$

These fits have no irreducible term, and the joint law in section 2.3 adds one. With exponent 0.05, doubling compute multiplies the loss by $2^{-0.05} \approx 0.966$, which is a cut of about 3.4%. Halving it would take $2^{20}$ times the compute, or about a million times.

**Intuition:** The returns shrink steadily but predictably. The predictability is the useful part, because small runs can forecast a large run before you pay for it.

**Next follow-up:** How would you use this in a real project?

**Answer:** I would train a ladder of small models with a tuned recipe at each size, fit the curve, and hold out the largest rung to test the forecast. I would then use the fit to choose the size of the main run and to compare recipes. A recipe that wins at small scale can lose at large scale, so I compare slopes as well as single points.

### 2.3 Compute, parameters and data

**One breath:** Compute for training is about $6ND$. The forward pass costs about 2 FLOPs per parameter per token, and the backward pass costs about twice that.

**Math:** Hoffmann et al. (2022) fitted a joint law with an irreducible term $E$.

$$
C \approx 6ND, \qquad L(N, D) = E + \frac{A}{N^{\alpha}} + \frac{B}{D^{\beta}}
$$

Substitute $D = C/(6N)$ and set the derivative with respect to $N$ to zero.

$$
\alpha A N^{-\alpha} = \beta B D^{-\beta}
\quad\Rightarrow\quad
N^* \propto C^{\beta/(\alpha+\beta)}, \qquad D^* \propto C^{\alpha/(\alpha+\beta)}
$$

The fitted values were about $\alpha = 0.336$ and $\beta = 0.283$. The exponents are then about 0.46 for parameters and 0.54 for data, which is close to an equal split.

**Worked example E3:** With 20 tokens per parameter, $C = 120N^2$. A budget of 1e22 FLOPs gives $N \approx 9.1$ billion and $D \approx 183$ billion tokens.

**Intuition:** At the optimum, one more percent of compute helps equally whether you spend it on size or on data. If one side helped more, you would move budget to that side.

**Next follow-up:** How sharp is that optimum?

**Answer:** It is quite flat. With the published fit at 1e22 FLOPs, making the model three times too large or too small raises the loss by only about 0.026. The same fit, with $A \approx 406$ and $B \approx 411$, puts the optimum nearer 6.5 billion parameters and 39 tokens per parameter. Rounding the exponents to 0.34 and 0.28 moves it to about 5 billion and 63. The number 20 is therefore a rough rule, and the exact ratio depends on the fit and the data.

### 2.4 Why the two studies disagree

**One breath:** Kaplan et al. said to spend most new compute on parameters, and Chinchilla said to split it about evenly. A main explanation is that the earlier study did not match the learning rate schedule to each run's token count.

**Math:** The recommended model size grows at different rates.

$$
\text{Kaplan: } N^* \propto C^{0.73}, \qquad \text{Chinchilla: } N^* \propto C^{0.5}
$$

Chinchilla itself used 70 billion parameters and 1.4 trillion tokens, so its compute is about $6 \times 70\text{e}9 \times 1.4\text{e}12 \approx 5.9\text{e}23$ FLOPs. It beat the 280 billion parameter Gopher at a similar budget.

**Intuition:** If the learning rate has not decayed by the time you read the loss, a shorter run looks worse than it should. That error changes the apparent value of data against size.

**Next follow-up:** Is the schedule the whole story?

**Answer:** Later work suggests that it is not. Counting choices at small scale also matter, such as whether embedding parameters and their compute are included. The lesson is that a scaling fit inherits every flaw in the training recipe behind it.

### 2.5 Training past the optimum

**One breath:** Chinchilla minimizes loss for a training budget and ignores serving cost. If a model will serve many tokens, a smaller model trained for longer is cheaper over its whole life.

**Math:** Let $T$ be the number of tokens served, at about $2N$ FLOPs each. The total cost to minimize at a target loss is below.

$$
C_{\text{total}} \approx 6ND + 2NT
$$

As $T$ grows, the best $N$ falls and the best $D$ rises.

**Intuition:** Training is paid once and serving is paid for every token. The public Llama 3 figures show both cases. The 8 billion model saw about 15 trillion tokens, or roughly 1,900 tokens per parameter. The 405 billion model saw about 15.6 trillion tokens, or roughly 39 tokens per parameter.

**Next follow-up:** What if you run out of unique data?

**Answer:** You can repeat data for a few epochs with little loss, and published experiments put that near four epochs. The value of repeats then falls quickly. After that point I would work on data quality, on other sources such as code, images or synthetic text, and on regularization.

### 2.6 Where scaling laws break

**One breath:** The law is a fit inside a tested range for one recipe and one data mix. It can fail when you leave the range or change the data, and lower loss does not promise a proportional gain on a task.

**Math:** The gap between the measured and the forecast loss is the quantity to monitor.

$$
\Delta(C) = L_{\text{measured}}(C) - \hat L(C)
$$

A growing positive $\Delta$ points to a bottleneck such as data quality, a badly scaled learning rate or numerical trouble.

**Intuition:** A smooth fall in loss can still look like a sudden jump on a task that needs many correct tokens in a row. If each token is right with probability $p$, then a 20-token exact match succeeds with probability $p^{20}$, which moves from 0.12 at $p = 0.9$ to 0.82 at $p = 0.99$.

**Next follow-up:** Do scaling laws apply after pretraining?

**Answer:** Similar trends have been reported for fine-tuning, reward models and compute spent at inference time. Each one needs its own fit, because the quantity on the axis is different. I would not reuse a pretraining exponent there.

## Part 3: k-means

### 3.1 Objective

**One breath:** K-means picks $k$ centers and assigns every point to one of them so that the total squared distance to the assigned centers is as small as possible.

**Math:** Here $z_i$ is the cluster of point $x_i$.

$$
J(z, \mu) = \sum_{i=1}^{n} \lVert x_i - \mu_{z_i} \rVert^2
$$

**Intuition:** Each point is replaced by its center, and $J$ is the total error of that replacement. This is why k-means is also a compression method called vector quantization.

**Next follow-up:** What does this objective assume about the data?

**Answer:** It favors round clusters of similar spread, and it tends to split a very large cluster when the others are small. It is sensitive to feature scale and to outliers. I standardize features when their units differ, and I use k-medoids or trimming when outliers matter.

### 3.2 Assignment and update steps

**One breath:** The algorithm alternates two exact minimizations. It assigns each point to the nearest center, and then it moves each center to the mean of its points.

**Math:** The first step minimizes $J$ over $z$ with $\mu$ fixed.

$$
z_i = \arg\min_j \lVert x_i - \mu_j \rVert^2
$$

The second step minimizes $J$ over $\mu$ with $z$ fixed. Setting the gradient to zero gives the mean.

$$
\frac{\partial J}{\partial \mu_j} = -2\sum_{i: z_i = j}(x_i - \mu_j) = 0 \quad\Rightarrow\quad \mu_j = \frac{1}{n_j}\sum_{i: z_i = j} x_i
$$

One iteration costs $O(nkd)$ time.

**Intuition:** The mean is the single point with the least total squared distance to a group. If you used absolute distance per coordinate, the best center would be the median.

**Next follow-up:** How do you run it on a billion vectors?

**Answer:** I would use minibatch k-means, or train on a sample and then assign everything in parallel. The assignment step splits cleanly across machines, because each worker only returns sums and counts per center. Vector search systems use this to build the coarse cells of an inverted file index.

### 3.3 Convergence

**One breath:** The cost never rises, and there are finitely many ways to assign the points, so the algorithm stops. It stops at a point that neither step can improve, and that point may be far from the global best.

**Math:** The two steps give this chain.

$$
J(z^{t+1}, \mu^{t+1}) \le J(z^{t+1}, \mu^{t}) \le J(z^{t}, \mu^{t})
$$

With a fixed rule for ties, a cost that strictly falls cannot revisit an assignment. There are at most $k^n$ assignments, so the process ends.

**Intuition:** Each half step solves its own problem exactly. The pair can still get stuck, because escaping would need both the labels and the centers to change together.

**Next follow-up:** How many iterations does it need?

**Answer:** The worst case is exponential in the number of points, but real data usually settles in tens of iterations. Finding the global optimum is NP-hard in general. In practice I stop when the relative drop in $J$ is below a tolerance or at a maximum iteration count.

### 3.4 Sensitivity to initialization

**One breath:** Different starting centers lead to different local minima. The standard fix is k-means++ seeding with several restarts, and I keep the run with the lowest cost.

**Math:** K-means++ picks the first center uniformly. It picks each next center with probability proportional to the squared distance to the nearest chosen center.

$$
P(x_i) = \frac{D(x_i)^2}{\sum_l D(x_l)^2}, \qquad \mathbb{E}[J] \le 8(\ln k + 2)\, J_{\text{opt}}
$$

**Worked example E4:** The start (2,0), (2,1) groups the points into a bottom row and a top row. The centers do not move, and the cost is $4 \times 2^2 = 16$. A start at (0,0) and (4,1) groups the left pair and the right pair. The final centers are (0, 0.5) and (4, 0.5), and the cost is $4 \times 0.5^2 = 1$.

**Intuition:** Squared-distance sampling spreads the seeds, so two seeds rarely land in one true cluster. Sampling also avoids always picking the farthest point, which is often an outlier.

**Next follow-up:** What do you do when a cluster becomes empty?

**Answer:** I move its center to the point that contributes most to the cost, or I split the cluster with the largest cost. Dropping the cluster is also valid if the caller accepts fewer than $k$ clusters.

### 3.5 Choosing k

**One breath:** The training cost at the optimum never rises as $k$ grows, so you cannot choose $k$ by the lowest cost. I use a downstream metric when one exists, and otherwise the silhouette score or stability across resamples.

**Math:** For point $i$, let $a_i$ be the mean distance to its own cluster and $b_i$ the mean distance to the nearest other cluster.

$$
s_i = \frac{b_i - a_i}{\max(a_i, b_i)}, \qquad -1 \le s_i \le 1
$$

**Intuition:** A good $k$ gives tight groups that sit far apart and that appear again on a new sample. The elbow plot is a quick look, but many data sets show no clear elbow.

**Next follow-up:** Does k-means work in high dimension?

**Answer:** Distances become similar to each other when many dimensions carry noise, so the nearest center means less. I reduce the dimension with PCA or cluster learned embeddings. For embeddings I often normalize to unit length, because squared distance then equals $2 - 2\cos\theta$.

## Part 4: Gaussian mixture models

### 4.1 The probabilistic view

**One breath:** A Gaussian mixture says that each point came from one of $k$ hidden Gaussians, chosen with some weight. Clustering then means inferring which Gaussian made each point.

**Math:** The hidden label is $z$, and the weights $\pi_j$ are nonnegative and sum to 1.

$$
p(x) = \sum_{j=1}^{k} \pi_j\, \mathcal{N}(x \mid \mu_j, \Sigma_j), \qquad
\ell(\theta) = \sum_{i=1}^{n} \log \sum_{j=1}^{k} \pi_j\, \mathcal{N}(x_i \mid \mu_j, \Sigma_j)
$$

**Intuition:** The model tells a story about how the data was made. The story gives you a density, so you can score new points, sample data and flag unlikely points.

**Next follow-up:** Why not maximize the likelihood directly?

**Answer:** The sum sits inside the logarithm, so the parameters are tied together and no closed form exists. Gradient ascent does work, but it must respect the constraints on $\pi$ and $\Sigma$. EM gives simple closed-form steps that satisfy those constraints on their own.

### 4.2 Soft assignments

**One breath:** The responsibility is the posterior probability that a component produced a point. A point between two clusters is shared between them.

**Math:** This is Bayes' rule.

$$
r_{ij} = \frac{\pi_j\, \mathcal{N}(x_i \mid \mu_j, \Sigma_j)}{\sum_{l} \pi_l\, \mathcal{N}(x_i \mid \mu_l, \Sigma_l)}
$$

**Worked example E5:** The log ratio of the two components at $x = 1.5$ is $(2.5^2 - 1.5^2)/2 = 2$. The responsibility of the first component is $1/(1+e^{-2}) \approx 0.88$.

**Intuition:** This is a softmax over log weight plus log density. It has the same form as attention weights or a router in a mixture-of-experts model, although those scores are learned in a different way.

**Next follow-up:** How do you compute this safely?

**Answer:** I work with log densities and subtract the log-sum-exp across components. Direct densities underflow to zero in high dimension. I get the log determinant and the distance from a Cholesky factor, so I never invert the covariance.

### 4.3 EM intuition and updates

**One breath:** EM guesses the hidden labels as probabilities, refits each Gaussian on the weighted points, and repeats. Each round cannot lower the likelihood.

**Math:** The E-step computes $r_{ij}$ as above. The M-step maximizes the expected complete log-likelihood.

$$
Q = \sum_{i,j} r_{ij}\left[\log \pi_j + \log \mathcal{N}(x_i \mid \mu_j, \Sigma_j)\right]
$$

Set the gradients to zero and use a Lagrange multiplier for $\sum_j \pi_j = 1$. With $N_j = \sum_i r_{ij}$, the updates are weighted averages.

$$
\pi_j = \frac{N_j}{n}, \qquad
\mu_j = \frac{1}{N_j}\sum_i r_{ij} x_i, \qquad
\Sigma_j = \frac{1}{N_j}\sum_i r_{ij}(x_i - \mu_j)(x_i - \mu_j)^\top
$$

**Worked example E6:** The new means are about 0.518 and 4.482, both variances are about 0.321, and the weights stay at 0.5. The log-likelihood rises from about -7.43 to about -5.74.

**Intuition:** If you knew the labels, you would fit each Gaussian directly. If you knew the Gaussians, you would infer the labels directly. EM alternates between these two easy problems.

**Next follow-up:** Prove that the likelihood does not fall.

**Answer:** For any distribution $q$ over the labels, the log-likelihood splits into a lower bound and a KL divergence.

$$
\ell(\theta) = \underbrace{\mathbb{E}_q\left[\log \frac{p(x, z \mid \theta)}{q(z)}\right]}_{\mathcal{F}(q, \theta)} + \mathrm{KL}\left(q(z)\,\Vert\, p(z \mid x, \theta)\right)
$$

The E-step sets $q$ to the posterior, so the KL term is 0 and the bound touches $\ell$. The M-step raises the bound. The KL term is never negative, so the new likelihood is at least the new bound.

$$
\ell(\theta^{t+1}) \ge \mathcal{F}(q^t, \theta^{t+1}) \ge \mathcal{F}(q^t, \theta^{t}) = \ell(\theta^{t})
$$

The guarantee covers monotone progress only. EM can still stop at a poor local maximum or slow down near a saddle point, so I use several starts.

### 4.4 How a mixture differs from k-means

**One breath:** K-means gives hard labels and assumes round clusters of equal spread. A mixture gives probabilities and learns the shape, spread and weight of each cluster, but it costs more and has more ways to fail.

**Math:** Fix $\Sigma_j = \sigma^2 I$ for every component and let $\sigma^2 \to 0$.

$$
r_{ij} = \frac{\pi_j \exp\left(-\lVert x_i - \mu_j\rVert^2 / 2\sigma^2\right)}{\sum_l \pi_l \exp\left(-\lVert x_i - \mu_l\rVert^2 / 2\sigma^2\right)}
\;\longrightarrow\;
\begin{cases}1 & j = \arg\min_l \lVert x_i - \mu_l \rVert^2 \\ 0 & \text{otherwise}\end{cases}
$$

The E-step becomes the nearest-center rule, and the update for the mean becomes the plain average. Up to scaling and constants, $-Q$ becomes the k-means cost $J$.

| Property | K-means | Gaussian mixture |
|---|---|---|
| Assignment | It gives one label per point. | It gives a probability per cluster. |
| Cluster shape | It assumes round clusters of equal spread. | It fits ellipses with their own size and weight. |
| Objective | It lowers squared distance. | It raises log-likelihood. |
| Cost per iteration | $O(nkd)$ | $O(nkd^2 + kd^3)$ with full covariances |
| Output | It gives centers and labels. | It gives a density that can score and sample. |
| Main failure | It reaches a poor local minimum. | It has the same problem, and a covariance can also collapse. |

**Intuition without equations:** K-means asks which center is closest. A mixture asks which cluster most likely made this point, given how wide and how common each cluster is. A wide cluster can therefore claim a point that sits nearer to the center of a narrow one.

**Next follow-up:** When would you pick each one?

**Answer:** I pick k-means for large data, for quantization, and for a fast baseline. I pick a mixture when I need uncertainty, uneven cluster shapes or a density for anomaly scores. I often start the mixture from the k-means result.

### 4.5 Failure modes and model selection

**One breath:** The likelihood of a full mixture has no upper bound, because one component can shrink onto a single point. I add a floor to the covariance and choose the number of components with BIC or held-out likelihood.

**Math:** If $\mu_j = x_i$ and $\Sigma_j = \sigma^2 I$, the density at that point grows without limit.

$$
\mathcal{N}(x_i \mid x_i, \sigma^2 I) = (2\pi\sigma^2)^{-d/2} \to \infty \quad \text{as } \sigma \to 0
$$

The usual fix is $\Sigma_j \leftarrow \Sigma_j + \epsilon I$. This step is no longer the exact M-step, so the likelihood can fall slightly between rounds. The model size and the selection score are below, and a lower BIC is better.

$$
p = (k-1) + kd + k\,\frac{d(d+1)}{2}, \qquad \mathrm{BIC} = p \ln n - 2\,\ell(\hat\theta)
$$

With $k = 10$ and $d = 50$, a full mixture has 13,259 parameters and a diagonal one has 1,009.

**Intuition:** The collapsed component explains one point perfectly, while another component covers the rest. The training likelihood rewards this, although the model has learned nothing useful.

**Next follow-up:** What else can you do when $d$ is large?

**Answer:** I use diagonal or shared covariances, or I reduce the dimension first. A Bayesian version puts a prior on the covariance, which prevents collapse. It can also give unused components almost no weight.

## Links to language model practice

- **Vector search:** K-means builds the cells of an inverted file index and the codebooks of product quantization.
- **Data curation:** Clustering of embeddings groups similar documents, so near duplicates can be found and the mix can be balanced.
- **Codebooks:** Vector-quantized autoencoders use a nearest-code assignment that matches the k-means assignment step.
- **Collapse:** A dead code in a codebook is the same kind of problem as an empty k-means cluster, and resetting it is the same kind of fix.
- **Optimizer cost:** Optimizer state often takes more memory than the weights, so it affects how a large run is sharded.

## Rapid-fire questions

1. **Why is a minibatch gradient unbiased?** The batch is sampled uniformly, so its mean gradient has the full gradient as its expected value.
2. **What does $\beta = 0.9$ mean in momentum?** The average remembers about the last $1/(1-\beta) = 10$ steps.
3. **What does $\epsilon$ do in Adam?** It avoids division by zero, and a larger value makes Adam behave more like SGD with momentum on small gradients.
4. **Is Adam invariant to gradient scale?** Yes, apart from $\epsilon$. If you multiply the loss by a constant, the step does not change.
5. **Why clip by global norm?** It limits the step and keeps the direction of the gradient. Clipping each value separately changes the direction.
6. **Does clipping matter with Adam, given that Adam ignores scale?** Yes. One huge gradient would inflate $\hat v$ and shrink the steps for a long time afterwards.
7. **Why do we not use Newton's method?** The Hessian has $N^2$ entries, and noisy or indefinite curvature makes the raw step unsafe.
8. **Your loss turns to NaN at step 200. What do you check first?** I check the learning rate, the warmup, the gradient norm history and any overflow in low precision.
9. **What is the compute formula for training?** It is about $6ND$ FLOPs for $N$ parameters and $D$ tokens.
10. **You get four times the compute. What changes under Chinchilla?** Parameters and tokens each about double.
11. **What is $E$ in the joint law?** It is the loss that remains with unlimited size and data, and it reflects the entropy of the text.
12. **How do mixture-of-experts models change the count?** Compute follows the active parameters, and memory follows the total parameters. The dense fit does not transfer directly.
13. **Is k-means guaranteed to find the best clustering?** No. It only reaches a point that neither of its two steps can improve.
14. **Can k-means use cosine distance?** Yes, in the spherical form. You normalize the points and also normalize each center after the average.
15. **Why should you not swap in any distance you like?** The mean minimizes squared Euclidean distance. With another distance the update step may raise the cost, and the convergence proof fails.
16. **Can k-means separate two concentric rings?** No, because its boundaries are straight. Spectral clustering or a kernel version can do it.
17. **Do the E-step and M-step have k-means counterparts?** Yes. They match the assignment step and the update step.
18. **Is a mixture identifiable?** It is identifiable only up to a relabeling of the components, so never compare component numbers across runs.
19. **Can equal starting parameters break EM?** Yes. If all components start the same, every responsibility stays equal to the weights and the components never separate.
20. **How do you flag anomalies with a mixture?** I threshold the log density of a point, and I set the threshold on held-out normal data.
21. **Does higher likelihood mean better clusters?** It does not have to. Several components can fit one skewed cluster and raise the likelihood.
22. **What do tied covariances give you?** All clusters share one shape, and the boundaries between them become linear.

## Common mistakes

- Do not say that momentum always speeds up training. State the conditioning argument and the noise caveat.
- Do not say that L2 and weight decay are the same for Adam.
- Do not call 20 tokens per parameter a law. It is an approximate optimum for training cost alone.
- Do not say that k-means converges to the global optimum.
- Do not say that EM maximizes the likelihood. It never lowers the likelihood, and it may stop at a local maximum.
