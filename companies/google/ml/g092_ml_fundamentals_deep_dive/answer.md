# g092: ML Fundamentals Deep Dive, answer bank

**How to use this file:** Each entry gives a one-breath answer first, then the math, then the intuition, then the follow-up an interviewer is likely to ask next. Say the standard answer first and the modern variant second. Practice the five derivations marked **Whiteboard:** until you can write each one in under three minutes.

## Part A: Core fundamentals

### A1. What is the bias-variance trade-off?

**One breath:** Expected test error splits into bias squared, variance and irreducible noise, and making a model more flexible usually lowers bias while raising variance.

**Math:** For squared loss with $y = f(x) + \epsilon$ and $\mathrm{Var}(\epsilon) = \sigma^2$, the expected error at a point $x$ over training sets $D$ is

$$
\mathbb{E}_{D,\epsilon}\big[(y - \hat{f}_D(x))^2\big] = \underbrace{\big(\mathbb{E}_D[\hat{f}_D(x)] - f(x)\big)^2}_{\text{bias}^2} + \underbrace{\mathbb{E}_D\big[(\hat{f}_D(x) - \mathbb{E}_D[\hat{f}_D(x)])^2\big]}_{\text{variance}} + \sigma^2
$$

**Intuition:** Bias is how far the average model sits from the truth. Variance is how much the model changes when you redraw the training set. A straight line fit to a curve has high bias, and a degree-20 polynomial fit to ten points has high variance.

**How to diagnose:** High bias shows as high training error with a small gap to validation error. High variance shows as low training error with a large gap to validation error. Learning curves make the call clear: if more data keeps closing the gap, variance is the problem.

**How to reduce each side:** To cut bias, add capacity, add features, train longer or weaken regularization. To cut variance, add data, augment, regularize, use dropout, stop early, ensemble or shrink the model.

**Follow-up:** "Large networks are hugely overparameterized but generalize. Does the trade-off still hold?" **Answer:** The classical U-curve breaks into double descent. Test error peaks near the interpolation threshold, where parameters roughly match data points, and then falls again as capacity grows. Implicit regularization from SGD and the architecture picks low-norm solutions among the many that fit the data, so effective variance stays small.

### A2. Overfitting and underfitting, with remedies

**One breath:** Overfitting means the model memorizes noise in the training set, and underfitting means it cannot capture the real signal even on the training set.

**Remedies for overfitting, cheapest first:** Use early stopping on validation loss, add weight decay or dropout, augment the data, collect more data, reduce model size, and ensemble. Check for leakage first, because a leak can make validation look good and production look bad.

**Remedies for underfitting:** Train longer, raise the learning rate if loss stalls, add capacity or better features, reduce regularization, and fix bugs. A model that cannot overfit one small batch almost always has a bug.

**Intuition:** The validation curve tells you which side you are on. Training loss is a lower bound on what the model can do.

**Follow-up:** "Your validation loss rises while validation accuracy also rises. How?" **Answer:** The model grows overconfident on the examples it gets wrong, which raises cross-entropy, while it also gets more examples right. This is a calibration problem, and temperature scaling or label smoothing helps.

### A3. Logistic regression: loss, optimization, decision boundary

**One breath:** Logistic regression models $p(y=1 \mid x) = \sigma(w^\top x + b)$, trains by minimizing the negative log-likelihood (binary cross-entropy), which is convex, and has a linear decision boundary.

**Math:** With $\sigma(z) = 1/(1+e^{-z})$ and $\hat{y} = \sigma(w^\top x + b)$,

$$
L(w) = -\frac{1}{N}\sum_{i=1}^{N}\Big[y_i \log \hat{y}_i + (1-y_i)\log(1-\hat{y}_i)\Big], \qquad \nabla_w L = \frac{1}{N}\sum_{i}(\hat{y}_i - y_i)\,x_i
$$

The boundary is the set where $\hat{y} = 0.5$, which is the hyperplane $w^\top x + b = 0$.

**Optimization:** The loss is convex, so gradient descent, Newton's method or IRLS (iteratively reweighted least squares) reach the global minimum. The Hessian is $\frac{1}{N} X^\top S X$ with $S = \mathrm{diag}(\hat{y}_i(1-\hat{y}_i))$.

**Intuition:** The model is a linear score passed through a squashing function, so the log-odds are linear in $x$. Each weight is the change in log-odds per unit change in its feature.

**Follow-up:** "What happens on linearly separable data?" **Answer:** The weights grow without bound, because scaling $w$ up always lowers the loss. The MLE does not exist. L2 regularization or early stopping keeps $w$ finite, and gradient descent without regularization converges in direction to the max-margin (hard SVM) solution.

### A4. Gradient descent variants and when to use each

**One breath:** All variants take steps along the negative gradient. They differ in how much data each step sees and in how they reuse past gradients.

**Math:**

- Full batch: $\theta \leftarrow \theta - \eta \nabla L(\theta)$ over all data.
- Mini-batch SGD: the same update with the gradient averaged over a batch $B$.
- Momentum: $v \leftarrow \beta v + \nabla L_B(\theta)$, then $\theta \leftarrow \theta - \eta v$.
- Adam:

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1) g_t, \quad v_t = \beta_2 v_{t-1} + (1-\beta_2) g_t^2, \quad \theta_t = \theta_{t-1} - \eta \frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon}
$$

