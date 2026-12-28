# n020: Solution

**Clarifying questions:**

- Is the target the standard GRPO loss, with a per-group baseline, a clipped ratio and a penalty toward a reference policy?
- How are the completions laid out in the batch? Do the completions of one prompt stand together?
- How many epochs reuse one batch, and which policy produced the stored log probabilities?
- Is the first end token trained? Is padding masked?
- May I add small checks and a tiny test task, or should I only read the code?

**Brute force:** Treat the loss as a black box. Write the formula a second time, nudge each logit up and down, and compare the numeric slope with the script's update. There are $PV^2$ logits for $P$ prompts and $V$ tokens. Each loss call costs $O(BTV)$ for $B$ completions of length $T$, so one epoch costs $O(PV^2\cdot BTV)$. This is far too slow for training. It is a very good test on a tiny table, and `test_solution.py` uses it.

**Optimal approach:** Follow the data through the script and check one known fact at each stage. Each fact has an answer that you know before you run the code.

| Stage | Fact to check | Result in the broken script |
|---|---|---|
| Mask | `[3, 0, 0, 0]` gives `[1, 1, 0, 0]` | It passes. |
| Advantages | Each prompt's block of advantages has mean 0 | It fails. |
| Clipping | Ratio 1.5 with advantage 1 has gradient 0 | It fails. |
| Reuse | Ratios are 1 in epoch 1 and are not all 1 in epoch 2 | It fails. |
| Penalty | It is 0 at the reference and positive elsewhere | It passes. |

**Bug 1, the wrong groups:** The batch stores all completions of prompt 0, then all of prompt 1. The broken code builds a group with `range(g, len(rewards), num_groups)`, so each group mixes prompts. In PyTorch the same mistake is `rewards.view(G, -1)` where the layout needs `rewards.view(-1, G)`. An easy prompt then gets positive advantages for average answers.

```python
for start in range(0, len(rewards), group_size):
    group = rewards[start : start + group_size]
```

**Bug 2, the larger term:** The objective is maximized, so it needs the smaller of the two terms. The broken test `unclipped >= clipped` keeps the larger one. Many PPO scripts minimize the loss, negate both terms and correctly take a maximum, which makes this error easy to write. The fix is one character:

```python
if unclipped <= clipped:
```

**Bug 3, the moving denominator:** The broken loop recomputes the old log probabilities from the current policy in every epoch. Every ratio is then 1, so clipping never acts and later epochs treat stale samples as fresh ones. The fix uses the values stored at sampling time:

```python
args = (new_log_probs, batch.old_log_probs, ref_log_probs, advantages, ...)
```

**Key insight:** One bug hides another, and the reward curve hides two of them. With bug 3 in place every ratio is 1, so the two terms tie and bug 2 has no effect on training. I ran the demo task with each bug alone, over 10 seeds and 60 steps. The number is the mean reward of the last 10 steps, and the maximum is 2.0.

| Script | 4 epochs | 16 epochs |
|---|---|---|
| Repaired | 1.814 | 1.846 |
| Bug 1 only | 1.257 | 1.312 |
| Bug 2 only | 1.805 | 1.871 |
| Bug 3 only | 1.807 | 1.882 |
| All three | 1.268 | 1.405 |

Only bug 1 hurts this small task. Bugs 2 and 3 even score slightly higher at 16 epochs, because this task is easy and large steps are safe on it. The numeric gradient test catches all three. Do not declare the script repaired because the curve goes up.

**Why it is optimal:** Consider one epoch on a stored batch. Every active token contributes to the loss, so all of them must be read. A softmax value depends on all $V$ logits of its context, so each distinct context that the batch visits needs all its $V$ logits. With $C$ visited contexts, this gives a lower bound of $\Omega(BT+CV)$ per epoch. The script recomputes the softmax for each token, and it builds and applies a dense gradient table, so one epoch costs $O(BTV+PV^2)$. Computing each context's softmax once, and summing the token gradients per context in a sparse table, would reach the bound. I kept the simple version because the task is to repair a script.

