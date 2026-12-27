"""Tests for s049. Run with: practicebank test s049 --target solution"""
import itertools
import math
import random
import unittest

import numpy as np

from solution import (
    IGNORE_INDEX,
    BatchLoader,
    TinyLM,
    TokenDataset,
    cross_entropy,
    evaluate,
    generate,
    pad_documents,
    train,
)

PATTERN = [0, 1, 0, 2] * 10


def brute_pairs(tokens, block_size, stride):
    """Slow and direct: test every start, and look up every following token."""
    pairs = []
    for start in range(len(tokens)):
        if start % stride == 0 and start + block_size < len(tokens):
            pairs.append(([tokens[start + i] for i in range(block_size)],
                          [tokens[start + i + 1] for i in range(block_size)]))
    return pairs


def brute_cross_entropy(logits, targets):
    losses = []
    for row_scores, row_targets in zip(logits, targets):
        for scores, target in zip(row_scores, row_targets):
            if target != IGNORE_INDEX:
                total = math.fsum(math.exp(s) for s in scores)
                losses.append(-math.log(math.exp(scores[target]) / total))
    return math.fsum(losses) / len(losses)


class FixedModel:
    """Scores depend only on the last token, and the window length is checked."""

    def __init__(self, table, block_size):
        self.table = np.array(table, dtype=float)
        self.block_size = block_size
        self.widths = []

    def forward(self, token_ids):
        ids = np.asarray(token_ids)
        self.widths.append(ids.shape[1])
        if ids.shape[1] > self.block_size:
            raise AssertionError("the window is longer than block_size")
        return self.table[ids]


