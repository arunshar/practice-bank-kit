# a172 answer bank: RLHF training: PPO, GRPO and GSPO

The source gives only a summary of this question. The formulas below are the standard forms of the methods, and the worked numbers are small examples computed for this bank.

## Sixty-second answer

All three methods sample answers from the current policy, score them, and raise the probability of answers that beat a baseline. They differ in two choices.

- **Where the baseline comes from:** PPO trains a value network, called the critic, that predicts the return at every token. GRPO and GSPO drop the critic. They sample a group of answers to the same prompt and use the group mean as the baseline.
- **Where the ratio lives:** PPO and GRPO compute and clip a new-to-old probability ratio for each token. GSPO computes and clips one length-normalized ratio for the whole answer.

I would choose PPO when I need credit at the token or step level and can afford a good critic. I would choose GRPO when rewards arrive at the end and sampling many answers per prompt is cheap. I would choose GSPO in the same setting when answers are long or the model is a mixture of experts, because token-level ratios are noisy there.

## Plan for the 30 minutes

| Minutes | What to do |
|---|---|
| 0 to 2 | Ask about the reward type, answer length, architecture and compute, then give the sixty-second answer. |
| 2 to 10 | Write the PPO objective and explain the ratio, clip, advantage, critic and KL penalty. |
| 10 to 16 | Write the GRPO advantage and work the four-answer example. |
| 16 to 22 | Write the GSPO ratio and compare its gradient with the GRPO gradient. |
| 22 to 27 | Compare the methods in practice and commit to a choice. |
| 27 to 30 | Name failure modes and what you would monitor. |

## Notation

- $x$ is a prompt, $y$ is an answer with $T = \lvert y \rvert$ tokens, and $y_t$ is token $t$.
- $\pi_\theta$ is the policy in training, $\pi_{\text{old}}$ is the frozen policy that produced the samples, and $\pi_{\text{ref}}$ is the supervised starting model.
- $s_t = (x, y_{<t})$ is the state at token $t$, and $G$ is the number of answers per prompt.

The old policy and the reference policy are different models. The old policy is refreshed at every round of sampling, while the reference policy usually stays fixed.

---

## Concept 1: The RLHF pipeline

**One-breath answer:** RLHF has three stages. We fine-tune a model on demonstrations, train a reward model on human comparisons, and then optimize the policy against that reward while a KL penalty keeps it close to the starting model.

**Math:**

$$
\max_\theta \; \mathbb{E}_{x \sim \mathcal{D},\, y \sim \pi_\theta(\cdot \mid x)}\big[ r(x, y) \big] - \beta \, \mathbb{E}_{x}\big[ \mathrm{KL}\big(\pi_\theta(\cdot \mid x) \,\Vert\, \pi_{\text{ref}}(\cdot \mid x)\big) \big]
$$

**Intuition:** People compare two answers more reliably than they write perfect ones. The reward model turns those comparisons into a score that can grade unlimited new samples. The KL term is needed because the score is only trustworthy near the data it was trained on.

**Next follow-up:** Is training with a programmatic verifier still RLHF?

**Answer:** Strictly it is not, because no human preference is involved. It is usually called reinforcement learning with verifiable rewards. The same three optimizers apply, and only the source of $r$ changes.

## Concept 2: The reward model

**One-breath answer:** The reward model is a language model with a scalar head, trained so that the preferred answer in each pair gets the higher score.

**Math:** The Bradley-Terry model gives the preference probability, and training minimizes its negative log-likelihood. Here $y^+$ is the preferred answer.

$$
P(y^+ \succ y^- \mid x) = \sigma\big(r_\phi(x, y^+) - r_\phi(x, y^-)\big)
$$

$$
L_{\text{RM}}(\phi) = -\log \sigma\big(r_\phi(x, y^+) - r_\phi(x, y^-)\big)
$$

