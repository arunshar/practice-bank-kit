# b116 answer bank: spoken machine learning fundamentals quiz

**How to use this file:** Say each one-breath answer aloud, then write the formula from memory. Read the intuition only when you are stuck. The follow-up is the question that an interviewer is most likely to ask next.

**Answer shape:** Give the definition, the formula, the reason, and one limit. Stop after about 45 seconds and let the interviewer choose the next step.

## Part A: Regularization and normalization

### 1. Dropout

**One breath:** Dropout sets each activation to zero with probability $p$ during training, with a new random mask on every forward pass. At inference all units stay on, so standard dropout multiplies activations by $1-p$ to keep the expected value the same. Inverted dropout divides by $1-p$ in training, so inference needs no change. It regularizes because no unit can rely on one specific partner.

**Math:** Let $m \sim \text{Bernoulli}(1-p)$ be the keep mask.

$$
\mathbb{E}[m h] = (1-p)\,h
$$

Inverted dropout uses this training activation:

$$
\tilde h = \frac{m\,h}{1-p}, \qquad \mathbb{E}[\tilde h] = h, \qquad \mathrm{Var}[\tilde h] = \frac{p}{1-p}\,h^2
$$

For linear regression with plain dropout on the inputs, the expected loss contains an L2 penalty that depends on the data:

$$
\mathbb{E}\,\lVert y - (M \odot X) w \rVert^2 = \lVert y - (1-p) X w \rVert^2 + p(1-p) \sum_j w_j^2 \lVert x_j \rVert^2
$$

**Intuition:** Each mask picks a smaller network that shares weights with all the others. Inference with scaling approximates an average over those networks. The added noise also penalizes large weights.

**Follow-up:** Is the scaling rule exact?

**Answer:** It matches the mean of the input to the next linear layer. It is only an approximation after a nonlinearity, because $\mathbb{E}[f(x)] \ne f(\mathbb{E}[x])$ in general. Monte Carlo dropout keeps the masks on at inference and averages several passes, which also gives a rough uncertainty estimate.

**Follow-up:** Do large LLMs use dropout?

**Answer:** Many large pretraining runs set it to zero. The data is so large that each token is seen about once, so underfitting is the larger concern. Dropout is still useful in fine-tuning on small data, for example inside LoRA adapters.

### 2. Reducing overfitting

**One breath:** Overfitting means low training error and higher validation error, so the model has fitted noise. I first add or clean data, then regularize, then reduce capacity, and I stop on validation loss. Dropout, normalization noise, stochastic depth and pretrained weights are deep learning tools. Data, L1 or L2 penalties, early stopping, cross-validation and ensembles apply to both groups.

**Math:** For squared loss, the expected test error splits into three terms:

$$
\mathbb{E}\,(y - \hat f(x))^2 = \big(\mathbb{E}\hat f(x) - f(x)\big)^2 + \mathrm{Var}[\hat f(x)] + \sigma^2
$$

**Why each remedy works:**

| Remedy | Why it works | Where it applies |
|---|---|---|
| More data | The variance of the fitted model falls as the sample grows. | Both |
| Data augmentation | It adds samples that teach the model which changes do not alter the label. | Mostly deep learning on images, audio and text |
| L2 penalty | It shrinks weights, which matches a MAP estimate with a Gaussian prior. | Both |
| L1 penalty | It sets some weights to zero, which matches a MAP estimate with a Laplace prior. | Both |
| Early stopping | It limits how far the weights move from their start. | Both, including boosting rounds |
| Smaller model or feature selection | It reduces the number of functions that the model can fit. | Both |
| Ensembles | Averaging models with errors that are not fully correlated lowers variance. | Both |
| Dropout | It trains many subnetworks that share weights. | Deep learning |
| Stochastic depth | It drops whole residual blocks at random. | Deep learning |
| Batch norm noise | The mini-batch statistics add small random noise. | Deep learning |
| Label smoothing or mixup | It stops the model from pushing logits toward infinity. | Mostly deep learning |
| Pretrained weights | Fine-tuning starts near a good solution and needs less data. | Deep learning |

**Intuition:** Every remedy either adds information or removes freedom.

**Follow-up:** Why do dropout and similar tools not carry over to classical models?

**Answer:** They act on hidden units or on gradient training over many steps. A single tree or a kernel SVM has no hidden units to drop. Related ideas do exist, such as column subsampling in boosted trees and the DART booster, which drops whole trees.

**Follow-up:** Is weight decay the same as L2?

**Answer:** They are the same for plain SGD after rescaling the coefficient. They differ for Adam, because Adam divides the L2 gradient by its running gradient scale. AdamW applies the decay directly to the weights, which avoids that effect.

### 3. Batch norm, layer norm and RMSNorm

**One breath:** Batch norm normalizes each feature across the batch, and layer norm normalizes each token across its own features. Batch norm uses batch statistics in training and stored running averages in inference. Layer norm computes the same thing in both modes. LLMs use layer norm or RMSNorm, usually before each sublayer, because lengths vary and generation handles one token at a time.

**Math:** Both methods use the same form with a learned scale $\gamma$ and shift $\beta$:

$$
\hat x = \gamma \odot \frac{x - \mu}{\sqrt{\sigma^2 + \epsilon}} + \beta
$$

Batch norm takes $\mu$ and $\sigma^2$ over the batch for one feature. Layer norm takes them over the $d$ features of one token. Batch norm also updates its inference statistics during training:

$$
\mu_{\text{run}} \leftarrow (1-\alpha)\,\mu_{\text{run}} + \alpha\,\mu_{\text{batch}}
$$

RMSNorm removes the mean and the shift:

$$
\mathrm{RMSNorm}(x) = \gamma \odot \frac{x}{\sqrt{\frac{1}{d}\sum_{i=1}^{d} x_i^2 + \epsilon}}
$$

**Intuition:** Batch norm compares you with the other examples in the room. Layer norm compares your features only with each other, so the other examples do not matter.

**Follow-up:** Why is batch norm a poor choice for an LLM?

**Answer:** Padding and changing lengths make the batch statistics noisy. Statistics taken across positions could also leak information from future tokens. Large models often train with few sequences per device, so batch norm would need synchronization across devices. Inference would then depend on running averages that may not match the prompt.

**Follow-up:** Why do models use pre-norm and RMSNorm?

**Answer:** Pre-norm leaves the residual path free of normalization, so gradients reach early layers directly and training is more stable. RMSNorm does less work and gives similar quality in practice.

**Follow-up:** What is the classic batch norm bug?

**Answer:** The model stays in training mode during evaluation. Predictions then depend on the other examples in the batch, and the running averages change.

## Part B: Losses

### 4. Cross-entropy and the binary derivation

**One breath:** Cross-entropy is the negative log probability that the model gives to the true label. It is the negative log-likelihood of a categorical model, so minimizing it is maximum likelihood. For two classes I start from a Bernoulli likelihood, take the log, flip the sign and average.

**Math:** The label is $y \in \{0,1\}$ and the model gives $\hat p = \sigma(z)$.

$$
P(y \mid x) = \hat p^{\,y}\,(1-\hat p)^{1-y}
$$

The examples are independent, so the likelihood is a product. The negative mean log-likelihood is the loss:

$$
\mathcal{L} = -\frac{1}{N}\sum_{i=1}^{N}\Big[\, y_i \log \hat p_i + (1-y_i)\log(1-\hat p_i) \Big]
$$

