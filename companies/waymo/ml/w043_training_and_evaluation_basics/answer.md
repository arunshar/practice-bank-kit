# w043 answer bank: training and evaluation basics

**How to use this page:** Say the one-breath answer first and then stop. Give the math or the intuition only when the interviewer asks for it. Link each topic to one decision in your own project. The source suggests a review of this list about a week before the loop, with a fresh derivation of anything you cannot recall at once.

**Notation:** Logits are $z$, probabilities are $p$, labels are $y$, the learning rate is $\eta$, the gradient is $g$, and $\lambda$ is the regularization strength.

## Part 1: Losses

### 1.1 Softmax cross-entropy

**One breath:** Cross-entropy is the negative log-likelihood of a categorical model. With softmax, its gradient on each logit is the predicted probability minus the target, so confident mistakes still get a strong signal.

**Math:**

$$
p_i = \frac{e^{z_i}}{\sum_j e^{z_j}}, \qquad L = -\sum_i y_i \log p_i = -\sum_i y_i z_i + \log \sum_j e^{z_j}
$$

The second form uses $\sum_i y_i = 1$. Differentiate it directly.

$$
\frac{\partial L}{\partial z_k} = -y_k + \frac{e^{z_k}}{\sum_j e^{z_j}} = p_k - y_k
$$

The Hessian is $\mathrm{diag}(p) - pp^\top$. It is a covariance matrix, so the loss is convex in the logits. It is generally not convex in the weights of a deep network.

**Worked example:** Logits (2, 1, 0) give $p \approx (0.665, 0.245, 0.090)$. The loss is $-\log 0.665 \approx 0.408$, and the gradient is $(-0.335, 0.245, 0.090)$. The gradient entries sum to zero.

**Intuition:** Each step raises the true logit and lowers the others in proportion to the probability they wrongly hold.

**Next follow-up:** How do you compute it safely?

**Answer:** Work from logits with the log-sum-exp trick. Subtract $m = \max_j z_j$ and use $\log\sum_j e^{z_j} = m + \log\sum_j e^{z_j - m}$. This avoids overflow, and it also avoids $\log 0$. A separate softmax followed by a log loses that protection.

**One level deeper:** Why do networks trained this way become overconfident? On separable data, the loss keeps falling as the logits grow, so it has no finite minimum. Label smoothing, weight decay, early stopping or temperature scaling can limit the effect.

### 1.2 Mean squared error

**One breath:** MSE is the negative log-likelihood under Gaussian noise with fixed variance, and its best prediction is the conditional mean. It suits regression, but it is sensitive to outliers and averages over multiple modes.

**Math:** Assume $y = f(x) + \epsilon$ with $\epsilon \sim \mathcal{N}(0, \sigma^2)$.

$$
-\log p(y \mid x) = \frac{(y - f(x))^2}{2\sigma^2} + \frac{1}{2}\log(2\pi\sigma^2)
$$

With $\sigma$ fixed, minimizing this equals minimizing MSE. The expected squared error splits as follows.

$$
\mathbb{E}\left[(y-f(x))^2\right] = \mathbb{E}\left[(f(x)-\mathbb{E}[y \mid x])^2\right] + \mathbb{E}\left[\mathrm{Var}(y \mid x)\right]
$$

The second term does not depend on $f$, so the minimizer is $f(x) = \mathbb{E}[y \mid x]$.

**Intuition:** Suppose a car may turn left or right with equal chance. An MSE model predicts the average path, which goes straight and may match neither choice.

**Next follow-up:** Why not use MSE with a sigmoid for classification?

**Answer:** The gradient on the logit is $2(p-y)\,p(1-p)$, and the factor $p(1-p)$ vanishes when the unit saturates. Take $y=1$ and $z=-6$. The MSE gradient is about $-0.005$, while the cross-entropy gradient is about $-0.998$. MSE therefore learns slowly from a confident mistake. It is still a proper scoring rule, known as the Brier score.

**One level deeper:** What do you use with outliers or several modes? MAE targets the conditional median, and Huber loss is quadratic near zero and linear in the tails. For several modes, use a mixture density output, discrete anchors with offsets, or a generative model.

### 1.3 Focal loss

**One breath:** Focal loss multiplies cross-entropy by $(1-p_t)^\gamma$, so easy examples count less. It helps when a huge number of easy negatives dominates the total, as in dense object detection.

**Math:** Let $p_t$ be the probability of the true class.

$$
\mathrm{FL}(p_t) = -\alpha_t (1-p_t)^\gamma \log p_t
$$