class DatasetTests(unittest.TestCase):
    def test_example_1_windows(self):
        data = TokenDataset([5, 6, 7, 8, 9], 3)
        self.assertEqual(len(data), 2)
        self.assertEqual([(x.tolist(), y.tolist()) for x, y in (data[0], data[1])],
                         [([5, 6, 7], [6, 7, 8]), ([6, 7, 8], [7, 8, 9])])

    def test_shortest_text_gives_one_pair(self):
        data = TokenDataset([4, 2], 1)
        self.assertEqual(len(data), 1)
        self.assertEqual([a.tolist() for a in data[0]], [[4], [2]])

    def test_index_out_of_range(self):
        data = TokenDataset([5, 6, 7, 8, 9], 3)
        for bad in (-1, 2):
            with self.assertRaises(IndexError):
                data[bad]

    def test_plain_loop_stops_after_the_last_pair(self):
        data = TokenDataset(range(10), 3, stride=3)
        self.assertEqual([x[0].item() for x, _ in itertools.islice(data, 50)], [0, 3, 6])

    def test_changing_a_pair_does_not_change_the_data(self):
        source = np.array([5, 6, 7, 8, 9])
        data = TokenDataset(source, 3)
        data[0][0][:] = 0
        data[0][1][:] = 0
        source[:] = 0
        self.assertEqual([a.tolist() for a in data[0]], [[5, 6, 7], [6, 7, 8]])

    def test_bad_input(self):
        for args in (([1, 2, 3], 3), ([1, -2, 3], 1), ([1.0, 2.0], 1), ([], 1),
                     ([[1, 2], [3, 4]], 1), ([1, 2, 3], 0), ([1, 2, 3], 1, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                TokenDataset(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(300):
            block, stride = rng.randint(1, 5), rng.randint(1, 7)
            tokens = [rng.randrange(9) for _ in range(rng.randint(block + 1, 20))]
            data = TokenDataset(tokens, block, stride)
            got = [(data[i][0].tolist(), data[i][1].tolist()) for i in range(len(data))]
            self.assertEqual(got, brute_pairs(tokens, block, stride))


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.pairs = [(np.array([i, i]), np.array([i, i + 1])) for i in range(7)]

    def test_order_shapes_and_short_last_batch(self):
        loader = BatchLoader(self.pairs, 3)
        batches = list(loader)
        self.assertEqual(len(loader), 3)
        self.assertEqual([x.shape for x, _ in batches], [(3, 2), (3, 2), (1, 2)])
        self.assertEqual([int(v) for x, _ in batches for v in x[:, 0]], list(range(7)))
        self.assertEqual(batches[0][1].tolist(), [[0, 1], [1, 2], [2, 3]])

    def test_drop_last(self):
        loader = BatchLoader(self.pairs, 3, drop_last=True)
        self.assertEqual((len(loader), [len(x) for x, _ in loader]), (2, [3, 3]))
        self.assertEqual(len(BatchLoader(self.pairs, 7, drop_last=True)), 1)
        self.assertEqual(list(BatchLoader(self.pairs, 8, drop_last=True)), [])

    def test_shuffle_is_a_new_seeded_permutation_each_epoch(self):
        pairs = [(np.array([i]), np.array([i + 1])) for i in range(50)]
        loader = BatchLoader(pairs, 8, shuffle=True, seed=3)
        epochs = [[(int(a), int(b)) for x, y in loader for a, b in zip(x[:, 0], y[:, 0])]
                  for _ in range(2)]
        for epoch in epochs:
            self.assertEqual(sorted(epoch), [(i, i + 1) for i in range(50)])
        self.assertNotEqual(epochs[0], sorted(epochs[0]))
        self.assertNotEqual(epochs[0], epochs[1])
        again = [int(a) for x, _ in BatchLoader(pairs, 8, shuffle=True, seed=3) for a in x[:, 0]]
        self.assertEqual(again, [a for a, _ in epochs[0]])

    def test_bad_batch_size(self):
        with self.assertRaises(ValueError):
            BatchLoader(self.pairs, 0)


class CrossEntropyTests(unittest.TestCase):
    def test_example_2_hand_values(self):
        logits = np.log([[[0.5, 0.25, 0.25], [0.1, 0.8, 0.1]]])
        self.assertAlmostEqual(cross_entropy(logits, [[0, 1]]), (math.log(2) - math.log(0.8)) / 2)

    def test_uniform_scores_give_log_vocab(self):
        self.assertAlmostEqual(cross_entropy(np.zeros((2, 3, 7)), np.ones((2, 3), dtype=int)), math.log(7))

    def test_ignored_targets_leave_the_average(self):
        logits = np.log([[[0.5, 0.25, 0.25], [0.1, 0.8, 0.1]]])
        self.assertAlmostEqual(cross_entropy(logits, [[0, IGNORE_INDEX]]), math.log(2))

    def test_large_scores_do_not_overflow(self):
        self.assertAlmostEqual(cross_entropy([[[1000.0, 0.0]]], [[1]]), 1000.0)
        self.assertAlmostEqual(cross_entropy([[[-1000.0, -1000.0]]], [[1]]), math.log(2))

    def test_bad_input(self):
        good = np.zeros((1, 2, 3))
        for logits, targets in ((good, [[0, -1]]), (good, [[0, 3]]), (good, [[0]]),
                                (good, [[IGNORE_INDEX, IGNORE_INDEX]]), (good, [[0.0, 1.0]]),
                                (np.full((1, 2, 3), np.nan), [[0, 1]]), (np.zeros((2, 3)), [[0, 1]])):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                cross_entropy(logits, targets)

    def test_random_against_brute_force(self):
        rng = np.random.default_rng(2)
        for _ in range(100):
            b, t, v = rng.integers(1, 5, size=3)
            logits = rng.normal(0, 3, size=(b, t, v))
            targets = rng.integers(0, v, size=(b, t))
            targets[rng.random((b, t)) < 0.3] = IGNORE_INDEX
            targets[0, 0] = 0
            self.assertAlmostEqual(cross_entropy(logits, targets),
                                   brute_cross_entropy(logits.tolist(), targets.tolist()), places=10)


class ModelTests(unittest.TestCase):
    def test_shapes_and_short_windows(self):
        model = TinyLM(11, 6, d_model=8, n_heads=2)
        for t in (1, 4, 6):
            self.assertEqual(model.forward(np.zeros((3, t), dtype=int)).shape, (3, t, 11))

    def test_fresh_model_is_close_to_uniform(self):
        model = TinyLM(50, 8, seed=4)
        rng = np.random.default_rng(0)
        x, y = rng.integers(0, 50, size=(2, 16, 8))
        self.assertAlmostEqual(cross_entropy(model.forward(x), y), math.log(50), delta=0.3)

    def test_random_full_pass_equals_one_pass_per_prefix(self):
        rng = np.random.default_rng(5)
        for trial in range(20):
            v, t, heads = int(rng.integers(2, 9)), int(rng.integers(1, 8)), int(rng.choice([1, 2, 4]))
            model = TinyLM(v, t, d_model=8, n_heads=heads, seed=trial)
            for value in model.params.values():      # larger weights make a leak visible
                value += rng.normal(0, 0.5, size=value.shape)
            ids = rng.integers(0, v, size=(3, t))
            full = model.forward(ids)
            for b in range(3):
                for end in range(1, t + 1):
                    np.testing.assert_allclose(model.forward(ids[b:b + 1, :end])[0, -1], full[b, end - 1],
                                               rtol=1e-9, atol=1e-9)

    def test_earlier_tokens_and_their_order_matter(self):
        model = TinyLM(5, 4, d_model=8, seed=1)
        rng = np.random.default_rng(9)
        for value in model.params.values():
            value += rng.normal(0, 0.5, size=value.shape)
        last = [model.forward(np.array([ids]))[0, -1] for ids in ([1, 2, 3, 4], [2, 1, 3, 4], [0, 2, 3, 4])]
        self.assertGreater(np.abs(last[0] - last[1]).max(), 1e-4)
        self.assertGreater(np.abs(last[0] - last[2]).max(), 1e-4)

    def test_gradients_match_finite_differences(self):
        rng = np.random.default_rng(6)
        model = TinyLM(4, 5, d_model=4, n_heads=2, seed=2)
        for value in model.params.values():
            value += rng.normal(0, 0.3, size=value.shape)
        x = np.array([[1, 1, 0, 3], [2, 1, 1, 2]])          # repeated ids, shorter than block_size
        y = np.array([[1, 0, 3, IGNORE_INDEX], [1, 1, 2, 0]])
        before = {k: v.copy() for k, v in model.params.items()}
        loss, grads = model.loss_and_grads(x, y)
        self.assertAlmostEqual(loss, cross_entropy(model.forward(x), y))
        self.assertEqual(set(grads), set(model.params))
        for name, value in model.params.items():
            np.testing.assert_array_equal(value, before[name])
            self.assertEqual(grads[name].shape, value.shape)
            numeric = np.zeros_like(value)
            for i in np.ndindex(value.shape):
                old = value[i]
                value[i] = old + 1e-5
                up = cross_entropy(model.forward(x), y)
                value[i] = old - 1e-5
                down = cross_entropy(model.forward(x), y)
                value[i] = old
                numeric[i] = (up - down) / 2e-5
            np.testing.assert_allclose(grads[name], numeric, atol=1e-7, rtol=1e-5, err_msg=name)

    def test_bad_input(self):
        for args in ((0, 4), (4, 0), (4, 4, 6, 4), (4, 4, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                TinyLM(*args)
        model = TinyLM(4, 3, d_model=4)
        for ids in ([[0, 1, 2, 3]], [[-1]], [[4]], [0, 1], [[0.0]], [[]]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                model.forward(np.array(ids))
        with self.assertRaises(ValueError):          # one position could silently serve both tokens
            TinyLM(4, 1, d_model=4).forward(np.array([[0, 1]]))


class TrainingTests(unittest.TestCase):
    def test_one_batch_can_be_memorized(self):
        # The first tokens differ, so each row can be told apart from its first position on.
        x = np.array([[0, 3, 3, 1, 4], [1, 3, 0, 2, 4], [2, 3, 1, 1, 0]])
        y = np.array([[3, 3, 1, 4, 4], [3, 0, 2, 4, 1], [3, 1, 1, 0, 2]])
        model = TinyLM(5, 5, d_model=32, seed=0)
        history = train(model, [(x, y)], epochs=200)
        self.assertEqual(len(history), 200)
        self.assertGreater(history[0], 1.0)
        self.assertLess(evaluate(model, [(x, y)]), 0.02)

    def test_example_3_context_beats_the_last_token_alone(self):
        data = TokenDataset(PATTERN, 8)
        model = TinyLM(3, 8, d_model=32, seed=0)
        train(model, BatchLoader(data, 8, shuffle=True, seed=1), epochs=40)
        loss = evaluate(model, BatchLoader(data, 8))
        # Half of the 32 windows start with a 0. That token leaves a fair guess between 1 and 2.
        floor = math.log(2) / 2 / 8
        self.assertEqual(len(data), 32)
        self.assertGreater(loss, floor - 1e-9)
        self.assertLess(loss, floor + 0.02)
        self.assertLess(loss, math.log(2) / 2)      # the best score that uses only the last token
        self.assertEqual(generate(model, [0, 1], 10), [0, 1, 0, 2, 0, 1, 0, 2, 0, 1, 0, 2])

    def test_same_seeds_give_the_same_run(self):
        histories = []
        for _ in range(2):
            data = TokenDataset(PATTERN, 4)
            loader = BatchLoader(data, 8, shuffle=True, seed=7)
            histories += [train(TinyLM(3, 4, d_model=8, seed=7), loader, epochs=3)]
        self.assertEqual(histories[0], histories[1])

    def test_epoch_loss_weights_every_target_equally(self):
        x1, y1 = np.zeros((3, 2), dtype=int), np.array([[1, 1], [1, 1], [1, 1]])
        x2, y2 = np.zeros((1, 2), dtype=int), np.array([[2, IGNORE_INDEX]])
        table = [[0.0, 1.0, 3.0]] * 3
        model = FixedModel(table, 2)
        total = math.log(1 + math.e + math.e ** 3)
        self.assertAlmostEqual(evaluate(model, [(x1, y1), (x2, y2)]), (6 * (total - 1) + (total - 3)) / 7)
        # A tiny step leaves the model almost unchanged, so train must report the same mean.
        real = TinyLM(3, 2, d_model=4, seed=0)
        for value in real.params.values():
            value += np.random.default_rng(1).normal(0, 1, size=value.shape)
        before = evaluate(real, [(x1, y1), (x2, y2)])
        self.assertAlmostEqual(train(real, [(x1, y1), (x2, y2)], epochs=1, lr=1e-12)[0], before, places=8)

    def test_evaluate_leaves_the_model_alone(self):
        model = TinyLM(3, 4, d_model=8)
        before = {k: v.copy() for k, v in model.params.items()}
        evaluate(model, BatchLoader(TokenDataset(PATTERN, 4), 5))
        for name, value in model.params.items():
            np.testing.assert_array_equal(value, before[name])

    def test_bad_input(self):
        model = TinyLM(3, 2, d_model=4)
        batch = (np.array([[0, 1]]), np.array([[1, 2]]))
        for batches, kwargs in (([batch], {"epochs": 0}), ([batch], {"epochs": 1, "lr": 0.0}),
                                ([batch], {"epochs": 1, "lr": math.nan}), ([], {"epochs": 1})):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                train(model, batches, **kwargs)
        with self.assertRaises(ValueError):
            evaluate(model, [])


class PaddingTests(unittest.TestCase):
    def test_example_4(self):
        x, y = pad_documents([[1, 2, 3, 4], [5, 6]], pad_id=0)
        self.assertEqual(x.tolist(), [[1, 2, 3], [5, 0, 0]])
        self.assertEqual(y.tolist(), [[2, 3, 4], [6, IGNORE_INDEX, IGNORE_INDEX]])

    def test_padding_does_not_change_the_loss(self):
        docs = [[1, 2, 3, 4], [5, 6], [2, 0, 1]]
        model = TinyLM(7, 5, d_model=8, seed=3)
        for value in model.params.values():
            value += np.random.default_rng(3).normal(0, 0.4, size=value.shape)
        alone = [(np.array([d[:-1]]), np.array([d[1:]])) for d in docs]
        for pad_id in (0, 6):
            self.assertAlmostEqual(evaluate(model, [pad_documents(docs, pad_id)]), evaluate(model, alone))

    def test_real_tokens_may_equal_the_filler(self):
        # A document that holds pad_id as a real token must still train on it.
        x, y = pad_documents([[0, 0, 0], [0, 5, 0, 0]], pad_id=0)
        self.assertEqual(x.tolist(), [[0, 0, 0], [0, 5, 0]])
        self.assertEqual(y.tolist(), [[0, 0, IGNORE_INDEX], [5, 0, 0]])

    def test_bad_input(self):
        for docs in ([], [[1]], [[1, 2], []], [[1, -2]]):
            with self.subTest(docs=docs), self.assertRaises(ValueError):
                pad_documents(docs)
        with self.assertRaises(ValueError):
            pad_documents([[1, 2]], pad_id=-1)


class GenerateTests(unittest.TestCase):
    def test_greedy_ties_and_window_limit(self):
        model = FixedModel([[0, 5, 5], [0, 0, 9], [7, 0, 7]], block_size=2)
        self.assertEqual(generate(model, [2, 2, 2], 4), [2, 2, 2, 0, 1, 2, 0])
        self.assertEqual(model.widths, [2, 2, 2, 2])

    def test_zero_new_tokens(self):
        self.assertEqual(generate(FixedModel([[0.0]], 1), [0, 0], 0), [0, 0])

    def test_sampling_follows_the_temperature(self):
        # Token scores log(1) and log(3): temperature 1 gives 3/4, temperature 0.5 gives 9/10.
        model = FixedModel([[0.0, math.log(3)]] * 2, block_size=1)
        for temperature, expected in ((1.0, 0.75), (0.5, 0.9)):
            sample = generate(model, [0], 4000, temperature=temperature, seed=1)[1:]
            self.assertAlmostEqual(sum(sample) / 4000, expected, delta=0.03)

    def test_sampling_is_seeded_and_safe_at_tiny_temperature(self):
        model = FixedModel([[0.0, 1.0, 0.5]] * 3, block_size=2)
        self.assertEqual(generate(model, [0], 30, temperature=1.0, seed=5),
                         generate(model, [0], 30, temperature=1.0, seed=5))
        self.assertEqual(generate(model, [0], 5, temperature=1e-300), [0, 1, 1, 1, 1, 1])
        self.assertEqual(generate(model, [0], 5, temperature=5e-324), [0, 1, 1, 1, 1, 1])

    def test_bad_input(self):
        model = FixedModel([[0.0, 1.0]] * 2, block_size=2)
        for prompt, count, temperature in (([], 1, 0.0), ([0], -1, 0.0), ([0], 1, -0.5), ([0], 1, math.nan)):
            with self.subTest(prompt=prompt, count=count, temperature=temperature), self.assertRaises(ValueError):
                generate(model, prompt, count, temperature=temperature)


if __name__ == "__main__":
    unittest.main()