**Intuition:** Only score differences matter. A margin of 1 gives a loss of 0.313. Adding a constant to every score for the same prompt changes nothing, so the raw level of a score has no meaning by itself.

**Next follow-up:** How does that free offset interact with PPO and GRPO?

**Answer:** GRPO subtracts the mean for each prompt, so a per-prompt offset cancels exactly. In PPO the critic has to learn the offset, and teams often normalize rewards to make that easier.

## Concept 3: Policy gradient, baseline and advantage

**One-breath answer:** The policy gradient raises the log-probability of each action in proportion to its advantage, which is how much better the outcome was than expected from that state.

**Math:**

$$
\nabla_\theta J = \mathbb{E}\Big[ \sum_{t=1}^{T} A_t \, \nabla_\theta \log \pi_\theta(y_t \mid s_t) \Big], \qquad A_t = Q(s_t, y_t) - V(s_t)
$$

A baseline $b(s)$ that does not depend on the action leaves the expected gradient unchanged:

$$
\mathbb{E}_{a \sim \pi_\theta}\big[ b(s) \nabla_\theta \log \pi_\theta(a \mid s) \big] = b(s) \, \nabla_\theta \sum_a \pi_\theta(a \mid s) = 0
$$

**Intuition:** Suppose every answer to an easy prompt scores 0.9. Without a baseline, all of them are pushed up. With a baseline of 0.9, none of them is, and the noise disappears.

**Next follow-up:** Is the group mean in GRPO a valid baseline, given that it includes the answer itself?

**Answer:** It works up to a constant factor. If $\bar r_{-i}$ is the mean of the other answers, then

$$
r_i - \bar r = \frac{G-1}{G}\big(r_i - \bar r_{-i}\big)
$$

The leave-one-out mean is independent of answer $i$, so subtracting it is unbiased. Including the answer only shrinks the gradient by $(G-1)/G$. Dividing by the group standard deviation is a different matter, and it does change the objective.

## Concept 4: The PPO objective

**One-breath answer:** PPO reuses samples from an old policy by weighting each token with a probability ratio, and it clips that ratio so that one batch gives no reward for moving the policy too far.

**Math:** The ratio is

$$
\rho_t(\theta) = \frac{\pi_\theta(y_t \mid s_t)}{\pi_{\text{old}}(y_t \mid s_t)}
$$

The clipped objective, which we maximize, is

$$
J^{\text{clip}}(\theta) = \mathbb{E}_t\Big[ \min\big( \rho_t A_t,\; \mathrm{clip}(\rho_t, 1-\epsilon, 1+\epsilon)\, A_t \big) \Big]
$$

The complete loss adds the critic and an optional entropy bonus $H$, where $R_t$ is the return target:

$$
L = -J^{\text{clip}} + c_v \, \mathbb{E}_t\big[ (V_\psi(s_t) - R_t)^2 \big] - c_e \, \mathbb{E}_t\big[ H(\pi_\theta(\cdot \mid s_t)) \big]
$$

**Worked cases with $\epsilon = 0.2$:**

| Advantage | Ratio | Objective value | Does the gradient flow? |
|---|---|---|---|
| +1 | 1.5 | 1.2 | No. The good token was already raised enough. |
| +1 | 0.5 | 0.5 | Yes. The good token went down, so PPO can repair it. |
| -1 | 0.5 | -0.8 | No. The bad token was already lowered enough. |
| -1 | 1.5 | -1.5 | Yes. The bad token went up, so PPO can repair it. |

**Intuition:** The minimum is a pessimistic estimate. It ignores extra gains outside the clip range, and it still counts every loss. That is why the clip stops progress in the good direction only.

**Next follow-up:** Does clipping guarantee that the policy stays close to the old one?

**Answer:** It does not. Clipping zeroes the gradient of a token after its ratio has passed the limit in the favorable direction, but other tokens share the same weights and can move it further. Teams therefore also track the approximate KL to the old policy, stop the epoch early when it grows, limit the number of epochs and clip gradient norms.