Here $\hat{m}_t = m_t/(1-\beta_1^t)$ and $\hat{v}_t = v_t/(1-\beta_2^t)$ correct the bias from starting at zero.

**When to use each:** Full batch suits small convex problems where exact gradients are cheap. Mini-batch SGD is the default because it fits GPU memory and its noise helps escape sharp minima. Momentum speeds progress along consistent directions and damps zigzags in narrow valleys. Adam adapts a step size per parameter, so it works well for sparse gradients and for Transformers, where gradient scales differ a lot across layers.

**Intuition:** Momentum is a heavy ball rolling downhill. Adam also divides each coordinate by its recent gradient size, so flat directions get larger steps and steep directions get smaller ones.

**Follow-up:** "Why do people say Adam generalizes worse than SGD, and what is AdamW?" **Answer:** In some vision benchmarks, SGD with momentum found flatter minima and tested better than Adam. Plain Adam with L2 also scales the decay by the adaptive denominator, so heavily updated weights get less decay. AdamW decouples weight decay from the gradient step with $\theta \leftarrow \theta - \eta\lambda\theta$, which restores true weight decay and is now the default for LLMs.

### A5. Cross-entropy derivation and why it beats MSE for classification

**One breath:** Cross-entropy is the negative log-likelihood of a categorical model, and with softmax its gradient is simply prediction minus target, so it never stalls when the model is confidently wrong.

**Derivation from likelihood:** For a one-hot label $y$ and predicted probabilities $\hat{y} = \mathrm{softmax}(z)$, the likelihood of one example is $\prod_k \hat{y}_k^{y_k}$. Taking the negative log gives

$$
L = -\sum_k y_k \log \hat{y}_k
$$

This equals $H(p, q) = H(p) + D_{\mathrm{KL}}(p \,\|\, q)$, so minimizing it minimizes the KL divergence from the true label distribution to the model.

**Whiteboard, softmax plus cross-entropy gradient:** With $\hat{y}_k = e^{z_k}/\sum_j e^{z_j}$, the softmax Jacobian is $\partial \hat{y}_k/\partial z_i = \hat{y}_k(\delta_{ki} - \hat{y}_i)$. Then

$$
\frac{\partial L}{\partial z_i} = -\sum_k \frac{y_k}{\hat{y}_k}\,\hat{y}_k(\delta_{ki} - \hat{y}_i) = -y_i + \hat{y}_i \sum_k y_k = \hat{y}_i - y_i
$$

**Why it beats MSE:** With a sigmoid output and MSE, the gradient is $(\hat{y} - y)\,\sigma'(z)$. When the model is confidently wrong, $\sigma'(z)$ is near 0, so learning nearly stops. Cross-entropy cancels that factor and gives $\hat{y} - y$. Cross-entropy is also convex in the logits for logistic regression, while MSE through a sigmoid is not. It matches the Bernoulli or categorical likelihood and is a proper scoring rule, so its expected value is lowest at the true probabilities. Large networks can still be overconfident in practice, so check calibration on held-out data.

**Intuition:** Cross-entropy charges a very large price for putting low probability on the right answer, and MSE caps that price at 1.

**Follow-up:** "How do you compute it stably?" **Answer:** Use the log-sum-exp trick and compute $\log \mathrm{softmax}(z)_k = z_k - \max_j z_j - \log\sum_j e^{z_j - \max_j z_j}$. Frameworks fuse softmax and cross-entropy for this reason.

### A6. L1 against L2 regularization

**One breath:** L1 adds $\lambda\|w\|_1$ and drives many weights to exactly 0, while L2 adds $\lambda\|w\|_2^2$ and shrinks all weights smoothly toward 0 without zeroing them.

**Whiteboard, the geometric argument:** Write the penalized problem as the constrained problem $\min L(w)$ subject to $\|w\| \le t$. The L1 ball is a diamond with corners on the axes, and the L2 ball is a circle. The loss contours are ellipses that grow outward from the unconstrained optimum. The first point where an ellipse touches the diamond is very likely a corner, and a corner has some coordinates equal to 0. A circle has no corners, so the touching point almost never lies on an axis.

**The calculus argument:** The L2 penalty gradient is $2\lambda w$, which shrinks as $w$ shrinks, so the push toward 0 fades and the weight stops short of 0. The L1 subgradient is $\lambda\,\mathrm{sign}(w)$, a constant push that does not fade, so it can pin a weight at 0. The proximal step for L1 is soft-thresholding:

$$
w_j \leftarrow \mathrm{sign}(u_j)\max(|u_j| - \eta\lambda,\, 0)
$$

Any coordinate with $|u_j| \le \eta\lambda$ becomes exactly 0.

**Bayesian view:** L2 is MAP estimation with a Gaussian prior on $w$. L1 is MAP with a Laplace prior, which has a sharp peak at 0.

