# a175 answer bank: LLM post-training and distillation methods

## How to open (about 90 seconds)

"I separate these methods with two questions. The first question is what the training signal is: a demonstration, a preference, a reward or a teacher's probabilities. The second question is who wrote the sequences: the current model or someone else.

SFT copies demonstrations, so it is stable and it needs good answers. DPO learns from pairs, so it is cheap and it suits qualities that are easier to compare than to write. RL optimizes a reward on the model's own samples, so it can go beyond the demonstrations, but it costs more and it can exploit a bad reward. Distillation copies a teacher, and the on-policy form trains the student on the states that the student really reaches.

They fit together because each one can be written as pulling the model toward a target distribution. The target and the direction of the KL divergence change from method to method."

### Summary table

| Method | Signal | Who writes the sequences | Main strength | Main weakness | Best fit |
|---|---|---|---|---|---|
| SFT | A full response | Humans or another model | It is simple and stable. | It never sees its own mistakes. | Format, instruction following and a first stage |
| DPO | A better and a worse response | Usually a fixed dataset | It needs no reward model or sampling loop. | The pairs go stale as the policy moves. | Tone, helpfulness and safety preferences |
| RL | A scalar reward | The current model | It optimizes the outcome directly. | It is costly and open to reward hacking. | Tasks with a reliable checker |
| Self-generated SFT | A response that passed a filter | The model itself | The data stays close to the model's own style. | It cannot learn what it never samples. | Checkable tasks that the model sometimes solves |
| Outside-model SFT | A response from a stronger model | The outside model | It brings in new skills. | It brings errors, style gaps and permission limits. | Large skill gaps |
| Off-policy distillation | Teacher text or probabilities | The teacher or a fixed dataset | The data can be cached and reused. | The student meets unfamiliar prefixes at test time. | Early training and closed teachers |
| On-policy distillation | Teacher probabilities on student text | The student | It corrects the student's own errors. | The teacher must run during training. | Final compression stage with an open teacher |

## Concept 1: supervised fine-tuning (SFT)

**One-breath answer:** SFT maximizes the likelihood of good example responses. It is the simplest stable method, and its quality is limited by the demonstrations.

**Math:** The mask $m_t$ is 1 on response tokens and 0 on prompt tokens.

$$
\mathcal{L}_{\text{SFT}}(\theta) = -\,\mathbb{E}_{(x,y)\sim \mathcal{D}} \sum_t m_t \log \pi_\theta(y_t \mid x, y_{<t})
$$

With the usual loss on every response token, the expected loss equals a forward KL divergence plus a term that does not depend on $\theta$.

$$
\mathcal{L}_{\text{SFT}}(\theta) = \mathbb{E}_x\, \mathrm{KL}\big(p_{\mathcal{D}}(\cdot \mid x)\,\|\,\pi_\theta(\cdot \mid x)\big) + \text{const}
$$

**Intuition:** SFT is like learning chess by copying the moves of strong games. The learner sees good positions only. It gets no practice at recovering after its own bad move.

- **Strengths:** The loss is easy to monitor, training needs one model in memory, and a small clean dataset can change format and behavior strongly.
- **Weaknesses:** It treats every token as equally important, and it says nothing about which wrong answers are worse. It can also teach a model to state facts that it does not know, because the target answer asserts them.
- **Fit:** Use it first, when you can write or collect good answers.

**Next follow-up:** Why does SFT suffer from exposure bias?

**Answer:** Training conditions on correct prefixes, but generation conditions on the model's own prefixes. One early error moves the model to a prefix that is rare in the data, and later errors become more likely. In the worst case of behavior cloning, a per-step error rate $\epsilon$ gives a total cost that grows like $\epsilon T^2$ over $T$ steps. Interactive correction can bring this to about $\epsilon T$ when the expert can recover from an error at small cost.

## Concept 2: preference learning and DPO

**One-breath answer:** DPO trains directly on pairs of better and worse responses. It uses the closed-form solution of KL-regularized RL to remove the separate reward model and the sampling loop.

**Math:** Start from the regularized objective.

$$
\max_\pi \; \mathbb{E}_{y\sim\pi}[r(x,y)] - \beta\, \mathrm{KL}(\pi \,\|\, \pi_{\text{ref}})
$$

