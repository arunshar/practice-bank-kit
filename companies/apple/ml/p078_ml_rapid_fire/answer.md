# p078 answer bank: Rapid-fire ML fundamentals and model debugging

## How to run the round

Give the one-breath answer first and then stop. Offer the math or an example only when the interviewer wants more.

**Checklist for any system:** I state the data, labels, model, loss, offline metrics, online metrics, serving and monitoring, in that order.

**Product link for any model or metric:** I say what the label is, what arrives late, what is biased, what I can measure online, and which failure should page someone.

**Order for any debugging question:** I check data, then training, then serving, then the metric itself, then the user segment. If the drop follows a deploy, I roll back first when the harm is real, and I diagnose afterward.

---

## 1. Classification pipeline

### 1.1 Data cleaning and labels

**One-breath answer:** I define the label and the moment of prediction first. Then I remove duplicates, check ranges and missing values, audit a sample of labels, and split the data so that no future or same-user information leaks.

**Math:** With symmetric label noise at rate $\rho$ in a binary task, where the label flips are independent of the model's errors, a classifier with true accuracy $a$ shows a measured accuracy of

$$
a_{\text{measured}} = a(1-\rho) + (1-a)\rho
$$

With $a = 0.95$ and $\rho = 0.05$, the measured accuracy is $0.905$.

**Intuition:** Noisy test labels hide real progress, so cleaning the test set often pays off before a larger model does.

**Follow-up:** How do you detect leakage?

**Answer:** I look for a single feature with implausibly high importance, and I check when each feature value became known. I then retrain with a time-based and user-grouped split. A large fall in the metric confirms the leak.

### 1.2 Features

**One-breath answer:** I build features that exist at prediction time, and I compute them with the same code in training and serving. Counts get a log transform, high-cardinality ids get embeddings or hashing, and missing values get an explicit flag.

**Math:** Smoothed target encoding pulls rare categories toward the global mean $\mu$, where $n_c$ is the category count, $\bar y_c$ is its mean label and $m$ is the smoothing strength:

$$
\hat y_c = \frac{n_c \bar y_c + m\mu}{n_c + m}
$$

**Intuition:** A category seen twice should not get an extreme value, so the prior acts like $m$ extra average examples.

**Follow-up:** What goes wrong with target encoding?

**Answer:** The row's own label leaks into its feature. I compute the encoding out of fold, or from past data only.

### 1.3 Model choice

**One-breath answer:** I start with logistic regression as a baseline and gradient-boosted trees for medium tabular data. I use a neural network for text, images, audio, huge sparse ids, or when I need shared embeddings.

**Math:** For squared error, the expected test error splits into three parts:

$$
\mathbb{E}\big[(y-\hat f(x))^2\big] = \text{Bias}^2 + \text{Variance} + \sigma^2
$$

**Intuition:** Boosting mainly reduces bias by fitting what is left over. Bagging mainly reduces variance by averaging trees that differ.

**Follow-up:** Would you ship the deep model if it wins by 0.1% AUC?

**Answer:** I would ship it only if the gain holds across seeds and time splits, moves the online metric, and pays for its latency, memory and upkeep.

### 1.4 Training and class imbalance

**One-breath answer:** I train with cross-entropy, a validation set and early stopping. For imbalance I first pick the right metric and threshold, and then I try class weights or negative downsampling. I recalibrate afterward if I need true probabilities.

**Math:** Weighted cross-entropy for one example is

$$
\mathcal{L} = -\big[w_1\, y\log p + w_0\,(1-y)\log(1-p)\big]
$$

The logistic gradient with respect to the logit $z$ is $p - y$ when both weights are 1.

**Intuition:** Reweighting changes the effective base rate the model sees, so ranking may stay good while the probabilities shift.

**Follow-up:** Training loss falls but validation loss rises. What do you do?

**Answer:** That pattern is overfitting, provided the two sets share a distribution. I add data or regularization, reduce capacity, and stop earlier. I also check for a split mismatch.

### 1.5 Offline evaluation

**One-breath answer:** I choose the metric from the cost of each error. ROC-AUC measures ranking, PR-AUC is more informative for rare positives, log loss measures probability quality, and precision and recall at a threshold describe the actual decision.

**Math:** AUC is the chance that a random positive outranks a random negative, with ties counted as half:

$$
\text{AUC} = P(s^+ > s^-) + \tfrac12 P(s^+ = s^-)
$$

$$
F_1 = \frac{2PR}{P+R}
$$

If a false positive costs $c_{FP}$ and a false negative costs $c_{FN}$, the best threshold on a calibrated probability is

$$
t^* = \frac{c_{FP}}{c_{FP}+c_{FN}}
$$

**Intuition:** AUC does not depend on any threshold. It says nothing about whether a score of 0.3 means 30%.

**Follow-up:** Why can ROC-AUC look good when positives are 0.1% of the data?

**Answer:** The false positive rate divides by a huge number of negatives. A tiny rate can still mean many false alarms for each true positive, and precision shows that.

### 1.6 Online evaluation

**One-breath answer:** I run the model in shadow mode to check parity and latency. Then I start a small canary, and then a randomized A/B test with one primary metric, guardrails and a sample size fixed in advance.

**Math:** The lift estimate and its standard error for two proportions are

$$
\hat\delta = \hat p_B - \hat p_A,\qquad
SE = \sqrt{\frac{\hat p_A(1-\hat p_A)}{n_A}+\frac{\hat p_B(1-\hat p_B)}{n_B}}
$$

**Intuition:** Offline data came from the old model's choices. Only live traffic shows how users react to the new choices.

**Follow-up:** What do you do when you cannot run an A/B test?

**Answer:** I use a staged rollout with difference-in-differences, a switchback design, or off-policy estimates from logged propensities. I state the extra assumptions each one needs.