## Concept 5: The critic and generalized advantage estimation

**One-breath answer:** The critic predicts the expected return at each token, and GAE mixes short and long horizon estimates so that $\lambda$ controls the balance between bias and variance.

**Math:**

$$
\delta_t = r_t + \gamma V(s_{t+1}) - V(s_t), \qquad A_t = \sum_{l \ge 0} (\gamma\lambda)^l \, \delta_{t+l}
$$

At $\lambda = 0$ the estimate is $\delta_t$, which has low variance and depends fully on the critic. At $\lambda = 1$ it is the observed return minus $V(s_t)$, which has high variance and no bias from the critic.

**Worked example:** An answer has three tokens, a final reward of 1, values of 0.2, 0.5 and 0.8, $\gamma = 1$ and $\lambda = 0.95$. The value after the last token is 0. The deltas are 0.3, 0.3 and 0.2. The advantages are 0.7655, 0.49 and 0.2.

**Intuition:** The reward arrives once, at the end. The critic spreads the credit over the tokens, and it favors the tokens that came before an improvement in the predicted outcome.

**Next follow-up:** Why is the critic hard to train for language models?

**Answer:** It is often as large as the policy, and it must predict a sparse final reward from a partial answer. Early in training it is wrong, and its errors go straight into the advantages. Common fixes are to initialize it from the reward model and to warm it up before the policy starts to move.

## Concept 6: The KL penalty

**One-breath answer:** The KL penalty holds the policy near the reference model, which protects fluency and limits how far the policy can exploit errors in the reward.

**Math:** Classic RLHF with PPO places the penalty inside the reward of each token:

$$
r_t = \mathbb{1}[t = T]\; r_\phi(x, y) - \beta \log \frac{\pi_\theta(y_t \mid s_t)}{\pi_{\text{ref}}(y_t \mid s_t)}
$$

In practice the log-ratio is computed at sampling time and treated as a constant. The original GRPO form places the penalty in the loss instead, with a per-token estimate:

$$
\widehat{\mathrm{KL}}_t = u_t - \log u_t - 1, \qquad u_t = \frac{\pi_{\text{ref}}(y_t \mid s_t)}{\pi_\theta(y_t \mid s_t)}
$$

This estimate is never negative. For samples from $\pi_\theta$ its mean is the exact KL, because $\mathbb{E}[u_t] = 1$.

**Intuition:** The direction is $\mathrm{KL}(\pi_\theta \Vert \pi_{\text{ref}})$. It charges the policy for text that the reference finds unlikely. It charges little for ignoring some of the things that the reference would say, so diversity can shrink.

**Next follow-up:** Does the location of the penalty matter?

**Answer:** It does. Inside the reward, the penalty passes through the critic and GAE, so an early token is also charged for later drift. Inside the loss, it acts on each token directly, and it does not disturb the group normalization of the task reward. Some training runs with verifiable rewards set $\beta = 0$, because a correct verifier is harder to exploit.

## Concept 7: GRPO

**One-breath answer:** GRPO is PPO without a critic. It samples $G$ answers for each prompt and uses each answer's reward, standardized within that group, as the advantage of all its tokens.

**Math:** With group mean $\mu$, group standard deviation $\sigma$ and a small constant $\eta$,

$$
A_i = \frac{r_i - \mu}{\sigma + \eta}
$$

$$
J^{\text{GRPO}} = \mathbb{E}\Bigg[ \frac{1}{G} \sum_{i=1}^{G} \frac{1}{\lvert y_i \rvert} \sum_{t=1}^{\lvert y_i \rvert} \Big( \min\big( \rho_{i,t} A_i,\; \mathrm{clip}(\rho_{i,t}, 1-\epsilon, 1+\epsilon) A_i \big) - \beta \, \widehat{\mathrm{KL}}_{i,t} \Big) \Bigg]
$$

