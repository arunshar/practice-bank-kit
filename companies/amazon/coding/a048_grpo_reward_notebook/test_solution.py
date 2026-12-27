"""Tests for a048. Expected values are literals or come from loops in this file."""

import math
import random
import unittest

import numpy as np

from solution import (
    aggregate_scores,
    combine_rewards,
    group_advantages,
    group_advantages_flat,
    grpo_loss,
    process_advantages,
    shape_rewards,
    spread_to_tokens,
)

NAN = float("nan")
INF = float("inf")


# ----------------------------------------------------- plain Python brute force
def slow_normalize(values, epsilon):
    if not values:
        return []
    if len(set(values)) == 1:
        return [0.0] * len(values)
    mean = math.fsum(values) / len(values)
    std = math.sqrt(math.fsum((v - mean) ** 2 for v in values) / len(values))
    return [(v - mean) / (std + epsilon) for v in values]


def slow_aggregate(scores, mask, reduction, empty):
    out = []
    for score_group, mask_group in zip(scores, mask):
        row = []
        for score, on in zip(score_group, mask_group):
            kept = [s for s, m in zip(score, on) if m]
            if not kept:
                row.append(empty)
            else:
                row.append(sum(kept) / (len(kept) if reduction == "mean" else 1))
        out.append(row)
    return out


def slow_process(rewards, ends, mask, epsilon):
    out = []
    for r_group, e_group, m_group in zip(rewards, ends, mask):
        places = [(g, t) for g, row in enumerate(e_group) for t, e in enumerate(row) if e]
        normal = slow_normalize([r_group[g][t] for g, t in places], epsilon)
        table = dict(zip(places, normal))
        out.append(
            [
                [
                    sum(v for (g2, t2), v in table.items() if g2 == g and t2 >= t) if m else 0.0
                    for t, m in enumerate(row)
                ]
                for g, row in enumerate(m_group)
            ]
        )
    return out


def slow_shape(rewards, phi, mask, gamma):
    out = []
    for r_group, p_group, m_group in zip(rewards, phi, mask):
        rows = []
        for r, p, m in zip(r_group, p_group, m_group):
            row = [0.0] * len(r)
            real = [t for t, on in enumerate(m) if on]
            for k, t in enumerate(real):
                after = p[real[k + 1]] if k + 1 < len(real) else 0.0
                row[t] = r[t] + gamma * after - p[t]
            rows.append(row)
        out.append(rows)
    return out


def slow_loss(new, old, adv, mask, clip, ref, weight):
    per_completion = []
    for b, group in enumerate(mask):
        for g, row in enumerate(group):
            scores = []
            for t, on in enumerate(row):
                if not on:
                    continue
                ratio = math.exp(new[b][g][t] - old[b][g][t])
                a = adv[b][g][t]
                clipped = min(max(ratio, 1 - clip), 1 + clip)
                gap = ref[b][g][t] - new[b][g][t]
                scores.append(min(ratio * a, clipped * a) - weight * (math.exp(gap) - gap - 1))
            per_completion.append(sum(scores) / len(scores) if scores else 0.0)
    return -sum(per_completion) / len(per_completion)


def close(actual, expected, tol=1e-6):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=tol)