### 1.7 Monitoring

**One-breath answer:** I monitor four layers, which are system health, input data, predictions, and labeled outcomes. Labels arrive late, so input and prediction checks provide the early warning.

**Math:** The ratio of average prediction to average outcome is a cheap health check, and a healthy value is near 1:

$$
\text{calibration ratio} = \frac{\sum_i \hat p_i}{\sum_i y_i}
$$

**Intuition:** The first layer shows that the service is alive, and the last layer shows that it is still right.

**Follow-up:** Which failure should wake someone up?

**Answer:** Failures that hurt users now should page. Examples are high error rates, a feature that becomes all null, or a collapse in the prediction distribution. Slow drift should open a ticket.

---

## 2. Language models

### 2.1 Transformer structure and attention

**One-breath answer:** A decoder block has masked multi-head self-attention and a feed-forward network. Each one has a residual connection and a normalization layer. Attention mixes information across tokens, and the feed-forward network transforms each token alone.

**Math:** With causal mask $M$, whose entries are $0$ for allowed positions and $-\infty$ for future ones:

$$
\text{Attention}(Q,K,V)=\text{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}+M\right)V
$$

If the entries of $q$ and $k$ are independent with mean 0 and variance 1, then $\text{Var}(q^\top k)=d_k$. Dividing by $\sqrt{d_k}$ brings the variance back to 1. Attention compute grows as $O(T^2 d)$ in the sequence length $T$, and the feed-forward part grows only linearly in $T$.

**Intuition:** Each token sends a query, compares it with every key, and takes a weighted average of the values. Without scaling, large scores push softmax toward one-hot, and its gradients become tiny.

**Follow-up:** Why do models use several heads, and why pre-norm?

**Answer:** Several heads can learn different relations at about the same cost, because each head uses dimension $d/h$. Pre-norm leaves a clean residual path, so deep stacks train more stably.

### 2.2 Position information

**One-breath answer:** Attention without a mask has no sense of order, so I must add position. Rotary embeddings (RoPE) rotate queries and keys by an angle that grows with position, and the score then depends on relative distance.

**Math:** For each 2-D pair of dimensions with frequency $\theta$ and rotation matrix $R$:

$$
(R_{m\theta}q)^\top(R_{n\theta}k)=q^\top R_{(n-m)\theta}\,k
$$

**Intuition:** Two clock hands that both turn keep the same angle between them, so only the gap $n-m$ matters.

**Follow-up:** Why does quality fall beyond the training length?

**Answer:** The model meets relative angles it never saw in training. Rescaling the frequencies and a short fine-tune on long documents usually help.

### 2.3 Supervised fine-tuning (SFT)

**One-breath answer:** SFT continues next-token training on prompt and response pairs. The loss is usually computed on the response tokens only. It teaches format, tone and task behavior from demonstrations.

**Math:** With mask $m_t = 1$ on response tokens:

$$
\mathcal{L}_{\text{SFT}}=-\frac{1}{\sum_t m_t}\sum_t m_t\log p_\theta(x_t\mid x_{<t})
$$

LoRA freezes $W$ and learns a low-rank update:

$$
W' = W+\frac{\alpha}{r}BA
$$

It trains $r(d_{in}+d_{out})$ parameters. For a $4096\times4096$ matrix with $r=16$, that is 131,072 parameters, or about 0.78% of the matrix.

**Intuition:** SFT shows the model good answers. It does not tell the model which mistakes are worse than others.

**Follow-up:** What usually goes wrong?

**Answer:** Common causes are a wrong chat template, a wrong loss mask, duplicated or low-quality examples, and forgetting of older skills. I decode a few batches with the mask visible before I train.

### 2.4 Direct preference optimization (DPO)

**One-breath answer:** DPO learns from pairs of a preferred and a rejected answer. It raises the preferred answer relative to the rejected one, measured against a frozen reference model. It needs no separate reward model and no sampling during training.

**Math:** For prompt $x$, winner $y_w$, loser $y_l$ and strength $\beta$:

$$
\mathcal{L}_{\text{DPO}}=-\log\sigma\!\left(\beta\left[\log\frac{\pi_\theta(y_w|x)}{\pi_{\text{ref}}(y_w|x)}-\log\frac{\pi_\theta(y_l|x)}{\pi_{\text{ref}}(y_l|x)}\right]\right)
$$

It follows from the KL-regularized reward objective, whose optimum is $\pi^*(y|x)\propto\pi_{\text{ref}}(y|x)\exp(r(x,y)/\beta)$. The normalizer cancels inside a pair.

**Intuition:** The scaled log-ratio plays the role of a reward, so the loss is a logistic regression on reward differences.

**Follow-up:** Why run SFT first, and what do you watch during DPO?

**Answer:** The preferred answers should already be likely under the reference model, and SFT makes that true. I watch the reward margin, the KL from the reference, answer length, and a held-out win rate. The absolute likelihood of the winners can fall even while the loss improves.

### 2.5 SFT, DPO, PPO and GRPO

**One-breath answer:** I use SFT when I have good demonstrations, DPO when I have offline preference pairs, and PPO or GRPO when I can score fresh samples with a reward or a verifier.

**Math:** GRPO samples a group of $G$ answers per prompt and uses the group as its baseline:

$$
A_i=\frac{r_i-\text{mean}(r_{1:G})}{\text{std}(r_{1:G})+\epsilon}
$$

**Intuition:** SFT copies, DPO compares, and online RL explores.

### 2.6 Prompt engineering and prompt evaluation

**One-breath answer:** I treat a prompt like code. It has a clear task, context, examples, an output schema and a version number. I change one thing at a time and score every version on a fixed test set.