**Worked example:** Rewards of 1, 0, 0, 1 have mean 0.5 and standard deviation 0.5, so the advantages are 1, -1, -1, 1. Rewards of 1, 0, 0, 0 give 1.732, -0.577, -0.577, -0.577.

**Intuition:** The other answers to the same prompt show how hard the prompt is. We pay with extra sampling, and we save the memory and the training trouble of a critic.

**Next follow-up:** What happens when all rewards in the group are equal?

**Answer:** Every advantage is zero, so the prompt gives no task gradient. This happens when a prompt is far too easy or impossible. If each answer passes independently with probability $p$, a binary reward gives a useful group with probability $1 - p^G - (1-p)^G$. The fixes are a larger group, prompts of medium difficulty, or a reward with partial credit.

## Concept 8: Process rewards in GRPO

**One-breath answer:** With step-level rewards, GRPO standardizes the step rewards across the group, and each token gets the sum of the standardized rewards from the steps that end at or after it.

**Math:** Let $\tilde r_{i,j}$ be the standardized reward of step $j$ in answer $i$, and let $e_j$ be the index of the last token of that step. Then

$$
A_{i,t} = \sum_{j \,:\, e_j \ge t} \tilde r_{i,j}
$$

**Worked example:** Three answers have two steps each, with rewards (1, 1), (1, 0) and (0, 0). I standardize each step position across the answers, which is a choice made for this example. Step 1 becomes 0.707, 0.707, -1.414. Step 2 becomes 1.414, -0.707, -0.707. Tokens in step 1 of the first answer get 2.121, and tokens in its step 2 get 1.414.

**Intuition:** This is a reward-to-go. A token can influence only the steps that are not finished yet, so it is not credited for earlier ones.

**Next follow-up:** What if the answers have different numbers of steps?

**Answer:** Standardizing by step position then compares unlike steps, and late positions have few members. One option is to pool all step rewards in the group for the mean and standard deviation. The rule must be stated, because longer answers also add up more terms.

## Concept 9: Known weaknesses of GRPO

**One-breath answer:** GRPO hides the size of rewards, favors some prompts through the standard deviation, treats long wrong answers gently, and gives every token of an answer the same credit.

**Math:** For any $a > 0$ and any $b$, ignoring $\eta$,

$$
A_i(a\,r + b) = A_i(r)
$$

For binary rewards with pass rate $p$ inside the group,

$$
A_{\text{pass}} = \sqrt{\frac{1-p}{p}}, \qquad A_{\text{fail}} = -\sqrt{\frac{p}{1-p}}
$$

**Intuition:**

- **Reward size:** Rewards 1, 0, 0, 0 and 10, 0, 0, 0 give the same advantages. Rewards 1, 0.9, 0.9, 0.9 also do, so a tiny difference can look large.
- **Prompt weighting:** Dividing by $\sigma$ gives extra weight to prompts whose rewards barely vary.
- **Length:** The factor $1/\lvert y_i \rvert$ makes the penalty per token smaller for a long wrong answer, which can encourage rambling failures.
- **Credit:** A correct answer with one bad step still rewards the bad step.

**Next follow-up:** How would you fix these?

**Answer:** One published change, often called Dr. GRPO, subtracts the mean only and divides by a constant instead of the answer length. Rewards of 1, 0, 0, 0 then give 0.75, -0.25, -0.25, -0.25. GSPO does not remove these weaknesses, because it keeps the same normalized advantage and its gradient still carries the length factor.

## Concept 10: GSPO

**One-breath answer:** GSPO keeps the group advantage from GRPO, but it replaces the token ratios with one length-normalized ratio for the answer, and it clips the whole answer or none of it.

**Math:** The sequence ratio is the geometric mean of the token ratios:

$$
s_i(\theta) = \left( \frac{\pi_\theta(y_i \mid x)}{\pi_{\text{old}}(y_i \mid x)} \right)^{1/\lvert y_i \rvert} = \exp\Bigg( \frac{1}{\lvert y_i \rvert} \sum_{t=1}^{\lvert y_i \rvert} \log \rho_{i,t} \Bigg)
$$