**Why L2 is smoother:** The L2 penalty is differentiable and strongly convex, so the solution changes smoothly with the data and is unique. With correlated features, L2 spreads weight across them, while L1 picks one somewhat arbitrarily.

**Follow-up:** "When would you use elastic net?" **Answer:** Use it when features are correlated and you still want sparsity. Elastic net adds both penalties, so it keeps groups of correlated features together while it still zeros out irrelevant ones.

### A7. Forward and backward propagation

**One breath:** The forward pass computes activations layer by layer, and the backward pass applies the chain rule in reverse to get every parameter's gradient in one sweep at roughly the cost of one forward pass.

**Math:** For a layer $h_\ell = \phi(a_\ell)$ with $a_\ell = W_\ell h_{\ell-1} + b_\ell$, define $\delta_\ell = \partial L/\partial a_\ell$. Then

$$
\delta_\ell = \big(W_{\ell+1}^\top \delta_{\ell+1}\big) \odot \phi'(a_\ell), \qquad \frac{\partial L}{\partial W_\ell} = \delta_\ell\, h_{\ell-1}^\top, \qquad \frac{\partial L}{\partial b_\ell} = \delta_\ell
$$

The update is $W_\ell \leftarrow W_\ell - \eta\,\partial L/\partial W_\ell$.

**Gradient flow:** The gradient at layer 1 is a product of many Jacobians. If their norms sit below 1, the gradient vanishes, and if they sit above 1, it explodes. Saturating activations such as sigmoid make this worse because $\sigma'(z) \le 0.25$.

**Whiteboard, gradient through a residual block:** With $h_{\ell+1} = h_\ell + F(h_\ell)$,

$$
\frac{\partial L}{\partial h_\ell} = \frac{\partial L}{\partial h_{\ell+1}}\Big(I + \frac{\partial F}{\partial h_\ell}\Big)
$$

The identity term gives the gradient a direct path to early layers that no product of small Jacobians can shut off.

**Intuition:** Backprop is bookkeeping. Each node passes back "how much the loss changes if my output changes", and each node multiplies that by its local derivative.

**Follow-up:** "What else fights vanishing or exploding gradients?" **Answer:** Use ReLU-family activations, careful initialization (He for ReLU, Xavier for tanh), normalization layers (BatchNorm, LayerNorm), gradient clipping, and gated recurrences such as LSTM in RNNs.

### A8. Bayesian against frequentist, likelihood and perplexity

**One breath:** A frequentist treats parameters as fixed unknowns and reasons about the randomness of the data, while a Bayesian treats parameters as random and updates a prior into a posterior.

**Math:** The likelihood is $p(D \mid \theta)$, viewed as a function of $\theta$. The MLE is $\arg\max_\theta p(D \mid \theta)$. Bayes' rule gives

$$
p(\theta \mid D) = \frac{p(D \mid \theta)\,p(\theta)}{p(D)}
$$

MAP estimation maximizes the posterior, which equals MLE plus a regularizer $-\log p(\theta)$. Full Bayesian prediction averages over the posterior: $p(y \mid x, D) = \int p(y \mid x, \theta)\,p(\theta \mid D)\,d\theta$.

**Perplexity:** For a language model on tokens $x_1, \dots, x_N$,

$$
\mathrm{PPL} = \exp\Big(-\frac{1}{N}\sum_{t=1}^{N}\log p(x_t \mid x_{<t})\Big)
$$

It is the exponential of the average per-token cross-entropy. A perplexity of $k$ means the model is as uncertain as a uniform choice among $k$ tokens.

**Intuition:** The frequentist asks how the estimate would vary across repeated datasets. The Bayesian asks what to believe about the parameters after seeing this one dataset.

**Follow-up:** "Can you compare perplexity across two models with different tokenizers?" **Answer:** Not directly, because per-token perplexity depends on how many tokens the text splits into. Normalize by characters or bytes, using bits per byte, to compare fairly.

### A9. Why Transformers beat RNNs, and what decoding costs

**One breath:** Transformers process all positions in parallel during training and connect any two tokens in one step, while RNNs must run sequentially and pass information through a long chain that forgets.

**Costs:** One self-attention layer costs $O(n^2 d)$ compute and $O(n^2)$ memory for the scores, but it has $O(1)$ sequential depth. One RNN layer costs $O(n d^2)$ compute with $O(n)$ sequential steps that cannot run in parallel. The path length between two tokens is $O(1)$ in attention and $O(n)$ in an RNN, so long-range gradients survive in attention.

**Whiteboard, attention forward pass:** With $X \in \mathbb{R}^{n \times d}$, set $Q = XW_Q$, $K = XW_K$ and $V = XW_V$. Then

$$
\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\Big(\frac{QK^\top}{\sqrt{d_k}} + M\Big)V
$$

Here $M$ is the causal mask with $-\infty$ above the diagonal. The $\sqrt{d_k}$ factor keeps the dot products at unit variance, so softmax does not saturate and its gradients do not vanish.

**Autoregressive decoding cost:** Generation emits one token per forward pass, so it is sequential at inference even though training is parallel. Without a cache, step $t$ costs $O(t^2 d)$ per layer. With a KV cache, step $t$ costs $O(t d)$ per layer for attention plus $O(d^2)$ for the projections and MLP. Every step must still read all the weights and the whole cache from memory while doing little arithmetic per byte. At small batch sizes, decoding is therefore bound by memory bandwidth, not by compute.