**Math:** Two prompts run on the same items form paired data. If $b$ items flip from wrong to right and $c$ flip from right to wrong, McNemar's statistic is

$$
\chi^2=\frac{(b-c)^2}{b+c}
$$

With $b=30$ and $c=15$, the statistic is $5.0$, which exceeds the 5% cutoff of $3.84$.

**Intuition:** Items that both prompts get right carry no information about which prompt is better.

**Follow-up:** When do you stop prompting and fine-tune?

**Answer:** I fine-tune when failures are consistent, I have enough clean examples, and the prompt has become too long or slow. If the model lacks facts, I add retrieval first.

### 2.7 Agents

**One-breath answer:** An agent is a model in a loop that picks a tool, reads the result, and decides on the next step until it finishes or hits a limit. I prefer a fixed workflow when the steps are known, because it is cheaper and easier to test.

**Math:** If each of $n$ required steps succeeds independently with probability $p$, then

$$
P(\text{success})=p^n
$$

With $p=0.95$ and $n=10$, success is about $0.60$.

**Intuition:** Small error rates compound, so validation and retries at each step matter more than a clever plan.

**Follow-up:** How do you make an agent safe?

**Answer:** I give tools the least privilege, validate arguments, and set step and cost limits. Irreversible actions need human approval. Tool output is treated as untrusted data because it can carry injected instructions.

### 2.8 Model Context Protocol (MCP)

**One-breath answer:** MCP is an open protocol that connects AI applications to tools and data through one interface. A host application runs clients, and each client talks to a server that exposes tools, resources and prompts over JSON-RPC 2.0.

**Math:** The gain is in integration count. For $M$ applications and $N$ tools, a shared protocol replaces custom connectors with adapters:

$$
M\times N \;\rightarrow\; M+N
$$

**Intuition:** Function calling is how a model asks for an action. MCP is how an application finds and reaches the thing that performs it.

**Follow-up:** What are the risks? A tool result can carry instructions that the model follows, which is prompt injection. A tool can also have more access than the task needs. Limit each tool's permissions, validate its arguments, treat its output as data, and ask a person before an action that cannot be undone.

### 2.9 Knowledge distillation

**One-breath answer:** A small student learns to match a large teacher's output distribution, usually together with the true labels. It is a standard way to reach on-device size with less loss than training the student from scratch.

**Math:** With teacher logits $z_t$, student logits $z_s$ and temperature $T$:

$$
\mathcal{L}=(1-\lambda)\,CE(y,\text{softmax}(z_s))+\lambda T^2\,KL\big(\text{softmax}(z_t/T)\,\|\,\text{softmax}(z_s/T)\big)
$$

The factor $T^2$ keeps the soft gradients at a similar size as $T$ changes, because they shrink roughly as $1/T^2$.

**Intuition:** The teacher's small probabilities show which wrong answers are nearly right, and one-hot labels do not carry that information.

**Follow-up:** How do you distill a language model?

**Answer:** I can match token distributions, or train the student on teacher-written answers. Scoring the student's own samples with the teacher reduces the mismatch between training and generation. I also check that the teacher's license allows it.

### 2.10 Evaluating a language model

**One-breath answer:** I use four layers. They are automatic checks for tasks with a known answer, a rubric scored by a model judge, human review on a sample, and online metrics. I also track safety, latency and cost for each version.

**Math:** Perplexity is the exponential of the average negative log-likelihood:

$$
PPL=\exp\!\left(-\frac1N\sum_t\log p(x_t\mid x_{<t})\right)
$$

Cohen's kappa checks a judge against humans, with observed agreement $p_o$ and chance agreement $p_e$:

$$
\kappa=\frac{p_o-p_e}{1-p_e}
$$

With $p_o=0.85$ and $p_e=0.50$, $\kappa=0.70$.

**Intuition:** A judge is a measuring tool, so I calibrate it before I trust its readings.

**Follow-up:** Which biases does a model judge have?

**Answer:** It may favor the first answer, longer answers, and text in its own style. I swap the order, control for length, use a clear rubric, and re-check against human labels when the judge model changes.

---

## 3. Ads and ranking

### 3.1 Binary CTR prediction

**One-breath answer:** The label is click or no click for each impression, and the model outputs a probability trained with log loss. Calibration matters because the auction multiplies that probability by money.

**Math:**

$$
\mathcal{L}=-\frac1N\sum_i\big[y_i\log\hat p_i+(1-y_i)\log(1-\hat p_i)\big]
$$

Normalized entropy divides the log loss by the entropy of the base rate $\bar p$, so values below 1 beat a constant prediction:

$$
NE=\frac{\mathcal{L}}{-[\bar p\log\bar p+(1-\bar p)\log(1-\bar p)]}
$$

**Intuition:** A low click rate makes raw log loss look small, and dividing by the base entropy removes that illusion.

**Follow-up:** You keep only a fraction $w$ of the negatives. How do you fix the predictions?

**Answer:** The odds are inflated by $1/w$, so I map the model output $p$ back with

$$
q=\frac{p}{p+(1-p)/w}
$$

With $p=0.2$ and $w=0.1$, the corrected value is about $0.024$.

### 3.2 DCN v1 versus v2

**One-breath answer:** Both add a cross network that builds explicit feature interactions, and each layer raises the interaction degree by one. Version 1 uses a weight vector per layer, which is cheap but weak. Version 2 uses a weight matrix, which is more expressive and can be made low-rank.

**Math:** Version 1:

$$
x_{l+1}=x_0\,(x_l^\top w_l)+b_l+x_l
$$

Version 2:

$$
x_{l+1}=x_0\odot(W_l x_l+b_l)+x_l
$$