Let $s$ be the signed logit, so $p_t = \sigma(s)$. Omit $\alpha_t$ and use $dp_t/ds = p_t(1-p_t)$.

$$
\frac{\partial\,\mathrm{FL}}{\partial s} = (1-p_t)^\gamma\left[\gamma\, p_t \log p_t - (1-p_t)\right]
$$

Setting $\gamma = 0$ recovers the cross-entropy gradient $-(1-p_t)$.

| $p_t$ | Cross-entropy | Focal loss, $\gamma=2$ | Ratio |
|---|---|---|---|
| 0.9 | 0.105 | 0.00105 | 0.01 |
| 0.5 | 0.693 | 0.173 | 0.25 |
| 0.1 | 2.303 | 1.865 | 0.81 |

**Intuition:** The factor $\gamma$ handles easy against hard examples, and $\alpha$ handles rare against common classes. The two factors solve different problems.

**Next follow-up:** When does focal loss hurt?

**Answer:** It gives hard examples more relative weight, and mislabeled examples look hard, so it can fit label noise. It is also not a proper scoring rule for $\gamma > 0$, so its minimizer is not the true class probability. Trained networks can still show lower ECE with it, because it discourages very confident outputs. Measure calibration after training in either case.

**One level deeper:** What would you try first for imbalance? Start with plain cross-entropy and a tuned decision threshold. Then try class weights or resampling, and correct the probabilities for the changed prior. Use focal loss when easy examples still dominate the loss, and check it with an ablation.

### 1.4 Contrastive losses

**One breath:** A contrastive loss pulls matching pairs together and pushes other pairs apart. InfoNCE does this as a softmax classification in which the model picks the true partner among negatives.

**Math:** Let $s_j$ be the similarity of the anchor to candidate $j$, let $+$ mark the positive, and let $\tau$ be the temperature.

$$
L = -\log \frac{e^{s_+/\tau}}{\sum_{j=1}^{N} e^{s_j/\tau}}, \qquad \frac{\partial L}{\partial s_j} = \frac{1}{\tau}\left(q_j - \mathbf{1}[j = +]\right)
$$

Here $q_j$ is the softmax weight of candidate $j$. The gradient has the same "prediction minus target" form as section 1.1.

With one positive and $N-1$ independent negatives, the loss gives a lower bound on mutual information.

$$
I(x; x^+) \ge \log N - \mathbb{E}[L]
$$

The bound can never exceed $\log N$, which is one reason that more negatives can help.

The older pairwise form uses a margin $m$ and a distance $d$. Matching pairs pay $d^2$, and other pairs pay $\max(0, m-d)^2$.

**Intuition:** A low temperature focuses on the hardest negatives. For similarities (0.9, 0.7, 0.1), the weight on the closest negative is 0.119 at $\tau=0.1$. The far negative gets only 0.0003. At $\tau=0.5$ those weights are 0.358 and 0.108.

**Next follow-up:** What is a false negative, and what do you do about it?

**Answer:** A false negative is an item treated as a negative although it matches the anchor. Two frames of one parked car are an example. The loss then separates items that should be close. Use labels to add positives, exclude items from the same scene or object, or raise the temperature to reduce the pressure from the hardest negatives.

**One level deeper:** What is collapse? Collapse means that all inputs map to one point. Negatives prevent it in InfoNCE, because a constant embedding gives a loss of $\log N$. Methods without negatives use other means, such as a stop-gradient with a predictor or a variance penalty.

### 1.5 How to design a loss

**One breath:** I start from the cost of each error and the noise model, choose a likelihood that fits, and add terms only when an ablation supports them.

**Math:** A combined objective is a weighted sum.

$$
L = L_{\text{task}} + \sum_k \lambda_k L_k
$$

With a Gaussian likelihood for each task, learned variances give one way to set the weights.

$$
L = \sum_k \left(\frac{L_k}{2\sigma_k^2} + \log \sigma_k\right)
$$

**Intuition:** The loss value does not show how strongly a term acts. Compare the gradient norms of the terms on the shared parameters, because those norms drive the update.

**Next follow-up:** How do you choose $\lambda_k$?

**Answer:** Put the terms on comparable scales first. Then sweep each weight on a log scale, and choose by a validation metric that is not the training loss. Report the sensitivity, because a result that holds for only one weight is fragile.

## Part 2: Optimization

### 2.1 SGD with momentum compared with Adam