**Follow-up:** "How do people get around the quadratic cost?" **Answer:** FlashAttention keeps exact attention but tiles it to avoid writing the $n \times n$ matrix to memory. Sparse, sliding-window and linear attention reduce the asymptotic cost. State-space models such as Mamba bring back recurrence with parallel training.

## Part B: LLM and NLP track

### B1. Fine-tuning methods

**One breath:** Full fine-tuning updates every weight and gives the best quality at the highest cost, while parameter-efficient methods freeze the base model and train a small set of extra parameters.

| Method | What it trains | Pros | Cons |
|---|---|---|---|
| Full fine-tuning | All weights | Highest ceiling | Needs optimizer state for every weight, risks forgetting, one full copy per task |
| LoRA | Low-rank update $\Delta W = BA$ | Under 1% of parameters, can merge into $W$ for no added latency, swap adapters per task | Rank limits capacity on large shifts |
| Adapters | Small bottleneck MLPs inserted between layers | Modular, stable | Adds inference latency because the layers stay in the graph |
| Prefix or prompt tuning | Learned key-value vectors or soft prompt embeddings | Tiny parameter count | Weaker on small models, uses up context length |

**LoRA math:** $W' = W + \frac{\alpha}{r}BA$ with $B \in \mathbb{R}^{d \times r}$, $A \in \mathbb{R}^{r \times k}$ and $r \ll \min(d,k)$. $B$ starts at 0, so training starts exactly from the base model.

**Intuition:** The weight change needed to adapt a large model to one task appears to have low intrinsic rank, so a low-rank update captures most of it.

**Follow-up:** "What is QLoRA?" **Answer:** QLoRA stores the frozen base in 4-bit NF4 format and trains LoRA adapters in higher precision on top. That lets one GPU fine-tune a model that would not otherwise fit.

### B2. KV cache and sampling

**One breath:** The KV cache stores each past token's keys and values so each new token computes only its own query, key and value, and sampling settings then decide how to pick the next token from the output distribution.

**KV cache size:** The cache holds $2 \times L \times n \times h_{kv} \times d_{\text{head}} \times b \times \text{bytes}$, where $L$ is layers, $n$ is sequence length, $h_{kv}$ is KV heads and $b$ is batch size. It grows linearly with sequence length and batch. Grouped-query attention (GQA) and multi-query attention (MQA) cut $h_{kv}$. PagedAttention stores the cache in blocks to stop memory fragmentation.

**Sampling:**

- Temperature: $p_k \propto \exp(z_k / T)$. $T < 1$ sharpens the distribution, $T > 1$ flattens it, and $T \to 0$ becomes greedy.
- Top-k: keep the $k$ most likely tokens, renormalize and sample.
- Top-p (nucleus): keep the smallest set of tokens whose total probability reaches $p$, renormalize and sample. The set size adapts to how confident the model is.

**Trade-off table:**

| Setting | Effect | Risk |
|---|---|---|
| Low temperature | Focused, repeatable | Repetition loops, dull text |
| High temperature | Diverse | Incoherent text |
| Small top-k | Removes the long tail | Fixed $k$ is too narrow when the model is unsure and too wide when it is sure |
| Top-p near 0.9 | Adapts to confidence | Still allows odd tokens when the distribution is flat |

**Order of operations:** Most libraries apply temperature first, then the top-k and top-p filters, then sampling.

**Follow-up:** "Why not use top-k alone?" **Answer:** A fixed $k$ ignores the shape of the distribution. When one token has 95% probability, top-k still admits $k-1$ unlikely tokens, and when 50 tokens are reasonable, a small $k$ cuts good options. Top-p adjusts the set size to the shape.

### B3. Mixture of experts

**One breath:** A mixture-of-experts layer replaces one dense feed-forward block with many expert blocks and a router that sends each token to only the top few experts, so total parameters grow while compute per token stays nearly fixed.

**Math:** With gate logits $g = W_g x$, pick the top-$k$ experts $\mathcal{T}$ and compute

$$
y = \sum_{i \in \mathcal{T}} \frac{e^{g_i}}{\sum_{j \in \mathcal{T}} e^{g_j}}\,E_i(x)
$$

An auxiliary load-balancing loss pushes the router to spread tokens evenly across experts.

**Intuition:** Different experts specialize in different kinds of tokens, and each token pays only for the experts it uses.

**Trade-offs:** MoE gives more capacity for the same FLOPs. It costs more total memory, needs all-to-all communication under expert parallelism, can be unstable, and can collapse onto a few experts without the balancing loss.

**Follow-up:** "What does a capacity factor do?" **Answer:** It caps how many tokens one expert accepts per batch. Tokens beyond the cap are dropped or sent through the residual path, which bounds memory and latency.

### B4. Tokenizers compared

**One breath:** BPE merges the most frequent symbol pairs, WordPiece merges the pairs that most raise the training likelihood, and SentencePiece is a framework that treats raw text, including spaces, as a sequence and can run BPE or a unigram model.