class AggregateScores(unittest.TestCase):
    scores = [[[1.0, 2.0, 9.0], [4.0, 9.0, 9.0]]]
    mask = [[[1, 1, 0], [1, 0, 0]]]

    def test_examples(self):
        close(aggregate_scores(self.scores, self.mask), [[3.0, 4.0]])
        close(aggregate_scores(self.scores, self.mask, reduction="mean"), [[1.5, 4.0]])

    def test_padding_may_hold_nan_or_inf(self):
        close(aggregate_scores([[[1.0, NAN], [INF, 2.0]]], [[[1, 0], [0, 1]]]), [[1.0, 2.0]])

    def test_empty_completion_uses_the_stated_value(self):
        scores, mask = [[[5.0, 5.0], [1.0, 3.0]]], [[[0, 0], [1, 1]]]
        for reduction, full in (("sum", 4.0), ("mean", 2.0)):
            close(aggregate_scores(scores, mask, reduction), [[0.0, full]])
            close(aggregate_scores(scores, mask, reduction, empty_value=-1.0), [[-1.0, full]])

    def test_zero_sum_is_not_an_empty_completion(self):
        for reduction in ("sum", "mean"):
            got = aggregate_scores([[[1.0, -1.0]]], [[[1, 1]]], reduction, empty_value=-7.0)
            close(got, [[0.0]])

    def test_no_token_axis_length(self):
        got = aggregate_scores(np.zeros((2, 3, 0)), np.zeros((2, 3, 0)), "mean", -1.0)
        close(got, [[-1.0] * 3] * 2)

    def test_bad_input(self):
        bad = [
            ([[1.0, 2.0]], [[1, 1]], "sum"),  # two axes
            (self.scores, [[[1, 1, 0]]], "sum"),  # this mask would broadcast
            (self.scores, [[[1, 2, 0], [1, 0, 0]]], "sum"),
            (self.scores, [[[1, -1, 0], [1, 0, 0]]], "sum"),
            (self.scores, self.mask, "max"),
            ([[[NAN, 1.0]]], [[[1, 1]]], "sum"),
        ]
        for scores, mask, reduction in bad:
            with self.subTest(mask=mask, reduction=reduction), self.assertRaises(ValueError):
                aggregate_scores(scores, mask, reduction)
        with self.assertRaises(ValueError):
            aggregate_scores(self.scores, self.mask, "sum", NAN)


class GroupAdvantages(unittest.TestCase):
    def test_examples(self):
        close(group_advantages([[1.0, 3.0], [10.0, 10.0]]), [[-1.0, 1.0], [0.0, 0.0]])
        # Two prompts with different offsets get the same advantages.
        close(group_advantages([[0.0, 2.0], [100.0, 102.0]]), [[-1.0, 1.0], [-1.0, 1.0]])

    def test_population_standard_deviation(self):
        # The variance of 1, 2, 6 is 14/3. A sample version would divide by 2.
        root = math.sqrt(14 / 3)
        close(group_advantages([[1.0, 2.0, 6.0]]), [[-2 / root, -1 / root, 3 / root]])

    def test_epsilon_is_added_to_the_standard_deviation(self):
        close(group_advantages([[1.0, 3.0]], epsilon=1.0), [[-0.5, 0.5]], 1e-12)

    def test_single_completion_is_zero(self):
        np.testing.assert_array_equal(group_advantages([[7.0], [-3.0]]), [[0.0], [0.0]])

    def test_constant_group_of_large_values_is_exactly_zero(self):
        # The computed mean of these equal values is off by about 1e-8.
        for size in (3, 6, 7, 10):
            row = [123456789.123] * size
            np.testing.assert_array_equal(group_advantages([row]), [[0.0] * size])

    def test_no_prompts(self):
        self.assertEqual(group_advantages(np.zeros((0, 4))).shape, (0, 4))

    def test_input_is_not_changed(self):
        rewards = np.array([[1.0, 3.0]])
        group_advantages(rewards)
        np.testing.assert_array_equal(rewards, [[1.0, 3.0]])

    def test_bad_input(self):
        for rewards in ([1.0, 2.0], [[1.0, NAN]], [[1.0, INF]], np.zeros((2, 0))):
            with self.subTest(rewards=rewards), self.assertRaises(ValueError):
                group_advantages(rewards)
        for epsilon in (0.0, -1e-8, NAN, INF):
            with self.subTest(epsilon=epsilon), self.assertRaises(ValueError):
                group_advantages([[1.0, 2.0]], epsilon)