**Complexity:** One training step costs $O(E\,(BTV+PV^2))$ time for $E$ epochs. The $PV^2$ part comes from the dense gradient table. Memory is $O(BT+PV^2)$. In a real model the forward and backward passes of the network dominate.

**Variants:**

1. **No scaling and no length averaging:** This is the idea behind Dr. GRPO. With `normalize_std=False`, a prompt whose rewards barely differ gives a small update. With a constant `token_divisor`, a token in a long completion weighs as much as a token in a short one. Standard GRPO divides by the completion's own length, so a long wrong answer gets a smaller penalty per token than a short wrong answer. The code has both switches.
2. **Staleness report:** `off_policy_report` computes the three numbers. It scales the completion weights by the largest one before `exp`, so very small weights do not turn into 0/0.
3. **More bugs to plant:** Each change below goes into `solution.py`. I ran the tests against each one, and at least one test failed every time.

| Planted change | Expected symptom |
|---|---|
| Subtract the mean of the whole batch | An easy prompt has only positive advantages. |
| Update `finished` before appending to the mask | The end token gets no gradient. |
| Divide the row by `len(mask)` | Short completions get weak updates. |
| Flip the sign of the penalty | The policy runs away from the reference. |
| Use `+=` in the logit update | The reward falls. |
| Use `policy` as the reference without a copy | The penalty pulls toward the latest batch policy and not toward the start. |

4. **PyTorch loss:** I did not run this code, because PyTorch is not installed here.

```python
def grpo_loss(logits, input_ids, old_logp, ref_logp, adv, mask, clip_eps, beta):
    # logits: (B, T, V). Position t predicts input_ids[:, t + 1].
    # old_logp, ref_logp and mask: (B, T - 1). The mask is 0 on the prompt and on padding.
    logp = torch.log_softmax(logits[:, :-1], dim=-1)
    logp = logp.gather(-1, input_ids[:, 1:].unsqueeze(-1)).squeeze(-1)
    ratio = torch.exp(logp - old_logp.detach())
    adv = adv.detach().unsqueeze(1)                       # (B, 1)
    surrogate = torch.min(ratio * adv, ratio.clamp(1 - clip_eps, 1 + clip_eps) * adv)
    delta = ref_logp.detach() - logp
    penalty = delta.exp() - delta - 1
    per_token = (surrogate - beta * penalty) * mask
    return -(per_token.sum(1) / mask.sum(1).clamp(min=1)).mean()
```

A real script adds two classic errors that the table version cannot have. The first is a missing one-position shift between logits and labels. The second is a missing `unsqueeze` on the advantages, which either fails or broadcasts along the wrong axis when $B=T-1$.

**Follow-ups:**