The sigmoid derivative is $\hat p(1-\hat p)$, and it cancels in the gradient:

$$
\frac{\partial \mathcal{L}_i}{\partial z_i} = \frac{\hat p_i - y_i}{\hat p_i(1-\hat p_i)} \cdot \hat p_i(1-\hat p_i) = \hat p_i - y_i
$$

The form for $K$ classes has the same gradient, $\hat p_k - y_k$ for each logit:

$$
\mathcal{L}_i = -\sum_{k=1}^{K} y_{ik}\log \hat p_{ik}
$$

**Intuition:** The loss measures surprise. A confident wrong answer is very surprising, so it costs a lot.

**Follow-up:** How do you compute it safely?

**Answer:** I compute it from logits. The multi-class loss is $-z_y + \mathrm{logsumexp}(z)$, and the maximum logit is subtracted inside. The binary form is $\max(z,0) - zy + \log(1+e^{-|z|})$. Both avoid overflow and $\log 0$.

### 5. KL divergence

**One breath:** KL divergence measures the extra cost of describing data from $p$ with a model $q$. Cross-entropy equals the entropy of $p$ plus this KL term. The entropy of the labels is constant, so minimizing cross-entropy also minimizes KL. I use KL directly when the target is itself a distribution, as in distillation, or when I want to hold a policy near a reference.

**Math:**

$$
D_{\mathrm{KL}}(p \,\|\, q) = \sum_x p(x)\log\frac{p(x)}{q(x)} \ge 0, \qquad H(p,q) = H(p) + D_{\mathrm{KL}}(p \,\|\, q)
$$

**Intuition:** Cross-entropy is the total bill. Entropy is the part that nobody can avoid, and KL is the part caused by a wrong model.

**Follow-up:** What is the difference between forward and reverse KL?

**Answer:** KL is not symmetric. Forward KL, $D_{\mathrm{KL}}(p\|q)$, punishes $q$ for missing any region where $p$ has mass, so $q$ spreads out. Reverse KL, $D_{\mathrm{KL}}(q\|p)$, punishes $q$ for placing mass where $p$ has little, so $q$ tends to settle on one mode.

**Follow-up:** Why does distillation multiply the loss by $T^2$?

**Answer:** Dividing logits by the temperature $T$ scales the soft-target gradients by about $1/T^2$. The factor restores their size relative to the hard-label loss.

### 6. Why cross-entropy beats MSE for classification

**One breath:** MSE assumes Gaussian noise, and a class label is Bernoulli or categorical. With a sigmoid output, the MSE gradient carries the extra factor $\hat p(1-\hat p)$, which goes to zero when the model is confidently wrong. Cross-entropy removes that factor, so the worst errors get the strongest gradient. For a linear model, cross-entropy is convex in the weights and MSE after a sigmoid is not.

**Math:** Use $\tfrac12(\hat p - y)^2$ for MSE.

$$
\frac{\partial \mathcal{L}_{\text{MSE}}}{\partial z} = (\hat p - y)\,\hat p(1-\hat p), \qquad \frac{\partial \mathcal{L}_{\text{CE}}}{\partial z} = \hat p - y
$$

Take $y=1$ and $z=-10$. The MSE gradient is about $-4.5\times10^{-5}$, and the cross-entropy gradient is about $-1.0$.

**Intuition:** MSE stops teaching exactly when the student is most wrong. Its penalty for one example is also capped, at 0.5 in the form above and at 1 without the factor of one half. The log loss has no cap.

**Follow-up:** Is MSE ever acceptable for classification?

**Answer:** Yes. The squared error on probabilities is the Brier score, and it is a proper scoring rule, so its best answer is still the true probability. It can also resist label noise better, because its penalty is bounded. It is a weak default because it trains slowly from bad starting points and does not match the likelihood.

## Part C: Metrics

### 7. Precision, recall and F1

**One breath:** Precision is the share of flagged items that are truly positive. Recall is the share of actual positives that I flagged. F1 is their harmonic mean, so it is high only when both are high.

**Math:**

$$
P = \frac{TP}{TP+FP}, \qquad R = \frac{TP}{TP+FN}, \qquad F_1 = \frac{2PR}{P+R} = \frac{2TP}{2TP+FP+FN}
$$

**Worked example:** The matrix has TP 40, FP 10, FN 20 and TN 930. Precision is $40/50 = 0.800$. Recall is $40/60 = 0.667$. F1 is $80/110 = 0.727$. Accuracy is $970/1000 = 0.970$, which hides the fact that one third of the positives were missed.

**Intuition:** The harmonic mean stays close to the smaller number. A model with precision 1.0 and recall 0.01 has F1 near 0.02, while the plain average would be about 0.5.

**Follow-up:** What does F1 leave out?

**Answer:** It ignores true negatives, it depends on one threshold, and it gives precision and recall equal weight. $F_\beta$ changes the weight, and $\beta > 1$ favors recall:

$$
F_\beta = \frac{(1+\beta^2)\,P R}{\beta^2 P + R}
$$

**Follow-up:** What are macro and micro F1?

**Answer:** Macro F1 averages the per-class F1 values, so rare classes count equally. Micro F1 pools the counts first. For single-label multi-class problems, micro F1 equals accuracy.

### 8. ROC AUC and PR-AUC

**One breath:** ROC AUC is the probability that a random positive scores above a random negative. It covers all thresholds and does not depend on class balance. That same property misleads under heavy imbalance, because a small false positive rate can still mean a huge number of false positives. PR-AUC uses precision, so it shows that cost directly.

**Math:** The ROC curve plots $TPR = TP/(TP+FN)$ against $FPR = FP/(FP+TN)$.

$$
\mathrm{AUC} = P(s^{+} > s^{-}) + \tfrac12 P(s^{+} = s^{-})
$$

Precision depends on the positive rate $\pi$:

$$
P = \frac{\pi\,TPR}{\pi\,TPR + (1-\pi)\,FPR}
$$

**Worked example, imbalance:** One million accounts contain 1,000 fakes. A model has TPR 0.90 and FPR 0.01, which looks excellent on a ROC curve. It catches 900 fakes and flags 9,990 real accounts. Precision is $900/10890 = 0.083$, so about 11 of every 12 flags are wrong.

**Worked example, ranking:** The positives score 0.9, 0.6 and 0.4, and the negatives score 0.7, 0.3, 0.2 and 0.1. Ten of the twelve pairs are in the right order, so AUC is 0.833. The positives sit at ranks 1, 3 and 4, so average precision is $(1 + 2/3 + 3/4)/3 = 0.806$.

**Intuition:** ROC divides false positives by all negatives, and that number is huge when positives are rare. Precision divides by what I flagged, which is what the review team sees.

**Follow-up:** What is the random baseline for each one?

**Answer:** ROC AUC is 0.5 for random scores. PR-AUC is about the positive rate $\pi$. A PR-AUC of 0.30 is strong when $\pi$ is 0.001 and useless when $\pi$ is 0.5. PR-AUC values from datasets with different positive rates should not be compared directly.

**Follow-up:** What does neither one tell you?

**Answer:** Neither one checks calibration, because both use only the order of the scores. I would also report log loss or a reliability plot, and recall at a fixed precision for the real operating point.

### 9. Connecting metrics to business cost