class ProcessAdvantages(unittest.TestCase):
    rewards = [[[9.0, 3.0, 9.0, 3.0], [1.0, 9.0, 1.0, 9.0]]]
    ends = [[[0, 1, 0, 1], [1, 0, 1, 0]]]
    mask = [[[1, 1, 1, 1], [1, 1, 1, 0]]]

    def test_example(self):
        want = [[[2.0, 2.0, 1.0, 1.0], [-2.0, -1.0, -1.0, 0.0]]]
        close(process_advantages(self.rewards, self.ends, self.mask), want)

    def test_tokens_after_the_last_step_get_zero(self):
        got = process_advantages([[[3.0, 0.0], [1.0, 0.0]]], [[[1, 0], [1, 0]]], np.ones((1, 2, 2)))
        close(got, [[[1.0, 0.0], [-1.0, 0.0]]])

    def test_prompts_do_not_mix(self):
        rewards = [[[1.0], [3.0]], [[101.0], [103.0]]]
        ones = np.ones((2, 2, 1))
        close(process_advantages(rewards, ones, ones), [[[-1.0], [1.0]], [[-1.0], [1.0]]])

    def test_uneven_step_counts_pool_steps_and_not_completions(self):
        # The steps are 0, 0, 0 and 4, so the mean is 1 and the variance is 3.
        got = process_advantages(
            [[[0.0, 0.0, 0.0], [4.0, 9.0, 9.0]]],
            [[[1, 1, 1], [1, 0, 0]]],
            [[[1, 1, 1], [1, 1, 0]]],
        )
        unit = 1 / math.sqrt(3)
        close(got, [[[-3 * unit, -2 * unit, -unit], [3 * unit, 0.0, 0.0]]])

    def test_equal_steps_or_no_steps_give_zero(self):
        ones = np.ones((1, 2, 3))
        equal = np.full((1, 2, 3), 123456789.123)
        np.testing.assert_array_equal(process_advantages(equal, ones, ones), np.zeros((1, 2, 3)))
        none = process_advantages(equal, np.zeros((1, 2, 3)), ones)
        np.testing.assert_array_equal(none, np.zeros((1, 2, 3)))

    def test_one_step_at_the_last_token_matches_the_completion_rule(self):
        rewards = [[[0.0, 1.0], [0.0, 2.0], [0.0, 6.0]]]
        ends = [[[0, 1]] * 3]
        got = process_advantages(rewards, ends, np.ones((1, 3, 2)))
        want = group_advantages([[1.0, 2.0, 6.0]])
        close(got[..., 0], want)
        close(got[..., 1], want)

    def test_rewards_off_a_step_end_are_ignored(self):
        got = process_advantages([[[NAN, 3.0], [NAN, 1.0]]], [[[0, 1], [0, 1]]], np.ones((1, 2, 2)))
        close(got, [[[1.0, 1.0], [-1.0, -1.0]]])

    def test_bad_input(self):
        ones = np.ones((1, 2, 4))
        bad = [
            (self.rewards, ones, self.mask, 1e-8),  # a step ends on padding
            (self.rewards, np.ones((1, 1, 4)), self.mask, 1e-8),
            (self.rewards, self.ends, np.ones((1, 2, 1)), 1e-8),
            (self.rewards, 2 * ones, ones, 1e-8),
            (np.full((1, 2, 4), NAN), self.ends, self.mask, 1e-8),
            (self.rewards, self.ends, self.mask, 0.0),
            (np.zeros((1, 0, 4)), np.zeros((1, 0, 4)), np.zeros((1, 0, 4)), 1e-8),
            ([[1.0]], [[1]], [[1]], 1e-8),
        ]
        for i, args in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(ValueError):
                process_advantages(*args)