The best policy has a closed form.

$$
\pi^*(y\mid x) = \frac{\pi_{\text{ref}}(y\mid x)\, e^{r(x,y)/\beta}}{Z(x)}
\quad\Rightarrow\quad
r(x,y) = \beta \log\frac{\pi^*(y\mid x)}{\pi_{\text{ref}}(y\mid x)} + \beta \log Z(x)
$$

The Bradley-Terry model says that $P(y_w \succ y_l) = \sigma(r(x,y_w) - r(x,y_l))$. The difference cancels $Z(x)$, and this step makes the method practical.

$$
z = \beta\left[\log\frac{\pi_\theta(y_w\mid x)}{\pi_{\text{ref}}(y_w\mid x)} - \log\frac{\pi_\theta(y_l\mid x)}{\pi_{\text{ref}}(y_l\mid x)}\right],
\qquad
\mathcal{L}_{\text{DPO}} = -\,\mathbb{E}\,\log\sigma(z)
$$

For one pair, the gradient shows an automatic weight on hard pairs.

$$
\nabla_\theta \ell = -\,\beta\,\sigma(-z)\,\big[\nabla_\theta\log\pi_\theta(y_w\mid x) - \nabla_\theta\log\pi_\theta(y_l\mid x)\big]
$$

**Worked numbers:** Let $\beta = 0.1$. The log-probabilities of the better response are $-12$ under the policy and $-14$ under the reference. Those of the worse response are $-15$ and $-13$. Then $z = 0.1\,(2 - (-2)) = 0.4$. The loss is $0.513$ and the weight $\sigma(-z)$ is $0.401$.

**Intuition:** A person who cannot write a good poem can still say which of two poems is better. DPO turns that judgment into a push up on one response and a push down on the other.

- **Strengths:** Training looks like supervised learning. The reference log-probabilities can be computed once and cached.
- **Weaknesses:** The loss constrains only the gap between the two responses, so the probability of the better response can fall too. The method can pick up length bias from the labels. A fixed dataset also stops matching the policy as training moves it.
- **Fit:** Use it for subjective qualities, a limited budget and existing comparison data.

**Close relatives:**

- **IPO:** It replaces the logistic loss with a squared loss toward a fixed margin. This limits overfitting when the labels are nearly deterministic.
- **KTO:** It uses single responses marked good or bad, so it does not need pairs.
- **ORPO:** It adds an odds-ratio penalty to the SFT loss, so it uses one stage and no reference model.
- **SimPO:** It scores by average log-probability per token with a margin, and it uses no reference model.

**Next follow-up:** Why should the reference model be close to the source of the pairs?

**Answer:** The log-ratios are informative only on text that the reference finds plausible. If another model wrote the pairs, the loss can be reduced by separating styles that the policy would never produce. A common fix is a short SFT stage on the better responses before DPO. A stronger fix is online DPO, which samples new pairs from the current policy and labels them with a judge.

## Concept 3: reinforcement learning

**One-breath answer:** RL samples responses from the model, scores them and raises the probability of those that beat a baseline. It optimizes the outcome that we care about, but the reward must be trustworthy.

**Math:** The policy gradient with a baseline $b(x)$ is below.

$$
\nabla_\theta J = \mathbb{E}_{x,\;y\sim\pi_\theta}\big[(r(x,y) - b(x))\,\nabla_\theta\log\pi_\theta(y\mid x)\big]
$$

PPO limits each update with a clipped probability ratio $\rho_t = \pi_\theta(y_t\mid\cdot)/\pi_{\text{old}}(y_t\mid\cdot)$.

$$
\mathcal{L}_{\text{PPO}} = -\,\mathbb{E}_t\big[\min\big(\rho_t A_t,\; \mathrm{clip}(\rho_t, 1-\epsilon, 1+\epsilon)\,A_t\big)\big]
$$

GRPO removes the learned value model. It samples a group of $G$ responses for one prompt and uses the group statistics.

$$
A_i = \frac{r_i - \mathrm{mean}(r_1,\dots,r_G)}{\mathrm{std}(r_1,\dots,r_G) + \varepsilon}
$$