**One breath:** I start from the cost of each error and the action that follows a flag. For fake accounts, an automatic ban on a real user is very harmful, so I set a high precision floor and then maximize recall. For disease screening, a missed patient is the worst error, so I set a high recall floor and accept false alarms. Finance depends on the action, because a missed fraud loses money and a blocked payment loses a customer.

**Math:** With a calibrated probability $\hat p$, I act when the expected cost of ignoring exceeds the expected cost of acting:

$$
\hat p\,C_{FN} > (1-\hat p)\,C_{FP} \;\Longrightarrow\; \hat p > \frac{C_{FP}}{C_{FP}+C_{FN}}
$$

If a miss costs 99 times as much as a false alarm, the threshold is 0.01.

| Case | False positive | False negative | Usual priority |
|---|---|---|---|
| Fake account, automatic ban | A real user or creator is banned. | A fake account stays active for longer. | Precision |
| Fake account, extra verification | A real user does one more step. | Spam and fraud continue. | Recall |
| Disease screening | A healthy person takes a second test. | A sick person gets no treatment. | Recall |
| Card fraud, block payment | A good customer is refused. | The bank loses the amount. | Recall within a limit on false blocks |

**Intuition:** The action sets the price of an error, and the price sets the threshold.

**Follow-up:** Which single metric would you report for fake accounts?

**Answer:** I would report recall at a fixed precision, such as 95% precision for automatic bans, and PR-AUC for model comparison. I would add the count of wrongly banned users per day and the appeal success rate, because those numbers show real harm.

**Follow-up:** How would you train under this imbalance?

**Answer:** I would keep a validation set with the true class ratio. I would try class weights, negative downsampling or focal loss. If I keep a fraction $w$ of the negatives, I correct the predicted probability afterward:

$$
q = \frac{\hat p}{\hat p + (1-\hat p)/w}
$$

## Part D: Transformer details

### 10. The $\sqrt{d_k}$ scale

**One breath:** A dot product of two random vectors with unit-variance entries has variance $d_k$. Large scores push softmax toward a one-hot output, where its gradient is nearly zero. Dividing by $\sqrt{d_k}$ returns the variance to about one, whatever the head size.

**Math:** Assume independent entries with mean 0 and variance 1.

$$
\mathrm{Var}\Big[\sum_{i=1}^{d_k} q_i k_i\Big] = d_k, \qquad \mathrm{Attn}(Q,K,V) = \mathrm{softmax}\!\Big(\frac{QK^\top}{\sqrt{d_k}}\Big)V
$$

The softmax Jacobian is $\mathrm{diag}(a) - a a^\top$, and it goes to zero when $a$ becomes one-hot.

**Intuition:** With $d_k = 64$, raw scores have a standard deviation of 8. A gap of 8 between two scores gives a weight ratio of about 2,981 to 1.

**Follow-up:** Why divide by $\sqrt{d_k}$ and not by $d_k$?

**Answer:** The standard deviation grows as $\sqrt{d_k}$. Dividing by $d_k$ would make the scores too small, so attention would start almost uniform.

### 11. The feed-forward layer

**One breath:** The feed-forward layer is a small MLP that is applied to each token separately with shared weights. Attention moves information between tokens, and this layer transforms the information inside each token. It adds the main nonlinearity and holds about two thirds of the parameters in a standard block.

**Math:** The usual hidden size is $d_{ff} = 4d$.

$$
\mathrm{FFN}(x) = W_2\,\phi(W_1 x + b_1) + b_2
$$

Many current LLMs use SwiGLU, often with $d_{ff} \approx \tfrac{8}{3}d$ so that the parameter count stays equal:

$$
\mathrm{SwiGLU}(x) = W_2\big(\mathrm{SiLU}(W_1 x) \odot W_3 x\big)
$$

With $d=512$ and $d_{ff}=2048$, the weights number $2 \times 512 \times 2048 = 2{,}097{,}152$. The four attention matrices have $4 \times 512^2 = 1{,}048{,}576$.

**Intuition:** Attention decides what to read, and the feed-forward layer decides what to do with it. One useful view treats it as a key and value memory for stored patterns.

**Follow-up:** What happens without it?

**Answer:** For fixed attention weights, attention output is linear in the values. A stack of pure attention layers loses much of its power, and theory shows that its output tends to collapse toward rank one with depth. Residual paths and the feed-forward layers prevent that.

**Follow-up:** Where does mixture of experts fit?

**Answer:** It replaces this layer with many expert MLPs and a router. Each token uses only a few experts, so capacity grows faster than compute per token.

### 12. Causal mask and tensor shapes

**One breath:** The causal mask stops a token from seeing later tokens. I add minus infinity to the scores above the diagonal before softmax, so those weights become exactly zero and each row still sums to one.

**Math:**

$$
A = \mathrm{softmax}\!\Big(\frac{QK^\top}{\sqrt{d_k}} + M\Big), \qquad M_{ij} = \begin{cases} 0 & j \le i \\ -\infty & j > i \end{cases}
$$

**Shapes for `d_model=512` and `n_heads=8`:**

| Step | Shape |
|---|---|
| Input | `(B, T, 512)` |
| Q, K, V after projection | `(B, T, 512)` |
| Q, K, V after the split | `(B, 8, T, 64)` |
| Scores and weights | `(B, 8, T, T)` |
| Head outputs | `(B, 8, T, 64)` |
| After joining heads and the output projection | `(B, T, 512)` |

**Intuition:** The mask lets one forward pass train all $T$ next-token predictions at once without any cheating.

**Follow-up:** Do more heads cost more compute?

**Answer:** They do not change it much at a fixed `d_model`. The head size shrinks as the head count grows, so the matrix sizes stay the same. The score tensor does grow with the number of heads.

**Follow-up:** What goes wrong if you zero the weights after softmax?

**Answer:** The rows no longer sum to one, and the future scores have already affected the denominator. Information about later tokens therefore leaks.

### 13. KV cache

**One breath:** During generation, the keys and values of past tokens never change, so I store them. Each new token computes only its own query, key and value, then attends to the stored ones. This saves repeated work and costs memory that grows with every token.

**Math:** One sequence needs this many bytes per token, with $L$ layers, $n_{kv}$ key and value heads, head size $d_h$ and $b$ bytes per number:

$$
\text{bytes per token} = 2\,L\,n_{kv}\,d_h\,b
$$

With $L=32$, $n_{kv}=32$, $d_h=128$ and 2 bytes, the result is 512 KiB per token. An 8,192 token context then needs 4 GiB. Grouped-query attention with 8 key and value heads cuts this by 4 times, to 1 GiB.

**Shapes in one decode step:** The query is `(B, 8, 1, 64)`. The cached keys and values are `(B, 8, t, 64)`. The scores are `(B, 8, 1, t)`. A single-token step needs no causal mask, because the cache holds only the past.

**Intuition:** I keep my notes from earlier pages, so I do not reread the book for every new word.

**Follow-up:** What are prefill and decode?

**Answer:** Prefill processes the whole prompt in parallel and is usually limited by compute. Decode makes one token at a time and is usually limited by memory bandwidth, because it reads all weights and the cache for little arithmetic.

**Follow-up:** Why can you not use the cache in training?

**Answer:** Training with teacher forcing already computes all positions in one parallel pass. The weights also change after each step, so old keys and values would be stale.

### 14. RoPE

**One breath:** RoPE rotates each pair of query and key dimensions by an angle proportional to the token position. The dot product of two rotated vectors then depends only on the distance between the tokens. It adds no parameters, and it is applied to queries and keys but not to values.