The low-rank form uses $W_l=U_lV_l^\top$ with $U_l,V_l\in\mathbb{R}^{d\times r}$. Weights and biases per layer are $2d$ in version 1, $d^2+d$ in version 2, and $2dr+d$ in the low-rank form.

**Intuition:** In version 1, $x_l^\top w_l$ is a single number, so every coordinate of $x_0$ is scaled equally. In version 2, each coordinate gets its own scale, so the model can weight individual feature pairs.

**Follow-up:** Why not rely on a plain MLP?

**Answer:** An MLP can approximate products, but it learns them inefficiently from sparse data. The cross network supplies them directly. A deep network still runs in parallel or after it to capture the remaining patterns.

### 3.3 Calibration

**One-breath answer:** A model is calibrated when events predicted at 5% happen about 5% of the time. I check reliability by bucket and by segment. I fix it with Platt scaling, isotonic regression or temperature scaling on fresh held-out data.

**Math:** Expected calibration error over buckets $B_k$:

$$
ECE=\sum_k\frac{|B_k|}{N}\,\big|\bar y_k-\bar p_k\big|
$$

Platt scaling fits $\hat p=\sigma(az+b)$ on the logit $z$.

**Intuition:** AUC checks the order of ads, while calibration checks the price tag on each one.

**Follow-up:** Does calibration change AUC?

**Answer:** A strictly increasing map such as Platt scaling with $a>0$ keeps AUC the same. Isotonic regression can create ties, so it may change AUC slightly. A separate map per segment can change the global order.

### 3.4 Labels that arrive late

**One-breath answer:** A conversion may arrive days after the click, so recent examples look negative when they are only unfinished. I either wait for a fixed window, or train early and correct for the delay.

**Math:** If the true conversion probability is $p$ and the delay is exponential with rate $\lambda$, then after waiting time $e$

$$
P(\text{no conversion seen yet})=(1-p)+p\,e^{-\lambda e}
$$

This quantity is the likelihood of an example that is still unlabeled.

**Intuition:** A click from ten minutes ago with no purchase says very little, while one from thirty days ago says a lot.

**Follow-up:** What is the tradeoff in the waiting window?

**Answer:** A long window gives cleaner labels and a staler model. I pick it from the measured delay curve. Another option is to keep a short window with a delay model and a daily correction on mature data.

### 3.5 Bidding and auction objectives

**One-breath answer:** The platform ranks ads by expected value per impression, often with a quality term. The advertiser wants the most conversions or value under a budget or a cost target. The model links them through predicted click and conversion rates.

**Math:** For a cost-per-click bid:

$$
eCPM=1000\cdot bid_{CPC}\cdot pCTR
$$

A bidder that maximizes conversions under budget $B$ and target cost $T$ solves, with cost $c_i$ and win indicator $x_i$:

$$
\max\sum_i pCVR_i\,x_i\quad\text{s.t.}\quad \sum_i c_ix_i\le B,\quad \sum_i c_ix_i\le T\sum_i pCVR_i\,x_i
$$

Here $i$ is one click opportunity. For second-price auctions, with multipliers $\lambda$ for the budget and $\mu$ for the cost target, the best bid per click is

$$
bid_i=\frac{1+\mu T}{\lambda+\mu}\,pCVR_i
$$

**Intuition:** One slowly changing multiplier controls spending, and the prediction decides which chances deserve it.

**Follow-up:** Is truthful bidding optimal in every auction?

**Answer:** It is optimal in a single-slot second-price auction without budgets. It is not in a first-price auction, where bidders shade their bids, nor in a generalized second-price auction with several slots.

### 3.6 CPA design

**One-breath answer:** The advertiser states a target cost per conversion. The system multiplies it by the predicted conversion rate to get a click bid, and a feedback controller adjusts the bid so that the realized cost stays on target.

**Math:**

$$
bid_{CPC}=T\cdot pCVR,\qquad eCPM=1000\cdot T\cdot pCTR\cdot pCVR
$$

A target of 20 dollars and a pCVR of 0.03 give a click bid of 0.60 dollars.

**Intuition:** If the conversion rate is predicted twice too high, the system bids twice too much and the advertiser's cost rises. That is why calibration is part of the bidding design.

**Follow-up:** How do you handle a new campaign with no conversions?

**Answer:** I start from a prior built on similar campaigns and on earlier events such as add-to-cart. I cap the exploration spend and widen the range as conversions arrive. The controller must use matured conversions, or it will react to missing labels.

### 3.7 A/B testing

**One-breath answer:** I randomize by user, choose one primary metric and guardrails, compute the sample size, and run for full weeks. Then I check the traffic split before I read the result.

**Math:** For 80% power at the 5% level, the sample per arm for an absolute effect $\delta$ is about

$$
n\approx\frac{16\,p(1-p)}{\delta^2}
$$

With $p=0.02$ and a relative lift of 2%, $\delta=0.0004$ and $n\approx1.96$ million per arm. CUPED uses pre-experiment data with correlation $\rho$, and the variance becomes

$$
\text{Var}_{\text{CUPED}}=(1-\rho^2)\,\text{Var}
$$

**Intuition:** Halving the effect you want to detect needs four times the users.

**Follow-up:** What can invalidate an ads experiment?

**Answer:** Arms can share the same advertiser budget, so one arm takes spend from the other. I split budgets or randomize by advertiser or market. Other threats are peeking, many metrics without correction, novelty effects and a sample ratio mismatch.

### 3.8 Why offline AUC and business metrics diverge

**One-breath answer:** AUC measures order over logged impressions. Revenue depends on calibrated values, on the few items at the top, and on traffic that the new model itself changes.

**Math:** Group AUC compares items only within one user, weighted by impressions $n_u$:

$$
GAUC=\frac{\sum_u n_u\,AUC_u}{\sum_u n_u}
$$