**Worked numbers:** These values use the population standard deviation and ignore $\varepsilon$. Rewards $[1,0,0,1]$ give advantages $[1,-1,-1,1]$. Rewards $[1,1,1,0]$ give $[0.577, 0.577, 0.577, -1.732]$. Rewards $[1,1,1,1]$ give all zeros, so an easy prompt teaches nothing.

**Intuition:** RL is like practice with a scoreboard. The learner tries its own moves and learns from the score, so it can find moves that no teacher showed.

- **Strengths:** It works with rewards that are not differentiable, such as a passed unit test. It learns from failures as well as successes, and it can exceed the demonstrations.
- **Weaknesses:** The gradient has high variance, sampling dominates the cost, and a long response may share one final reward across all its tokens. The policy can exploit errors in a learned reward.
- **Fit:** Use it when a checker is reliable and the model already succeeds sometimes. A success rate of zero gives no signal.

**Memory comparison:** PPO with a learned reward uses up to four models: the policy, the value model, the reward model and the reference. GRPO with a rule-based checker needs the policy and, if a KL penalty is used, the reference. DPO needs the policy and cached reference values.

## Concept 4: self-generated data against data from a stronger model

**One-breath answer:** Self-generated data is close to the model's own distribution, so it is easy to absorb, but it needs a filter and cannot add unknown skills. A stronger outside model adds skills, but it also adds its errors, a style mismatch and permission questions.

**Math:** Unfiltered self-training has no expected first-order signal, because the score function has zero mean at the current parameters.

$$
\mathbb{E}_{y\sim\pi_\theta}\big[\nabla_\theta \log\pi_\theta(y\mid x)\big] = \nabla_\theta \sum_y \pi_\theta(y\mid x) = 0
$$

The filter creates the learning signal. Let $r(x,y)\in\{0,1\}$ mark a correct response. The first SFT step on fresh correct samples follows this gradient.

$$
\frac{\mathbb{E}_{y\sim\pi_\theta}\big[r(x,y)\,\nabla_\theta\log\pi_\theta(y\mid x)\big]}{\mathbb{E}_{y\sim\pi_\theta}[r(x,y)]} = \nabla_\theta \log P_\theta(\text{correct}\mid x)
$$

This is the policy gradient for a 0/1 reward, divided by the success rate. Filtered self-training is therefore a simple form of RL. The link is exact only for fresh samples. After many steps on one saved batch, the data is off-policy.

**Worked numbers:** A model that solves a prompt 20% of the time solves it at least once in 8 independent samples with probability $1 - 0.8^8 = 0.832$. A model with a 0% rate gets no usable sample at any budget.

**Intuition:** Self-generated data is like reviewing your own best homework. Outside data is like reading the answer key of a stronger student, whose steps may skip something that you need.

- **Strengths of self-generated data:** It is cheap, private and close to the model's own distribution, so it tends to disturb other skills less.
- **Weaknesses of self-generated data:** Errors can pass the filter and reinforce themselves. Repeated rounds can shrink diversity, because rare outputs disappear first.
- **Strengths of outside data:** It can teach skills that the model never shows, and it gives high quality from the first day.
- **Weaknesses of outside data:** The student may copy the style of an answer without the ability behind it. The outside model's terms may forbid training on its outputs, so check them first.

**Next follow-up:** How do you prevent collapse over many self-training rounds?

**Answer:** Keep real or verified data in every round, and add the synthetic data to it. Limit the number of accepted samples per prompt, remove near-duplicates and track diversity. Restart each round from the base checkpoint when drift builds up. Hold out a human-written test set that never enters the loop.

**Second follow-up:** Can the two sources be combined?

**Answer:** Yes. Use the outside model on the prompts where the student's success rate is near zero, and use filtered self-samples elsewhere. The outside model can also give a hint or rewrite the student's attempt, which keeps the result closer to the student's distribution.

## Concept 5: distillation basics

**One-breath answer:** Distillation trains a student to match a teacher's output distribution. The full distribution carries more information per token than one sampled word.

**Math:** With temperature $\tau$, the classic loss is below. The factor $\tau^2$ keeps the gradient size comparable when $\tau$ changes.

$$
\mathcal{L}_{\text{KD}} = \tau^2\, \mathrm{KL}\big(\mathrm{softmax}(z_T/\tau)\,\|\,\mathrm{softmax}(z_S/\tau)\big)
$$