**Math:** For pair $i$, the angle rate is $\theta_i = 10000^{-2i/d}$, with $i = 0, \dots, d/2-1$.

$$
R(m\theta_i) = \begin{pmatrix} \cos m\theta_i & -\sin m\theta_i \\ \sin m\theta_i & \cos m\theta_i \end{pmatrix}
$$

$$
\big(R(m\theta) q\big)^\top \big(R(n\theta) k\big) = q^\top R\big((n-m)\theta\big)\,k
$$

**Intuition:** Each pair is a clock hand, and fast and slow hands together encode distance at many scales. Attention reads the angle between two hands.

**Follow-up:** Why does a model fail beyond its training length, and what helps?

**Answer:** The slow pairs reach angles that never appeared in training. Common fixes are a larger base, position interpolation, and NTK-aware or YaRN scaling, often with a short fine-tune on long text.

**Follow-up:** Does RoPE work with a KV cache?

**Answer:** Yes. Each key is rotated by its own absolute position, so it can be stored after rotation. A new query is rotated by its own position.

### 15. FlashAttention

**One breath:** FlashAttention computes exact attention and gives the same result as the standard method up to rounding. It splits the work into tiles that fit in fast on-chip memory and never writes the full score matrix to GPU main memory. Time is still quadratic in length, but extra memory becomes linear and the wall-clock time falls.

**Math:** The full score matrix needs $O(T^2)$ memory, and the tiled method needs $O(T)$ extra memory. A running maximum $m$ and a running sum make softmax work block by block:

$$
m' = \max(m, \max_j s_j), \qquad \ell' = e^{\,m-m'}\,\ell + \sum_{j \in \text{block}} e^{\,s_j - m'}
$$

The partial output is rescaled by the same factor $e^{m-m'}$, and it is divided by $\ell$ at the end.

**Intuition:** Moving data is slower than arithmetic here. The method cooks in small batches next to the stove and makes far fewer trips to the storage room.

**Follow-up:** How does the backward pass work without the stored matrix?

**Answer:** It recomputes the needed tiles from Q, K and V. The extra arithmetic costs less than reading a large matrix from main memory.

**Follow-up:** How does it differ from sparse or linear attention?

**Answer:** Those methods change the function to reduce the operation count, so they are approximations or restrictions. FlashAttention keeps the function and changes only the memory access.

## Part E: Faster inference

### 16. Serving multi-head attention

**One breath:** I would profile first and separate prefill from decode. The main tools are a KV cache with prefix reuse, paged cache memory, continuous batching, fewer key and value heads, quantization and speculative decoding. Each one targets a different limit, so I choose by the bottleneck.

| Tool | What it does | What it improves | Cost or risk |
|---|---|---|---|
| Prefix reuse | It shares the cache of a common system prompt. | Time to first token | It needs exact prefix matches. |
| Paged cache memory | It stores the cache in fixed blocks and maps them with a table. | Memory use and batch size | It adds table lookups and custom kernels. |
| Continuous batching | It adds and removes requests after every token step. | Throughput and queue time | A long prefill can stall decoding users. |
| Grouped-query attention | Several query heads share one key and value head. | Cache size and bandwidth | It must be trained in, with a small quality risk. |
| Quantization | It stores weights or cache in 8 or 4 bits. | Memory and decode speed | Accuracy can fall, so I run a task evaluation. |
| Speculative decoding | A small model drafts tokens and the large model checks them together. | Latency per token | The gain falls when the draft is often wrong or the GPU is already full. |
| Chunked prefill | It splits long prompts between decode steps. | Smooth token latency | The time to first token can rise. |

**Math:** Speculative decoding with draft length $k$ and a per-token acceptance rate $\alpha$ yields this many tokens per large-model pass, if acceptances are independent:

$$
\mathbb{E}[\text{tokens}] = \frac{1-\alpha^{k+1}}{1-\alpha}
$$

With $\alpha = 0.8$ and $k = 4$, the value is about 3.36.

**Intuition for paging:** Old servers reserved one long strip of memory per request for the maximum length. Paging works like virtual memory, so a request takes a new block only when it needs one, and at most part of its last block is wasted.

**Follow-up:** What does continuous batching fix?

**Answer:** Static batching waits for the longest answer in the batch, so finished slots sit idle. Continuous batching schedules at each token step, so a new request takes a free slot at once.

**Follow-up:** What happens when cache memory runs out?

**Answer:** The scheduler pauses some requests. It either recomputes their cache later or swaps the blocks to CPU memory. Admission control should make this rare.

**Follow-up:** Does speculative decoding change the output?

**Answer:** The standard accept and resample rule keeps the output distribution of the large model. A looser acceptance rule is faster but changes the distribution.

### 17. Latency against throughput

**One breath:** Latency is what one user feels, and throughput is what the whole server delivers. A larger batch raises throughput because the cost of reading the weights is shared, but each user waits longer per token. I set a latency target first, then raise the batch size until I reach it.

**Math:** The latency of one request with $n$ output tokens is about:

$$
\text{latency} \approx \text{TTFT} + (n-1)\cdot\text{TPOT}
$$

TTFT is the time to first token, and TPOT is the time per output token. Little's law links the load in a stable system:

$$
\text{requests in system} = \text{arrival rate} \times \text{mean latency}
$$

**Worked example:** TTFT is 0.4 s, TPOT is 25 ms and the answer has 201 tokens. Latency is $0.4 + 200 \times 0.025 = 5.4$ s. At 10 requests per second, about 54 requests are in the system.

**Intuition:** A bus moves more people per hour than a taxi, but each rider waits for the others.

**Follow-up:** Which number would you report?

**Answer:** I would report goodput, which counts only the requests that meet both the TTFT and TPOT targets at p99. Raw tokens per second can look good while many users wait too long.

## Part F: RL after pretraining

### 18. Where RL fits, and PPO, DPO or GRPO

**One breath:** Pretraining teaches language, supervised fine-tuning teaches the format, and RL then optimizes behavior that is easier to score than to demonstrate. I choose DPO for fixed preference pairs and a small budget. I choose GRPO when I can check answers automatically, as in math or code. I choose PPO when rewards are noisy or stepwise and a value model is worth its cost.

**Math, PPO:** Let $r_t(\theta) = \pi_\theta(a_t \mid s_t)/\pi_{\text{old}}(a_t \mid s_t)$, and let $\hat A_t$ be the advantage from a learned value model.

$$
J_{\text{PPO}} = \mathbb{E}_t\Big[\min\big(r_t \hat A_t,\; \mathrm{clip}(r_t, 1-\epsilon, 1+\epsilon)\,\hat A_t\big)\Big]
$$

**Math, DPO:** Let $y_w$ be the preferred answer and $y_l$ the rejected one.

$$
\mathcal{L}_{\text{DPO}} = -\mathbb{E}\Big[\log \sigma\Big(\beta \log\frac{\pi_\theta(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)} - \beta \log\frac{\pi_\theta(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)}\Big)\Big]
$$

| Method | Data | Models in training | Best use | Main weakness |
|---|---|---|---|---|
| PPO | New samples each step | Policy, reference, reward model, value model | Noisy or stepwise reward | High memory cost and many settings |
| DPO | Fixed preference pairs | Policy and reference | Style and safety preferences on a budget | It cannot explore beyond its data. |
| GRPO | New samples in groups | Policy, reference, and a reward function or model | Answers that a program can check | It needs many samples per prompt. |

**Intuition:** DPO learns from a graded pile of old exams. PPO and GRPO sit new exams, and PPO also hires a tutor who predicts the grade.

**Follow-up:** Where does the DPO loss come from?

**Answer:** The best policy for reward with a KL penalty is $\pi^*(y|x) \propto \pi_{\text{ref}}(y|x)\,e^{r(x,y)/\beta}$. Solving for the reward gives $r = \beta\log(\pi^*/\pi_{\text{ref}})$ plus a term that depends only on $x$. That term cancels in the Bradley-Terry preference model, which leaves the DPO loss.

**Follow-up:** What is reward hacking, and how do you detect it?

**Answer:** The policy raises the reward without doing the task better. I watch for reward that rises while a held-out human or program check stays flat, and for sudden changes in length or format. Fixes include a stronger KL penalty, better checkers and a mix of rewards.

### 19. GRPO alone

**One breath:** GRPO samples a group of answers for each prompt and scores them. Each answer's advantage is its reward minus the group mean, divided by the group standard deviation. The group mean replaces the value model of PPO, so training needs less memory. The rest is a clipped policy gradient with a KL penalty to a reference model.

**Math:** For $G$ answers with rewards $r_1, \dots, r_G$:

$$
\hat A_i = \frac{r_i - \mathrm{mean}(r)}{\mathrm{std}(r) + \epsilon}
$$

$$
J_{\text{GRPO}} = \mathbb{E}\Big[\frac1G\sum_{i=1}^{G}\frac{1}{|y_i|}\sum_t \min\big(r_{i,t}\hat A_i,\; \mathrm{clip}(r_{i,t},1-\epsilon,1+\epsilon)\hat A_i\big) - \beta\, D_{\mathrm{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}})\Big]
$$