**One breath:** Momentum averages past gradients to smooth the direction. Adam also divides each coordinate by a running estimate of its gradient size. Adam is easier to tune on transformers and sparse gradients, while tuned SGD remains a strong choice for many convolutional networks.

**Math:** SGD with momentum uses this update.

$$
v_t = \beta v_{t-1} + g_t, \qquad \theta_t = \theta_{t-1} - \eta v_t
$$

A constant gradient gives $v \to g/(1-\beta)$, so $\beta = 0.9$ multiplies the effective step by 10. Adam uses these updates.

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1) g_t, \qquad v_t = \beta_2 v_{t-1} + (1-\beta_2) g_t^2
$$

$$
\hat m_t = \frac{m_t}{1-\beta_1^t}, \qquad \hat v_t = \frac{v_t}{1-\beta_2^t}, \qquad \theta_t = \theta_{t-1} - \eta\,\frac{\hat m_t}{\sqrt{\hat v_t} + \epsilon}
$$

**Worked example:** The first Adam step has size close to $\eta$ for a constant gradient of 5 and also for 0.01, because the ratio removes the scale. Without bias correction, the first step is about $3.16\,\eta$, because $0.1/\sqrt{0.001} \approx 3.16$.

**Intuition:** Momentum behaves like a heavy ball that ignores small bumps. Adam gives each parameter its own step size.

**Next follow-up:** Why does Adam need bias correction?

**Answer:** Both averages start at zero, so early values are too small. For a stationary gradient, $\mathbb{E}[m_t] = (1-\beta_1^t)\,\mathbb{E}[g]$, and dividing by that factor removes the bias. The second average is biased more strongly at first because $\beta_2$ is closer to one, so the uncorrected early steps are too large.

**One level deeper:** Does Adam generalize worse than SGD? Some image classification studies found a gap, and it often shrinks with decoupled weight decay and proper tuning. The fair comparison gives both optimizers the same tuning budget. It is an empirical claim about a setup, so avoid stating it as a law.

### 2.2 Weight decay

**One breath:** Weight decay shrinks the weights a little at each step. For plain SGD it equals an L2 penalty after rescaling. For Adam it does not, and AdamW fixes this by applying the decay outside the adaptive ratio.

**Math:** For plain SGD, the penalty $\frac{\lambda}{2}\lVert\theta\rVert^2$ adds $\lambda\theta$ to the gradient.

$$
\theta \leftarrow \theta - \eta(g + \lambda\theta) = (1-\eta\lambda)\theta - \eta g
$$

AdamW uses this step.

$$
\theta \leftarrow \theta - \eta\left(\frac{\hat m}{\sqrt{\hat v}+\epsilon} + \lambda\theta\right)
$$

**Intuition:** With L2 inside Adam, the term $\lambda\theta$ is also divided by $\sqrt{\hat v}$. Parameters with large gradients then get less shrinkage. AdamW shrinks every weight at the same relative rate.

**Next follow-up:** Which parameters should skip weight decay?

**Answer:** Common practice skips biases and normalization gains, because they add little capacity and decay can harm the scaling. Embeddings vary by project.

**One level deeper:** What does weight decay do to a layer followed by batch normalization? The output does not change when the weights of that layer are scaled. Decay therefore does not limit the function directly. It keeps the weight norm small, which raises the effective learning rate, since that rate scales as $\eta/\lVert\theta\rVert^2$ for SGD.

### 2.3 Warmup and schedules

**One breath:** Warmup starts with a small learning rate and raises it over the first steps. It avoids large, unreliable early updates, and a decay schedule then lowers the rate so that training settles.

**Math:** Linear warmup for $T_w$ steps followed by cosine decay until step $T$ is a common choice.

$$
\eta_t = \eta_{\max}\,\frac{t}{T_w} \;\; (t \le T_w), \qquad
\eta_t = \frac{\eta_{\max}}{2}\left(1 + \cos\frac{\pi (t-T_w)}{T-T_w}\right) \;\; (t > T_w)
$$

**Intuition:** At the start, Adam estimates the gradient variance from few samples, and the activations change quickly. A small step limits the damage while both become stable.

**Next follow-up:** How does the learning rate change with batch size?

**Answer:** A common rule for SGD scales the rate linearly with batch size and adds warmup. The rule fails at very large batches, because gradient noise is then no longer the limit. For Adam, a square-root rule is a common starting point. Treat both rules as starting points and tune again.

**One level deeper:** How do you tell that warmup is too short? Look for a loss spike or a jump in gradient norm early in the run. Gradient clipping can hide the symptom, so log the norm before clipping.