$$
J^{\text{GSPO}} = \mathbb{E}\Bigg[ \frac{1}{G} \sum_{i=1}^{G} \min\big( s_i A_i,\; \mathrm{clip}(s_i, 1-\epsilon, 1+\epsilon) A_i \big) \Bigg]
$$

**Intuition:** The reward judges the whole answer, so the correction and the clip should also act on the whole answer. One surprising token no longer gets its own large weight.

**Next follow-up:** Can GSPO still use token-level advantages, for example with several tool calls?

**Answer:** There is a token-level version. It uses the sequence ratio as a constant weight and lets the gradient flow through each token:

$$
s_{i,t} = \mathrm{sg}[s_i] \cdot \frac{\pi_\theta(y_{i,t} \mid x, y_{i,<t})}{\mathrm{sg}\big[\pi_\theta(y_{i,t} \mid x, y_{i,<t})\big]}
$$

Here $\mathrm{sg}$ stops the gradient. When all tokens share one advantage, it has the same value as GSPO for each token and the same total gradient when averaged over the answer.

## Concept 11: Token ratio against sequence ratio

**One-breath answer:** The two objectives have the same gradient when the new and old policies agree. They separate as the policy drifts, because GRPO weights each token by its own noisy ratio while GSPO gives all tokens of an answer one weight.

**Math:** Without clipping or the KL term, the gradient of answer $i$ is

$$
g_i^{\text{GRPO}} = \frac{A_i}{\lvert y_i \rvert} \sum_t \rho_{i,t} \, \nabla_\theta \log \pi_\theta(y_{i,t} \mid \cdot), \qquad
g_i^{\text{GSPO}} = \frac{A_i \, s_i}{\lvert y_i \rvert} \sum_t \nabla_\theta \log \pi_\theta(y_{i,t} \mid \cdot)
$$

At $\theta = \theta_{\text{old}}$ every $\rho_{i,t}$ and $s_i$ equals 1, so the gradients match. A finite-difference check on a toy policy with three tokens, run for this bank, agreed, and the gradients differed once the policy moved.

**Worked example:** Take an answer of 100 tokens where one token has a log-ratio of 1 and the rest have 0. GRPO sees a token ratio of 2.718. If the advantage is positive, the clip removes that token's gradient. If the advantage is negative, the clip does not act, and the token gets 2.718 times the normal weight. GSPO sees a sequence ratio of 1.010 for all 100 tokens.

**Why the scale changes:** Suppose 1,000 tokens have independent log-ratio noise with mean 0 and standard deviation 0.1. Their mean has standard deviation 0.0032, while their sum has 3.16. The GSPO ratio therefore stays very close to 1, and its clip range must be tuned much smaller than the common 0.2. An unchanged 0.2 would almost never clip.

**Next follow-up:** Why does this matter more for a mixture of experts?

**Answer:** A small weight update can send a token to different experts. Its probability can then jump, even though the policy as a whole barely changed. Token ratios spike, and GRPO training can become unstable. Averaging in log space damps those spikes. Another remedy for GRPO is to record the expert routing during sampling and replay it during training, which costs memory and communication.

## Concept 12: Is the GSPO ratio a true importance weight?

**One-breath answer:** It is not. The exact weight for an answer is the product of its token ratios, and GSPO takes the $1/\lvert y \rvert$ power of that product to control variance at the price of bias.

**Math:**

$$
w_i = \prod_{t} \rho_{i,t}, \qquad s_i = w_i^{1/\lvert y_i \rvert}
$$

$$
\mathbb{E}_{\pi_{\text{old}}}[ w \, f(y) ] = \mathbb{E}_{\pi_\theta}[ f(y) ], \quad \text{but in general} \quad \mathbb{E}_{\pi_{\text{old}}}[ s \, f(y) ] \ne \mathbb{E}_{\pi_\theta}[ f(y) ]
$$