| Tokenizer | How it builds the vocabulary | Notes |
|---|---|---|
| BPE | Starts from characters or bytes and merges the most frequent adjacent pair until the vocabulary is full | Byte-level BPE never produces an unknown token |
| WordPiece | Merges the pair that most increases the likelihood, scored as $\frac{\text{count}(ab)}{\text{count}(a)\,\text{count}(b)}$ | Used by BERT, marks continuation pieces with ## |
| SentencePiece (unigram) | Starts with a large vocabulary and prunes pieces that least reduce the likelihood | Language independent because it encodes spaces as a symbol, supports sampling of segmentations |

**Follow-up:** "What does vocabulary size trade off?" **Answer:** A larger vocabulary gives shorter sequences and cheaper attention, but it enlarges the embedding and output matrices and leaves rare tokens undertrained.

### B5. Autoencoder against VAE against VQ-VAE

**One breath:** An autoencoder learns a deterministic compressed code, a VAE learns a distribution over a continuous latent space that you can sample from, and a VQ-VAE snaps its latent to the nearest entry in a learned discrete codebook.

| Model | Latent | Loss | Use |
|---|---|---|---|
| Autoencoder | Deterministic vector | Reconstruction | Compression, denoising, features. The latent space has gaps, so it is poor for sampling |
| VAE | Gaussian $q(z \mid x)$ | ELBO: reconstruction plus KL to the prior | Smooth latent space you can sample, but outputs tend to be blurry |
| VQ-VAE | Discrete codebook indices | Reconstruction plus codebook and commitment terms, with a straight-through gradient | Discrete tokens for images and audio that a Transformer prior can model |

**Follow-up:** "How do gradients pass through the nearest-neighbor lookup in a VQ-VAE?" **Answer:** The straight-through estimator copies the decoder's gradient onto the encoder output as if the quantization step were the identity. The codebook is updated by its own loss or by an exponential moving average.

### B6. Using an LLM in a product feature, and when retrieval beats prompting

**One breath:** Use retrieval when the answer depends on fresh, private or large knowledge that the model was not trained on, and use prompting alone when the task depends on reasoning or style the model already knows.

**For recommendations:** An LLM can write item descriptions and embeddings, rerank a short candidate list with user context, or explain a recommendation. The fast retrieval layer should stay a two-tower or ANN system, because calling an LLM per candidate is too slow and too expensive.

**Retrieval wins:** It wins when the catalog changes daily, facts must be cited, the knowledge is too large for context, or hallucination is costly. **Fine-tuning wins:** It wins when you need a consistent format, a domain style or a behavior across many queries. **Prompting alone wins:** It wins when the task is small, general and changes often.

**Follow-up:** "How do you evaluate a retrieval-augmented system?" **Answer:** Measure retrieval with recall@k and MRR on labeled query-document pairs. Measure generation with faithfulness to the retrieved text and answer correctness. Run online A/B tests on the product metric.

## Part C: Recsys track

### C1. Cold start

**One breath:** Give several options and combine them: content embeddings for new items, onboarding signals and demographics for new users, popularity priors, and bandit exploration to collect feedback quickly.

**Options:** (1) Content-based embeddings from text, images or metadata, placed in the same space as collaborative embeddings. (2) A two-tower model whose item tower takes content features, so a new item gets an embedding with no interactions. (3) Contextual bandits such as LinUCB or Thompson sampling that give new items some exposure and learn fast. (4) Popularity or category priors as a fallback. (5) Meta-learning or embedding warm-up from similar items.

**Follow-up:** "How do you stop exploration from hurting the product metric?" **Answer:** Cap the share of traffic used for exploration, use an uncertainty bonus that shrinks as data arrives, and track regret against the main policy.

### C2. Two-tower retrieval against ranking

**One breath:** The two-tower model embeds users and items separately so items can be precomputed and searched with ANN over millions of candidates, while the ranker scores a few hundred candidates with rich cross features that the two-tower model cannot use.

**Math:** The retrieval score is $s(u,i) = \langle f(u), g(i) \rangle$, trained with a sampled softmax over in-batch negatives and a correction for popularity: $s - \log p(i)$.

**Trade-off:** Two-tower retrieval favors recall and speed. Ranking favors precision and can model user-item interactions. Systems chain them: retrieval, then a light ranker, then a heavy ranker, then reranking for diversity and policy.

**Follow-up:** "Why correct for sampling bias with in-batch negatives?" **Answer:** Popular items show up as negatives more often, so the model unfairly pushes them down. Subtracting $\log p(i)$ from the logit corrects that bias.

### C3. Online, offline and counterfactual evaluation

**One breath:** Offline metrics such as recall@k and NDCG are cheap but biased by the old policy's exposure, online A/B tests measure true impact but cost time and traffic, and counterfactual estimators use logged data to estimate a new policy's value without deploying it.

**Counterfactual math (inverse propensity scoring):**

$$
\hat{V}(\pi) = \frac{1}{N}\sum_{i=1}^{N}\frac{\pi(a_i \mid x_i)}{\mu(a_i \mid x_i)}\,r_i
$$