## Part 3: Regularization

### 3.1 Dropout

**One breath:** Dropout sets random activations to zero during training, so units cannot rely on specific partners. At test time all units stay active, and inverted dropout has already handled the scaling during training.

**Math:** Keep each activation $a$ with probability $q$ and rescale.

$$
\tilde a = \frac{b}{q}\,a, \quad b \sim \mathrm{Bernoulli}(q), \qquad \mathbb{E}[\tilde a] = a, \qquad \mathrm{Var}(\tilde a) = a^2\,\frac{1-q}{q}
$$

**Intuition:** Training samples many thinned networks that share weights. The full network at test time approximates their average.

**Next follow-up:** Why can dropout and batch normalization conflict?

**Answer:** Dropout changes the activation variance during training but not at test time. Batch normalization stores the training variance and applies it at test time, so the statistics no longer match. Place dropout after the last batch normalization layer, or use only one of the two.

**One level deeper:** What does dropout do in linear regression? In expectation it equals a data-dependent ridge penalty. The penalty is $\frac{1-q}{q}\sum_j w_j^2 \sum_i x_{ij}^2$, so weights on large features shrink more.

### 3.2 Weight decay as regularization

**One breath:** Weight decay prefers small weights, which corresponds to a zero-mean Gaussian prior when it acts as an L2 penalty. It reduces variance and adds some bias.

**Math:** The maximum a posteriori estimate with prior $\theta \sim \mathcal{N}(0, \sigma_0^2 I)$ minimizes this objective.

$$
-\log p(\mathcal{D} \mid \theta) + \frac{1}{2\sigma_0^2}\lVert\theta\rVert^2
$$

For a quadratic loss with curvature $h$ along one direction, the penalty scales the solution by $\frac{h}{h+\lambda}$.

**Intuition:** Directions that the data determines well have large $h$ and barely move. Poorly determined directions shrink toward zero.

**Next follow-up:** How does L1 differ?

**Answer:** L1 corresponds to a Laplace prior and subtracts a constant amount, so it can set weights exactly to zero. L2 shrinks in proportion to the weight, so it rarely gives exact zeros.

### 3.3 Data augmentation

**One breath:** Augmentation trains on transformed inputs whose labels are known, so the model learns invariances that the task really has. It works only when the transform keeps the label valid or changes the label in a known way.

**Math:** Augmentation minimizes the risk averaged over transforms $T$, with $T_y$ as the matching change to the label.

$$
\min_\theta \; \mathbb{E}_{(x,y)}\,\mathbb{E}_{T}\left[\ell\left(f_\theta(T(x)),\, T_y(y)\right)\right]
$$

**Intuition:** You add knowledge about the world without collecting new data. A flipped image of a car still shows a car. A flipped image of a "turn left" sign needs a new label.

**Next follow-up:** Which augmentation is risky for driving data?

**Answer:** A horizontal flip changes the side of the road and the meaning of arrows and text. If a camera is flipped, then the lidar points, boxes, headings and map must be flipped too. Color changes can also destroy the state of a traffic light.

**One level deeper:** Where can augmentation leak data? Leakage occurs when you augment before splitting, because copies of one source then land in both train and test. Split first, and augment only the training part.

### 3.4 Early stopping

**One breath:** Early stopping keeps the checkpoint with the best validation score. It limits how far the weights move from their start, so it acts much like an L2 penalty.

**Math:** For a quadratic loss with curvature $h$ and gradient descent from zero, the solution after $t$ steps is scaled as follows.

$$
\frac{\theta_t}{\theta^*} = 1 - (1-\eta h)^t
$$

When $\eta h t$ is small, this is about $\eta h t$. The L2 factor $\frac{h}{h+\lambda}$ is about $h/\lambda$ when $h \ll \lambda$. The two agree in that range for $\lambda \approx \frac{1}{\eta t}$.

**Intuition:** Training learns the strong directions first and the weak, noisy directions later. Stopping early leaves the noisy directions mostly untouched.

**Next follow-up:** What is the risk?

**Answer:** The validation set is now used for selection, so its best score is optimistic. Report the result on a separate test set. Use a patience window as well, because a single noisy evaluation can stop a run too soon.

## Part 4: Evaluation

### 4.1 Precision, recall and F1

**One breath:** Precision is the share of raised alarms that are correct, and recall is the share of real events that we catch. F1 is their harmonic mean, and it is a good summary only when both errors matter about equally.

**Math:**

