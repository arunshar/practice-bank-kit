# n020: Debug a GRPO training script and defend its math

- **Kind:** coding (debugging, then knowledge questions)
- **Topic:** ML coding from scratch
- **Roles:** RE, RS, MLE
- **Level:** not shown
- **Round:** research-track screen, 55 minutes. Reinforcement learning teams may use it as the first technical screen.
- **Difficulty tag:** none shown
- **Reported month:** not shown on the listing card
- **Mentions:** 2 in the record, and the card shows 2 related discussions. The counts overlap.
- **Source:** a reported Anthropic interview (2026)

Only a short summary was available. It says that the script usually holds three planted bugs, it names the three math topics, and it says that the last 15 minutes are knowledge questions about the repaired code. A related page adds that the rest of the loop can depend on the feedback from this screen. The card carries a PyTorch tag. The real script and its bugs were not shown. The script, its bugs, the examples and the variants below are all mine.

## Problem

GRPO (group relative policy optimization) trains a language model with reinforcement learning and no value network. For each prompt it samples a group of $G$ completions, scores each one, and turns the scores into advantages by comparing them with the rest of the same group. It then takes several gradient steps on that one batch.

For completion $i$ with token log probabilities $\log\pi(t)$, the script should minimize the negative of

$$\frac{1}{N}\sum_{i=1}^{N}\frac{1}{|o_i|}\sum_{t\in o_i}\Big[\min\big(\rho_t A_i,\ \mathrm{clip}(\rho_t,1-\epsilon,1+\epsilon)A_i\big)-\beta\,k_t\Big]$$

where:

- $\rho_t=\pi_\theta(t)/\pi_{\text{old}}(t)$, and $\pi_{\text{old}}$ is the policy that sampled the batch.
- $A_i=(r_i-\text{group mean})/(\text{group standard deviation}+\text{eps})$.
- $k_t=q-\log q-1$ with $q=\pi_{\text{ref}}(t)/\pi_\theta(t)$. This term penalizes distance from a frozen reference policy.
- $|o_i|$ counts the generated tokens, including the first end token and nothing after it.

The script below runs without an error, but the policy trains badly. It holds three planted bugs.

**Part 1, about 40 minutes:** Find and fix the three bugs. Give evidence for each one before you change the line. Do not rewrite the script.

**Part 2, about 15 minutes:** Defend the repaired math. Expect questions on ratio clipping, advantage normalization, and what changes when the data stops being on-policy.

The policy is a plain table, `policy[prompt][previous_token][token]`, so the whole script runs on a laptop with the standard library. The same script is in `broken_grpo.py`. To practice, copy that file over `exercise.py` and repair it there. The variant tests stay red until you add the variants.