**Intuition:** A model can raise global AUC by learning which users click a lot. That does not help it choose between two ads for the same user.

**Follow-up:** Name the main causes you would check.

**Answer:** I would check selection bias in the logs, position bias, poor calibration, a gap between training and serving features, added latency, and a metric that ignores price. Replay with logged propensities and an online test settle the question.

---

## 4. Production debugging

### 4.1 Story: CTR drops after a deploy

**One-breath answer:** I confirm that the drop is real and matches the deploy time. I roll back if it is hurting users. Then I check data, training, serving, the metric and the segments in that order.

**Math:** A total rate is a weighted sum $R=\sum_s w_sr_s$ over segments. Its change splits exactly, with bars for the mean of before and after:

$$
\Delta R=\sum_s\bar w_s\,\Delta r_s+\sum_s\bar r_s\,\Delta w_s
$$

The first sum is a change of behavior within segments. The second is a change of traffic mix.

**Intuition:** A total can fall while every segment stays flat, only because more traffic came from a low-rate segment.

**Spoken walk-through:**

1. **Data:** I check for null rates, late feature tables, changed units and new category values.
2. **Training:** I compare the training window, the label definition and the offline metrics with the previous version.
3. **Serving:** I replay logged requests through the old and new models and compare features and scores row by row. I also check latency, timeouts and fallback rates.
4. **Metric:** I check whether click logging, bot filtering or the denominator changed.
5. **Segment:** I slice by app version, platform, country, new users and position.

**Follow-up:** Offline metrics are fine and the online metric is down. What is your first suspect?

**Answer:** I suspect a difference between training and serving features. I log the served feature vector and compare it with the offline value for the same request id. Afterward I add a parity test to the release gate.

### 4.2 Story: training runs out of GPU memory

**One-breath answer:** I first ask when it crashes. A crash on the first step means the job is too big. A crash after many steps points to a long batch, a leak or fragmentation. Then I measure memory before I change anything.

**Math:** Training memory is roughly

$$
M\approx M_{\text{params}}+M_{\text{grads}}+M_{\text{optimizer}}+M_{\text{activations}}
$$

With Adam in FP32, the first three need $4+4+8=16$ bytes per parameter, so a 7-billion-parameter model needs about 112 GB before activations. Activations grow with batch size, sequence length, depth and width. The logits alone can hurt. A batch of 8 with 4,096 tokens and a vocabulary of 128,000 takes about 16.8 GB in FP32.

**Intuition:** Parameters set a fixed cost, and batch size times sequence length sets the variable cost.

**Fixes in order:**

1. I log allocated and peak memory for each step, plus the batch shape at the crash.
2. I look for leaks. Typical ones are adding the loss tensor to a running total without `.item()`, keeping outputs in a list, and running validation without `torch.no_grad()`.
3. I cap or bucket the sequence length, and I lower the micro-batch with gradient accumulation.
4. I turn on mixed precision and a memory-efficient attention kernel.
5. I add activation checkpointing, which recomputes activations in the backward pass.
6. I use LoRA or an 8-bit optimizer if full fine-tuning is not required.
7. I shard with FSDP or ZeRO, or split the model with tensor or pipeline parallelism.

**Follow-up:** What does activation checkpointing cost?

**Answer:** With $\sqrt L$ segments over $L$ layers, stored activations fall from $O(L)$ to $O(\sqrt L)$. The price is about one extra forward pass, which is often around 30% more time per step.

**Second follow-up:** Does gradient accumulation give the same result as a large batch?

**Answer:** It gives the same gradient when each loss is scaled correctly and the layers do not depend on batch statistics. Batch normalization breaks the match. With uneven numbers of valid tokens, I must normalize by the total token count.

### 4.3 Bad embeddings

**One-breath answer:** I check the version, the normalization and the preprocessing first, because a query encoder and an index from different versions give nonsense. Then I inspect nearest neighbors, vector norms and the spread of the space.

**Math:** Let $p_i=\sigma_i/\sum_j\sigma_j$ over the singular values of the centered embedding matrix. The effective rank is

$$
r_{\text{eff}}=\exp\!\left(-\sum_i p_i\log p_i\right)
$$

A value far below the embedding dimension points to collapse onto a few directions. Centering removes a direction that all vectors share, so I also report the average cosine similarity between random pairs. A value near 1 shows the other kind of collapse.

**Intuition:** If all vectors point in nearly the same direction, every item looks like a neighbor of every other item.

**Follow-up:** How do you separate a bad model from a bad index?

**Answer:** I run exact search on a sample. If exact search gives good neighbors and the approximate index does not, the index is at fault. If exact search is also bad, I look at the encoder, the training negatives and the input data.

### 4.4 Metric regressions

**One-breath answer:** I check that the metric definition and test set did not change, and I estimate the noise. Then I bisect across code, data, config and dependencies until one change explains the drop.

**Math:** For paired per-example differences $d_i$ with sample standard deviation $s_d$:

$$
\bar d\pm1.96\,\frac{s_d}{\sqrt n}
$$

**Intuition:** The same model scored twice on the same items should agree, so paired differences remove most of the noise.

**Follow-up:** The average is flat, but one segment fell. Do you ship?

**Answer:** It depends on the size and importance of the segment. I set guardrails for key segments in advance. A large drop for a protected or safety-related group blocks the release.

### 4.5 Data drift

**One-breath answer:** Covariate shift changes $P(x)$, label shift changes $P(y)$, and concept drift changes $P(y\mid x)$. I detect the first from inputs, but I need labels to confirm the third.

**Math:** The population stability index compares bucket shares $a_i$ now with $e_i$ at the reference time:

$$
PSI=\sum_i(a_i-e_i)\ln\frac{a_i}{e_i}
$$

Common rules of thumb treat values under 0.1 as stable and values over 0.25 as a large shift.