**Worked numbers:** Teacher logits $[4,2,0]$ give probabilities $[0.867, 0.117, 0.016]$ at $\tau=1$ and $[0.665, 0.245, 0.090]$ at $\tau=2$. The higher temperature shows the student more about the second and third choices.

**Intuition:** A one-hot label says "the word is *sofa*". A teacher also says that *couch* was nearly as good and *banana* was wrong.

**Two levels:** Token-level distillation matches probabilities, so it needs open teacher outputs and normally a shared vocabulary. Sequence-level distillation samples text from the teacher and runs SFT on it, so it works with a closed teacher.

**Next follow-up:** How is SFT on teacher text related to token-level distillation?

**Answer:** On prefixes from the teacher, both have the same expected gradient at $\tau = 1$. SFT uses one sampled token as a noisy estimate of the teacher's distribution, and token-level distillation uses the exact distribution. The second has lower variance, so it needs fewer sequences.

## Concept 6: on-policy against off-policy distillation

**One-breath answer:** Off-policy distillation trains on the teacher's prefixes, and on-policy distillation trains on the student's own prefixes with the teacher's correction at every token. The on-policy form fixes the train-test mismatch, but the teacher must run in the loop.

**Math:** Let $D$ be a token-level divergence, such as forward KL, reverse KL or Jensen-Shannon.

$$
\mathcal{L}_{\text{off}} = \mathbb{E}_{y\sim\pi_T}\sum_t D\big(\pi_T(\cdot\mid x,y_{<t}),\,\pi_\theta(\cdot\mid x,y_{<t})\big)
$$

$$
\mathcal{L}_{\text{on}} = \mathbb{E}_{y\sim\pi_\theta}\sum_t D\big(\pi_T(\cdot\mid x,y_{<t}),\,\pi_\theta(\cdot\mid x,y_{<t})\big)
$$

Generalized knowledge distillation (GKD) mixes the two sources with a fraction $\lambda$ of student samples. It does not backpropagate through the sampling step, which keeps training simple and stable.

**Intuition:** Off-policy distillation is like watching a driving instructor. On-policy distillation is like driving while the instructor corrects you. Only the second one teaches you to recover from your own drift.

| Point | Off-policy | On-policy |
|---|---|---|
| Sequences | They come from the teacher or a fixed dataset. | The current student writes them. |
| Teacher cost | It is paid once and cached. | The teacher scores new text in every round. |
| Teacher access | Text alone is enough for the sequence-level form. | Token probabilities are normally needed. |
| Prefix mismatch | It remains. | It is mostly removed. |
| Early training | It works well with a weak student. | A weak student writes poor text, and the teacher's advice there may be poor too. |

**Practical choice:** Warm up off-policy, then move $\lambda$ toward 1. This order gives the student reasonable samples before the on-policy stage begins.

**Next follow-up:** What can you do when the teacher returns only text?

**Answer:** Sequence-level distillation still works. For an on-policy signal, the student can write several answers, and the teacher can rank or grade them. The method then becomes preference learning or RL with the teacher as the judge.

## Concept 7: forward KL against reverse KL

**One-breath answer:** Forward KL makes the student cover everything that the teacher does. Reverse KL makes the student avoid anything that the teacher would not do.

**Math:**

$$
\mathrm{KL}(\pi_T\|\pi_\theta) = \sum_y \pi_T(y)\log\frac{\pi_T(y)}{\pi_\theta(y)},
\qquad
\mathrm{KL}(\pi_\theta\|\pi_T) = \sum_y \pi_\theta(y)\log\frac{\pi_\theta(y)}{\pi_T(y)}
$$

**Worked numbers:** The teacher is $[0.49, 0.02, 0.49]$. The broad student is $[1/3,1/3,1/3]$ and the narrow student is $[0.96, 0.02, 0.02]$.

| Student | Forward KL (nats) | Reverse KL (nats) |
|---|---|---|
| Broad | 0.321 | 0.681 |
| Narrow | 1.238 | 0.582 |

Forward KL prefers the broad student, and reverse KL prefers the narrow one.

**Intuition:** A small student cannot match everything. Forward KL spreads it thin and puts mass on the bad middle option. Reverse KL lets it do one good thing well and drop the other.