In the second formula, $r_{i,t}$ is the probability ratio of token $t$, and the clip range $\epsilon$ is a different constant from the small $\epsilon$ in the first formula.

**Intuition:** GRPO grades on a curve. An answer is good when it beats the other attempts at the same question.

**Follow-up:** When does a group teach nothing?

**Answer:** All rewards are equal, so every advantage is zero. With a pass or fail reward and success rate $s$, a group is useful with probability $1 - s^G - (1-s)^G$. For $s = 0.1$ and $G = 8$, that is about 0.57. I would filter prompts that are too easy or too hard, or use a larger group.

**Follow-up:** What are the known weaknesses?

**Answer:** Every token in an answer gets the same advantage, so credit is coarse. Dividing by the standard deviation removes the reward scale, so a very large penalty acts like a moderate one. Dividing by the answer length can also bias the policy on length. DAPO and Dr. GRPO are two later methods that change these parts.

## Part G: Model families and multimodal models

### 20. Model families

**One breath:** I name two families that I have read closely, and I give each generation one line on what changed and why. I say what problem each change solved, because a list of version numbers shows memory and not understanding.

**Check before use:** The notes below were written from general knowledge without opening the reports. Read each report before you claim it in an interview, and claim only the ones that you have read.

| Family | Step | Main change to mention |
|---|---|---|
| DeepSeek | V2 | Multi-head latent attention shrinks the KV cache, and mixture of experts lowers compute per token. |
| DeepSeek | V3 | It adds a larger expert model, load balancing without the main auxiliary loss, multi-token prediction and 8-bit floating point training. |
| DeepSeek | R1 | Large-scale RL with checkable rewards and GRPO produces long reasoning, and R1-Zero does it without supervised fine-tuning first. |
| Qwen | 2 to 2.5 | It brings more and better data, longer context, and stronger code and math versions. |
| Qwen | 3 | One model supports thinking and direct answers, and the family has dense and expert versions. |
| Llama | 1 to 2 | It trains on more data with a longer context, adds chat models with RLHF, and uses grouped-query attention in the largest models. |
| Llama | 3 | It uses a much larger training set, a larger vocabulary, and grouped-query attention at all sizes. |
| ByteDance Seed | Reasoning and vision models | It combines expert models, RL for reasoning such as DAPO, and vision-language training. |

**Math:** The compute-optimal scaling result is the most useful formula here. Training compute is about $C \approx 6ND$ for $N$ parameters and $D$ tokens, and the best $D$ is about 20 tokens per parameter in that study. Many later models train far past that point, because a smaller model is cheaper to serve.

**Intuition:** Most changes attack one of four limits, which are data quality, compute per token, cache memory, and reasoning after pretraining.

**Follow-up:** Which single change mattered most to you? This is an opinion question. Name one change, state which of the four limits it relaxes, and give one case where it does not help.

### 21. Multimodal models

**One breath:** Most vision-language models have an image encoder, a small projector and a language model. The encoder turns an image into patch tokens, and the projector maps them to the language model's width. The model then reads image and text tokens in one sequence. Training usually aligns the projector first and then tunes the whole model on instructions.

**Math:** An image of side $H$ with patch size $P$ gives $(H/P)^2$ tokens. A 336 pixel image with 14 pixel patches gives $24^2 = 576$ tokens. A video with 32 such frames gives 18,432 tokens before any pooling.

**Intuition:** The projector is a translator that turns picture features into words that the language model can read.

**Follow-up:** What are the main fusion designs?

**Answer:** The first design places projected image tokens in the text sequence, which is simple and strong. The second adds cross-attention layers that read image features, which keeps the text sequence short. The third trains on all data types from the start with shared tokens, which costs the most and mixes the data types most deeply.

**Follow-up:** How do you reduce the cost of video?

**Answer:** I would sample fewer frames, merge neighboring patches, and pool across time. I would also give positions a time axis, so that the model keeps the order of events.

### 22. Finding videos from captions

**One breath:** I would train two encoders, one for captions and one for videos, with a contrastive loss that pulls true pairs together. Video vectors are computed offline and stored in a nearest-neighbor index. A caption is encoded at query time, the index returns candidates, and a stronger model reranks them. I would report Recall@K at a fixed p99 latency.

**Math:** The vectors $t_i$ and $v_j$ have unit length, and $\tau$ is the temperature. The text-to-video loss is:

$$
\mathcal{L}_{t \to v} = -\frac1B\sum_{i=1}^{B}\log\frac{e^{\,t_i^\top v_i/\tau}}{\sum_{j=1}^{B} e^{\,t_i^\top v_j/\tau}}
$$

The full loss averages this with the video-to-text direction. The metric with one correct video per caption is:

$$
\mathrm{Recall@}K = \frac{1}{N}\sum_{i=1}^{N}\mathbb{1}[\mathrm{rank}_i \le K] \quad \text{subject to p99 latency} \le L
$$

**Pipeline:**

1. Clean the pairs, remove duplicate videos, and split by video and by time to prevent leakage.
2. Sample frames, encode them with a pretrained image and text model, and pool over time with a small temporal transformer.
3. Train with large batches and shared negatives across devices. Add hard negatives after the first stage.
4. Build an HNSW index, or an IVF-PQ index when memory is tight.
5. Rerank the top candidates with a cross-encoder.
6. Track exact recall and index recall separately.

**Worked example:** One hundred million vectors of 512 floats need $10^8 \times 512 \times 4 = 204.8$ GB. Product quantization with 64 bytes per vector needs 6.4 GB plus overhead.

**Intuition:** The two-encoder design allows offline work, which makes search fast. The reranker looks at both sides together, which makes the final order accurate.