**Intuition:** The full product is correct on average and useless in practice, because a few answers would carry nearly all the weight. The root pulls every weight toward 1.

**Next follow-up:** Is the token ratio in PPO and GRPO exact?

**Answer:** It is also an approximation. It corrects the choice of token $t$ in a given state, but the states themselves came from the old policy. The approximation is good only while the two policies are close, which is the reason for clipping and frequent resampling.

## Concept 13: Practical differences and the choice

**One-breath answer:** The choice depends on the reward structure, the cost of sampling, the memory for a critic, the answer length and the architecture.

| Question | PPO | GRPO | GSPO |
|---|---|---|---|
| Where does the baseline come from? | A learned critic | The group mean | The group mean |
| What unit do the ratio and clip use? | Token | Token | Whole answer |
| Does credit vary inside an answer? | Yes, through GAE | No with a final reward, yes with process rewards | No, except in the token-level version |
| Which large models are loaded? | Policy, critic, reference, reward model | Policy, reference, reward model | Policy, reference, reward model |
| How many answers per prompt? | One can be enough | Several are required | Several are required |
| What usually breaks first? | The critic | Uniform groups and token ratio spikes | Uniform groups and a badly set clip range |

A programmatic verifier removes the reward model in all three columns. Setting the KL weight to 0 removes the reference model.

**Decision rules:**

1. Choose PPO when intermediate states have value that a critic can learn, such as long tool-use tasks, or when each rollout is too expensive to repeat for a group.
2. Choose GRPO when the reward is one final score, answers are moderate in length, the model is dense, and you want a simple and widely supported baseline.
3. Choose GSPO when answers are long, the model is a mixture of experts, or GRPO runs show ratio spikes and collapse.
4. Fix the reward first when it is weak. No optimizer repairs a reward that measures the wrong thing.

**Math:** GRPO and GSPO with a group of size $G$ generate $G \cdot \bar T$ tokens per prompt, where $\bar T$ is the mean length. PPO can use a single answer of $\bar T$ tokens, but it adds a critic forward and backward pass over those tokens.

**Intuition:** PPO pays for the baseline in memory and critic training. The group methods pay for it in sampling.

**Next follow-up:** How would you prove that one is better on our task?

**Answer:** I would fix the model, prompts, reward and total generated tokens, tune the clip range and learning rate of each method, and run several seeds. I would compare held-out quality against compute, and I would report collapsed runs too. Comparing at equal update steps would be unfair, because the methods generate different numbers of tokens per step.

## Concept 14: Failure modes and monitoring

**One-breath answer:** The main failure is reward hacking, where the measured reward rises while real quality falls, so I track independent quality signals next to the optimizer health signals.

**Math:** The gold objective and the proxy differ by an error term, and optimization seeks out answers where that error is large:

$$
r_{\text{proxy}}(x, y) = r_{\text{gold}}(x, y) + e(x, y)
$$

**What to track:**

- **Quality:** Track held-out human or verifier scores, answer length, refusals, repetition and format errors.
- **Distance:** Track the KL to the reference and the approximate KL to the old policy.
- **Ratios:** Track the mean and maximum ratio and the fraction that is clipped. For GSPO, a clipped answer removes all of its tokens, so clipped token counts are not comparable with GRPO.
- **Groups:** Track the fraction of groups with equal rewards and the group standard deviation.
- **Critic:** For PPO, track the explained variance of the value function.

**Intuition:** A length bias in the reward model is a typical example. The policy learns that longer answers score higher, and the score climbs without any gain in usefulness.

**Next follow-up:** The reward rises while human ratings fall. What do you do?

**Answer:** I read the highest-reward samples first and look for a shared trick. Next I stop at the last checkpoint where both signals agreed. Then I raise the KL weight, add the exploits to the reward training data or combine several reward models, and remove direct biases such as length.

**Second follow-up:** The ratios are far from 1 on the first update after sampling. What does that suggest?