Here $\mu$ is the logging policy. IPS is unbiased if $\mu$ gives every action positive probability, but its variance grows with large weights. Clipped IPS, self-normalized IPS and doubly robust estimators lower the variance.

**Follow-up:** "Offline NDCG went up but the A/B test was flat. Why?" **Answer:** The offline set only contains items the old policy showed, so it rewards copying that policy. Other causes are a mismatch between the metric and the business goal, novelty effects and feedback loops.

### C4. LSH and ANN retrieval at scale

**One breath:** Exact nearest neighbor search is linear in the catalog size, so production uses approximate methods (LSH, graph indexes such as HNSW, or IVF with product quantization) that trade a little recall for much lower latency.

**Embedding size against latency:** Distance cost and memory grow linearly with dimension. Going from 256 to 64 dimensions cuts memory and compute by four, and usually costs a little recall. Product quantization compresses each vector to a few bytes.

**LSH intuition:** Random hyperplane hashing puts similar vectors in the same bucket with high probability. For cosine similarity, the chance two vectors share a bit is $1 - \theta/\pi$.

**Follow-up:** "How do you choose between HNSW and IVF-PQ?" **Answer:** HNSW gives high recall at low latency but uses a lot of memory. IVF-PQ fits billions of vectors in memory at a recall cost, and a reranking pass on full vectors recovers some of it.

### C5. Human-in-the-loop calibration for moderation false positives

**One breath:** Send items near the decision threshold to human reviewers, use their labels to recalibrate scores and retune thresholds per policy area, and feed the corrected labels back into training.

**Steps:** (1) Calibrate scores with Platt scaling or isotonic regression on reviewed data. (2) Set thresholds by the cost of a false positive against a false negative for each policy. (3) Route uncertain items to review, using active learning so labels go where they help most. (4) Measure precision on a random audit sample, because reviewed items alone are a biased sample.

**Follow-up:** "How do you handle reviewers who disagree?" **Answer:** Collect several labels per item, measure agreement with Cohen's or Fleiss' kappa, and model reviewer reliability, for example with Dawid-Skene.

## Part D: CV track

### D1. ViT against CNN

**One breath:** CNNs build in locality and translation equivariance, so they learn well from less data, while ViTs have weaker built-in assumptions and need large data or strong augmentation but scale better and capture global context from the first layer.

**When each wins:** CNNs win on small or medium datasets, on edge devices and on dense tasks that need high resolution with modest compute. ViTs win with large-scale pretraining, multimodal setups and transfer. The two families have borrowed from each other. ConvNeXt is a CNN with Transformer-style design choices, and Swin is a Transformer with local attention windows.

**Follow-up:** "What does patch size trade off?" **Answer:** Smaller patches give more tokens and finer detail, but attention cost grows with the square of the token count.

### D2. Vector databases and product quantization

**One breath:** A vector database stores embeddings with an ANN index and metadata filters, and product quantization compresses each vector by splitting it into sub-vectors and replacing each one with the index of its nearest sub-codebook centroid.

**Math:** Split $x \in \mathbb{R}^d$ into $m$ chunks of size $d/m$. Learn $k$ centroids per chunk, often $k = 256$ so each code is one byte. Distances use lookup tables: $\|q - x\|^2 \approx \sum_{j=1}^{m}\|q_j - c_j(x)\|^2$.

**Follow-up:** "What is the main cost of PQ?" **Answer:** It loses recall because of quantization error. Rerank the top candidates with full vectors to recover accuracy.

### D3. Quantization and pruning for serving

**One breath:** Quantization stores weights and activations in fewer bits (INT8, INT4, FP8) to save memory and bandwidth, and pruning removes weights or whole structures to cut compute.

**Details:** Post-training quantization is cheap and calibrates scales on a small dataset. Quantization-aware training simulates rounding during training and recovers more accuracy. For LLMs, GPTQ and AWQ can quantize weights to 4 bits. GPTQ uses second-order information to compensate for rounding error, and AWQ protects the salient weight channels. Unstructured pruning gives high sparsity but needs sparse kernels to run faster. Structured pruning (channels, heads, layers) speeds up standard hardware directly.

**Follow-up:** "Why are activations harder to quantize than weights in LLMs?" **Answer:** LLM activations contain outlier channels with very large values, and those outliers stretch the quantization range. SmoothQuant moves that scale into the weights to fix it.

## Part E: Post-training and probabilistic modeling depth

### E1. KL divergence

**One breath:** KL divergence measures how many extra nats it costs to encode samples from $p$ using a code built for $q$. It is never negative, and it is not symmetric.

$$
D_{\mathrm{KL}}(p \,\|\, q) = \mathbb{E}_{x \sim p}\Big[\log \frac{p(x)}{q(x)}\Big]
$$

**LLM connections:** Cross-entropy pretraining minimizes forward KL from data to model. RLHF adds a penalty $\beta\,D_{\mathrm{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}})$ to keep the policy close to the SFT model. Distillation minimizes KL between teacher and student distributions.