**Intuition:** A drift alarm says that the world looks different. It does not say that the model is wrong.

**Follow-up:** Do you retrain at every drift alarm?

**Answer:** I do not. I first rule out a broken pipeline, because retraining on bad data makes things worse. I retrain when labeled or proxy performance falls, and the new model must pass the usual gates.

---

## 5. Domain topics

### 5.1 Domain adaptation in the technical sense

**One-breath answer:** The model was trained on a source distribution and must work on a target one. I fine-tune if I have some target labels. Without them I try reweighting, self-training, or features that look alike in both domains.

**Math:** Under covariate shift, importance weights turn source loss into target loss:

$$
\mathbb{E}_{T}[\ell(x,y)]=\mathbb{E}_{S}\!\left[\frac{p_T(x)}{p_S(x)}\,\ell(x,y)\right]
$$

**Intuition:** Source examples that look like the target should count more.

**Follow-up:** When does reweighting fail?

**Answer:** It fails when the target contains inputs the source never covers, because no weight can create missing examples. It also fails when $P(y\mid x)$ changes, and large weights give high variance.

### 5.2 Audio processing

**One-breath answer:** I resample the audio, cut it into short overlapping windows, take a Fourier transform, map the energy to a mel scale and take the log. The result is an image-like input for a convolutional or Transformer encoder.

**Math:** One common mel formula is

$$
m=2595\log_{10}\!\left(1+\frac{f}{700}\right)
$$

At 16 kHz, a 25 ms window has 400 samples and a 10 ms hop has 160 samples, which gives about 100 frames per second. The highest frequency that can be represented is 8 kHz.

**Intuition:** Human hearing separates low pitches better than high ones, and the mel scale gives them more bins.

**Follow-up:** A speech model works in the lab and fails on a phone. Why?

**Answer:** Likely causes are the sample rate, microphone response, noise, echo, codec artifacts and distance from the speaker. I record on real devices, add noise and room-response augmentation, and evaluate by device and noise level.

### 5.3 Image and video compression

**One-breath answer:** JPEG converts color, reduces chroma resolution, applies a block cosine transform, quantizes the coefficients and entropy-codes them. Video codecs also predict each frame from others with motion vectors and store only the residual.

**Math:** A codec trades rate $R$ against distortion $D$:

$$
\min\; D+\lambda R,\qquad PSNR=10\log_{10}\frac{MAX^2}{MSE}
$$

Raw 1080p video at 30 frames per second and 24 bits per pixel needs about 1.49 Gbps. A 5 Mbps stream is therefore a reduction of about 300 times.

**Intuition:** Eyes notice brightness edges more than fine color, and neighboring frames are nearly the same. Codecs remove what we would not notice or could predict.

**Follow-up:** How does compression affect a vision model?

**Answer:** Artifacts shift the input distribution, so a model trained on clean images can fail on compressed video. I train with the same codecs and bitrates and report accuracy against bitrate. PSNR also misses perceived quality, so I add SSIM or a learned metric and the task metric.

### 5.4 Multimodal embeddings

**One-breath answer:** I train an image encoder and a text encoder so that matching pairs are close in one shared space. This allows search in both directions and zero-shot classification.

**Math:** With normalized embeddings $u_i,v_j$ and temperature $\tau$, the image-to-text loss is

$$
\mathcal{L}_{i\to t}=-\frac1N\sum_i\log\frac{\exp(u_i^\top v_i/\tau)}{\sum_j\exp(u_i^\top v_j/\tau)}
$$

The full CLIP-style loss averages it with the text-to-image direction.

**Intuition:** Each image must pick its caption out of the batch, so a larger batch is a harder quiz.

**Follow-up:** How does the sigmoid version differ?

**Answer:** SigLIP treats each pair as its own yes or no question, with label $z_{ij}=1$ for a match and $-1$ otherwise. It needs no softmax over the whole batch, so it is easier to split across devices:

$$
\mathcal{L}=-\frac1N\sum_{i,j}\log\sigma\big(z_{ij}(t\,u_i^\top v_j+b)\big)
$$

### 5.5 Model optimization for devices

**One-breath answer:** I profile first, and then I combine a smaller architecture, distillation, quantization, pruning and operator fusion. I measure latency, peak memory, energy and quality on the real device.

**Math:** The roofline model bounds speed by compute or by memory, where $I$ is the number of operations per byte moved:

$$
\text{attainable FLOP/s}=\min(\text{peak FLOP/s},\; I\times\text{bandwidth})
$$

**Intuition:** If the chip waits for memory, fewer multiplications will not make the model faster.

**Follow-up:** You pruned 50% of the weights and saw no speedup. Why?

**Answer:** Scattered zeros still pass through dense kernels. I need structured pruning that removes whole heads, channels or layers, or hardware that supports that sparsity pattern.

---

## 6. Inference and deployment

### 6.1 Latency and memory limits of a served language model

**One-breath answer:** Prefill reads the whole prompt in parallel and is usually limited by compute. It dominates time to first token. Decode writes one token at a time and is usually limited by memory bandwidth, which sets the time per token.

**Math:**

$$
\text{latency}\approx TTFT+(N_{\text{out}}-1)\cdot TPOT
$$

For one sequence, decode speed is bounded by bandwidth over the bytes read for each token:

$$
\text{tokens/s}\lesssim\frac{\text{memory bandwidth}}{\text{model bytes}}
$$

A 7-billion-parameter model takes about 14 GB in FP16 and 3.5 GB in INT4. At 100 GB/s, the bounds are about 7 and 29 tokens per second.

**Intuition:** Every new token has to read almost all the weights once, so smaller weights mean faster tokens.

**Follow-up:** Users complain about a slow first token. What do you change?