**Answer:** The policies are identical at that point, so the ratios should be 1. A gap points to an engineering mismatch. The inference engine and the trainer may use different numerical precision, sampling temperature, chat template, masking or weights. I would compute the old log-probabilities with the trainer and compare them token by token.

## Concept 15: DPO as the alternative

**One-breath answer:** DPO learns directly from preference pairs with a classification-style loss, so it needs no reward model, no sampling loop and no critic, but it learns only from the pairs it is given.

**Math:** Define $h(y) = \log \pi_\theta(y \mid x) - \log \pi_{\text{ref}}(y \mid x)$. Then

$$
L_{\text{DPO}} = -\log \sigma\big( \beta \, [ h(y^+) - h(y^-) ] \big)
$$

**Intuition:** The KL-regularized problem has a known optimum, $\pi^*(y \mid x) \propto \pi_{\text{ref}}(y \mid x) \exp(r(x,y)/\beta)$. Solving it for $r$ and inserting the result into the Bradley-Terry loss gives DPO.

**Next follow-up:** When would you choose DPO?

**Answer:** I would choose it when I have good preference pairs, limited compute and a goal such as tone or helpfulness. I would choose online reinforcement learning when a verifier can score new samples, because the policy can then discover answers that are not in the data.

---

## Rapid fire

1. **What does the PPO clip limit?** It limits the benefit that the objective gives for moving a token's probability ratio away from 1.
2. **Why does PPO take a minimum?** The minimum makes the objective a pessimistic bound, so harmful moves still produce a gradient.
3. **What is the difference between the old and reference policies?** The old policy generated the current batch, and the reference policy anchors the KL penalty.
4. **What does GRPO remove from PPO?** It removes the critic and GAE.
5. **What does GSPO change in GRPO?** It changes the ratio and the clip from token level to sequence level, and it keeps the group advantage.
6. **What does GRPO learn from a group of size 1?** It learns nothing from the task reward, because the advantage is zero.
7. **What are the advantages for rewards 1, 0, 0, 1?** They are 1, -1, -1, 1.
8. **Does doubling every reward change the GRPO update?** It does not, apart from the small constant in the denominator.
9. **Should you normalize across prompts?** You should not in GRPO, because the group baseline must reflect the difficulty of one prompt.
10. **What does GAE with $\lambda = 1$ equal?** It equals the observed return minus the value estimate.
11. **What is the GSPO ratio in words?** It is the geometric mean of the token ratios.
12. **Why is the GSPO clip range small?** Averaging log-ratios over many tokens keeps the sequence ratio very close to 1.
13. **When do GRPO and GSPO have equal gradients?** They match when the current policy equals the old policy and the other settings are the same.
14. **What happens to a clipped answer in GSPO?** The whole answer contributes no policy gradient while the minimum selects the clipped term. A ratio outside the range on the harmful side still gives a gradient.
15. **Which KL direction does RLHF use?** It uses the KL from the policy to the reference, with samples from the policy.
16. **Is DPO on-policy?** Standard DPO is offline, because it trains on a fixed set of pairs.
17. **Which method needs the most models in memory?** PPO with a learned reward needs four, which are the policy, critic, reference and reward model.
18. **Why must padding be masked?** Padding tokens would otherwise change the mean log-ratio, the KL and the length factor.
19. **What causes reward hacking?** The policy finds answers where the proxy reward is wrong in its favor.
20. **Which method would you try first for math with a verifier on a dense model?** I would try GRPO first, and I would switch to GSPO if long answers made the ratios unstable.

## Mistakes to avoid

- Do not say that GRPO has no baseline. The group mean is its baseline.
- Do not describe GSPO as a method that changes the advantage. It changes the ratio and the clip.
- Do not call the GSPO ratio an unbiased importance weight.
- Do not claim that clipping is a hard limit on policy change.
- Do not name one method as always best. State the conditions that decide the choice.