**Follow-up:** How do you pick the operating point?

**Answer:** I sweep the search width of the index and plot recall against p99 latency and queries per second. I choose the highest recall that meets the budget. I would then check that the offline gain also moves an online measure such as successful searches.

**Follow-up:** What if two videos in a batch fit the same caption?

**Answer:** The loss would push away a correct match. I would remove near-duplicate captions within a batch, use soft targets, or use a pairwise sigmoid loss with several positives.

## Part H: Classical models

### 23. XGBoost against one decision tree

**One breath:** One deep tree can split until it memorizes the training set, so it has low bias and high variance. XGBoost adds many shallow trees, and each one makes a small correction to the earlier ones. The learning rate shrinks each step, subsampling makes the trees differ, and the depth limit keeps each tree simple. The objective also penalizes the number of leaves and large leaf values.

**Math:** Round $t$ adds a scaled tree, with learning rate $\eta$:

$$
\hat y^{(t)} = \hat y^{(t-1)} + \eta\,f_t(x), \qquad \Omega(f) = \gamma T + \tfrac12\lambda\sum_{j=1}^{T} w_j^2
$$

Here $T$ is the number of leaves. Let $G$ and $H$ be the sums of first and second derivatives of the loss in a node. The best leaf value and the split gain are:

$$
w^* = -\frac{G}{H+\lambda}, \qquad \text{Gain} = \frac12\Big[\frac{G_L^2}{H_L+\lambda} + \frac{G_R^2}{H_R+\lambda} - \frac{(G_L+G_R)^2}{H_L+H_R+\lambda}\Big] - \gamma
$$

| Control | Why it reduces overfitting |
|---|---|
| Learning rate | No single tree can fit much noise, and later trees can correct it. |
| Row subsampling | Each tree sees different rows, so tree errors are less correlated. |
| Column subsampling | One strong feature cannot control every tree. |
| Depth limit | It limits how many features can interact in one tree. |
| Minimum child weight | It blocks leaves that rest on very little evidence. |
| $\lambda$ and $\gamma$ | They shrink leaf values and remove splits with small gain. |
| Early stopping | It ends training when validation loss stops falling. |

**Intuition:** One deep tree is a student who memorizes the answer key. Boosting is a long series of small corrections, and each one must be worth its cost.

**Follow-up:** Can XGBoost overfit?

**Answer:** Yes. Boosting mainly reduces bias, so too many rounds or a large learning rate will fit noise. This differs from a random forest, where adding trees does not increase overfitting in the same way. I tune the learning rate and the number of rounds together with early stopping.

**Follow-up:** How does it differ from a random forest?

**Answer:** A forest trains deep trees independently on bootstrap samples and averages them, which lowers variance. Boosting trains shallow trees in order on the remaining error, which lowers bias.

## Part I: Recommendation math

### 24. Architecture, loss and training choices

**One breath:** I use a two-stage system. A two-tower model retrieves hundreds of items from millions, because item vectors can be indexed ahead of time. A ranking model then scores those items with rich cross features. Retrieval uses sampled softmax with the log-Q correction, and ranking uses binary cross-entropy for each action, because later stages need calibrated probabilities.

**Math:** The retrieval score is $s(x,y) = u(x)^\top v(y)/\tau$. The ranking model often combines several predicted actions, with weights $\alpha_k$ set by the product goal:

$$
\text{score}(x,y) = \sum_k \alpha_k\,\hat p_k(x,y)
$$

**Reasons to state:**

- **Two towers:** The score is a dot product, so approximate search finds the top items quickly. The limit is that user and item features meet only at the end.
- **Ranking network:** Crossing layers, target attention over the watch history, and shared experts for many tasks add the interactions that retrieval lacks.
- **In-batch negatives:** They are nearly free, but popular items appear too often. The log-Q correction fixes that bias.
- **Data split:** I split by time, because a random split leaks future behavior.
- **Features:** I log features at serving time, which prevents a mismatch between training and serving.
- **Position bias:** I add position as a training feature and fix it at serving, or I use propensity weights.

**Intuition:** Retrieval must not miss good items, and ranking must order them well.

**Follow-up:** Why not use one large ranking model for everything?

**Answer:** Its cost grows with the number of items, so scoring millions of videos for each request is too slow. The two stages spend expensive compute only on likely items.

**Follow-up:** How do you check calibration?

**Answer:** I compare mean predicted probability with the observed rate, overall and in score buckets. In ads the prediction is multiplied by a bid, so a biased probability leads directly to a wrong price.

### 25. The log-Q correction

**One breath:** In-batch negatives are drawn by popularity, so popular items serve as negatives too often and get pushed down unfairly. The fix subtracts the log of each item's sampling probability from its logit during training. Serving uses the plain score.

**Derivation:**

Step 1. The target is a softmax over the whole catalog:

$$
P(y \mid x) = \frac{e^{s(x,y)}}{\sum_{j \in \mathcal{Y}} e^{s(x,j)}}
$$

Step 2. The sum is too large, so I estimate it from $n$ items drawn from $Q$. Importance weights make the estimate unbiased:

$$
\sum_{j \in \mathcal{Y}} e^{s(x,j)} = \mathbb{E}_{j \sim Q}\Big[\frac{e^{s(x,j)}}{Q(j)}\Big] \approx \frac1n\sum_{j=1}^{n} e^{\,s(x,j) - \log Q(j)}
$$

Step 3. The classifier must now pick the positive from a sampled set $C$. Suppose that the positive comes from $P(\cdot \mid x)$ and that every other item $y'$ enters independently with probability $Q(y')$. The joint probability of the set and the positive $y$ is:

$$
P(y, C \mid x) = P(y \mid x)\prod_{y' \in C \setminus \{y\}} Q(y') \prod_{y' \notin C}\big(1-Q(y')\big) = \frac{P(y \mid x)}{Q(y)}\,K(C)
$$

The factor $K(C)$ is the same for every candidate in $C$, so it cancels in the posterior:

$$
P(y \mid x, C) = \frac{P(y \mid x)/Q(y)}{\sum_{j \in C} P(j \mid x)/Q(j)}
$$

Step 4. I replace $P(y \mid x)$ with $e^{s(x,y)}$ times a constant, and I get the corrected logit and loss:

$$
s^c(x,y) = s(x,y) - \log Q(y), \qquad \mathcal{L} = -\log\frac{e^{s^c(x,y^+)}}{\sum_{j \in C} e^{s^c(x,j)}}
$$

**Intuition:** An item that appears 100 times as often as a negative is pushed down 100 times as often. The correction makes each of those pushes about 100 times weaker.

**Follow-up:** Do you correct the positive too?

**Answer:** Yes. Step 3 shows that every candidate in the set gets the same treatment, including the positive.

**Follow-up:** Why does serving use the plain score?

**Answer:** Training makes $s(x,y)$ equal to $\log P(y \mid x)$ plus a constant for the user, so its order is already right. Without the correction, the model would learn $\log\big(P(y \mid x)/Q(y)\big)$, which pushes popular items down.

**Follow-up:** How do you estimate $Q$ in a stream?

**Answer:** For each item I keep a moving average of the number of steps between its appearances. The inverse of that gap estimates its probability of appearing in a batch. A hash table keeps memory fixed, and several hashes reduce the effect of collisions.

### 26. Why MSE is a weak default in recommendation