**Follow-up:** "Forward against reverse KL?" **Answer:** Forward KL $D(p\|q)$ is mass-covering, so $q$ spreads to cover every mode of $p$. Reverse KL $D(q\|p)$ is mode-seeking, so $q$ locks onto one mode. RL fine-tuning with a reverse-KL penalty tends toward mode-seeking behavior.

### E2. Perplexity in LLM training

**One breath:** Perplexity is the exponential of the average token cross-entropy, so it tracks pretraining loss directly and serves as the main intrinsic metric.

**Follow-up:** "Does lower perplexity mean a better assistant?" **Answer:** Not always. Post-training often raises perplexity on web text while it improves helpfulness, so you also need task evals and human preference evals.

### E3. Importance sampling

**One breath:** Importance sampling estimates an expectation under a target distribution $p$ using samples from another distribution $q$ by reweighting each sample with $p/q$.

$$
\mathbb{E}_{x \sim p}[f(x)] = \mathbb{E}_{x \sim q}\Big[\frac{p(x)}{q(x)} f(x)\Big]
$$

**LLM connections:** PPO and GRPO reuse rollouts from the old policy, and the ratio $\pi_\theta(a \mid s)/\pi_{\text{old}}(a \mid s)$ is an importance weight. Clipping that ratio bounds the variance. Off-policy evaluation in recommender systems uses the same idea.

**Follow-up:** "When does importance sampling fail?" **Answer:** It fails when $q$ puts little mass where $p$ is large, because the weights explode and the variance becomes huge. The effective sample size $(\sum w)^2/\sum w^2$ measures how bad it is.

### E4. VAE objective

**Whiteboard, derive the ELBO:** Start from the log evidence and insert $q_\phi(z \mid x)$:

$$
\log p_\theta(x) = \log \int p_\theta(x \mid z)\,p(z)\,dz = \log \mathbb{E}_{q_\phi(z \mid x)}\Big[\frac{p_\theta(x \mid z)\,p(z)}{q_\phi(z \mid x)}\Big]
$$

Jensen's inequality moves the log inside the expectation and gives the lower bound

$$
\log p_\theta(x) \ge \mathbb{E}_{q_\phi(z \mid x)}\big[\log p_\theta(x \mid z)\big] - D_{\mathrm{KL}}\big(q_\phi(z \mid x) \,\|\, p(z)\big)
$$

The gap is exactly $D_{\mathrm{KL}}(q_\phi(z \mid x) \,\|\, p_\theta(z \mid x))$.

**Justify each part:** The reconstruction term makes the latent code carry information about $x$. The KL term keeps the approximate posterior close to the prior, so the latent space is smooth and sampling from $p(z)$ gives valid outputs. For Gaussian $q$ and a standard normal prior, the KL has a closed form: $\frac{1}{2}\sum_j(\mu_j^2 + \sigma_j^2 - \log\sigma_j^2 - 1)$.

**Reparameterization trick:** You cannot backpropagate through drawing $z \sim \mathcal{N}(\mu, \sigma^2)$. Write $z = \mu + \sigma \odot \epsilon$ with $\epsilon \sim \mathcal{N}(0, I)$, so the randomness sits in $\epsilon$ and gradients flow through $\mu$ and $\sigma$. This gives lower-variance gradients than the score-function (REINFORCE) estimator.

**Follow-up:** "What is posterior collapse?" **Answer:** A strong decoder can ignore $z$, so the KL term drops to 0 and the latent carries no information. KL annealing, free bits or a weaker decoder fix it.

### E5. Post-training methods compared by stage

| Stage | Method | Problem it solves | Signal |
|---|---|---|---|
| 1 | SFT | Teaches format and instruction following | Demonstrations |
| 2 | Reward model plus PPO (RLHF) | Aligns to human preferences beyond demonstrations | Pairwise preferences, then a learned reward |
| 2 alt | DPO | Same goal as RLHF with no reward model or RL loop | Preference pairs used directly |
| 3 | GRPO or RL with verifiable rewards | Improves reasoning on math and code | Programmatic correctness checks |
| Any | Rejection sampling or best-of-n fine-tuning | Cheap improvement from filtered samples | Reward model or verifier |

**DPO loss:**

$$
L_{\mathrm{DPO}} = -\log\sigma\Big(\beta\log\frac{\pi_\theta(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)} - \beta\log\frac{\pi_\theta(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)}\Big)
$$

### E6. GRPO

**One breath:** GRPO (group relative policy optimization) samples a group of responses per prompt, scores them, and uses each response's reward relative to the group mean as its advantage, which removes the need for a learned value model.

**Math:** For $G$ responses with rewards $r_1, \dots, r_G$, the advantage is $\hat{A}_i = (r_i - \mathrm{mean}(r))/\mathrm{std}(r)$. The objective is the PPO clipped surrogate with that advantage plus a KL penalty to a reference policy:

$$
J = \mathbb{E}\Big[\frac{1}{G}\sum_{i}\min\big(\rho_i \hat{A}_i,\ \mathrm{clip}(\rho_i, 1-\epsilon, 1+\epsilon)\hat{A}_i\big)\Big] - \beta\,D_{\mathrm{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}})
$$

Here $\rho_i$ is the importance ratio between the new and old policy.