class ShapeRewards(unittest.TestCase):
    rewards = [[[0.0, 0.0, 1.0]]]
    potentials = [[[0.5, 0.2, 0.6]]]

    def test_examples(self):
        ones = [[[1, 1, 1]]]
        close(shape_rewards(self.rewards, self.potentials, ones), [[[-0.3, 0.4, 0.4]]])
        close(shape_rewards(self.rewards, self.potentials, ones, 0.5), [[[-0.4, 0.1, 0.4]]])
        close(shape_rewards(self.rewards, self.potentials, ones, 0.0), [[[-0.5, -0.2, 0.4]]])

    def test_last_valid_token_moves_to_potential_zero(self):
        got = shape_rewards([[[0.0, 1.0, NAN]]], [[[0.5, 0.2, NAN]]], [[[1, 1, 0]]])
        close(got, [[[-0.3, 0.8, 0.0]]])

    def test_gap_and_left_padding(self):
        got = shape_rewards(
            [[[9.0, 1.0, 9.0, 1.0]]], [[[9.0, 0.5, 9.0, 0.25]]], [[[0, 1, 0, 1]]]
        )
        close(got, [[[0.0, 0.75, 0.0, 0.75]]])

    def test_potential_does_not_leak_between_completions(self):
        # Completion 1 is all padding, and completion 2 has one real token.
        got = shape_rewards(
            [[[1.0, 1.0], [NAN, NAN], [2.0, NAN]]],
            [[[4.0, 3.0], [NAN, NAN], [5.0, NAN]]],
            [[[1, 1], [0, 0], [1, 0]]],
        )
        close(got, [[[0.0, -2.0], [0.0, 0.0], [-3.0, 0.0]]])

    def test_shared_start_potential_leaves_completion_advantages_unchanged(self):
        rng = np.random.default_rng(1)
        rewards, phi = rng.normal(size=(2, 4, 5, 6))
        phi[:, :, 0] = rng.normal(size=(4, 1))  # one prompt, one starting value
        ones = np.ones(rewards.shape)
        before = group_advantages(aggregate_scores(rewards, ones))
        after = group_advantages(aggregate_scores(shape_rewards(rewards, phi, ones), ones))
        close(after, before)

    def test_bad_input(self):
        ones = [[[1, 1, 1]]]
        for gamma in (-0.1, 1.1, NAN):
            with self.subTest(gamma=gamma), self.assertRaises(ValueError):
                shape_rewards(self.rewards, self.potentials, ones, gamma)
        bad = [
            (self.rewards, [[[0.5]]], ones),
            (self.rewards, self.potentials, [[[1]]]),
            (self.rewards, self.potentials, [[[1, 3, 1]]]),
            ([[[NAN, 0.0, 0.0]]], self.potentials, ones),
            (self.rewards, [[[0.0, INF, 0.0]]], ones),
        ]
        for i, args in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(ValueError):
                shape_rewards(*args)


class GroupAdvantagesFlat(unittest.TestCase):
    def test_example(self):
        # Prompt 7 has rewards 1, 3, 5. Prompt -2 has 10, 14. Prompt 4 has only 7.
        got = group_advantages_flat([1, 10, 3, 14, 5, 7], [7, -2, 7, -2, 7, 4])
        r = math.sqrt(1.5)
        close(got, [-r, -1.0, 0.0, 1.0, r, 0.0])

    def test_epsilon(self):
        close(group_advantages_flat([1.0, 3.0], [5, 5], 1.0), [-0.5, 0.5], 1e-12)

    def test_constant_group_of_large_values_is_exactly_zero(self):
        got = group_advantages_flat([123456789.123] * 6 + [1.0, 3.0], [0] * 6 + [1, 1])
        np.testing.assert_array_equal(got[:6], [0.0] * 6)
        close(got[6:], [-1.0, 1.0])

    def test_empty_batch(self):
        self.assertEqual(group_advantages_flat([], []).shape, (0,))

    def test_bad_input(self):
        bad = [
            ([1.0, 2.0], [0], 1e-8),
            ([1.0, 2.0], [0.0, 1.5], 1e-8),
            ([1.0, NAN], [0, 0], 1e-8),
            ([1.0, 2.0], [0, 0], 0.0),
            ([[1.0, 2.0]], [[0, 0]], 1e-8),
        ]
        for i, args in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(ValueError):
                group_advantages_flat(*args)