**One breath:** A click is a yes or no event with a low rate, so its natural likelihood is Bernoulli and its loss is cross-entropy. MSE after a sigmoid gives very weak gradients on confident mistakes. It also barely separates 0.001 from 0.01, although that is a tenfold difference in click rate.

**Math:** Take a true rate of 0.01 and a prediction of 0.001. The extra squared error is $(0.01-0.001)^2 = 8.1\times10^{-5}$, which is tiny. The extra log loss is the Bernoulli KL divergence:

$$
0.01\log\frac{0.01}{0.001} + 0.99\log\frac{0.99}{0.999} \approx 0.0141
$$

The best possible log loss at this rate is about 0.0560, so the error adds roughly 25%. The best possible squared error is $0.01 \times 0.99 = 0.0099$, so the same mistake adds only about 0.8%.

**Intuition:** Log loss measures ratios, and ratios matter when rates are small.

**Follow-up:** When is MSE right in a recommender?

**Answer:** It fits a target that is a real number with roughly even noise, such as the log of watch time. For watch time I would also consider weighted logistic regression or quantile bins, because the raw values have a long tail.

**Follow-up:** Is cross-entropy enough for ranking?

**Answer:** It gives calibrated scores for each item, but it does not optimize order directly. A pairwise loss improves order and loses calibration. A weighted sum of both is a common compromise.

## Part J: Written assessment form

The written form is multiple choice and one hand calculation. The report does not show the answer choices, so learn the rule behind each item. Aim for at most 5 minutes on each multiple-choice item.

### 27. Choosing a confusion matrix by recall and false positive rate

**One breath:** Recall uses only the actual positives, and false positive rate uses only the actual negatives. I compute both for each option and reject any option that fails either limit. The limits are strict, so a value exactly on the line fails.

**Math:**

$$
\mathrm{Recall} = \frac{TP}{TP+FN} > 0.9, \qquad \mathrm{FPR} = \frac{FP}{FP+TN} < 0.1
$$

**Worked example (Example 5 of the question):**

| Option | Recall | FPR | Verdict |
|---|---|---|---|
| A | 0.950 | 0.120 | It fails on FPR. |
| B | 0.880 | 0.050 | It fails on recall. |
| C | 0.930 | 0.080 | It passes. |
| D | 0.900 | 0.100 | It fails, because both values sit on the limit. |

**Intuition:** The first limit says that I miss few positives. The second says that I raise few false alarms.

**Follow-up:** Check the layout of the matrix first. What can go wrong?

**Answer:** Some tools put actual classes in rows and others put them in columns. Some list the negative class first, as scikit-learn does with labels 0 and 1. I read the axis labels before I read any number.

**Follow-up:** Does a passing option have high precision?

**Answer:** Not always. Option C has precision $93/173 = 0.538$. With one positive for every 100 negatives, a recall of 0.93 and an FPR of 0.08 would give precision near 0.10.

### 28. When ensembles help and when they hurt

**One breath:** An ensemble helps when its members are reasonably accurate and make different errors. Averaging lowers variance, and boosting mainly lowers bias. It hurts when I need an explanation, a small model or cheap training. It adds little when all members make the same mistakes.

**Math:** For $M$ predictors with equal variance $\sigma^2$ and pairwise correlation $\rho$:

$$
\mathrm{Var}\Big[\frac1M\sum_{m=1}^{M} f_m\Big] = \rho\,\sigma^2 + \frac{1-\rho}{M}\,\sigma^2
$$

| Statement | Verdict |
|---|---|
| Bagging reduces the variance of deep trees. | True |
| An ensemble is easier to interpret than one tree. | False |
| An ensemble costs more to train and to serve. | Usually true |
| An ensemble can never overfit. | False, and boosting with many rounds can fit noise. |
| Combining a linear model with trees can help on data with linear and nonlinear parts. | True, if validation data confirms it |
| Bagging a stable model such as linear regression gives a large gain. | False |

**Intuition:** Several judges help only when they do not all share the same blind spot.

**Follow-up:** Why does a random forest sample features at each split?

**Answer:** The first term, $\rho\sigma^2$, does not fall when I add trees. Feature sampling lowers $\rho$, so the average improves.

### 29. Impurity functions for decision trees

**One breath:** An impurity measure is zero for a pure node and largest when the classes are evenly mixed. Entropy, Gini and classification error all meet that test. Trees usually split with entropy or Gini, because classification error can miss a useful split.

**Math:** For class shares $p_k$ in a node:

$$
H = -\sum_k p_k\log_2 p_k, \qquad G = 1-\sum_k p_k^2, \qquad E = 1-\max_k p_k
$$

The gain of a split with child sizes $n_c$ out of $n$ is:

$$
\Delta = I(\text{parent}) - \sum_c \frac{n_c}{n}\,I(c)
$$

**Worked example:** The parent has 400 examples of each class. Split 1 gives children $(300,100)$ and $(100,300)$. Split 2 gives children $(200,400)$ and $(200,0)$.

| Weighted impurity after the split | Split 1 | Split 2 |
|---|---|---|
| Classification error | 0.250 | 0.250 |
| Gini | 0.375 | 0.333 |
| Entropy | 0.811 | 0.689 |

Error calls the two splits equal. Gini and entropy prefer split 2, which has one pure child.

**Intuition:** Entropy and Gini curve smoothly, so they reward a child that becomes purer. Error is made of straight lines, so it can stay flat.

**Follow-up:** Which measure does a regression tree use?

**Answer:** It usually uses the variance of the target in the node, which is the mean squared error around the node mean.

### 30. Why the training loss diverges

**One breath:** The first suspect is a step size that is too large, because each update overshoots and lands higher than before. A very strong L2 penalty can also diverge when the step size times the penalty is too large. A weak penalty does not by itself make the training loss rise. I then check data, gradients and numerics.

**Math:** On a quadratic loss with largest curvature $L$, gradient descent is stable for this range of step sizes $\eta$:

$$
0 < \eta < \frac{2}{L}
$$

The L2 term $\tfrac{\lambda}{2}\lVert w\rVert^2$ adds $\lambda$ to every curvature. The same update is:

$$
w \leftarrow (1-\eta\lambda)\,w - \eta\,\nabla \mathcal{L}_{\text{data}}(w)
$$

The limit becomes $\eta\,(L+\lambda) < 2$. A large $\lambda$ therefore breaks a step size that was safe before.

| Option | Verdict |
|---|---|
| The step size is too large. | Valid |
| The regularization is too strong. | Conditional, valid when $\eta(L+\lambda)$ passes 2 |
| The regularization is too weak. | Usually not a cause. It leads to overfitting. |
| Gradients explode, inputs are unscaled or labels are corrupt. | Valid |
| The loss has a sign error. | Valid |

**Intuition:** A large step jumps across the valley and climbs higher on the other side each time.

**Follow-up:** What do you try first?

**Answer:** I cut the step size by about ten times. If the loss still grows, I inspect one batch, add gradient clipping and warm-up, and look for NaN values or mixed-precision overflow.

### 31. Reading a fit plot

**One breath:** Overfitting shows as training error that keeps falling while validation error stops falling and rises. Underfitting shows as two high curves that sit close together. For overfitting I add data or regularization, reduce capacity, or stop early.

**Math:**

$$
\text{gap} = \mathcal{L}_{\text{val}} - \mathcal{L}_{\text{train}}
$$