**Answer:** I check queue time first. Then I shorten the prompt, cache shared prefixes, and split long prefills into chunks so that they do not block other requests.

### 6.2 KV cache

**One-breath answer:** The cache stores the keys and values of past tokens, so each new token computes only its own query, key and value. It removes repeated work, and it costs memory that grows linearly with sequence length and batch size.

**Math:**

$$
M_{KV}=2\cdot L\cdot n_{kv}\cdot d_{head}\cdot T\cdot B\cdot\text{bytes}
$$

With 32 layers, 8 key-value heads, head size 128 and FP16, one token takes 128 KiB. A sequence of 8,192 tokens takes 1 GiB.

**Intuition:** Past tokens never change in a causal model, so their keys and values can be saved like notes.

**Follow-up:** How do you shrink it?

**Answer:** Grouped-query attention shares key-value heads, and quantizing the cache cuts its bytes. A sliding window limits $T$. Paged allocation reduces wasted memory, and prefix sharing avoids duplicate copies.

### 6.3 Quantization

**One-breath answer:** Quantization stores weights, and sometimes activations, in fewer bits. Post-training methods need little or no data. Quantization-aware training costs more and helps most at low bit widths.

**Math:** With scale $s$ and zero point $z$:

$$
q=\text{clip}\big(\text{round}(x/s)+z\big),\qquad \hat x=s(q-z)
$$

Inside the range, uniform rounding error has variance of about $s^2/12$.

**Intuition:** One extreme value stretches the scale and wastes levels on empty space. Scales per channel or per group limit that damage.

**Follow-up:** The INT4 model is worse on some tasks. What do you do? First measure the loss per task and find the layers that cause it. Then keep those layers in a higher precision, use finer groups or better calibration data, and try quantization-aware training if the loss remains.

### 6.4 Batching

**One-breath answer:** Batching shares one pass over the weights among many requests, so throughput rises. Continuous batching adds and removes requests at every token step, so short answers do not wait for long ones.

**Math:** Little's law links the average number of requests in the system to arrival rate $\lambda$ and mean latency $W$:

$$
N=\lambda W
$$

At 20 requests per second and 3 seconds each, 60 requests are active, so the KV cache must hold about 60 sequences.

**Intuition:** A bus that lets people on and off at every stop is fuller than one that waits for the whole group to finish.

**Follow-up:** Why not raise the batch size without limit?

**Answer:** Time per token rises for each user, and the cache fills the memory. I raise the batch until the latency target is about to break, and I report throughput that meets the target.

### 6.5 Speculative decoding

**One-breath answer:** A small draft model proposes several tokens, and the large model checks them in one pass. With the standard acceptance rule, the output distribution stays the same as that of the large model.

**Math:** With draft length $k$ and an independent acceptance rate $\alpha$, the expected tokens per large-model pass are

$$
\mathbb{E}[\text{tokens}]=\frac{1-\alpha^{k+1}}{1-\alpha}
$$

With $\alpha=0.8$ and $k=4$, this is about $3.36$.

**Intuition:** Checking four guesses in one pass reads the weights once, so it costs about the same memory traffic as writing one token.

**Follow-up:** When does it not help?

**Answer:** It helps little when the batch is already large, because the hardware is no longer waiting on memory. It also fails when the draft model is slow or often wrong.

### 6.6 Training a vision encoder

**One-breath answer:** A vision Transformer cuts an image into patches, projects each one to a vector, adds positions and runs a Transformer. I can pretrain it with labels, image-text contrast, masked reconstruction or self-distillation, and then fine-tune.

**Math:** For an $H\times W$ image and patch size $P$:

$$
N=\frac{HW}{P^2}
$$

A 224-pixel square image with 16-pixel patches gives 196 tokens. A 336-pixel image with 14-pixel patches gives 576 tokens.

**Intuition:** Smaller patches show finer detail, but attention cost grows with the square of the token count.

**Follow-up:** How do you connect it to a language model, and what changes for video?

**Answer:** I train a small projector from image features to the language model's embedding size while both large models stay frozen. Then I unfreeze parts with a low learning rate. For video I sample frames, pool or merge tokens across time, and add time positions, because raw token counts grow with every frame.

---

## 7. Internship variant: math and statistics

### 7.1 Permutations and combinations

**One-breath answer:** I use permutations when order matters and combinations when it does not. For repeated items, I divide by the orderings that look the same.

**Math:**

$$
P(n,k)=\frac{n!}{(n-k)!},\qquad \binom nk=\frac{n!}{k!(n-k)!}
$$

The number of ways to put $n$ identical items into $k$ distinct boxes is $\binom{n+k-1}{k-1}$.

**Intuition:** Choosing three people for a team ignores order. Choosing first, second and third place multiplies that count by $3!$.

**Follow-up:** Try four quick ones.

**Answer:**

- The letters of BANANA have $6!/(3!\,2!)=60$ distinct arrangements.
- Ten identical balls go into three boxes in $\binom{12}{2}=66$ ways.
- A group of 5 from 6 men and 4 women with at least 2 women can be chosen in $120+60+6=186$ ways.
- Four letters in four envelopes with none correct can be placed in 9 ways out of 24.

### 7.2 Bayes' rule

**One-breath answer:** Bayes' rule updates a prior with evidence. A rare condition stays unlikely after one positive test unless the false positive rate is very small.

**Math:**

$$
P(D\mid +)=\frac{P(+\mid D)P(D)}{P(+\mid D)P(D)+P(+\mid\bar D)P(\bar D)}
$$

With prevalence 1%, sensitivity 95% and specificity 90%, the result is about $0.088$.

**Intuition:** In 1,000 people, about 10 are ill and 990 are not. The 99 false alarms outnumber the 9 or 10 true ones.

