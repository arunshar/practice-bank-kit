"""Tests for n020. The brute force differentiates its own copy of the loss numerically."""
import copy
import math
import random
import unittest

from solution import (
    EOS,
    GRPOConfig,
    RolloutBatch,
    collect_rollouts,
    group_advantages,
    grpo_loss,
    grpo_loss_gradient,
    response_mask,
    token_log_probs,
    train,
    update_policy,
)

try:  # broken_grpo.py has no variant code, and the base tests must still run against it
    from solution import off_policy_report
except ImportError:
    off_policy_report = None

TARGETS = {0: [1, 2, 0], 1: [3, 3, 0], 2: [4, 1, 0]}


def verifier(prompt, tokens):
    """Share of target positions matched, plus a bonus that depends only on the prompt."""
    return sum(a == b for a, b in zip(tokens, TARGETS[prompt])) / 3 + prompt


def zero_policy(prompts=3, vocab=5):
    return [[[0.0] * vocab for _ in range(vocab)] for _ in range(prompts)]


def random_policy(rng, prompts, vocab):
    return [[[rng.gauss(0, 1) for _ in range(vocab)] for _ in range(vocab)] for _ in range(prompts)]


# ---- brute force, written from the formulas and independent of solution.py


def brute_log_p(policy, prompt, previous, token):
    row = policy[prompt][previous]
    return row[token] - math.log(sum(math.exp(x) for x in row))


def brute_rows(policy, prompts, completions, masks):
    rows = []
    for p, c, m in zip(prompts, completions, masks):
        before = [0] + list(c[:-1])
        rows.append([brute_log_p(policy, p, b, t) if k else 0.0 for b, t, k in zip(before, c, m)])
    return rows