| Action | Reduces overfitting? |
|---|---|
| Collect more data or augment it | Yes |
| Increase L2, L1 or dropout | Yes |
| Prune or limit the depth of a tree | Yes |
| Stop at the lowest validation error | Yes |
| Add layers, features or polynomial degree | No |
| Train for more epochs | No |

**Intuition:** A wide gap means that the model learned details that do not repeat in new data.

**Follow-up:** The plot shows a fitted curve that passes through every training point. Which way is the error?

**Answer:** The model has high variance. I would lower the degree or add a penalty, and I would choose the amount by cross-validation.

### 32. Gradient boosting against random forest for a fast baseline

**One breath:** For a fast baseline I usually pick a random forest. Its trees train independently, so they run in parallel, and its default settings work reasonably well. Boosting builds trees in order and needs more tuning. A tuned boosted model often reaches higher accuracy.

**Math:** A forest averages deep trees, and boosting adds shallow ones:

$$
\hat f_{\text{RF}}(x) = \frac1M\sum_{m=1}^{M} T_m(x), \qquad \hat f_M(x) = \hat f_{M-1}(x) + \eta\,h_M(x)
$$

| Statement | Verdict |
|---|---|
| A forest can train its trees in parallel. | True |
| Boosting can train its trees independently. | False. Libraries parallelize the work inside one tree. |
| Adding more trees to a forest makes it overfit more. | False in general |
| Adding more rounds to boosting can overfit. | True |
| A forest needs less tuning. | Usually true |
| Boosting is more sensitive to noisy labels. | Usually true |
| Boosting is always more accurate. | False |

**Intuition:** A forest asks many experts at once. Boosting asks one expert after another to fix the remaining mistakes.

**Follow-up:** Can boosting ever be the faster choice?

**Answer:** Yes. Histogram-based libraries with shallow trees can train very quickly on large tables, and the final model is often smaller. I would time both on a sample.

### 33. Forward pass by hand

**One breath:** For each layer I multiply the weight matrix by the previous output, add any bias, and apply the activation. I keep full precision until the end. I round only the final number to three decimals.

**Math:**

$$
z_\ell = W_\ell h_{\ell-1}, \qquad h_\ell = f_\ell(z_\ell), \qquad h_0 = x, \qquad \sigma(z) = \frac{1}{1+e^{-z}}
$$

**Worked example (Example 6 of the question):**

$$
h_1 = W_1 x = (0.5 - 0.4,\; 0.3 + 0.8) = (0.1,\; 1.1)
$$

$$
h_2 = W_2 h_1 = (0.1 - 0.55,\; 0.02 + 0.66) = (-0.45,\; 0.68)
$$

$$
z_3 = 0.8 \times (-0.45) + 1.5 \times 0.68 = 0.66, \qquad \sigma(0.66) \approx 0.659
$$

**Intuition:** Two linear layers in a row are one matrix, $W_2 W_1$. The whole network here is therefore a logistic regression.

**Follow-up:** How do you check the result quickly?

**Answer:** The sigmoid of 0 is 0.5 and its slope there is 0.25. A logit of 0.66 should give a value a little below $0.5 + 0.25 \times 0.66 = 0.665$.

**Follow-up:** What changes if the hidden layers use ReLU?

**Answer:** Each negative entry becomes zero before the next layer. In this example $h_2$ becomes $(0,\; 0.68)$, the logit is 1.02 and the output is about 0.735.

## Rapid fire

1. **Does `nn.Dropout(0.1)` drop or keep 10%?** It drops 10%, and it scales the kept units by $1/0.9$ in training.
2. **What changes in evaluation mode?** Dropout turns off, and batch norm uses its running averages.
3. **Does L1 or L2 give sparse weights?** L1 does, because its pull toward zero stays constant for small weights.
4. **Training loss falls and validation loss rises. What is happening?** The model is probably overfitting. I check that both splits come from the same distribution, then add regularization or stop early.
5. **Both losses are high. What do you do?** The model is underfitting, so I raise capacity, train longer or improve features.
6. **What is the loss of a random 10-class classifier at the start?** It is $\ln 10 \approx 2.303$.
7. **What is the gradient of softmax cross-entropy for the logits?** It is $\hat p - y$.
8. **Is KL divergence a distance?** It is not, because it is not symmetric and fails the triangle inequality.
9. **What is F1 when precision is 0.5 and recall is 1.0?** It is $1/1.5 = 0.667$.
10. **What does an AUC of 0.2 mean?** The order is mostly reversed, so flipping the scores gives 0.8. I would look for a label bug.
11. **All scores are positive and I square them. Does AUC change?** It does not, because squaring keeps the order of positive numbers. Negative scores would break this.
12. **What is the PR-AUC of a random model with 1% positives?** It is about 0.01.
13. **What are the shapes of the attention scores for `d_model=512` and 8 heads?** They are `(B, 8, T, T)`, and each head has size 64.
14. **What is the time and memory cost of standard attention?** Time is $O(T^2 d)$, and the score matrix needs $O(T^2)$ memory per head.
15. **Is RoPE applied to values?** It is not. It is applied only to queries and keys.
16. **Is FlashAttention approximate?** It is exact up to floating point rounding.
17. **What limits decode speed on one request?** Memory bandwidth usually does, because each step reads all the weights for one token.
18. **What does grouped-query attention save?** It saves cache memory and bandwidth, because several query heads share keys and values.
19. **How much memory does a 7 billion parameter model need?** The weights need about 14 GB in 16 bits and about 3.5 GB in 4 bits, before the cache.
20. **What replaces the value model in GRPO?** The mean reward of the group for the same prompt does.
21. **Is DPO online or offline?** Standard DPO is offline, because it trains on a fixed set of pairs.
22. **Why does PPO clip the ratio?** The clip removes the reward for moving far from the old policy in one update.
23. **Which reduces variance, bagging or boosting?** Bagging mainly reduces variance, and boosting mainly reduces bias.
24. **Do trees need feature scaling?** They do not, because splits depend only on order.
25. **Is the log-Q term used at serving?** It is not. It is used only in training.
26. **What does a lower contrastive temperature do?** It puts more weight on the hardest negatives, and a value that is too low makes training unstable.
27. **How do you find a nearest neighbor in 100 million vectors?** I use an approximate index such as HNSW or IVF-PQ, and I measure its recall against exact search.
28. **What should you check first when offline gains fail online?** I check for leakage, a training and serving mismatch, and an offline metric that does not match the product goal.
29. **Which cells does the false positive rate use?** It uses only the actual negatives, so it is $FP/(FP+TN)$.
30. **What is the largest binary entropy and Gini impurity?** Entropy peaks at 1 bit and Gini at 0.5, both when the classes are even.
31. **Is classification error a valid impurity measure?** It is valid, but it is a weak rule for choosing splits.
32. **Which step size limit applies on a quadratic loss?** It must stay below 2 divided by the largest curvature.
33. **Do two linear layers add expressive power?** They do not, because their product is one matrix.
34. **Which trains in parallel across trees, a forest or boosting?** A random forest does.

## Delivery checklist

- **Definition first:** Say what the thing is before you say why it helps.
- **Define symbols:** Say that $p$ is the drop probability before you state the scaling rule.
- **One limit per answer:** Name one case where the method fails, because it shows judgment.
- **Business link:** Tie every metric answer to the action and the cost of an error.
- **Honest gaps:** Say when you have not read a report, then explain what you would expect and why.