$$
P = \frac{TP}{TP+FP}, \qquad R = \frac{TP}{TP+FN}, \qquad F_1 = \frac{2PR}{P+R} = \frac{2TP}{2TP+FP+FN}
$$

$$
F_\beta = \frac{(1+\beta^2)PR}{\beta^2 P + R}
$$

A value $\beta > 1$ gives recall more weight.

**Worked example:** With 80 true positives, 20 false positives and 40 false negatives, precision is 0.80, recall is 0.667 and F1 is 0.727.

**Intuition:** The harmonic mean stays close to the smaller value, so a model cannot hide a poor recall behind a high precision.

**Next follow-up:** What happens to precision when positives become rare?

**Answer:** Precision depends on the prevalence $\pi$.

$$
P = \frac{\pi \cdot TPR}{\pi \cdot TPR + (1-\pi)\cdot FPR}
$$

Take a true positive rate of 0.9 and a false positive rate of 0.05. Precision is 0.947 at 50% prevalence and only 0.154 at 1%. The ROC curve does not change with prevalence, so it can look excellent while most alarms are false. Report the precision-recall curve at the deployment prevalence.

**One level deeper:** What is the difference between micro and macro F1? Micro F1 pools the counts, so common classes dominate. Macro F1 averages the class scores, so rare classes count equally. In single-label multiclass problems, micro F1 equals accuracy.

### 4.2 Calibration, reliability diagrams and ECE

**One breath:** A model is calibrated if its events with 80% confidence happen about 80% of the time. A reliability diagram plots accuracy against confidence per bin, and ECE is the average gap weighted by bin size.

**Math:** For $n$ predictions in bins $B_1, \dots, B_M$, use this definition.

$$
\mathrm{ECE} = \sum_{m=1}^{M} \frac{|B_m|}{n}\,\left|\mathrm{acc}(B_m) - \mathrm{conf}(B_m)\right|
$$

**Worked example:** The first bin holds 60 predictions with confidence 0.95 and accuracy 0.85. The second holds 40 with confidence 0.65 and accuracy 0.70. ECE is $0.6 \times 0.10 + 0.4 \times 0.05 = 0.08$. The first bin is overconfident and the second is underconfident. A signed average would give 0.04 and hide part of the error.

**Intuition:** Points below the diagonal show overconfidence, and points above it show underconfidence. Draw the bin counts too, because a sparse bin is mostly noise.

**Next follow-up:** Can a useless model have a perfect ECE?

**Answer:** Yes. A model that always predicts the base rate has an ECE near zero and cannot separate any cases. Report ECE beside a proper score such as log loss or Brier. For exact forecast groups, the Brier score splits into three parts.

$$
\mathrm{Brier} = \text{reliability} - \text{resolution} + \text{uncertainty}
$$

**One level deeper:** What are the flaws of ECE? It depends on the bins, it is biased on small samples, and the top-label version ignores the other classes. Try equal-mass bins, vary the bin count, add bootstrap intervals and check each class or data slice.

**Another follow-up:** How do you fix poor calibration?

**Answer:** Temperature scaling fits one number $T$ on held-out data by minimizing log loss, and it uses $\mathrm{softmax}(z/T)$. It never changes the predicted class. Isotonic regression is more flexible and needs more data. Both can fail after a distribution shift, so check calibration again on the new data.

### 4.3 Kolmogorov-Smirnov distance

**One breath:** KS is the largest vertical gap between two cumulative distribution functions. It is simple and always lies between 0 and 1, but it ignores how far apart the values are.

**Math:**

$$
D = \sup_x \left|F_n(x) - G_m(x)\right|
$$

For large samples at the 5% level, the two-sample test rejects when this holds.

$$
D > 1.36\,\sqrt{\frac{n+m}{nm}}
$$

**Intuition:** KS finds the single threshold where the two groups differ most. For classifier scores of positives and negatives, $D$ equals the maximum of $|TPR - FPR|$ over all thresholds.

**Next follow-up:** The KS test rejects on a million rows. Is there real drift?

**Answer:** Possibly not in a way that matters. With a million rows per sample, the critical value is only about 0.0019, so tiny differences are significant. Judge the effect size $D$, and check whether the model metric moved. Rows from one drive are also dependent, so the standard p-value is too small.

**One level deeper:** Where is KS weak? It has little power in the tails, because both functions are near 0 or 1 there. It also has no single natural form in many dimensions. Use Anderson-Darling for tails, and use a classifier two-sample test or MMD for many dimensions.

### 4.4 Wasserstein distance