1. **Why clip, and why the smaller term?** The batch came from the old policy, so the surrogate is trustworthy only near it. The two terms differ only outside the band. If a good action already has ratio above $1+\epsilon$, the clipped term is smaller and the gradient is 0, so we stop pushing. If a good action has ratio below $1-\epsilon$, the unclipped term is smaller and the gradient remains, so we can repair the mistake. The bad-action cases mirror this. The larger term does the reverse in all four cases. It keeps pushing where we should stop and it blocks repairs.
2. **Does clipping limit the policy?** It does not give a hard limit. It removes the gradient of a token only when its ratio has already left the band on the side that the advantage favors. One large step can still jump far past the band, and shared parameters can move a clipped token while they train others. I would watch the approximate KL and stop the epochs early when it passes a limit.
3. **Why normalize inside the group?** Subtracting a baseline that does not depend on the action leaves the expected gradient unchanged, because $\mathbb{E}_{\pi}[\nabla\log\pi]=0$. It lowers variance when it tracks the difficulty of the prompt. Prompts differ in difficulty, so the baseline must be per prompt. A batch-wide mean mostly tells the model which prompts are easy. The group mean contains the completion's own reward, so the expected gradient of the centered reward is scaled by $1-1/G$, and its direction does not change. Division by the standard deviation is a separate step, and question 4 covers its effect.
5. **On-policy or off-policy?** Each batch is sampled from the current policy, so the first epoch is on-policy. Later epochs are slightly off-policy, because the data came from $\pi_{\text{old}}$ and the parameters have moved. The ratio corrects each token's probability. It does not correct how often its context appears, and the group advantages stay frozen. More epochs save sampling cost, but the weights become uneven and the effective sample size falls. Clipping limits the variance and adds bias. An asynchronous system has the same problem, so it must store the log probabilities of the exact sampler, including its temperature.
6. **What is the loss in epoch 1?** All ratios are 1, so each completion contributes its advantage, and each group's advantages sum to 0. The surrogate part of the loss is therefore 0, and only the penalty remains. The gradient is not 0. The loss value is a poor progress measure, so I track reward, KL, clip fraction, entropy and completion length.
7. **Which divergence does the penalty reduce?** Under samples from $\pi$, the mean of $k_t$ equals $\mathrm{KL}(\pi\,\|\,\pi_{\text{ref}})$, because $\mathbb{E}_\pi[\pi_{\text{ref}}/\pi]=1$ when both cover the same tokens. Automatic differentiation of the sampled term does not follow that KL. It gives $\mathbb{E}_\pi[(1-\pi_{\text{ref}}/\pi)\nabla\log\pi]=-\mathbb{E}_{\pi_{\text{ref}}}[\nabla\log\pi]$, which is the gradient of $\mathrm{KL}(\pi_{\text{ref}}\,\|\,\pi)$. The value and the gradient therefore belong to opposite directions. Both are 0 at $\pi=\pi_{\text{ref}}$. This holds per context with fresh samples, and stale samples add an error.
8. **Old log probabilities attached to the graph:** If they are recomputed from the same model without `detach`, the ratio is the constant 1 and its gradient is 0. The surrogate then teaches nothing, and only the penalty has a gradient. If they are recomputed with `detach`, the update becomes a plain policy gradient with no clipping. That second case is bug 3.
9. **When PPO?** PPO trains a value network, so it can give each token its own advantage. That helps with long tasks, dense rewards and expensive samples, where a group per prompt costs too much. GRPO fits short tasks with one final score and cheap parallel sampling. It drops the value network and its memory, but every token of a completion shares one advantage.
10. **How to find these bugs at scale?** I would log ratios per epoch and assert that they are 1 before the first step. That check also catches a mismatch between the sampler and the trainer. I would assert that each prompt's advantages sum to 0, print one decoded completion beside its mask, and overfit one prompt with a trivial reward. I would run the loss against a second small implementation in double precision.

**Pitfalls:**

- A rising reward does not prove that the loss is correct. The table above shows two bugs that the curve does not reveal.
- Testing with one prompt hides bug 1, because there is only one group. Testing with one epoch hides bugs 2 and 3.
- Fix one bug at a time and rerun the checks. Bug 3 hides bug 2.
- A group with equal rewards has zero deviation. Without a guard, rounding noise divided by a tiny number becomes a false signal.
- Negative indices are valid in Python, so a prompt or token number of -1 reads the last row. The script raises `ValueError`.
- Decide between the sample and the population standard deviation, and say so. For $G=2$ they differ by a factor of $\sqrt{2}$.

**How to say it in the interview:**

1. "I will first restate the loss and the batch layout, so that we agree on what correct means."
2. "I will check mask, advantages, ratio, clip and penalty in that order, with an input whose answer I know at each stage."
3. "The advantages of one prompt should sum to zero. They do not, so the grouping is wrong. Here is the fix."
4. "At ratio 1.5 with a positive advantage the gradient should be zero. It is not, because the code keeps the larger term."
5. "In epoch 2 every ratio is still 1. The denominator is recomputed, so clipping never acts. I will use the stored values."
6. "Now I compare the update with numeric slopes on a tiny policy, because the reward curve alone would miss two of these bugs. Then I am ready for the math questions."