```python
"""A small GRPO training script with hand-written gradients. It runs, but it does not train well.

GRPO (group relative policy optimization) samples a group of completions per prompt and
scores each completion against its own group. No value network is needed.

The policy is a table of logits, policy[prompt][previous_token][token], so every formula of
the real algorithm is present and each gradient can be checked with finite differences.
Token 0 ends a completion. It also stands for "nothing generated yet" at the first position.
"""
from __future__ import annotations

import copy
import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

EOS = 0

Policy = list[list[list[float]]]
RewardFn = Callable[[int, list[int]], float]

@dataclass(frozen=True)
class GRPOConfig:
    group_size: int = 8
    max_len: int = 4
    epochs: int = 4
    learning_rate: float = 1.0
    clip_eps: float = 0.2
    kl_coef: float = 0.01
    adv_eps: float = 1e-8

@dataclass
class RolloutBatch:
    """One row per completion. All completions of one prompt stand next to each other."""

    prompts: list[int]
    completions: list[list[int]]
    masks: list[list[int]]
    rewards: list[float]
    old_log_probs: list[list[float]]

# ---------------------------------------------------------------- policy pieces

def _log_softmax(logits: Sequence[float]) -> list[float]:
    top = max(logits)  # subtract the maximum so that exp cannot overflow
    log_total = math.log(sum(math.exp(x - top) for x in logits))
    return [x - top - log_total for x in logits]

def _check_index(value: int, size: int, name: str) -> None:
    # A negative index would silently read from the end of a Python list.
    if not 0 <= value < size:
        raise ValueError(f"{name} {value} is outside 0..{size - 1}")

def response_mask(tokens: Sequence[int], eos: int = EOS) -> list[int]:
    """Return 1 for each token up to and including the first eos, and 0 for each token after it."""
    mask, finished = [], False
    for token in tokens:
        mask.append(0 if finished else 1)
        finished = finished or token == eos
    return mask

def token_log_probs(policy: Policy, prompt: int, tokens: Sequence[int], mask: Sequence[int]) -> list[float]:
    """Return the log probability of each token given the token before it, and 0.0 where mask is 0."""
    _check_index(prompt, len(policy), "prompt")
    if len(tokens) != len(mask):
        raise ValueError("tokens and mask must have the same length")
    result, previous = [], EOS
    for token, active in zip(tokens, mask):
        _check_index(token, len(policy[prompt]), "token")
        result.append(_log_softmax(policy[prompt][previous])[token] if active else 0.0)
        previous = token
    return result

# ------------------------------------------------------------------- advantages

def group_advantages(rewards: Sequence[float], group_size: int, eps: float = 1e-8) -> list[float]:
    """Return one advantage per reward, measured against the other completions of the same prompt."""
    if group_size < 2:
        raise ValueError("group_size must be at least 2, because one completion has no baseline")
    if not rewards or len(rewards) % group_size:
        raise ValueError("the number of rewards must be a positive multiple of group_size")
    if not all(math.isfinite(r) for r in rewards):
        raise ValueError("rewards must be finite")
    num_groups = len(rewards) // group_size
    advantages = [0.0] * len(rewards)
    for g in range(num_groups):
        members = range(g, len(rewards), num_groups)
        group = [rewards[i] for i in members]
        if max(group) == min(group):
            continue
        mean = sum(group) / group_size
        std = math.sqrt(sum((r - mean) ** 2 for r in group) / group_size)
        for i in members:
            advantages[i] = (rewards[i] - mean) / (std + eps)
    return advantages

# ------------------------------------------------------------------------- loss

def _ratio(new: float, old: float) -> float:
    try:
        return math.exp(new - old)
    except OverflowError:
        raise ValueError("the probability ratio overflowed, so the policy moved too far") from None

def _token_objective(
    new: float, old: float, ref: float, advantage: float, clip_eps: float, kl_coef: float
) -> tuple[float, float]:
    """Value of the per-token objective (to maximize) and its derivative in the new log probability."""
    ratio = _ratio(new, old)
    unclipped = ratio * advantage
    clipped = min(max(ratio, 1.0 - clip_eps), 1.0 + clip_eps) * advantage
    if unclipped >= clipped:
        value, slope = unclipped, unclipped
    else:
        value, slope = clipped, 0.0
    # Non-negative estimate of KL(policy || reference) from one sampled token.
    ref_ratio = _ratio(ref, new)
    kl = ref_ratio - (ref - new) - 1.0
    return value - kl_coef * kl, slope - kl_coef * (1.0 - ref_ratio)

def _check_loss_inputs(new, old, ref, advantages, masks, clip_eps) -> None:
    rows = len(new)
    if rows == 0 or not rows == len(old) == len(ref) == len(advantages) == len(masks):
        raise ValueError("every input needs the same positive number of completions")
    if clip_eps < 0:
        raise ValueError("clip_eps must not be negative")
    for n, o, r, m in zip(new, old, ref, masks):
        if not len(n) == len(o) == len(r) == len(m):
            raise ValueError("the rows of one completion must have the same length")
        if any(x not in (0, 1) for x in m) or not any(m):
            raise ValueError("a mask holds only 0 and 1, with at least one 1")

def grpo_loss(
    new: Sequence[Sequence[float]],
    old: Sequence[Sequence[float]],
    ref: Sequence[Sequence[float]],
    advantages: Sequence[float],
    masks: Sequence[Sequence[int]],
    clip_eps: float,
    kl_coef: float,
) -> float:
    """Return the loss to minimize, averaged over the active tokens of a completion and then over completions."""
    _check_loss_inputs(new, old, ref, advantages, masks, clip_eps)
    total = 0.0
    for n, o, r, adv, mask in zip(new, old, ref, advantages, masks):
        row = sum(
            _token_objective(n[t], o[t], r[t], adv, clip_eps, kl_coef)[0] for t in range(len(mask)) if mask[t]
        )
        total += row / sum(mask)
    return -total / len(new)

def grpo_loss_gradient(
    new: Sequence[Sequence[float]],
    old: Sequence[Sequence[float]],
    ref: Sequence[Sequence[float]],
    advantages: Sequence[float],
    masks: Sequence[Sequence[int]],
    clip_eps: float,
    kl_coef: float,
) -> list[list[float]]:
    """Return the derivative of grpo_loss with respect to each entry of new, and 0.0 where mask is 0."""
    _check_loss_inputs(new, old, ref, advantages, masks, clip_eps)
    gradient = []
    for n, o, r, adv, mask in zip(new, old, ref, advantages, masks):
        scale = -1.0 / (len(new) * sum(mask))
        gradient.append(
            [
                scale * _token_objective(n[t], o[t], r[t], adv, clip_eps, kl_coef)[1] if mask[t] else 0.0
                for t in range(len(mask))
            ]
        )
    return gradient

# ---------------------------------------------------------------- training loop

def _sample_token(logits: Sequence[float], rng: random.Random) -> int:
    draw, running = rng.random(), 0.0
    for token, log_p in enumerate(_log_softmax(logits)):
        running += math.exp(log_p)
        if draw < running:
            return token
    return len(logits) - 1  # rounding left the total just below the draw

def collect_rollouts(
    policy: Policy, prompts: Sequence[int], reward_fn: RewardFn, config: GRPOConfig, rng: random.Random
) -> RolloutBatch:
    """Return group_size sampled completions per prompt, padded with EOS to max_len, and their log probabilities."""
    if config.max_len < 1:
        raise ValueError("max_len must be at least 1")
    batch = RolloutBatch([], [], [], [], [])
    for prompt in prompts:
        _check_index(prompt, len(policy), "prompt")
        for _ in range(config.group_size):
            tokens: list[int] = []
            previous = EOS
            while len(tokens) < config.max_len:
                previous = _sample_token(policy[prompt][previous], rng)
                tokens.append(previous)
                if previous == EOS:
                    break
            reward = reward_fn(prompt, list(tokens))
            tokens += [EOS] * (config.max_len - len(tokens))
            mask = response_mask(tokens)
            batch.prompts.append(prompt)
            batch.completions.append(tokens)
            batch.masks.append(mask)
            batch.rewards.append(reward)
            batch.old_log_probs.append(token_log_probs(policy, prompt, tokens, mask))
    return batch

def _batch_log_probs(policy: Policy, batch: RolloutBatch) -> list[list[float]]:
    return [token_log_probs(policy, p, c, m) for p, c, m in zip(batch.prompts, batch.completions, batch.masks)]

def _apply_gradient(policy: Policy, batch: RolloutBatch, gradient: list[list[float]], learning_rate: float) -> None:
    """One gradient descent step. d log p(a) / d logit(b) = [a == b] - p(b)."""
    table = [[[0.0] * len(row) for row in prompt_table] for prompt_table in policy]
    for prompt, tokens, mask, grads in zip(batch.prompts, batch.completions, batch.masks, gradient):
        previous = EOS
        for token, active, g in zip(tokens, mask, grads):
            if active:
                row = table[prompt][previous]
                for b, log_p in enumerate(_log_softmax(policy[prompt][previous])):
                    row[b] += g * ((1.0 if b == token else 0.0) - math.exp(log_p))
            previous = token
    for prompt_table, grad_table in zip(policy, table):
        for logits, grads in zip(prompt_table, grad_table):
            for b, g in enumerate(grads):
                logits[b] -= learning_rate * g

def update_policy(policy: Policy, reference: Policy, batch: RolloutBatch, config: GRPOConfig) -> list[float]:
    """Return the loss before each epoch, after changing policy in place with config.epochs updates on one batch."""
    advantages = group_advantages(batch.rewards, config.group_size, config.adv_eps)
    ref_log_probs = _batch_log_probs(reference, batch)
    losses = []
    for _ in range(config.epochs):
        new_log_probs = _batch_log_probs(policy, batch)
        old_log_probs = _batch_log_probs(policy, batch)
        args = (new_log_probs, old_log_probs, ref_log_probs, advantages, batch.masks,
                config.clip_eps, config.kl_coef)
        losses.append(grpo_loss(*args))
        _apply_gradient(policy, batch, grpo_loss_gradient(*args), config.learning_rate)
    return losses

def train(
    policy: Policy, prompts: Sequence[int], reward_fn: RewardFn, config: GRPOConfig, steps: int, seed: int
) -> list[float]:
    """Return the mean reward of each step, after changing policy in place."""
    rng = random.Random(seed)
    reference = copy.deepcopy(policy)
    history = []
    for _ in range(steps):
        batch = collect_rollouts(policy, prompts, reward_fn, config, rng)
        history.append(sum(batch.rewards) / len(batch.rewards))
        update_policy(policy, reference, batch, config)
    return history

if __name__ == "__main__":
    TARGETS = {0: [1, 2, EOS], 1: [3, 3, EOS], 2: [4, 1, EOS]}

    def verifier(prompt: int, tokens: list[int]) -> float:
        hits = sum(a == b for a, b in zip(tokens, TARGETS[prompt]))
        return hits / 3 + prompt  # some prompts simply pay more

    table = [[[0.0] * 5 for _ in range(5)] for _ in range(3)]
    curve = train(table, [0, 1, 2], verifier, GRPOConfig(), steps=60, seed=0)
    print([round(x, 3) for x in curve[::10] + curve[-1:]])
```