**One breath:** Wasserstein is the least cost of moving one distribution onto another, where cost is mass times distance. It keeps the units of the data and still gives a useful value when the two distributions do not overlap.

**Math:** The minimum runs over joint distributions $\pi$ with marginals $P$ and $Q$.

$$
W_1(P,Q) = \inf_{\pi \in \Pi(P,Q)} \mathbb{E}_{(x,y)\sim\pi}\left[\,|x-y|\,\right]
$$

In one dimension it is the area between the cumulative functions.

$$
W_1(P,Q) = \int \left|F_P(x) - F_Q(x)\right| dx
$$

For equal sample sizes in one dimension, sort both samples and average the absolute differences. This costs $O(n \log n)$.

**Worked example:** Take A = {0, 1, 2}, B = {3, 4, 5} and C = {10, 11, 12}. KS is 1 for both A against B and A against C. Wasserstein-1 is 3 for the first pair and 10 for the second.

**Intuition:** KS looks at the tallest gap between the curves, and Wasserstein-1 looks at the whole area between them.

**Next follow-up:** Why not use KL divergence?

**Answer:** KL is infinite when $P$ has mass where $Q$ has none, and Jensen-Shannon stays at $\log 2$ for any two disjoint distributions. Neither says how far apart they are. KL is still the right tool for likelihoods, because maximum likelihood minimizes the KL from the data to the model.

**One level deeper:** What are the drawbacks of Wasserstein? It depends on feature scale, and outliers can move it a lot. In $d > 2$ dimensions, the sample estimate converges at a rate of about $n^{-1/d}$, and exact computation is expensive. Sliced or entropy-regularized versions reduce the cost.

## Part 5: Data problems

### 5.1 Data leakage

**One breath:** Leakage means that training used information that would not exist at prediction time. The usual sign is an offline score that looks too good and then drops in production.

**Math:** The feature must be available at the decision time $t$.

$$
x_t = \phi\left(\{\text{events with timestamp} \le t\}\right)
$$

Leakage occurs when $\phi$ also uses later events or a proxy of the label.

**Intuition:** A smoothed track that uses future frames makes trajectory prediction easy offline. The car on the road does not have those frames.

**Next follow-up:** How do you find it?

**Answer:** Check the strongest features first and ask when each value becomes known. Remove the top feature and see whether the score collapses. Train on one suspicious feature alone. Then rebuild the features from logged data as they were at that time, and compare the scores.

### 5.2 Train-test contamination

**One breath:** Contamination means that test examples, or near copies of them, affected training or model choice. The fix is to split by the unit that must be new at deployment, and to split before any other step.

**Math:** Let $u(i)$ be the group of example $i$, such as a drive, a vehicle or a place. The split must satisfy this rule.

$$
\{u(i) : i \in \text{train}\} \cap \{u(j) : j \in \text{test}\} = \emptyset
$$

**Intuition:** Two frames taken 0.1 seconds apart are almost the same picture. A random split by frame therefore tests memory.

**Next follow-up:** What else contaminates a test set without copying a row?

**Answer:** Fitting a scaler, a feature selector or an imputer on all rows passes test statistics into training. Repeated choices based on the test score also overfit it. Pretraining data can contain the test set as well. Fit each step on training data only, keep a final test set for one use, and search for near copies with hashes or embeddings.

**One level deeper:** Which split fits a driving model? The claim decides it. Split by drive to test new drives, by region to test new places, and by time to test future data. Report each one separately, because they answer different questions.

### 5.3 Label noise

**One breath:** Label noise means that some labels are wrong. Random noise mainly slows learning and lowers the measured score, while systematic noise teaches the model the wrong rule.

**Math:** Let $T_{ij} = P(\tilde y = j \mid y = i)$. If noise depends only on the true class, the noisy posterior is a mixture.

$$
P(\tilde y = j \mid x) = \sum_i T_{ij}\,P(y = i \mid x)
$$

Forward correction trains on $-\log\,(T^\top p(x))_{\tilde y}$. With an exact $T$ that is invertible, it recovers the clean posterior in the large-sample limit.

**Intuition:** With 10 classes, suppose 20% of test labels are replaced by a uniformly random wrong class. Even a perfect model then scores 80%, so noise in the test set also limits what you can measure.

**Next follow-up:** How do you find and handle noisy labels?

**Answer:** Rank examples by out-of-fold loss and send the top ones to a human. Measure annotator agreement as well. Clean the test set first, because every decision depends on it. For training, relabel the worst cases, and consider label smoothing, a robust loss or early stopping.