**Next follow-up:** Are on-policy and reverse KL the same idea?

**Answer:** They are separate choices. The policy decides which prefixes appear, and the divergence decides how the student is penalized at each prefix. They meet at the sequence level, because $\mathrm{KL}(\pi_\theta\|\pi_T)$ is an expectation over student samples, and by the chain rule it equals the sum of token-level reverse KL terms on student prefixes.

## Concept 8: how the methods relate

**One-breath answer:** Each method pulls the model toward a target distribution. SFT uses forward KL to the data, KL-regularized RL uses reverse KL to a reward-tilted reference, and distillation uses either direction toward a teacher.

**Math:** Take $\pi^* \propto \pi_{\text{ref}}\,e^{r/\beta}$ from Concept 2. The RL objective can then be rewritten exactly.

$$
\mathbb{E}_{\pi}[r] - \beta\,\mathrm{KL}(\pi\|\pi_{\text{ref}}) = -\beta\,\mathrm{KL}(\pi\|\pi^*) + \beta\log Z(x)
$$

Sequence-level reverse-KL distillation is also an RL problem. Its reward is the teacher's log-probability plus an entropy bonus.

$$
-\mathrm{KL}(\pi_\theta\|\pi_T) = \mathbb{E}_{y\sim\pi_\theta}[\log\pi_T(y\mid x)] + \mathcal{H}(\pi_\theta(\cdot\mid x))
$$

| Method | Target distribution | Direction or loss |
|---|---|---|
| SFT | The demonstration data | Forward KL |
| Sequence-level distillation | The teacher | Forward KL |
| On-policy reverse-KL distillation | The teacher | Reverse KL |
| RL with a KL penalty | The reference tilted by $e^{r/\beta}$ | Reverse KL |
| DPO | The same tilted reference, with $r$ implied by the pairs | Logistic loss on pairs |
| Filtered self-SFT | The model conditioned on success | Forward KL |

**Worked numbers:** Two answers have reference probability 0.5 each and rewards 1 and 0. With $\beta = 0.5$, the best policy is $[0.881, 0.119]$. A smaller $\beta$ moves it further toward the better answer.

**Intuition:** Every method moves the model toward a destination. The methods differ in who sets the destination and in whose text is used to measure the distance.

**Next follow-up:** Compare the information in RL and in on-policy distillation.

**Answer:** Both train on the student's own samples. A pass or fail reward carries at most one bit per response. A teacher gives a full distribution at every token, so credit assignment is far easier and training usually needs fewer samples. The trade-off is the ceiling: distillation aims at the teacher, while RL aims at the reward and can pass the teacher.

## Concept 9: choosing and ordering the methods

**One-breath answer:** Start with the cheapest signal that covers the gap, then move to on-policy methods for the last part. A common order is SFT, then DPO or RL, then distillation to a smaller model.

**Decision steps:**

1. Measure the failure on a held-out set. Prompting or retrieval may already fix a missing fact.
2. Use SFT when the model lacks the format or the basic behavior.
3. Use DPO when people can compare answers but no automatic checker exists.
4. Use RL when a checker is reliable and the success rate is above zero.
5. Use a stronger outside model when the success rate is near zero and its terms allow training.
6. Use distillation when the behavior is good but the model is too large or too slow.

**Worked plan:** The case has 10,000 expert answers, a reliable checker and a modest budget.

1. Hold out a test set and remove near-duplicates between the splits.
2. Run SFT on the expert answers, and stop on held-out task success.
3. Sample 8 answers per training prompt and score them with the checker.
4. Run SFT on the correct samples with a cap per prompt. This is the low-cost baseline for RL.
5. Run GRPO on prompts of middle difficulty only if step 4 leaves a clear gap.
6. Compare all stages on task success, general ability, safety, response length and cost, with confidence intervals.

**Intuition:** The order moves from strong and safe guidance to weak and flexible guidance. Each stage makes the next one easier.

**Next follow-up:** Why not start with RL?

**Answer:** RL learns from the model's own successes. An untuned model may almost never succeed, or it may succeed in a format that the checker cannot read. SFT raises the success rate first, so more samples carry signal.

## Concept 10: failure modes and evaluation