def brute_advantages(rewards, size, eps):
    out = []
    for i, r in enumerate(rewards):
        group = rewards[i // size * size : i // size * size + size]
        mean = sum(group) / size
        std = (sum(x * x for x in group) / size - mean * mean) ** 0.5 if len(set(group)) > 1 else 0.0
        out.append((r - mean) / (std + eps) if std else 0.0)
    return out


def brute_loss(new, old, ref, adv, masks, clip_eps, beta, divisor=None):
    losses = []
    for i in range(len(new)):
        terms = []
        for t in range(len(masks[i])):
            if masks[i][t] == 1:
                r = math.exp(new[i][t]) / math.exp(old[i][t])
                if adv[i] >= 0:
                    surrogate = min(r, 1 + clip_eps) * adv[i]
                else:
                    surrogate = max(r, 1 - clip_eps) * adv[i]
                back = math.exp(ref[i][t]) / math.exp(new[i][t])
                terms.append(-surrogate + beta * (back - math.log(back) - 1))
        losses.append(sum(terms) / (divisor or len(terms)))
    return sum(losses) / len(losses)


def random_loss_inputs(rng):
    n, length = rng.randint(1, 5), rng.randint(1, 5)
    rows = lambda: [[-rng.uniform(0.05, 2.0) for _ in range(length)] for _ in range(n)]  # noqa: E731
    lengths = [rng.randint(1, length) for _ in range(n)]
    masks = [[1] * k + [0] * (length - k) for k in lengths]
    return rows(), rows(), rows(), [rng.gauss(0, 1) for _ in range(n)], masks


class MaskAndLogProbs(unittest.TestCase):
    def test_mask_keeps_first_end_token_only(self):
        self.assertEqual(response_mask([3, 0, 0, 0]), [1, 1, 0, 0])
        self.assertEqual(response_mask([3, 2, 4]), [1, 1, 1])
        self.assertEqual(response_mask([0, 0]), [1, 0])
        self.assertEqual(response_mask([]), [])

    def test_mask_with_another_end_token(self):
        self.assertEqual(response_mask([0, 7, 0], eos=7), [1, 1, 0])

    def test_log_probs_use_previous_token(self):
        policy = [[[0.0, math.log(3)], [math.log(4), 0.0]]]
        got = token_log_probs(policy, 0, [1, 0, 0], [1, 1, 0])
        for a, b in zip(got, [math.log(0.75), math.log(0.8), 0.0]):
            self.assertAlmostEqual(a, b)

    def test_large_logits_do_not_overflow(self):
        got = token_log_probs([[[5000.0, 5000.0], [0.0, 0.0]]], 0, [1], [1])
        self.assertAlmostEqual(got[0], -math.log(2))

    def test_bad_indices(self):
        policy = zero_policy(2, 3)
        for prompt, tokens in ((-1, [1]), (2, [1]), (0, [-1]), (0, [3])):
            with self.assertRaises(ValueError):
                token_log_probs(policy, prompt, tokens, [1])
        with self.assertRaises(ValueError):
            token_log_probs(policy, 0, [1, 0], [1])


class Advantages(unittest.TestCase):
    def check(self, got, want, places=6):
        self.assertEqual(len(got), len(want))
        for a, b in zip(got, want):
            self.assertAlmostEqual(a, b, places)

    def test_example_groups_are_contiguous(self):
        self.check(group_advantages([1, 0, 1, 0, 11, 10, 11, 10], 4), [1, -1, 1, -1] * 2)

    def test_example_scale_disappears(self):
        self.check(group_advantages([0, 0, 0, 1], 4), group_advantages([0, 0, 0, 500], 4))

    def test_equal_rewards_give_exact_zero(self):
        self.assertEqual(group_advantages([0.1, 0.1, 0.1, 2, 2, 2], 3, eps=0.0), [0.0] * 6)

    def test_eps_is_added_to_the_deviation(self):
        self.check(group_advantages([1, 0], 2, eps=0.5), [0.5, -0.5])

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(200):
            size = rng.randint(2, 6)
            rewards = [rng.randint(0, 5) + rng.random() for _ in range(size * rng.randint(1, 4))]
            self.check(group_advantages(rewards, size), brute_advantages(rewards, size, 1e-8))

    def test_bad_inputs(self):
        for rewards, size in (([1, 2, 3], 2), ([], 2), ([1, 2], 1), ([1, 2], 0), ([1, 2], -2),
                              ([1, math.nan], 2), ([1, math.inf], 2)):
            with self.assertRaises(ValueError):
                group_advantages(rewards, size)

    def test_variant_center_only(self):
        self.check(group_advantages([0, 0, 0, 4], 4, normalize_std=False), [-1, -1, -1, 3])


class Loss(unittest.TestCase):
    def one(self, ratio, advantage, clip_eps=0.2):
        args = ([[math.log(ratio) - 3.0]], [[-3.0]], [[-1.0]], [advantage], [[1]], clip_eps, 0.0)
        return grpo_loss(*args), grpo_loss_gradient(*args)[0][0]

    def test_example_four_clip_cases(self):
        for ratio, adv, loss, grad in ((1.5, 1, -1.2, 0.0), (1.5, -1, 1.5, 1.5),
                                       (0.5, 1, -0.5, -0.5), (0.5, -1, 0.8, 0.0)):
            got_loss, got_grad = self.one(ratio, adv)
            self.assertAlmostEqual(got_loss, loss)
            self.assertAlmostEqual(got_grad, grad)

    def test_exact_tie_keeps_the_gradient(self):
        for adv in (2.0, -2.0):  # the ratio is exactly 1 and the band has zero width
            args = ([[-1.0]], [[-1.0]], [[-1.0]], [adv], [[1]], 0.0, 0.0)
            self.assertEqual(grpo_loss_gradient(*args), [[-adv]])

    def test_example_padding_is_ignored(self):
        base = grpo_loss([[-1.0, 0.0]], [[-1.0, 0.0]], [[-1.0, 0.0]], [1.0], [[1, 0]], 0.2, 0.1)
        junk = grpo_loss([[-1.0, -9.0]], [[-1.0, 4.0]], [[-1.0, 2.0]], [1.0], [[1, 0]], 0.2, 0.1)
        self.assertAlmostEqual(base, -1.0)
        self.assertAlmostEqual(junk, -1.0)

    def test_penalty_is_positive_on_both_sides(self):
        for new in (-2.0, -0.5):
            args = ([[new]], [[new]], [[-1.0]], [0.0], [[1]], 0.2, 1.0)
            self.assertGreater(grpo_loss(*args), 0.0)
            grad = grpo_loss_gradient(*args)[0][0]
            self.assertEqual(grad > 0, new > -1.0)  # descent moves back toward the reference

    def test_random_loss_and_numeric_gradient(self):
        rng = random.Random(2)
        h = 1e-6
        for _ in range(150):
            new, old, ref, adv, masks = random_loss_inputs(rng)
            eps, beta = rng.choice([0.1, 0.2, 0.5]), rng.choice([0.0, 0.3])
            divisor = None
            rest = (old, ref, adv, masks, eps, beta)
            self.assertAlmostEqual(grpo_loss(new, *rest), brute_loss(new, *rest, divisor), 9)
            grad = grpo_loss_gradient(new, *rest)
            for i, row in enumerate(new):
                for t in range(len(row)):
                    up, down = copy.deepcopy(new), copy.deepcopy(new)
                    up[i][t] += h
                    down[i][t] -= h
                    numeric = (brute_loss(up, *rest) - brute_loss(down, *rest)) / (2 * h)
                    self.assertAlmostEqual(grad[i][t], numeric, 5)

    def test_variant_constant_divisor(self):
        rng = random.Random(3)
        for _ in range(50):
            new, old, ref, adv, masks = random_loss_inputs(rng)
            rest = (old, ref, adv, masks, 0.2, 0.1)
            self.assertAlmostEqual(grpo_loss(new, *rest, token_divisor=7), brute_loss(new, *rest, 7), 9)
            a = grpo_loss_gradient(new, *rest)
            b = grpo_loss_gradient(new, *rest, token_divisor=7)
            for x, y, mask in zip(a, b, masks):
                for u, v in zip(x, y):
                    self.assertAlmostEqual(u * sum(mask), v * 7)

    def test_bad_inputs(self):
        row = [[-1.0, -1.0]]
        good = dict(new=row, old=row, ref=row, advantages=[1.0], masks=[[1, 1]], clip_eps=0.2, kl_coef=0.0)
        for change in (dict(new=[]), dict(old=[[-1.0]]), dict(advantages=[1.0, 2.0]), dict(masks=[[0, 0]]),
                       dict(masks=[[1, 2]]), dict(masks=[[1]]), dict(clip_eps=-0.1), dict(new=[[900.0, 0.0]])):
            for function in (grpo_loss, grpo_loss_gradient):
                with self.assertRaises(ValueError):
                    function(**{**good, **change})


class Training(unittest.TestCase):
    def test_rollout_layout(self):
        policy = random_policy(random.Random(4), 3, 5)
        config = GRPOConfig(group_size=3, max_len=4)
        seen = []

        def reward(prompt, tokens):
            seen.append(tokens)
            return float(len(tokens))

        batch = collect_rollouts(policy, [2, 0], reward, config, random.Random(5))
        self.assertEqual(batch.prompts, [2, 2, 2, 0, 0, 0])
        for tokens, mask, r, shown in zip(batch.completions, batch.masks, batch.rewards, seen):
            self.assertEqual(len(tokens), 4)
            self.assertEqual(mask, response_mask(tokens))
            self.assertEqual(r, sum(mask))  # the reward never sees padding
            self.assertEqual(shown, tokens[: sum(mask)])
            self.assertTrue(all(t == EOS for t in tokens[sum(mask) :]))
        want = brute_rows(policy, batch.prompts, batch.completions, batch.masks)
        for a, b in zip(batch.old_log_probs, want):
            for x, y in zip(a, b):
                self.assertAlmostEqual(x, y)

    def test_sampling_follows_the_policy(self):
        policy = [[[0.0, math.log(3.0)], [0.0, 0.0]]]
        config = GRPOConfig(group_size=4000, max_len=1)
        batch = collect_rollouts(policy, [0], lambda p, t: 0.0, config, random.Random(6))
        share = sum(c[0] for c in batch.completions) / 4000
        self.assertAlmostEqual(share, 0.75, delta=0.03)

    def test_update_matches_numeric_descent(self):
        rng = random.Random(7)
        h = 1e-5
        for _ in range(4):
            policy, reference = random_policy(rng, 2, 3), random_policy(rng, 2, 3)
            completions = [[rng.randrange(1, 3), rng.randrange(3), 0] for _ in range(6)]
            masks = [response_mask(c) for c in completions]
            prompts = [0, 0, 0, 1, 1, 1]
            old = brute_rows(policy, prompts, completions, masks)
            rewards = [rng.random() + 4 * p for p in prompts]
            batch = RolloutBatch(prompts, completions, masks, rewards, copy.deepcopy(old))
            config = GRPOConfig(group_size=3, max_len=3, epochs=3, learning_rate=0.7, kl_coef=0.05)
            ref = brute_rows(reference, prompts, completions, masks)
            adv = brute_advantages(rewards, 3, config.adv_eps)

            def objective(p, prompts=prompts, completions=completions, masks=masks, old=old, ref=ref, adv=adv):
                return brute_loss(brute_rows(p, prompts, completions, masks), old, ref, adv, masks, 0.2, 0.05)

            want, want_losses = copy.deepcopy(policy), []
            for _ in range(config.epochs):
                want_losses.append(objective(want))
                following = copy.deepcopy(want)
                for p in range(2):
                    for s in range(3):
                        for a in range(3):
                            up, down = copy.deepcopy(want), copy.deepcopy(want)
                            up[p][s][a] += h
                            down[p][s][a] -= h
                            following[p][s][a] -= 0.7 * (objective(up) - objective(down)) / (2 * h)
                want = following
            kept_reference = copy.deepcopy(reference)
            losses = update_policy(policy, reference, batch, config)
            self.assertEqual(reference, kept_reference)
            self.assertEqual(batch.old_log_probs, old)
            for a, b in zip(losses, want_losses, strict=True):
                self.assertAlmostEqual(a, b, 5)
            for p in range(2):
                for s in range(3):
                    for a in range(3):
                        self.assertAlmostEqual(policy[p][s][a], want[p][s][a], 4)

    def test_equal_rewards_leave_the_policy_alone(self):
        policy = zero_policy()
        config = GRPOConfig(group_size=4, kl_coef=0.0)
        batch = collect_rollouts(policy, [0, 1], lambda p, t: 1.0, config, random.Random(8))
        update_policy(policy, zero_policy(), batch, config)
        self.assertEqual(policy, zero_policy())

    def test_training_learns_every_prompt(self):
        for seed in range(3):
            policy = zero_policy()
            history = train(policy, [0, 1, 2], verifier, GRPOConfig(), steps=60, seed=seed)
            self.assertEqual(len(history), 60)
            self.assertLess(history[0], 1.35)
            self.assertGreater(sum(history[-10:]) / 10, 1.7)  # the maximum is 2.0

    def test_same_seed_same_run(self):
        a, b = zero_policy(), zero_policy()
        config = GRPOConfig(group_size=4)
        self.assertEqual(train(a, [0, 1], verifier, config, 5, 9), train(b, [0, 1], verifier, config, 5, 9))
        self.assertEqual(a, b)

    def test_bad_prompt(self):
        for prompt in (-1, 3):
            with self.assertRaises(ValueError):
                collect_rollouts(zero_policy(), [prompt], lambda p, t: 0.0, GRPOConfig(), random.Random(0))
        with self.assertRaises(ValueError):
            collect_rollouts(zero_policy(), [0], lambda p, t: 0.0, GRPOConfig(max_len=0), random.Random(0))


class Report(unittest.TestCase):
    def test_fresh_batch(self):
        rows = [[-1.0, -2.0], [-0.5, 0.0]]
        got = off_policy_report(rows, rows, [[1, 1], [1, 0]], 0.0)
        self.assertEqual((got.clip_fraction, got.approx_kl, got.effective_sample_fraction), (0.0, 0.0, 1.0))

    def test_example_two_completions(self):
        new = [[math.log(0.6)], [math.log(0.2)]]
        old = [[math.log(0.2)], [math.log(0.2)]]
        got = off_policy_report(new, old, [[1], [1]], 0.2)
        self.assertAlmostEqual(got.clip_fraction, 0.5)
        self.assertAlmostEqual(got.approx_kl, (3 - 1 - math.log(3)) / 2)
        self.assertAlmostEqual(got.effective_sample_fraction, 16 / 20)

    def test_masked_tokens_and_whole_completions(self):
        got = off_policy_report([[0.0, 0.0, 5.0], [0.0, 0.0, 0.0]], [[-0.5, -0.5, 0.0], [0.0, 0.0, 0.0]],
                                [[1, 1, 0], [1, 1, 0]], 0.2)
        self.assertAlmostEqual(got.clip_fraction, 0.5)
        w = math.e
        self.assertAlmostEqual(got.effective_sample_fraction, (w + 1) ** 2 / (2 * (w * w + 1)))

    def test_tiny_weights_do_not_divide_by_zero(self):
        got = off_policy_report([[-900.0], [-900.0]], [[0.0], [0.0]], [[1], [1]], 0.2)
        self.assertEqual(got.effective_sample_fraction, 1.0)



class Adversarial(unittest.TestCase):
    def test_reference_stays_at_the_starting_policy(self):
        config = GRPOConfig(group_size=4, kl_coef=0.5)
        got, want, start = zero_policy(), zero_policy(), zero_policy()
        train(got, [0, 1, 2], verifier, config, steps=6, seed=3)
        rng = random.Random(3)
        for _ in range(6):
            batch = collect_rollouts(want, [0, 1, 2], verifier, config, rng)
            update_policy(want, start, batch, config)
        self.assertEqual(got, want)
        self.assertEqual(start, zero_policy())

    def test_zero_and_negative_rewards(self):
        got = group_advantages([-3, -1, 0, 0, -5, -5], 2)
        for x, y in zip(got, [-1, 1, 0, 0, 0, 0]):
            self.assertAlmostEqual(x, y, 6)

    def test_repeated_prompt_keeps_separate_groups(self):
        # The same prompt twice still makes two groups of group_size completions.
        config = GRPOConfig(group_size=2, max_len=1)
        batch = collect_rollouts(zero_policy(), [1, 1], lambda p, t: 0.0, config, random.Random(0))
        self.assertEqual(batch.prompts, [1, 1, 1, 1])
        got = group_advantages([0, 1, 5, 4], 2)
        for x, y in zip(got, [-1, 1, 1, -1]):
            self.assertAlmostEqual(x, y, 6)


if __name__ == "__main__":
    unittest.main()