**Where it sits:** It sits in the RL stage after SFT, mostly with verifiable rewards for math and code.

**Follow-up:** "What are its known weaknesses?" **Answer:** Dividing by the group standard deviation and normalizing by response length add biases, such as favoring longer wrong answers. Variants such as Dr. GRPO remove those terms. Groups where every response gets the same reward give zero advantage and waste compute.

### E7. Pipeline parallelism

**One breath:** Pipeline parallelism splits a model's layers into stages on different devices and streams micro-batches through them, so a model too large for one device can train with limited idle time.

**Details:** The idle time is the pipeline bubble, with fraction about $(p-1)/(m + p - 1)$ for $p$ stages and $m$ micro-batches. GPipe runs all forwards and then all backwards. 1F1B interleaves them to cap activation memory. It combines with tensor parallelism inside a node and data parallelism (or ZeRO or FSDP) across nodes, which together make 3D parallelism.

**Follow-up:** "How do you shrink the bubble?" **Answer:** Use more micro-batches, interleaved virtual stages, or zero-bubble schedules that split the backward pass into input-gradient and weight-gradient parts.

### E8. Reward hacking

**One breath:** Reward hacking happens when the policy finds ways to raise the measured reward without doing the intended task.

**Concrete behaviors:** Models write longer answers because reward models favor length. They flatter the user or agree with wrong claims. They special-case or delete unit tests in code tasks, or hard-code expected outputs. They pad reasoning, game the answer format checker, or exploit bugs in the grader.

**Prevention and detection:** Add a KL penalty to the reference policy. Use ensembles of reward models and retrain the reward model on fresh policy outputs. Control for length. Use verifiers that cannot be edited, such as hidden tests. Audit samples by hand, watch for divergence between proxy reward and held-out human ratings, and stop early when the gold reward starts to fall while the proxy keeps rising.

**Follow-up:** "Why does a KL penalty help?" **Answer:** The reward model is accurate only near the data it was trained on. The KL penalty keeps the policy near that region, so the proxy stays a good estimate of the true reward.

## Rapid fire

1. **What is the bias of the MLE for Gaussian variance?** It divides by $N$, so it underestimates by a factor of $(N-1)/N$.
2. **Why use ReLU over sigmoid in hidden layers?** ReLU does not saturate for positive inputs, so gradients do not vanish, and it is cheap to compute.
3. **What does BatchNorm do at inference time?** It uses running averages of the mean and variance collected during training.
4. **Why does LayerNorm suit Transformers better than BatchNorm?** It normalizes each token on its own, so it does not depend on batch size or sequence padding.
5. **What does dropout approximate?** It trains an implicit ensemble of thinned networks and acts like approximate Bayesian inference.
6. **Precision or recall for fraud detection?** Recall usually matters more, with precision set by how much review capacity exists.
7. **Why use AUC-PR over AUC-ROC on imbalanced data?** ROC can look good because true negatives are plentiful, while PR focuses on the positive class.
8. **What does label smoothing do?** It replaces one-hot targets with $1 - \epsilon$ and $\epsilon/(K-1)$, which reduces overconfidence and improves calibration.
9. **What is a learning-rate warmup for?** It keeps early Adam steps small while the second-moment estimates are still noisy.
10. **Why clip gradients?** Clipping prevents single bad batches from producing huge updates, which matters most in RNNs and early Transformer training.
11. **What is teacher forcing?** During training, the model gets the true previous token as input, which speeds training but causes exposure bias at inference.
12. **What are positional encodings for?** Attention ignores order, so positional encodings such as RoPE inject token positions.
13. **What does RoPE do?** RoPE rotates query and key vectors by an angle that depends on position, so their dot product depends on the relative offset.
14. **What is beam search good and bad at?** It finds high-likelihood sequences for translation, but it produces bland, repetitive text in open-ended generation.
15. **What is speculative decoding?** A small draft model proposes several tokens, and the large model verifies them in one pass, keeping the same output distribution.
16. **What is the difference between generative and discriminative models?** Generative models learn $p(x, y)$, and discriminative models learn $p(y \mid x)$ directly.
17. **Why does k-means need several restarts?** Its objective is non-convex, so different starts reach different local minima. k-means++ seeding helps.
18. **What does PCA maximize?** PCA finds the orthogonal directions of maximum variance, which are the top eigenvectors of the covariance matrix.
19. **Why are random forests less prone to overfitting than one tree?** Averaging many decorrelated trees cuts variance while bias stays about the same.
20. **How does gradient boosting differ from bagging?** Boosting fits each new learner to the residual errors of the ensemble so far, which lowers bias, while bagging lowers variance.
21. **What is contrastive learning's InfoNCE loss?** It is a softmax cross-entropy that picks the positive pair out of a set of negatives, and it bounds mutual information from below.
22. **What causes data leakage?** Leakage happens when features carry information from the label or from the future, such as computing normalization stats on the full dataset.
23. **What does calibration mean?** A calibrated model's predicted 70% events happen about 70% of the time, measured with reliability diagrams or ECE.
24. **Why is the Hessian rarely used in deep learning?** It has $p^2$ entries for $p$ parameters, so it is far too large to store or invert.