**One-breath answer:** Each method fails in its own way, so I track the training signal, an independent quality measure and the drift from the reference together.

**Math:** If the KL penalty is in use, monitor the drift per prompt with a sample estimate from $N$ responses.

$$
\widehat{\mathrm{KL}} = \frac{1}{N}\sum_{i=1}^{N} \log\frac{\pi_\theta(y_i\mid x)}{\pi_{\text{ref}}(y_i\mid x)}, \qquad y_i\sim\pi_\theta
$$

| Symptom | Likely cause | First fix |
|---|---|---|
| Reward rises and human ratings fall | The policy exploits the reward. | Audit the top-scoring samples, repair the reward and raise $\beta$ or stop earlier. |
| Answers grow longer with no quality gain | The labels or judge prefer length. | Balance pairs by length and report length with every score. |
| DPO margin grows and samples get worse | Both responses lose probability. | Lower the learning rate, add an SFT term and use fresher pairs. |
| Training loss is low and generation is poor | The student meets unfamiliar prefixes. | Add an on-policy stage. |
| Outputs become repetitive | Diversity has collapsed. | Raise the KL or entropy term and restore real data. |

**Intuition:** A proxy score is safe only near the place where it was checked. The KL term keeps the policy near that place.

**Next follow-up:** How do you run a fair comparison between DPO and RL?

**Answer:** Start both from the same SFT checkpoint and give both the same prompts and preference source. Match the total compute, including sampling and labeling, and tune both with the same number of trials. Report several seeds and a test set that neither method used for selection.

## Rapid-fire questions

1. **Which tokens count in the SFT loss?** Normally only the response tokens count, and the prompt tokens are masked.
2. **Which direction of KL does SFT minimize?** It minimizes forward KL from the data to the model.
3. **What does $\beta$ do in DPO?** It is the strength of the KL penalty in the underlying objective. A larger $\beta$ corresponds to an optimal policy closer to the reference.
4. **Does DPO train a reward model?** It trains no separate one. The policy's log-ratio to the reference acts as an implicit reward.
5. **Why does $Z(x)$ disappear in DPO?** Both responses share the prompt, so the term cancels in the reward difference.
6. **Is standard DPO on-policy?** No. It trains on a fixed set of pairs, although an online version can sample new ones.
7. **What does GRPO remove from PPO?** It removes the learned value model and uses the group mean as the baseline.
8. **What does GRPO learn when all rewards in a group are equal?** It learns nothing from the reward, because every advantage is zero.
9. **Why subtract a baseline?** A baseline that depends only on the prompt lowers variance and leaves the expected gradient unchanged.
10. **What does unfiltered self-training teach in expectation?** Its first gradient step is zero in expectation, so the filter supplies the signal.
11. **What is best-of-$n$ sampling?** It draws $n$ responses and returns the one with the best score. It needs no training and costs $n$ generations.
12. **How far can best-of-$n$ move from the base policy?** Its KL divergence is at most $\log n - (n-1)/n$. The bound is 0.636 nats for $n=4$ and 1.835 nats for $n=16$.
13. **Why multiply the distillation loss by $\tau^2$?** The soft-target gradients shrink by about $1/\tau^2$, so the factor restores their size.
14. **Which distillation works with a text-only teacher?** Sequence-level distillation works, and the teacher can also act as a judge.
15. **What blocks token-level distillation between two model families?** Different tokenizers block it, because the probabilities are over different vocabularies.
16. **Which KL direction seeks a single mode?** Reverse KL does, because it punishes student mass where the teacher has almost none.
17. **Can a student beat its teacher?** Yes, on some tasks. Filtering teacher outputs, adding real data or running RL afterward can each supply signal beyond the teacher.
18. **What is reward hacking?** The policy raises the measured reward without improving the real goal.
19. **Why run SFT before RL?** It raises the success rate, so more samples carry a useful reward.
20. **What is the main cost of on-policy distillation?** The student must generate and the teacher must score new text during training.

## What a strong answer shows

- It separates the training signal from the source of the sequences.
- It gives a weakness and a fit for each method without being asked.
- It states the KL view and one exact link, such as filtered self-training as RL with a 0/1 reward.
- It names teacher access, permission and compute before it recommends a method.
- It ends with a plan and a way to measure success.