## Examples

The source shows no examples. These are mine.

**Example 1, advantages:** With `group_size=4`, the rewards `[1, 0, 1, 0, 11, 10, 11, 10]` give about `[1, -1, 1, -1, 1, -1, 1, -1]`.

**Example 2, reward scale:** The rewards `[0, 0, 0, 1]` and `[0, 0, 0, 500]` give the same advantages up to a tiny effect of `eps`.

**Example 3, one token with `clip_eps=0.2` and `kl_coef=0`:** The gradient is the derivative of the loss with respect to the new log probability.

| Ratio | Advantage | Loss | Gradient |
|---|---|---|---|
| 1.5 | 1 | -1.2 | 0 |
| 1.5 | -1 | 1.5 | 1.5 |
| 0.5 | 1 | -0.5 | -0.5 |
| 0.5 | -1 | 0.8 | 0 |

**Example 4, mask:** The tokens `[3, 0, 0, 0]` with end token 0 give the mask `[1, 1, 0, 0]`.

**Example 5, training:** The demo at the bottom of the script has a maximum mean reward of 2.0. With seed 0, the broken script prints 1.264 as its last value. A repaired script prints 1.819.

## Constraints

- The source gives no sizes. The tests use at most 5 token types, 3 prompts and 4 positions. The one exception is a sampling test with 4000 completions.
- `group_size` is at least 2, `max_len` is at least 1 and `clip_eps` is at least 0.
- Keep every public name and signature. The repaired functions raise `ValueError` on bad shapes, bad masks, non-finite rewards, and prompt or token numbers outside the table.
- Use the standard library only.

