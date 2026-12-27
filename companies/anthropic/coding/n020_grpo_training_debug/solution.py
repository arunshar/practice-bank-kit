"""n020: a small GRPO training script, repaired, with hand-written gradients.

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


@dataclass(frozen=True)
class OffPolicyReport:
    clip_fraction: float
    approx_kl: float
    effective_sample_fraction: float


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


def group_advantages(
    rewards: Sequence[float], group_size: int, eps: float = 1e-8, normalize_std: bool = True
) -> list[float]:
    """Return one advantage per reward, measured against the other completions of the same prompt."""
    # Variant 1 (Dr. GRPO) sets normalize_std to False here and token_divisor to a constant in the loss.
    if group_size < 2:
        raise ValueError("group_size must be at least 2, because one completion has no baseline")
    if not rewards or len(rewards) % group_size:
        raise ValueError("the number of rewards must be a positive multiple of group_size")
    if not all(math.isfinite(r) for r in rewards):
        raise ValueError("rewards must be finite")
    advantages: list[float] = []
    for start in range(0, len(rewards), group_size):
        group = rewards[start : start + group_size]
        if max(group) == min(group):
            advantages += [0.0] * group_size  # nothing to prefer, and rounding must not invent a signal
            continue
        mean = sum(group) / group_size
        centered = [r - mean for r in group]
        if normalize_std:
            std = math.sqrt(sum(c * c for c in centered) / group_size)
            centered = [c / (std + eps) for c in centered]
        advantages += centered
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
    if unclipped <= clipped:
        value, slope = unclipped, unclipped  # d ratio / d log p = ratio
    else:
        value, slope = clipped, 0.0  # the clipped branch is a constant
    # Non-negative estimate of KL(policy || reference) from one sampled token.
    ref_ratio = _ratio(ref, new)
    kl = ref_ratio - (ref - new) - 1.0
    return value - kl_coef * kl, slope - kl_coef * (1.0 - ref_ratio)


def _check_loss_inputs(new, old, ref, advantages, masks, clip_eps, token_divisor) -> None:
    rows = len(new)
    if rows == 0 or not rows == len(old) == len(ref) == len(advantages) == len(masks):
        raise ValueError("every input needs the same positive number of completions")
    if clip_eps < 0:
        raise ValueError("clip_eps must not be negative")
    if token_divisor is not None and token_divisor <= 0:
        raise ValueError("token_divisor must be positive")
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
    token_divisor: float | None = None,
) -> float:
    """Return the loss to minimize, averaged over the active tokens of a completion and then over completions."""
    _check_loss_inputs(new, old, ref, advantages, masks, clip_eps, token_divisor)
    total = 0.0
    for n, o, r, adv, mask in zip(new, old, ref, advantages, masks):
        row = sum(
            _token_objective(n[t], o[t], r[t], adv, clip_eps, kl_coef)[0] for t in range(len(mask)) if mask[t]
        )
        total += row / (sum(mask) if token_divisor is None else token_divisor)
    return -total / len(new)


def grpo_loss_gradient(
    new: Sequence[Sequence[float]],
    old: Sequence[Sequence[float]],
    ref: Sequence[Sequence[float]],
    advantages: Sequence[float],
    masks: Sequence[Sequence[int]],
    clip_eps: float,
    kl_coef: float,
    token_divisor: float | None = None,
) -> list[list[float]]:
    """Return the derivative of grpo_loss with respect to each entry of new, and 0.0 where mask is 0."""
    _check_loss_inputs(new, old, ref, advantages, masks, clip_eps, token_divisor)
    gradient = []
    for n, o, r, adv, mask in zip(new, old, ref, advantages, masks):
        scale = -1.0 / (len(new) * (sum(mask) if token_divisor is None else token_divisor))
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
        # The denominator stays the policy that sampled the batch, in every epoch.
        args = (new_log_probs, batch.old_log_probs, ref_log_probs, advantages, batch.masks,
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


# -------------------------------------------------------------------- variant 2


def off_policy_report(
    new: Sequence[Sequence[float]],
    old: Sequence[Sequence[float]],
    masks: Sequence[Sequence[int]],
    clip_eps: float,
) -> OffPolicyReport:
    """Variant 2: Return how far the current policy has moved from the policy that sampled the data."""
    _check_loss_inputs(new, old, new, [0.0] * len(new), masks, clip_eps, None)
    token_logs, row_logs = [], []
    for n, o, mask in zip(new, old, masks):
        logs = [n[t] - o[t] for t in range(len(mask)) if mask[t]]
        token_logs += logs
        row_logs.append(sum(logs))
    ratios = [_ratio(x, 0.0) for x in token_logs]
    outside = sum(1 for r in ratios if r < 1.0 - clip_eps or r > 1.0 + clip_eps)
    kl = sum(r - 1.0 - x for r, x in zip(ratios, token_logs)) / len(ratios)
    # Whole-completion weights, scaled by the largest one so that exp stays in (0, 1].
    top = max(row_logs)
    weights = [math.exp(x - top) for x in row_logs]
    effective = sum(weights) ** 2 / (len(weights) * sum(w * w for w in weights))
    return OffPolicyReport(outside / len(ratios), kl, effective)


if __name__ == "__main__":
    TARGETS = {0: [1, 2, EOS], 1: [3, 3, EOS], 2: [4, 1, EOS]}

    def verifier(prompt: int, tokens: list[int]) -> float:
        hits = sum(a == b for a, b in zip(tokens, TARGETS[prompt]))
        return hits / 3 + prompt  # some prompts simply pay more

    table = [[[0.0] * 5 for _ in range(5)] for _ in range(3)]
    curve = train(table, [0, 1, 2], verifier, GRPOConfig(), steps=60, seed=0)
    print([round(x, 3) for x in curve[::10] + curve[-1:]])