class CombineRewards(unittest.TestCase):
    def test_example(self):
        correct, layout = [[1.0, 0.0]], [[1.0, 1.0]]
        length = [[100.0, 40.0]]
        close(combine_rewards([correct, layout, length], [1.0, 0.2, -0.01]), [[0.2, -0.2]])

    def test_bad_input(self):
        bad = [
            ([[[1.0]]], [1.0, 2.0]),
            ([[[1.0]], [[2.0]]], [1.0]),  # this would broadcast
            (np.zeros((0, 1, 1)), []),
            ([[[NAN]]], [1.0]),
            ([[[1.0]]], [INF]),
            ([[1.0]], [1.0]),
        ]
        for i, args in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(ValueError):
                combine_rewards(*args)


class SpreadToTokens(unittest.TestCase):
    def test_example(self):
        got = spread_to_tokens([[-1.0, 1.0]], [[[1, 1, 0], [1, 0, 0]]])
        close(got, [[[-1.0, -1.0, 0.0], [1.0, 0.0, 0.0]]])

    def test_bad_input(self):
        bad = [
            ([[1.0, 2.0]], [[[1, 1]]]),
            ([[1.0, 2.0]], [[1, 1]]),
            ([[1.0, 2.0]], [[[1], [2]]]),
            ([[1.0, NAN]], [[[1], [1]]]),
            ([1.0, 2.0], [[[1], [1]]]),
        ]
        for i, args in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(ValueError):
                spread_to_tokens(*args)


class GrpoLoss(unittest.TestCase):
    new = np.log([[[0.5, 0.3], [0.2, 0.9]]])
    old = np.log([[[0.4, 0.3], [0.25, 0.9]]])
    mask = [[[1, 1], [1, 0]]]

    def test_example(self):
        # Completion 0 scores (1.2 + 1) / 2, and completion 1 scores -0.8.
        self.assertAlmostEqual(grpo_loss(self.new, self.old, [[1.0, -1.0]], self.mask), -0.15)

    def test_clipping_keeps_the_worse_value_for_each_sign(self):
        cases = [(2.0, 1.0, -1.2), (2.0, -1.0, 2.0), (0.5, 1.0, -0.5), (0.5, -1.0, 0.8)]
        for ratio, advantage, want in cases:
            with self.subTest(ratio=ratio, advantage=advantage):
                got = grpo_loss([[[math.log(ratio)]]], [[[0.0]]], [[advantage]], [[[1]]])
                self.assertAlmostEqual(got, want)

    def test_huge_ratio_with_zero_or_positive_advantage_stays_finite(self):
        for advantage, want in ((0.0, 0.0), (1.0, -1.2)):
            with self.subTest(advantage=advantage):
                got = grpo_loss([[[0.0]]], [[[-800.0]]], [[advantage]], [[[1]]])
                self.assertAlmostEqual(got, want)

    def test_token_advantages(self):
        got = grpo_loss([[[0.0, 0.0]]], [[[0.0, 0.0]]], [[[1.0, 3.0]]], [[[1, 1]]])
        self.assertAlmostEqual(got, -2.0)

    def test_empty_completion_still_counts(self):
        zeros = np.zeros((1, 2, 2))
        self.assertAlmostEqual(grpo_loss(zeros, zeros, [[1.0, 5.0]], [[[1, 1], [0, 0]]]), -0.5)

    def test_kl_term(self):
        ref = [[[math.log(2.0)]]]
        got = grpo_loss([[[0.0]]], [[[0.0]]], [[0.0]], [[[1]]], logp_ref=ref, kl_weight=0.5)
        self.assertAlmostEqual(got, 0.5 * (1.0 - math.log(2.0)))

    def test_padding_may_hold_nan(self):
        got = grpo_loss([[[0.0, NAN]]], [[[0.0, NAN]]], [[[1.0, NAN]]], [[[1, 0]]])
        self.assertAlmostEqual(got, -1.0)

    def test_bad_input(self):
        one = [[[0.0]]]
        good = {"logp_new": one, "logp_old": one, "advantages": [[1.0]], "mask": [[[1]]]}
        bad = [
            {"clip": 0.0},
            {"clip": 1.0},
            {"kl_weight": -0.1, "logp_ref": one},
            {"kl_weight": 0.1},
            {"kl_weight": 0.1, "logp_ref": [[[0.0, 0.0]]]},
            {"logp_old": [[[0.0, 0.0]]]},
            {"advantages": [1.0]},
            {"advantages": [[1.0, 1.0]]},
            {"advantages": [[[1.0, 1.0]]]},
            {"mask": [[[2]]]},
            {"logp_new": [[[NAN]]]},
        ]
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValueError):
                grpo_loss(**{**good, **change})
        with self.assertRaises(ValueError):
            grpo_loss(np.zeros((0, 2, 1)), np.zeros((0, 2, 1)), np.zeros((0, 2)), np.zeros((0, 2, 1)))