## Variants

The source shows no variants. These are mine.

1. **No scaling and no length averaging:** Add `normalize_std: bool = True` to `group_advantages`. When it is false, the function only subtracts the group mean. Add `token_divisor: float | None = None` to `grpo_loss` and `grpo_loss_gradient`. When it is set, each completion's token sum is divided by that constant and not by its own length.
2. **A staleness report:** Write `off_policy_report(new, old, masks, clip_eps) -> OffPolicyReport` with three fields. `clip_fraction` is the share of active tokens whose ratio lies strictly outside the clip band. `approx_kl` is the mean of $\rho-1-\log\rho$ over active tokens. `effective_sample_fraction` is $(\sum w)^2/(n\sum w^2)$, where $w$ is the probability ratio of a whole completion.
   For example, two one-token completions with ratios 3 and 1 and `clip_eps=0.2` give 0.5, about 0.4507, and 0.8.
3. **A second set of bugs:** Ask a partner to plant other bugs from the list in `solution.md`, and find them.
4. **The PyTorch version:** Write the loss with tensors and automatic differentiation.

## Follow-ups

The source names the three topics in questions 1, 3 and 5. The exact wording and the other questions are mine.

1. Why does the objective clip the ratio, and why does it take the smaller of two terms?
2. Does clipping limit how far the policy can move?
3. Why normalize advantages, and why inside each prompt's group?
4. What does dividing by the standard deviation do to the gradient and to the reward scale?
5. The batch is reused for several epochs. Is GRPO on-policy or off-policy, and what breaks as the epochs increase?
6. What is the loss value in the first epoch, and does a flat loss mean that training failed?
7. Which divergence does the penalty term push down?
8. What happens if the old log probabilities stay attached to the graph in PyTorch?
9. When would you choose PPO over GRPO?
10. How would you find these bugs in a real run on a large model?

## Assumptions

- **Framework:** The card has a PyTorch tag. This entry uses the Python standard library with hand-written gradients, so every test runs anywhere. `solution.md` has a PyTorch loss.
- **Three bugs:** The source says that three is typical. I planted exactly three. Each one is wrong logic and not a crash.
- **Layout:** All completions of one prompt stand together, in the order of the `prompts` argument.
- **Standard deviation:** It is the population form, which divides by $G$. `eps` is added to it.
- **Equal rewards:** A group whose rewards are all equal gets advantages of exactly 0.0, even when `eps` is 0.
- **Clip tie:** When the two terms are equal, the token keeps the gradient of the unclipped term. A ratio exactly on the edge of the band is therefore not clipped, and the report does not count it as clipped.
- **Mask:** The first end token is trained, because the model must learn to stop. Tokens after it are ignored. A completion with no end token uses all its tokens.
- **Empty rows:** The loss functions reject a completion with no active token, so there is no zero-length average.
- **Start token:** Token 0 ends a completion, and it also serves as the "previous token" of the first position.
- **Reward input:** The reward function sees the generated tokens with the end token and without padding.
- **Optimizer:** The update is plain gradient descent. The reference policy is a frozen copy of the starting policy.
- **Overflow:** A ratio too large for a float raises `ValueError`.