**Follow-up:** What happens after a second independent positive test?

**Answer:** The first result becomes the new prior. The odds multiply by $0.95/0.10=9.5$ again, and the probability rises to about $0.48$.

### 7.3 Expectation, variance and the central limit theorem

**One-breath answer:** Expectation is linear even for dependent variables. Variance adds only when the variables are uncorrelated. The mean of many independent samples with finite variance is approximately normal.

**Math:**

$$
\text{Var}(X+Y)=\text{Var}(X)+\text{Var}(Y)+2\,\text{Cov}(X,Y),\qquad \text{Var}(\bar X)=\frac{\sigma^2}{n}
$$

**Intuition:** Averaging cancels independent errors, so the error shrinks with $\sqrt n$.

**Follow-up:** How many rolls of a fair die do you need on average to see all six faces?

**Answer:** The expected number is $6\,(1+\tfrac12+\tfrac13+\tfrac14+\tfrac15+\tfrac16)=14.7$.

### 7.4 P-values, confidence intervals and maximum likelihood

**One-breath answer:** A p-value is the chance of data at least this extreme if the null hypothesis is true. It is not the chance that the null is true. Maximum likelihood picks the parameters that make the data most probable, and MAP adds a prior.

**Math:**

$$
\hat\theta_{MAP}=\arg\max_\theta\big[\log p(D\mid\theta)+\log p(\theta)\big]
$$

A Gaussian prior on the weights gives an L2 penalty, and a Laplace prior gives an L1 penalty.

**Intuition:** Regularization is a belief that small weights are more likely.

**Follow-up:** You test 20 metrics at the 5% level with no real effect. What do you expect?

**Answer:** I expect one false positive on average. If the tests are independent, the chance of at least one is $1-0.95^{20}\approx0.64$. I fix one primary metric or correct the threshold.

### 7.5 Resume research and fine-tuning questions

**One-breath answer:** I give the problem, my decision, the metric, one failure and what I would change, in under a minute.

**Intuition:** The interviewer wants to see that I made the decisions and understood the failure.

**Follow-up:** How would you fine-tune a small open model such as Qwen for one task?

**Answer:** I would build the evaluation set first and measure the base model with a good prompt. Then I would clean a few thousand examples, apply the model's own chat template, and train LoRA with loss on responses only. I would compare on held-out task accuracy and on a general benchmark to catch forgetting.

---

## 8. Rapid-fire drill

Cover the answers and aim for 10 seconds each.

1. **Why does logistic regression use log loss?** It is the negative log-likelihood of a Bernoulli model, and it is convex in the weights.
2. **What is the difference between L1 and L2?** L1 drives some weights to exactly zero, and L2 shrinks all weights smoothly.
3. **What does dropout do at test time?** It is switched off. Inverted dropout already rescaled the activations during training.
4. **Why do language models use layer norm and not batch norm?** Layer norm does not depend on other examples, so it works with variable lengths and a batch of one.
5. **What does AdamW change from Adam?** It applies weight decay directly to the weights, separately from the adaptive gradient step.
6. **What does warmup do?** It keeps early steps small while the optimizer statistics are still unreliable.
7. **How do you handle exploding gradients?** I clip the gradient norm, lower the learning rate, and check the data for bad values.
8. **What do you do with a loss that becomes NaN?** I find the first bad step, check its batch, and look for a log of zero, a division by zero or FP16 overflow.
9. **What is a good first test of a training loop?** The model should overfit one small batch. If it cannot, there is a bug.
10. **How does random forest differ from boosting?** A forest averages deep trees that are trained separately on random samples of rows and features, and boosting adds shallow trees that correct earlier errors.
11. **Why use a two-stage recommender?** Retrieval cuts millions of items to hundreds cheaply, and ranking spends compute on those few.
12. **How do you correct position bias?** I add position as a training feature and fix it at serving, or I weight clicks by inverse propensity.
13. **What does temperature do in sampling?** It divides the logits. Low values make the output more certain, and high values make it more varied.
14. **How does top-p differ from top-k?** Top-k keeps a fixed number of tokens. Top-p keeps the smallest set whose probability reaches $p$.
15. **When do you choose retrieval over fine-tuning?** I choose retrieval for facts that change or need citations, and fine-tuning for behavior and format.
16. **How do you reduce hallucination?** I ground the answer in retrieved text, allow the model to abstain, and check the claims against the source.
17. **What does grouped-query attention save?** It shrinks the KV cache and its bandwidth by sharing keys and values among query heads.
18. **Why is BF16 often easier than FP16 for training?** It has the exponent range of FP32, so loss scaling is usually not needed.
19. **What is a sample ratio mismatch?** The observed split differs from the planned one. For 50,500 against 49,500 users, chi-square is 10 and the p-value is about 0.002, so I stop and find the cause.
20. **What is Simpson's paradox?** A trend in every group reverses in the total because the group sizes differ.
21. **How do you tell under-training from too small a model?** I train longer or raise the learning rate first. If the training loss still stays high, I add capacity.
22. **What is the difference between data and model parallelism?** Data parallelism copies the model and splits the batch. Model parallelism splits the model itself.
23. **How do you know a canary is unhealthy?** I compare it with a control of equal size on errors, latency, score distribution and one early product metric.
24. **What is the chance that two of 23 people share a birthday?** It is about 0.507 with equally likely days.
25. **What is an embedding?** It is a learned vector for an item, trained so that items with a similar meaning or use sit close together.

## Mistakes that cost points

- A candidate gives a long lecture when the round rewards short answers.
- A candidate names a metric without saying what it means for the product.
- A candidate starts with a model fix before checking the data and the logging.
- A candidate lowers the batch size for every memory error and never looks for a leak.
- A candidate treats AUC as proof that the predicted probabilities are right.