class RandomAgainstLoops(unittest.TestCase):
    def test_all_functions(self):
        rng = random.Random(48)
        for trial in range(300):
            b, g, t = rng.randint(1, 3), rng.randint(1, 4), rng.randint(1, 5)

            def cube(draw, shape=(b, g, t)):
                return [[[draw() for _ in range(shape[2])] for _ in range(shape[1])] for _ in range(shape[0])]

            score = cube(lambda: float(rng.randint(-3, 3)))
            phi = cube(lambda: rng.uniform(-2, 2))
            mask = cube(lambda: rng.random() < 0.7)
            ends = [[[m and rng.random() < 0.5 for m in row] for row in group] for group in mask]
            epsilon = rng.choice([1e-8, 0.1])
            gamma = rng.choice([0.0, 0.5, 1.0])
            with self.subTest(trial=trial):
                for reduction in ("sum", "mean"):
                    got = aggregate_scores(score, mask, reduction, -2.0)
                    close(got, slow_aggregate(score, mask, reduction, -2.0), 1e-9)
                rewards = [[row[0] for row in group] for group in score]
                want = [slow_normalize(row, epsilon) for row in rewards]
                close(group_advantages(rewards, epsilon), want, 1e-9)
                want = slow_process(score, ends, mask, epsilon)
                close(process_advantages(score, ends, mask, epsilon), want, 1e-9)
                close(shape_rewards(score, phi, mask, gamma), slow_shape(score, phi, mask, gamma), 1e-9)

                flat = [(p * 10 - 10, i) for p in range(b) for i in range(g)]
                rng.shuffle(flat)
                flat = flat[: rng.randint(1, len(flat))]  # uneven group sizes
                ids = [p for p, _ in flat]
                values = [rewards[p // 10 + 1][i] for p, i in flat]
                want_flat = [0.0] * len(flat)
                for p in set(ids):
                    places = [k for k, q in enumerate(ids) if q == p]
                    for k, v in zip(places, slow_normalize([values[k] for k in places], epsilon)):
                        want_flat[k] = v
                close(group_advantages_flat(values, ids, epsilon), want_flat, 1e-9)

                new, old, ref, adv = (cube(lambda: rng.uniform(-1, 1)) for _ in range(4))
                got_loss = grpo_loss(new, old, adv, mask, 0.2, ref, 0.3)
                self.assertAlmostEqual(got_loss, slow_loss(new, old, adv, mask, 0.2, ref, 0.3), 9)


if __name__ == "__main__":
    unittest.main()