**One level deeper:** Why does early stopping help? Networks tend to fit the simple, consistent pattern first and memorize wrong labels later. Stopping before that phase keeps more of the clean signal. The danger is that high-loss examples also include rare real cases, so never delete them without review.

### 5.4 Confounded ablations

**One breath:** An ablation is confounded when more than the tested factor changed. The gain may then come from extra parameters, longer training or better tuning.

**Math:** With seeds $s = 1, \dots, S$ shared by both arms, estimate the effect from paired differences.

$$
\hat\Delta = \frac{1}{S}\sum_{s=1}^{S} (a_s - b_s), \qquad \mathrm{SE}(\hat\Delta) = \frac{\mathrm{sd}(a_s - b_s)}{\sqrt{S}}
$$

For two factors $A$ and $B$, the interaction is $m_{AB} - m_A - m_B + m_0$, where $m$ is the metric for each setting.

**Intuition:** If you add a module and also double the training time, you cannot say which change helped.

**Next follow-up:** How do you design a clean ablation?

**Answer:** Change one factor and hold the data, budget and tuning effort equal. Match the parameter count with a neutral replacement when you remove a module. Run several seeds and report the spread. Choose settings on validation data, and touch the test set only at the end.

**One level deeper:** You removed A alone and B alone, and neither changed the result. Can you drop both? You cannot conclude that, because A and B may do the same job. Test the setting without both, which exposes the interaction.

### 5.5 Distribution shift at evaluation

**One breath:** Shift means that the evaluation or deployment data follow a different distribution from the training data. I first ask which part changed, because the inputs, the class rates and the labeling rule need different fixes.

**Math:** The three standard types are as follows.

- **Covariate shift:** $p(x)$ changes and $p(y \mid x)$ stays fixed.
- **Label shift:** $p(y)$ changes and $p(x \mid y)$ stays fixed.
- **Concept shift:** $p(y \mid x)$ changes.

Importance weighting handles covariate shift when the training data cover the target region.

$$
\mathbb{E}_{q}[\ell(x,y)] = \mathbb{E}_{p}\left[\frac{q(x)}{p(x)}\,\ell(x,y)\right]
$$

Label shift allows a direct correction of calibrated probabilities.

$$
q(y \mid x) \propto p(y \mid x)\,\frac{q(y)}{p(y)}
$$

**Worked example:** A model trained at 50% prevalence outputs 0.80. If the true prevalence is 10%, the corrected probability is about 0.31.

**Intuition:** Rain in a new city changes the inputs. A new local traffic rule changes the correct answer for the same input, and no reweighting can fix that.

**Next follow-up:** How do you detect shift before labels arrive?

**Answer:** Compare each feature with KS or Wasserstein, and train a classifier to separate training rows from new rows. Watch the prediction rates and the confidence as well. These checks find changes in the inputs or outputs. Concept shift can leave them unchanged, so keep a steady stream of labeled samples.

**One level deeper:** When does importance weighting fail? It fails when the new region has no training data, because no finite weight can help. It also has high variance when a few weights dominate. Check the effective sample size $(\sum w)^2 / \sum w^2$, and collect data if it is small.

## Part 6: Debugging and rejected alternatives

### 6.1 Debugging a bad run

**One breath:** I shrink the problem until it must work, and then add one part back at a time. The first test is whether the model can overfit one small batch.

**Math:** Check the starting loss first. A balanced $K$-class model with near-zero logits should start near this value.

$$
L_0 = \log K \qquad (K = 10 \Rightarrow L_0 \approx 2.30)
$$

Check a suspicious custom gradient with central differences.

$$
\frac{\partial L}{\partial \theta} \approx \frac{L(\theta+h) - L(\theta-h)}{2h}
$$

**Intuition:** Each test splits the possible causes into two groups.

| Symptom | Likely causes | First check |
|---|---|---|
| The model cannot overfit one batch. | The labels, the loss or the gradient path has a bug. | Inspect one batch and the gradient norm of each layer. |
| The loss becomes NaN. | The rate is too high, or a log or division is unsafe. | Find the first step and layer with a bad value. |
| Training is good and validation is poor. | The model overfits, or the split differs from training. | Compare the metric with train data in evaluation mode. |
| Validation is better than training. | Dropout and augmentation act only in training, or data leaked. | Score both sets in evaluation mode, then audit the split. |
| Offline is good and online is poor. | Features differ, data leaked or the distribution moved. | Replay logged inputs through both paths and compare. |

**Next follow-up:** The model overfits one batch but fails on the full data. What comes next?

**Answer:** The gradient path probably works, so check the learning rate, the data order, the label quality and the capacity. Run a small rate sweep, and then train on 1%, 10% and 100% of the data to see where it breaks.

### 6.2 The five-level "why X over Y" drill

**One breath:** I answer each level with the option I rejected, the evidence and the condition that would change my mind.

The interviewer can go about five levels deep. This general example uses AdamW against SGD with momentum.

1. **Why AdamW?** The model is a transformer, and AdamW reached a stable loss with less tuning.
2. **Why was SGD less stable?** Gradient scales differ across the layers and embeddings, so one global rate fits some parameters poorly.
3. **Why not Adam with L2?** The adaptive ratio also rescales the L2 term, so the decay strength would vary by parameter.
4. **How do you know the gain came from the optimizer?** Both arms had the same tuning budget, schedule family, data and seeds. I say this only if I ran it that way.
5. **When would you switch?** I would test SGD again for a convolutional model with a long budget, or if optimizer memory became the limit.

**Math:** Adam and AdamW store two extra values per parameter, and SGD with momentum stores one. For $n$ parameters in 32-bit floats, the optimizer state is $8n$ bytes against $4n$ bytes.

**Intuition:** The interviewer checks whether each claim rests on evidence. "I did not test that, and this is how I would test it" is a strong answer.

**Next follow-up:** What if you never compared the two?

**Answer:** Say so plainly. Then give the reason for the default choice and describe the smallest experiment that would settle it.

## Rapid-fire questions

1. **What is the gradient of softmax cross-entropy on the logits?** It is $p - y$.
2. **What should the first loss be for 100 balanced classes?** It should be near $\log 100 \approx 4.61$.
3. **How do cross-entropy and KL divergence relate?** Cross-entropy equals the entropy of the target plus the KL from target to prediction, so they share a minimizer for fixed targets.
4. **Which statistic does MAE estimate?** It estimates the conditional median.
5. **What does $\gamma = 0$ give in focal loss?** It gives class-weighted cross-entropy.
6. **What does a lower InfoNCE temperature do?** It puts more weight on the hardest negatives.
7. **How much does momentum 0.9 multiply a constant gradient step?** It multiplies the step by 10 in the long run.
8. **What is the size of the first Adam step?** It is about the learning rate, whatever the gradient scale.
9. **Is L2 the same as weight decay?** They match for plain SGD after rescaling, and they differ for Adam.
10. **What does label smoothing do?** It mixes the target with a uniform distribution, which limits the logit gaps and can reduce overconfidence.
11. **Is dropout active at test time?** It is off by default. Monte Carlo dropout keeps it on to estimate uncertainty.
12. **What happens if you forget evaluation mode?** Dropout stays random, and batch normalization uses batch statistics, so the scores are noisy or wrong.
13. **What does ROC AUC mean?** It is the chance that a random positive scores above a random negative, with ties counted as half.
14. **What is the average precision of a random ranker?** It is about equal to the prevalence.
15. **Does temperature scaling change accuracy?** It does not, because dividing logits by a positive number keeps their order.
16. **Can ECE be low for a useless model?** It can, because a base-rate predictor is calibrated.
17. **What does KS equal for two disjoint samples?** It equals 1, however far apart they are.
18. **How do you compute $W_1$ for two equal-size samples in one dimension?** Sort both and average the absolute differences.
19. **When do you fit the scaler?** Fit it on the training part only, after the split.
20. **Why is a random split wrong for video frames?** Neighboring frames are near copies, so the test set is no longer new.
21. **Why should you clean test labels first?** All model choices depend on the test and validation scores.
22. **What is the smallest honest ablation?** It changes one factor, keeps equal budgets and reports several seeds.
23. **Which shift can input monitoring miss?** It can miss concept shift, because $p(x)$ may stay the same.
24. **How wide is a 95% interval for 73% accuracy on 1,000 independent examples?** It is about plus or minus 2.8 points.
25. **What does early stopping resemble?** It resembles L2 regularization with strength near $1/(\eta t)$ on a quadratic loss.

## Mistakes to avoid

- A long lecture is a mistake here. Give the short answer and let the interviewer choose the next step.
- Do not quote a number from your project that you cannot trace to a record.
- Do not call a model calibrated because it reports uncertainty. Name the metric and the data.
- Do not treat a rule of thumb as a theorem. Say that it is a default and explain how you would test it.
- If the interviewer redirects you, stop the current point and answer the new question at once.
